#!/usr/bin/env python3
"""Map a Beetle static-analysis report to OWASP MASTG test cases.

Reads the findings JSON produced by `beetle_scanner.py` (or the `findings`
field from a full Beetle results JSON), cross-references each finding with
relevant OWASP MASTG test IDs using Beetle's built-in MASVS tags and keyword
fallback, and optionally validates referenced file paths against a
jadx-decompiled source tree.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
from pathlib import Path
from typing import Optional

# Allow importing the sibling mastg_ids helper for v2 identifier migration.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mastg_ids  # type: ignore  # noqa: E402

logger = logging.getLogger('beetle_mastg_mapper')

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent.parent / 'tmp' / 'beetle-mastg-mappings'

# Direct MASVS v2 -> MASTG test-ID mapping. MASTG IDs follow the skill's MASTG guides.
MASVS_TO_MASTG: dict[str, list[str]] = {
    'MASVS-STORAGE-1': ['MSTG-STORAGE-1'],
    'MASVS-STORAGE-2': ['MSTG-STORAGE-2'],
    'MASVS-STORAGE-3': ['MSTG-STORAGE-3'],
    'MASVS-CRYPTO-1': ['MSTG-CRYPTO-1'],
    'MASVS-CRYPTO-2': ['MSTG-CRYPTO-2', 'MSTG-CRYPTO-3', 'MSTG-CRYPTO-4', 'MSTG-CRYPTO-5', 'MSTG-CRYPTO-6'],
    'MASVS-NETWORK-1': ['MSTG-NETWORK-1'],
    'MASVS-NETWORK-2': ['MSTG-NETWORK-2', 'MSTG-NETWORK-3', 'MSTG-NETWORK-4'],
    'MASVS-PLATFORM-1': ['MSTG-PLATFORM-1'],
    'MASVS-PLATFORM-2': ['MSTG-PLATFORM-2'],
    'MASVS-PLATFORM-3': ['MSTG-PLATFORM-3'],
    'MASVS-CODE-2': ['MSTG-CODE-2', 'MSTG-PLATFORM-2'],
    'MASVS-RESILIENCE-1': ['MSTG-RESILIENCE-1'],
    'MASVS-RESILIENCE-2': ['MSTG-RESILIENCE-2'],
    'MASVS-RESILIENCE-3': ['MSTG-RESILIENCE-3'],
    'MASVS-RESILIENCE-4': ['MSTG-RESILIENCE-4'],
    'MASVS-PRIVACY-1': ['MSTG-STORAGE-1', 'MSTG-STORAGE-2'],
    'MASVS-AUTH-1': ['MSTG-AUTH-1'],
    'MASVS-AUTH-2': ['MSTG-AUTH-2'],
}

# Keyword-based fallback for findings without explicit MASVS tags.
KEYWORD_RULES: list[tuple[set[str], list[str]]] = [
    ({'certificate', 'validation'}, ['MSTG-NETWORK-3', 'MSTG-NETWORK-4']),
    ({'pinning'}, ['MSTG-NETWORK-3', 'MSTG-NETWORK-4']),
    ({'mitm'}, ['MSTG-NETWORK-3', 'MSTG-NETWORK-4']),
    ({'cleartext'}, ['MSTG-NETWORK-1']),
    ({'secret'}, ['MSTG-STORAGE-4']),
    ({'hardcoded'}, ['MSTG-STORAGE-4']),
    ({'api', 'key'}, ['MSTG-STORAGE-4', 'MSTG-AUTH-1']),
    ({'logging'}, ['MSTG-STORAGE-3']),
    ({'log'}, ['MSTG-STORAGE-3']),
    ({'external', 'storage'}, ['MSTG-STORAGE-1', 'MSTG-STORAGE-2']),
    ({'shared', 'preferences'}, ['MSTG-STORAGE-1', 'MSTG-STORAGE-2']),
    ({'sqlite', 'raw'}, ['MSTG-CODE-2', 'MSTG-PLATFORM-2']),
    ({'sql', 'injection'}, ['MSTG-CODE-2', 'MSTG-PLATFORM-2']),
    ({'crypto'}, ['MSTG-CRYPTO-1', 'MSTG-CRYPTO-2', 'MSTG-CRYPTO-3', 'MSTG-CRYPTO-4', 'MSTG-CRYPTO-5', 'MSTG-CRYPTO-6']),
    ({'sha1'}, ['MSTG-CRYPTO-4']),
    ({'md5'}, ['MSTG-CRYPTO-4']),
    ({'random'}, ['MSTG-CRYPTO-6']),
    ({'exported'}, ['MSTG-PLATFORM-1', 'MSTG-PLATFORM-2']),
    ({'webview'}, ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6']),
    ({'javascript', 'bridge'}, ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6']),
    ({'clipboard'}, ['MSTG-PLATFORM-4']),
    ({'permission'}, ['MASTG-TEST-0254', 'MSTG-PLATFORM-1', 'MSTG-PLATFORM-2']),
    ({'tracker'}, ['MASTG-TEST-0318', 'MSTG-STORAGE-4']),
    ({'privacy'}, ['MASTG-TEST-0318', 'MSTG-STORAGE-4']),
    ({'root'}, ['MSTG-RESILIENCE-1']),
    ({'emulator'}, ['MSTG-RESILIENCE-1']),
    ({'debug'}, ['MSTG-RESILIENCE-2']),
    ({'obfuscat'}, ['MSTG-RESILIENCE-3']),
    ({'tamper'}, ['MSTG-RESILIENCE-4']),
    ({'backup'}, ['MSTG-STORAGE-2']),
    ({'binary', 'hardening'}, ['MSTG-RESILIENCE-1']),
    ({'nx'}, ['MSTG-RESILIENCE-1']),
    ({'pie'}, ['MSTG-RESILIENCE-1']),
    ({'stack', 'canary'}, ['MSTG-RESILIENCE-1']),
    ({'third', 'party', 'sdk'}, ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6']),
    ({'attack', 'chain', 'storage'}, ['MSTG-STORAGE-1', 'MSTG-STORAGE-2']),
    ({'insecure', 'local', 'storage'}, ['MSTG-STORAGE-1', 'MSTG-STORAGE-2']),
    ({'attack', 'chain'}, ['MSTG-UNKNOWN']),
    ({'attack', 'surface'}, ['MSTG-UNKNOWN']),
    ({'behavior', 'analysis'}, ['MSTG-UNKNOWN']),
    ({'debugprobeskt'}, ['MSTG-CODE-2', 'MSTG-RESILIENCE-2']),
]


def _normalize(text: Optional[str]) -> str:
    """Lower-case and keep only alphanumeric/underscore for keyword matching."""
    if not text:
        return ''
    return re.sub(r'[^a-z0-9_]', '_', text.lower())


def _map_masvs_to_mastg(masvs_tag: Optional[str]) -> list[str]:
    """Convert a MASVS tag to the corresponding MASTG test IDs."""
    if not masvs_tag:
        return []
    tag = masvs_tag.strip().upper()
    if tag in MASVS_TO_MASTG:
        return MASVS_TO_MASTG[tag]
    return []


def _map_by_keywords(title: str, category: str, description: str) -> list[str]:
    """Map a finding to MASTG IDs using keyword matching."""
    combined = set((_normalize(title) + '_' + _normalize(category) + '_' + _normalize(description)).split('_'))
    for keywords, ids in KEYWORD_RULES:
        if keywords.issubset(combined):
            return ids
    return []


def _map_finding(finding: dict) -> list[str]:
    """Return the MASTG IDs for a Beetle finding.

    Legacy ``MSTG-XXX-N`` identifiers are migrated to modern ``MASVS-XXX-N``
    (MASTG v2) on the way out, so downstream reports use the v2 taxonomy.
    """
    def _v2(ids):
        return [mastg_ids.legacy_to_masvs(x) for x in ids]

    # Prefer explicit MASVS tag.
    masvs_ids = _map_masvs_to_mastg(finding.get('masvs'))
    if masvs_ids:
        return _v2(masvs_ids)

    # Fallback to keyword matching.
    title = finding.get('title', '')
    category = finding.get('category', '')
    description = finding.get('description', '')
    keyword_ids = _map_by_keywords(title, category, description)
    if keyword_ids:
        return _v2(keyword_ids)

    return ['MSTG-UNKNOWN']


def _severity_sort_key(severity: str) -> int:
    order = {'critical': 5, 'high': 4, 'medium': 3, 'low': 2, 'info': 1}
    return order.get(severity.lower(), 0)


def _validate_file_ref(file_path: Optional[str], decompiled_dir: Path) -> dict:
    """Check whether a referenced file exists in the decompiled tree."""
    if not file_path:
        return {'exists': False, 'resolved': None}
    candidates = [
        decompiled_dir / file_path,
        decompiled_dir / 'sources' / file_path,
        decompiled_dir / 'resources' / file_path,
    ]
    found = next((c for c in candidates if c.exists()), None)
    return {
        'exists': found is not None,
        'resolved': str(found) if found else None,
    }


def _load_findings(report_path: Path) -> tuple[list[dict], dict]:
    """Load findings from a Beetle findings JSON or full results JSON.

    If the input is a `*_findings.json` file, the companion `*_results.json`
    file is used to enrich app metadata.
    """
    data = json.loads(report_path.read_text(encoding='utf-8'))
    metadata: dict = {}

    try:
        from output_validator import validate_beetle_report
        _vw = validate_beetle_report(data)
        if _vw:
            import logging as _logging
            _lg = _logging.getLogger(__name__)
            for _w in _vw:
                _lg.warning('[validate] %s', _w)
    except ImportError:
        pass

    if 'findings' in data and isinstance(data['findings'], list) and data.get('count') is not None:
        # Dedicated findings file; try to load companion results JSON.
        name = report_path.name
        if name.endswith('_findings.json'):
            results_name = name[:-len('_findings.json')] + '_results.json'
            results_path = report_path.parent / results_name
            if results_path.exists():
                try:
                    metadata = json.loads(results_path.read_text(encoding='utf-8'))
                    logger.info('Loaded companion results metadata from %s', results_path)
                except Exception:
                    pass
        return data['findings'], metadata or data

    if 'findings' in data and isinstance(data['findings'], list):
        # Full results JSON.
        return data['findings'], data

    raise ValueError(f'No findings found in {report_path}')


def _build_markdown(
    app_info: dict,
    findings: list[dict],
    decompiled_dir: Optional[Path],
) -> str:
    """Render the mapped findings as Markdown."""
    lines: list[str] = []
    lines.append('# Beetle -> OWASP MASTG Mapping Report')
    lines.append('')
    lines.append(f"- **App name:** {app_info.get('app_name', 'Unknown')}")
    lines.append(f"- **Package:** {app_info.get('package', 'Unknown')}")
    lines.append(f"- **Version:** {app_info.get('version_name', 'Unknown')} ({app_info.get('version_code', '')})")
    lines.append(f"- **SHA256:** {app_info.get('sha256', '')}")
    if decompiled_dir:
        lines.append(f"- **Decompiled sources:** {decompiled_dir.resolve()}")
    lines.append('')

    # Summary table
    lines.append('## Summary')
    lines.append('')
    lines.append('| Severity | Count |')
    lines.append('|---|---|')
    severity_counts: dict[str, int] = {}
    for f in findings:
        severity_counts[f['severity']] = severity_counts.get(f['severity'], 0) + 1
    for sev in sorted(severity_counts, key=_severity_sort_key, reverse=True):
        lines.append(f'| {sev.capitalize()} | {severity_counts[sev]} |')
    lines.append('')

    # Findings overview table
    lines.append('## Findings Overview')
    lines.append('')
    lines.append('| Severity | Category | MASTG IDs | Title | File |')
    lines.append('|---|---|---|---|---|')
    for finding in sorted(findings, key=lambda x: _severity_sort_key(x['severity']), reverse=True):
        mastg_ids = _map_finding(finding)
        title = (finding.get('title') or '').replace('\n', ' ').replace('|', '\\|')[:100]
        category = (finding.get('category') or '').replace('|', '\\|')
        file_path = finding.get('file_path', '')
        file_cell = f'`{file_path}`' if file_path else ''
        lines.append(
            f"| {finding.get('severity', 'info')} | {category} | {', '.join(mastg_ids)} | {title} | {file_cell} |"
        )
    lines.append('')

    # Detailed findings grouped by MASTG ID
    lines.append('## Detailed Findings by MASTG ID')
    lines.append('')
    mastg_map: dict[str, list[dict]] = {}
    for finding in findings:
        mastg_ids = _map_finding(finding)
        for mid in mastg_ids:
            mastg_map.setdefault(mid, []).append(finding)

    for mastg_id in sorted(mastg_map, key=lambda x: (x != 'MSTG-UNKNOWN', x)):
        lines.append(f'### {mastg_id}')
        lines.append('')
        for finding in sorted(
            mastg_map[mastg_id],
            key=lambda x: _severity_sort_key(x['severity']),
            reverse=True,
        ):
            title = finding.get('title', '')
            category = finding.get('category', '')
            file_path = finding.get('file_path', '')
            line_number = finding.get('line_number', '')
            file_cell = f'`{file_path}' + (f':{line_number}' if line_number else '') + '`'
            lines.append(
                f"- **[{finding['severity'].upper()}]** {category} — {title} ({file_cell})"
            )
        lines.append('')

    # Full detail per finding
    lines.append('## Full Finding Details')
    lines.append('')
    for finding in sorted(findings, key=lambda x: _severity_sort_key(x['severity']), reverse=True):
        mastg_ids = _map_finding(finding)
        lines.append(f"### [{finding['severity'].upper()}] {finding.get('category', '')} — {finding.get('title', '')}")
        lines.append('')
        lines.append(f"- **MASTG IDs:** {', '.join(mastg_ids)}")
        if finding.get('masvs'):
            lines.append(f"- **MASVS:** {finding['masvs']}")
        if finding.get('owasp'):
            lines.append(f"- **OWASP Mobile:** {finding['owasp']}")
        if finding.get('cwe'):
            lines.append(f"- **CWE:** {finding['cwe']}")
        if finding.get('cvss'):
            lines.append(f"- **CVSS:** {finding['cvss']}")
        if finding.get('confidence'):
            lines.append(f"- **Confidence:** {finding['confidence']}")
        if finding.get('exploitability'):
            lines.append(f"- **Exploitability:** {finding['exploitability']}")
        if finding.get('description'):
            desc = finding['description'].replace('\n', ' ').replace('|', '\\|')[:500]
            lines.append(f"- **Description:** {desc}")
        if finding.get('recommendation'):
            rec = finding['recommendation'].replace('\n', ' ').replace('|', '\\|')[:500]
            lines.append(f"- **Recommendation:** {rec}")
        if finding.get('file_path'):
            file_path = finding['file_path']
            line_number = finding.get('line_number')
            status = 'not in decompiled tree'
            resolved = None
            if decompiled_dir:
                ref = _validate_file_ref(file_path, decompiled_dir)
                status = 'found' if ref['exists'] else 'not in decompiled tree'
                resolved = ref.get('resolved')
            loc = f'`{file_path}' + (f':{line_number}' if line_number else '') + '`'
            if resolved:
                lines.append(f"- **Location:** {loc} — {status} (`{resolved}`)")
            else:
                lines.append(f"- **Location:** {loc} — {status}")
        lines.append('')

    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Map a Beetle findings report to OWASP MASTG test cases.',
    )
    parser.add_argument(
        '-r', '--report',
        required=True,
        type=Path,
        help='Path to the Beetle findings JSON or full results JSON.',
    )
    parser.add_argument(
        '-d', '--decompiled-dir',
        type=Path,
        help='Optional path to jadx-decompiled sources for file-existence checks.',
    )
    parser.add_argument(
        '-o', '--output-dir',
        type=Path,
        default=Path(os.environ.get('BEETLE_MASTG_OUTPUT_DIR', DEFAULT_OUTPUT_DIR)),
        help=f'Directory for the mapping report. Default: {DEFAULT_OUTPUT_DIR}',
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
        findings, raw = _load_findings(report_path)
    except (json.JSONDecodeError, ValueError) as exc:
        logger.error('Invalid report: %s', exc)
        return 1

    app_info = raw.get('app_info', {})
    if not app_info.get('app_name'):
        app_info['app_name'] = raw.get('app_name', report_path.stem)

    decompiled_dir: Optional[Path] = None
    if args.decompiled_dir:
        decompiled_dir = args.decompiled_dir
        if not decompiled_dir.exists():
            logger.warning('Decompiled directory does not exist: %s', decompiled_dir)
            decompiled_dir = None

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', app_info.get('app_name', 'app')) or 'app'
    md_path = output_dir / f'{safe_name}_{app_info.get("md5", "")[:8]}_beetle_mastg.md'
    md_path.write_text(_build_markdown(app_info, findings, decompiled_dir), encoding='utf-8')

    print('\nBeetle -> MASTG Mapping Summary')
    print('===============================')
    print(f"App:         {app_info.get('app_name', 'Unknown')} ({app_info.get('package', 'Unknown')})")
    print(f"Findings:    {len(findings)}")
    if decompiled_dir:
        print(f"Sources:     {decompiled_dir.resolve()}")
    print(f"Report:      {md_path.resolve()}")

    return 0


if __name__ == '__main__':
    sys.exit(main())
