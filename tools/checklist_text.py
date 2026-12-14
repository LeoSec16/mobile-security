"""Text/severity utilities for the MASTG checklist report (C1 modular split).

Pure string helpers extracted from ``generate_checklist_report.py`` so the
workbook-building code stays focused on Excel layout. The report re-imports
these names, so all call sites are unchanged.
"""

from __future__ import annotations

import re
from typing import Optional


_HTML_TAG_RE = re.compile(r'<[^>]+>')
_WHITESPACE_RE = re.compile(r'\s+')
_TITLE_BRACKET_RE = re.compile(r'^(\[[^\]]+\]\s*)+')
# XML-illegal control characters per the XML 1.0 spec (drops NUL and most C0/C1
# controls that openpyxl refuses to write; keeps \t and \n).
_ILLEGAL_XML_RE = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]')


def _sanitize_cell_text(text: str) -> str:
    """Make text safe for openpyxl/Excel.

    Strips XML-illegal control characters, lone UTF-16 surrogates, NUL/replacement
    characters and other non-printable noise. This is needed because jadx/MobSF
    decompiled output can contain binary hunks that otherwise raise
    ``openpyxl.utils.exceptions.IllegalCharacterError`` and also produce garbage
    in the workbook. Returns '' for content that is effectively binary.
    """
    if text is None:
        return ''
    text = str(text)
    # Encode/decode to drop lone surrogates introduced by errors='replace' paths.
    text = text.encode('utf-8', errors='ignore').decode('utf-8', errors='ignore')
    # Remove XML-illegal C0/C1 control chars (keep \t and \n, drop \r).
    text = _ILLEGAL_XML_RE.sub('', text)
    text = text.replace('\ufffd', '').replace('\x00', '')
    # If what remains is mostly non-printable/garbage, drop it.
    if text:
        printable = sum(1 for ch in text if ch.isprintable() or ch in '\t\n')
        if printable / len(text) < 0.7:
            return ''
    return text


def _clean_html(text: str) -> str:
    """Strip simple HTML tags and collapse whitespace."""
    if not text:
        return ''
    text = _HTML_TAG_RE.sub(' ', str(text))
    text = _WHITESPACE_RE.sub(' ', text)
    return text.strip()


def _clean_title(text: str, source: Optional[str] = None) -> str:
    """Return a readable issue title from a raw finding title."""
    title = _clean_html(text)
    # Remove leading bracketed tokens like [HIGH] or [manifest_analysis]
    title = _TITLE_BRACKET_RE.sub('', title)
    return title.strip() or 'Untitled finding'


def _normalize_title(text: str) -> str:
    """Normalize a title for deduplication."""
    text = _clean_html(text).lower()
    text = re.sub(r'[^a-z0-9]', '', text)
    return text[:160]


def _derive_severity_for_dynamic(item: str) -> str:
    """Assign a rough severity to a MobSF dynamic finding string."""
    lowered = item.lower()
    high_indicators = ('cleartext', 'http://', 'pin_or_transparency_bypassed', 'user installed',
                       'malicious', 'user-installed', 'bypassed', 'plaintext')
    medium_indicators = ('sqlite', 'sharedpreferences', 'clipboard', 'external domain', 'tracker')
    if any(k in lowered for k in high_indicators):
        return 'High'
    if any(k in lowered for k in medium_indicators):
        return 'Medium'
    return 'Low'


__all__ = [
    '_sanitize_cell_text',
    '_clean_html',
    '_clean_title',
    '_normalize_title',
    '_derive_severity_for_dynamic',
]
