#!/usr/bin/env python3
"""MASTG / MASVS identifier helpers.

Bridges the legacy (v1) ``MSTG-XXX-N`` taxonomy and the modern (v2)
``MASVS-XXX-N`` + ``MASTG-TEST-NNNN`` taxonomy so that scanners, mappers and the
checklist report can interoperate while emitting v2 identifiers.

The helpers are intentionally dependency-free and defensive: any unknown or
malformed identifier returns a safe fallback rather than raising.
"""

from __future__ import annotations

# Legacy (v1) MSTG control -> modern (v2) MASVS control.
# The control suffix (the trailing -N) is preserved by the caller.
_LEGACY_TO_MASVS = {
    "MSTG-ARCH": "MASVS-CODE",       # architecture folded into CODE in v2
    "MSTG-STORAGE": "MASVS-STORAGE",
    "MSTG-CRYPTO": "MASVS-CRYPTO",
    "MSTG-AUTH": "MASVS-AUTH",
    "MSTG-NETWORK": "MASVS-NETWORK",
    "MSTG-PLATFORM": "MASVS-PLATFORM",
    "MSTG-CODE": "MASVS-CODE",
    "MSTG-RESILIENCE": "MASVS-RESILIENCE",
}

# Modern MASVS category -> human title used by the checklist report.
CATEGORY_TITLES = {
    "STORAGE": "Data Storage and Privacy",
    "CRYPTO": "Cryptography",
    "AUTH": "Authentication and Session Management",
    "NETWORK": "Network Communication",
    "PLATFORM": "Platform Interaction",
    "CODE": "Code Quality and Build Setting",
    "RESILIENCE": "Resilience Against Reverse Engineering and Tampering",
    "PRIVACY": "Privacy",
    "ARCH": "Architecture, Design and Threat Modeling",
}

# Category for each of the MASTG-TEST ids added in the 2026-12 upgrade.
# Used to resolve a bare MASTG-TEST-NNNN to its MASVS category without a network
# or vendor lookup. Unknown ids fall back to MASVS-CODE (safe default).
_MASTG_TEST_CATEGORY = {
    # MASVS-CRYPTO
    "0205": "CRYPTO", "0208": "CRYPTO", "0209": "CRYPTO", "0210": "CRYPTO",
    "0211": "CRYPTO", "0221": "CRYPTO", "0232": "CRYPTO", "0307": "CRYPTO",
    "0308": "CRYPTO", "0309": "CRYPTO", "0310": "CRYPTO", "0317": "CRYPTO",
    "0350": "CRYPTO",
    # MASVS-RESILIENCE
    "0219": "RESILIENCE", "0220": "RESILIENCE", "0224": "RESILIENCE",
    "0225": "RESILIENCE", "0227": "RESILIENCE", "0228": "RESILIENCE",
    "0229": "RESILIENCE", "0240": "RESILIENCE", "0241": "RESILIENCE",
    "0263": "RESILIENCE", "0264": "RESILIENCE", "0265": "RESILIENCE",
    "0325": "RESILIENCE", "0353": "RESILIENCE", "0354": "RESILIENCE",
    "0367": "RESILIENCE", "0401": "RESILIENCE", "0402": "RESILIENCE",
    "0246": "RESILIENCE", "0247": "RESILIENCE", "0249": "RESILIENCE",
    "0264": "RESILIENCE", "0341": "RESILIENCE", "0351": "RESILIENCE",
    # MASVS-CODE
    "0222": "CODE", "0230": "CODE", "0245": "CODE", "0272": "CODE",
    "0273": "CODE", "0274": "CODE", "0275": "CODE", "0337": "CODE",
    "0339": "CODE", "0372": "CODE", "0374": "CODE", "0375": "CODE",
    "0382": "CODE", "0383": "CODE", "0384": "CODE", "0386": "CODE",
    "0392": "CODE", "0398": "CODE", "0399": "CODE", "0400": "CODE",
    # MASVS-PLATFORM
    "0251": "PLATFORM", "0258": "PLATFORM", "0276": "PLATFORM",
    "0277": "PLATFORM", "0278": "PLATFORM", "0279": "PLATFORM",
    "0280": "PLATFORM", "0289": "PLATFORM", "0290": "PLATFORM",
    "0291": "PLATFORM", "0315": "PLATFORM", "0316": "PLATFORM",
    "0320": "PLATFORM", "0332": "PLATFORM", "0333": "PLATFORM",
    "0356": "PLATFORM", "0357": "PLATFORM", "0377": "PLATFORM",
    "0379": "PLATFORM", "0381": "PLATFORM", "0389": "PLATFORM",
    "0390": "PLATFORM", "0393": "PLATFORM", "0395": "PLATFORM",
    "0404": "PLATFORM",
    # MASVS-NETWORK
    "0223": "NETWORK", "0234": "NETWORK", "0282": "NETWORK", "0283": "NETWORK",
    "0284": "NETWORK", "0285": "NETWORK", "0295": "NETWORK", "0343": "NETWORK",
    "0385": "NETWORK",
    # MASVS-STORAGE
    "0296": "STORAGE", "0299": "STORAGE", "0313": "STORAGE", "0314": "STORAGE",
    # MASVS-PRIVACY
    "0206": "PRIVACY", "0254": "PRIVACY", "0255": "PRIVACY", "0256": "PRIVACY",
    "0257": "PRIVACY", "0281": "PRIVACY", "0318": "PRIVACY", "0319": "PRIVACY",
    "0360": "PRIVACY", "0362": "PRIVACY",
    # MASVS-AUTH
    "0326": "AUTH", "0327": "AUTH", "0328": "AUTH", "0329": "AUTH",
    "0330": "AUTH", "0331": "AUTH",
}

