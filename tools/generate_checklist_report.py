#!/usr/bin/env python3
"""Generate a polished MASVS/MSTG-aligned final Excel report for a mobile assessment.

Reads:
  * The OWASP MASVS checklist Excel (Mobile_App_Security_Checklist.xlsx)
  * MobSF static JSON report
  * Beetle findings JSON
  * MobSF dynamic JSON report (optional)
  * jadx-decompiled source tree (optional, for Android code snippets)

Produces an Excel workbook with five useful sheets:
  1. Executive Summary   -- risk metrics, top issues, and charts
  2. Findings Register   -- one row per unique genuine issue, severity-sorted, deduplicated
  3. MASVS Compliance    -- compact checklist traceability (Failed / Pass only)
  4. Pivot Table         -- MASTG ID vs source count matrix for quick mapping
  5. Not Tested Items    -- MASTG items with no tool or manual coverage
  6. Report Metadata     -- generation details

Informational findings are intentionally excluded from the report to reduce noise.
"""
from __future__ import annotations

import argparse
import datetime
import json
import logging
import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from typing import Optional

import openpyxl
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

# Allow importing sibling mapper modules.
TOOLS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS_DIR))

import beetle_mastg_mapper  # type: ignore  # noqa: E402
import mobsf_dynamic_mastg_mapper  # type: ignore  # noqa: E402
import mobsf_mastg_mapper  # type: ignore  # noqa: E402
import mastg_ids  # type: ignore  # noqa: E402

logger = logging.getLogger('generate_checklist_report')

# Compiled regexes used in hot paths.
# MSTG-RESILIENCE noise exclusions.
# These signatures match generic, bundled-third-party-library hardening checks
# that are not actionable for the app under review.  They are applied to both
# MobSF Android/iOS findings and Beetle findings.
# This list was reviewed and confirmed as the project baseline.
RESILIENCE_NOISE_RULES: set[str] = {
    # MobSF binary_analysis / iOS macho/framework_analysis check names that
    # repeatedly fire on third-party native libraries and produce clutter.
    'stack_canary',
    'relocation_readonly',
    'rpath',
    'runpath',
    'fortify',
    'symbol',
}

RESILIENCE_NOISE_TITLE_REGEXES = [
    # Beetle generic native-library hardening summaries.
    re.compile(r'^Stack Canary Missing in Native Libraries', re.I),
    re.compile(r'^Native Binary Analysis.*Fully Hardened', re.I),
]


def _is_resilience_noise(finding: dict, source: str) -> bool:
    """Return True if a finding is generic third-party-library noise under MSTG-RESILIENCE."""
    rule = str(finding.get('rule', '')).lower()
    category = str(finding.get('category', '')).lower()
    title = str(finding.get('title', ''))

    # MobSF binary / macho / framework hardening checks on native libraries.
    if source == 'MobSF' and category in {'binary_analysis', 'macho_analysis', 'framework_analysis'}:
        if rule in RESILIENCE_NOISE_RULES:
            logger.debug(
                'Suppressing MSTG-RESILIENCE noise: %s/%s (rule=%s)',
                category, title, rule,
            )
            return True

    # Beetle generic native-library hardening summary findings.
    if source == 'Beetle':
        for pattern in RESILIENCE_NOISE_TITLE_REGEXES:
            if pattern.search(title):
                logger.debug(
                    'Suppressing MSTG-RESILIENCE noise: Beetle title=%s (pattern=%s)',
                    title, pattern.pattern,
                )
                return True

    return False

DEFAULT_OUTPUT = Path(__file__).resolve().parent.parent.parent.parent / 'tmp' / 'mobile-assessment' / 'checklist-reports'

SEVERITY_ORDER = {
    'critical': 5, 'high': 4, 'warning': 4, 'medium': 3, 'hotspot': 3,
    'low': 2, 'info': 1, 'secure': 0, 'good': 0,
}

SEVERITY_LABEL = {
    'critical': 'Critical', 'hotspot': 'High', 'high': 'High',
    'warning': 'Medium', 'medium': 'Medium', 'low': 'Low',
    'info': 'Info', 'secure': 'Good', 'good': 'Good',
}

SEVERITY_COLORS = {
    'Critical': {'fill': 'FF0000', 'font': 'FFFFFF'},
    'High': {'fill': 'FFCCCC', 'font': '9C0006'},
    'Medium': {'fill': 'FFE699', 'font': '7F6000'},
    'Low': {'fill': 'FFFFCC', 'font': '000000'},
    'Info': {'fill': 'D9E1F2', 'font': '000000'},
    'Good': {'fill': 'C6EFCE', 'font': '006100'},
}

STATUS_COLORS = {
    'Failed': {'fill': 'FFC7CE', 'font': '9C0006'},
    'Pass': {'fill': 'C6EFCE', 'font': '006100'},
    'Not Tested': {'fill': 'D9D9D9', 'font': '000000'},
}

# Keyword-based remediation recommendations.
RECOMMENDATIONS: list[tuple[tuple[str, ...], str]] = [
    (('exported',), 'Review exported components: set exported="false" where possible, or enforce a permission with an adequate protectionLevel.'),
    (('usescleartexttraffic', 'cleartext'), 'Ensure all network traffic uses TLS; remove cleartext traffic exceptions from the manifest and network_security_config.'),
    (('md5', 'sha1', 'weak hash'), 'Replace weak hash algorithms with SHA-256 or stronger; do not rely on MD5/SHA-1 for security-sensitive operations.'),
    (('cbc', 'pkcs7', 'padding oracle'), 'Use authenticated encryption (e.g., AES-GCM) with a random IV; avoid CBC with PKCS7 padding without a MAC.'),
    (('ecb',), 'Do not use ECB mode; switch to AES-GCM or another authenticated encryption mode.'),
    (('insecure random', 'java_util_random', 'math_random'), 'Use SecureRandom (or platform equivalent) for all cryptographic or security-sensitive random values.'),
    (('raw sql', 'sql injection', 'sqlite'), 'Use parameterized queries / PreparedStatement; encrypt sensitive SQLite data and avoid raw SQL with untrusted input.'),
    (('hardcoded', 'secret'), 'Remove hardcoded secrets from the binary; fetch credentials from a secure backend and store runtime secrets in platform key stores.'),
    (('api key', 'apikey'), 'Do not bundle API keys in the binary; keep secrets server-side or retrieve them securely at runtime.'),
    (('pinning', 'certificate', 'trust user', 'user installed'), 'Implement certificate pinning and do not trust user-installed CAs for sensitive endpoints.'),
    (('socket', 'plain http'), 'Avoid raw sockets/HTTP for sensitive traffic; use HTTPS with proper certificate validation.'),
    (('clipboard', 'pasteboard'), 'Disable copying sensitive data to the clipboard or clear clipboard contents after use.'),
    (('root', 'jailbreak', 'magisk', 'su'), 'Verify root/jailbreak detection is not trivially bypassable and combines multiple checks.'),
    (('debug', 'ptrace', 'sysctl', 'debugger'), 'Ensure release builds are not debuggable and include anti-debugging controls.'),
    (('obfuscat',), 'Apply code obfuscation/R8 (Android) or equivalent protections and implement tamper detection for release builds.'),
    (('webview', 'javascript', 'jsbridge'), 'Disable JavaScript/file access in WebViews unless required; validate all URLs and use secure bridge patterns.'),
    (('backup',), 'Set android:allowBackup="false" or define backup rules that exclude sensitive app data.'),
    (('permission',), 'Review requested permissions and remove any not strictly required by the app functionality.'),
    (('firebase', 'analytics', 'telemetry', 'tracker'), 'Review third-party analytics/telemetry libraries and ensure they do not leak sensitive user data.'),
    (('allow_backup', 'world_readable', 'world_writable'), 'Disable world-readable/writable file modes and avoid storing sensitive data in external storage.'),
]

# Pre-compute recommendation keyword sets for fast membership checks.
_RECOMMENDATION_KEYWORDS = [(set(kws), rec) for kws, rec in RECOMMENDATIONS]


def _severity_sort_key(severity: Optional[str]) -> int:
    if not severity:
        return 0
    return SEVERITY_ORDER.get(str(severity).lower().strip(), 0)


def _severity_label(severity: Optional[str]) -> str:
    if not severity:
        return 'Info'
    return SEVERITY_LABEL.get(str(severity).lower().strip(), 'Info')


