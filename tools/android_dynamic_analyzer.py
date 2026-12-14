#!/usr/bin/env python3
"""Standalone Android dynamic analyzer.

This module replicates the most useful MobSF dynamic-analysis checks without
requiring the MobSF server. It runs an APK on a rooted Android device/emulator,
uses Frida to hook runtime APIs, and optionally exercises exported activities.

Prerequisites:
  * adb on PATH
  * frida Python package installed (`pip install frida frida-tools`)
  * frida-server running as root on the device, or pass --frida-server to push/start it
  * the device/emulator configured in `~/.MobSF/config.py` ANALYZER_IDENTIFIER
    OR reachable via `adb -s <serial>` / default adb

Output:
  * A JSON report whose schema is compatible with tools/mobsf_dynamic_mastg_mapper.py
  * A Markdown triage report

Usage:
    python tools/android_dynamic_analyzer.py -f app.apk --duration 60 --activity-test
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Optional

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent.parent / 'tmp' / 'dynamic-analyzer-reports'
DEFAULT_DURATION = 60
DEFAULT_JAVA_RETRY_COUNT = 3
DEFAULT_JAVA_RETRY_DELAY = 2

# Compiled Frida agent (includes the Frida CLI's bundled Java bridge for Frida 17+).
COMPILED_AGENT_PATH = Path(__file__).resolve().parent.parent / 'agent' / '_agent.js'

# Optional SSL pinning bypass companion module. Prepended to the compiled agent
# so it shares the same injected Java bridge; see ref/Android_Dynamic_SSL_Pinning_Bypass.md.
SSL_BYPASS_SCRIPT_PATH = Path(__file__).resolve().parent / 'ssl_pinning_bypass.js'

logger = logging.getLogger('android_dynamic_analyzer')

# Common tracker / analytics domains used to flag privacy-relevant traffic.
TRACKER_DOMAINS = {
    'google-analytics.com', 'googletagmanager.com', 'firebase.google.com',
    'firebaseio.com', 'crashlytics.com', 'crashlyticsreports-pa.googleapis.com',
    'firebaselogging-pa.googleapis.com', 'adjust.com', 'appsflyer.com',
    'mixpanel.com', 'segment.io', 'segment.com', 'branch.io', 'app-measurement.com',
    'facebook.com', 'graph.facebook.com', 'webengage.com', 'urbairship.com',
    'amplitude.com', 'count.ly', 'mopub.com', 'flurry.com', 'telemetry',
    'analytics', 'tracker', 'metrics',
}


# adb/device primitives live in adb_helpers.py (C1 modular split).
from adb_helpers import (  # noqa: E402
    _which,
    _run,
    _adb_base,
    _get_frida_server_version,
    _adb_shell,
    _adb_root,
    _frida_server_running,
    _start_frida_server,
    _apk_md5,
)

def _manifest_cache_dir() -> Path:
    """Return a persistent directory for cached decoded manifests."""
    cache = Path(os.environ.get('DYNAMIC_MANIFEST_CACHE_DIR', tempfile.gettempdir())) / 'mobile_manifest_cache'
    cache.mkdir(parents=True, exist_ok=True)
    return cache


def _extract_manifest_field(
    apk_path: Path,
    field: str,
    cache_dir: Optional[Path] = None,
) -> Optional[str]:
    """Extract a simple string field from the decoded AndroidManifest.xml.

    Uses a persistent per-APK manifest cache so repeated pipeline runs do not
    have to re-decode the manifest with apktool.
    """
    if cache_dir is None:
        cache_dir = _manifest_cache_dir()
    manifest_cache = cache_dir / _apk_md5(apk_path) / 'AndroidManifest.xml'

    def _parse(text: str) -> Optional[str]:
        if field == 'package':
            m = re.search(r'<manifest[^>]*\spackage="([^"]+)"', text)
            return m.group(1) if m else None
        if field == 'launchable-activity':
            m = re.search(
                r'<activity[^>]*android:name="([^"]+)"[^>]*>[^<]*<intent-filter>[^<]*<action[^>]*android:name="android\.intent\.action\.MAIN"',
                text,
                re.DOTALL,
            )
            return m.group(1) if m else None
        return None

    if manifest_cache.exists():
        return _parse(manifest_cache.read_text(encoding='utf-8', errors='replace'))

    # Fast path: try aapt if available.
    aapt = _which('aapt')
    if aapt:
        try:
            out = _run([str(aapt), 'dump', 'badging', str(apk_path)], timeout=30).stdout
            for line in out.splitlines():
                if field == 'package' and line.startswith('package:'):
                    m = re.search(r"name='([^']+)'", line)
                    return m.group(1) if m else None
                if field == 'launchable-activity' and line.startswith('launchable-activity:'):
                    m = re.search(r"name='([^']+)'", line)
                    return m.group(1) if m else None
        except Exception:
            pass

    # Fallback: decode just the manifest with apktool, cache it, and regex it.
    apktool = _which('apktool')
    if not apktool:
        raise RuntimeError('aapt or apktool is required to read the APK manifest')
    tmpdir = Path(tempfile.mkdtemp(prefix='dyn_manifest_'))
    try:
        _run([str(apktool), 'd', '-s', '-f', '-o', str(tmpdir), str(apk_path)], timeout=120)
        manifest = tmpdir / 'AndroidManifest.xml'
        if manifest.exists():
            text = manifest.read_text(encoding='utf-8', errors='replace')
            manifest_cache.parent.mkdir(parents=True, exist_ok=True)
            manifest_cache.write_text(text, encoding='utf-8')
            return _parse(text)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    return None


def _get_package(apk_path: Path, cache_dir: Optional[Path] = None) -> str:
    pkg = _extract_manifest_field(apk_path, 'package', cache_dir)
    if not pkg:
        raise RuntimeError(f'Could not determine package name for {apk_path}')
    return pkg


def _get_exported_activities(package: str, device: Optional[str]) -> list[str]:
    """Parse the Activity Resolver Table from `dumpsys package` for exported activities."""
    try:
        out = _adb_shell(device, ['dumpsys', 'package', package], timeout=30)
    except subprocess.CalledProcessError:
        return []

    # Restrict parsing to the Activity Resolver Table section.
    activity_section = ''
    in_activity_section = False
    for line in out.splitlines():
        if line.strip().startswith('Activity Resolver Table:'):
            in_activity_section = True
            continue
        if in_activity_section and 'Resolver Table:' in line:
            break
        if in_activity_section:
            activity_section += line + '\n'

    activities: list[str] = []
    seen = set()
    # Lines like:  <hex> com.pkg/.ActivityName filter <hex>
    # Class names may contain $ for inner classes.
    for line in activity_section.splitlines():
        mm = re.search(r'\b' + re.escape(package) + r'(/[\w.$]+)\s+filter\b', line)
        if mm:
            act = package + mm.group(1)
            if act not in seen:
                seen.add(act)
                activities.append(act)

    # Normalize short names to fully-qualified component names.
    result: list[str] = []
    for act in activities:
        if act.startswith('.'):
            act = package + act
        elif '/' not in act:
            act = package + '/' + act
        result.append(act)
    return result


def _get_package_dump_info(package: str, device: Optional[str]) -> dict:
    """Parse `dumpsys package <pkg>` for runtime permissions and exported components."""
    info: dict = {
        'version': {},
        'requested_permissions': [],
        'granted_permissions': [],
        'exported_activities': [],
        'content_providers': [],
        'exported_receivers': [],
        'warnings': [],
    }
    try:
        out = _adb_shell(device, ['dumpsys', 'package', package], timeout=30)
    except subprocess.CalledProcessError as exc:
        info['warnings'].append(f'dumpsys package failed: {exc.stderr or exc.stdout}')
        return info

    # Basic version / path metadata
    for line in out.splitlines():
        m = re.search(r'versionCode=(\d+)', line)
        if m:
            info['version']['versionCode'] = int(m.group(1))
        m = re.search(r'versionName=([^\s]+)', line)
        if m:
            info['version']['versionName'] = m.group(1)
        if 'codePath=' in line:
            info['version']['codePath'] = line.split('codePath=')[-1].strip()
        if 'dataDir=' in line:
            info['version']['dataDir'] = line.split('dataDir=')[-1].strip()

    sections = {
        'requested permissions:': 'requested_permissions',
        'install permissions:': 'granted_permissions',
        'runtime permissions:': 'granted_permissions',
    }
    current_section: Optional[str] = None
    for line in out.splitlines():
        stripped = line.strip()
        lower = stripped.lower()
        # Section headers
        if lower in sections:
            current_section = sections[lower]
            continue
        if lower.startswith('permission [') or lower.startswith('packages:'):
            current_section = None
            continue
        if current_section and stripped:
            # Lines look like:   android.permission.INTERNET: granted=true
            perm = stripped.split(':')[0].strip()
            if perm.startswith('android.permission.') or perm.startswith('com.'):
                info[current_section].append(perm)

    # Exported activities already handled elsewhere, but include them for completeness.
    info['exported_activities'] = _get_exported_activities(package, device)

    # ContentProvider Authorities
    in_providers = False
    for line in out.splitlines():
        if line.strip().startswith('ContentProvider Authorities:'):
            in_providers = True
            continue
        if in_providers:
            if not line.startswith('  [') and line.strip() and not line.startswith('    '):
                in_providers = False
                continue
            m = re.match(r'\s+\[([^\]]+)\]:', line)
            if m:
                info['content_providers'].append(m.group(1))

    # Exported receivers (Receiver Resolver Table)
    in_receiver_table = False
    current_receiver: Optional[str] = None
    for line in out.splitlines():
        if 'Receiver Resolver Table:' in line:
            in_receiver_table = True
            continue
        if in_receiver_table and (line.strip() == '' or 'Resolver Table:' in line and 'Receiver' not in line):
            if line.strip() == '':
                in_receiver_table = False
            continue
        if in_receiver_table:
            m = re.search(r'\b' + re.escape(package) + r'(/[\w.$]+)\s+filter\b', line)
            if m:
                current_receiver = package + m.group(1)
            if current_receiver and 'Action:' in line:
                info['exported_receivers'].append(f"{current_receiver} -> {line.split('Action:')[-1].strip().strip('\"')}")

    return info


def _install_apk(apk_path: Path, device: Optional[str]) -> None:
    logger.info('Installing %s', apk_path.name)
    _run(_adb_base(device) + ['install', '-r', '-d', str(apk_path)], timeout=180)
    logger.info('Installation complete')


def _launch_main_activity(package: str, device: Optional[str]) -> None:
    logger.info('Launching main activity for %s', package)
    _adb_shell(device, ['monkey', '-p', package, '-c', 'android.intent.category.LAUNCHER', '1'], timeout=30)
    time.sleep(2)


def _run_activity_tester(package: str, activities: list[str], device: Optional[str]) -> list[dict]:
    """Start each exported activity and record any issues."""
    if not activities:
        logger.info('No exported activities found to exercise')
        return []
    logger.info('Activity tester: exercising %d exported activities', len(activities))
    results: list[dict] = []
    for comp in activities:
        try:
            _adb_shell(device, ['am', 'start', '-n', comp, '--es', 'mobsf_test', 'true'], timeout=10)
            results.append({'activity': comp, 'status': 'started'})
            time.sleep(1)
        except subprocess.CalledProcessError as exc:
            logger.warning('Could not start %s: %s', comp, exc.stderr or '')
            results.append({'activity': comp, 'status': 'failed', 'error': exc.stderr or ''})
        except subprocess.TimeoutExpired as exc:
            logger.warning('Timeout starting %s', comp)
            results.append({'activity': comp, 'status': 'failed', 'error': 'timeout'})
    return results


def _get_process_pid(package: str, device: Optional[str]) -> Optional[int]:
    try:
        out = _adb_shell(device, ['pidof', package], timeout=10).strip()
        if out and out.isdigit():
            return int(out)
    except subprocess.CalledProcessError:
        pass
    # pidof can be missing on some devices; fall back to ps.
    try:
        out = _adb_shell(device, ['ps', '-A'], timeout=10)
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 9 and package in parts[-1]:
                try:
                    return int(parts[1])
                except ValueError:
                    continue
    except subprocess.CalledProcessError:
        pass
    return None


def _capture_logcat(package: str, device: Optional[str]) -> dict:
    """Capture the device log buffer and extract package-related entries and URLs."""
    result: dict = {
        'url_hits': [],
        'domain_hits': [],
        'package_lines': 0,
        'ssl_lines': 0,
        'error_lines': 0,
        'samples': [],
    }
    try:
        out = _adb_shell(device, ['logcat', '-d', '-v', 'threadtime'], timeout=60)
    except subprocess.CalledProcessError as exc:
        result['samples'].append(f'logcat failed: {exc.stderr or exc.stdout}')
        return result

    url_re = re.compile(r'https?://[^\s<>\"\'\]\)]+', re.IGNORECASE)
    domain_re = re.compile(r'\b(?:[a-z0-9-]+\.)+[a-z]{2,}\b', re.IGNORECASE)

    for line in out.splitlines():
        if package in line:
            result['package_lines'] += 1
            # Keep a few short package lines for triage.
            if len(line) < 250 and len(result['samples']) < 10:
                result['samples'].append(line)
        lower = line.lower()
        if 'ssl' in lower or 'tls' in lower or 'certificate' in lower:
            result['ssl_lines'] += 1
        if 'exception' in lower or 'fatal' in lower or 'error' in lower:
            result['error_lines'] += 1
        for m in url_re.finditer(line):
            url = m.group(0)
            if url not in result['url_hits']:
                result['url_hits'].append(url)
        for m in domain_re.finditer(line):
            dom = m.group(0).lower()
            if dom not in result['domain_hits'] and not dom.endswith(('.apk', '.so', '.xml')):
                result['domain_hits'].append(dom)

    return result


def _parse_proc_tcp6_remote(hex_addr: str) -> str:
    """Parse an IPv6 address from /proc/net/tcp6 and detect IPv4-mapped/compat addresses."""
    # /proc/net/tcp6 displays 32 hex chars as four little-endian 32-bit words,
    # so the byte order in the string differs from the in-memory sockaddr layout.
    if len(hex_addr) != 32:
        return f'[{hex_addr}]'

    groups = [hex_addr[i:i + 8] for i in range(0, 32, 8)]
    # Reverse each 8-char little-endian word to get the true network-order bytes.
    addr_bytes = b''.join(bytes.fromhex(g)[::-1] for g in groups)
    if len(addr_bytes) != 16:
        return f'[{hex_addr}]'

    # IPv4-mapped: ::ffff:x.x.x.x  -> 10 zero bytes + ff ff + IPv4
    if addr_bytes[:10] == b'\x00' * 10 and addr_bytes[10:12] == b'\xff\xff':
        return '.'.join(str(b) for b in addr_bytes[12:16])
    # IPv4-compatible: ::x.x.x.x -> 12 zero bytes + IPv4
    if addr_bytes[:12] == b'\x00' * 12 and any(addr_bytes[12:16]):
        return '.'.join(str(b) for b in addr_bytes[12:16])

    # Build compact IPv6 representation from network-order bytes.
    parts = []
    for i in range(0, 16, 2):
        word = (addr_bytes[i] << 8) | addr_bytes[i + 1]
        parts.append(f'{word:04x}')
    return '[' + ':'.join(parts) + ']'


_LOCAL_IPS = {
    '0.0.0.0',
    '127.0.0.1',
    '[::]',
    '[::1]',
    '[::ffff:127.0.0.1]',
    '[0000:0000:0000:0000:0000:0000:0000:0000]',
    '[0000:0000:0000:0000:0000:0000:0000:0001]',
}


def _capture_network_sockets(pid: int, device: Optional[str]) -> list[dict]:
    """Read /proc/<pid>/net/tcp and /proc/<pid>/net/tcp6 for remote endpoints."""
    endpoints: list[dict] = []
    seen = set()
    for proto in ['tcp', 'tcp6']:
        try:
            out = _adb_shell(device, ['cat', f'/proc/{pid}/net/{proto}'], timeout=10)
        except subprocess.CalledProcessError:
            continue
        for line in out.splitlines()[1:]:
            parts = line.split()
            if len(parts) < 4:
                continue
            local, rem = parts[1], parts[2]
            if rem in seen:
                continue
            seen.add(rem)
            try:
                ip_hex, port_hex = rem.split(':')
                if proto == 'tcp6' and len(ip_hex) == 32:
                    ip_repr = _parse_proc_tcp6_remote(ip_hex)
                else:
                    ip_int = int(ip_hex, 16)
                    ip_repr = '.'.join(str((ip_int >> (8 * i)) & 0xFF) for i in range(4))
                port = int(port_hex, 16)
            except Exception:
                ip_repr = rem
                port = 0
            if ip_repr in _LOCAL_IPS:
                continue  # skip 0.0.0.0 / 127.0.0.1 / :: / ::1
            endpoints.append({'proto': proto, 'remote': rem, 'ip': ip_repr, 'port': port})
    return endpoints


def _domain_from_url(url: str) -> Optional[str]:
    try:
        m = re.search(r'://([^/:]+)', url)
        return m.group(1).lower() if m else None
    except Exception:
        return None


def _is_tracker_domain(domain: str) -> bool:
    domain = domain.lower()
    return any(t in domain for t in TRACKER_DOMAINS)


def _summarize_bypass(bypass_events: list[dict]) -> dict:
    """Reduce raw ssl_pinning_bypass.js events into a MASTG-NETWORK-4 verdict.

    The module emits one event per distinct hook (plus ``installed`` and
    ``unavailable`` sentinels). A bypass that actually *fired* proves the app
    relies on that pinning mechanism, which is what matters for reporting.
    """
    if not bypass_events:
        return {
            'enabled': False,
            'fired': [],
            'installed': [],
            'not_present': [],
            'bridge_unavailable': False,
            'verdict': 'not_run',
        }

    fired: list[str] = []
    installed: list[str] = []
    not_present: list[str] = []
    bridge_unavailable = False

    for ev in bypass_events:
        hook = ev.get('hook', '')
        status = ev.get('status', '')
        if hook == 'java_bridge' and status == 'unavailable':
            bridge_unavailable = True
        elif hook == 'ssl_pinning_bypass' and status == 'installed':
            installed.append(ev.get('target') or 'all hook groups')
        elif status == 'active':
            label = ev.get('target') or hook
            if label not in fired:
                fired.append(label)
        elif status == 'patched':
            label = ev.get('target') or hook
            if label not in fired:
                fired.append(label)
        elif status == 'not_present':
            not_present.append(hook)

    if bridge_unavailable:
        verdict = 'java_bridge_unavailable'
    elif fired:
        verdict = 'bypass_effective'
    elif installed:
        verdict = 'hooks_installed_no_traffic'
    else:
        verdict = 'no_pinning_observed'

    return {
        'enabled': True,
        'fired': sorted(set(fired)),
        'installed': installed,
        'not_present': sorted(set(not_present)),
        'bridge_unavailable': bridge_unavailable,
        'verdict': verdict,
    }


def _build_report(
    messages: list[dict],
    package: str,
    activity_results: list[dict],
    package_dump: dict,
    logcat_info: dict,
    network_sockets: list[dict],
) -> dict:
    """Convert raw Frida messages into a MobSF-compatible dynamic report."""
    urls: set[str] = set()
    domains: dict[str, dict[str, str]] = {}
    files: list[dict] = []
    tls_tests: dict[str, str] = {}
    trackers: list[dict] = []
    apimon: dict[str, list[str]] = {}
    droidmon: dict[str, list[str]] = {}
    frida_logs: list[str] = []
    native_net: dict[str, list[str]] = {'dns': [], 'connect': []}
    java_available: Optional[bool] = None
    java_diagnostics: dict = {}
    bypass_events: list[dict] = []

    file_seen: set[tuple[str, str, str]] = set()

    for msg in messages:
        t = msg.get('t')
        d = msg.get('d') or {}
        if t == 'url':
            url = d.get('url', '')
            if url and url not in urls:
                urls.add(url)
                dom = _domain_from_url(url)
                if dom:
                    domains.setdefault(dom, {'bad': 'no'})
                    if _is_tracker_domain(dom):
                        trackers.append({'name': f'Tracker domain: {dom}', 'url': url})
        elif t == 'file':
            typ = d.get('type', 'others')
            path = d.get('file', '')
            key = (typ, path, '')
            if key not in file_seen:
                file_seen.add(key)
                files.append({'type': typ, 'file': path})
        elif t == 'tls':
            tls_tests[d.get('test', 'unknown')] = d.get('result', '')
        elif t == 'apimon':
            api = d.get('api', 'unknown')
            detail = d.get('detail', '')
            apimon.setdefault(api, []).append(detail)
        elif t == 'droidmon':
            cat = d.get('category', 'behavior')
            key = d.get('key', '')
            droidmon.setdefault(cat, []).append(key)
        elif t == 'frida_logs':
            frida_logs.append(d.get('message', ''))
        elif t == 'bypass':
            bypass_events.append({
                'hook': d.get('hook', ''),
                'target': d.get('target', ''),
                'status': d.get('status', ''),
            })
        elif t == 'java_status':
            java_available = d.get('available') or d.get('javaAvailable')
            java_diagnostics = d
        elif t == 'native_net':
            sub = d.get('type')
            if sub == 'dns':
                host = d.get('host', '')
                if host and host not in native_net['dns']:
                    native_net['dns'].append(host)
                    domains.setdefault(host, {'bad': 'no'})
                    if _is_tracker_domain(host):
                        trackers.append({'name': f'Tracker domain: {host}', 'url': host})
            elif sub == 'connect':
                ep = f"{d.get('ip')}:{d.get('port')}"
                if ep not in native_net['connect']:
                    native_net['connect'].append(ep)

    # Add activity-tester events to droidmon/behavior for traceability.
    if activity_results:
        droidmon.setdefault('activity_tester', []).extend(
            f"{r['activity']} -> {r['status']}" for r in activity_results
        )

    # Merge URLs found in logcat into the main URL/domain sets.
    for url in logcat_info.get('url_hits', []):
        if url and url not in urls:
            urls.add(url)
            dom = _domain_from_url(url)
            if dom:
                domains.setdefault(dom, {'bad': 'no'})
                if _is_tracker_domain(dom):
                    trackers.append({'name': f'Tracker domain: {dom}', 'url': url})

    return {
        'package': package,
        'java_available': java_available,
        'java_diagnostics': java_diagnostics,
        'urls': sorted(urls),
        'domains': domains,
        'files': files,
        'tls_tests': tls_tests,
        'trackers': {'trackers': trackers},
        'apimon': apimon,
        'droidmon': droidmon,
        'frida_logs': {'messages': frida_logs},
        'native_net': native_net,
        'package_dump': package_dump,
        'logcat': logcat_info,
        'network_sockets': network_sockets,
        'ssl_bypass': _summarize_bypass(bypass_events),
    }


def _save_reports(report: dict, app_name: str, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    safe = ''.join(c if c.isalnum() or c in ' ._-' else '_' for c in app_name)
    base = f'{safe}_{report.get("package", "unknown")}_dynamic'

    json_path = output_dir / f'{base}.json'
    json_path.write_text(json.dumps(report, indent=2), encoding='utf-8')

    md_path = output_dir / f'{base}.md'
    diag = report.get('java_diagnostics', {})
    if diag.get('javaUndefined'):
        java_reason = 'Java object is undefined'
    elif report.get('java_available'):
        java_reason = f'Java.available is true (error={diag.get("javaError") or "none"})'
    else:
        java_reason = f'Java.available is false ({diag.get("javaError") or "no error"})'
    java_unavailable_note = ''
    if report.get('java_available') is False:
        java_unavailable_note = (
            '\n\n> **Warning:** Java-level hooks (URL, HttpURLConnection, crypto, storage, IPC, WebView) '
            'did not activate because the Frida Java bridge is unavailable in the target process. '
            f'Reason: {java_reason}. Native hooks and logcat are still collected as fallback.'
        )

    lines = [
        '# Standalone Dynamic Analysis Report',
        '',
        f'**Package:** `{report.get("package")}`',
        f'**Java bridge available:** `{report.get("java_available")}`',
        f'**Runtime platform:** `{diag.get("platform", "unknown")}`',
        f'**Runtime architecture:** `{diag.get("arch", "unknown")}`',
        f'**Frida version:** `{diag.get("fridaVersion", "unknown")}`',
        f'**Java bridge reason:** `{java_reason}`',
        f'**URLs observed:** {len(report.get("urls", []))}',
        f'**Domains observed:** {len(report.get("domains", {}))}',
        f'**Files/Storage events:** {len(report.get("files", []))}',
        f'**TLS events:** {len(report.get("tls_tests", {}))}',
        f'**Trackers flagged:** {len(report.get("trackers", {}).get("trackers", []))}',
        f'**Native network endpoints:** {len(report.get("native_net", {}).get("connect", []))}',
        f'**Logcat package lines:** {report.get("logcat", {}).get("package_lines", 0)}',
        java_unavailable_note,
        '',
        '## URLs',
    ]
    for url in report.get('urls', []):
        lines.append(f'- `{url}`')
    lines.extend(['', '## Domains'])
    for dom in sorted(report.get('domains', {}).keys()):
        lines.append(f'- `{dom}`')
    lines.extend(['', '## Native network (fallback)'])
    for ep in report.get('native_net', {}).get('connect', []):
        lines.append(f'- `{ep}`')
    lines.extend(['', '## Network sockets captured'])
    for ep in report.get('network_sockets', [])[:20]:
        lines.append(f'- `{ep["ip"]}:{ep["port"]}` ({ep["proto"]})')
    lines.extend(['', '## Storage / File events'])
    for f in report.get('files', []):
        lines.append(f'- `{f.get("type")}`: `{f.get("file")}`')
    lines.extend(['', '## TLS / Certificate events'])
    for test, result in report.get('tls_tests', {}).items():
        lines.append(f'- `{test}`: `{result}`')

    lines.extend(['', '## SSL pinning bypass (MASTG-NETWORK-4)'])
    bp = report.get('ssl_bypass', {})
    if not bp.get('enabled'):
        lines.append('- Bypass module not enabled (`--ssl-bypass` not passed).')
    elif bp.get('bridge_unavailable'):
        lines.append('- **Bypass did not run:** the Frida Java bridge was unavailable in the target process.')
    else:
        lines.append(f'- **Verdict:** `{bp.get("verdict")}`')
        lines.append(f'- **Hook groups installed:** {len(bp.get("installed", []))}')
        fired = bp.get('fired', [])
        if fired:
            lines.append(f'- **Pinning bypassed at runtime ({len(fired)}):**')
            for item in fired:
                lines.append(f'  - `{item}`')
        else:
            lines.append('- No pinning hook fired — the app may not pin, or traffic was not generated.')
        absent = bp.get('not_present', [])
        if absent:
            lines.append(f'- **Libraries not present ({len(absent)}):** {", ".join(f"`{a}`" for a in absent[:12])}')
    lines.extend(['', '## API Monitor'])
    for api, details in report.get('apimon', {}).items():
        lines.append(f'- `{api}` ({len(details)} calls)')
    lines.extend(['', '## Droidmon / Behavior events'])
    for cat, items in report.get('droidmon', {}).items():
        lines.append(f'- **{cat}**: {len(items)} events')
    lines.extend(['', '## Runtime package dump'])
    dump = report.get('package_dump', {})
    lines.append(f'- **Version:** `{dump.get("version", {})}`')
    lines.append(f'- **Exported activities:** {len(dump.get("exported_activities", []))}')
    for act in dump.get('exported_activities', []):
        lines.append(f'  - `{act}`')
    lines.append(f'- **Content providers:** {len(dump.get("content_providers", []))}')
    for prov in dump.get('content_providers', []):
        lines.append(f'  - `{prov}`')
    lines.append(f'- **Granted permissions:** {len(dump.get("granted_permissions", []))}')
    lines.extend(['', '## Logcat samples'])
    for sample in report.get('logcat', {}).get('samples', [])[:10]:
        lines.append(f'- {sample}')
    md_path.write_text('\n'.join(lines), encoding='utf-8')

    return json_path, md_path


def _find_java_status(messages: list[dict]) -> Optional[dict]:
    """Return the most recent java_status message, if any."""
    status: Optional[dict] = None
    for msg in messages:
        if msg.get('t') == 'java_status':
            status = msg.get('d') or {}
    return status


def _run_frida_session(
    package: str,
    device_id: Optional[str],
    duration: int,
    agent_source: str,
    pid: Optional[int] = None,
    monkey_events: int = 0,
    spawn: bool = False,
    java_retry_count: int = DEFAULT_JAVA_RETRY_COUNT,
    java_retry_delay: int = DEFAULT_JAVA_RETRY_DELAY,
) -> list[dict]:
    """Attach (or spawn) the target app with Frida, load the compiled agent, and collect events.

    If the agent reports Java.available=false immediately after spawning, retry the
    spawn up to java_retry_count times with java_retry_delay seconds between attempts.
    Native hooks remain installed regardless so that networking/storage data is still
    captured when the Java bridge is absent.
    """
    try:
        import frida
    except ImportError as exc:
        raise RuntimeError(
            'The frida Python package is required. Install it with:\n'
            '    python -m pip install frida frida-tools\n'
            'then ensure frida-server is running on the device.'
        ) from exc

    logger.info('Frida Python client version: %s', frida.__version__)
    server_version = _get_frida_server_version(device_id)
    if server_version:
        logger.info('frida-server version: %s', server_version)
    else:
        logger.info('frida-server version: not determined')

    device_manager = frida.get_device_manager()
    if device_id:
        device = device_manager.get_device(device_id)
    else:
        device = device_manager.get_usb_device(timeout=10)
    if not device:
        raise RuntimeError('No USB device found; connect a device or specify --device')

    messages: list[dict] = []
    script_errors: list[str] = []

    def on_message(message: dict, _data: Optional[bytes]) -> None:
        msg_type = message.get('type')
        if msg_type == 'send':
            try:
                payload = message.get('payload')
                if isinstance(payload, str):
                    messages.append(json.loads(payload))
                elif isinstance(payload, dict):
                    messages.append(payload)
            except Exception:
                pass
        elif msg_type == 'error':
            script_errors.append(str(message))
            logger.error('Frida script error: %s', message)

    spawned = spawn or pid is None
    session: Optional[frida.core.Session] = None
    script: Optional[frida.core.Script] = None
    monkey_proc: Optional[subprocess.Popen] = None

    try:
        attempt = 0
        while True:
            attempt += 1
            if spawned:
                logger.info('Spawning %s with Frida (attempt %d/%d)', package, attempt, java_retry_count + 1)
                pid = device.spawn([package])
            else:
                logger.info('Attaching Frida to %s (pid=%d)', package, pid)

            session = device.attach(pid)
            script = session.create_script(agent_source)
            script.on('message', on_message)
            script.load()
            if spawned:
                device.resume(pid)

            # Wait briefly for the agent to emit java_status.
            probe_deadline = time.time() + java_retry_delay
            java_status: Optional[dict] = None
            while time.time() < probe_deadline:
                java_status = _find_java_status(messages)
                if java_status is not None:
                    break
                time.sleep(0.2)

            if java_status:
                java_available = java_status.get('javaAvailable') or java_status.get('available')
                java_error = java_status.get('javaError')
                logger.info('Agent Java.available=%s (attempt %d/%d)', java_available, attempt, java_retry_count + 1)
                if java_error:
                    logger.debug('Agent Java bridge error: %s', java_error)
                if java_available:
                    break

            if not spawned or attempt > java_retry_count:
                # No more retries possible or desired.
                if not java_status:
                    logger.warning('Agent did not emit java_status; Java bridge state is unknown')
                elif not java_status.get('javaAvailable'):
                    logger.warning(
                        'Java bridge is unavailable on this process. '
                        'Native hooks are active, but URL/crypto/storage/IPC/WebView hooks are not.'
                    )
                break

            logger.warning(
                'Java bridge not ready after spawn attempt %d; retrying in %d second(s)',
                attempt, java_retry_delay,
            )
            # Teardown current session and retry.
            if monkey_proc is not None:
                monkey_proc.terminate()
                try:
                    monkey_proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    monkey_proc.kill()
                monkey_proc = None
            if script:
                script.unload()
                script = None
            if session:
                session.detach()
                session = None
            time.sleep(java_retry_delay)

        if monkey_events and monkey_events > 0:
            logger.info('Starting UI monkey (%d events) to stimulate the app', monkey_events)
            monkey_cmd = _adb_base(device_id) + [
                'shell', 'monkey', '-p', package, '--pct-syskeys', '0',
                '--throttle', '300', str(monkey_events),
            ]
            monkey_proc = subprocess.Popen(
                monkey_cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        logger.info('App running, collecting for %s seconds...', duration)
        deadline = time.time() + duration
        while time.time() < deadline:
            time.sleep(1)
    finally:
        if monkey_proc is not None:
            monkey_proc.terminate()
            try:
                monkey_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                monkey_proc.kill()
        if script is not None:
            try:
                script.unload()
            except Exception:
                pass
        if session is not None:
            try:
                session.detach()
            except Exception:
                pass

    for err in script_errors:
        messages.append({'t': 'frida_logs', 'd': {'message': 'SCRIPT_ERROR: ' + err}})
    return messages


def _load_agent_source(ssl_bypass: bool) -> str:
    """Return the Frida payload source, optionally bundling the SSL bypass.

    ``_agent.js`` is already a self-contained compiled bundle, so it cannot be
    glued to another script with string concatenation (the bundle ends with a
    source-map pragma and wraps everything in an IIFE). When the bypass is
    requested we create a tiny entry module that imports both sources and let
    ``frida.Compiler`` bundle them into one valid script.
    """
    if not ssl_bypass:
        return COMPILED_AGENT_PATH.read_text(encoding='utf-8')

    if not SSL_BYPASS_SCRIPT_PATH.exists():
        raise RuntimeError(
            f'SSL pinning bypass module not found: {SSL_BYPASS_SCRIPT_PATH}'
        )

    try:
        import frida
    except ImportError as exc:  # pragma: no cover - already validated later
        raise RuntimeError('The frida Python package is required to bundle the SSL bypass') from exc

    # Bundle from the TypeScript source rather than from a second copy of the
    # prebuilt _agent.js: the prebuilt bundle is minified and contains emoji
    # comments that the TypeScript parser rejects when re-imported as a module.
    agent_dir = COMPILED_AGENT_PATH.parent
    agent_ts = agent_dir / 'agent.ts'
    bridge_js = agent_dir / 'bridge.js'
    if not agent_ts.exists() or not bridge_js.exists():
        raise RuntimeError(
            'Bundling the SSL bypass requires agent/agent.ts and agent/bridge.js.\n'
            f'Missing under: {agent_dir}\n'
            'Run: cd skills/mobile-security/agent && python build_agent.py'
        )

    tmpdir = Path(tempfile.mkdtemp(prefix='dyn_ssl_bypass_'))
    try:
        # Stage sources in one directory so relative imports resolve.
        shutil.copyfile(SSL_BYPASS_SCRIPT_PATH, tmpdir / 'ssl_pinning_bypass.js')
        shutil.copyfile(agent_ts, tmpdir / 'agent.ts')
        shutil.copyfile(bridge_js, tmpdir / 'bridge.js')

        entry = tmpdir / 'entry.ts'
        entry.write_text(
            "import './ssl_pinning_bypass.js';\n"
            "import './agent.ts';\n",
            encoding='utf-8',
        )
        logger.info('Bundling SSL pinning bypass with the dynamic agent')
        return frida.Compiler().build(str(entry))
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def run_dynamic_analysis(
    apk_path: Path,
    package: Optional[str],
    device: Optional[str],
    duration: int,
    activity_test: bool,
    frida_server_path: Optional[Path],
    output_dir: Path,
    no_install: bool,
    monkey_events: int = 0,
    spawn: bool = False,
    java_retry_count: int = DEFAULT_JAVA_RETRY_COUNT,
    java_retry_delay: int = DEFAULT_JAVA_RETRY_DELAY,
    manifest_cache_dir: Optional[Path] = None,
    ssl_bypass: bool = False,
) -> tuple[Path, Path]:
    if not _which('adb'):
        raise RuntimeError('adb is required but not found in PATH')

    if not COMPILED_AGENT_PATH.exists():
        raise RuntimeError(
            f'Compiled Frida agent not found: {COMPILED_AGENT_PATH}\n'
            'Build it with:\n'
            '    cd skills/mobile-security/agent\n'
            '    npm install\n'
            '    python build_agent.py\n'
            'or:\n'
            '    npm run build'
        )

    resolved_package = package or _get_package(apk_path, manifest_cache_dir)
    logger.info('Target package: %s', resolved_package)
    logger.info('Loading compiled Frida agent: %s', COMPILED_AGENT_PATH)

    if frida_server_path:
        _start_frida_server(device, frida_server_path)
    elif not _frida_server_running(device):
        raise RuntimeError(
            'frida-server is not running on the device. '
            'Start it manually or pass --frida-server <path to frida-server android binary>'
        )

    if not no_install:
        _install_apk(apk_path, device)
    else:
        logger.info('Skipping APK install (--no-install)')

    # Clear the log buffer so the captured logcat belongs to this run.
    try:
        _adb_shell(device, ['logcat', '-c'], timeout=10)
    except Exception:
        pass

    if spawn:
        logger.info('Using Frida spawn mode; the app will be started by Frida')
        try:
            _adb_shell(device, ['am', 'force-stop', resolved_package], timeout=10)
            time.sleep(1)
        except Exception:
            pass
    else:
        _launch_main_activity(resolved_package, device)

    pid: Optional[int] = None
    if not spawn:
        for _ in range(5):
            pid = _get_process_pid(resolved_package, device)
            if pid:
                break
            time.sleep(1)

    agent_source = _load_agent_source(ssl_bypass)

    messages = _run_frida_session(
        resolved_package,
        device,
        duration,
        agent_source,
        pid=pid,
        monkey_events=monkey_events,
        spawn=spawn,
        java_retry_count=java_retry_count,
        java_retry_delay=java_retry_delay,
    )

    # Re-acquire the PID after Frida detaches; the app is usually still running.
    pid = _get_process_pid(resolved_package, device)

    activity_results: list[dict] = []
    if activity_test:
        exported = _get_exported_activities(resolved_package, device)
        activity_results = _run_activity_tester(resolved_package, exported, device)

    # Activity testing may restart the app; refresh the PID before reading /proc.
    pid = _get_process_pid(resolved_package, device)

    package_dump = _get_package_dump_info(resolved_package, device)
    network_sockets = _capture_network_sockets(pid, device) if pid else []
    logcat_info = _capture_logcat(resolved_package, device)

    report = _build_report(
        messages,
        resolved_package,
        activity_results,
        package_dump,
        logcat_info,
        network_sockets,
    )
    json_path, md_path = _save_reports(report, apk_path.stem, output_dir)
    logger.info('Reports saved:\n  JSON: %s\n  Markdown: %s', json_path, md_path)
    return json_path, md_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Standalone Android dynamic analyzer (MobSF-free).',
    )
    parser.add_argument(
        '-f', '--file',
        required=True,
        type=Path,
        help='Path to the Android APK to analyze.',
    )
    parser.add_argument(
        '-p', '--package',
        default=None,
        help='Package name. Auto-detected from APK if omitted.',
    )
    parser.add_argument(
        '-d', '--device',
        default=None,
        help='adb device serial. Uses the default USB device if omitted.',
    )
    parser.add_argument(
        '--duration',
        type=int,
        default=DEFAULT_DURATION,
        help=f'Seconds to let the app run under Frida. Default: {DEFAULT_DURATION}',
    )
    parser.add_argument(
        '--activity-test',
        action='store_true',
        help='Enumerate and start exported activities during the run.',
    )
    parser.add_argument(
        '--frida-server',
        type=Path,
        default=None,
        help='Path to the Android frida-server binary to push and start.',
    )
    parser.add_argument(
        '-o', '--output-dir',
        type=Path,
        default=Path(os.environ.get('DYNAMIC_ANALYZER_OUTPUT_DIR', DEFAULT_OUTPUT_DIR)),
        help=f'Output directory. Default: {DEFAULT_OUTPUT_DIR}',
    )
    parser.add_argument(
        '--no-install',
        action='store_true',
        help='Assume the app is already installed; do not adb install.',
    )
    parser.add_argument(
        '--monkey-events',
        type=int,
        default=0,
        help='Number of random UI monkey events to inject while collecting.',
    )
    parser.add_argument(
        '--ssl-bypass',
        action='store_true',
        help='Install the SSL/TLS certificate-pinning bypass module '
             '(tools/ssl_pinning_bypass.js) alongside the dynamic agent, so '
             'pinned HTTPS traffic can reach an interception proxy. Results are '
             'reported under the ssl_bypass key (MASTG-NETWORK-4).',
    )
    parser.add_argument(
        '--spawn',
        action='store_true',
        help='Spawn the app with Frida instead of attaching to a running process. '
             'This is required in Frida 17+ when the agent needs the Java bridge to be '
             'ready before the app starts.',
    )
    parser.add_argument(
        '--java-retry-count',
        type=int,
        default=DEFAULT_JAVA_RETRY_COUNT,
        help=f'Number of times to retry spawn if the agent reports Java.available=false '
             f'immediately after spawn. Default: {DEFAULT_JAVA_RETRY_COUNT}',
    )
    parser.add_argument(
        '--java-retry-delay',
        type=int,
        default=DEFAULT_JAVA_RETRY_DELAY,
        help=f'Seconds to wait for the agent java_status probe and between spawn retries. '
             f'Default: {DEFAULT_JAVA_RETRY_DELAY}',
    )
    parser.add_argument(
        '--manifest-cache-dir',
        type=Path,
        default=Path(os.environ.get('DYNAMIC_MANIFEST_CACHE_DIR', tempfile.gettempdir())) / 'mobile_manifest_cache',
        help='Directory to cache decoded AndroidManifest.xml files. Default: tempdir/mobile_manifest_cache',
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging.',
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    )

    if not args.file.exists():
        logger.error('APK not found: %s', args.file)
        return 1

    try:
        json_path, _md_path = run_dynamic_analysis(
            apk_path=args.file,
            package=args.package,
            device=args.device,
            duration=args.duration,
            activity_test=args.activity_test,
            frida_server_path=args.frida_server,
            output_dir=args.output_dir,
            no_install=args.no_install,
            monkey_events=args.monkey_events,
            spawn=args.spawn,
            java_retry_count=args.java_retry_count,
            java_retry_delay=args.java_retry_delay,
            manifest_cache_dir=args.manifest_cache_dir,
            ssl_bypass=args.ssl_bypass,
        )
        print(f'DYNAMIC_JSON_PATH={json_path}')
    except Exception:
        logger.exception('Dynamic analysis failed')
        return 1

    return 0


if __name__ == '__main__':
    sys.exit(main())
