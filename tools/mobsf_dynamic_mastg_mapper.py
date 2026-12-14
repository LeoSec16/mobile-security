#!/usr/bin/env python3
"""Map a MobSF dynamic-analysis JSON report to OWASP MASTG test cases.

Produces a Markdown triage document grouped by MASTG test ID so runtime
findings (URLs, domains, files, trackers, TLS tests, API monitor, Frida logs)
can be traced back to the relevant MASTG test area.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Optional

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent.parent / 'tmp' / 'mobsf-dynamic-mastg-mappings'

logger = logging.getLogger('mobsf_dynamic_mastg_mapper')


def _mastg_title(mastg_id: str) -> str:
    titles = {
        'MSTG-NETWORK-1': 'Network: Cleartext traffic not used',
        'MSTG-NETWORK-2': 'Network: Sensitive data over secure channel',
        'MSTG-NETWORK-3': 'Network: Certificate validation',
        'MSTG-NETWORK-4': 'Network: Certificate pinning',
        'MSTG-NETWORK-6': 'Network: Endpoint discovery / third-party services',
        'MSTG-STORAGE-1': 'Storage: Private app data stored securely',
        'MSTG-STORAGE-2': 'Storage: No sensitive data in logs/backups',
        'MSTG-STORAGE-6': 'Storage: Sensitive data not kept longer than needed',
        'MSTG-STORAGE-12': 'Storage: No sensitive data in analytics/telemetry',
        'MSTG-CRYPTO-1': 'Crypto: Use of proven cryptography',
        'MSTG-CRYPTO-2': 'Crypto: Key management',
        'MSTG-CRYPTO-3': 'Crypto: Random generation',
        'MSTG-PLATFORM-1': 'Platform: Principle of least privilege / permissions',
        'MSTG-PLATFORM-2': 'Platform: No sensitive data via IPC',
        'MSTG-PLATFORM-4': 'Platform: Clipboard / screen capture protected',
        'MSTG-RESILIENCE-1': 'Resilience: Root detection',
        'MSTG-RESILIENCE-2': 'Resilience: Anti-debugging',
        'MSTG-RESILIENCE-3': 'Resilience: Obfuscation',
        'MSTG-RESILIENCE-4': 'Resilience: Tamper detection',
        'MSTG-INFO-1': 'Info: Attack surface / useful metadata',
    }
    return titles.get(mastg_id, '')


def _add(mapping: dict, mastg_id: str, item: str) -> None:
    if not item:
        return
    mapping[mastg_id].add(item)


def _map_urls(urls: list[str]) -> dict:
    mapping: dict[str, set[str]] = defaultdict(set)
    for url in urls:
        if url.startswith('http://'):
            _add(mapping, 'MSTG-NETWORK-1', f'Cleartext URL: {url}')
        if url.startswith('https://'):
            _add(mapping, 'MSTG-NETWORK-2', f'HTTPS endpoint: {url}')
        if url.startswith('file://') or url.startswith('data:'):
            _add(mapping, 'MSTG-PLATFORM-2', f'Local/data URI loaded: {url}')
        if any(k in url.lower() for k in ('firebase', 'crashlytics', 'analytics', 'telemetry', 'webengage')):
            _add(mapping, 'MSTG-STORAGE-12', f'Telemetry/analytics URL: {url}')
    return mapping


def _map_domains(domains: dict) -> dict:
    mapping: dict[str, set[str]] = defaultdict(set)
    for domain, meta in domains.items():
        _add(mapping, 'MSTG-NETWORK-6', f'External domain contacted: {domain}')
        if meta.get('bad') == 'yes':
            _add(mapping, 'MSTG-NETWORK-2', f'Malicious/flagged domain: {domain}')
    return mapping


def _map_files(files: list[dict]) -> dict:
    mapping: dict[str, set[str]] = defaultdict(set)
    for f in files:
        typ = f.get('type', 'others')
        path = f.get('file', '')
        if not path:
            continue
        fname = Path(path).name.lower()
        if typ == 'sqlite' or fname.endswith(('.db', '.sqlite', '.sqlite3')):
            _add(mapping, 'MSTG-STORAGE-1', f'SQLite database: {path}')
        elif typ == 'xml' or 'shared_prefs' in path or fname.endswith('.xml'):
            _add(mapping, 'MSTG-STORAGE-2', f'SharedPreferences/XML: {path}')
        elif 'clipboard' in path or 'clip' in fname:
            _add(mapping, 'MSTG-PLATFORM-4', f'Clipboard-related file: {path}')
        elif typ == 'others':
            _add(mapping, 'MSTG-STORAGE-6', f'Runtime file: {path}')
    return mapping


def _map_tls_tests(tls_tests: Optional[dict]) -> dict:
    mapping: dict[str, set[str]] = defaultdict(set)
    if not tls_tests:
        return mapping
    results = tls_tests if isinstance(tls_tests, dict) else {}
    for test, result in results.items():
        _add(mapping, 'MSTG-NETWORK-3', f'TLS test `{test}`: {result}')
    return mapping


def _map_ssl_bypass(ssl_bypass: Optional[dict]) -> dict:
    """Map the standalone analyzer's ssl_bypass verdict to MSTG-NETWORK-4.

    ``tools/android_dynamic_analyzer.py --ssl-bypass`` reports which pinning
    mechanisms it had to neutralise. Any hook that fired is direct evidence the
    app pins certificates, which is what MSTG-NETWORK-4 asks about.
    """
    mapping: dict[str, set[str]] = defaultdict(set)
    if not ssl_bypass or not isinstance(ssl_bypass, dict):
        return mapping
    if not ssl_bypass.get('enabled'):
        return mapping

    verdict = ssl_bypass.get('verdict', '')
    fired = ssl_bypass.get('fired') or []

    if ssl_bypass.get('bridge_unavailable'):
        _add(
            mapping,
            'MSTG-NETWORK-4',
            'Pinning bypass could not run: Frida Java bridge unavailable '
            '(verify frida client/server versions and device ABI)',
        )
    elif fired:
        _add(mapping, 'MSTG-NETWORK-4', 'Certificate pinning detected and bypassed at runtime')
        for hook in fired:
            _add(mapping, 'MSTG-NETWORK-4', f'Pinning bypass fired: {hook}')
    elif verdict == 'hooks_installed_no_traffic':
        _add(mapping, 'MSTG-NETWORK-4', 'Pinning hooks installed but no pinned traffic observed')
    elif verdict == 'no_pinning_observed':
        _add(mapping, 'MSTG-NETWORK-4', 'No certificate pinning mechanisms observed at runtime')
    return mapping


def _map_trackers(trackers: dict) -> dict:
    mapping: dict[str, set[str]] = defaultdict(set)
    if not trackers:
        return mapping
    for tracker in trackers.get('trackers', []):
        name = tracker.get('name', 'unknown')
        _add(mapping, 'MSTG-STORAGE-12', f'Runtime tracker: {name}')
        _add(mapping, 'MSTG-PLATFORM-1', f'Permission/privacy-relevant tracker: {name}')
    return mapping


def _map_apimon(apimon: Optional[dict]) -> dict:
    mapping: dict[str, set[str]] = defaultdict(set)
    if not apimon:
        return mapping
    # API monitor structure varies; treat keys as API names.
    for api_name, details in apimon.items():
        api_lower = api_name.lower()
        if any(k in api_lower for k in ('ssl', 'tls', 'trustmanager', 'x509', 'certificate')):
            _add(mapping, 'MSTG-NETWORK-4', f'Crypto/SSL API monitored: {api_name}')
        if any(k in api_lower for k in ('cipher', 'encrypt', 'decrypt', 'aes', 'rsa', 'key', 'iv')):
            _add(mapping, 'MSTG-CRYPTO-1', f'Crypto API monitored: {api_name}')
        if any(k in api_lower for k in ('random', 'securerandom', 'math.random')):
            _add(mapping, 'MSTG-CRYPTO-3', f'Random API monitored: {api_name}')
        if any(k in api_lower for k in ('sharedpreferences', 'fileoutput', 'sqlite', 'getdatabasepath')):
            _add(mapping, 'MSTG-STORAGE-1', f'Storage API monitored: {api_name}')
        if any(k in api_lower for k in ('clipboard', 'screenshot', 'flag_secure')):
            _add(mapping, 'MSTG-PLATFORM-4', f'Clipboard/screen API monitored: {api_name}')
        if any(k in api_lower for k in ('startactivity', 'intent', 'broadcast', 'provider')):
            _add(mapping, 'MSTG-PLATFORM-2', f'IPC API monitored: {api_name}')
    return mapping


def _map_droidmon(droidmon: Optional[dict]) -> dict:
    mapping: dict[str, set[str]] = defaultdict(set)
    if not droidmon:
        return mapping
    for key, value in droidmon.items():
        key_lower = key.lower()
        if 'ssl' in key_lower or 'certificate' in key_lower:
            _add(mapping, 'MSTG-NETWORK-4', f'Droidmon SSL event: {key}')
        elif 'crypto' in key_lower:
            _add(mapping, 'MSTG-CRYPTO-1', f'Droidmon crypto event: {key}')
        elif 'file' in key_lower or 'sqlite' in key_lower:
            _add(mapping, 'MSTG-STORAGE-1', f'Droidmon storage event: {key}')
        elif 'clipboard' in key_lower:
            _add(mapping, 'MSTG-PLATFORM-4', f'Droidmon clipboard event: {key}')
        elif 'root' in key_lower:
            _add(mapping, 'MSTG-RESILIENCE-1', f'Droidmon root event: {key}')
        else:
            _add(mapping, 'MSTG-PLATFORM-1', f'Droidmon behavior: {key}')
    return mapping


def _map_frida_logs(frida_logs: Optional[dict]) -> dict:
    mapping: dict[str, set[str]] = defaultdict(set)
    if not frida_logs:
        return mapping
    text = json.dumps(frida_logs)
    text_lower = text.lower()
    if 'ssl' in text_lower or 'pinning' in text_lower or 'trustmanager' in text_lower:
        _add(mapping, 'MSTG-NETWORK-4', 'Frida log mentions SSL/pinning/TrustManager')
    if 'root' in text_lower or 'su' in text_lower or 'magisk' in text_lower:
        _add(mapping, 'MSTG-RESILIENCE-1', 'Frida log mentions root detection')
    if 'debug' in text_lower or 'debugger' in text_lower:
        _add(mapping, 'MSTG-RESILIENCE-2', 'Frida log mentions debugger detection')
    if 'aes' in text_lower or 'cipher' in text_lower or 'key' in text_lower:
        _add(mapping, 'MSTG-CRYPTO-1', 'Frida log mentions crypto operations')
    return mapping


def _map_drozer(drozer: Optional[dict]) -> dict:
    """Map drozer attack-surface findings (pre-mapped to MASTG IDs) into the dynamic mapping."""
    mapping: dict[str, set[str]] = defaultdict(set)
    if not drozer:
        return mapping
    mastg = drozer.get('mastg_mapping') if isinstance(drozer, dict) else None
    if not mastg:
        return mapping
    for mastg_id, items in mastg.items():
        for item in items:
            _add(mapping, mastg_id, f'[drozer] {item}')
    return mapping


def _map_report(report: dict) -> dict[str, set[str]]:
    mapping: dict[str, set[str]] = defaultdict(set)
    mapping.update(_map_urls(report.get('urls', [])))
    mapping.update(_map_domains(report.get('domains', {})))
    mapping.update(_map_files(report.get('files', [])))
    mapping.update(_map_tls_tests(report.get('tls_tests')))
    mapping.update(_map_ssl_bypass(report.get('ssl_bypass')))
    mapping.update(_map_trackers(report.get('trackers', {})))
    mapping.update(_map_apimon(report.get('apimon')))
    mapping.update(_map_droidmon(report.get('droidmon')))
    mapping.update(_map_frida_logs(report.get('frida_logs')))
    mapping.update(_map_drozer(report.get('drozer')))
    return mapping


def _write_markdown(
    output_dir: Path,
    app_name: str,
    file_hash: str,
    mapping: dict[str, set[str]],
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_name = ''.join(c if c.isalnum() or c in ' ._-' else '_' for c in app_name)
    base = f'{safe_name}_{file_hash[:8]}_dynamic_mastg'
    md_path = output_dir / f'{base}.md'

    lines = [
        '# MobSF Dynamic Analysis -> OWASP MASTG Mapping',
        '',
        f'**App:** {app_name}',
        f'**Hash:** {file_hash}',
        '',
        '## Summary',
        '',
        f'| MASTG IDs mapped | {len(mapping)} |',
        '',
    ]

    # Stable order: sort by MASTG ID
    for mastg_id in sorted(mapping.keys()):
        items = sorted(mapping[mastg_id])
        title = _mastg_title(mastg_id)
        lines.append(f'## {mastg_id} — {title}')
        lines.append('')
        for item in items:
            # Escape Markdown pipe characters
            safe_item = item.replace('|', '\\|')
            lines.append(f'- {safe_item}')
        lines.append('')

    md_path.write_text('\n'.join(lines), encoding='utf-8')
    logger.info('Dynamic MASTG mapping saved: %s', md_path)
    return md_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Map a MobSF dynamic-analysis JSON report to OWASP MASTG.',
    )
    parser.add_argument(
        '-r', '--report',
        required=True,
        type=Path,
        help='Path to the MobSF dynamic analysis JSON report.',
    )
    parser.add_argument(
        '-o', '--output-dir',
        type=Path,
        default=Path(os.environ.get('MOBSF_DYNAMIC_MASTG_OUTPUT_DIR', DEFAULT_OUTPUT_DIR)),
        help=f'Output directory for the Markdown mapping. Default: {DEFAULT_OUTPUT_DIR}',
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

    report_path: Path = args.report
    if not report_path.exists():
        logger.error('Report not found: %s', report_path)
        return 1

    try:
        report = json.loads(report_path.read_text(encoding='utf-8'))
    except Exception as exc:
        logger.error('Could not read report: %s', exc)
        return 1

    try:
        from output_validator import validate_dynamic_report
        for _w in validate_dynamic_report(report):
            logger.warning('[validate] %s', _w)
    except ImportError:
        pass

    file_hash = report.get('hash', report_path.stem)
    app_name = report.get('title', report_path.stem).replace('Dynamic Analysis', 'App').strip()
    package = report.get('package', '')
    if package and app_name == 'App':
        app_name = package

    mapping = _map_report(report)
    md_path = _write_markdown(args.output_dir, app_name, file_hash, mapping)

    print('\nMobSF Dynamic -> MASTG Mapping Summary')
    print('====================================')
    print(f'Report:      {report_path}')
    print(f'App name:    {app_name}')
    print(f'MASTG IDs:   {len(mapping)}')
    print(f'Mapping:     {md_path}')

    return 0


if __name__ == '__main__':
    sys.exit(main())
