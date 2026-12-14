#!/usr/bin/env python3
"""MobSF local static-analysis automation.

Uploads an Android APK or iOS IPA to a local MobSF server, triggers a static
scan, and downloads the JSON and/or PDF report. The MobSF server is started
automatically if it is not already reachable.

The REST API key is derived at runtime from the MobSF secret file
(``~/.MobSF/secret``) unless supplied via the ``MOBSF_API_KEY`` environment
variable or the ``--api-key`` CLI argument. The raw secret is never logged.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

import requests

DEFAULT_MOBSF_DIR = Path(os.environ.get('MOBSF_DIR', 'Mobile-Security-Framework-MobSF'))
DEFAULT_SERVER_URL = 'http://127.0.0.1:8000'
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent.parent / 'tmp' / 'mobsf-reports'
SUPPORTED_EXTS = {'.apk', '.ipa'}

logger = logging.getLogger('mobsf_scanner')


def _derive_api_key(mobsf_home: Path) -> Optional[str]:
    """Return the MobSF REST API key from the secret file."""
    secret_file = mobsf_home / 'secret'
    if not secret_file.exists():
        return None
    raw = secret_file.read_bytes().strip()
    if not raw:
        return None
    return hashlib.sha256(raw).hexdigest()


def _resolve_api_key(api_key_arg: Optional[str], mobsf_home: Path) -> str:
    """Resolve API key from CLI arg, env var, or secret file."""
    if api_key_arg:
        return api_key_arg
    env_key = os.environ.get('MOBSF_API_KEY')
    if env_key:
        return env_key
    derived = _derive_api_key(mobsf_home)
    if derived:
        return derived
    raise RuntimeError(
        'MobSF API key not found. Provide it via --api-key, the MOBSF_API_KEY '
        'environment variable, or ensure ~/.MobSF/secret exists.'
    )


def _api_headers(api_key: str) -> dict[str, str]:
    """Return request headers with the MobSF API key."""
    return {
        'X-MOBSF-API-KEY': api_key,
        'Accept': 'application/json',
    }


def _is_server_up(server_url: str, api_key: str, timeout: int = 5) -> bool:
    """Check whether the MobSF REST API is responding."""
    try:
        resp = requests.get(
            f'{server_url}/api/v1/scans',
            headers=_api_headers(api_key),
            timeout=timeout,
        )
        return resp.status_code == 200
    except requests.RequestException:
        return False


def _find_existing_scan(
    server_url: str,
    api_key: str,
    file_hash: str,
) -> Optional[dict]:
    """Return an existing completed MobSF scan dict for the same file hash, if any."""
    try:
        resp = requests.get(
            f'{server_url}/api/v1/scans',
            headers=_api_headers(api_key),
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        scans = data if isinstance(data, list) else (
            data.get('content', []) or data.get('data', []) or data.get('results', [])
        )
        for scan in scans:
            if not isinstance(scan, dict):
                continue
            scan_hash = scan.get('MD5') or scan.get('md5') or scan.get('hash')
            status = str(scan.get('STATUS') or scan.get('status') or '').lower()
            if scan_hash and scan_hash.lower() == file_hash.lower() and status in (
                'success', 'completed', 'finished', '',
            ):
                return scan
    except Exception:
        logger.debug('Could not query existing MobSF scans', exc_info=True)
    return None


def _start_mobsf_server(mobsf_dir: Path) -> subprocess.Popen:
    """Launch the MobSF server by activating its venv and running run.bat.

    The server is started in its own process group so it keeps running even if
    this script exits. Use --shutdown to terminate it afterwards.
    """
    run_script = mobsf_dir / 'run.bat'
    activate_script = mobsf_dir / 'venv' / 'Scripts' / 'activate.bat'
    if not run_script.exists():
        raise FileNotFoundError(
            f'MobSF run script not found: {run_script}. '
            'Provide the correct --mobsf-dir.'
        )
    if not activate_script.exists():
        raise FileNotFoundError(
            f'MobSF venv activation script not found: {activate_script}. '
            'Provide the correct --mobsf-dir or start the server manually.'
        )

    # Write a temporary wrapper batch file so we can activate the venv and
    # then run run.bat in the same cmd session without fighting subprocess
    # quoting rules on Windows paths with spaces.
    tmp_dir = Path(__file__).resolve().parent.parent.parent.parent / 'tmp'
    tmp_dir.mkdir(parents=True, exist_ok=True)
    wrapper = tmp_dir / 'mobsf_start_wrapper.bat'
    wrapper.write_text(
        f'@echo off\ncall "{activate_script}"\ncall "{run_script}"\n',
        encoding='utf-8',
    )

    logger.info('Starting MobSF server from %s', mobsf_dir)
    proc = subprocess.Popen(
        ['cmd', '/c', str(wrapper.resolve())],
        cwd=str(mobsf_dir),
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    logger.info('MobSF server process started (PID: %s)', proc.pid)
    return proc


def _apk_md5(path: Path) -> str:
    from _common import apk_md5
    return apk_md5(path)


def _shutdown_mobsf_server(server_url: str, api_key: str) -> None:
    """Stop the MobSF server process listening on the configured port.

    Uses Windows netstat/taskkill to terminate the process owning the port.
    """
    if not _is_server_up(server_url, api_key):
        logger.info('MobSF server is not running at %s; nothing to shut down', server_url)
        return
    try:
        port_part = server_url.split(':')[-1].split('/')[0]
        port = int(port_part or '8000')
    except ValueError:
        port = 8000
    logger.info('Stopping MobSF server on port %s', port)
    try:
        proc = subprocess.run(
            ['netstat', '-ano'],
            capture_output=True,
            text=True,
            check=False,
            timeout=30,
        )
        pid: Optional[str] = None
        for line in proc.stdout.splitlines():
            if f':{port}' in line and 'LISTENING' in line:
                parts = line.split()
                if parts:
                    pid = parts[-1]
                    break
        if pid:
            logger.info('Killing MobSF server process (PID: %s)', pid)
            subprocess.run(
                ['taskkill', '/PID', pid, '/F', '/T'],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
        else:
            logger.warning('Could not find a process listening on port %s', port)
    except Exception:
        logger.exception('Failed to stop MobSF server')
    # MobSF spawns JADX (and sometimes other JVM/AAPT children) as separate
    # processes that are NOT part of the waitress process tree and are not
    # reaped when the server stops. Sweep them so memory is released.
    _sweep_orphan_children()


def _sweep_orphan_children() -> None:
    """Terminate orphaned MobSF child processes (JADX JVMs, aapt, etc.).

    MobSF launches JADX (``jadx.cli.JadxCLI``) and other helpers as standalone
    processes. They are not children of the Python/waitress process once the
    server is stopped, so ``taskkill /T`` does not reach them and they keep
    holding several GB of heap. On Windows we match by command line and kill.
    """
    if os.name != 'nt':
        return
    try:
        ps = (
            "Get-CimInstance Win32_Process -Filter "
            "\"Name='java.exe' OR Name='javaw.exe' OR Name='aapt.exe' "
            "OR Name='aapt2.exe'\" | "
            "Where-Object { $_.CommandLine -match 'jadx|MobSF|"
            "\\.MobSF\\\\tools' } | "
            "ForEach-Object { $_.ProcessId }"
        )
        proc = subprocess.run(
            ['powershell', '-NoProfile', '-NonInteractive', '-Command', ps],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        pids = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip().isdigit()]
        for pid in pids:
            logger.info('Killing orphaned MobSF child process (PID: %s)', pid)
            subprocess.run(
                ['taskkill', '/F', '/T', '/PID', pid],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=30,
            )
        if pids:
            logger.info('Swept %d orphaned MobSF child process(es)', len(pids))
    except Exception:
        logger.exception('Failed to sweep orphaned MobSF child processes')


def _wait_for_server(server_url: str, api_key: str, timeout: int = 120) -> bool:
    """Poll the MobSF health endpoint until it responds or timeout expires."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if _is_server_up(server_url, api_key, timeout=5):
            return True
        time.sleep(2)
    return False


