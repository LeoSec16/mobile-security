"""Lightweight structural validation for MobSF / Beetle / dynamic-scan JSON.

The mappers read these documents defensively with ``.get(...)`` so missing keys
degrade gracefully. This module adds a *pre-flight* check that surfaces the
common failure modes early (wrong top-level type, empty document, or a document
that clearly belongs to a different tool) as warnings, without ever blocking a
run -- MobSF and Beetle output shapes vary across versions, so a hard schema
would reject legitimate reports.

Usage (from a mapper, right after ``json.loads``)::

    from output_validator import validate_mobsf_report
    for w in validate_mobsf_report(report):
        log.warning("[validate] %s", w)
"""

from __future__ import annotations

import logging
from typing import Any


log = logging.getLogger(__name__)


def _is_dict(v: Any) -> bool:
    return isinstance(v, dict)


def _warn_type(doc: dict, key: str, expected: type, warnings: list[str]) -> None:
    if key in doc and not isinstance(doc[key], expected):
        warnings.append(
            f"'{key}' should be {expected.__name__}, got {type(doc[key]).__name__}"
        )


def _looks_like(doc: Any, required_any: tuple[str, ...]) -> bool:
    return _is_dict(doc) and any(k in doc for k in required_any)


def validate_mobsf_report(report: Any) -> list[str]:
    """Return a list of human-readable warnings for a MobSF report object.

    MobSF static reports (Android + iOS share the top level) expose at least
    ``code_analysis`` and/or ``manifest_analysis``; iOS adds ``info_plist`` /
    ``binary_analysis``. A document with none of the recognized keys is almost
    certainly the wrong file (e.g. a scanner config or an empty stub).
    """
    w: list[str] = []
    if not _is_dict(report):
        w.append(f"MobSF report is {type(report).__name__}, expected object")
        return w

    recognized = (
        'code_analysis', 'manifest_analysis', 'info_plist', 'binary_analysis',
        'macho_analysis', 'ats_analysis', 'network_security',
        'permissions', 'appsec', 'secrets', 'file_analysis', 'framework_analysis',
    )
    if not _looks_like(report, recognized):
        w.append(
            "MobSF report has none of the expected sections "
            f"({', '.join(recognized[:6])}, ...) -- wrong file or empty report?"
        )
        return w

    _warn_type(report, 'code_analysis', dict, w)
    _warn_type(report, 'manifest_analysis', dict, w)
    _warn_type(report, 'permissions', dict, w)
    _warn_type(report, 'appsec', dict, w)
    _warn_type(report, 'secrets', list, w)

    # iOS MobSF emits info_plist as raw plist text (str) and binary_analysis as
    # an object (dict); Android emits manifest_analysis as dict. Accept both
    # shapes rather than assuming the Android layout.
    if 'info_plist' in report and not isinstance(report['info_plist'], (dict, str)):
        w.append(f"'info_plist' should be dict or str, got {type(report['info_plist']).__name__}")
    if 'binary_analysis' in report and not isinstance(report['binary_analysis'], (list, dict)):
        w.append(f"'binary_analysis' should be list or dict, got {type(report['binary_analysis']).__name__}")

    ca = report.get('code_analysis')
    if _is_dict(ca) and 'findings' in ca and not _is_dict(ca['findings']):
        w.append("code_analysis.findings should be an object")
    return w


def validate_beetle_report(data: Any) -> list[str]:
    """Return warnings for a Beetle SAST report object.

    Beetle reports carry a ``findings`` list (possibly nested under a results
    document). We only assert the container type; individual finding shape is
    checked lazily by the mapper.
    """
    w: list[str] = []
    if not _is_dict(data):
        w.append(f"Beetle report is {type(data).__name__}, expected object")
        return w

    if 'findings' not in data and 'results' not in data:
        w.append(
            "Beetle report has neither 'findings' nor 'results' -- "
            "wrong file or empty report?"
        )
    _warn_type(data, 'findings', list, w)
    if _is_dict(data.get('app_info')):
        pass  # acceptable
    elif 'app_info' in data:
        w.append("'app_info' should be an object")

    findings = data.get('findings')
    if isinstance(findings, list) and findings and not _is_dict(findings[0]):
        w.append("findings[0] is not an object -- unexpected finding shape")
    return w


def validate_dynamic_report(report: Any) -> list[str]:
    """Return warnings for a MobSF dynamic-analysis report object.

    Dynamic reports expose ``droidmon`` / ``apimon`` / ``frida_logs`` sections.
    """
    w: list[str] = []
    if not _is_dict(report):
        w.append(f"Dynamic report is {type(report).__name__}, expected object")
        return w

    recognized = ('droidmon', 'apimon', 'frida_logs', 'tls_tests', 'trackers', 'drozer', 'domains')
    if not _looks_like(report, recognized):
        w.append(
            "Dynamic report has none of the expected sections "
            f"({', '.join(recognized)}) -- wrong file or empty report?"
        )
        return w

    for key in ('droidmon', 'apimon', 'tls_tests', 'trackers', 'drozer'):
        _warn_type(report, key, dict, w)
    _warn_type(report, 'frida_logs', list, w)
    _warn_type(report, 'domains', list, w)
    return w


def warn_or_log(warnings: list[str], logger: logging.Logger | None = None) -> bool:
    """Emit each warning through ``logger`` (defaults to this module's).

    Returns True when the input was clean (no warnings), False otherwise, so
    callers can decide whether to proceed or note reduced confidence.
    """
    lg = logger or log
    for msg in warnings:
        lg.warning("[validate] %s", msg)
    return not warnings
