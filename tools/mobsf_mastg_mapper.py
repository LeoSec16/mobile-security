#!/usr/bin/env python3
"""Map a MobSF static-analysis report to OWASP MASTG test cases.

Reads the JSON report produced by `mobsf_scanner.py` (or directly from MobSF's
/api/v1/report_json endpoint), cross-references each finding with relevant
OWASP MASTG test IDs, and optionally validates referenced file paths against a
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

logger = logging.getLogger('mobsf_mastg_mapper')

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent.parent / 'tmp' / 'mobsf-mastg-mappings'

# Explicit rule-name -> MASTG ID mapping.
# MASTG IDs are taken from the mobile-security skill's MASTG guides.
RULE_TO_MASTG: dict[str, list[str]] = {
    # Storage
    'android_logging': ['MSTG-STORAGE-3'],
    'android_world_readable': ['MSTG-STORAGE-1', 'MSTG-STORAGE-2'],
    'android_world_writable': ['MSTG-STORAGE-1', 'MSTG-STORAGE-2'],
    'android_write_external_storage': ['MSTG-STORAGE-1', 'MSTG-STORAGE-2'],
    'android_external_storage': ['MSTG-STORAGE-1', 'MSTG-STORAGE-2'],
    'android_read_write_external': ['MSTG-STORAGE-1', 'MSTG-STORAGE-2'],
    'android_sql_raw_query': ['MSTG-PLATFORM-2', 'MSTG-CODE-2'],
    'android_sqlite': ['MSTG-PLATFORM-2', 'MSTG-CODE-2'],
    'android_hardcoded': ['MSTG-STORAGE-4'],
    'android_hardcoded_api_keys': ['MSTG-STORAGE-4', 'MSTG-AUTH-1'],
    'hardcoded_secrets': ['MSTG-STORAGE-4'],
    'secrets': ['MSTG-STORAGE-4'],
    # Crypto
    'android_weak_crypto': ['MSTG-CRYPTO-1', 'MSTG-CRYPTO-2', 'MSTG-CRYPTO-3', 'MSTG-CRYPTO-4', 'MSTG-CRYPTO-5', 'MSTG-CRYPTO-6'],
    'android_crypto_prng': ['MSTG-CRYPTO-6'],
    'android_insecure_random': ['MSTG-CRYPTO-6'],
    'android_sha1': ['MSTG-CRYPTO-4'],
    'android_md5': ['MSTG-CRYPTO-4'],
    # Network
    'android_ssl_pinning': ['MSTG-NETWORK-3', 'MSTG-NETWORK-4'],
    'android_tls_pinning': ['MSTG-NETWORK-3', 'MSTG-NETWORK-4'],
    'android_cleartext_traffic': ['MSTG-NETWORK-1'],
    'uses_cleartext_traffic': ['MSTG-NETWORK-1'],
    'android_http': ['MSTG-NETWORK-1'],
    'android_network_security_config': ['MSTG-NETWORK-3', 'MSTG-NETWORK-4'],
    'has_network_security': ['MSTG-NETWORK-3', 'MSTG-NETWORK-4'],
    'android_certificate_transparency': ['MSTG-NETWORK-4'],
    # Platform / IPC
    'android_exported_activity': ['MSTG-PLATFORM-1', 'MSTG-PLATFORM-2'],
    'android_exported_service': ['MSTG-PLATFORM-1', 'MSTG-PLATFORM-2'],
    'android_exported_receiver': ['MSTG-PLATFORM-1', 'MSTG-PLATFORM-2'],
    'android_exported_provider': ['MSTG-PLATFORM-1', 'MSTG-PLATFORM-2'],
    'exported_protected_permission_not_defined': ['MSTG-PLATFORM-1', 'MSTG-PLATFORM-2'],
    'android_webview': ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6'],
    'android_webview_javascript_bridge': ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6'],
    'android_javascript_enabled': ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6'],
    'android_clipboard': ['MSTG-PLATFORM-4'],
    'android_clipboard_copy': ['MSTG-PLATFORM-4'],
    'android_clipboard_listen': ['MSTG-PLATFORM-4'],
    'android_dynamic_code_loading': ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6'],
    'android_reflection': ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6'],
    'android_intent_injection': ['MSTG-PLATFORM-1', 'MSTG-PLATFORM-2'],
    'android_temp_file': ['MSTG-STORAGE-1'],
    # Resiliency
    'android_root_detection': ['MSTG-RESILIENCE-1'],
    'root_detection': ['MSTG-RESILIENCE-1'],
    'android_emulator_detection': ['MSTG-RESILIENCE-1'],
    'android_debug_detection': ['MSTG-RESILIENCE-2'],
    'android_debug_enabled': ['MSTG-RESILIENCE-2'],
    'android_obfuscation': ['MSTG-RESILIENCE-3'],
    'android_tamper_detection': ['MSTG-RESILIENCE-4'],
    # Binary / native resilience
    'nx': ['MSTG-RESILIENCE-1'],
    'pie': ['MSTG-RESILIENCE-1'],
    'stack_canary': ['MSTG-RESILIENCE-1'],
    'relocation_readonly': ['MSTG-RESILIENCE-1'],
    'rpath': ['MSTG-RESILIENCE-1'],
    'runpath': ['MSTG-RESILIENCE-1'],
    'fortify': ['MSTG-RESILIENCE-1'],
    'symbol': ['MSTG-RESILIENCE-3'],
}

# Keyword-based fallback when the explicit rule name is unknown.
# Each entry: (keyword_set, mastg_ids). A finding matches if all keywords are
# present in its normalized rule/title/description text.
KEYWORD_RULES: list[tuple[set[str], list[str]]] = [
    ({'log'}, ['MSTG-STORAGE-3']),
    ({'backup'}, ['MSTG-STORAGE-2']),
    ({'dangerous', 'permission'}, ['MSTG-PLATFORM-1', 'MSTG-PLATFORM-2']),
    ({'permission'}, ['MSTG-PLATFORM-1', 'MSTG-PLATFORM-2']),
    ({'external', 'storage'}, ['MSTG-STORAGE-1', 'MSTG-STORAGE-2']),
    ({'world', 'readable'}, ['MSTG-STORAGE-1', 'MSTG-STORAGE-2']),
    ({'world', 'writable'}, ['MSTG-STORAGE-1', 'MSTG-STORAGE-2']),
    ({'sql', 'raw'}, ['MSTG-PLATFORM-2', 'MSTG-CODE-2']),
    ({'sqlite'}, ['MSTG-PLATFORM-2', 'MSTG-CODE-2']),
    ({'hardcoded'}, ['MSTG-STORAGE-4']),
    ({'secret'}, ['MSTG-STORAGE-4']),
    ({'api', 'key'}, ['MSTG-STORAGE-4', 'MSTG-AUTH-1']),
    # Specific crypto modes / algorithms before the generic crypto fallback.
    ({'cbc'}, ['MSTG-CRYPTO-3']),
    ({'ecb'}, ['MSTG-CRYPTO-2', 'MSTG-CRYPTO-3']),
    ({'padding', 'oracle'}, ['MSTG-CRYPTO-3']),
    ({'crypto'}, ['MSTG-CRYPTO-1', 'MSTG-CRYPTO-2', 'MSTG-CRYPTO-3', 'MSTG-CRYPTO-4', 'MSTG-CRYPTO-5', 'MSTG-CRYPTO-6']),
    ({'sha1'}, ['MSTG-CRYPTO-4']),
    ({'md5'}, ['MSTG-CRYPTO-4']),
    ({'random'}, ['MSTG-CRYPTO-6']),
    ({'pinning'}, ['MSTG-NETWORK-3', 'MSTG-NETWORK-4']),
    ({'cleartext'}, ['MSTG-NETWORK-1']),
    ({'clear', 'text'}, ['MSTG-NETWORK-1']),
    ({'http'}, ['MSTG-NETWORK-1']),
    ({'ip', 'address', 'disclosure'}, ['MSTG-NETWORK-6']),
    ({'network', 'security', 'config'}, ['MSTG-NETWORK-3', 'MSTG-NETWORK-4']),
    ({'certificate', 'transparency'}, ['MSTG-NETWORK-4']),
    ({'trust', 'certificate'}, ['MSTG-NETWORK-3', 'MSTG-NETWORK-4']),
    ({'trust', 'certificates'}, ['MSTG-NETWORK-3', 'MSTG-NETWORK-4']),
    ({'user', 'installed', 'certificate'}, ['MSTG-NETWORK-3', 'MSTG-NETWORK-4']),
    ({'user', 'installed', 'certificates'}, ['MSTG-NETWORK-3', 'MSTG-NETWORK-4']),
    ({'disallow', 'cleartext'}, ['MSTG-NETWORK-1']),
    ({'base', 'config'}, ['MSTG-NETWORK-3', 'MSTG-NETWORK-4']),
    ({'exported'}, ['MSTG-PLATFORM-1', 'MSTG-PLATFORM-2']),
    ({'webview'}, ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6']),
    ({'javascript'}, ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6']),
    ({'uiwebview'}, ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6']),
    ({'wkwebview'}, ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6']),
    ({'clipboard'}, ['MSTG-PLATFORM-4']),
    ({'pasteboard'}, ['MSTG-PLATFORM-4']),
    ({'dynamic', 'code'}, ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6']),
    ({'reflection'}, ['MSTG-PLATFORM-5', 'MSTG-PLATFORM-6']),
    ({'intent', 'injection'}, ['MSTG-PLATFORM-1', 'MSTG-PLATFORM-2']),
    ({'temp', 'file'}, ['MSTG-STORAGE-1']),
    ({'root'}, ['MSTG-RESILIENCE-1']),
    ({'jailbreak'}, ['MSTG-RESILIENCE-1']),
    ({'emulator'}, ['MSTG-RESILIENCE-1']),
    ({'debug'}, ['MSTG-RESILIENCE-2']),
    ({'ptrace'}, ['MSTG-RESILIENCE-2']),
    ({'sysctl'}, ['MSTG-RESILIENCE-2']),
    ({'obfuscat'}, ['MSTG-RESILIENCE-3']),
    ({'tamper'}, ['MSTG-RESILIENCE-4']),
    ({'debuggable'}, ['MSTG-RESILIENCE-2']),
    ({'ats'}, ['MSTG-NETWORK-1', 'MSTG-NETWORK-4']),
    ({'transport', 'security'}, ['MSTG-NETWORK-1', 'MSTG-NETWORK-4']),
    ({'allow', 'arbitrary', 'loads'}, ['MSTG-NETWORK-1']),
    ({'nsallowsarbitraryloads'}, ['MSTG-NETWORK-1']),
    ({'disable', 'ats'}, ['MSTG-NETWORK-1']),
    ({'entitlement'}, ['MSTG-PLATFORM-1', 'MSTG-RESILIENCE-1']),
    ({'keychain'}, ['MSTG-STORAGE-1', 'MSTG-STORAGE-2']),
    ({'app', 'group'}, ['MSTG-STORAGE-1', 'MSTG-STORAGE-2']),
    ({'nsuserdefaults'}, ['MSTG-STORAGE-1', 'MSTG-STORAGE-2']),
    ({'coredata'}, ['MSTG-STORAGE-1', 'MSTG-STORAGE-2']),
    ({'afnetworking'}, ['MSTG-NETWORK-4']),
    ({'alamofire'}, ['MSTG-NETWORK-4']),
    # iOS / MobSF-specific keyword fallbacks
    ({'insecure', 'api'}, ['MSTG-CODE-8']),
    ({'malloc'}, ['MSTG-CODE-8']),
    ({'rpath'}, ['MSTG-CODE-8']),
    ({'privacy', 'tracker'}, ['MASTG-TEST-0318', 'MSTG-STORAGE-4']),
    ({'tracker'}, ['MASTG-TEST-0318', 'MSTG-STORAGE-4']),
    ({'dangerous', 'permission'}, ['MASTG-TEST-0254', 'MSTG-PLATFORM-1', 'MSTG-PLATFORM-2']),
    ({'permission'}, ['MASTG-TEST-0254', 'MSTG-PLATFORM-1', 'MSTG-PLATFORM-2']),
    ({'ofac', 'sanctioned'}, ['MSTG-NETWORK-6']),
    ({'sanctioned', 'country'}, ['MSTG-NETWORK-6']),
    ({'binary', 'encrypted'}, ['MSTG-CODE-1']),
    ({'not', 'encrypted'}, ['MSTG-CODE-1']),
    ({'symbol', 'stripped'}, ['MSTG-RESILIENCE-3']),
    ({'debug', 'symbol'}, ['MSTG-RESILIENCE-3']),
]


def _normalize(text: str) -> str:
    """Lower-case, strip HTML, and keep only alphanumeric and underscore."""
    text = re.sub(r'<[^>]+>', ' ', text)
    return re.sub(r'[^a-z0-9_]', '_', text.lower())


def _map_to_mastg(rule: str, title: str, description: str) -> list[str]:
    """Return MASTG IDs for a finding using explicit rules and keyword fallback.

    Legacy ``MSTG-XXX-N`` identifiers are migrated to modern ``MASVS-XXX-N``
    (MASTG v2) on the way out, so downstream reports use the v2 taxonomy.
    """
    normalized_rule = _normalize(rule)
    result = None
    if normalized_rule:
        if normalized_rule in RULE_TO_MASTG:
            result = RULE_TO_MASTG[normalized_rule]
        else:
            # Try substring match against explicit keys.
            for key, ids in RULE_TO_MASTG.items():
                if key in normalized_rule or normalized_rule in key:
                    result = ids
                    break

    if result is None:
        # Keyword-based matching against combined normalized text.
        combined = set((_normalize(title) + '_' + _normalize(description)).split('_'))
        for keywords, ids in KEYWORD_RULES:
            if keywords.issubset(combined):
                result = ids
                break

    if result is None:
        return ['MSTG-UNKNOWN']
    return [mastg_ids.legacy_to_masvs(x) for x in result]


def _extract_code_findings(report: dict) -> list[dict]:
    """Extract code-analysis findings from the MobSF report."""
    findings: list[dict] = []
    code = report.get('code_analysis', {})
    for rule, data in code.get('findings', {}).items():
        metadata = data.get('metadata', {})
        title = metadata.get('description', rule).split('\n')[0]
        findings.append({
            'category': 'code_analysis',
            'rule': rule,
            'title': title[:200],
            'description': metadata.get('description', ''),
            'severity': metadata.get('severity', 'info'),
            'cvss': metadata.get('cvss'),
            'cwe': metadata.get('cwe'),
            'owasp_mobile': metadata.get('owasp-mobile'),
            'files': data.get('files', {}),
            'count': len(data.get('files', {})),
        })
    return findings


def _extract_manifest_findings(report: dict) -> list[dict]:
    """Extract manifest-analysis findings."""
    findings: list[dict] = []
    manifest = report.get('manifest_analysis', {})
    for item in manifest.get('manifest_findings', []):
        findings.append({
            'category': 'manifest_analysis',
            'rule': item.get('rule', ''),
            'title': item.get('title', ''),
            'description': item.get('description', ''),
            'severity': item.get('severity', 'info'),
            'component': item.get('component', []),
            'count': 1,
        })
    return findings


def _extract_network_findings(report: dict) -> list[dict]:
    """Extract network-security findings."""
    findings: list[dict] = []
    network = report.get('network_security', {})
    for idx, item in enumerate(network.get('network_findings', []), start=1):
        desc = item.get('description', '')
        scope = item.get('scope', [])
        # Derive a pseudo-rule from the description.
        rule = f'network_security_{idx}'
        findings.append({
            'category': 'network_security',
            'rule': rule,
            'title': desc[:200] or rule,
            'description': desc,
            'severity': item.get('severity', 'info'),
            'scope': scope,
            'count': 1,
        })
    return findings


def _extract_binary_findings(report: dict, include_secure: bool = False) -> list[dict]:
    """Extract binary-analysis checks (one finding per binary + check).

    Android reports expose binary_analysis as a list of per-binary dicts.
    iOS reports expose it as a dict with a nested 'findings' key; those are
    handled by _extract_ios_binary_analysis.
    """
    findings: list[dict] = []
    binary = report.get('binary_analysis', [])
    if not isinstance(binary, list):
        return findings
    for item in binary:
        if not isinstance(item, dict):
            continue
        binary_name = item.get('name', 'unknown')
        for key, value in item.items():
            if key == 'name' or not isinstance(value, dict):
                continue
            if 'severity' not in value:
                continue
            severity = value.get('severity', 'info')
            if not include_secure and severity in ('secure', 'good'):
                continue
            findings.append({
                'category': 'binary_analysis',
                'rule': key,
                'title': f'{binary_name} - {key}',
                'description': value.get('description', ''),
                'severity': severity,
                'binary': binary_name,
                'value': value.get('is_nx') or value.get('is_pie') or value.get('has_canary'),
                'count': 1,
            })
    return findings


def _extract_secret_findings(report: dict) -> list[dict]:
    """Extract hardcoded secrets."""
    secrets = report.get('secrets', [])
    if not secrets:
        return []
    return [{
        'category': 'secrets',
        'rule': 'hardcoded_secrets',
        'title': 'Hardcoded secrets / sensitive strings detected',
        'description': f'{len(secrets)} potential secret(s) identified by MobSF.',
        'severity': 'high',
        'count': len(secrets),
    }]


def _extract_appsec_findings(report: dict) -> list[dict]:
    """Extract appsec scorecard items."""
    findings: list[dict] = []
    appsec = report.get('appsec', {})
    if not isinstance(appsec, dict):
        return findings
    for severity in ['high', 'warning', 'info', 'secure', 'hotspot']:
        for item in appsec.get(severity, []):
            if not isinstance(item, dict):
                continue
            title = item.get('title', '')
            finding = {
                'category': item.get('section', 'appsec'),
                'rule': item.get('rule', '') or title[:80],
                'title': title,
                'description': item.get('description', ''),
                'severity': severity,
                'cvss': item.get('cvss'),
                'cwe': item.get('cwe'),
                'count': 1,
            }
            masvs = item.get('masvs')
            finding['masvs'] = masvs if masvs else _infer_masvs_from_title(title)
            findings.append(finding)
    return findings


def _extract_generic_dict_findings(
    report: dict,
    section: str,
    category: str,
    default_severity: str = 'info',
) -> list[dict]:
    """Extract findings from a MobSF section that contains key/value finding dicts.

    Handles both:
      {section: {findings: {rule: {title/severity/...}}}}
      {section: {rule: {title/severity/...}}}
    """
    findings: list[dict] = []
    data = report.get(section)
    if not isinstance(data, dict):
        return findings
    items = data.get('findings') if isinstance(data.get('findings'), dict) else data
    for rule, value in items.items():
        if not isinstance(value, dict):
            continue
        # Severity may be under 'severity' or 'type'.
        severity = value.get('severity') or value.get('type') or default_severity
        title = value.get('title') or value.get('issue') or rule
        description = value.get('description') or value.get('issue') or ''
        findings.append({
            'category': category,
            'rule': rule,
            'title': title[:200],
            'description': description,
            'severity': severity,
            'count': 1,
        })
    return findings


def _extract_ios_info_plist_findings(report: dict) -> list[dict]:
    """Extract iOS Info.plist analysis findings.

    MobSF iOS reports store the raw Info.plist as a string under `info_plist`.
    We surface a few security-relevant keys if present.
    """
    findings: list[dict] = []
    plist_text = report.get('info_plist', '')
    if not isinstance(plist_text, str) or not plist_text.strip():
        return findings

    security_keys = {
        'NSAppTransportSecurity': 'App Transport Security configuration present in Info.plist',
        'NSAllowsArbitraryLoads': 'ATS allows arbitrary loads',
        'NSExceptionDomains': 'ATS exception domains configured',
        'UIFileSharingEnabled': 'File sharing enabled',
        'LSApplicationQueriesSchemes': 'URL query schemes declared',
    }
    for key, description in security_keys.items():
        if key in plist_text:
            findings.append({
                'category': 'info_plist',
                'rule': key,
                'title': description,
                'description': f'{description}. Review Info.plist manually.',
                'severity': 'info',
                'count': 1,
            })
    return findings


def _extract_ios_ats_findings(report: dict) -> list[dict]:
    """Extract iOS App Transport Security findings.

    MobSF stores ATS findings under `ats_analysis['ats_findings']` and a
    summary under `ats_analysis['ats_summary']`.
    """
    findings: list[dict] = []
    ats = report.get('ats_analysis', {})
    if not isinstance(ats, dict):
        return findings

    for item in ats.get('ats_findings', []):
        if not isinstance(item, dict):
            continue
        title = item.get('title') or item.get('issue') or item.get('description') or 'ATS finding'
        severity = item.get('severity') or item.get('type') or 'high'
        findings.append({
            'category': 'ats',
            'rule': 'ats_findings',
            'title': title[:200],
            'description': item.get('description', title)[:500],
            'severity': severity,
            'masvs': 'MSTG-NETWORK-2',
            'count': 1,
        })

    summary = ats.get('ats_summary')
    if isinstance(summary, dict) and summary:
        # Common MobSF iOS summary: {'ats_summary': 'App Transport Security is disabled'}
        summary_text = ' '.join(f'{k}={v}' for k, v in summary.items())
        if summary_text:
            findings.append({
                'category': 'ats',
                'rule': 'ats_summary',
                'title': 'ATS Summary',
                'description': summary_text[:500],
                'severity': 'high',
                'count': 1,
            })
    return findings


def _extract_ios_permissions(report: dict) -> list[dict]:
    """Extract iOS permission declarations as findings.

    Each permission entry has status ('dangerous'/'normal'/...) and a description.
    """
    findings: list[dict] = []
    permissions = report.get('permissions', {})
    if not isinstance(permissions, dict):
        return findings

    status_to_sev = {
        'dangerous': 'medium',
        'normal': 'info',
        'info': 'info',
    }
    for permission, value in permissions.items():
        if not isinstance(value, dict):
            continue
        desc = value.get('description') or value.get('info') or ''
        status = value.get('status', 'info')
        severity = status_to_sev.get(status, 'info')
        findings.append({
            'category': 'permissions',
            'rule': permission,
            'title': permission,
            'description': str(desc)[:500],
            'severity': severity,
            'masvs': 'MSTG-PLATFORM-1',
            'count': 1,
        })
    return findings


def _extract_ios_insecure_connections(report: dict) -> list[dict]:
    """Extract iOS insecure connection findings."""
    findings: list[dict] = []
    connections = report.get('insecure_connections', [])
    if not isinstance(connections, list):
        return findings
    for idx, item in enumerate(connections, start=1):
        if isinstance(item, dict):
            title = item.get('title') or item.get('description') or str(item)
            severity = item.get('severity', 'high')
        else:
            title = str(item)
            severity = 'high'
        findings.append({
            'category': 'insecure_connections',
            'rule': f'insecure_connection_{idx}',
            'title': title[:200],
            'description': title,
            'severity': severity,
            'count': 1,
        })
    return findings


def _extract_ios_binary_analysis(
    report: dict,
    include_frameworks: bool = True,
) -> list[dict]:
    """Extract iOS binary/macho/framework analysis findings.

    Handles:
      * binary_analysis['findings'] (dict of issue -> details)
      * macho_analysis (dict of protection checks for the main binary)
      * framework_analysis (list of dicts with nested protection checks)
    """
    findings: list[dict] = []

    binary = report.get('binary_analysis')
    if isinstance(binary, dict):
        for rule, value in binary.get('findings', {}).items():
            if not isinstance(value, dict):
                continue
            severity = value.get('severity') or value.get('type') or 'info'
            title = value.get('title') or rule
            finding = {
                'category': 'binary_analysis',
                'rule': rule,
                'title': title[:200],
                'description': value.get('description', '')[:500],
                'severity': severity,
                'cvss': value.get('cvss'),
                'cwe': value.get('cwe'),
                'owasp_mobile': value.get('owasp-mobile'),
                'count': 1,
            }
            if value.get('masvs'):
                finding['masvs'] = value['masvs']
            findings.append(finding)

    macho = report.get('macho_analysis')
    if isinstance(macho, dict):
        binary_name = macho.get('name', 'main_binary')
        for check, value in macho.items():
            if not isinstance(value, dict):
                continue
            severity = value.get('severity') or value.get('type') or 'info'
            findings.append({
                'category': 'macho_analysis',
                'rule': check,
                'title': f'{binary_name} - {check}',
                'description': value.get('description', '')[:500],
                'severity': severity,
                'binary': binary_name,
                'count': 1,
            })

    if include_frameworks:
        frameworks = report.get('framework_analysis', [])
        if isinstance(frameworks, list):
            for fw in frameworks:
                if not isinstance(fw, dict):
                    continue
                name = fw.get('name', 'unknown')
                for check, value in fw.items():
                    if not isinstance(value, dict):
                        continue
                    severity = value.get('severity') or value.get('type') or 'info'
                    findings.append({
                        'category': 'framework_analysis',
                        'rule': check,
                        'title': f'{name} - {check}',
                        'description': value.get('description', '')[:500],
                        'severity': severity,
                        'binary': name,
                        'count': 1,
                    })

    return findings


def _extract_ios_file_analysis(report: dict) -> list[dict]:
    """Extract iOS file-analysis findings (e.g., plist files, hardcoded certs)."""
    findings: list[dict] = []
    items = report.get('file_analysis', [])
    if not isinstance(items, list):
        return findings

    issue_severity = {
        'Certificate/Key Files Hardcoded inside the App.': 'high',
        'Plist Files': 'info',
    }

    for item in items:
        if not isinstance(item, dict):
            continue
        issue = item.get('issue', '')
        files = item.get('files', [])
        severity = issue_severity.get(issue, 'info')
        finding = {
            'category': 'file_analysis',
            'rule': issue,
            'title': issue[:200],
            'description': issue,
            'severity': severity,
            'count': len(files) if isinstance(files, list) else 1,
            'files': {f.get('file_path'): f.get('type', '') for f in files if isinstance(f, dict)} if isinstance(files, list) else {},
        }
        if 'Certificate/Key' in issue or 'Hardcoded' in issue:
            finding['masvs'] = 'MSTG-STORAGE-4'
        findings.append(finding)
    return findings


def _infer_masvs_from_title(title: str, default: str = '') -> str:
    """Infer a primary MASTG ID from common MobSF iOS finding titles."""
    lowered = title.lower()
    if 'ofac' in lowered or 'sanctioned' in lowered:
        return 'MSTG-NETWORK-6'
    if 'privacy tracker' in lowered or 'privacy trackers' in lowered:
        return 'MSTG-STORAGE-4'
    if 'insecure api' in lowered or 'malloc' in lowered or 'rpath' in lowered:
        return 'MSTG-CODE-8'
    if 'encrypted' in lowered and ('binary' in lowered or 'not encrypted' in lowered):
        return 'MSTG-CODE-1'
    if 'symbol' in lowered and ('strip' in lowered or 'stripped' in lowered):
        return 'MSTG-RESILIENCE-3'
    return default


def _extract_ios_appsec_findings(report: dict) -> list[dict]:
    """Extract iOS appsec scorecard findings.

    The iOS `appsec` dict is structured similarly to Android: severity buckets
    containing finding dicts with title/description/section.
    """
    findings: list[dict] = []
    appsec = report.get('appsec', {})
    if not isinstance(appsec, dict):
        return findings
    for severity in ['high', 'warning', 'info', 'secure', 'hotspot']:
        for item in appsec.get(severity, []):
            if not isinstance(item, dict):
                continue
            title = item.get('title', '')
            finding = {
                'category': item.get('section', 'appsec'),
                'rule': title[:80],
                'title': title,
                'description': item.get('description', ''),
                'severity': severity,
                'count': 1,
            }
            masvs = item.get('masvs')
            finding['masvs'] = masvs if masvs else _infer_masvs_from_title(title)
            findings.append(finding)
    return findings


def _severity_sort_key(severity: str) -> int:
    """Higher number = higher severity for sorting."""
    order = {'high': 5, 'hotspot': 5, 'warning': 4, 'info': 3, 'secure': 2, 'good': 1}
    return order.get(severity.lower(), 0)


def _validate_file_refs(
    findings: list[dict],
    decompiled_dir: Path,
) -> None:
    """Mark whether referenced Java/XML files exist in the decompiled tree."""
    for finding in findings:
        if not finding.get('files'):
            continue
        validated: dict[str, dict] = {}
        for rel_path, lines in finding['files'].items():
            candidates = [
                decompiled_dir / rel_path,
                decompiled_dir / 'sources' / rel_path,
                decompiled_dir / 'resources' / rel_path,
            ]
            found = next((c for c in candidates if c.exists()), None)
            validated[rel_path] = {
                'lines': lines,
                'exists': found is not None,
                'resolved': str(found) if found else None,
            }
        finding['files'] = validated


def _build_markdown(
    app_info: dict,
    findings: list[dict],
    decompiled_dir: Optional[Path],
) -> str:
    """Render the mapped findings as Markdown."""
    lines: list[str] = []
    lines.append('# MobSF -> OWASP MASTG Mapping Report')
    lines.append('')
    lines.append(f"- **App name:** {app_info.get('app_name', 'Unknown')}")
    lines.append(f"- **Package:** {app_info.get('package_name', 'Unknown')}")
    lines.append(f"- **Version:** {app_info.get('version_name', 'Unknown')} ({app_info.get('version_code', '')})")
    lines.append(f"- **MD5:** {app_info.get('md5', '')}")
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
    lines.append('| Category | Rule | Severity | MASTG IDs | Title |')
    lines.append('|---|---|---|---|---|')
    for finding in sorted(findings, key=lambda x: _severity_sort_key(x['severity']), reverse=True):
        mastg_ids = _map_to_mastg(finding['rule'], finding['title'], finding.get('description', ''))
        title = finding['title'].replace('\n', ' ').replace('|', '\\|')[:80]
        rule = finding['rule'].replace('|', '\\|')[:40]
        lines.append(
            f"| {finding['category']} | `{rule}` | {finding['severity']} | "
            f"{', '.join(mastg_ids)} | {title} |"
        )
    lines.append('')

    # Detailed findings grouped by MASTG ID
    lines.append('## Detailed Findings by MASTG ID')
    lines.append('')

    # Build mapping from MASTG ID -> findings
    mastg_map: dict[str, list[dict]] = {}
    for finding in findings:
        mastg_ids = _map_to_mastg(finding['rule'], finding['title'], finding.get('description', ''))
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
            lines.append(f"- **[{finding['severity'].upper()}]** {finding['category']} / `{finding['rule']}` — {finding['title'][:120]}")
        lines.append('')

    # Full detail per finding
    lines.append('## Full Finding Details')
    lines.append('')
    for finding in sorted(findings, key=lambda x: _severity_sort_key(x['severity']), reverse=True):
        mastg_ids = _map_to_mastg(finding['rule'], finding['title'], finding.get('description', ''))
        lines.append(f"### [{finding['severity'].upper()}] {finding['category']} / `{finding['rule']}`")
        lines.append('')
        lines.append(f"- **Title:** {finding.get('title', '')}")
        lines.append(f"- **Severity:** {finding['severity']}")
        lines.append(f"- **MASTG IDs:** {', '.join(mastg_ids)}")
        if finding.get('cvss') is not None:
            lines.append(f"- **CVSS:** {finding['cvss']}")
        if finding.get('cwe'):
            lines.append(f"- **CWE:** {finding['cwe']}")
        if finding.get('owasp_mobile'):
            lines.append(f"- **OWASP Mobile:** {finding['owasp_mobile']}")
        if finding.get('description'):
            desc = finding['description'].replace('\n', ' ').replace('|', '\\|')
            lines.append(f"- **Description:** {desc}")
        if finding.get('component'):
            lines.append(f"- **Component:** {', '.join(str(c) for c in finding['component'])}")
        if finding.get('scope'):
            lines.append(f"- **Scope:** {', '.join(str(s) for s in finding['scope'])}")
        if finding.get('binary'):
            lines.append(f"- **Binary:** `{finding['binary']}`")
        if finding.get('files'):
            lines.append('- **References:**')
            for rel_path, meta in finding['files'].items():
                if isinstance(meta, dict):
                    status = 'found' if meta.get('exists') else 'not in decompiled tree'
                    resolved = meta.get('resolved')
                    if resolved:
                        lines.append(f'  - `{rel_path}` (lines {meta["lines"]}) — {status} (`{resolved}`)')
                    else:
                        lines.append(f'  - `{rel_path}` (lines {meta["lines"]}) — {status}')
                else:
                    lines.append(f'  - `{rel_path}` (lines {meta})')
        lines.append('')

    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Map a MobSF JSON report to OWASP MASTG test cases.',
    )
    parser.add_argument(
        '-r', '--report',
        required=True,
        type=Path,
        help='Path to the MobSF JSON report.',
    )
    parser.add_argument(
        '-d', '--decompiled-dir',
        type=Path,
        help='Optional path to jadx-decompiled sources for file-existence checks.',
    )
    parser.add_argument(
        '-o', '--output-dir',
        type=Path,
        default=Path(os.environ.get('MOBSF_MASTG_OUTPUT_DIR', DEFAULT_OUTPUT_DIR)),
        help=f'Directory for the mapping report. Default: {DEFAULT_OUTPUT_DIR}',
    )
    parser.add_argument(
        '--include-binary',
        action='store_true',
        help='Include binary/native analysis findings in the report (default: excluded for Android, auto-enabled for iOS).',
    )
    parser.add_argument(
        '--skip-binary',
        action='store_true',
        help='Skip binary/native analysis findings even for iOS reports.',
    )
    parser.add_argument(
        '--include-secure-binary',
        action='store_true',
        help='Include secure/good binary-analysis findings (default: excluded).',
    )
    parser.add_argument(
        '--exclude-secure',
        action='store_true',
        help='Exclude secure/good findings from all sections (default: included).',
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
    except json.JSONDecodeError as exc:
        logger.error('Invalid JSON report: %s', exc)
        return 1

    try:
        from output_validator import validate_mobsf_report
        for _w in validate_mobsf_report(report):
            logger.warning('[validate] %s', _w)
    except ImportError:
        pass

    app_info = {
        'app_name': report.get('app_name', 'Unknown'),
        'package_name': report.get('package_name', 'Unknown'),
        'version_name': report.get('version_name', 'Unknown'),
        'version_code': report.get('version_code', ''),
        'md5': report.get('md5', ''),
    }

    findings: list[dict] = []
    # iOS reports use different section names than Android reports.
    is_ios_report = any(k in report for k in ('info_plist_analysis', 'ats_analysis', 'insecure_connections'))

    findings.extend(_extract_code_findings(report))
    findings.extend(_extract_manifest_findings(report))
    findings.extend(_extract_network_findings(report))
    # iOS binary-analysis checks (PIE, stack canary, ARC, encrypted binary, etc.) are
    # important for mapping, so include them automatically for iOS reports unless
    # explicitly disabled. Android binary analysis stays opt-in.
    include_binary = args.include_binary or (is_ios_report and not args.skip_binary)
    if include_binary:
        findings.extend(_extract_binary_findings(report, include_secure=args.include_secure_binary))
    findings.extend(_extract_secret_findings(report))
    findings.extend(_extract_appsec_findings(report))

    if is_ios_report:
        findings.extend(_extract_ios_info_plist_findings(report))
        findings.extend(_extract_ios_ats_findings(report))
        findings.extend(_extract_ios_permissions(report))
        findings.extend(_extract_ios_insecure_connections(report))

    if args.exclude_secure:
        findings = [f for f in findings if f.get('severity', '').lower() not in ('secure', 'good')]

    decompiled_dir: Optional[Path] = None
    if args.decompiled_dir:
        decompiled_dir = args.decompiled_dir
        if not decompiled_dir.exists():
            logger.warning('Decompiled directory does not exist: %s', decompiled_dir)
            decompiled_dir = None
        else:
            _validate_file_refs(findings, decompiled_dir)

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r'[^a-zA-Z0-9_\-]', '_', app_info['app_name']) or 'app'
    md_path = output_dir / f'{safe_name}_{app_info["md5"][:8]}_mobsf_mastg.md'
    md_path.write_text(_build_markdown(app_info, findings, decompiled_dir), encoding='utf-8')

    print('\nMobSF -> MASTG Mapping Summary')
    print('===============================')
    print(f"App:         {app_info['app_name']} ({app_info['package_name']})")
    print(f"Findings:    {len(findings)}")
    if decompiled_dir:
        print(f"Sources:     {decompiled_dir.resolve()}")
    print(f"Report:      {md_path.resolve()}")

    return 0


if __name__ == '__main__':
    sys.exit(main())