def _upload_file(
    server_url: str,
    api_key: str,
    file_path: Path,
) -> dict:
    """Upload the APK/IPA to MobSF and return the upload metadata."""
    ext = file_path.suffix.lower()
    mime = 'application/octet-stream'
    if ext == '.zip':
        mime = 'application/zip'

    with file_path.open('rb') as fh:
        files = {'file': (file_path.name, fh, mime)}
        logger.info('Uploading %s (%s bytes)', file_path.name, file_path.stat().st_size)
        resp = requests.post(
            f'{server_url}/api/v1/upload',
            files=files,
            headers=_api_headers(api_key),
            timeout=120,
        )
    resp.raise_for_status()
    data = resp.json()
    if 'error' in data:
        raise RuntimeError(f'Upload failed: {data["error"]}')
    logger.info('Upload complete, MD5: %s', data.get('hash'))
    return data


def _scan_file(
    server_url: str,
    api_key: str,
    upload_info: dict,
    timeout: int,
) -> dict:
    """Trigger the static analysis and return the scan result."""
    logger.info('Starting static analysis for %s', upload_info.get('file_name'))
    resp = requests.post(
        f'{server_url}/api/v1/scan',
        data=upload_info,
        headers=_api_headers(api_key),
        timeout=timeout,
    )
    resp.raise_for_status()
    data = resp.json()
    if 'error' in data:
        raise RuntimeError(f'Scan failed: {data["error"]}')
    logger.info('Static analysis complete')
    return data


