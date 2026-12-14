"""adb / device-shell primitives for the Android dynamic analyzer (C1 split).

These helpers wrap adb (run, shell, root, frida-server push/start, apk md5).
They were extracted from ``android_dynamic_analyzer.py`` to keep the analyzer
entry point focused on the analysis flow. The analyzer re-imports every name
here, so all call sites are unchanged.
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import time
from pathlib import Path
from typing import Optional


logger = logging.getLogger('android_dynamic_analyzer')


def _which(name: str) -> Optional[Path]:
    path = shutil.which(name)
    return Path(path) if path else None


def _run(cmd: list[str], check: bool = True, timeout: int = 60, capture: bool = True) -> subprocess.CompletedProcess:
    """Run a shell command and return the completed process."""
    logger.debug('Running: %s', ' '.join(cmd))
    kwargs = {
        'capture_output': capture,
        'text': True,
        'encoding': 'utf-8',
        'errors': 'replace',
        'timeout': timeout,
    }
    try:
        return subprocess.run(cmd, check=check, **kwargs)
    except subprocess.CalledProcessError as exc:
        logger.debug('Command failed: %s\n%s', exc, exc.stderr or '')
        raise


def _adb_base(device: Optional[str]) -> list[str]:
    adb = _which('adb')
    if not adb:
        raise RuntimeError('adb not found in PATH')
    cmd = [str(adb)]
    if device:
        cmd.extend(['-s', device])
    return cmd


def _get_frida_server_version(device: Optional[str]) -> Optional[str]:
    """Try to obtain the frida-server version string from the running binary."""
    try:
        out = _adb_shell(device, ['ps', '-A', '|', 'grep', 'frida-server'], timeout=10)
        for line in out.splitlines():
            parts = line.split()
            if 'frida-server' in parts:
                # Last token is the command path.
                path = parts[-1]
                if path.startswith('/'):
                    ver = _adb_shell(device, [path, '--version'], timeout=10).strip()
                    if ver:
                        return ver
    except Exception:
        pass
    return None


def _adb_shell(device: Optional[str], args: list[str], timeout: int = 60) -> str:
    """Run an adb shell command and return stdout."""
    cmd = _adb_base(device) + ['shell'] + args
    return _run(cmd, timeout=timeout).stdout


def _adb_root(device: Optional[str]) -> None:
    """Ensure adb runs as root on the device (rooted emulator/device)."""
    out = _adb_shell(device, ['whoami'], timeout=10).strip()
    if out == 'root':
        return
    _run(_adb_base(device) + ['root'], timeout=10)
    time.sleep(1)


def _frida_server_running(device: Optional[str]) -> bool:
    out = _adb_shell(device, ['ps', '-A', '|', 'grep', 'frida-server'], timeout=10)
    return 'frida-server' in out


def _start_frida_server(device: Optional[str], frida_server_path: Path) -> None:
    """Push frida-server binary and start it on the device as root."""
    remote_path = '/data/local/tmp/frida-server'
    _run(_adb_base(device) + ['push', str(frida_server_path), remote_path], timeout=60)
    _adb_root(device)
    # adb root restarts adbd; wait until the device is reachable again.
    _run(_adb_base(device) + ['wait-for-device'], timeout=60)
    time.sleep(1)
    _run(_adb_base(device) + ['shell', 'chmod', '755', remote_path], timeout=30)
    # Start in the background, detached from the adb shell session.
    log_path = '/data/local/tmp/frida-server.log'
    _run(
        _adb_base(device) + ['shell', f'sh -c "{remote_path} >{log_path} 2>&1 </dev/null &"'],
        check=False,
        timeout=10,
    )
    deadline = time.time() + 30
    while time.time() < deadline:
        if _frida_server_running(device):
            logger.info('frida-server started')
            return
        time.sleep(1)
    # Show the last few log lines to aid debugging.
    try:
        err = _adb_shell(device, ['tail', '-n', '20', log_path], timeout=10)
        logger.debug('frida-server log:\n%s', err)
    except Exception:
        pass
    raise RuntimeError('frida-server did not start; check binary and device root')


def _apk_md5(path: Path) -> str:
    from _common import apk_md5
    return apk_md5(path)


__all__ = [
    '_which',
    '_run',
    '_adb_base',
    '_get_frida_server_version',
    '_adb_shell',
    '_adb_root',
    '_frida_server_running',
    '_start_frida_server',
    '_apk_md5',
]