UNKNOWN = "MSTG-UNKNOWN"


def normalize_category(mastg_id: str) -> str:
    """Return the MASVS category token (e.g. ``NETWORK``) for any supported id.

    Accepts ``MSTG-XXX-N``, ``MASVS-XXX-N``, or ``MASTG-TEST-NNNN`` (including a
    parenthetical or ``/``-combined form such as ``MASTG-TEST-0208 / MASVS-CRYPTO-1``).
    Returns ``"OTHER"`` when nothing can be resolved.
    """
    if not mastg_id:
        return "OTHER"
    s = str(mastg_id).strip()

    # Combined "MASTG-TEST-XXXX / MASVS-...." - take the first recognizable token.
    for token in s.replace(",", " ").split():
        token = token.strip("()[],/;")
        if not token:
            continue
        short = token.upper()
        parts = short.split("-")
        if short.startswith("MASVS-") and len(parts) >= 2:
            return parts[1]
        if short.startswith("MSTG-") and len(parts) >= 2:
            if parts[1] in CATEGORY_TITLES:
                return parts[1]
        if short.startswith("MASTG-TEST-") and len(parts) >= 3:
            num = parts[-1].zfill(4)
            return _MASTG_TEST_CATEGORY.get(num, "OTHER")
    return "OTHER"


def legacy_to_masvs(mastg_id: str) -> str:
    """Convert a legacy ``MSTG-XXX-N`` id to ``MASVS-XXX-N``.

    Non-legacy inputs are returned unchanged.
    """
    s = str(mastg_id).strip()
    if not s.upper().startswith("MSTG-") or s.upper() == "MSTG-UNKNOWN":
        return s
    parts = s.split("-")
    if len(parts) < 2:
        return s
    legacy_cat = f"MSTG-{parts[1].upper()}"
    masvs_cat = _LEGACY_TO_MASVS.get(legacy_cat)
    if not masvs_cat:
        return s
    suffix = parts[2] if len(parts) > 2 else "1"
    return f"{masvs_cat}-{suffix}"


def category_title(mastg_id: str) -> str:
    """Return the human-readable MASVS category title for an id."""
    cat = normalize_category(mastg_id)
    return CATEGORY_TITLES.get(cat, "Unmapped / Other")


def is_known(mastg_id: str) -> bool:
    return normalize_category(mastg_id) != "OTHER"
