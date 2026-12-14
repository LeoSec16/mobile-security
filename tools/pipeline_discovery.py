"""Report-discovery and extraction helpers for the mobile assessment pipeline.

These are pure, side-effect-free functions that locate MobSF / Beetle / dynamic
reports on disk and pull small fields (md5, scan id, app name, bundle id) out of
them. They were extracted from ``mobile_assessment_pipeline.py`` (C1 modular
split) to keep the orchestration entry point focused on flow. The pipeline
re-imports every name here so external call sites are unaffected.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional


def _extract_beetle_scan_id(stdout: str) -> Optional[str]:
    """Parse the Beetle scan UUID from the scanner stdout."""
    for pattern in [
        r'Scan ID:\s+([a-f0-9\-]{36})',
        r'Upload accepted, scan ID:\s+([a-f0-9\-]{36})',
    ]:
        match = re.search(pattern, stdout)
        if match:
            return match.group(1)
    return None


def _find_mobsf_report_by_hash(mobsf_reports_dir: Path, md5: str) -> Optional[Path]:
    """Find a MobSF report whose JSON md5/hash field matches the full APK MD5."""
    for path in mobsf_reports_dir.glob('*.json'):
        # Only consider the main MobSF report JSON, not derived artifacts.
        if any(tag in path.name for tag in ('_dynamic', '_findings', '_summary', '_frida')):
            continue
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            if data.get('md5') == md5 or data.get('hash') == md5:
                return path
        except Exception:
            continue
    return None


def _find_mobsf_dynamic_report(mobsf_reports_dir: Path, md5: str) -> Optional[Path]:
    """Find a MobSF dynamic report matching the APK MD5."""
    for path in mobsf_reports_dir.glob('*_dynamic.json'):
        # Ignore Frida-only artifacts and derived summary files.
        if any(tag in path.name for tag in ('_findings', '_summary', '_frida')):
            continue
        try:
            data = json.loads(path.read_text(encoding='utf-8'))
            if data.get('md5') == md5 or data.get('hash') == md5:
                return path
        except Exception:
            continue
    return None


def _find_latest_by_mtime(pattern) -> Optional[Path]:
    candidates = list(pattern)
    if not candidates:
        return None
    return max(candidates, key=lambda p: p.stat().st_mtime)


def _find_beetle_findings_by_scan(beetle_reports_dir: Path, scan_id_prefix: str) -> Optional[Path]:
    candidates = sorted(beetle_reports_dir.glob(f'*{scan_id_prefix}_findings.json'))
    return candidates[0] if candidates else None


def _find_beetle_findings_by_md5(beetle_reports_dir: Path, md5: str) -> Optional[Path]:
    for results_path in beetle_reports_dir.glob('*_results.json'):
        try:
            data = json.loads(results_path.read_text(encoding='utf-8'))
            info_md5 = data.get('app_info', {}).get('md5') or data.get('md5', '')
            if info_md5.lower() == md5.lower():
                scan_id_prefix = results_path.stem.split('_')[-2] if '_' in results_path.stem else ''
                findings = _find_beetle_findings_by_scan(beetle_reports_dir, scan_id_prefix)
                if findings:
                    return findings
        except Exception:
            continue
    return None


def _extract_md5_from_report(path: Path) -> Optional[str]:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        md5 = data.get('md5') or data.get('hash') or ''
        if re.fullmatch(r'[a-f0-9]{32}', md5):
            return md5
    except Exception:
        pass
    return None


def _extract_scan_id_from_findings(path: Path) -> Optional[str]:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        sid = data.get('scan_id') or ''
        if re.fullmatch(r'[a-f0-9\-]{36}', sid):
            return sid
    except Exception:
        pass
    return None


def _extract_app_name(path: Path) -> Optional[str]:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        return data.get('app_name') or data.get('app_info', {}).get('app_name')
    except Exception:
        return None


def _extract_bundle_id(path: Path) -> Optional[str]:
    """Return the iOS bundle identifier or Android package name from a MobSF report."""
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except Exception:
        return None
    for key in ('bundle_id', 'package_name', 'app_name'):
        val = data.get(key)
        if isinstance(val, str) and '.' in val and ' ' not in val:
            return val
    # iOS Info.plist string fallback.
    plist = data.get('info_plist')
    if isinstance(plist, str):
        import re as _re
        m = _re.search(r'<key>CFBundleIdentifier</key>\s*<string>([^<]+)</string>', plist)
        if m:
            return m.group(1)
    return None


def _apk_md5(path: Path) -> str:
    from _common import apk_md5
    return apk_md5(path)


__all__ = [
    '_extract_beetle_scan_id',
    '_find_mobsf_report_by_hash',
    '_find_mobsf_dynamic_report',
    '_find_latest_by_mtime',
    '_find_beetle_findings_by_scan',
    '_find_beetle_findings_by_md5',
    '_extract_md5_from_report',
    '_extract_scan_id_from_findings',
    '_extract_app_name',
    '_extract_bundle_id',
    '_apk_md5',
]