def _load_checklist(path: Path) -> list[dict]:
    """Load the MASVS checklist rows from the provided Excel file."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb['Security Requirements']
    rows = list(ws.iter_rows(values_only=True))

    header_idx = 8
    if header_idx >= len(rows):
        raise ValueError(f'Checklist sheet too short; expected header near row {header_idx + 1}.')

    headers = rows[header_idx]
    col_map = {
        'id': 'ID',
        'masvs_id': 'MASVS-ID',
        'requirement': 'Detailed Verification Requirement',
        'l1': 'L1',
        'l2': 'L2',
        'r': 'R',
        'common': 'Common',
        'android': 'Android',
        'ios': 'iOS',
        'customer_status': 'Customer Status',
        'dealer_status': 'Dealer Status',
    }

    def _col_index(name: str) -> int:
        try:
            return headers.index(name)
        except ValueError as exc:
            raise ValueError(f'Expected column {name!r} not found in checklist') from exc

    col_indices = {key: _col_index(value) for key, value in col_map.items()}

    checklist: list[dict] = []
    for row in rows[header_idx + 1:]:
        if not row or not row[col_indices['id']]:
            continue
        if str(row[col_indices['id']]).strip() == 'ID' or str(row[col_indices['masvs_id']]).strip() == 'MASVS-ID':
            continue
        checklist.append({
            'id': row[col_indices['id']],
            'masvs_id': row[col_indices['masvs_id']] or '',
            'requirement': row[col_indices['requirement']] or '',
            'l1': row[col_indices['l1']] or '',
            'l2': row[col_indices['l2']] or '',
            'r': row[col_indices['r']] or '',
            'common': row[col_indices['common']] or '',
            'android': row[col_indices['android']] or '',
            'ios': row[col_indices['ios']] or '',
            'customer_status': row[col_indices['customer_status']] or '',
            'dealer_status': row[col_indices['dealer_status']] or '',
        })
    return checklist


def _extract_mobsf_findings(report: dict) -> list[dict]:
    """Extract all static findings from a MobSF JSON report."""
    findings: list[dict] = []
    findings.extend(mobsf_mastg_mapper._extract_code_findings(report))
    findings.extend(mobsf_mastg_mapper._extract_manifest_findings(report))
    findings.extend(mobsf_mastg_mapper._extract_network_findings(report))
    findings.extend(mobsf_mastg_mapper._extract_binary_findings(report))
    findings.extend(mobsf_mastg_mapper._extract_secret_findings(report))
    findings.extend(mobsf_mastg_mapper._extract_appsec_findings(report))
    # iOS-specific sections (present in IPA reports).
    findings.extend(mobsf_mastg_mapper._extract_ios_info_plist_findings(report))
    findings.extend(mobsf_mastg_mapper._extract_ios_ats_findings(report))
    findings.extend(mobsf_mastg_mapper._extract_ios_permissions(report))
    findings.extend(mobsf_mastg_mapper._extract_ios_insecure_connections(report))
    findings.extend(mobsf_mastg_mapper._extract_ios_binary_analysis(report, include_frameworks=False))
    findings.extend(mobsf_mastg_mapper._extract_ios_file_analysis(report))
    # Suppress generic third-party-library MSTG-RESILIENCE noise for APK and IPA.
    findings = [f for f in findings if not _is_resilience_noise(f, 'MobSF')]
    return findings


def _map_mobsf_findings(findings: list[dict]) -> dict[str, list[dict]]:
    """Map MobSF findings to MASTG IDs."""
    mapping: dict[str, list[dict]] = {}
    for finding in findings:
        # Prefer explicit MASTG/MASVS tag when MobSF already provides one.
        masvs_tag = finding.get('masvs')
        if masvs_tag:
            if isinstance(masvs_tag, str):
                mastg_ids = [masvs_tag.strip()]
            elif isinstance(masvs_tag, list):
                mastg_ids = [str(m).strip() for m in masvs_tag]
            else:
                mastg_ids = [str(masvs_tag).strip()]
        else:
            mastg_ids = mobsf_mastg_mapper._map_to_mastg(
                finding.get('rule', ''),
                finding.get('title', ''),
                finding.get('description', ''),
            )
        for mid in mastg_ids:
            mapping.setdefault(mid, []).append(finding)
    return mapping


def _map_beetle_findings(findings: list[dict]) -> dict[str, list[dict]]:
    """Map Beetle findings to MASTG IDs."""
    mapping: dict[str, list[dict]] = {}
    for finding in findings:
        mastg_ids = beetle_mastg_mapper._map_finding(finding)
        for mid in mastg_ids:
            mapping.setdefault(mid, []).append(finding)
    return mapping


def _map_dynamic_findings(report: dict) -> dict[str, set[str]]:
    """Map MobSF dynamic findings to MASTG IDs."""
    return mobsf_dynamic_mastg_mapper._map_report(report)


def _resolve_source_file(path_str: str, jadx_sources: Path) -> Optional[Path]:
    """Resolve a path reported by a scanner to an actual decompiled source file."""
    if not path_str:
        return None
    candidates = [
        jadx_sources / path_str,
        jadx_sources / 'sources' / path_str,
        jadx_sources.parent / path_str,
    ]
    parts = Path(path_str).parts
    if parts and parts[0] in ('sources', 'resources'):
        candidates.append(jadx_sources / Path(*parts[1:]))
    for candidate in candidates:
        if candidate.exists() and candidate.is_file():
            return candidate
    return None


# Text/severity helpers extracted to checklist_text.py (C1 modular split).
from checklist_text import (  # noqa: E402
    _sanitize_cell_text,
    _clean_html,
    _clean_title,
    _normalize_title,
    _derive_severity_for_dynamic,
)

def _recommendation_for(title: str, description: str, category: str, mastg_id: str) -> str:
    """Return a concise remediation recommendation based on finding keywords."""
    combined = _clean_html(f"{title} {description} {category} {mastg_id}").lower()
    for keywords, rec in _RECOMMENDATION_KEYWORDS:
        if keywords.issubset(combined):
            return rec
    # MASTG-ID fallback.
    if 'NETWORK' in (mastg_id or ''):
        return 'Review network security configuration and ensure TLS/certificate validation best practices are followed.'
    if 'STORAGE' in (mastg_id or ''):
        return 'Review data storage practices and ensure sensitive data is encrypted and not logged/backed up insecurely.'
    if 'CRYPTO' in (mastg_id or ''):
        return 'Review cryptographic implementations and replace weak/custom crypto with platform-approved primitives.'
    if 'PLATFORM' in (mastg_id or ''):
        return 'Review platform-interaction controls (permissions, IPC, WebViews) and apply least-privilege principles.'
    if 'RESILIENCE' in (mastg_id or ''):
        return 'Implement anti-tampering, obfuscation, root/jailbreak detection, and anti-debugging controls appropriate for the threat model.'
    return 'Review this finding against the relevant OWASP MASTG test case and apply the recommended security control.'


def _keywords_for_snippet(title: str, description: str, rule: str) -> list[str]:
    """Extract interesting tokens to search for when locating the vulnerable line."""
    combined = _clean_html(f"{title} {description} {rule}").lower()
    tokens = set()
    # Add API names commonly flagged by tools.
    common = [
        'usesCleartextTraffic', 'MessageDigest', 'MD5', 'SHA-1', 'SHA1',
        'SQLiteDatabase', 'rawQuery', 'execSQL', 'Socket', 'ServerSocket',
        'Random', 'SecureRandom', 'Cipher', 'Base64', 'ClipboardManager',
        'setJavaScriptEnabled', 'addJavascriptInterface', 'WebView', 'exported',
        'allowBackup', 'getInstance', 'pinning', 'TrustManager', 'HostnameVerifier',
        'debuggable', 'ptrace', 'jailbreak', 'root', 'obfuscat',
    ]
    for token in common:
        if token.lower() in combined:
            tokens.add(token)
    # Add camelCase/pascal words from the title.
    for word in re.findall(r'[a-zA-Z_][a-zA-Z0-9_]*', _clean_html(title)):
        if len(word) > 4 and word.lower() not in {'android', 'found', 'detected', 'issue', 'application', 'information'}:
            tokens.add(word)
    return sorted(tokens)


def _collect_paths(finding: dict, max_paths: int = 10) -> list[str]:
    """Collect impacted paths from a single finding."""
    paths: set[str] = set()
    files = finding.get('files')
    if isinstance(files, dict):
        paths.update(files.keys())
    elif isinstance(files, list):
        for item in files:
            if isinstance(item, str):
                paths.add(item)
    fp = finding.get('file_path')
    if fp:
        paths.add(_clean_html(fp))
    component = finding.get('component')
    if isinstance(component, list):
        paths.update(_clean_html(str(c)) for c in component)
    if finding.get('binary'):
        paths.add(f"{finding['binary']} ({finding.get('rule')})")
    cleaned = sorted(p for p in paths if p)
    return cleaned[:max_paths]


@lru_cache(maxsize=1024)
def _read_file_lines_cached(file_path_str: str) -> tuple[str, ...]:
    """Cached file reader to avoid re-reading the same source file many times."""
    try:
        return tuple(Path(file_path_str).read_text(encoding='utf-8', errors='replace').splitlines())
    except Exception:
        return ()


def _extract_snippet(file_path: Path, line_number: int, context: int = 2) -> str:
    """Return 3-4 lines around the given 1-based line number."""
    lines = _read_file_lines_cached(str(file_path))
    if not lines or line_number < 1 or line_number > len(lines):
        return ''
    total = len(lines)
    start = max(0, line_number - context - 1)
    end = min(total, line_number + context)
    snippet_lines = [f'{i + 1:4d}: {lines[i]}' for i in range(start, end)]
    return _sanitize_cell_text('\n'.join(snippet_lines))


def _extract_smart_snippet(file_path: Path, line_number: int, keywords: list[str], context: int = 2) -> str:
    """Extract a snippet, moving to a more relevant line if the reported line is just an import."""
    lines = _read_file_lines_cached(str(file_path))
    if not lines or line_number < 1 or line_number > len(lines):
        return ''

    original_line = lines[line_number - 1].strip()

    # If the reported line looks like just an import/comment, try to find a line with a keyword.
    needs_better_line = (
        original_line.startswith('import ') or
        original_line.startswith('package ') or
        original_line.startswith('//') or
        original_line.startswith('*') or
        original_line == ''
    )

    best_line = line_number
    if needs_better_line and keywords:
        # Expand from the import line outward.
        window = 20
        search_lines = []
        for offset in range(0, window + 1):
            if offset > 0:
                search_lines.append(line_number + offset)
                search_lines.append(line_number - offset)
        search_lines.append(line_number)
        for candidate_no in search_lines:
            if 1 <= candidate_no <= len(lines):
                candidate = lines[candidate_no - 1]
                stripped = candidate.strip()
                if stripped.startswith('import ') or stripped.startswith('//') or stripped.startswith('*') or stripped == '':
                    continue
                lowered = candidate.lower()
                if any(k.lower() in lowered for k in keywords):
                    best_line = candidate_no
                    break

    return _extract_snippet(file_path, best_line, context)


def _snippet_for_finding(finding: dict, jadx_sources: Optional[Path]) -> str:
    """Return the best single code snippet for a finding, or an empty string."""
    if not jadx_sources:
        return ''

    files = finding.get('files')
    if isinstance(files, dict):
        for path_str, line_info in files.items():
            if isinstance(line_info, dict):
                resolved = line_info.get('resolved')
                line_info_raw = line_info.get('lines', '')
            else:
                resolved = None
                line_info_raw = line_info
            resolved_path = Path(resolved) if resolved else _resolve_source_file(path_str, jadx_sources)
            if not resolved_path:
                continue
            first_line_str = str(line_info_raw).split(',')[0]
            if first_line_str.isdigit():
                line_no = int(first_line_str)
                keywords = _keywords_for_snippet(
                    finding.get('title', ''),
                    finding.get('description', ''),
                    finding.get('rule', ''),
                )
                return _extract_smart_snippet(resolved_path, line_no, keywords)

    fp = finding.get('file_path')
    line_no = finding.get('line_number')
    if fp and line_no and str(line_no).isdigit():
        resolved_path = _resolve_source_file(fp, jadx_sources)
        if resolved_path:
            keywords = _keywords_for_snippet(
                finding.get('title', ''),
                finding.get('description', ''),
                finding.get('rule', ''),
            )
            return _extract_smart_snippet(resolved_path, int(line_no), keywords)

    return ''


def _is_failed_manual_status(status: str) -> bool:
    return any(word in status.lower() for word in ('fail', 'failed', 'open', 'critical'))


def _is_passed_manual_status(status: str) -> bool:
    return any(word in status.lower() for word in ('pass', 'passed', 'ok', 'n/a', 'not applicable', 'na', 'closed'))


def _final_status(
    mobsf_findings: list[dict],
    beetle_findings: list[dict],
    dynamic_items: set[str],
    customer_status: str,
    dealer_status: str,
) -> str:
    """Return one of Failed / Pass / Not Tested."""
    has_auto = bool(mobsf_findings or beetle_findings or dynamic_items)
    if has_auto:
        return 'Failed'

    manual_values = [str(customer_status or ''), str(dealer_status or '')]
    for val in manual_values:
        if val and _is_failed_manual_status(val):
            return 'Failed'
    for val in manual_values:
        if val and _is_passed_manual_status(val):
            return 'Pass'

    return 'Not Tested'


@lru_cache(maxsize=None)
def _category_for_mastg(mastg_id: str) -> str:
    """Return the MASVS category title for a MASTG ID.

    v2-aware: resolves legacy ``MSTG-XXX-N``, modern ``MASVS-XXX-N`` and
    ``MASTG-TEST-NNNN`` identifiers (see :mod:`mastg_ids`).
    """
    if mastg_id == 'MSTG-UNKNOWN' or '-' not in mastg_id:
        return 'Unmapped / Other'
    try:
        return mastg_ids.category_title(mastg_id)
    except Exception:
        prefix = mastg_id.split('-')[1]
        category_map = {
            'ARCH': 'Architecture, Design and Threat Modeling',
            'STORAGE': 'Data Storage and Privacy',
            'CRYPTO': 'Cryptography',
            'AUTH': 'Authentication and Session Management',
            'NETWORK': 'Network Communication',
            'PLATFORM': 'Platform Interaction',
            'CODE': 'Code Quality and Build Setting',
            'RESILIENCE': 'Resilience Against Reverse Engineering and Tampering',
            'PRIVACY': 'Privacy',
        }
        return category_map.get(prefix, 'Unmapped / Other')


def _top_severity(findings: list[dict]) -> str:
    """Return the highest severity label among findings."""
    best = max(findings, key=lambda f: _severity_sort_key(f.get('severity')), default=None)
    return _severity_label(best.get('severity')) if best else 'Info'


def _issue_key(mastg_id: str, title: str) -> tuple[str, str]:
    return (mastg_id, _normalize_title(title))


def _add_or_merge_issue(issues: list[dict], seen: dict[tuple[str, str], int], issue: dict) -> None:
    """Add a new issue or merge it with an existing duplicate under the same MASTG ID and title."""
    key = _issue_key(issue['mastg_id'], issue['title'])
    if key in seen:
        existing = issues[seen[key]]
        # Merge sources, paths, keep the highest severity.
        existing['sources'] = sorted(set(existing['sources'] + issue['sources']))
        existing['paths'] = sorted(set(existing['paths'] + issue['paths']))[:15]
        if _severity_sort_key(issue['severity']) > _severity_sort_key(existing['severity']):
            existing['severity'] = issue['severity']
            existing['description'] = issue['description']
            existing['snippet'] = issue['snippet']
            existing['recommendation'] = issue['recommendation']
            existing['finding_ref'] = issue.get('finding_ref')
    else:
        seen[key] = len(issues)
        issues.append(issue)


def _primary_mastg_for_mobsf(finding: dict) -> str:
    """Return the most relevant MASTG ID for a MobSF finding (first match).

    Prefer an explicit masvs tag already set by the mapper, then fall back to
    keyword/rule-based mapping.
    """
    masvs_tag = finding.get('masvs')
    if masvs_tag:
        if isinstance(masvs_tag, str):
            return masvs_tag.strip()
        elif isinstance(masvs_tag, list):
            return str(masvs_tag[0]).strip()
        else:
            return str(masvs_tag).strip()
    ids = mobsf_mastg_mapper._map_to_mastg(
        finding.get('rule', ''),
        finding.get('title', ''),
        finding.get('description', ''),
    )
    return ids[0] if ids else 'MSTG-UNKNOWN'


def _primary_mastg_for_beetle(finding: dict) -> str:
    """Return the most relevant MASTG ID for a Beetle finding (first match)."""
    ids = beetle_mastg_mapper._map_finding(finding)
    return ids[0] if ids else 'MSTG-UNKNOWN'


def _load_ios_evidence(path) -> list[dict]:
    """Load structured secret findings produced by ios_ipa_static_scanner.py
    or verify_google_api_keys.py.

    ``path`` may be a single Path or a list of Paths; the results are merged.
    Returns a list of secret finding dicts; returns an empty list if no evidence
    file is supplied or it cannot be parsed.
    """
    if not path:
        return []
    paths = path if isinstance(path, (list, tuple)) else [path]
    merged: list[dict] = []
    for p in paths:
        if not p:
            continue
        try:
            data = json.loads(p.read_text(encoding='utf-8'))
            findings = data.get('secret_findings', []) if isinstance(data, dict) else []
            if isinstance(findings, list):
                merged.extend(findings)
        except Exception:
            logger.warning('Could not load iOS evidence JSON: %s', p)
    return merged


def _load_custom_findings(path) -> list[dict]:
    """Load manually-triaged findings (opt-in via --custom-findings).

    Accepts either ``{"custom_findings": [...]}`` or a bare list. Each entry
    must contain a ``mastg_id`` and a ``title``; the loader fills in any
    missing required keys (category/sno/requirement) from the checklist row
    mapping via ``_row_context`` at build time. ``path`` may be a Path or a
    list of Paths; results are merged.
    """
    if not path:
        return []
    paths = path if isinstance(path, (list, tuple)) else [path]
    merged: list[dict] = []
    for p in paths:
        if not p:
            continue
        try:
            data = json.loads(p.read_text(encoding='utf-8'))
            entries = data.get('custom_findings', []) if isinstance(data, dict) else data
            if isinstance(entries, list):
                merged.extend(e for e in entries if isinstance(e, dict) and e.get('mastg_id'))
        except Exception:
            logger.warning('Could not load custom findings JSON: %s', p)
    return merged


def _build_issues(
    checklist_by_mastg: dict[str, dict],
    mobsf_findings: list[dict],
    beetle_findings: list[dict],
    dynamic_map: dict[str, set[str]],
    jadx_sources: Optional[Path],
    ios_evidence: Optional[Path] = None,
    custom_findings: Optional[Path] = None,
) -> tuple[list[dict], list[dict]]:
    """Build deduplicated issue lists.

    Returns two lists:
      * main_issues  -- severity Critical/High/Medium/Low (the genuine issues)
      * info_issues  -- Info-level findings (returned for callers that need them; the report excludes them)
    """
    issues: list[dict] = []
    seen: dict[tuple[str, str], int] = {}

    def _row_context(mastg_id: str) -> tuple[str, str, str]:
        row = checklist_by_mastg.get(mastg_id, {})
        return (
            _category_for_mastg(mastg_id),
            row.get('id', ''),
            row.get('requirement', '') or 'No checklist requirement mapped',
        )

    # MobSF static issues -- assign to a single primary MASTG ID to avoid duplicates.
    for f in mobsf_findings:
        if f.get('severity') in ('secure', 'good'):
            continue
        mastg_id = _primary_mastg_for_mobsf(f)
        category, sno, requirement = _row_context(mastg_id)
        title = _clean_title(f.get('title', ''), 'MobSF')
        issue = {
            'mastg_id': mastg_id,
            'category': category,
            'sno': sno,
            'requirement': requirement,
            'title': title,
            'severity': _severity_label(f.get('severity')),
            'sources': ['MobSF'],
            'description': _clean_html(f.get('description', ''))[:500],
            'paths': _collect_paths(f),
            'snippet': _snippet_for_finding(f, jadx_sources),
            'recommendation': _recommendation_for(title, f.get('description', ''), f.get('category', ''), mastg_id),
            'status': 'Failed',
            'finding_ref': f,
        }
        _add_or_merge_issue(issues, seen, issue)

    # Beetle static issues
    for f in beetle_findings:
        if f.get('severity') in ('secure', 'good'):
            continue
        if _is_resilience_noise(f, 'Beetle'):
            continue
        mastg_id = _primary_mastg_for_beetle(f)
        category, sno, requirement = _row_context(mastg_id)
        title = _clean_title(f.get('title', ''), 'Beetle')
        issue = {
            'mastg_id': mastg_id,
            'category': category,
            'sno': sno,
            'requirement': requirement,
            'title': title,
            'severity': _severity_label(f.get('severity')),
            'sources': ['Beetle'],
            'description': _clean_html(f.get('description', ''))[:500],
            'paths': _collect_paths(f),
            'snippet': _snippet_for_finding(f, jadx_sources),
            'recommendation': _recommendation_for(title, f.get('description', ''), f.get('category', ''), mastg_id),
            'status': 'Failed',
            'finding_ref': f,
        }
        _add_or_merge_issue(issues, seen, issue)

    # Dynamic issues
    for mastg_id, items in dynamic_map.items():
        category, sno, requirement = _row_context(mastg_id)
        for item in items:
            severity = _derive_severity_for_dynamic(item)
            cleaned = _clean_html(item)
            # Split descriptive strings like "Cleartext URL: http://..." into
            # a short title and a detailed description.
            if ': ' in cleaned:
                title, description = cleaned.split(': ', 1)
            else:
                title, description = cleaned, ''
            issue = {
                'mastg_id': mastg_id,
                'category': category,
                'sno': sno,
                'requirement': requirement,
                'title': title,
                'severity': severity,
                'sources': ['Dynamic'],
                'description': description or cleaned,
                'paths': [],
                'snippet': cleaned,
                'recommendation': _recommendation_for(title, description or cleaned, 'dynamic', mastg_id),
                'status': 'Failed',
                'finding_ref': None,
            }
            _add_or_merge_issue(issues, seen, issue)

    # iOS static scanner evidence (hardcoded secrets / API keys)
    secret_findings = _load_ios_evidence(ios_evidence)
    if secret_findings:
        mastg_id = 'MSTG-CRYPTO-1'  # Hardcoded cryptographic material / keys
        category, sno, requirement = _row_context(mastg_id)
        grouped: dict[str, list[dict]] = {}
        for finding in secret_findings:
            if finding.get('confidence') == 'low':
                continue
            grouped.setdefault(finding.get('pattern', 'secret'), []).append(finding)

        for pattern, items in grouped.items():
            # Build a single deduplicated evidence block with all values and locations.
            seen_values: set[str] = set()
            evidence_lines: list[str] = []
            paths: set[str] = set()
            max_confidence = 'Medium'
            for finding in items:
                match_val = finding.get('match', '')
                if not match_val or match_val in seen_values:
                    continue
                seen_values.add(match_val)
                if finding.get('confidence') == 'high':
                    max_confidence = 'High'
                file_loc = finding.get('file', '')
                line_no = finding.get('line')
                line_part = f' (line {line_no})' if line_no else ''
                evidence_lines.append(
                    f"Value: {match_val[:500]}\nLocation: {file_loc}{line_part}"
                )
                if file_loc:
                    paths.add(file_loc)
            if not evidence_lines:
                continue
            snippet = f"Pattern: {pattern}\n" + "\n---\n".join(evidence_lines)
            issue = {
                'mastg_id': mastg_id,
                'category': category,
                'sno': sno,
                'requirement': requirement,
                'title': f"Hardcoded {pattern} detected",
                'severity': max_confidence,
                'sources': ['Static Scanner'],
                'description': (
                    f"The iOS static scanner found {len(evidence_lines)} potential hardcoded "
                    f"{pattern}(s) in the application bundle. Secrets bundled inside an app binary "
                    f"can be recovered by reverse engineering."
                ),
                'paths': sorted(paths),
                'snippet': snippet,
                'recommendation': (
                    'Remove hardcoded secrets/API keys from the binary. Store secrets server-side '
                    'or retrieve them securely at runtime from a key store or secrets manager. '
                    'Rotate any exposed credentials and verify they are revoked.'
                ),
                'status': 'Failed',
                'finding_ref': items[0],
            }
            _add_or_merge_issue(issues, seen, issue)

    # Manually-triaged findings (opt-in via --custom-findings)
    for entry in _load_custom_findings(custom_findings):
        mastg_id = str(entry.get('mastg_id', 'MSTG-UNKNOWN'))
        category, sno, requirement = _row_context(mastg_id)
        issue = {
            'mastg_id': mastg_id,
            'category': category or entry.get('category', 'Other'),
            'sno': sno,
            'requirement': requirement or entry.get('requirement', ''),
            'title': str(entry.get('title', f'Manual finding {mastg_id}')),
            'severity': str(entry.get('severity', 'Medium')),
            'sources': list(entry.get('sources', ['Manual'])),
            'description': str(entry.get('description', '')),
            'paths': list(entry.get('paths', []) or []),
            'snippet': str(entry.get('snippet', '')),
            'recommendation': str(entry.get('recommendation', 'Address the finding and re-verify.')),
            'status': str(entry.get('status', 'Failed')),
            'finding_ref': entry,
        }
        _add_or_merge_issue(issues, seen, issue)

    # Manual check failures
    for mastg_id, row in checklist_by_mastg.items():
        category = _category_for_mastg(mastg_id)
        sno = row.get('id', '')
        requirement = row.get('requirement', '')
        failed_statuses = [
            _clean_html(status)
            for label, status in [
                ('Customer', row.get('customer_status', '')),
                ('Dealer', row.get('dealer_status', '')),
            ]
            if _is_failed_manual_status(status)
        ]
        if not failed_statuses:
            continue
        title = f'Manual check failed: {mastg_id}'
        dynamic_items = sorted(dynamic_map.get(mastg_id, []))
        sources = ['Manual']
        status_line = '; '.join(dict.fromkeys(failed_statuses))
        description = (
            f'{title}\n'
            f'Requirement: {requirement}\n'
            f'Manual verification status: {status_line}'
        )
        snippet = ''
        if dynamic_items:
            sources.append('Dynamic')
            evidence_text = 'Dynamic analyzer evidence:\n- ' + '\n- '.join(dynamic_items)
            description = f'{description}\n\n{evidence_text}'
            snippet = evidence_text
        issue = {
            'mastg_id': mastg_id,
            'category': category,
            'sno': sno,
            'requirement': requirement,
            'title': title,
            'severity': 'High',
            'sources': sources,
            'description': description,
            'paths': [],
            'snippet': snippet,
            'recommendation': 'Address the failing manual check and re-verify against the MASTG test procedure.',
            'status': 'Failed',
            'finding_ref': None,
        }
        _add_or_merge_issue(issues, seen, issue)

    # Backfill empty snippets for manual issues with code snippets from other
    # findings that map to the same MASTG ID (gives impacted path/code evidence).
    # If no exact match exists, fall back to any finding in the same MASTG category.
    snippets_by_mastg: dict[str, str] = {}
    paths_by_mastg: dict[str, list[str]] = {}
    snippets_by_category: dict[str, str] = {}
    paths_by_category: dict[str, list[str]] = {}
    for issue in issues:
        mastg_id = issue.get('mastg_id', '')
        category_prefix = mastg_id.rsplit('-', 1)[0] if mastg_id.startswith('MSTG-') else ''
        if issue.get('finding_ref') and issue.get('snippet'):
            snippets_by_mastg.setdefault(mastg_id, issue['snippet'])
            if category_prefix:
                snippets_by_category.setdefault(category_prefix, issue['snippet'])
        if issue.get('finding_ref') and issue.get('paths'):
            paths_by_mastg.setdefault(mastg_id, issue['paths'])
            if category_prefix:
                paths_by_category.setdefault(category_prefix, issue['paths'])
    for issue in issues:
        if 'Manual' not in issue.get('sources', []):
            continue
        mastg_id = issue.get('mastg_id', '')
        # Only attach evidence from an exact MASTG-ID match. Falling back to any
        # finding in the same category produces misleading snippets for manual
        # checks that are unrelated to the sampled finding.
        if not issue.get('snippet'):
            issue['snippet'] = snippets_by_mastg.get(mastg_id, '')
        if not issue.get('paths'):
            issue['paths'] = paths_by_mastg.get(mastg_id, [])

    # Severity sort: Critical -> Info.
    issues.sort(key=lambda i: (_severity_sort_key(i['severity']), i['mastg_id']), reverse=True)

    main_issues = [i for i in issues if i['severity'] != 'Info']
    info_issues = [i for i in issues if i['severity'] == 'Info']
    return main_issues, info_issues


def _style_header(ws, last_col: int) -> None:
    """Format row 1 as a blue header."""
    header_fill = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)
    for col_idx in range(1, last_col + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)


def _apply_table(ws, table_name: str, last_row: int, last_col: int, start_row: int = 1) -> None:
    """Add an Excel table with AutoFilter styling."""
    if last_row <= start_row:
        return
    last_col_letter = get_column_letter(last_col)
    table = Table(displayName=table_name, ref=f'A{start_row}:{last_col_letter}{last_row}')
    style = TableStyleInfo(
        name='TableStyleMedium2',
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    table.tableStyleInfo = style
    try:
        ws.add_table(table)
    except Exception as exc:
        logger.debug('Could not add table %s: %s', table_name, exc)


def _set_column_widths(ws, widths: dict[str, float]) -> None:
    for col, width in widths.items():
        ws.column_dimensions[col].width = width


def _write_findings_sheet(ws, issues: list[dict], sheet_name: str = 'Findings') -> None:
    headers = [
        'Severity', 'MASTG ID', 'Category', 'S.No', 'Requirement',
        'Issue Title', 'Source(s)', 'Description', 'Impacted Path(s)',
        'Code Snippet', 'Recommendation', 'Status',
    ]
    ws.append(headers)
    _style_header(ws, len(headers))

    for issue in issues:
        ws.append([
            issue['severity'],
            issue['mastg_id'],
            issue['category'],
            issue['sno'],
            issue['requirement'],
            issue['title'],
            ', '.join(issue['sources']),
            _sanitize_cell_text(issue['description']),
            _sanitize_cell_text('\n'.join(issue['paths'])),
            _sanitize_cell_text(issue['snippet']),
            _sanitize_cell_text(issue['recommendation']),
            issue['status'],
        ])

    last_row = ws.max_row
    last_col = len(headers)
    _apply_table(ws, f'{sheet_name.replace(" ", "")}Register', last_row, last_col)

    # Severity & status coloring + wrap text.
    for row_idx in range(2, last_row + 1):
        sev_cell = ws.cell(row=row_idx, column=1)
        status_cell = ws.cell(row=row_idx, column=last_col)
        sev_style = SEVERITY_COLORS.get(sev_cell.value, SEVERITY_COLORS['Info'])
        status_style = STATUS_COLORS.get(status_cell.value, STATUS_COLORS['Not Tested'])
        sev_cell.fill = PatternFill(start_color=sev_style['fill'], end_color=sev_style['fill'], fill_type='solid')
        sev_cell.font = Font(color=sev_style['font'], bold=True)
        status_cell.fill = PatternFill(start_color=status_style['fill'], end_color=status_style['fill'], fill_type='solid')
        status_cell.font = Font(color=status_style['font'], bold=True)
        for col_idx in range(1, last_col + 1):
            ws.cell(row=row_idx, column=col_idx).alignment = Alignment(vertical='top', wrap_text=True)

    _set_column_widths(ws, {
        'A': 12, 'B': 16, 'C': 24, 'D': 10, 'E': 38,
        'F': 45, 'G': 18, 'H': 50, 'I': 40, 'J': 55, 'K': 50, 'L': 14,
    })
    ws.freeze_panes = 'A2'


def _write_pivot_table_sheet(
    ws,
    mobsf_map: dict[str, list[dict]],
    beetle_map: dict[str, list[dict]],
    dynamic_map: dict[str, set[str]],
    manual_map: dict[str, list[dict]],
) -> None:
    """Write an interactive pivot-style matrix: MASTG IDs vs finding sources.

    A hidden 'PivotData' sheet stores one row per finding/severity/source.
    The visible matrix uses COUNTIFS formulas driven by a severity drop-down
    so the counts update automatically when a user changes the filter.
    """
    header_fill = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)
    subtotal_fill = PatternFill(start_color='D9E1F2', end_color='D9E1F2', fill_type='solid')
    subtotal_font = Font(bold=True)

    wb = ws.parent
    # Hidden helper sheet that powers the formulas.
    pivot_data_ws = wb.create_sheet('PivotData')
    pivot_data_ws.append(['MASTG ID', 'Severity', 'Source'])

    def _genuine(findings: list[dict]) -> list[dict]:
        return [f for f in findings if f.get('severity') not in ('secure', 'good')]

    # Flatten genuine (non-Info) findings into the helper sheet.
    for mastg_id, findings in mobsf_map.items():
        for f in _genuine(findings):
            sev = _severity_label(f.get('severity'))
            if sev != 'Info':
                pivot_data_ws.append([mastg_id, sev, 'MobSF'])
    for mastg_id, findings in beetle_map.items():
        for f in _genuine(findings):
            sev = _severity_label(f.get('severity'))
            if sev != 'Info':
                pivot_data_ws.append([mastg_id, sev, 'Beetle'])
    for mastg_id, items in dynamic_map.items():
        for item in items:
            sev = _derive_severity_for_dynamic(item)
            if sev != 'Info':
                pivot_data_ws.append([mastg_id, sev, 'Dynamic'])
    for mastg_id, items in manual_map.items():
        for _ in items:
            pivot_data_ws.append([mastg_id, 'High', 'Manual'])

    pivot_data_ws.sheet_state = 'hidden'

    # Severity filter drop-down above the matrix.
    ws.append(['Severity', 'All'])
    ws['A1'].font = Font(bold=True, size=12, color='1F4E78')
    ws['A1'].alignment = Alignment(horizontal='left', vertical='center')
    ws['B1'].font = Font(bold=True, size=12, color='1F4E78')
    ws['B1'].alignment = Alignment(horizontal='left', vertical='center')
    dv = DataValidation(
        type='list',
        formula1='"All,Critical,High,Medium,Low"',
        allow_blank=False,
        showDropDown=False,
    )
    dv.error = 'Please select a severity from the list.'
    dv.errorTitle = 'Invalid severity'
    dv.prompt = 'Select a severity to filter the pivot counts.'
    dv.promptTitle = 'Severity Filter'
    ws.add_data_validation(dv)
    dv.add('B1')
    ws.append([])

    ws.append(['Count of Status', 'Column Labels'])
    ws['A3'].font = Font(bold=True)
    ws['B3'].font = Font(bold=True)

    headers = ['Row Labels', 'MobSF', 'Beetle', 'Dynamic', 'Manual', 'Grand Total']
    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=4, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

    # Collect all MASTG IDs that have at least one genuine finding, excluding unmapped.
    all_ids = (
        set(mobsf_map.keys()) |
        set(beetle_map.keys()) |
        set(dynamic_map.keys()) |
        set(manual_map.keys())
    )
    all_ids.discard('MSTG-UNKNOWN')

    # Sort by MASTG category then ID for readability.
    category_order = {
        'Architecture, Design and Threat Modeling': 1,
        'Data Storage and Privacy': 2,
        'Cryptography': 3,
        'Authentication and Session Management': 4,
        'Network Communication': 5,
        'Platform Interaction': 6,
        'Code Quality and Build Setting': 7,
        'Resilience Against Reverse Engineering and Tampering': 8,
        'Unmapped / Other': 9,
    }
    sorted_ids = sorted(all_ids, key=lambda x: (category_order.get(_category_for_mastg(x), 99), x))

    source_cols = ['MobSF', 'Beetle', 'Dynamic', 'Manual']
    first_data_row = 5
    for idx, mastg_id in enumerate(sorted_ids):
        row_idx = first_data_row + idx
        ws.cell(row=row_idx, column=1, value=mastg_id)
        for col_idx, source in enumerate(source_cols, start=2):
            source_col_letter = get_column_letter(col_idx)
            formula = (
                f'=IF($B$1="All",'
                f'COUNTIFS(PivotData!$A:$A,$A{row_idx},PivotData!$C:$C,{source_col_letter}$4),'
                f'COUNTIFS(PivotData!$A:$A,$A{row_idx},PivotData!$B:$B,$B$1,PivotData!$C:$C,{source_col_letter}$4))'
            )
            ws.cell(row=row_idx, column=col_idx, value=formula)
        ws.cell(row=row_idx, column=len(headers), value=f'=SUM(B{row_idx}:E{row_idx})')

    last_data_row = first_data_row + len(sorted_ids) - 1
    total_row_idx = last_data_row + 1
    ws.cell(row=total_row_idx, column=1, value='Grand Total')
    for col_idx in range(2, len(headers)):
        col_letter = get_column_letter(col_idx)
        ws.cell(row=total_row_idx, column=col_idx, value=f'=SUM({col_letter}{first_data_row}:{col_letter}{last_data_row})')
    ws.cell(row=total_row_idx, column=len(headers), value=f'=SUM(F{first_data_row}:F{last_data_row})')
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=total_row_idx, column=col_idx)
        cell.fill = subtotal_fill
        cell.font = subtotal_font
        cell.alignment = Alignment(horizontal='center' if col_idx > 1 else 'left', vertical='center')

    # Apply an Excel table style to the data area.
    last_row = ws.max_row
    _apply_table(ws, 'PivotTable', last_row, len(headers), start_row=4)

    # Highlight non-zero counts and apply category colors to the MASTG ID column.
    for row_idx in range(first_data_row, last_data_row + 1):
        mastg_cell = ws.cell(row=row_idx, column=1)
        mastg_cell.alignment = Alignment(horizontal='left', vertical='center')
        category = _category_for_mastg(mastg_cell.value)
        category_color = _category_color(category)
        if category_color:
            mastg_cell.fill = PatternFill(start_color=category_color, end_color=category_color, fill_type='solid')
        for col_idx in range(2, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.alignment = Alignment(horizontal='center', vertical='center')

    _set_column_widths(ws, {
        'A': 20, 'B': 12, 'C': 12, 'D': 12, 'E': 12, 'F': 14,
    })
    ws.freeze_panes = 'A5'


@lru_cache(maxsize=None)
def _category_color(category: str) -> Optional[str]:
    """Return a subtle fill color for a MASTG category."""
    palette = {
        'Architecture, Design and Threat Modeling': 'E2EFDA',
        'Data Storage and Privacy': 'FCE4D6',
        'Cryptography': 'FFF2CC',
        'Authentication and Session Management': 'DDEBF7',
        'Network Communication': 'E1D5E7',
        'Platform Interaction': 'D9E1F2',
        'Code Quality and Build Setting': 'F4B084',
        'Resilience Against Reverse Engineering and Tampering': 'C6E0B4',
        'Unmapped / Other': 'D9D9D9',
    }
    return palette.get(category)


def _write_compliance_sheet(ws, rows_data: list[dict]) -> None:
    headers = [
        'S.No', 'MASTG ID', 'Category', 'Detailed Verification Requirement',
        'MobSF Count', 'Beetle Count', 'Dynamic Count', 'Top Severity', 'Final Status',
    ]
    ws.append(headers)
    _style_header(ws, len(headers))

    for row in rows_data:
        if row['final_status'] == 'Not Tested':
            continue
        ws.append([
            row['sno'],
            row['mastg_id'],
            row['category'],
            row['requirement'],
            row['mobsf_count'],
            row['beetle_count'],
            row['dynamic_count'],
            row['top_severity'],
            row['final_status'],
        ])

    last_row = ws.max_row
    last_col = len(headers)
    _apply_table(ws, 'ComplianceOverview', last_row, last_col)

    for row_idx in range(2, last_row + 1):
        status_cell = ws.cell(row=row_idx, column=last_col)
        sev_cell = ws.cell(row=row_idx, column=last_col - 1)
        status_style = STATUS_COLORS.get(status_cell.value, STATUS_COLORS['Not Tested'])
        status_cell.fill = PatternFill(start_color=status_style['fill'], end_color=status_style['fill'], fill_type='solid')
        status_cell.font = Font(color=status_style['font'], bold=True)
        sev_style = SEVERITY_COLORS.get(sev_cell.value, SEVERITY_COLORS['Info'])
        sev_cell.fill = PatternFill(start_color=sev_style['fill'], end_color=sev_style['fill'], fill_type='solid')
        sev_cell.font = Font(color=sev_style['font'], bold=True)
        for col_idx in range(1, last_col + 1):
            ws.cell(row=row_idx, column=col_idx).alignment = Alignment(vertical='top', wrap_text=True)

    _set_column_widths(ws, {
        'A': 10, 'B': 16, 'C': 24, 'D': 55, 'E': 14,
        'F': 14, 'G': 16, 'H': 14, 'I': 14,
    })
    ws.freeze_panes = 'A2'


def _write_not_tested_sheet(ws, rows_data: list[dict]) -> None:
    headers = ['S.No', 'MASTG ID', 'Category', 'Detailed Verification Requirement']
    ws.append(headers)
    _style_header(ws, len(headers))

    for row in rows_data:
        if row['final_status'] != 'Not Tested':
            continue
        ws.append([
            row['sno'],
            row['mastg_id'],
            row['category'],
            row['requirement'],
        ])

    last_row = ws.max_row
    _apply_table(ws, 'NotTestedItems', last_row, len(headers))
    for row_idx in range(2, last_row + 1):
        for col_idx in range(1, len(headers) + 1):
            ws.cell(row=row_idx, column=col_idx).alignment = Alignment(vertical='top', wrap_text=True)

    _set_column_widths(ws, {'A': 10, 'B': 16, 'C': 24, 'D': 80})
    ws.freeze_panes = 'A2'


def _write_summary_sheet(
    ws,
    target: str,
    main_issues: list[dict],
    checklist: list[dict],
    status_counts: dict[str, int],
) -> None:
    generated = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    ws.append(['Mobile Security Assessment - Executive Summary'])
    ws.append(['Target Application', target])
    ws.append(['Generated', generated])
    ws.append([])

    # Overview counts
    ws.append(['Risk Summary'])
    ws.append(['Total Checklist Items', len(checklist)])
    ws.append(['Total Unique Genuine Issues', len(main_issues)])
    ws.append(['Failed Items', status_counts.get('Failed', 0)])
    ws.append(['Passed Items', status_counts.get('Pass', 0)])
    ws.append(['Not Tested Items', status_counts.get('Not Tested', 0)])
    ws.append([])

    # Severity breakdown
    severity_counts: dict[str, int] = {}
    for issue in main_issues:
        severity_counts[issue['severity']] = severity_counts.get(issue['severity'], 0) + 1

    ws.append(['Genuine Issue Count by Severity'])
    ws.append(['Severity', 'Count'])
    for sev in ['Critical', 'High', 'Medium', 'Low']:
        ws.append([sev, severity_counts.get(sev, 0)])
    ws.append([])

    # Category breakdown
    category_counts: dict[str, int] = {}
    for issue in main_issues:
        category_counts[issue['category']] = category_counts.get(issue['category'], 0) + 1

    ws.append(['Issue Count by Category'])
    ws.append(['Category', 'Count'])
    for cat, count in sorted(category_counts.items(), key=lambda x: x[1], reverse=True):
        ws.append([cat, count])
    ws.append([])

    # Top 10 issues
    ws.append(['Top 10 Issues'])
    top_headers = ['Severity', 'MASTG ID', 'Category', 'Title', 'Source(s)']
    ws.append(top_headers)
    for issue in main_issues[:10]:
        ws.append([
            issue['severity'],
            issue['mastg_id'],
            issue['category'],
            issue['title'],
            ', '.join(issue['sources']),
        ])

    # Style title and section headers
    ws['A1'].font = Font(bold=True, size=16, color='1F4E78')
    ws.merge_cells('A1:E1')
    ws['A1'].alignment = Alignment(horizontal='left', vertical='center')

    for row in [5, 12, 19, 23]:
        cell = ws.cell(row=row, column=1)
        cell.font = Font(bold=True, size=12, color='1F4E78')

    # Column widths
    _set_column_widths(ws, {'A': 35, 'B': 18, 'C': 18, 'D': 18, 'E': 18})

    # Status pie chart data (will be at rows 30+)
    chart_start = ws.max_row + 2
    ws.cell(row=chart_start, column=1, value='Status Distribution')
    ws.cell(row=chart_start + 1, column=1, value='Status')
    ws.cell(row=chart_start + 1, column=2, value='Count')
    ws.cell(row=chart_start + 2, column=1, value='Failed')
    ws.cell(row=chart_start + 2, column=2, value=status_counts.get('Failed', 0))
    ws.cell(row=chart_start + 3, column=1, value='Pass')
    ws.cell(row=chart_start + 3, column=2, value=status_counts.get('Pass', 0))
    ws.cell(row=chart_start + 4, column=1, value='Not Tested')
    ws.cell(row=chart_start + 4, column=2, value=status_counts.get('Not Tested', 0))

    pie = PieChart()
    pie.title = 'Compliance Status Distribution'
    labels = Reference(ws, min_col=1, min_row=chart_start + 2, max_row=chart_start + 4)
    data = Reference(ws, min_col=2, min_row=chart_start + 1, max_row=chart_start + 4)
    pie.add_data(data, titles_from_data=True)
    pie.set_categories(labels)
    pie.height = 8
    pie.width = 12
    ws.add_chart(pie, f'D{chart_start}')

    # Severity bar chart
    sev_chart_start = chart_start + 6
    ws.cell(row=sev_chart_start, column=1, value='Severity Breakdown')
    ws.cell(row=sev_chart_start + 1, column=1, value='Severity')
    ws.cell(row=sev_chart_start + 1, column=2, value='Count')
    for idx, sev in enumerate(['Critical', 'High', 'Medium', 'Low'], start=2):
        ws.cell(row=sev_chart_start + idx - 1, column=1, value=sev)
        ws.cell(row=sev_chart_start + idx - 1, column=2, value=severity_counts.get(sev, 0))

    bar = BarChart()
    bar.type = 'col'
    bar.title = 'Findings by Severity'
    bar.y_axis.title = 'Count'
    bar.x_axis.title = 'Severity'
    data = Reference(ws, min_col=2, min_row=sev_chart_start + 1, max_row=sev_chart_start + 5)
    cats = Reference(ws, min_col=1, min_row=sev_chart_start + 2, max_row=sev_chart_start + 5)
    bar.add_data(data, titles_from_data=True)
    bar.set_categories(cats)
    bar.height = 8
    bar.width = 12
    ws.add_chart(bar, f'D{sev_chart_start}')


def _write_metadata_sheet(
    ws,
    target: str,
    main_issues: list[dict],
    status_counts: dict[str, int],
    severity_counts: dict[str, int],
) -> None:
    ws.append(['Target Application', target])
    ws.append(['Generated', datetime.datetime.now().isoformat()])
    ws.append(['Total Unique Genuine Issues', str(len(main_issues))])
    ws.append(['Failed Items', str(status_counts.get('Failed', 0))])
    ws.append(['Passed Items', str(status_counts.get('Pass', 0))])
    ws.append(['Not Tested Items', str(status_counts.get('Not Tested', 0))])
    ws.append(['Critical Issues', str(severity_counts.get('Critical', 0))])
    ws.append(['High Issues', str(severity_counts.get('High', 0))])
    ws.append(['Medium Issues', str(severity_counts.get('Medium', 0))])
    ws.append(['Low Issues', str(severity_counts.get('Low', 0))])
    ws.append(['Generated By', 'mobile-security skill generate_checklist_report.py'])
    _set_column_widths(ws, {'A': 30, 'B': 20})


def _build_excel(
    checklist: list[dict],
    mobsf_findings: list[dict],
    beetle_findings: list[dict],
    mobsf_map: dict[str, list[dict]],
    beetle_map: dict[str, list[dict]],
    dynamic_map: dict[str, set[str]],
    jadx_sources: Optional[Path],
    ios_evidence: Optional[Path],
    output_path: Path,
    target: str,
    custom_findings: Optional[Path] = None,
) -> None:
    """Build the redesigned final Excel workbook."""
    wb = openpyxl.Workbook()

    # Build lookups and per-MASTG compliance data.
    checklist_by_mastg: dict[str, dict] = {}
    for row in checklist:
        mid = str(row['masvs_id']).strip()
        if mid:
            checklist_by_mastg[mid] = row

    all_mastg = (
        set(checklist_by_mastg.keys()) |
        set(mobsf_map) |
        set(beetle_map) |
        set(dynamic_map)
    )

    rows_data: list[dict] = []
    for mastg_id in sorted(all_mastg, key=lambda x: (x == 'MSTG-UNKNOWN', x)):
        row = checklist_by_mastg.get(mastg_id, {})
        mobsf_matched = [f for f in mobsf_map.get(mastg_id, []) if f.get('severity') not in ('secure', 'good')]
        beetle_matched = [f for f in beetle_map.get(mastg_id, []) if f.get('severity') not in ('secure', 'good')]
        dynamic_items = dynamic_map.get(mastg_id, set())
        final = _final_status(
            mobsf_matched, beetle_matched, dynamic_items,
            row.get('customer_status', ''), row.get('dealer_status', ''),
        )
        rows_data.append({
            'sno': row.get('id', ''),
            'mastg_id': mastg_id,
            'category': _category_for_mastg(mastg_id),
            'requirement': row.get('requirement', ''),
            'mobsf_count': len(mobsf_matched),
            'beetle_count': len(beetle_matched),
            'dynamic_count': len(dynamic_items),
            'top_severity': _top_severity(mobsf_matched + beetle_matched),
            'final_status': final,
        })

    status_counts = {
        'Failed': sum(1 for r in rows_data if r['final_status'] == 'Failed'),
        'Pass': sum(1 for r in rows_data if r['final_status'] == 'Pass'),
        'Not Tested': sum(1 for r in rows_data if r['final_status'] == 'Not Tested'),
    }

    main_issues, _info_issues = _build_issues(
        checklist_by_mastg, mobsf_findings, beetle_findings, dynamic_map, jadx_sources,
        ios_evidence,
        custom_findings,
    )

    severity_counts: dict[str, int] = {}
    for issue in main_issues:
        severity_counts[issue['severity']] = severity_counts.get(issue['severity'], 0) + 1

    # Manual failure counts for the pivot table.
    manual_map: dict[str, list[dict]] = {}
    for mastg_id, row in checklist_by_mastg.items():
        for label, status in [('Customer', row.get('customer_status', '')), ('Dealer', row.get('dealer_status', ''))]:
            if _is_failed_manual_status(status):
                manual_map.setdefault(mastg_id, []).append({
                    'mastg_id': mastg_id,
                    'label': label,
                    'status': status,
                })

    # Create sheets in tab order.
    ws_summary = wb.active
    ws_summary.title = 'Executive Summary'

    ws_findings = wb.create_sheet('Findings')
    ws_compliance = wb.create_sheet('MASVS Compliance')
    ws_pivot = wb.create_sheet('Pivot Table')
    ws_not_tested = wb.create_sheet('Not Tested Items')
    ws_metadata = wb.create_sheet('Report Metadata')

    _write_summary_sheet(ws_summary, target, main_issues, checklist, status_counts)
    _write_findings_sheet(ws_findings, main_issues)
    _write_compliance_sheet(ws_compliance, rows_data)
    _write_pivot_table_sheet(ws_pivot, mobsf_map, beetle_map, dynamic_map, manual_map)
    _write_not_tested_sheet(ws_not_tested, rows_data)
    _write_metadata_sheet(ws_metadata, target, main_issues, status_counts, severity_counts)

    # Open the report on the Executive Summary dashboard.
    wb.active = ws_summary

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    logger.info('Checklist report saved: %s', output_path)


def main() -> int:
    parser = argparse.ArgumentParser(description='Generate a polished MASVS-aligned final Excel report.')
    parser.add_argument(
        '-c', '--checklist',
        required=True,
        type=Path,
        help='Path to the MASVS checklist Excel file.',
    )
    parser.add_argument(
        '-m', '--mobsf',
        required=True,
        type=Path,
        help='Path to the MobSF static JSON report.',
    )
    parser.add_argument(
        '-b', '--beetle',
        type=Path,
        default=None,
        help='Path to the Beetle findings JSON. Omit or use --no-beetle if Beetle is not available.',
    )
    parser.add_argument(
        '--no-beetle',
        action='store_true',
        help='Skip Beetle findings; generate the report from MobSF (and dynamic) data only.',
    )
    parser.add_argument(
        '-d', '--dynamic',
        type=Path,
        help='Path to the MobSF dynamic JSON report (optional).',
    )
    parser.add_argument(
        '-j', '--jadx-sources',
        type=Path,
        default=None,
        help='Path to the jadx-decompiled sources directory (optional; used for Android code snippets).',
    )
    parser.add_argument(
        '--secrets-evidence',
        '--ios-evidence',
        dest='secrets_evidence',
        type=Path,
        action='append',
        default=None,
        help='Path to an iOS/Android static scanner or API-key verifier evidence JSON. '
             'Repeatable — pass the flag multiple times to merge several evidence files '
             '(e.g. iOS secret evidence + API-key verification evidence).',
    )
    parser.add_argument(
        '--custom-findings',
        dest='custom_findings',
        type=Path,
        action='append',
        default=None,
        help='Path to a JSON file of manually-triaged findings (optional; entries are merged '
             'into the Findings sheet under their mastg_id). Accepts {"custom_findings": [...]} '
             'or a bare list. Repeatable.',
    )
    parser.add_argument(
        '-o', '--output',
        type=Path,
        default=Path(os.environ.get('CHECKLIST_REPORT_OUTPUT_DIR', DEFAULT_OUTPUT)),
        help=f'Output directory or file path. Default: {DEFAULT_OUTPUT}',
    )
    parser.add_argument(
        '-t', '--target',
        type=str,
        default='Mobile Application',
        help='Target application name for the report metadata.',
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

    for path in (args.checklist, args.mobsf):
        if not path.exists():
            logger.error('Path not found: %s', path)
            return 1

    if args.no_beetle:
        args.beetle = None

    if args.beetle and not args.beetle.exists():
        logger.error('Beetle findings not found: %s', args.beetle)
        return 1

    jadx_sources: Optional[Path] = None
    if args.jadx_sources:
        if args.jadx_sources.exists():
            jadx_sources = args.jadx_sources
        else:
            logger.warning('jadx sources directory not found; code snippets will be empty: %s', args.jadx_sources)

    ios_evidence: Optional[list[Path]] = None
    if args.secrets_evidence:
        valid = []
        for p in args.secrets_evidence:
            if p.exists():
                valid.append(p)
            else:
                logger.warning('Evidence file not found; skipping: %s', p)
        ios_evidence = valid or None

    custom_findings_paths: Optional[list[Path]] = None
    if args.custom_findings:
        valid_cf = []
        for p in args.custom_findings:
            if p.exists():
                valid_cf.append(p)
            else:
                logger.warning('Custom findings file not found; skipping: %s', p)
        custom_findings_paths = valid_cf or None

    if args.dynamic and not args.dynamic.exists():
        logger.error('Dynamic report not found: %s', args.dynamic)
        return 1

    output_path = args.output
    if output_path.suffix.lower() != '.xlsx':
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_target = args.target.replace(' ', '_').replace('/', '_').replace('\\', '_')
        output_path = output_path / f'{safe_target}_MASVS_Checklist_Report_{timestamp}.xlsx'

    try:
        checklist = _load_checklist(args.checklist)
        logger.info('Loaded %s checklist items', len(checklist))

        mobsf_report = json.loads(args.mobsf.read_text(encoding='utf-8'))
        mobsf_findings = _extract_mobsf_findings(mobsf_report)
        logger.info('Extracted %s MobSF static findings', len(mobsf_findings))
        mobsf_map = _map_mobsf_findings(mobsf_findings)

        if args.beetle:
            beetle_findings, _ = beetle_mastg_mapper._load_findings(args.beetle)
            logger.info('Loaded %s Beetle findings', len(beetle_findings))
            beetle_map = _map_beetle_findings(beetle_findings)
        else:
            logger.info('Beetle findings skipped (--no-beetle)')
            beetle_findings = []
            beetle_map = {}

        dynamic_map: dict[str, set[str]] = {}
        if args.dynamic:
            dynamic_report = json.loads(args.dynamic.read_text(encoding='utf-8'))
            dynamic_map = _map_dynamic_findings(dynamic_report)
            logger.info('Loaded MobSF dynamic report, mapped to %s MASTG IDs', len(dynamic_map))

        _build_excel(
            checklist,
            mobsf_findings,
            beetle_findings,
            mobsf_map,
            beetle_map,
            dynamic_map,
            jadx_sources,
            ios_evidence,
            output_path,
            args.target,
            custom_findings_paths,
        )
    except Exception:
        logger.exception('Failed to generate checklist report')
        return 1

    print(f'\nReport saved to: {output_path.resolve()}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
