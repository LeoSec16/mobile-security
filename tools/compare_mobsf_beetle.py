#!/usr/bin/env python3
"""Compare MobSF and Beetle static-analysis findings for an APK.

Reads a MobSF JSON report and a Beetle findings JSON, maps every finding to
OWASP MASTG test IDs using the same logic as the two mappers, and produces a
Markdown report grouped by MASTG ID. For each MASTG test area it shows what
MobSF found, what Beetle found, and which tool provided coverage.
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

# Import mapping helpers from the two mappers so we stay consistent.
sys.path.insert(0, str(Path(__file__).parent))
from mobsf_mastg_mapper import _map_to_mastg as _map_mobsf_to_mastg  # type: ignore
from mobsf_mastg_mapper import _extract_binary_findings  # type: ignore
from mobsf_mastg_mapper import (
    _extract_ios_info_plist_findings,
    _extract_ios_ats_findings,
    _extract_ios_permissions,
    _extract_ios_insecure_connections,
)
from beetle_mastg_mapper import _map_finding as _map_beetle_to_mastg  # type: ignore
from mobsf_dynamic_mastg_mapper import _map_report as _map_dynamic_to_mastg  # type: ignore

logger = logging.getLogger('compare_mobsf_beetle')

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent.parent / 'tmp' / 'mobsf-beetle-comparisons'


def _extract_mobsf_findings(report: dict) -> list[dict]:
    """Extract normalized findings from a MobSF report."""
    findings: list[dict] = []

    for rule, data in report.get('code_analysis', {}).get('findings', {}).items():
        metadata = data.get('metadata', {})
        title = metadata.get('description', rule).split('\n')[0]
        findings.append({
            'tool': 'MobSF',
            'rule': rule,
            'title': title,
            'category': 'code_analysis',
            'severity': metadata.get('severity', 'info'),
            'description': metadata.get('description', ''),
            'files': list(data.get('files', {}).keys()),
            'mastg_ids': _map_mobsf_to_mastg(rule, title, metadata.get('description', '')),
        })

    for item in report.get('manifest_analysis', {}).get('manifest_findings', []):
        rule = item.get('rule', '')
        title = item.get('title', '')
        findings.append({
            'tool': 'MobSF',
            'rule': rule,
            'title': title,
            'category': 'manifest_analysis',
            'severity': item.get('severity', 'info'),
            'description': item.get('description', ''),
            'files': [],
            'mastg_ids': _map_mobsf_to_mastg(rule, title, item.get('description', '')),
        })

    for idx, item in enumerate(report.get('network_security', {}).get('network_findings', []), start=1):
        title = item.get('description', '')
        findings.append({
            'tool': 'MobSF',
            'rule': f'network_security_{idx}',
            'title': title,
            'category': 'network_security',
            'severity': item.get('severity', 'info'),
            'description': title,
            'files': [],
            'mastg_ids': _map_mobsf_to_mastg('', title, title),
        })

    if report.get('secrets'):
        findings.append({
            'tool': 'MobSF',
            'rule': 'hardcoded_secrets',
            'title': 'Hardcoded secrets / sensitive strings detected',
            'category': 'secrets',
            'severity': 'high',
            'description': f"{len(report['secrets'])} potential secret(s) identified by MobSF.",
            'files': [],
            'mastg_ids': ['MSTG-STORAGE-4'],
        })

    for severity in ['critical', 'high', 'medium', 'low', 'info']:
        for item in report.get('appsec', {}).get(severity, []):
            title = item.get('title', '')
            findings.append({
                'tool': 'MobSF',
                'rule': item.get('rule', ''),
                'title': title,
                'category': 'appsec',
                'severity': severity,
                'description': item.get('description', ''),
                'files': [],
                'mastg_ids': _map_mobsf_to_mastg(item.get('rule', ''), title, item.get('description', '')),
            })

    # iOS-specific sections (only present in IPA reports).
    is_ios_report = any(k in report for k in ('info_plist_analysis', 'ats_analysis', 'insecure_connections'))
    if is_ios_report:
        for finding in _extract_ios_info_plist_findings(report):
            findings.append({
                'tool': 'MobSF',
                'rule': finding['rule'],
                'title': finding['title'],
                'category': 'info_plist',
                'severity': finding['severity'],
                'description': finding['description'],
                'files': [],
                'mastg_ids': _map_mobsf_to_mastg(finding['rule'], finding['title'], finding['description']),
            })
        for finding in _extract_ios_ats_findings(report):
            findings.append({
                'tool': 'MobSF',
                'rule': finding['rule'],
                'title': finding['title'],
                'category': 'ats',
                'severity': finding['severity'],
                'description': finding['description'],
                'files': [],
                'mastg_ids': _map_mobsf_to_mastg(finding['rule'], finding['title'], finding['description']),
            })
        for finding in _extract_ios_permissions(report):
            findings.append({
                'tool': 'MobSF',
                'rule': finding['rule'],
                'title': finding['title'],
                'category': 'permissions',
                'severity': finding['severity'],
                'description': finding['description'],
                'files': [],
                'mastg_ids': _map_mobsf_to_mastg(finding['rule'], finding['title'], finding['description']),
            })
        for finding in _extract_ios_insecure_connections(report):
            findings.append({
                'tool': 'MobSF',
                'rule': finding['rule'],
                'title': finding['title'],
                'category': 'insecure_connections',
                'severity': finding['severity'],
                'description': finding['description'],
                'files': [],
                'mastg_ids': _map_mobsf_to_mastg(finding['rule'], finding['title'], finding['description']),
            })
        # Binary hardening checks are a key iOS attack surface.
        for finding in _extract_binary_findings(report, include_secure=False):
            findings.append({
                'tool': 'MobSF',
                'rule': finding['rule'],
                'title': finding['title'],
                'category': 'binary_analysis',
                'severity': finding['severity'],
                'description': finding.get('description', ''),
                'files': [],
                'mastg_ids': _map_mobsf_to_mastg(finding['rule'], finding['title'], finding.get('description', '')),
            })

    return findings


def _extract_beetle_findings(report: dict) -> list[dict]:
    """Extract normalized findings from a Beetle findings/report JSON."""
    findings: list[dict] = []
    items = report.get('findings', []) if isinstance(report.get('findings'), list) else report.get('findings', [])
    for item in items:
        title = item.get('title', '')
        findings.append({
            'tool': 'Beetle',
            'rule': item.get('rule_id', ''),
            'title': title,
            'category': item.get('category', ''),
            'severity': item.get('severity', 'info'),
            'description': item.get('description', ''),
            'files': [item.get('file_path')] if item.get('file_path') else [],
            'mastg_ids': _map_beetle_to_mastg(item),
        })
    return findings


def _extract_dynamic_findings(report: dict) -> list[dict]:
    """Extract normalized findings from a dynamic analysis JSON report."""
    findings: list[dict] = []
    mapping = _map_dynamic_to_mastg(report)
    for mastg_id, items in mapping.items():
        for item in sorted(items):
            findings.append({
                'tool': 'Dynamic',
                'rule': mastg_id,
                'title': item,
                'category': 'dynamic_analysis',
                'severity': 'info',
                'description': item,
                'files': [],
                'mastg_ids': [mastg_id],
            })
    return findings


def _severity_sort_key(severity: str) -> int:
    order = {'critical': 5, 'high': 4, 'medium': 3, 'low': 2, 'info': 1}
    return order.get(severity.lower(), 0)


def _build_markdown(
    app_name: str,
    mobsf_by_mastg: dict[str, list[dict]],
    beetle_by_mastg: dict[str, list[dict]],
    dynamic_by_mastg: dict[str, list[dict]],
) -> str:
    """Render the comparison as Markdown grouped by MASTG ID."""
    all_mastg = set(mobsf_by_mastg.keys()) | set(beetle_by_mastg.keys()) | set(dynamic_by_mastg.keys())
    mobsf_ids = set(mobsf_by_mastg.keys())
    beetle_ids = set(beetle_by_mastg.keys())
    dynamic_ids = set(dynamic_by_mastg.keys())

    common_mastg = sorted(mobsf_ids & beetle_ids,
                          key=lambda x: (x == 'MSTG-UNKNOWN', x))
    mobsf_only_mastg = sorted(mobsf_ids - beetle_ids - dynamic_ids,
                            key=lambda x: (x == 'MSTG-UNKNOWN', x))
    beetle_only_mastg = sorted(beetle_ids - mobsf_ids - dynamic_ids,
                               key=lambda x: (x == 'MSTG-UNKNOWN', x))
    dynamic_only_mastg = sorted(dynamic_ids - mobsf_ids - beetle_ids,
                                key=lambda x: (x == 'MSTG-UNKNOWN', x))

    lines: list[str] = []
    lines.append('# MobSF vs Beetle vs Dynamic Findings Comparison')
    lines.append('')
    lines.append(f'**App:** {app_name}')
    lines.append('')

    # Summary
    lines.append('## Summary')
    lines.append('')
    lines.append('| Category | Count |')
    lines.append('|---|---|')
    lines.append(f'| MASTG IDs covered by both static tools | {len(common_mastg)} |')
    lines.append(f'| MASTG IDs only in MobSF | {len(mobsf_only_mastg)} |')
    lines.append(f'| MASTG IDs only in Beetle | {len(beetle_only_mastg)} |')
    lines.append(f'| MASTG IDs with dynamic evidence | {len(dynamic_ids)} |')
    lines.append(f'| MASTG IDs only in dynamic | {len(dynamic_only_mastg)} |')
    lines.append(f'| Total distinct MASTG IDs | {len(all_mastg)} |')
    lines.append('')

    def _render_findings(heading: str, mastg_ids: list[str], source_by_mastg: dict[str, list[dict]]) -> None:
        lines.append(f'## {heading}')
        lines.append('')
        if not mastg_ids:
            lines.append(f'No {heading.lower()}.')
        for mastg_id in mastg_ids:
            lines.append(f'### {mastg_id}')
            lines.append('')
            for f in sorted(source_by_mastg[mastg_id], key=lambda x: _severity_sort_key(x['severity']), reverse=True):
                lines.append(f"- [{f['severity'].upper()}] {f['title'][:120]} (`{f['category']}`)")
            lines.append('')

    # MASTG IDs covered by both static tools
    lines.append('## MASTG IDs Covered by Both Static Tools')
    lines.append('')
    if not common_mastg:
        lines.append('No overlapping static MASTG coverage.')
    for mastg_id in common_mastg:
        lines.append(f'### {mastg_id}')
        lines.append('')
        lines.append('**MobSF findings:**')
        for f in sorted(mobsf_by_mastg[mastg_id], key=lambda x: _severity_sort_key(x['severity']), reverse=True):
            lines.append(f"- [{f['severity'].upper()}] {f['title'][:120]} (`{f['category']}`)")
        lines.append('')
        lines.append('**Beetle findings:**')
        for f in sorted(beetle_by_mastg[mastg_id], key=lambda x: _severity_sort_key(x['severity']), reverse=True):
            lines.append(f"- [{f['severity'].upper()}] {f['title'][:120]} (`{f['category']}`)")
        lines.append('')
        if mastg_id in dynamic_by_mastg:
            lines.append('**Dynamic evidence:**')
            for f in sorted(dynamic_by_mastg[mastg_id], key=lambda x: _severity_sort_key(x['severity']), reverse=True):
                lines.append(f"- {f['title'][:120]}")
            lines.append('')

    _render_findings('MASTG IDs Only in MobSF', mobsf_only_mastg, mobsf_by_mastg)
    _render_findings('MASTG IDs Only in Beetle', beetle_only_mastg, beetle_by_mastg)
    _render_findings('MASTG IDs Only in Dynamic', dynamic_only_mastg, dynamic_by_mastg)

    return '\n'.join(lines)


def _build_findings_json(
    app_name: str,
    mobsf_by_mastg: dict[str, list[dict]],
    beetle_by_mastg: dict[str, list[dict]],
    dynamic_by_mastg: dict[str, list[dict]],
) -> list[dict]:
    """Build a structured findings list compatible with generate_findings_reports.py."""
    findings: list[dict] = []
    counter = 1

    mobsf_ids = set(mobsf_by_mastg.keys())
    beetle_ids = set(beetle_by_mastg.keys())
    dynamic_ids = set(dynamic_by_mastg.keys())

    common_mastg = sorted(mobsf_ids & beetle_ids,
                          key=lambda x: (x == 'MSTG-UNKNOWN', x))
    for mastg_id in common_mastg:
        mf = mobsf_by_mastg[mastg_id][0]
        bf = beetle_by_mastg[mastg_id][0]
        severity = sorted(
            [f['severity'] for f in mobsf_by_mastg[mastg_id] + beetle_by_mastg[mastg_id]],
            key=_severity_sort_key,
            reverse=True,
        )[0]
        evidence = f'MobSF: {len(mobsf_by_mastg[mastg_id])} finding(s); Beetle: {len(beetle_by_mastg[mastg_id])} finding(s).'
        if mastg_id in dynamic_by_mastg:
            evidence += f" Dynamic: {len(dynamic_by_mastg[mastg_id])} observation(s)."
        findings.append({
            'id': f'COMMON-{counter:03d}',
            'title': f'Both tools: {mf["title"][:80]} / {bf["title"][:80]}',
            'severity': severity.capitalize(),
            'category': f'Common coverage ({mf["category"]} / {bf["category"]})',
            'mastg': mastg_id,
            'impacted_paths': list(set(
                p for f in mobsf_by_mastg[mastg_id] + beetle_by_mastg[mastg_id] for p in f.get('files', [])
            )),
            'evidence': evidence,
            'recommendation': f'Review OWASP MASTG test {mastg_id} and triage findings from both tools; validate with dynamic evidence where present.',
        })
        counter += 1

    mobsf_counter = 1
    for mastg_id in sorted(mobsf_ids - beetle_ids - dynamic_ids,
                           key=lambda x: (x == 'MSTG-UNKNOWN', x)):
        for f in sorted(mobsf_by_mastg[mastg_id], key=lambda x: _severity_sort_key(x['severity']), reverse=True):
            findings.append({
                'id': f'MOBSF-{mobsf_counter:03d}',
                'title': f'[MobSF] {f["title"][:120]}',
                'severity': f['severity'].capitalize(),
                'category': f'MobSF ({f["category"]})',
                'mastg': mastg_id,
                'impacted_paths': f.get('files', []),
                'evidence': f.get('description', '')[:500],
                'recommendation': f'Review OWASP MASTG test {mastg_id}.',
            })
            mobsf_counter += 1

    beetle_counter = 1
    for mastg_id in sorted(beetle_ids - mobsf_ids - dynamic_ids,
                           key=lambda x: (x == 'MSTG-UNKNOWN', x)):
        for f in sorted(beetle_by_mastg[mastg_id], key=lambda x: _severity_sort_key(x['severity']), reverse=True):
            findings.append({
                'id': f'BEETLE-{beetle_counter:03d}',
                'title': f'[Beetle] {f["title"][:120]}',
                'severity': f['severity'].capitalize(),
                'category': f'Beetle ({f["category"]})',
                'mastg': mastg_id,
                'impacted_paths': f.get('files', []),
                'evidence': f.get('description', '')[:500],
                'recommendation': f'Review OWASP MASTG test {mastg_id}.',
            })
            beetle_counter += 1

    dynamic_counter = 1
    for mastg_id in sorted(dynamic_ids - mobsf_ids - beetle_ids,
                           key=lambda x: (x == 'MSTG-UNKNOWN', x)):
        for f in sorted(dynamic_by_mastg[mastg_id], key=lambda x: _severity_sort_key(x['severity']), reverse=True):
            findings.append({
                'id': f'DYNAMIC-{dynamic_counter:03d}',
                'title': f'[Dynamic] {f["title"][:120]}',
                'severity': f['severity'].capitalize(),
                'category': 'Dynamic analysis',
                'mastg': mastg_id,
                'impacted_paths': [],
                'evidence': f.get('description', '')[:500],
                'recommendation': f'Validate dynamic observation against OWASP MASTG test {mastg_id}.',
            })
            dynamic_counter += 1

    return findings


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Compare MobSF and Beetle findings grouped by MASTG test ID.',
    )
    parser.add_argument(
        '-m', '--mobsf-report',
        required=True,
        type=Path,
        help='Path to the MobSF JSON report.',
    )
    parser.add_argument(
        '-b', '--beetle-report',
        required=True,
        type=Path,
        help='Path to the Beetle findings JSON or full results JSON.',
    )
    parser.add_argument(
        '-d', '--dynamic-report',
        type=Path,
        default=None,
        help='Optional path to a dynamic analysis JSON (MobSF or standalone) to add as a third comparison column.',
    )
    parser.add_argument(
        '-n', '--name',
        help='Application name for the report header.',
    )
    parser.add_argument(
        '-o', '--output-dir',
        type=Path,
        default=Path(os.environ.get('COMPARE_OUTPUT_DIR', DEFAULT_OUTPUT_DIR)),
        help=f'Directory for the comparison report. Default: {DEFAULT_OUTPUT_DIR}',
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging.',
    )
    parser.add_argument(
        '--json-out',
        action='store_true',
        help='Also write a structured findings JSON suitable for generate_findings_reports.py.',
    )
    args = parser.parse_args()

    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    )

    if not args.mobsf_report.exists():
        logger.error('MobSF report not found: %s', args.mobsf_report)
        return 1
    if not args.beetle_report.exists():
        logger.error('Beetle report not found: %s', args.beetle_report)
        return 1

    try:
        mobsf_data = json.loads(args.mobsf_report.read_text(encoding='utf-8'))
        beetle_data = json.loads(args.beetle_report.read_text(encoding='utf-8'))
    except json.JSONDecodeError as exc:
        logger.error('Invalid JSON: %s', exc)
        return 1

    mobsf_findings = _extract_mobsf_findings(mobsf_data)
    beetle_findings = _extract_beetle_findings(beetle_data)
    dynamic_findings = _extract_dynamic_findings(json.loads(args.dynamic_report.read_text(encoding='utf-8'))) if args.dynamic_report and args.dynamic_report.exists() else []

    mobsf_by_mastg: dict[str, list[dict]] = defaultdict(list)
    beetle_by_mastg: dict[str, list[dict]] = defaultdict(list)
    dynamic_by_mastg: dict[str, list[dict]] = defaultdict(list)

    for f in mobsf_findings:
        for mastg_id in f['mastg_ids']:
            mobsf_by_mastg[mastg_id].append(f)
    for f in beetle_findings:
        for mastg_id in f['mastg_ids']:
            beetle_by_mastg[mastg_id].append(f)
    for f in dynamic_findings:
        for mastg_id in f['mastg_ids']:
            dynamic_by_mastg[mastg_id].append(f)

    app_name = args.name or mobsf_data.get('app_name') or beetle_data.get('app_info', {}).get('app_name') or 'Unknown'

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', app_name) or 'app'
    md_path = output_dir / f'{safe_name}_mobsf_vs_beetle.md'
    md_path.write_text(_build_markdown(app_name, dict(mobsf_by_mastg), dict(beetle_by_mastg), dict(dynamic_by_mastg)), encoding='utf-8')

    if args.json_out:
        json_path = output_dir / f'{safe_name}_mobsf_vs_beetle.json'
        findings_json = _build_findings_json(app_name, dict(mobsf_by_mastg), dict(beetle_by_mastg), dict(dynamic_by_mastg))
        json_path.write_text(json.dumps(findings_json, indent=2), encoding='utf-8')
        logger.info('Structured findings JSON: %s', json_path)

    common = set(mobsf_by_mastg.keys()) & set(beetle_by_mastg.keys())
    mobsf_only = set(mobsf_by_mastg.keys()) - set(beetle_by_mastg.keys()) - set(dynamic_by_mastg.keys())
    beetle_only = set(beetle_by_mastg.keys()) - set(mobsf_by_mastg.keys()) - set(dynamic_by_mastg.keys())
    dynamic_ids = set(dynamic_by_mastg.keys())
    dynamic_only = dynamic_ids - set(mobsf_by_mastg.keys()) - set(beetle_by_mastg.keys())

    print('\nMobSF vs Beetle vs Dynamic Comparison Summary')
    print('===============================================')
    print(f'App:                  {app_name}')
    print(f'MobSF findings:       {len(mobsf_findings)}')
    print(f'Beetle findings:      {len(beetle_findings)}')
    print(f'Dynamic observations: {len(dynamic_findings)}')
    print(f'Common MASTG:         {len(common)}')
    print(f'MobSF-only:           {len(mobsf_only)}')
    print(f'Beetle-only:          {len(beetle_only)}')
    print(f'Dynamic MASTG IDs:    {len(dynamic_ids)}')
    print(f'Dynamic-only:         {len(dynamic_only)}')
    print(f'Report:               {md_path.resolve()}')

    return 0


if __name__ == '__main__':
    sys.exit(main())
