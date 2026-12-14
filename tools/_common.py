#!/usr/bin/env python3
"""Shared, dependency-free helpers for the mobile-security tools.

These were previously copied verbatim into several tool modules (notably
``_apk_md5`` in four files). Centralising the genuinely-identical helpers here
avoids drift; tool-specific logic (e.g. MobSF's high/hotspot/warning severity
vocabulary vs the critical/high/medium one) is intentionally NOT merged.

Only stdlib. Importing this module has no side effects.
"""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path
from typing import Optional

_CHUNK = 8 * 1024 * 1024  # 8 MiB


def _hash_file(path: Path, algo: str) -> str:
    h = hashlib.new(algo)
    with path.open('rb') as f:
        while True:
            chunk = f.read(_CHUNK)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def apk_md5(path: Path) -> str:
    """Return the MD5 hash of a file in 8 MiB chunks (used as the scan cache key)."""
    return _hash_file(path, 'md5')


def file_sha256(path: Path) -> str:
    """Return the SHA-256 hash of a file in 8 MiB chunks."""
    return _hash_file(path, 'sha256')


def which(name: str) -> Optional[str]:
    """Thin wrapper over shutil.which so tools share one lookup path."""
    return shutil.which(name)