def _fetch_json_report(
    server_url: str,
    api_key: str,
    file_hash: str,
) -> dict:
    """Fetch the JSON report."""
    logger.info('Fetching JSON report')
    resp = requests.post(
        f'{server_url}/api/v1/report_json',
        data={'hash': file_hash},
        headers=_api_headers(api_key),
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()


def _fetch_scorecard(
    server_url: str,
    api_key: str,
    file_hash: str,
) -> dict:
    """Fetch the App Score Card for a quick security score."""
    try:
        resp = requests.post(
            f'{server_url}/api/v1/scorecard',
            data={'hash': file_hash},
            headers=_api_headers(api_key),
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException:
        logger.debug('Could not fetch scorecard', exc_info=True)
        return {}


def _fetch_pdf_report(
    server_url: str,
    api_key: str,
    file_hash: str,
) -> bytes:
    """Fetch the PDF report."""
    logger.info('Fetching PDF report')
    resp = requests.post(
        f'{server_url}/api/v1/download_pdf',
        data={'hash': file_hash},
        headers=_api_headers(api_key),
        timeout=120,
    )
    resp.raise_for_status()
    return resp.content


def _start_dynamic_analysis(
    server_url: str,
    api_key: str,
    file_hash: str,
) -> dict:
    """Start MobSF dynamic analysis for an already-scanned APK."""
    logger.info('Starting MobSF dynamic analysis for %s', file_hash)
    resp = requests.post(
        f'{server_url}/api/v1/dynamic/start_analysis',
        data={'hash': file_hash},
        headers=_api_headers(api_key),
        timeout=900,
    )
    resp.raise_for_status()
    data = resp.json()
    if 'error' in data:
        raise RuntimeError(f'Dynamic analysis start failed: {data["error"]}')
    logger.info('Dynamic analysis environment ready')
    return data


def _run_activity_tester(
    server_url: str,
    api_key: str,
    file_hash: str,
) -> dict:
    """Run the MobSF dynamic activity tester."""
    logger.info('Running MobSF activity tester')
    resp = requests.post(
        f'{server_url}/api/v1/android/activity',
        data={'hash': file_hash, 'test': 'activity'},
        headers=_api_headers(api_key),
        timeout=600,
    )
    resp.raise_for_status()
    data = resp.json()
    logger.info('Activity tester result: %s', data.get('status', 'unknown'))
    return data


def _run_tls_tester(
    server_url: str,
    api_key: str,
    file_hash: str,
) -> dict:
    """Run the MobSF TLS/SSL security tester."""
    logger.info('Running MobSF TLS tester')
    resp = requests.post(
        f'{server_url}/api/v1/android/tls_tests',
        data={'hash': file_hash},
        headers=_api_headers(api_key),
        timeout=300,
    )
    resp.raise_for_status()
    data = resp.json()
    logger.info('TLS tester result: %s', data.get('status', 'unknown'))
    return data


def _stop_dynamic_analysis(
    server_url: str,
    api_key: str,
    file_hash: str,
) -> dict:
    """Stop MobSF dynamic analysis and collect runtime data."""
    logger.info('Stopping MobSF dynamic analysis for %s', file_hash)
    resp = requests.post(
        f'{server_url}/api/v1/dynamic/stop_analysis',
        data={'hash': file_hash},
        headers=_api_headers(api_key),
        timeout=600,
    )
    resp.raise_for_status()
    data = resp.json()
    if 'error' in data:
        raise RuntimeError(f'Dynamic analysis stop failed: {data["error"]}')
    logger.info('Dynamic analysis stopped, runtime data collected')
    return data


def _fetch_dynamic_json_report(
    server_url: str,
    api_key: str,
    file_hash: str,
) -> dict:
    """Fetch the MobSF dynamic analysis JSON report."""
    logger.info('Fetching dynamic analysis JSON report')
    resp = requests.post(
        f'{server_url}/api/v1/dynamic/report_json',
        data={'hash': file_hash},
        headers=_api_headers(api_key),
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()


def _save_dynamic_report(
    output_dir: Path,
    app_name: str,
    file_hash: str,
    dynamic_report: dict,
) -> Path:
    """Save the MobSF dynamic analysis report to disk."""
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_name = ''.join(c if c.isalnum() or c in ' ._-' else '_' for c in app_name)
    base = f'{safe_name}_{file_hash[:8]}_dynamic'
    json_path = output_dir / f'{base}.json'
    json_path.write_text(json.dumps(dynamic_report, indent=2), encoding='utf-8')
    logger.info('Dynamic JSON report saved: %s', json_path)
    return json_path


def _run_frida_instrument(
    server_url: str,
    api_key: str,
    file_hash: str,
    default_hooks: str,
    auxiliary_hooks: str,
    frida_action: str = 'spawn',
) -> dict:
    """Run MobSF Frida instrumentation with the requested hooks."""
    logger.info('Running Frida instrumentation (action=%s)', frida_action)
    logger.debug('Default hooks: %s', default_hooks)
    logger.debug('Auxiliary hooks: %s', auxiliary_hooks)
    resp = requests.post(
        f'{server_url}/api/v1/frida/instrument',
        data={
            'hash': file_hash,
            'default_hooks': default_hooks,
            'auxiliary_hooks': auxiliary_hooks,
            'frida_code': '',
            'frida_action': frida_action,
        },
        headers=_api_headers(api_key),
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()
    logger.info('Frida instrumentation result: %s', data.get('status', 'unknown'))
    return data


def _fetch_frida_api_monitor(
    server_url: str,
    api_key: str,
    file_hash: str,
) -> dict:
    """Fetch the MobSF Frida API monitor results."""
    logger.info('Fetching Frida API monitor results')
    resp = requests.post(
        f'{server_url}/api/v1/frida/api_monitor',
        data={'hash': file_hash},
        headers=_api_headers(api_key),
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()


def _fetch_frida_logs(
    server_url: str,
    api_key: str,
    file_hash: str,
) -> dict:
    """Fetch the MobSF Frida logs."""
    logger.info('Fetching Frida logs')
    resp = requests.post(
        f'{server_url}/api/v1/frida/logs',
        data={'hash': file_hash},
        headers=_api_headers(api_key),
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()


def _save_frida_artifacts(
    output_dir: Path,
    app_name: str,
    file_hash: str,
    frida_instrument: dict,
    api_monitor: dict,
    frida_logs: dict,
) -> Path:
    """Save Frida instrumentation artifacts to disk."""
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_name = ''.join(c if c.isalnum() or c in ' ._-' else '_' for c in app_name)
    base = f'{safe_name}_{file_hash[:8]}_frida'
    json_path = output_dir / f'{base}.json'
    payload = {
        'instrument': frida_instrument,
        'api_monitor': api_monitor,
        'frida_logs': frida_logs,
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding='utf-8')
    logger.info('Frida artifacts saved: %s', json_path)
    return json_path


def _save_reports(
    output_dir: Path,
    app_name: str,
    file_hash: str,
    json_report: dict,
    pdf_report: Optional[bytes],
) -> list[Path]:
    """Save JSON and PDF reports to the output directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_name = ''.join(c if c.isalnum() or c in ' ._-' else '_' for c in app_name)
    base = f'{safe_name}_{file_hash[:8]}'

    saved: list[Path] = []
    json_path = output_dir / f'{base}.json'
    json_path.write_text(json.dumps(json_report, indent=2), encoding='utf-8')
    saved.append(json_path)
    logger.info('JSON report saved: %s', json_path)

    if pdf_report:
        pdf_path = output_dir / f'{base}.pdf'
        pdf_path.write_bytes(pdf_report)
        saved.append(pdf_path)
        logger.info('PDF report saved: %s', pdf_path)

    return saved


def _shutdown_server_if_started(proc: subprocess.Popen) -> None:
    """Terminate the MobSF server process tree started by this script.

    The launcher is started in its own process group and may itself exit after
    spawning waitress/poetry; ``poll()`` can therefore already be non-None even
    while the real server (and JADX children) keep running. Always attempt the
    tree kill and then sweep orphaned child JVMs so memory is fully released.
    """
    if proc.poll() is None:
        logger.info('Shutting down MobSF server (PID: %s)', proc.pid)
        try:
            subprocess.run(
                ['taskkill', '/F', '/T', '/PID', str(proc.pid)],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            logger.exception('Failed to shut down MobSF server')
    # Even if the launcher exited, waitress/JADX children can still be alive and
    # are not in the launcher's (now-gone) process tree; sweep them explicitly.
    _sweep_orphan_children()


def _print_summary(
    file_path: Path,
    server_url: str,
    saved_paths: list[Path],
    scan_result: dict,
    scorecard: dict,
) -> None:
    """Print a concise summary of the scan."""
    app_name = scan_result.get('app_name', 'Unknown')
    package = scan_result.get('package_name', 'Unknown')
    version = scan_result.get('version_name', 'Unknown')
    security_score = scorecard.get('security_score', scan_result.get('security_score', 'N/A'))
    print('\nMobSF Scan Summary')
    print('==================')
    print(f'File:        {file_path}')
    print(f'Server:      {server_url}')
    print(f'App name:    {app_name}')
    print(f'Package:     {package}')
    print(f'Version:     {version}')
    print(f'Score:       {security_score}')
    print('Reports:')
    for p in saved_paths:
        print(f'  - {p}')


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Upload a mobile binary to a local MobSF server, run a '
                      'static analysis, optionally run the MobSF dynamic '
                      'analyzer, and download JSON/PDF reports.',
    )
    parser.add_argument(
        '-f', '--file',
        type=Path,
        help='Path to the APK or IPA file to scan.',
    )
    parser.add_argument(
        '-s', '--server-url',
        default=os.environ.get('MOBSF_SERVER_URL', DEFAULT_SERVER_URL),
        help=f'MobSF server base URL. Default: {DEFAULT_SERVER_URL}',
    )
    parser.add_argument(
        '-m', '--mobsf-dir',
        type=Path,
        default=DEFAULT_MOBSF_DIR,
        help=f'Path to the local MobSF installation (set MOBSF_DIR or pass -m). Default: {DEFAULT_MOBSF_DIR}',
    )
    parser.add_argument(
        '-o', '--output-dir',
        type=Path,
        default=Path(os.environ.get('MOBSF_OUTPUT_DIR', DEFAULT_OUTPUT_DIR)),
        help=f'Directory for downloaded reports. Default: {DEFAULT_OUTPUT_DIR}',
    )
    parser.add_argument(
        '-k', '--api-key',
        default=os.environ.get('MOBSF_API_KEY'),
        help='MobSF REST API key. Defaults to MOBSF_API_KEY env var or the '
             'derived key from ~/.MobSF/secret.',
    )
    parser.add_argument(
        '--no-auto-start',
        action='store_true',
        help='Fail if the MobSF server is not running instead of starting it.',
    )
    parser.add_argument(
        '--rescan',
        action='store_true',
        help='Always upload and scan, even if a completed scan for the same file hash already exists on the server.',
    )
    parser.add_argument(
        '--no-pdf',
        action='store_true',
        help='Skip downloading the PDF report.',
    )
    parser.add_argument(
        '--shutdown',
        action='store_true',
        help=(
            'Shut down the MobSF server after the scan if this script started '
            'it, and release orphaned JADX/JVM child processes.'
        ),
    )
    parser.add_argument(
        '--shutdown-only',
        action='store_true',
        help=(
            'Only stop the MobSF server (and release orphaned JADX/JVM child '
            'processes) if it is running, then exit.'
        ),
    )
    parser.add_argument(
        '--server-start-timeout',
        type=int,
        default=int(os.environ.get('MOBSF_START_TIMEOUT', '120')),
        help='Seconds to wait for the MobSF server to become ready. Default: 120',
    )
    parser.add_argument(
        '--scan-timeout',
        type=int,
        default=int(os.environ.get('MOBSF_SCAN_TIMEOUT', '600')),
        help='Seconds to wait for the static analysis to complete. Default: 600',
    )
    parser.add_argument(
        '--skip-static',
        action='store_true',
        help='Skip the static upload/scan. Use with --dynamic when the APK has already been scanned.',
    )
    parser.add_argument(
        '--dynamic',
        action='store_true',
        help='After static analysis, run MobSF dynamic analysis on a '
             'connected Android emulator/device.',
    )
    parser.add_argument(
        '--dynamic-duration',
        type=int,
        default=int(os.environ.get('MOBSF_DYNAMIC_DURATION', '120')),
        help='Seconds to let the dynamic analyzer run before stopping it. '
             'Default: 120',
    )
    parser.add_argument(
        '--dynamic-activity-test',
        action='store_true',
        help='Run the MobSF activity tester during dynamic analysis.',
    )
    parser.add_argument(
        '--dynamic-tls-test',
        action='store_true',
        help='Run the MobSF TLS/SSL security tester during dynamic analysis.',
    )
    parser.add_argument(
        '--dynamic-frida',
        action='store_true',
        help='Run MobSF Frida instrumentation (SSL pinning bypass, '
             'root detection bypass, debugger check bypass, API monitor) '
             'during dynamic analysis.',
    )
    parser.add_argument(
        '--dynamic-frida-hooks',
        type=str,
        default=os.environ.get(
            'MOBSF_DYNAMIC_FRIDA_HOOKS',
            'ssl_pinning_bypass,debugger_check_bypass,root_bypass,api_monitor',
        ),
        help='Comma-separated list of default Frida hooks to run. '
             'Default: ssl_pinning_bypass,debugger_check_bypass,root_bypass,api_monitor',
    )
    parser.add_argument(
        '--dynamic-frida-aux',
        type=str,
        default=os.environ.get('MOBSF_DYNAMIC_FRIDA_AUX', ''),
        help='Comma-separated list of auxiliary Frida hooks (optional).',
    )
    parser.add_argument(
        '--dynamic-frida-action',
        type=str,
        default=os.environ.get('MOBSF_DYNAMIC_FRIDA_ACTION', 'spawn'),
        choices=['spawn', 'session'],
        help='How to attach Frida: spawn a new process or attach to existing. '
             'Default: spawn',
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

    if not args.shutdown_only:
        app_file = args.file
        if not app_file:
            logger.error('No file specified. Use -f/--file to provide an APK/IPA.')
            return 1
        if not app_file.exists():
            logger.error('File not found: %s', app_file)
            return 1
        if app_file.suffix.lower() not in SUPPORTED_EXTS:
            logger.error(
                'Unsupported file type: %s. Supported extensions: %s',
                app_file.suffix,
                ', '.join(sorted(SUPPORTED_EXTS)),
            )
            return 1

    server_url = args.server_url.rstrip('/')
    mobsf_home = Path.home() / '.MobSF'
    if not mobsf_home.exists():
        logger.warning('Default MobSF home not found at %s', mobsf_home)

    try:
        api_key = _resolve_api_key(args.api_key, mobsf_home)
    except RuntimeError as exc:
        logger.error('%s', exc)
        return 1

    if args.shutdown_only:
        _shutdown_mobsf_server(server_url, api_key)
        return 0

    started_process: Optional[subprocess.Popen] = None
    try:
        if not _is_server_up(server_url, api_key):
            if args.no_auto_start:
                logger.error(
                    'MobSF server is not reachable at %s and --no-auto-start '
                    'was specified.',
                    server_url,
                )
                return 1
            started_process = _start_mobsf_server(args.mobsf_dir)
            if not _wait_for_server(server_url, api_key, args.server_start_timeout):
                logger.error(
                    'MobSF server did not become ready within %s seconds.',
                    args.server_start_timeout,
                )
                return 1
        else:
            logger.info('MobSF server is already running at %s', server_url)

        if args.skip_static:
            file_hash = _apk_md5(app_file)
            scan_result = {'app_name': app_file.stem}
            scorecard: dict = {}
            saved_paths: list[Path] = []
            logger.info('Skipping static upload/scan; using existing hash %s', file_hash)
        else:
            file_hash = _apk_md5(app_file)
            existing_scan: Optional[dict] = None
            if not args.rescan:
                existing_scan = _find_existing_scan(server_url, api_key, file_hash)
                if existing_scan:
                    logger.info(
                        'Reusing existing MobSF scan for %s (hash %s)',
                        existing_scan.get('FILE_NAME') or app_file.name,
                        file_hash,
                    )

            if existing_scan:
                try:
                    json_report = _fetch_json_report(server_url, api_key, file_hash)
                    scorecard = _fetch_scorecard(server_url, api_key, file_hash)
                    pdf_report: Optional[bytes] = None
                    if not args.no_pdf:
                        try:
                            pdf_report = _fetch_pdf_report(server_url, api_key, file_hash)
                        except Exception:
                            logger.exception('Could not download PDF report')
                    scan_result = json_report
                    saved_paths = _save_reports(
                        args.output_dir,
                        json_report.get('app_name', app_file.stem),
                        file_hash,
                        json_report,
                        pdf_report,
                    )
                except Exception:
                    logger.exception(
                        'Failed to fetch existing MobSF report; falling back to a fresh scan'
                    )
                    existing_scan = None

            if not existing_scan:
                upload_info = _upload_file(server_url, api_key, app_file)
                file_hash = upload_info['hash']

                scan_result = _scan_file(
                    server_url,
                    api_key,
                    upload_info,
                    timeout=args.scan_timeout,
                )

                json_report = _fetch_json_report(server_url, api_key, file_hash)
                scorecard = _fetch_scorecard(server_url, api_key, file_hash)
                pdf_report = None
                if not args.no_pdf:
                    try:
                        pdf_report = _fetch_pdf_report(server_url, api_key, file_hash)
                    except Exception:
                        logger.exception('Could not download PDF report')

                saved_paths = _save_reports(
                    args.output_dir,
                    scan_result.get('app_name', app_file.stem),
                    file_hash,
                    json_report,
                    pdf_report,
                )

        # Optional MobSF dynamic analysis
        if args.dynamic:
            app_name = scan_result.get('app_name', app_file.stem)
            try:
                _start_dynamic_analysis(server_url, api_key, file_hash)
            except Exception:
                logger.exception('Dynamic analysis start failed; skipping dynamic analysis')
            else:
                if args.dynamic_activity_test:
                    try:
                        _run_activity_tester(server_url, api_key, file_hash)
                    except requests.exceptions.RequestException:
                        logger.exception('Activity tester timed out or failed; continuing')
                if args.dynamic_tls_test:
                    try:
                        _run_tls_tester(server_url, api_key, file_hash)
                    except requests.exceptions.RequestException:
                        logger.exception('TLS tester timed out or failed; continuing')

                # Optional Frida instrumentation
                frida_instrument: Optional[dict] = None
                frida_api_monitor: Optional[dict] = None
                frida_logs: Optional[dict] = None
                if args.dynamic_frida:
                    frida_instrument = _run_frida_instrument(
                        server_url,
                        api_key,
                        file_hash,
                        args.dynamic_frida_hooks,
                        args.dynamic_frida_aux,
                        args.dynamic_frida_action,
                    )

                logger.info(
                    'Letting dynamic analyzer run for %s seconds...',
                    args.dynamic_duration,
                )
                time.sleep(args.dynamic_duration)

                if args.dynamic_frida:
                    try:
                        frida_api_monitor = _fetch_frida_api_monitor(
                            server_url, api_key, file_hash)
                    except Exception:
                        logger.exception('Could not fetch Frida API monitor')
                    try:
                        frida_logs = _fetch_frida_logs(
                            server_url, api_key, file_hash)
                    except Exception:
                        logger.exception('Could not fetch Frida logs')

                try:
                    _stop_dynamic_analysis(server_url, api_key, file_hash)
                except requests.exceptions.RequestException:
                    logger.exception('Dynamic analysis stop timed out or failed; continuing')
                dynamic_report = _fetch_dynamic_json_report(
                    server_url, api_key, file_hash)
                dynamic_path = _save_dynamic_report(
                    args.output_dir, app_name, file_hash, dynamic_report)
                saved_paths.append(dynamic_path)

                if args.dynamic_frida:
                    frida_path = _save_frida_artifacts(
                        args.output_dir,
                        app_name,
                        file_hash,
                        frida_instrument or {},
                        frida_api_monitor or {},
                        frida_logs or {},
                    )
                    saved_paths.append(frida_path)

        _print_summary(app_file, server_url, saved_paths, scan_result, scorecard)
    finally:
        if args.shutdown and started_process is not None:
            _shutdown_server_if_started(started_process)

    return 0


if __name__ == '__main__':
    sys.exit(main())
