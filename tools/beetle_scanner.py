#!/usr/bin/env python3
"""Beetle static-analysis automation.

Uploads an Android APK or iOS IPA to a local Beetle instance, triggers a scan,
polls for completion, and downloads the JSON results, SARIF export, and an
optional PDF report.

Beetle is a Dockerized application; if the REST API is not reachable, this
script can start it with `docker compose up` in the Beetle project directory.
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

DEFAULT_BEETLE_DIR = Path(os.environ.get('BEETLE_DIR', 'beetle'))
DEFAULT_SERVER_URL = 'http://127.0.0.1:9005'
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent.parent / 'tmp' / 'beetle-reports'
SUPPORTED_EXTS = {'.apk', '.ipa'}

logger = logging.getLogger('beetle_scanner')

# Common Docker executable locations when it is not on PATH.
DOCKER_CANDIDATES = [
    Path('C:/Program Files/Rancher Desktop/resources/resources/win32/bin/docker.exe'),
    Path('C:/Program Files/Docker/Docker/resources/bin/docker.exe'),
    Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs' / 'Rancher Desktop' / 'resources' / 'resources' / 'win32' / 'bin' / 'docker.exe',
    Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs' / 'Docker' / 'Docker' / 'resources' / 'bin' / 'docker.exe',
]


def _find_docker() -> str:
    """Return the path to a usable docker executable."""
    # First try PATH.
    for name in ('docker', 'docker.exe'):
        try:
            subprocess.run(
                [name, '--version'],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=True,
                timeout=10,
            )
            return name
        except Exception:
            pass

    # Then try known install locations.
    for candidate in DOCKER_CANDIDATES:
        if candidate.exists():
            return str(candidate)

    raise FileNotFoundError(
        'docker executable not found. Ensure Docker/Rancher Desktop is installed '
        'and on PATH, or set the DOCKER_EXE environment variable.'
    )


def _apk_md5(path: Path) -> str:
    """Return the MD5 hash of a file in 8 MiB chunks."""
    from _common import apk_md5
    return apk_md5(path)


def _api_headers(token: Optional[str] = None) -> dict[str, str]:
    headers = {'Accept': 'application/json'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    return headers


def _is_server_up(server_url: str, timeout: int = 5) -> bool:
    """Check whether the Beetle backend health endpoint responds."""
    try:
        resp = requests.get(f'{server_url}/api/health', timeout=timeout)
        return resp.status_code == 200 and resp.json().get('status') == 'ok'
    except requests.RequestException:
        return False


def _start_beetle(beetle_dir: Path, detached: bool = True) -> subprocess.Popen:
    """Start Beetle with `docker compose up` in the project directory."""
    compose_file = beetle_dir / 'docker-compose.yml'
    if not compose_file.exists():
        raise FileNotFoundError(
            f'docker-compose.yml not found in {beetle_dir}. '
            'Provide the correct --beetle-dir.'
        )
    docker_exe = _find_docker()
    logger.info('Starting Beetle with Docker Compose in %s (docker: %s)', beetle_dir, docker_exe)
    cmd = [docker_exe, 'compose', 'up']
    if detached:
        cmd.append('-d')
    proc = subprocess.Popen(
        cmd,
        cwd=str(beetle_dir),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
    )
    logger.info('Docker Compose started (PID: %s)', proc.pid)
    return proc


def _stop_beetle(beetle_dir: Path) -> None:
    """Stop Beetle with `docker compose down`."""
    logger.info('Stopping Beetle with Docker Compose in %s', beetle_dir)
    try:
        docker_exe = _find_docker()
        subprocess.run(
            [docker_exe, 'compose', 'down'],
            cwd=str(beetle_dir),
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        logger.exception('Failed to stop Beetle')


def _wait_for_server(server_url: str, timeout: int = 120) -> bool:
    """Poll the Beetle health endpoint until it responds or timeout expires."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if _is_server_up(server_url, timeout=5):
            return True
        logger.info('Waiting for Beetle to become ready...')
        time.sleep(2)
    return False


