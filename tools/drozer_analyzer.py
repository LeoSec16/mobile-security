#!/usr/bin/env python3
"""Standalone drozer Android attack-surface analyzer.

Runs a curated set of drozer modules against a target package, parses the
console output into structured findings, and emits a JSON report that can be
merged into the Frida-based dynamic analysis report.

Official references used:
  - https://github.com/ReversecLabs/drozer (current maintainer, install, port)
  - https://github.com/ReversecLabs/drozer-agent (agent APK)
  - https://mas.owasp.org/MASTG/tools/android/MASTG-TOOL-0015/

Integration approach:
  drozer 3.x is a console/CLI tool. The current beta exposes no stable Python
  API for programmatic session management, so this script shells out to
  ``drozer console connect --server 127.0.0.1:<port> -c "run <module>"`` and
  parses the plain-text output.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Optional

logger = logging.getLogger('drozer_analyzer')

DEFAULT_PORT = 31415
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent.parent / 'tmp' / 'drozer-reports'
KNOWN_AGENT_PACKAGES = [
    'com.mwr.dz',
    'com.withsecure.dz',
    'com.reversec.drozer',
    'com.reversec.drozer.agent',
]
DEFAULT_MODULES = [
    'app.package.info -a {package}',
    'app.package.attacksurface {package}',
    'app.activity.info -a {package}',
    'app.service.info -a {package}',
    'app.broadcast.info -a {package}',
    'app.provider.info -a {package}',
    'app.package.debuggable',
    'scanner.provider.injection -a {package}',
    'scanner.provider.traversal -a {package}',
]


def _which(name: str) -> Optional[Path]:
    path = shutil.which(name)
    return Path(path) if path else None


def _run(
    cmd: list[str],
    check: bool = True,
    timeout: int = 60,
    capture: bool = True,
    input_text: Optional[str] = None,
) -> subprocess.CompletedProcess:
    logger.debug('Running: %s', ' '.join(cmd))
    proc = subprocess.run(
        cmd,
        capture_output=capture,
        text=True,
        input=input_text,
        encoding='utf-8',
        errors='replace',
        timeout=timeout,
    )
    if check and proc.returncode != 0:
        raise subprocess.CalledProcessError(proc.returncode, cmd, output=proc.stdout, stderr=proc.stderr)
    return proc


def _adb_base(device: Optional[str]) -> list[str]:
    cmd = [str(_which('adb'))]
    if device:
        cmd.extend(['-s', device])
    return cmd


def _get_drozer_version(python_exe: Path) -> Optional[str]:
    """Return the installed drozer version by importing it in the same Python env."""
    try:
        proc = _run(
            [str(python_exe), '-c', 'import drozer; print(drozer.__version__)'],
            timeout=30,
        )
        return proc.stdout.strip()
    except Exception as exc:
        logger.debug('Could not determine drozer version: %s', exc)
        return None


def _get_agent_package(device: Optional[str]) -> Optional[str]:
    """Return the installed drozer agent package name, if any."""
    try:
        proc = _run(_adb_base(device) + ['shell', 'pm', 'list', 'packages'], timeout=60)
        installed = {line.strip().replace('package:', '') for line in proc.stdout.splitlines()}
        for pkg in KNOWN_AGENT_PACKAGES:
            if pkg in installed:
                return pkg
    except Exception as exc:
        logger.warning('Could not list installed packages: %s', exc)
    return None


def _install_agent_apk(device: Optional[str], apk_path: Path) -> None:
    logger.info('Installing drozer agent APK: %s', apk_path)
    _run(_adb_base(device) + ['install', '-r', str(apk_path)], timeout=120)


def _setup_port_forward(device: Optional[str], port: int) -> None:
    logger.info('Setting up adb forward tcp:%s tcp:%s', port, port)
    _run(_adb_base(device) + ['forward', f'tcp:{port}', f'tcp:{port}'], timeout=30)


def _remove_port_forward(device: Optional[str], port: int) -> None:
    try:
        _run(_adb_base(device) + ['forward', '--remove', f'tcp:{port}'], timeout=30, check=False)
    except Exception:
        pass


def _check_connectivity(drozer_exe: Path, port: int) -> bool:
    """Lightweight connectivity probe via the drozer version console command."""
    try:
        proc = _run(
            [
                str(drozer_exe),
                'console', 'connect',
                '--server', f'127.0.0.1:{port}',
                '-c', 'version',
                '--no-color',
            ],
            timeout=30,
            check=False,
        )
        return proc.returncode == 0 and 'drozer Console' not in proc.stderr
    except Exception as exc:
        logger.debug('drozer connectivity check failed: %s', exc)
        return False


def _run_module(
    drozer_exe: Path,
    port: int,
    module_cmd: str,
    timeout: int,
) -> tuple[int, str, str]:
    cmd = [
        str(drozer_exe),
        'console', 'connect',
        '--server', f'127.0.0.1:{port}',
        '-c', f'run {module_cmd}',
        '--no-color',
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr


def _clean_output(text: str) -> str:
    """Remove the drozer banner/ASCII art and prompt noise from captured output."""
    lines = text.splitlines()
    cleaned: list[str] = []
    in_banner = False
    for line in lines:
        if 'drozer Console' in line or 'dz>' in line:
            continue
        if re.match(r'^\s*[\.|\\o/\\]+\s*$', line):
            in_banner = True
            continue
        if in_banner and (not line.strip() or line.strip().startswith('drozer')):
            continue
        in_banner = False
        cleaned.append(line)
    return '\n'.join(cleaned)


def _parse_package_info(text: str) -> dict:
    """Parse ``app.package.info -a <pkg>`` output."""
    info: dict = {
        'process_name': None,
        'version': None,
        'data_directory': None,
        'apk_path': None,
        'uid': None,
        'gid': [],
        'shared_user_id': None,
        'uses_permissions': [],
        'defines_permissions': [],
    }
    section: Optional[str] = None
    for line in text.splitlines():
        line = line.rstrip()
        if m := re.match(r'^\s*Process Name:\s*(.+)$', line):
            info['process_name'] = m.group(1).strip() or None
        elif m := re.match(r'^\s*Version:\s*(.+)$', line):
            info['version'] = m.group(1).strip() or None
        elif m := re.match(r'^\s*Data Directory:\s*(.+)$', line):
            info['data_directory'] = m.group(1).strip() or None
        elif m := re.match(r'^\s*APK Path:\s*(.+)$', line):
            info['apk_path'] = m.group(1).strip() or None
        elif m := re.match(r'^\s*UID:\s*(.+)$', line):
            info['uid'] = m.group(1).strip() or None
        elif m := re.match(r'^\s*GID:\s*(.+)$', line):
            raw = m.group(1).strip()
            info['gid'] = re.findall(r'\d+', raw)
        elif m := re.match(r'^\s*Shared User ID:\s*(.+)$', line):
            val = m.group(1).strip()
            info['shared_user_id'] = val if val.lower() != 'null' else None
        elif m := re.match(r'^\s*Uses Permissions:\s*$', line):
            section = 'uses'
        elif m := re.match(r'^\s*Defines Permissions:\s*$', line):
            section = 'defines'
        elif line.strip().startswith('- ') and section:
            perm = line.strip()[2:].strip()
            if perm:
                if section == 'uses':
                    info['uses_permissions'].append(perm)
                else:
                    info['defines_permissions'].append(perm)
        elif line.strip() and not line.strip().startswith('-') and section and not re.match(r'^\s*\w+:', line):
            # New un-indented content ends the permission section.
            section = None
    return info


def _parse_attack_surface(text: str) -> dict:
    """Parse ``app.package.attacksurface <pkg>`` output."""
    surface: dict = {
        'activities_exported': 0,
        'broadcast_receivers_exported': 0,
        'content_providers_exported': 0,
        'services_exported': 0,
        'is_debuggable': False,
    }
    for line in text.splitlines():
        line = line.rstrip()
        if m := re.search(r'(\d+)\s+activities?\s+exported', line, re.IGNORECASE):
            surface['activities_exported'] = int(m.group(1))
        elif m := re.search(r'(\d+)\s+broadcast\s+receivers?\s+exported', line, re.IGNORECASE):
            surface['broadcast_receivers_exported'] = int(m.group(1))
        elif m := re.search(r'(\d+)\s+content\s+providers?\s+exported', line, re.IGNORECASE):
            surface['content_providers_exported'] = int(m.group(1))
        elif m := re.search(r'(\d+)\s+services?\s+exported', line, re.IGNORECASE):
            surface['services_exported'] = int(m.group(1))
        elif re.search(r'\bis\s+debuggable\b', line, re.IGNORECASE):
            surface['is_debuggable'] = True
    return surface


def _parse_component_list(text: str, component_label: str) -> list[dict]:
    """Generic parser for activity/service/broadcast component listings."""
    components: list[dict] = []
    current: Optional[dict] = None
    for line in text.splitlines():
        line = line.rstrip()
        if line.strip().startswith('Package:'):
            continue
        if not line.strip():
            continue
        if line.startswith('  ') and 'Permission:' in line:
            if current is not None:
                m = re.match(r'^\s*Permission:\s*(.*)$', line)
                if m:
                    perm = m.group(1).strip()
                    current['permission'] = None if perm.lower() == 'null' else perm
            continue
        # Component names are usually fully-qualified class names.
        if re.match(r'^\s+[a-zA-Z_][a-zA-Z0-9_\.$]*\s*$', line):
            current = {'name': line.strip(), 'permission': None}
            components.append(current)
        elif line.strip() and not line.strip().startswith('No matching'):
            # Fallback: any indented non-keyword line is a component name.
            if not any(k in line for k in ('Permission:', 'exported', 'Package:')):
                current = {'name': line.strip(), 'permission': None}
                components.append(current)
    return components


def _parse_provider_info(text: str) -> list[dict]:
    """Parse ``app.provider.info -a <pkg>`` output.

    drozer 3.x prints provider blocks starting with ``Authority:`` and then
    the class name under ``Content Provider:``. We therefore treat either key
    as the start of a new block.
    """
    providers: list[dict] = []
    current: Optional[dict] = None

    def _flush() -> None:
        nonlocal current
        if current is not None and (current.get('name') or current.get('authority')):
            providers.append(current)
            current = None

    for line in text.splitlines():
        line = line.rstrip()
        if not line.strip() or line.strip().startswith('Package:'):
            continue
        # Blank-line separators already handled by the previous check.
        if m := re.match(r'^\s*Authority:\s*(.*)$', line):
            _flush()
            current = {
                'name': None,
                'authority': m.group(1).strip() or None,
                'read_permission': None,
                'write_permission': None,
            }
        elif m := re.match(r'^\s*Content Provider:\s*(.*)$', line):
            if current is None:
                current = {
                    'name': None,
                    'authority': None,
                    'read_permission': None,
                    'write_permission': None,
                }
            current['name'] = m.group(1).strip() or None
        elif m := re.match(r'^\s*Read Permission:\s*(.*)$', line):
            if current is None:
                current = {
                    'name': None,
                    'authority': None,
                    'read_permission': None,
                    'write_permission': None,
                }
            val = m.group(1).strip()
            current['read_permission'] = None if val.lower() == 'null' else val
        elif m := re.match(r'^\s*Write Permission:\s*(.*)$', line):
            if current is None:
                current = {
                    'name': None,
                    'authority': None,
                    'read_permission': None,
                    'write_permission': None,
                }
            val = m.group(1).strip()
            current['write_permission'] = None if val.lower() == 'null' else val
    _flush()
    return providers


def _parse_package_list(text: str) -> list[str]:
    """Parse ``app.package.debuggable`` or similar package-list output."""
    packages: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('Package:') or 'debuggable' in line.lower():
            continue
        if re.match(r'^com\.|^org\.|^net\.|^io\.|^[^\s/]+$', line):
            packages.append(line)
    return packages


def _parse_scanner_output(text: str) -> list[dict]:
    """Generic parser for scanner module output (injection/traversal)."""
    findings: list[dict] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.lower().startswith('no') or 'not vulnerable' in line.lower():
            continue
        findings.append({'detail': line})
    return findings


def _map_findings_to_mastg(
    package_info: dict,
    attack_surface: dict,
    activities: list[dict],
    services: list[dict],
    receivers: list[dict],
    providers: list[dict],
    debuggable_apps: list[str],
    provider_injection: list[dict],
    provider_traversal: list[dict],
    package: str,
) -> dict[str, list[str]]:
    """Map drozer findings to OWASP MASTG test IDs."""
    mapping: dict[str, list[str]] = {}

    def add(mastg_id: str, item: str) -> None:
        if not item:
            return
        mapping.setdefault(mastg_id, []).append(item)

    # Permissions / least privilege.
    for perm in package_info.get('uses_permissions', []):
        add('MSTG-PLATFORM-1', f'Uses permission: {perm}')
    for perm in package_info.get('defines_permissions', []):
        add('MSTG-PLATFORM-1', f'Defines permission: {perm}')
    if package_info.get('shared_user_id'):
        add('MSTG-PLATFORM-1', f'Shared User ID: {package_info["shared_user_id"]}')
        add('MSTG-STORAGE-1', f'Shared User ID: {package_info["shared_user_id"]}')

    # Exported components = IPC attack surface.
    if attack_surface.get('activities_exported'):
        add('MSTG-PLATFORM-2', f'{attack_surface["activities_exported"]} exported activities')
    if attack_surface.get('services_exported'):
        add('MSTG-PLATFORM-2', f'{attack_surface["services_exported"]} exported services')
    if attack_surface.get('broadcast_receivers_exported'):
        add('MSTG-PLATFORM-2', f'{attack_surface["broadcast_receivers_exported"]} exported broadcast receivers')
    if attack_surface.get('content_providers_exported'):
        add('MSTG-PLATFORM-2', f'{attack_surface["content_providers_exported"]} exported content providers')

    for comp in activities:
        add('MSTG-PLATFORM-2', f'Exported activity: {comp["name"]}')
        if comp.get('permission'):
            add('MSTG-PLATFORM-1', f'Activity permission: {comp["name"]} -> {comp["permission"]}')
    for comp in services:
        add('MSTG-PLATFORM-2', f'Exported service: {comp["name"]}')
        if comp.get('permission'):
            add('MSTG-PLATFORM-1', f'Service permission: {comp["name"]} -> {comp["permission"]}')
    for comp in receivers:
        add('MSTG-PLATFORM-2', f'Exported broadcast receiver: {comp["name"]}')
        if comp.get('permission'):
            add('MSTG-PLATFORM-1', f'Receiver permission: {comp["name"]} -> {comp["permission"]}')
    for prov in providers:
        add('MSTG-PLATFORM-2', f'Exported provider: {prov["name"]} (authority: {prov.get("authority")})')
        if prov.get('read_permission'):
            add('MSTG-PLATFORM-1', f'Provider read permission: {prov["name"]} -> {prov["read_permission"]}')
        if prov.get('write_permission'):
            add('MSTG-PLATFORM-1', f'Provider write permission: {prov["name"]} -> {prov["write_permission"]}')

    # Debuggable = anti-debugging / resilience / code quality.
    if attack_surface.get('is_debuggable'):
        add('MSTG-RESILIENCE-2', f'Package {package} is debuggable')
        add('MSTG-CODE-1', f'Package {package} is debuggable')
    for dbg_pkg in debuggable_apps:
        if dbg_pkg == package:
            add('MSTG-RESILIENCE-2', f'Package {package} is debuggable')
            add('MSTG-CODE-1', f'Package {package} is debuggable')

    # Provider injection / traversal.
    for item in provider_injection:
        add('MSTG-PLATFORM-2', f'Provider injection: {item.get("detail", "")}')
    for item in provider_traversal:
        add('MSTG-PLATFORM-2', f'Provider path traversal: {item.get("detail", "")}')

    # Sort and dedupe.
    return {k: sorted(set(v)) for k, v in mapping.items()}


def _build_report(
    package: str,
    drozer_version: Optional[str],
    agent_package: Optional[str],
    port: int,
    modules: list[str],
    findings: dict,
    mastg_mapping: dict[str, list[str]],
    raw_outputs: dict[str, str],
    errors: list[str],
) -> dict:
    return {
        'package': package,
        'drozer_version': drozer_version,
        'agent_package': agent_package,
        'port': port,
        'modules_run': modules,
        'findings': findings,
        'mastg_mapping': mastg_mapping,
        'raw_outputs': raw_outputs,
        'errors': errors,
    }


def _save_report(report: dict, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_pkg = re.sub(r'[^\w.]', '_', report['package'])
    path = output_dir / f'{safe_pkg}_drozer_report.json'
    path.write_text(json.dumps(report, indent=2), encoding='utf-8')
    logger.info('drozer report saved: %s', path)
    return path


def _extract_module_name(module_cmd: str) -> str:
    """Return a safe key for the raw-outputs dict."""
    return re.sub(r'[^\w\-]', '_', module_cmd.split()[0])


def run_drozer_analysis(
    package: str,
    device: Optional[str],
    port: int,
    modules: list[str],
    agent_apk: Optional[Path],
    output_dir: Path,
    drozer_exe: Optional[Path],
    python_exe: Path,
    module_timeout: int,
) -> Path:
    drozer_exe = drozer_exe or _which('drozer')
    if not drozer_exe:
        raise RuntimeError(
            'drozer command not found in PATH. Install it with:\n'
            '  pipx install drozer\n'
            'or:\n'
            '  pip install drozer'
        )

    drozer_version = _get_drozer_version(python_exe)
    if drozer_version:
        logger.info('drozer client version: %s', drozer_version)

    agent_package = _get_agent_package(device)
    if agent_apk and not agent_package:
        _install_agent_apk(device, agent_apk)
        agent_package = _get_agent_package(device)
    if not agent_package:
        raise RuntimeError(
            'drozer Agent is not installed on the device. '
            'Download it from https://github.com/ReversecLabs/drozer-agent/releases/latest '
            'and install with: adb install drozer-agent.apk'
        )
    logger.info('drozer agent package detected: %s', agent_package)

    _setup_port_forward(device, port)
    try:
        if not _check_connectivity(drozer_exe, port):
            raise RuntimeError(
                f'Could not connect to drozer Agent on 127.0.0.1:{port}. '
                'Ensure the Agent app is open and the Embedded Server is enabled.'
            )
        logger.info('drozer console connected on port %s', port)

        findings: dict = {}
        raw_outputs: dict[str, str] = {}
        errors: list[str] = []

        package_info: dict = {}
        attack_surface: dict = {}
        activities: list[dict] = []
        services: list[dict] = []
        receivers: list[dict] = []
        providers: list[dict] = []
        debuggable_apps: list[str] = []
        provider_injection: list[dict] = []
        provider_traversal: list[dict] = []

        for module_template in modules:
            module_cmd = module_template.format(package=package)
            module_key = _extract_module_name(module_cmd)
            logger.info('Running drozer module: %s', module_cmd)
            try:
                rc, stdout, stderr = _run_module(drozer_exe, port, module_cmd, module_timeout)
                cleaned = _clean_output(stdout)
                raw_outputs[module_key] = cleaned
                if rc != 0:
                    err = f'Module {module_cmd} exited with {rc}: {stderr.strip()}'
                    logger.warning(err)
                    errors.append(err)
                    continue

                if module_key == 'app_package_info':
                    package_info = _parse_package_info(cleaned)
                    findings['package_info'] = package_info
                elif module_key == 'app_package_attacksurface':
                    attack_surface = _parse_attack_surface(cleaned)
                    findings['attack_surface'] = attack_surface
                elif module_key == 'app_activity_info':
                    activities = _parse_component_list(cleaned, 'activity')
                    findings['exported_activities'] = activities
                elif module_key == 'app_service_info':
                    services = _parse_component_list(cleaned, 'service')
                    findings['exported_services'] = services
                elif module_key == 'app_broadcast_info':
                    receivers = _parse_component_list(cleaned, 'receiver')
                    findings['exported_receivers'] = receivers
                elif module_key == 'app_provider_info':
                    providers = _parse_provider_info(cleaned)
                    findings['exported_providers'] = providers
                elif module_key == 'app_package_debuggable':
                    debuggable_apps = _parse_package_list(cleaned)
                    findings['debuggable_apps'] = debuggable_apps
                elif module_key == 'scanner_provider_injection':
                    provider_injection = _parse_scanner_output(cleaned)
                    findings['provider_injection'] = provider_injection
                elif module_key == 'scanner_provider_traversal':
                    provider_traversal = _parse_scanner_output(cleaned)
                    findings['provider_traversal'] = provider_traversal
                else:
                    findings[module_key] = cleaned
            except Exception as exc:
                err = f'Module {module_cmd} failed: {exc}'
                logger.exception(err)
                errors.append(err)

        mastg_mapping = _map_findings_to_mastg(
            package_info,
            attack_surface,
            activities,
            services,
            receivers,
            providers,
            debuggable_apps,
            provider_injection,
            provider_traversal,
            package,
        )

        report = _build_report(
            package=package,
            drozer_version=drozer_version,
            agent_package=agent_package,
            port=port,
            modules=modules,
            findings=findings,
            mastg_mapping=mastg_mapping,
            raw_outputs=raw_outputs,
            errors=errors,
        )
        return _save_report(report, output_dir)
    finally:
        _remove_port_forward(device, port)


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Run drozer attack-surface modules against an Android package and produce a structured JSON report.',
    )
    parser.add_argument(
        '-p', '--package',
        required=True,
        help='Target Android package name.',
    )
    parser.add_argument(
        '-d', '--device',
        default=None,
        help='adb device serial. Uses the default USB device if omitted.',
    )
    parser.add_argument(
        '--port',
        type=int,
        default=DEFAULT_PORT,
        help=f'drozer Agent embedded server port. Default: {DEFAULT_PORT}',
    )
    parser.add_argument(
        '--modules',
        type=str,
        default=','.join(DEFAULT_MODULES),
        help=f'Comma-separated drozer module templates. "{{package}}" is substituted. Default includes the standard baseline.',
    )
    parser.add_argument(
        '--agent-apk',
        type=Path,
        default=None,
        help='Optional path to the drozer Agent APK to install before running.',
    )
    parser.add_argument(
        '--agent-package',
        type=str,
        default=None,
        help='Expected drozer Agent package name. If omitted, known names are tried.',
    )
    parser.add_argument(
        '-o', '--output-dir',
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help=f'Output directory. Default: {DEFAULT_OUTPUT_DIR}',
    )
    parser.add_argument(
        '--drozer-exe',
        type=Path,
        default=None,
        help='Path to the drozer executable. Searches PATH if omitted.',
    )
    parser.add_argument(
        '--python-exe',
        type=Path,
        default=Path(sys.executable),
        help='Python interpreter used to import drozer for version detection. Default: sys.executable',
    )
    parser.add_argument(
        '--module-timeout',
        type=int,
        default=120,
        help='Per-module timeout in seconds. Default: 120',
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging.',
    )
    args = parser.parse_args()

    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    )

    if args.agent_package:
        global KNOWN_AGENT_PACKAGES
        KNOWN_AGENT_PACKAGES = [args.agent_package] + KNOWN_AGENT_PACKAGES

    modules = [m.strip() for m in args.modules.split(',') if m.strip()]

    try:
        report_path = run_drozer_analysis(
            package=args.package,
            device=args.device,
            port=args.port,
            modules=modules,
            agent_apk=args.agent_apk,
            output_dir=args.output_dir,
            drozer_exe=args.drozer_exe,
            python_exe=args.python_exe,
            module_timeout=args.module_timeout,
        )
        print(f'DROZER_JSON_PATH={report_path}')
    except Exception:
        logger.exception('drozer analysis failed')
        return 1

    return 0


if __name__ == '__main__':
    sys.exit(main())