def _login(
    server_url: str,
    username: str,
    password: str,
) -> str:
    """Authenticate and return a JWT access token."""
    logger.info('Logging in to Beetle as %s', username)
    resp = requests.post(
        f'{server_url}/api/auth/login',
        json={'username': username, 'password': password},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    token = data.get('access_token') or data.get('token')
    if not token:
        raise RuntimeError('No access token in login response')
    logger.info('Login successful')
    return token


def _find_existing_scan(
    server_url: str,
    token: str,
    file_hash: str,
) -> Optional[dict]:
    """Return an existing completed Beetle scan dict for the same file hash, if any."""
    try:
        resp = requests.get(
            f'{server_url}/api/scans',
            headers=_api_headers(token),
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
            scan_hash = scan.get('md5') or scan.get('MD5') or scan.get('hash') or scan.get('file_hash')
            status = str(scan.get('status') or scan.get('scan_status') or '').lower()
            if scan_hash and scan_hash.lower() == file_hash.lower() and status in (
                'completed', 'success', 'finished', '',
            ):
                return scan
    except Exception:
        logger.debug('Could not query existing Beetle scans', exc_info=True)
    return None


def _upload_file(
    server_url: str,
    token: str,
    file_path: Path,
) -> dict:
    """Upload the APK/IPA to Beetle for analysis."""
    logger.info('Uploading %s to Beetle', file_path.name)
    with file_path.open('rb') as fh:
        files = {'file': (file_path.name, fh, 'application/octet-stream')}
        resp = requests.post(
            f'{server_url}/api/analyze',
            files=files,
            headers=_api_headers(token),
            timeout=120,
        )
    resp.raise_for_status()
    data = resp.json()
    scan_id = data.get('scan_id')
    if not scan_id:
        raise RuntimeError('No scan_id in upload response')
    logger.info('Upload accepted, scan ID: %s', scan_id)
    return data


def _poll_scan_status(
    server_url: str,
    token: str,
    scan_id: str,
    timeout: int,
) -> dict:
    """Poll Beetle until the scan reaches completed or failed state."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        resp = requests.get(
            f'{server_url}/api/scans/{scan_id}/status',
            headers=_api_headers(token),
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        status = data.get('status', 'unknown')
        logger.info('Scan %s status: %s', scan_id, status)
        if status in ('completed', 'failed'):
            return data
        time.sleep(3)
    raise TimeoutError(f'Scan {scan_id} did not complete within {timeout} seconds')


def _fetch_results(
    server_url: str,
    token: str,
    scan_id: str,
) -> dict:
    """Fetch the full scan results JSON.

    Large iOS/Android scans can produce multi-gigabyte JSON payloads.
    We stream the response to a temporary file and parse from disk to avoid
    loading the entire payload into memory and to survive slow transfers.
    """
    logger.info('Fetching full scan results for %s', scan_id)
    resp = requests.get(
        f'{server_url}/api/scans/{scan_id}',
        headers=_api_headers(token),
        stream=True,
        timeout=(30, 600),  # (connect, read) - allow up to 10 minutes
    )
    resp.raise_for_status()

    tmp_path = Path(f'{scan_id}_results.tmp.json')
    try:
        total_bytes = 0
        with tmp_path.open('wb') as fh:
            for chunk in resp.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    fh.write(chunk)
                    total_bytes += len(chunk)
        logger.info('Downloaded %.1f MB of results for %s', total_bytes / (1024 * 1024), scan_id)
        with tmp_path.open('r', encoding='utf-8') as fh:
            return json.load(fh)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def _fetch_findings(
    server_url: str,
    token: str,
    scan_id: str,
) -> dict:
    """Fetch the findings list for the scan."""
    logger.info('Fetching findings for %s', scan_id)
    resp = requests.get(
        f'{server_url}/api/scans/{scan_id}/findings',
        headers=_api_headers(token),
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()


def _fetch_sarif(
    server_url: str,
    token: str,
    scan_id: str,
) -> str:
    """Fetch the SARIF export as a JSON string."""
    logger.info('Fetching SARIF export for %s', scan_id)
    resp = requests.get(
        f'{server_url}/api/scans/{scan_id}/sarif',
        headers=_api_headers(token),
        timeout=60,
    )
    resp.raise_for_status()
    return resp.text


def _fetch_pdf_report(
    server_url: str,
    token: str,
    results: dict,
    theme: str = 'light',
    findings_scope: str = 'application',
) -> bytes:
    """Generate and fetch the executive/technical PDF report."""
    logger.info('Generating PDF report')
    payload = {
        'results': results,
        'theme': theme,
        'findings_scope': findings_scope,
    }
    resp = requests.post(
        f'{server_url}/api/report',
        json=payload,
        headers=_api_headers(token),
        timeout=120,
    )
    resp.raise_for_status()
    return resp.content


def _fetch_compliance_pdf(
    server_url: str,
    token: str,
    results: dict,
    framework: str = 'masvs',
    theme: str = 'light',
) -> bytes:
    """Generate and fetch the compliance-mapped PDF report."""
    logger.info('Generating %s compliance PDF report', framework)
    payload = {
        'results': results,
        'framework': framework,
        'theme': theme,
    }
    resp = requests.post(
        f'{server_url}/api/report/compliance',
        json=payload,
        headers=_api_headers(token),
        timeout=120,
    )
    resp.raise_for_status()
    return resp.content


def _save_reports(
    output_dir: Path,
    app_name: str,
    scan_id: str,
    results: dict,
    findings: dict,
    sarif_text: str,
    pdf_report: Optional[bytes],
    compliance_pdf: Optional[bytes],
) -> list[Path]:
    """Save all downloaded artifacts to the output directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_name = ''.join(c if c.isalnum() or c in ' ._-' else '_' for c in app_name)
    base = f'{safe_name}_{scan_id[:8]}'

    saved: list[Path] = []

    results_path = output_dir / f'{base}_results.json'
    results_path.write_text(json.dumps(results, indent=2), encoding='utf-8')
    saved.append(results_path)
    logger.info('Results JSON saved: %s', results_path)

    findings_path = output_dir / f'{base}_findings.json'
    findings_path.write_text(json.dumps(findings, indent=2), encoding='utf-8')
    saved.append(findings_path)
    logger.info('Findings JSON saved: %s', findings_path)

    sarif_path = output_dir / f'{base}.sarif.json'
    sarif_path.write_text(sarif_text, encoding='utf-8')
    saved.append(sarif_path)
    logger.info('SARIF saved: %s', sarif_path)

    if pdf_report:
        pdf_path = output_dir / f'{base}.pdf'
        pdf_path.write_bytes(pdf_report)
        saved.append(pdf_path)
        logger.info('PDF report saved: %s', pdf_path)

    if compliance_pdf:
        compliance_path = output_dir / f'{base}_compliance_masvs.pdf'
        compliance_path.write_bytes(compliance_pdf)
        saved.append(compliance_path)
        logger.info('Compliance PDF saved: %s', compliance_path)

    return saved


def _print_summary(
    file_path: Path,
    server_url: str,
    scan_id: str,
    saved_paths: list[Path],
    results: dict,
) -> None:
    """Print a concise summary of the scan."""
    app_info = results.get('app_info', {})
    app_name = results.get('app_name', app_info.get('app_name', file_path.stem))
    package = app_info.get('package', results.get('package_name', results.get('bundle_id', 'Unknown')))
    version = app_info.get('version_name', results.get('version_name', results.get('version', 'Unknown')))

    score_obj = results.get('score', {})
    if isinstance(score_obj, dict):
        grade = score_obj.get('grade', 'N/A')
        score = score_obj.get('score', 'N/A')
        risk = score_obj.get('risk', 'N/A')
    else:
        grade = score_obj or 'N/A'
        score = 'N/A'
        risk = 'N/A'

    severity_summary = results.get('severity_summary', {})
    if isinstance(severity_summary, dict):
        findings_count = sum(severity_summary.values())
        severity_breakdown = ', '.join(f'{k}={v}' for k, v in severity_summary.items())
    else:
        findings_count = 'N/A'
        severity_breakdown = 'N/A'

    print('\nBeetle Scan Summary')
    print('===================')
    print(f'File:           {file_path}')
    print(f'Server:         {server_url}')
    print(f'Scan ID:        {scan_id}')
    print(f'App name:       {app_name}')
    print(f'Package:        {package}')
    print(f'Version:        {version}')
    print(f'Grade / Score:  {grade} / {score} (risk: {risk})')
    print(f'Findings:       {findings_count} ({severity_breakdown})')
    print('Reports:')
    for p in saved_paths:
        print(f'  - {p}')


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Upload a mobile binary to a local Beetle server, run a '
                      'static analysis, and download JSON/SARIF/PDF reports.',
    )
    parser.add_argument(
        '-f', '--file',
        type=Path,
        help='Path to the APK or IPA file to scan.',
    )
    parser.add_argument(
        '-s', '--server-url',
        default=os.environ.get('BEETLE_SERVER_URL', DEFAULT_SERVER_URL),
        help=f'Beetle server base URL. Default: {DEFAULT_SERVER_URL}',
    )
    parser.add_argument(
        '-b', '--beetle-dir',
        type=Path,
        default=DEFAULT_BEETLE_DIR,
        help=f'Path to the Beetle project directory (set BEETLE_DIR or pass -b). Default: {DEFAULT_BEETLE_DIR}',
    )
    parser.add_argument(
        '-o', '--output-dir',
        type=Path,
        default=Path(os.environ.get('BEETLE_OUTPUT_DIR', DEFAULT_OUTPUT_DIR)),
        help=f'Directory for downloaded reports. Default: {DEFAULT_OUTPUT_DIR}',
    )
    parser.add_argument(
        '-u', '--username',
        default=os.environ.get('BEETLE_USERNAME', 'beetle'),
        help='Beetle admin username. Default: beetle',
    )
    parser.add_argument(
        '-p', '--password',
        default=os.environ.get('BEETLE_PASSWORD', 'beetle'),
        help='Beetle admin password. Default: beetle',
    )
    parser.add_argument(
        '--no-auto-start',
        action='store_true',
        help='Fail if Beetle is not reachable instead of starting it with Docker Compose.',
    )
    parser.add_argument(
        '--rescan',
        action='store_true',
        help='Always upload and scan, even if a completed scan for the same file hash already exists on the server.',
    )
    parser.add_argument(
        '--shutdown',
        action='store_true',
        help='Run docker compose down after the scan if this script started Beetle.',
    )
    parser.add_argument(
        '--shutdown-only',
        action='store_true',
        help='Only run docker compose down and then exit.',
    )
    parser.add_argument(
        '--foreground',
        action='store_true',
        help='Run docker compose up in the foreground instead of detached mode.',
    )
    parser.add_argument(
        '--no-pdf',
        action='store_true',
        help='Skip downloading the PDF report.',
    )
    parser.add_argument(
        '--no-compliance-pdf',
        action='store_true',
        help='Skip downloading the MASVS compliance PDF report.',
    )
    parser.add_argument(
        '--server-start-timeout',
        type=int,
        default=int(os.environ.get('BEETLE_START_TIMEOUT', '180')),
        help='Seconds to wait for Beetle to become ready. Default: 180',
    )
    parser.add_argument(
        '--scan-timeout',
        type=int,
        default=int(os.environ.get('BEETLE_SCAN_TIMEOUT', '1200')),
        help='Seconds to wait for the scan to complete. Default: 1200',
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

    if args.shutdown_only:
        _stop_beetle(args.beetle_dir)
        return 0

    started_docker = False
    try:
        if not _is_server_up(server_url):
            if args.no_auto_start:
                logger.error(
                    'Beetle server is not reachable at %s and --no-auto-start was specified.',
                    server_url,
                )
                return 1
            _start_beetle(args.beetle_dir, detached=not args.foreground)
            started_docker = True
            if not _wait_for_server(server_url, args.server_start_timeout):
                logger.error(
                    'Beetle did not become ready within %s seconds.',
                    args.server_start_timeout,
                )
                return 1
        else:
            logger.info('Beetle server is already running at %s', server_url)

        token = _login(server_url, args.username, args.password)

        file_hash = _apk_md5(app_file)
        existing_scan: Optional[dict] = None
        if not args.rescan:
            existing_scan = _find_existing_scan(server_url, token, file_hash)
            if existing_scan:
                logger.info(
                    'Reusing existing Beetle scan for %s (hash %s)',
                    app_file.name,
                    file_hash,
                )

        if existing_scan:
            scan_id = existing_scan.get('id') or existing_scan.get('scan_id')
            if not scan_id:
                logger.error('Existing Beetle scan has no scan_id; falling back to fresh scan')
                existing_scan = None

        if not existing_scan:
            upload_info = _upload_file(server_url, token, app_file)
            scan_id = upload_info['scan_id']

            final_status = _poll_scan_status(
                server_url,
                token,
                scan_id,
                timeout=args.scan_timeout,
            )
            if final_status.get('status') == 'failed':
                logger.error('Scan failed: %s', final_status)
                return 1

        results = _fetch_results(server_url, token, scan_id)
        findings = _fetch_findings(server_url, token, scan_id)
        sarif_text = _fetch_sarif(server_url, token, scan_id)

        pdf_report: Optional[bytes] = None
        if not args.no_pdf:
            try:
                pdf_report = _fetch_pdf_report(server_url, token, results)
            except Exception:
                logger.exception('Could not generate PDF report')

        compliance_pdf: Optional[bytes] = None
        if not args.no_compliance_pdf:
            try:
                compliance_pdf = _fetch_compliance_pdf(
                    server_url,
                    token,
                    results,
                    framework='masvs',
                )
            except Exception:
                logger.exception('Could not generate compliance PDF report')

        saved_paths = _save_reports(
            args.output_dir,
            results.get('app_name', app_file.stem),
            scan_id,
            results,
            findings,
            sarif_text,
            pdf_report,
            compliance_pdf,
        )
        _print_summary(app_file, server_url, scan_id, saved_paths, results)
    finally:
        if args.shutdown and started_docker:
            _stop_beetle(args.beetle_dir)

    return 0


if __name__ == '__main__':
    sys.exit(main())
