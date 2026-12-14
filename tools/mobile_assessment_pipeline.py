#!/usr/bin/env python3
"""Combined mobile static + dynamic assessment pipeline.

Runs MobSF (static and optionally dynamic), Beetle, jadx, and the standalone
Android dynamic analyzer against a single APK, maps all scan reports to OWASP
MASTG, and produces a cross-tool comparison plus an optional MASVS
checklist-aligned Excel report.

Stages run strictly sequentially:
  1. MobSF static scan -> fetch report -> shut down MobSF server
  2. iOS/Android static scanners (if enabled)
  3. Beetle scan -> fetch findings -> shut down Beetle server
  4. jadx decompilation (reuses MobSF's own decompiled sources when possible)
  5. MobSF static -> MASTG mapping
  6. Beetle -> MASTG mapping
  7. MobSF dynamic scan (if --dynamic) -> shut down MobSF server
  8. Standalone dynamic analysis (if --standalone-dynamic)
  9. drozer analysis (if --drozer)
 10. MobSF dynamic -> MASTG mapping
 11. MobSF vs Beetle vs dynamic comparison
 12. Optional MASVS checklist-aligned Excel report (if --checklist)


All reports are written under <workspace>\\tmp\\mobile-assessment.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Optional

logger = logging.getLogger('mobile_assessment_pipeline')

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent.parent / 'tmp' / 'mobile-assessment'
TOOLS_DIR = Path(__file__).parent
SUPPORTED_EXTS = {'.apk', '.ipa'}

# Reuse the APK package extraction helper from the standalone dynamic analyzer.
sys.path.insert(0, str(TOOLS_DIR))
from android_dynamic_analyzer import _get_package  # type: ignore


def _is_ios(path: Path) -> bool:
    """Return True if the target binary is an iOS IPA."""
    return path.suffix.lower() == '.ipa'


def _kill_process_tree(proc: subprocess.Popen) -> None:
    """Kill a process and its children. Best-effort on Windows."""
    try:
        if sys.platform == 'win32':
            subprocess.run(
                ['taskkill', '/T', '/F', '/PID', str(proc.pid)],
                capture_output=True,
                timeout=30,
            )
    except Exception:
        logger.debug('taskkill failed for PID %s', proc.pid, exc_info=True)
    try:
        proc.kill()
    except Exception:
        pass


def _cleanup_processes(patterns: tuple[str, ...]) -> None:
    """Kill lingering processes whose command line matches any of the patterns."""
    if sys.platform != 'win32':
        return
    try:
        pattern_regex = '|'.join(re.escape(p) for p in patterns)
        ps_cmd = (
            "Get-CimInstance Win32_Process | "
            f"Where-Object {{ $_.CommandLine -match '{pattern_regex}' }} | "
            "ForEach-Object { try { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue } catch {} }"
        )
        subprocess.run(
            ['powershell', '-Command', ps_cmd],
            capture_output=True,
            text=True,
            timeout=60,
        )
        logger.debug('Process cleanup completed for patterns: %s', patterns)
    except Exception:
        logger.debug('Process cleanup failed for patterns: %s', patterns, exc_info=True)


def _run_step(
    name: str,
    cmd: list[str],
    timeout: Optional[int] = None,
) -> subprocess.CompletedProcess:
    """Run a pipeline step with streamed stdout/stderr and a hard timeout.

    Each emitted line is logged at INFO so the user can see real-time progress.
    On timeout or other failure the process tree is terminated.
    """
    logger.info('[%s] STARTING (timeout=%ss): %s', name, timeout, ' '.join(cmd))
    start = time.monotonic()
    creationflags = subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == 'win32' else 0
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding='utf-8',
        errors='replace',
        bufsize=1,
        creationflags=creationflags,
    )
    stdout_lines: list[str] = []
    stderr_lines: list[str] = []

    def _reader(pipe, dest: list[str], label: str) -> None:
        try:
            for line in iter(pipe.readline, ''):
                line = line.rstrip()
                if not line:
                    continue
                dest.append(line)
                logger.info('[%s] %s: %s', name, label, line)
        finally:
            pipe.close()

    t_out = threading.Thread(target=_reader, args=(proc.stdout, stdout_lines, 'stdout'), daemon=True)
    t_err = threading.Thread(target=_reader, args=(proc.stderr, stderr_lines, 'stderr'), daemon=True)
    t_out.start()
    t_err.start()

    try:
        exit_code = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        elapsed = time.monotonic() - start
        logger.error('[%s] TIMED OUT after %.1fs (timeout=%ss); killing process tree', name, elapsed, timeout)
        _kill_process_tree(proc)
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            logger.warning('[%s] Process did not terminate within 10s after kill', name)
        raise RuntimeError(f'{name} timed out after {timeout}s')
    except Exception as exc:
        logger.exception('[%s] Unexpected error while waiting for process', name)
        _kill_process_tree(proc)
        raise
    finally:
        t_out.join(timeout=2)
        t_err.join(timeout=2)

    elapsed = time.monotonic() - start
    logger.info('[%s] FINISHED in %.1fs with exit code %s', name, elapsed, exit_code)
    if exit_code != 0:
        logger.error('[%s] FAILED with exit code %s', name, exit_code)
        raise RuntimeError(f'{name} failed with exit code {exit_code}')
    return subprocess.CompletedProcess(cmd, exit_code, stdout='\n'.join(stdout_lines), stderr='\n'.join(stderr_lines))


def _run_stage(
    name: str,
    cmd: list[str],
    timeout: Optional[int] = None,
    cleanup_patterns: Optional[tuple[str, ...]] = None,
) -> Optional[subprocess.CompletedProcess]:
    """Run a stage, catch and log failures, and clean up dangling processes."""
    try:
        return _run_step(name, cmd, timeout=timeout)
    except Exception:
        logger.exception('[%s] Stage failed; running cleanup before continuing', name)
        if cleanup_patterns:
            _cleanup_processes(cleanup_patterns)
        return None


# Report-discovery / field-extraction helpers live in pipeline_discovery.py (C1).
from pipeline_discovery import (  # noqa: E402
    _extract_beetle_scan_id,
    _find_mobsf_report_by_hash,
    _find_mobsf_dynamic_report,
    _find_latest_by_mtime,
    _find_beetle_findings_by_scan,
    _find_beetle_findings_by_md5,
    _extract_md5_from_report,
    _extract_scan_id_from_findings,
    _extract_app_name,
    _extract_bundle_id,
    _apk_md5,
)


def _write_run_summary(output_dir: Path, summary: dict) -> Optional[Path]:
    """Write a machine-readable run summary to ``<output_dir>/run-summary.json``.

    Emitted so a calling agent / orchestrator can consume the pipeline result
    (artifact paths, target, status) without scraping stdout. Best-effort: a
    write failure is logged and never fails the pipeline.
    """
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / 'run-summary.json'

        def _clean(obj):
            if isinstance(obj, Path):
                return str(obj)
            if isinstance(obj, dict):
                return {k: _clean(v) for k, v in obj.items() if v is not None}
            if isinstance(obj, (list, tuple)):
                return [_clean(v) for v in obj]
            return obj

        clean = _clean(summary)
        clean.setdefault('generated_at', _iso_now())
        path.write_text(json.dumps(clean, indent=2), encoding='utf-8')
        logger.info('Wrote run summary: %s', path)
        return path
    except Exception:  # pragma: no cover - defensive
        logger.exception('Could not write run-summary.json')
        return None


def _iso_now() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


def _cleanup_stale_processes(patterns: tuple[str, ...] = ('mobsf', 'MobSF', 'beetle', 'Beetle', 'jadx')) -> None:
    """Kill lingering Java processes whose command line matches scan-related patterns."""
    logger.info('Cleaning up stale scan processes if any')
    _cleanup_processes(patterns)


def _run_api_key_verifier(
    mobsf_report: Optional[Path],
    output_dir: Path,
    *,
    bundle_id: Optional[str],
    package: Optional[str],
    sha1: Optional[str],
    no_network: bool,
    skip: bool,
) -> Optional[Path]:
    """Run verify_google_api_keys.py against the MobSF report.

    Returns the path to the evidence JSON drop-in used by the checklist report
    (``api_key_evidence.json``), or ``None`` if no keys were found or the step
    was skipped.
    """
    if skip:
        logger.info('API key verification skipped (--no-api-key-verify)')
        return None
    if not mobsf_report:
        logger.warning('API key verification skipped: no MobSF report available')
        return None

    verify_dir = output_dir / 'api-key-verification'
    evidence_path = verify_dir / 'api_key_evidence.json'
    verify_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        str(TOOLS_DIR / 'verify_google_api_keys.py'),
        '-r', str(mobsf_report),
        '-o', str(verify_dir),
    ]
    if bundle_id:
        cmd.extend(['--bundle-id', bundle_id])
    if package:
        cmd.extend(['--package', package])
    if sha1:
        cmd.extend(['--sha1', sha1])
    if no_network:
        cmd.append('--no-network')

    result = _run_stage('Verify Google API keys', cmd, timeout=180)
    if result is None and not evidence_path.exists():
        # No keys found or verification failed; not fatal.
        return None
    return evidence_path if evidence_path.exists() else None


# Locations of the react-native-config framework binary inside an .app bundle.
_RNC_SUFFIXES = (
    'Frameworks/react_native_config.framework/react_native_config',
)


def _find_react_native_config(app_path: Path) -> Optional[Path]:
    """Locate a react_native_config.framework binary either inside the IPA
    (read straight from the zip, no full extraction) or in an extracted dir."""
    if app_path.suffix.lower() == '.ipa' and app_path.is_file():
        try:
            import zipfile
            with zipfile.ZipFile(app_path) as zf:
                for name in zf.namelist():
                    norm = name.replace('\\', '/')
                    if norm.endswith('react_native_config.framework/react_native_config') \
                            and not norm.endswith('/'):
                        # Extract just that one member to a temp location.
                        tmp_dir = Path(tempfile.mkdtemp(prefix='rnc_'))
                        target = tmp_dir / 'react_native_config'
                        with zf.open(name) as src, target.open('wb') as dst:
                            shutil.copyfileobj(src, dst, 1024 * 1024)
                        return target
        except Exception as exc:  # noqa: BLE001
            logger.debug('Could not scan IPA for react_native_config: %s', exc)
        return None
    # Extracted bundle directory
    if app_path.is_dir():
        for dirpath, _dirnames, filenames in os.walk(app_path):
            for fn in filenames:
                if fn == 'react_native_config' and \
                        Path(dirpath).name == 'react_native_config.framework':
                    return Path(dirpath) / fn
    return None


def _run_react_native_config_extractor(
    app_path: Path,
    output_dir: Path,
    *,
    skip: bool,
) -> Optional[Path]:
    """Extract the plaintext react-native-config .env block from an IPA."""
    if skip:
        logger.info('react-native-config extraction skipped (--no-rnc-extract)')
        return None
    if not _is_ios(app_path):
        return None
    binary = _find_react_native_config(app_path)
    if not binary:
        logger.info('No react_native_config.framework binary found in IPA')
        return None

    rnc_dir = output_dir / 'react-native-config'
    rnc_dir.mkdir(parents=True, exist_ok=True)
    out_txt = rnc_dir / 'react_native_config_env.txt'
    strings_txt = rnc_dir / 'react_native_config_strings.txt'

    cmd = [
        sys.executable,
        str(TOOLS_DIR / 'extract_react_native_config.py'),
        str(binary),
        '-o', str(out_txt),
        '--strings', str(strings_txt),
    ]
    result = _run_stage('Extract react-native-config .env', cmd, timeout=120)
    if result is None and not out_txt.exists():
        return None
    if out_txt.exists():
        try:
            n = sum(1 for l in out_txt.read_text(encoding='utf-8').splitlines()
                    if '=' in l and not l.startswith('#'))
            logger.info('react-native-config: recovered %s env entries -> %s', n, out_txt)
        except Exception:  # noqa: BLE001
            pass
    return out_txt if out_txt.exists() else None


def _run_ios_static_scanner(
    app_path: Path,
    output_dir: Path,
    rescan: bool,
) -> Optional[Path]:
    """Run the iOS static scanner and return the evidence JSON path."""
    report_path = output_dir / f'{app_path.stem}_ios_static_report.md'
    evidence_path = report_path.with_name(report_path.stem + '.evidence.json')
    if report_path.exists() and evidence_path.exists() and not rescan:
        logger.info('Using existing iOS static scanner evidence: %s', evidence_path)
        return evidence_path
    output_dir.mkdir(parents=True, exist_ok=True)
    _run_stage(
        'iOS static scanner',
        [
            sys.executable,
            str(TOOLS_DIR / 'ios_ipa_static_scanner.py'),
            str(app_path),
            '--out', str(report_path),
        ],
        timeout=1200,
    )
    return evidence_path if evidence_path.exists() else None


def _resolve_apktool() -> Optional[str]:
    for name in ('apktool', 'apktool.bat', 'apktool.cmd'):
        found = shutil.which(name)
        if found:
            return found
    return None


def _ensure_shared_extraction(app_path: Path, output_dir: Path) -> Optional[Path]:
    """Run apktool once into a shared dir and return it (or None on failure).

    Sharing a single extraction across the Android static scanner (and any stage
    that accepts an extracted dir) avoids decoding the same APK twice. Returns an
    existing extraction when present so repeat runs are cheap.
    """
    extracted_dir = output_dir / 'extracted'
    if (extracted_dir / 'AndroidManifest.xml').exists():
        logger.info('Reusing existing shared extraction: %s', extracted_dir)
        return extracted_dir
    apktool = _resolve_apktool()
    if not apktool:
        logger.warning('apktool not found on PATH; the static scanner will try to extract itself.')
        return None
    extracted_dir.mkdir(parents=True, exist_ok=True)
    logger.info('Extracting %s with apktool (shared across stages) ...', app_path.name)
    proc = _run_stage(
        'APK extraction (shared)',
        [apktool, 'd', '-f', '-o', str(extracted_dir), str(app_path)],
        timeout=1800,
    )
    if proc is None or not (extracted_dir / 'AndroidManifest.xml').exists():
        logger.warning('Shared apktool extraction did not produce AndroidManifest.xml.')
        return None
    return extracted_dir


def _run_android_static_scanner(
    app_path: Path,
    extracted_dir: Optional[Path],
    output_dir: Path,
    rescan: bool,
) -> Optional[Path]:
    """Run the Android static scanner and return the secrets evidence JSON path."""
    report_dir = output_dir / 'android-static-reports'
    evidence_path = report_dir / 'android_secrets_evidence.json'
    if evidence_path.exists() and not rescan:
        logger.info('Using existing Android static scanner evidence: %s', evidence_path)
        return evidence_path
    report_dir.mkdir(parents=True, exist_ok=True)

    scanner_cmd = [
        sys.executable,
        str(TOOLS_DIR / 'android_apk_static_scanner.py'),
        '--out-dir', str(report_dir),
        '--skip-smali',
    ]
    if extracted_dir:
        scanner_cmd.extend(['--extracted-dir', str(extracted_dir)])
    else:
        scanner_cmd.extend(['--apk', str(app_path)])

    _run_stage(
        'Android static scanner',
        scanner_cmd,
        timeout=1200,
    )
    return evidence_path if evidence_path.exists() else None


def _run_mobsf_static(
    app_path: Path,
    mobsf_reports_dir: Path,
    md5: str,
    rescan: bool,
    shutdown: bool,
    timeout: int,
) -> Optional[Path]:
    """Run or reuse a MobSF static scan."""
    cached = _find_mobsf_report_by_hash(mobsf_reports_dir, md5)
    if cached and not rescan:
        logger.info('Using existing MobSF report: %s', cached)
        return cached
    if cached and rescan:
        logger.info('Re-scanning MobSF (--rescan-mobsf)')
    flags = ['--shutdown'] if shutdown else []
    if rescan:
        flags.append('--rescan')
    proc = _run_stage(
        'MobSF static scan',
        [
            sys.executable,
            str(TOOLS_DIR / 'mobsf_scanner.py'),
            '-f', str(app_path),
            '-o', str(mobsf_reports_dir),
            *flags,
        ],
        timeout=timeout,
        cleanup_patterns=('mobsf', 'MobSF'),
    )
    if proc is None:
        _shutdown_mobsf()
        return None
    return _find_mobsf_report_by_hash(mobsf_reports_dir, md5) or _find_latest_by_mtime(mobsf_reports_dir.glob('*.json'))


def _run_mobsf_dynamic(
    app_path: Path,
    mobsf_reports_dir: Path,
    md5: str,
    rescan: bool,
    shutdown: bool,
    timeout: int,
    duration: int,
    activity_test: bool,
    tls_test: bool,
    frida: bool,
    frida_hooks: str,
    frida_aux: str,
    frida_action: str,
) -> Optional[Path]:
    """Run or reuse a MobSF dynamic scan."""
    cached = _find_mobsf_dynamic_report(mobsf_reports_dir, md5)
    if cached and not rescan:
        logger.info('Using existing MobSF dynamic report: %s', cached)
        return cached
    if cached and rescan:
        logger.info('Re-scanning MobSF dynamic (--rescan-mobsf)')
    dyn_cmd = [
        sys.executable,
        str(TOOLS_DIR / 'mobsf_scanner.py'),
        '-f', str(app_path),
        '-o', str(mobsf_reports_dir),
        '--skip-static',
        '--no-pdf',
        '--dynamic',
        '--dynamic-duration', str(duration),
    ]
    if activity_test:
        dyn_cmd.append('--dynamic-activity-test')
    if tls_test:
        dyn_cmd.append('--dynamic-tls-test')
    if frida:
        dyn_cmd.append('--dynamic-frida')
        dyn_cmd.extend(['--dynamic-frida-hooks', frida_hooks, '--dynamic-frida-action', frida_action])
        if frida_aux:
            dyn_cmd.extend(['--dynamic-frida-aux', frida_aux])
    if shutdown:
        dyn_cmd.append('--shutdown')
    proc = _run_stage(
        'MobSF dynamic analysis',
        dyn_cmd,
        timeout=timeout,
        cleanup_patterns=('mobsf', 'MobSF'),
    )
    if proc is None:
        _shutdown_mobsf()
        return None
    return _find_mobsf_dynamic_report(mobsf_reports_dir, md5) or _find_latest_by_mtime(mobsf_reports_dir.glob('*_dynamic.json'))


def _run_beetle(
    app_path: Path,
    beetle_reports_dir: Path,
    md5: str,
    rescan: bool,
    shutdown: bool,
    timeout: int,
) -> Optional[Path]:
    """Run or reuse a Beetle scan."""
    cached = _find_beetle_findings_by_md5(beetle_reports_dir, md5)
    if cached and not rescan:
        logger.info('Using existing Beetle findings: %s', cached)
        return cached
    if cached and rescan:
        logger.info('Re-scanning Beetle (--rescan-beetle)')
    flags = ['--shutdown'] if shutdown else []
    if rescan:
        flags.append('--rescan')
    proc = _run_stage(
        'Beetle scan',
        [
            sys.executable,
            str(TOOLS_DIR / 'beetle_scanner.py'),
            '-f', str(app_path),
            '-o', str(beetle_reports_dir),
            *flags,
        ],
        timeout=timeout,
        cleanup_patterns=('beetle', 'Beetle'),
    )
    if proc is None:
        _shutdown_beetle()
        return None
    return _find_beetle_findings_by_md5(beetle_reports_dir, md5) or _find_latest_by_mtime(beetle_reports_dir.glob('*_findings.json'))


def _mobsf_java_source_dir(app_md5: str) -> Path:
    """Return the path to the Java sources MobSF's own jadx step produced."""
    return Path.home() / '.MobSF' / 'uploads' / app_md5 / 'java_source'


def _reuse_mobsf_java_source(app_md5: str, jadx_output_dir: Path) -> bool:
    """If MobSF already decompiled the APK, mirror its output to jadx_output_dir.

    This avoids a second, concurrent jadx run.  A directory junction is used on
    Windows so the copy is cheap; on non-Windows a symlink is attempted and falls
    back to a copy if symlinking fails.
    """
    mobsf_src = _mobsf_java_source_dir(app_md5)
    if not mobsf_src.exists() or not any(mobsf_src.iterdir()):
        return False
    logger.info('Reusing MobSF jadx output from %s', mobsf_src)
    if jadx_output_dir.exists():
        # Remove an old/stale output so the junction/symlink is clean.
        if jadx_output_dir.is_symlink() or jadx_output_dir.is_junction():
            jadx_output_dir.rmdir()
        else:
            shutil.rmtree(jadx_output_dir)
    try:
        if sys.platform == 'win32':
            subprocess.run(
                ['cmd', '/c', 'mklink', '/J', str(jadx_output_dir), str(mobsf_src)],
                capture_output=True,
                text=True,
                check=True,
                timeout=60,
            )
        else:
            os.symlink(mobsf_src, jadx_output_dir)
        logger.info('Linked jadx output directory to MobSF decompiled sources')
        return True
    except Exception:
        logger.debug('Could not link MobSF jadx output; falling back to copy', exc_info=True)
        try:
            shutil.copytree(mobsf_src, jadx_output_dir)
            logger.info('Copied MobSF jadx output to %s', jadx_output_dir)
            return True
        except Exception:
            logger.warning('Could not reuse MobSF jadx output; will run jadx directly', exc_info=True)
    return False


def _count_java(root: Path, limit: int = 1) -> int:
    """Count .java files under root (stops early once ``limit`` reached)."""
    if not root or not root.exists():
        return 0
    n = 0
    try:
        for _dp, _dirs, files in os.walk(root):
            for f in files:
                if f.endswith('.java'):
                    n += 1
                    if n >= limit:
                        return n
    except Exception:
        pass
    return n


def _run_jadx(
    app_path: Path,
    app_md5: str,
    jadx_output_dir: Path,
    rescan: bool,
    memory: str,
    timeout: int,
    reuse_only: bool = False,
    threads: int = 4,
) -> None:
    """Run or reuse a jadx decompilation.

    A MobSF static scan already decompiles the APK internally
    (``~/.MobSF/uploads/<md5>/java_source``). Reusing that avoids a second,
    multi-minute decompile and, just as importantly, avoids running an 8g-heap
    jadx while the container VM is still holding RAM. Order of preference:

    1. An existing, non-empty ``jadx_output_dir`` (unless --rescan-jadx).
    2. MobSF's own decompiled ``java_source`` (linked/copied).
    3. A fresh jadx run, with an automatic reduced-heap retry on OOM.
    """
    # Remove any stale jadx processes before starting a new one.
    _cleanup_processes(('jadx',))

    if not rescan and jadx_output_dir.exists() and _count_java(jadx_output_dir) > 0:
        logger.info('Using existing jadx output (%d+ java files): %s',
                    _count_java(jadx_output_dir, 100000), jadx_output_dir)
        return

    if not rescan:
        mobsf_files = _count_java(_mobsf_java_source_dir(app_md5), 100000)
        if mobsf_files > 0:
            logger.info('MobSF already decompiled this APK (%d java files); reusing instead of a fresh jadx run', mobsf_files)
            if _reuse_mobsf_java_source(app_md5, jadx_output_dir):
                return
            logger.warning('MobSF source reuse failed; falling back to a fresh jadx run')

    if reuse_only:
        logger.info(
            'MobSF jadx output not available and --reuse-mobsf-jadx-only is set; '
            'skipping jadx decompilation instead of running a fresh scan.'
        )
        return

    if jadx_output_dir.exists() and any(jadx_output_dir.iterdir()) and rescan:
        logger.info('Re-decompiling with jadx (--rescan-jadx)')
        shutil.rmtree(jadx_output_dir)

    def _attempt(heap: str, tag: str) -> bool:
        jadx_cmd = [
            sys.executable,
            str(TOOLS_DIR / 'jadx_decompile.py'),
            '-f', str(app_path),
            '-o', str(jadx_output_dir),
            '-m', heap,
            '-t', str(threads),
        ]
        logger.info('jadx attempt %s with heap %s', tag, heap)
        _run_stage(
            f'jadx decompilation ({tag}, {heap})',
            jadx_cmd,
            timeout=timeout,
            cleanup_patterns=('jadx',),
        )
        _cleanup_processes(('jadx',))
        return _count_java(jadx_output_dir) > 0

    ok = _attempt(memory, 'primary')
    if not ok:
        # A common cause is OOM under memory pressure (e.g. container VM still
        # up, or heap too large for available RAM). Retry once with a smaller
        # heap before giving up for real.
        lowered = '4g'
        logger.warning('jadx produced no sources with heap %s; retrying once with %s '
                       'before declaring failure', memory, lowered)
        if jadx_output_dir.exists():
            shutil.rmtree(jadx_output_dir, ignore_errors=True)
        ok = _attempt(lowered, 'reduced-heap-retry')

    if not ok:
        logger.error('jadx decompilation FAILED to produce any .java output after retry. '
                     'Downstream MASTG file-reference verification will be limited. '
                     'Check jadx heap vs available RAM and that the container VM was torn down.')
    else:
        logger.info('jadx output ready: %d java files', _count_java(jadx_output_dir, 100000))


def _shutdown_mobsf() -> None:
    """Stop the MobSF server via the scanner's shutdown helper."""
    logger.info('Stopping MobSF server')
    try:
        _run_stage(
            'Stop MobSF server',
            [sys.executable, str(TOOLS_DIR / 'mobsf_scanner.py'), '--shutdown-only'],
            timeout=120,
            cleanup_patterns=('mobsf', 'MobSF'),
        )
    except Exception:
        logger.exception('MobSF shutdown helper failed; forcing process cleanup')
    _cleanup_processes(('mobsf', 'MobSF'))


def _shutdown_beetle() -> None:
    """Stop the Beetle Docker Compose stack via the scanner's shutdown helper."""
    logger.info('Stopping Beetle server')
    try:
        _run_stage(
            'Stop Beetle server',
            [sys.executable, str(TOOLS_DIR / 'beetle_scanner.py'), '--shutdown-only'],
            timeout=120,
            cleanup_patterns=('beetle', 'Beetle'),
        )
    except Exception:
        logger.exception('Beetle shutdown helper failed; forcing process cleanup')
    _cleanup_processes(('beetle', 'Beetle'))


def _docker_resources_active(beetle_dir: Optional[Path]) -> bool:
    """Return True if Beetle containers or a Rancher/WSL VM is still up."""
    # 1. Any running container from the Beetle compose project?
    try:
        out = subprocess.run(
            ['docker', 'ps', '--format', '{{.Names}}'],
            capture_output=True, text=True, timeout=30,
        )
        if out.returncode == 0 and out.stdout.strip():
            names = out.stdout.lower()
            if 'cortex' in names or 'beetle' in names:
                return True
    except Exception:
        pass
    # 2. Rancher Desktop WSL distros still Running?
    if sys.platform == 'win32':
        try:
            out = subprocess.run(
                ['wsl', '-l', '-v'],
                capture_output=True, text=True, timeout=30,
                encoding='utf-16-le', errors='replace',
            )
            text = (out.stdout or '').replace('\x00', '')
            for line in text.splitlines():
                low = line.lower()
                if 'rancher-desktop' in low and 'running' in low:
                    return True
        except Exception:
            pass
    return False


def _teardown_docker_after_beetle(beetle_dir: Optional[Path], terminate_wsl: bool = True) -> None:
    """Fully free the container VM's resources before a memory-heavy jadx run.

    The Beetle scanner only runs ``docker compose down`` if *it* started the
    Docker daemon; when Rancher/Docker was already running it leaves the WSL VM
    (and its multi-GB RAM reservation) up. jadx then runs with 8g heap inside a
    starved host. This helper forces a full teardown:

    1. ``docker compose down`` in the Beetle project dir (idempotent).
    2. Poll until no Beetle container and no Running Rancher WSL distro remains.
    3. Optionally ``wsl --terminate`` the Rancher distros to release RAM
       (guarded: only Rancher distros, never a user's own WSL workload).
    """
    logger.info('Tearing down container VM before jadx (freeing RAM)')
    # 1. Best-effort compose down in the known Beetle dir(s).
    dirs: list[Path] = []
    if beetle_dir:
        dirs.append(beetle_dir)
    env_dir = os.environ.get('BEETLE_DIR')
    if env_dir:
        dirs.append(Path(env_dir))
    seen = set()
    for d in dirs:
        try:
            d = d.resolve()
        except Exception:
            continue
        if d in seen or not (d / 'docker-compose.yml').exists():
            continue
        seen.add(d)
        try:
            subprocess.run(['docker', 'compose', 'down', '--remove-orphans'],
                           cwd=str(d), capture_output=True, text=True, timeout=180)
            logger.info('docker compose down completed in %s', d)
        except Exception:
            logger.debug('docker compose down failed in %s', d, exc_info=True)

    # 2. Wait (up to ~60s) for containers to disappear; WSL may lag behind.
    for _ in range(30):
        if not _docker_resources_active(beetle_dir):
            break
        time.sleep(2)

    # 3. Terminate Rancher WSL distros to release the VM's RAM if still up.
    if terminate_wsl and sys.platform == 'win32':
        try:
            out = subprocess.run(['wsl', '-l', '-v'], capture_output=True, text=True,
                                 timeout=30, encoding='utf-16-le', errors='replace')
            text = (out.stdout or '').replace('\x00', '')
            running = []
            for line in text.splitlines():
                low = line.lower()
                if 'rancher-desktop' in low and 'running' in low:
                    token = line.split()[0] if line.split() else ''
                    token = token.lstrip('*').strip()
                    if token:
                        running.append(token)
            for distro in running:
                try:
                    subprocess.run(['wsl', '--terminate', distro],
                                   capture_output=True, text=True, timeout=60)
                    logger.info('Terminated WSL distro %s to free RAM', distro)
                except Exception:
                    logger.debug('wsl --terminate %s failed', distro, exc_info=True)
        except Exception:
            logger.debug('WSL enumerate/terminate failed', exc_info=True)

    if _docker_resources_active(beetle_dir):
        logger.warning('Container VM still reports active after teardown; jadx may run under memory pressure')
    else:
        logger.info('Container VM resources released before jadx')


def _run_mobsf_static_mapper(
    mobsf_report: Path,
    mobsf_mastg_dir: Path,
    jadx_output_dir: Path,
) -> None:
    decompile_arg = ['-d', str(jadx_output_dir)] if jadx_output_dir.exists() and any(jadx_output_dir.iterdir()) else []
    _run_stage(
        'MobSF static -> MASTG mapping',
        [
            sys.executable,
            str(TOOLS_DIR / 'mobsf_mastg_mapper.py'),
            '-r', str(mobsf_report),
            '-o', str(mobsf_mastg_dir),
            *decompile_arg,
        ],
        timeout=300,
    )


def _run_beetle_mapper(
    beetle_findings: Path,
    beetle_mastg_dir: Path,
    jadx_output_dir: Path,
) -> None:
    decompile_arg = ['-d', str(jadx_output_dir)] if jadx_output_dir.exists() and any(jadx_output_dir.iterdir()) else []
    _run_stage(
        'Beetle -> MASTG mapping',
        [
            sys.executable,
            str(TOOLS_DIR / 'beetle_mastg_mapper.py'),
            '-r', str(beetle_findings),
            '-o', str(beetle_mastg_dir),
            *decompile_arg,
        ],
        timeout=300,
    )


def _run_mobsf_dynamic_mapper(
    dynamic_report: Path,
    mobsf_dynamic_mastg_dir: Path,
) -> None:
    _run_stage(
        'MobSF dynamic -> MASTG mapping',
        [
            sys.executable,
            str(TOOLS_DIR / 'mobsf_dynamic_mastg_mapper.py'),
            '-r', str(dynamic_report),
            '-o', str(mobsf_dynamic_mastg_dir),
        ],
        timeout=300,
    )


def _find_drozer_report(
    drozer_reports_dir: Path,
    app_path: Path,
) -> Optional[Path]:
    """Find an existing drozer report for the given APK."""
    try:
        package = _get_package(app_path)
    except Exception:
        logger.debug('Could not determine package for drozer cache lookup', exc_info=True)
        return None
    safe_pkg = re.sub(r'[^\w.]', '_', package)
    candidate = drozer_reports_dir / f'{safe_pkg}_drozer_report.json'
    return candidate if candidate.exists() else None


def _find_standalone_dynamic_report(
    standalone_dynamic_dir: Path,
    app_path: Path,
) -> Optional[Path]:
    """Find an existing standalone dynamic report for the given APK."""
    stem = app_path.stem
    candidates = sorted(
        standalone_dynamic_dir.glob(f'{stem}*_dynamic.json'),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


def _run_standalone_dynamic(
    app_path: Path,
    output_dir: Path,
    rescan: bool,
    duration: int,
    activity_test: bool,
    monkey_events: int,
    frida_server: Optional[Path],
    device: Optional[str],
    spawn: bool,
    ssl_bypass: bool = False,
) -> Optional[Path]:
    """Run or reuse the standalone Android dynamic analyzer."""
    standalone_dynamic_dir = output_dir / 'standalone-dynamic-reports'
    standalone_dynamic_dir.mkdir(parents=True, exist_ok=True)

    cached = _find_standalone_dynamic_report(standalone_dynamic_dir, app_path)
    if cached and not rescan:
        logger.info('Using existing standalone dynamic report: %s', cached)
        return cached

    cmd = [
        sys.executable,
        str(TOOLS_DIR / 'android_dynamic_analyzer.py'),
        '-f', str(app_path),
        '-o', str(standalone_dynamic_dir),
        '--duration', str(duration),
        '--monkey-events', str(monkey_events),
        '--manifest-cache-dir', str(output_dir / 'manifest-cache'),
    ]
    if activity_test:
        cmd.append('--activity-test')
    if frida_server:
        cmd.extend(['--frida-server', str(frida_server)])
    if device:
        cmd.extend(['--device', device])
    if spawn:
        cmd.append('--spawn')
    if ssl_bypass:
        cmd.append('--ssl-bypass')

    proc = _run_stage(
        'Standalone dynamic analysis',
        cmd,
        timeout=3600,
    )

    # Parse the report path from the analyzer output.
    json_path: Optional[Path] = None
    for line in (proc.stdout or '').splitlines():
        if line.startswith('DYNAMIC_JSON_PATH='):
            json_path = Path(line.split('=', 1)[1].strip())
            break

    if json_path and json_path.exists():
        return json_path

    return _find_standalone_dynamic_report(standalone_dynamic_dir, app_path)


def _extract_mastg_ids_from_mobsf(report: dict) -> set[str]:
    """Collect MASTG IDs from a MobSF report using the static mapper."""
    from mobsf_mastg_mapper import _map_to_mastg
    ids: set[str] = set()
    for rule, data in report.get('code_analysis', {}).get('findings', {}).items():
        metadata = data.get('metadata', {})
        title = metadata.get('description', rule).split('\n')[0]
        description = metadata.get('description', '')
        ids.update(_map_to_mastg(rule, title, description))
    for item in report.get('manifest_analysis', {}).get('manifest_findings', []):
        ids.update(_map_to_mastg(item.get('rule', ''), item.get('title', ''), item.get('description', '')))
    return ids


def _extract_mastg_ids_from_beetle(findings: dict) -> set[str]:
    """Collect MASTG IDs from Beetle findings using the beetle mapper."""
    from beetle_mastg_mapper import _map_finding
    ids: set[str] = set()
    for finding in findings.get('findings', []):
        ids.update(_map_finding(finding))
    return ids


def _derive_standalone_dynamic_config(
    mobsf_report: Optional[Path],
    beetle_findings: Optional[Path],
    requested_activity_test: bool,
    requested_duration: int,
) -> tuple[bool, int]:
    """Use static/Beetle MASTG findings to focus dynamic analysis.

    Enables the exported-activity tester and extends runtime when platform,
    network, crypto, or storage issues were flagged.
    """
    ids: set[str] = set()
    if mobsf_report and mobsf_report.exists():
        try:
            ids.update(_extract_mastg_ids_from_mobsf(json.loads(mobsf_report.read_text(encoding='utf-8'))))
        except Exception:
            logger.exception('Failed to extract MASTG IDs from MobSF report')
    if beetle_findings and beetle_findings.exists():
        try:
            ids.update(_extract_mastg_ids_from_beetle(json.loads(beetle_findings.read_text(encoding='utf-8'))))
        except Exception:
            logger.exception('Failed to extract MASTG IDs from Beetle findings')

    # PLATFORM findings (exported components, IPC, deep links) benefit most
    # from the activity tester; NETWORK findings also exercise the app surface.
    activity_test = requested_activity_test or bool(ids) and any(
        x.startswith('MSTG-PLATFORM') or x.startswith('MSTG-NETWORK') for x in ids
    )

    extra_duration = 0
    if any(x.startswith('MSTG-NETWORK') for x in ids):
        extra_duration = max(extra_duration, 15)
    if any(x.startswith('MSTG-CRYPTO') for x in ids):
        extra_duration = max(extra_duration, 15)
    if any(x.startswith('MSTG-STORAGE') for x in ids):
        extra_duration = max(extra_duration, 10)
    if any(x.startswith('MSTG-PLATFORM') for x in ids):
        extra_duration = max(extra_duration, 20)
    duration = requested_duration + extra_duration

    return activity_test, duration


def _merge_dynamic_reports(
    mobsf_dynamic: Optional[Path],
    standalone_dynamic: Optional[Path],
    drozer_report: Optional[Path],
    merged_dir: Path,
) -> Optional[Path]:
    """Merge MobSF dynamic, standalone dynamic, and drozer JSONs for a unified MASTG view."""
    if not mobsf_dynamic and not standalone_dynamic and not drozer_report:
        return None

    merged_dir.mkdir(parents=True, exist_ok=True)

    mobsf_data = json.loads(mobsf_dynamic.read_text(encoding='utf-8')) if mobsf_dynamic else {}
    standalone_data = json.loads(standalone_dynamic.read_text(encoding='utf-8')) if standalone_dynamic else {}
    drozer_data = json.loads(drozer_report.read_text(encoding='utf-8')) if drozer_report else None

    if mobsf_dynamic:
        merged_path = merged_dir / f'{mobsf_dynamic.stem}_merged.json'
    elif standalone_dynamic:
        merged_path = merged_dir / f'{standalone_dynamic.stem}_merged.json'
    else:
        safe_pkg = re.sub(r'[^\w.]', '_', drozer_data.get('package', 'drozer'))
        merged_path = merged_dir / f'{safe_pkg}_drozer_merged.json'

    def _union(a: list, b: list, key=None) -> list:
        seen: set = set()
        result: list = []
        for item in a + b:
            k = key(item) if key else item
            if k not in seen:
                seen.add(k)
                result.append(item)
        return result

    def _file_key(f: dict) -> tuple[str, str]:
        return (f.get('type', ''), f.get('file', ''))

    def _tracker_key(t: dict) -> tuple[str, str]:
        return (t.get('name', ''), t.get('url', ''))

    merged: dict = {
        'title': mobsf_data.get('title') or standalone_data.get('package') or (drozer_data.get('package', 'Merged dynamic report') if drozer_data else 'Merged dynamic report'),
        'package': standalone_data.get('package') or mobsf_data.get('package') or (drozer_data.get('package') if drozer_data else ''),
        'hash': mobsf_data.get('hash', ''),
        'urls': sorted(set(mobsf_data.get('urls', []) + standalone_data.get('urls', []))),
        'domains': {},
        'files': _union(mobsf_data.get('files', []), standalone_data.get('files', []), _file_key),
        'tls_tests': {**standalone_data.get('tls_tests', {}), **mobsf_data.get('tls_tests', {})},
        'trackers': {'trackers': _union(
            mobsf_data.get('trackers', {}).get('trackers', []),
            standalone_data.get('trackers', {}).get('trackers', []),
            _tracker_key,
        )},
        'apimon': {},
        'droidmon': {},
        'frida_logs': {'messages': []},
    }

    for d in (mobsf_data.get('domains', {}), standalone_data.get('domains', {})):
        for domain, meta in d.items():
            if domain not in merged['domains']:
                merged['domains'][domain] = meta
            elif meta.get('bad') == 'yes':
                merged['domains'][domain]['bad'] = 'yes'

    for key in ('apimon', 'droidmon'):
        a = mobsf_data.get(key, {})
        b = standalone_data.get(key, {})
        for k, values in {**a, **b}.items():
            merged[key][k] = sorted(set(a.get(k, []) + b.get(k, [])))

    mobsf_logs = mobsf_data.get('frida_logs', {})
    if isinstance(mobsf_logs, dict):
        mobsf_logs = mobsf_logs.get('messages', [])
    if not isinstance(mobsf_logs, list):
        mobsf_logs = []
    standalone_logs = standalone_data.get('frida_logs', {})
    if isinstance(standalone_logs, dict):
        standalone_logs = standalone_logs.get('messages', [])
    if not isinstance(standalone_logs, list):
        standalone_logs = []
    merged['frida_logs']['messages'] = _union(mobsf_logs, standalone_logs)

    for extra in ('native_net', 'package_dump', 'java_available', 'java_diagnostics', 'logcat', 'network_sockets'):
        if extra in standalone_data:
            merged[extra] = standalone_data[extra]
        elif extra in mobsf_data:
            merged[extra] = mobsf_data[extra]

    if drozer_data:
        merged['drozer'] = drozer_data

    merged_path.write_text(json.dumps(merged, indent=2), encoding='utf-8')
    logger.info('Merged dynamic report saved: %s', merged_path)
    return merged_path


def _run_drozer(
    app_path: Path,
    output_dir: Path,
    rescan: bool,
    port: int,
    modules: list[str],
    agent_apk: Optional[Path],
    agent_package: Optional[str],
    device: Optional[str],
    drozer_exe: Optional[Path],
    module_timeout: int,
) -> Optional[Path]:
    """Run or reuse the drozer attack-surface analyzer."""
    drozer_dir = output_dir / 'drozer-reports'
    drozer_dir.mkdir(parents=True, exist_ok=True)

    package = _get_package(app_path)
    safe_pkg = re.sub(r'[^\w.]', '_', package)
    cached = drozer_dir / f'{safe_pkg}_drozer_report.json'
    if cached.exists() and not rescan:
        logger.info('Using existing drozer report: %s', cached)
        return cached

    cmd = [
        sys.executable,
        str(TOOLS_DIR / 'drozer_analyzer.py'),
        '-p', package,
        '--port', str(port),
        '-o', str(drozer_dir),
        '--python-exe', sys.executable,
        '--module-timeout', str(module_timeout),
    ]
    if modules:
        cmd.extend(['--modules', ','.join(modules)])
    if device:
        cmd.extend(['-d', device])
    if agent_apk:
        cmd.extend(['--agent-apk', str(agent_apk)])
    if agent_package:
        cmd.extend(['--agent-package', agent_package])
    if drozer_exe:
        cmd.extend(['--drozer-exe', str(drozer_exe)])

    proc = _run_stage('drozer attack surface analysis', cmd, timeout=3600)
    for line in (proc.stdout or '').splitlines():
        if line.startswith('DROZER_JSON_PATH='):
            return Path(line.split('=', 1)[1].strip())
    return cached if cached.exists() else None


def _run_reports_only(args: argparse.Namespace) -> int:
    """Regenerate MASTG mappings, comparison, and checklist reports from cached scan artifacts."""
    app_path: Path = args.file
    output_dir: Path = args.output_dir
    mobsf_reports_dir = output_dir / 'mobsf-reports'
    beetle_reports_dir = output_dir / 'beetle-reports'
    jadx_output_dir = output_dir / 'jadx-decompiled'
    mobsf_mastg_dir = output_dir / 'mobsf-mastg-mappings'
    beetle_mastg_dir = output_dir / 'beetle-mastg-mappings'
    mobsf_dynamic_mastg_dir = output_dir / 'mobsf-dynamic-mastg-mappings'
    comparison_dir = output_dir / 'mobsf-beetle-comparisons'
    standalone_dynamic_dir = output_dir / 'standalone-dynamic-reports'
    drozer_reports_dir = output_dir / 'drozer-reports'

    apk_md5 = _apk_md5(app_path)
    logger.info('Reports-only mode: reusing cached artifacts for %s (%s)', app_path.name, apk_md5)

    mobsf_report = _find_mobsf_report_by_hash(mobsf_reports_dir, apk_md5) or _find_latest_by_mtime(
        p for p in mobsf_reports_dir.glob('*.json')
        if not any(tag in p.name for tag in ('_dynamic', '_findings', '_summary', '_frida'))
    )
    beetle_findings = _find_beetle_findings_by_md5(beetle_reports_dir, apk_md5) or _find_latest_by_mtime(beetle_reports_dir.glob('*_findings.json'))
    standalone_dynamic_report = _find_standalone_dynamic_report(standalone_dynamic_dir, app_path)
    drozer_report = _find_drozer_report(drozer_reports_dir, app_path)

    if not mobsf_report and not beetle_findings:
        logger.error('No cached MobSF or Beetle reports found; run a full assessment first')
        return 1

    merged_dynamic_report = _merge_dynamic_reports(
        None,
        standalone_dynamic_report,
        drozer_report,
        output_dir / 'dynamic-reports-merged',
    )

    if mobsf_report:
        _run_mobsf_static_mapper(mobsf_report, mobsf_mastg_dir, jadx_output_dir)
    else:
        logger.warning('No cached MobSF report; skipping MobSF static -> MASTG mapping')

    # Regenerate API key verification evidence from the cached MobSF report.
    api_key_evidence = _run_api_key_verifier(
        mobsf_report,
        output_dir,
        bundle_id=args.api_key_bundle_id,
        package=args.api_key_package,
        sha1=args.api_key_sha1,
        no_network=args.no_api_key_network,
        skip=args.no_api_key_verify,
    )

    # Re-extract the react-native-config .env block for iOS IPAs.
    if _is_ios(app_path):
        _run_react_native_config_extractor(app_path, output_dir, skip=args.no_rnc_extract)

    if beetle_findings:
        _run_beetle_mapper(beetle_findings, beetle_mastg_dir, jadx_output_dir)
    else:
        logger.warning('No cached Beetle findings; skipping Beetle -> MASTG mapping')

    if merged_dynamic_report:
        _run_mobsf_dynamic_mapper(merged_dynamic_report, mobsf_dynamic_mastg_dir)
    else:
        logger.warning('No dynamic report available; skipping dynamic -> MASTG mapping')

    app_name = _extract_app_name(mobsf_report) if mobsf_report else app_path.stem

    comparison_json: Optional[Path] = None
    if not args.no_comparison and mobsf_report and beetle_findings:
        cmp_cmd = [
            sys.executable,
            str(TOOLS_DIR / 'compare_mobsf_beetle.py'),
            '-m', str(mobsf_report),
            '-b', str(beetle_findings),
            '-o', str(comparison_dir),
        ]
        if merged_dynamic_report:
            cmp_cmd.extend(['-d', str(merged_dynamic_report)])
        if args.export_reports:
            cmp_cmd.append('--json-out')
        _run_stage('MobSF vs Beetle comparison', cmp_cmd, timeout=300)
        json_candidates = sorted(comparison_dir.glob('*_mobsf_vs_beetle.json'))
        if json_candidates:
            comparison_json = json_candidates[0]
    elif not args.no_comparison:
        logger.warning('Skipping comparison because MobSF or Beetle results are missing')

    if args.export_reports and comparison_json:
        _run_stage(
            'Export comparison reports',
            [
                sys.executable,
                str(TOOLS_DIR / 'generate_findings_reports.py'),
                str(comparison_json),
                '-o', str(comparison_dir),
                '--prefix', args.reports_prefix,
                '--target', app_name,
            ],
            timeout=300,
        )

    if args.checklist and mobsf_report:
        checklist_cmd = [
            sys.executable,
            str(TOOLS_DIR / 'generate_checklist_report.py'),
            '-c', str(args.checklist),
            '-m', str(mobsf_report),
            '-j', str(jadx_output_dir),
            '-t', app_name,
            '-o', str(output_dir / 'checklist-reports'),
        ]
        if beetle_findings:
            checklist_cmd.extend(['-b', str(beetle_findings)])
        else:
            checklist_cmd.append('--no-beetle')
        if merged_dynamic_report:
            checklist_cmd.extend(['-d', str(merged_dynamic_report)])
        # Reuse existing iOS / API-key evidence if present.
        ios_evidence_dir = output_dir / 'ios-static-reports'
        for ev in sorted(ios_evidence_dir.glob('*.evidence.json')):
            checklist_cmd.extend(['--secrets-evidence', str(ev)])
        if api_key_evidence:
            checklist_cmd.extend(['--secrets-evidence', str(api_key_evidence)])
            checklist_cmd.extend(['--custom-findings', str(api_key_evidence)])
        _run_stage('Generate checklist-aligned Excel report', checklist_cmd, timeout=300)

    print('\nMobile Assessment Pipeline Complete (reports-only)')
    print('====================================')
    print(f'Target: {app_path}')
    print(f'Output directory: {output_dir.resolve()}')
    print('Artifacts:')
    if mobsf_report:
        print(f'  MobSF report:              {mobsf_report}')
    if beetle_findings:
        print(f'  Beetle findings:           {beetle_findings}')
    if merged_dynamic_report:
        print(f'  Merged dynamic report:     {merged_dynamic_report}')
    print(f'  Comparison report:         {comparison_dir}')
    if args.checklist:
        print(f'  Checklist-aligned Excel:   {output_dir / "checklist-reports"}')
    _write_run_summary(output_dir, {
        'mode': 'reports-only',
        'status': 'complete',
        'target': app_path,
        'output_dir': output_dir,
        'artifacts': {
            'mobsf_report': mobsf_report,
            'beetle_findings': beetle_findings,
            'merged_dynamic_report': merged_dynamic_report,
            'comparison_report': comparison_dir,
            'checklist_excel': (output_dir / 'checklist-reports') if args.checklist else None,
        },
    })
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Run MobSF + Beetle + jadx + MASTG mapping + comparison for an APK or IPA.',
    )
    parser.add_argument(
        '-f', '--file',
        required=True,
        type=Path,
        help='Path to the APK or IPA file to assess.',
    )
    parser.add_argument(
        '-o', '--output-dir',
        type=Path,
        default=Path(os.environ.get('MOBILE_ASSESSMENT_OUTPUT_DIR', DEFAULT_OUTPUT_DIR)),
        help=f'Base directory for all reports. Default: {DEFAULT_OUTPUT_DIR}',
    )
    parser.add_argument(
        '--rescan-mobsf',
        action='store_true',
        help='Always run MobSF scan, even if a report already exists.',
    )
    parser.add_argument(
        '--mobsf-timeout',
        type=int,
        default=int(os.environ.get('MOBSF_TIMEOUT', '1200')),
        help='Timeout in seconds for the MobSF static scan. Default: 1200',
    )
    parser.add_argument(
        '--mobsf-dynamic-timeout',
        type=int,
        default=int(os.environ.get('MOBSF_DYNAMIC_TIMEOUT', '3600')),
        help='Timeout in seconds for the MobSF dynamic scan. Default: 3600',
    )
    parser.add_argument(
        '--rescan-beetle',
        action='store_true',
        help='Always run Beetle scan, even if findings already exist.',
    )
    parser.add_argument(
        '--beetle-timeout',
        type=int,
        default=int(os.environ.get('BEETLE_TIMEOUT', '1800')),
        help='Timeout in seconds for the Beetle scan. Default: 1800',
    )
    parser.add_argument(
        '--rescan-jadx',
        action='store_true',
        help='Always run jadx decompilation, even if sources already exist.',
    )
    parser.add_argument(
        '--run-ios-static',
        action='store_true',
        help='Run the iOS static scanner (IPA inputs only).',
    )
    parser.add_argument(
        '--rescan-ios-static',
        action='store_true',
        help='Always run the iOS static scanner, even if a report already exists.',
    )
    parser.add_argument(
        '--run-android-static',
        action='store_true',
        help='Run the custom Android static scanner (apktool + fast resource/native scans) for APK inputs.',
    )
    parser.add_argument(
        '--android-extracted-dir',
        type=Path,
        default=None,
        help='Path to an already apktool-extracted APK directory. If omitted with --run-android-static, apktool will be run automatically.',
    )
    parser.add_argument(
        '--rescan-android-static',
        action='store_true',
        help='Always run the Android static scanner, even if evidence already exists.',
    )
    parser.add_argument(
        '--fast',
        action='store_true',
        help='Fast mode: skip jadx decompilation. Stages still run sequentially. '
             'MobSF/standalone dynamic are still only run if explicitly requested.',
    )
    parser.add_argument(
        '--no-jadx',
        action='store_true',
        help='Skip the jadx decompilation step.',
    )
    parser.add_argument(
        '--jadx-timeout',
        type=int,
        default=3600,
        help='Seconds to wait for jadx decompilation. Default: 3600',
    )
    parser.add_argument(
        '--jadx-threads',
        type=int,
        default=int(os.environ.get('JADX_THREADS', '4')),
        help='Number of jadx decompilation threads. Default: 4 (or JADX_THREADS env var)',
    )
    parser.add_argument(
        '--reuse-mobsf-jadx-only',
        action='store_true',
        help='Reuse MobSF\'s own jadx output if it exists; otherwise skip jadx entirely. '
             'Never run a fresh jadx scan unless explicitly requested.',
    )
    parser.add_argument(
        '--no-comparison',
        action='store_true',
        help='Skip the MobSF vs Beetle comparison step.',
    )
    parser.add_argument(
        '--reports-only',
        action='store_true',
        help='Skip all scans and regenerate the MASTG mappings, comparison, and checklist reports from cached artifacts.',
    )
    parser.add_argument(
        '--memory',
        type=str,
        default=os.environ.get('JADX_MEMORY', '8g'),
        help='JVM max heap for jadx, e.g. 8g, 12g. Default: 8g',
    )
    parser.add_argument(
        '--export-reports',
        action='store_true',
        help='Also generate Excel/PDF/CSV reports from the comparison JSON.',
    )
    parser.add_argument(
        '--reports-prefix',
        type=str,
        default='comparison',
        help='Filename prefix for Excel/PDF/CSV comparison reports. Default: comparison',
    )
    parser.add_argument(
        '--dynamic',
        action='store_true',
        help='Also run MobSF dynamic analysis on a connected/emulated Android device (Android APKs only).',
    )
    parser.add_argument(
        '--dynamic-duration',
        type=int,
        default=30,
        help='Seconds to let the dynamic analyzer run. Default: 30',
    )
    parser.add_argument(
        '--dynamic-activity-test',
        action='store_true',
        help='Run the MobSF exported-activity tester during dynamic analysis.',
    )
    parser.add_argument(
        '--dynamic-tls-test',
        action='store_true',
        help='Run the MobSF TLS/SSL tests during dynamic analysis.',
    )
    parser.add_argument(
        '--dynamic-frida',
        action='store_true',
        help='Instrument the app with Frida during dynamic analysis.',
    )
    parser.add_argument(
        '--dynamic-frida-hooks',
        type=str,
        default='ssl_pinning_bypass,debugger_check_bypass,root_bypass,api_monitor',
        help='Comma-separated default Frida hooks. Default: ssl_pinning_bypass,debugger_check_bypass,root_bypass,api_monitor',
    )
    parser.add_argument(
        '--dynamic-frida-aux',
        type=str,
        default='',
        help='Comma-separated auxiliary Frida scripts (e.g. dump_clipboard).',
    )
    parser.add_argument(
        '--dynamic-frida-action',
        type=str,
        choices=('spawn', 'attach'),
        default='spawn',
        help='Frida instrumentation mode. Default: spawn',
    )
    parser.add_argument(
        '--standalone-dynamic',
        action='store_true',
        help='Run the standalone Android dynamic analyzer (MobSF-free Frida agent) on a connected/emulated device (Android APKs only).',
    )
    parser.add_argument(
        '--standalone-dynamic-duration',
        type=int,
        default=30,
        help='Seconds to let the standalone dynamic analyzer run. Default: 30',
    )
    parser.add_argument(
        '--standalone-dynamic-activity-test',
        action='store_true',
        help='Enumerate and start exported activities during standalone dynamic analysis.',
    )
    parser.add_argument(
        '--standalone-dynamic-monkey-events',
        type=int,
        default=0,
        help='Number of random UI monkey events during standalone dynamic analysis. Default: 0',
    )
    parser.add_argument(
        '--standalone-dynamic-frida-server',
        type=Path,
        default=None,
        help='Path to the Android frida-server binary for the standalone dynamic analyzer.',
    )
    parser.add_argument(
        '--standalone-dynamic-device',
        type=str,
        default=None,
        help='adb device serial for the standalone dynamic analyzer. Uses the default USB device if omitted.',
    )
    parser.add_argument(
        '--standalone-dynamic-no-spawn',
        action='store_true',
        help='Attach to a running process instead of spawning in standalone dynamic analysis. Default is spawn mode.',
    )
    parser.add_argument(
        '--standalone-dynamic-ssl-bypass',
        action='store_true',
        help='Install the SSL/TLS certificate-pinning bypass in standalone dynamic analysis so pinned '
             'HTTPS traffic reaches an interception proxy (MASTG-NETWORK-4).',
    )
    parser.add_argument(
        '--rescan-standalone-dynamic',
        action='store_true',
        help='Always run the standalone dynamic analyzer, even if a report already exists.',
    )
    parser.add_argument(
        '--standalone-dynamic-targeted',
        action='store_true',
        help='Use existing MobSF/Beetle MASTG findings to enable activity testing and extend runtime.',
    )
    parser.add_argument(
        '--drozer',
        action='store_true',
        help='Run drozer attack-surface modules on a connected/emulated Android device (Android APKs only).',
    )
    parser.add_argument(
        '--drozer-port',
        type=int,
        default=int(os.environ.get('DROZER_PORT', '31415')),
        help='drozer Agent embedded server port. Default: 31415',
    )
    parser.add_argument(
        '--drozer-modules',
        type=str,
        default='',
        help='Comma-separated drozer module templates. "{package}" is substituted. If omitted, a standard baseline is used.',
    )
    parser.add_argument(
        '--drozer-agent-apk',
        type=Path,
        default=None,
        help='Path to the drozer Agent APK to install before running.',
    )
    parser.add_argument(
        '--drozer-agent-package',
        type=str,
        default=None,
        help='Expected drozer Agent package name. If omitted, known names are tried.',
    )
    parser.add_argument(
        '--drozer-device',
        type=str,
        default=None,
        help='adb device serial for drozer. Uses the default USB device if omitted.',
    )
    parser.add_argument(
        '--drozer-exe',
        type=Path,
        default=None,
        help='Path to the drozer executable. Searches PATH if omitted.',
    )
    parser.add_argument(
        '--drozer-module-timeout',
        type=int,
        default=120,
        help='Per-drozer-module timeout in seconds. Default: 120',
    )
    parser.add_argument(
        '--rescan-drozer',
        action='store_true',
        help='Always run drozer analysis, even if a report already exists.',
    )
    parser.add_argument(
        '--parallel',
        action='store_true',
        help='DEPRECATED: pipeline now always runs stages sequentially. This flag is ignored.',
    )
    parser.add_argument(
        '--max-workers',
        type=int,
        default=int(os.environ.get('MOBILE_PIPELINE_MAX_WORKERS', '3')),
        help='DEPRECATED: no longer used because parallel execution has been removed.',
    )
    parser.add_argument(
        '--keep-servers-running',
        action='store_true',
        help='Do not shut down MobSF or Beetle after the pipeline.',
    )
    parser.add_argument(
        '--no-cleanup',
        action='store_true',
        help='Do not kill stale MobSF/jadx Java processes before starting scans.',
    )
    parser.add_argument(
        '--checklist',
        type=Path,
        default=None,
        help='Path to the MASVS checklist Excel. If provided, a checklist-aligned final Excel report is generated.',
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging.',
    )
    parser.add_argument(
        '--no-api-key-verify',
        action='store_true',
        help='Skip the Google API key verifier stage. By default it runs after MobSF static and '
             'classifies AIza... keys as live/restricted/revoked.',
    )
    parser.add_argument(
        '--no-rnc-extract',
        action='store_true',
        help='Skip extraction of the react-native-config .env block from the IPA. By default '
             'the pipeline locates Frameworks/react_native_config.framework/react_native_config '
             'and writes react-native-config/react_native_config_env.txt (all hardcoded '
             'API/OAuth/payment secrets shipped in the .env).',
    )
    parser.add_argument(
        '--no-api-key-network',
        action='store_true',
        help='Pass --no-network to the API key verifier: extract the AIza... keys but do not '
             'send any request. Use when the engagement prohibits live probing.',
    )
    parser.add_argument(
        '--api-key-bundle-id',
        default=os.environ.get('API_KEY_VERIFY_BUNDLE_ID'),
        help='iOS bundle id used in the X-iOS-Bundle-Id header by the API key verifier. '
             'Default: iOS bundle id extracted from MobSF, else env API_KEY_VERIFY_BUNDLE_ID.',
    )
    parser.add_argument(
        '--api-key-package',
        default=os.environ.get('API_KEY_VERIFY_PACKAGE'),
        help='Android package used in the X-Android-Package header by the API key verifier.',
    )
    parser.add_argument(
        '--api-key-sha1',
        default=os.environ.get('API_KEY_VERIFY_SHA1'),
        help='Android signing cert SHA1 (no colons) for X-Android-Cert.',
    )
    args = parser.parse_args()

    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    )

    if args.fast:
        args.no_jadx = True
        logger.info('Fast mode enabled: skipping jadx decompilation; stages still run sequentially')

    app_path: Path = args.file
    if not app_path.exists():
        logger.error('App binary not found: %s', app_path)
        return 1
    if app_path.suffix.lower() not in SUPPORTED_EXTS:
        logger.error(
            'Unsupported file type: %s. Supported extensions: %s',
            app_path.suffix,
            ', '.join(sorted(SUPPORTED_EXTS)),
        )
        return 1

    is_ios = _is_ios(app_path)
    if is_ios:
        if args.dynamic:
            logger.warning('MobSF dynamic/Frida analysis is not supported for iOS IPAs; --dynamic will be ignored')
        if args.standalone_dynamic:
            logger.warning('Standalone dynamic analysis is Android-only; --standalone-dynamic will be ignored')
        if args.drozer:
            logger.warning('drozer analysis is Android-only; --drozer will be ignored')
        if not args.no_jadx:
            logger.info('iOS IPA detected; jadx decompilation is Android-only and will be skipped')
            args.no_jadx = True

    output_dir = args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    # Share a persistent manifest cache across drozer and the standalone analyzer.
    manifest_cache_dir = output_dir / 'manifest-cache'
    os.environ['DYNAMIC_MANIFEST_CACHE_DIR'] = str(manifest_cache_dir)
    manifest_cache_dir.mkdir(parents=True, exist_ok=True)

    if args.reports_only:
        return _run_reports_only(args)

    mobsf_reports_dir = output_dir / 'mobsf-reports'
    beetle_reports_dir = output_dir / 'beetle-reports'
    jadx_output_dir = output_dir / 'jadx-decompiled'
    mobsf_mastg_dir = output_dir / 'mobsf-mastg-mappings'
    mobsf_dynamic_mastg_dir = output_dir / 'mobsf-dynamic-mastg-mappings'
    beetle_mastg_dir = output_dir / 'beetle-mastg-mappings'
    standalone_dynamic_dir = output_dir / 'standalone-dynamic-reports'
    standalone_dynamic_mastg_dir = output_dir / 'standalone-dynamic-mastg-mappings'
    drozer_reports_dir = output_dir / 'drozer-reports'
    comparison_dir = output_dir / 'mobsf-beetle-comparisons'

    mobsf_report: Optional[Path] = None
    beetle_findings: Optional[Path] = None
    ios_evidence: Optional[Path] = None
    android_evidence: Optional[Path] = None
    api_key_evidence: Optional[Path] = None
    standalone_dynamic_report: Optional[Path] = None
    drozer_report: Optional[Path] = None

    try:
        if not args.no_cleanup:
            _cleanup_stale_processes()

        apk_md5 = _apk_md5(app_path)
        logger.debug('APK MD5: %s', apk_md5)

        shutdown_servers = not args.keep_servers_running
        # Keep MobSF alive between static and dynamic scans so it does not
        # have to be restarted.
        mobsf_shutdown_after_static = shutdown_servers and not args.dynamic

        # 1. MobSF static scan.
        mobsf_report = _run_mobsf_static(
            app_path,
            mobsf_reports_dir,
            apk_md5,
            args.rescan_mobsf,
            shutdown=mobsf_shutdown_after_static,
            timeout=args.mobsf_timeout,
        )

        # 2. iOS/Android static scanners (no long-running servers).
        if is_ios and args.run_ios_static:
            ios_evidence = _run_ios_static_scanner(
                app_path,
                output_dir / 'ios-static-reports',
                args.rescan_ios_static,
            )
        if not is_ios and args.run_android_static:
            extracted_for_static = args.android_extracted_dir
            if not extracted_for_static:
                # Extract once and share it with the static scanner so apktool
                # does not decode the same APK twice (A4 optimization).
                extracted_for_static = _ensure_shared_extraction(app_path, output_dir)
            android_evidence = _run_android_static_scanner(
                app_path,
                extracted_for_static,
                output_dir,
                args.rescan_android_static,
            )

        # 2b. Verify hardcoded Google API keys found by MobSF. Runs by default
        # (opt-out with --no-api-key-verify) because it is fast and materially
        # raises the fidelity of the hardcoded-secret findings.
        api_bundle_id = args.api_key_bundle_id
        api_package = args.api_key_package
        if mobsf_report and not (api_bundle_id or api_package):
            detected = _extract_bundle_id(mobsf_report)
            if detected:
                if is_ios:
                    api_bundle_id = detected
                else:
                    api_package = detected
                logger.info('API key verifier will use identifier: %s', detected)
        api_key_evidence = _run_api_key_verifier(
            mobsf_report,
            output_dir,
            bundle_id=api_bundle_id,
            package=api_package,
            sha1=args.api_key_sha1,
            no_network=args.no_api_key_network,
            skip=args.no_api_key_verify,
        )

        # 2c. Extract the plaintext react-native-config .env block from the IPA.
        # Many RN apps ship their whole .env (API/OAuth/payment secrets) inside
        # Frameworks/react_native_config.framework. Non-fatal if absent.
        if is_ios:
            rnc_txt = _run_react_native_config_extractor(
                app_path,
                output_dir,
                skip=args.no_rnc_extract,
            )
            if rnc_txt:
                logger.info('react-native-config .env extracted to %s', rnc_txt)

        # 3. Beetle scan (Android only). Server is shut down externally after
        # the report is fetched.
        if not is_ios:
            beetle_findings = _run_beetle(
                app_path,
                beetle_reports_dir,
                apk_md5,
                args.rescan_beetle,
                shutdown=shutdown_servers,
                timeout=args.beetle_timeout,
            )
            # Free the Docker/WSL VM RAM *before* the 8g-heap jadx run, even if
            # Docker was already running when the scan started (the scanner only
            # stops it when it started the daemon itself). Skip when the user
            # explicitly wants servers kept running.
            if shutdown_servers:
                _teardown_docker_after_beetle(
                    Path(os.environ.get('BEETLE_DIR', 'beetle')),
                    terminate_wsl=True,
                )
        else:
            logger.info('iOS IPA detected; skipping Beetle scan')

        # 4. jadx decompilation.  Only one jadx instance will ever run because
        # we are strictly sequential and we clean up stale jadx processes first.
        # If MobSF already decompiled the APK, reuse its output.
        if not args.no_jadx:
            _run_jadx(
                app_path,
                apk_md5,
                jadx_output_dir,
                args.rescan_jadx,
                args.memory,
                args.jadx_timeout,
                args.reuse_mobsf_jadx_only,
                threads=args.jadx_threads,
            )

        # 5. Static MASTG mappers (fast; run sequentially).
        if mobsf_report:
            _run_mobsf_static_mapper(mobsf_report, mobsf_mastg_dir, jadx_output_dir)
        else:
            logger.warning('No MobSF report available; skipping MobSF static -> MASTG mapping')

        if beetle_findings:
            _run_beetle_mapper(beetle_findings, beetle_mastg_dir, jadx_output_dir)
        else:
            logger.warning('No Beetle findings available; skipping Beetle -> MASTG mapping')

        # 6. MobSF dynamic analysis (server already running if static ran).
        dynamic_report = None
        if args.dynamic and not is_ios:
            dynamic_report = _run_mobsf_dynamic(
                app_path,
                mobsf_reports_dir,
                apk_md5,
                args.rescan_mobsf,
                shutdown=shutdown_servers,
                timeout=args.mobsf_dynamic_timeout,
                duration=args.dynamic_duration,
                activity_test=args.dynamic_activity_test,
                tls_test=args.dynamic_tls_test,
                frida=args.dynamic_frida,
                frida_hooks=args.dynamic_frida_hooks,
                frida_aux=args.dynamic_frida_aux,
                frida_action=args.dynamic_frida_action,
            )

        # 7. Standalone dynamic analysis (Android only).
        standalone_dynamic_report = None
        if args.standalone_dynamic and not is_ios:
            if args.standalone_dynamic_targeted:
                standalone_activity_test, standalone_duration = _derive_standalone_dynamic_config(
                    mobsf_report,
                    beetle_findings,
                    args.standalone_dynamic_activity_test,
                    args.standalone_dynamic_duration,
                )
            else:
                standalone_activity_test = args.standalone_dynamic_activity_test
                standalone_duration = args.standalone_dynamic_duration
            logger.info(
                'Standalone dynamic config: duration=%s, activity_test=%s',
                standalone_duration,
                standalone_activity_test,
            )
            standalone_dynamic_report = _run_standalone_dynamic(
                app_path,
                output_dir,
                args.rescan_standalone_dynamic,
                standalone_duration,
                standalone_activity_test,
                args.standalone_dynamic_monkey_events,
                args.standalone_dynamic_frida_server,
                args.standalone_dynamic_device,
                not args.standalone_dynamic_no_spawn,
                args.standalone_dynamic_ssl_bypass,
            )

        # 8. drozer (Android only).
        drozer_report = None
        if args.drozer and not is_ios:
            drozer_modules = [m.strip() for m in args.drozer_modules.split(',') if m.strip()] or None
            drozer_report = _run_drozer(
                app_path,
                output_dir,
                args.rescan_drozer,
                args.drozer_port,
                drozer_modules,
                args.drozer_agent_apk,
                args.drozer_agent_package,
                args.drozer_device,
                args.drozer_exe,
                args.drozer_module_timeout,
            )
        app_name = _extract_app_name(mobsf_report) if mobsf_report else app_path.stem

        # Build a unified dynamic view for both the comparison and checklist reports.
        merged_dynamic_report = _merge_dynamic_reports(
            dynamic_report,
            standalone_dynamic_report,
            drozer_report,
            output_dir / 'dynamic-reports-merged',
        )

        if merged_dynamic_report:
            _run_mobsf_dynamic_mapper(merged_dynamic_report, mobsf_dynamic_mastg_dir)
        else:
            logger.warning('No dynamic report available; skipping dynamic -> MASTG mapping')

        # MobSF vs Beetle comparison
        comparison_json: Optional[Path] = None
        if not args.no_comparison and mobsf_report and beetle_findings:
            cmp_cmd = [
                sys.executable,
                str(TOOLS_DIR / 'compare_mobsf_beetle.py'),
                '-m', str(mobsf_report),
                '-b', str(beetle_findings),
                '-o', str(comparison_dir),
            ]
            if merged_dynamic_report:
                cmp_cmd.extend(['-d', str(merged_dynamic_report)])
            if args.export_reports:
                cmp_cmd.append('--json-out')
            _run_stage('MobSF vs Beetle comparison', cmp_cmd, timeout=300)
            json_candidates = sorted(comparison_dir.glob('*_mobsf_vs_beetle.json'))
            if json_candidates:
                comparison_json = json_candidates[0]
        elif not args.no_comparison:
            logger.warning('Skipping comparison because MobSF or Beetle results are missing')

        # Export Excel/PDF/CSV from comparison JSON
        if args.export_reports and comparison_json:
            _run_stage(
                'Export comparison reports',
                [
                    sys.executable,
                    str(TOOLS_DIR / 'generate_findings_reports.py'),
                    str(comparison_json),
                    '-o', str(comparison_dir),
                    '--prefix', args.reports_prefix,
                    '--target', app_name,
                ],
                timeout=300,
            )

        # Generate the MASVS checklist-aligned final Excel report
        if args.checklist and mobsf_report and beetle_findings:
            checklist_cmd = [
                sys.executable,
                str(TOOLS_DIR / 'generate_checklist_report.py'),
                '-c', str(args.checklist),
                '-m', str(mobsf_report),
                '-b', str(beetle_findings),
                '-j', str(jadx_output_dir),
                '-t', app_name,
                '-o', str(output_dir / 'checklist-reports'),
            ]
            if merged_dynamic_report:
                checklist_cmd.extend(['-d', str(merged_dynamic_report)])
            if ios_evidence:
                checklist_cmd.extend(['--secrets-evidence', str(ios_evidence)])
            if android_evidence:
                checklist_cmd.extend(['--secrets-evidence', str(android_evidence)])
            if api_key_evidence:
                checklist_cmd.extend(['--secrets-evidence', str(api_key_evidence)])
                checklist_cmd.extend(['--custom-findings', str(api_key_evidence)])
            _run_stage('Generate checklist-aligned Excel report', checklist_cmd, timeout=300)

    except Exception:
        logger.exception('Pipeline failed')
        return 1

    print('\nMobile Assessment Pipeline Complete')
    print('====================================')
    print(f'Target: {app_path}')
    print(f'Output directory: {output_dir.resolve()}')
    print('Artifacts:')
    print(f'  MobSF reports:             {mobsf_reports_dir}')
    print(f'  MobSF static -> MASTG:     {mobsf_mastg_dir}')
    if args.dynamic:
        print(f'  MobSF dynamic report:      {dynamic_report}')
    if args.standalone_dynamic:
        print(f'  Standalone dynamic report: {standalone_dynamic_report}')
    if args.drozer:
        print(f'  drozer report:             {drozer_report}')
    if merged_dynamic_report:
        print(f'  Merged dynamic report:     {merged_dynamic_report}')
        print(f'  Dynamic -> MASTG:          {mobsf_dynamic_mastg_dir}')
    print(f'  Beetle reports:            {beetle_reports_dir}')
    print(f'  Beetle -> MASTG:           {beetle_mastg_dir}')
    print(f'  jadx sources:              {jadx_output_dir}')
    if is_ios and ios_evidence:
        print(f'  iOS static scanner report: {ios_evidence.parent}')
        print(f'  iOS secret evidence:       {ios_evidence}')
    if not is_ios and android_evidence:
        print(f'  Android static scanner report: {android_evidence.parent}')
        print(f'  Android secret evidence:   {android_evidence}')
    print(f'  Comparison report:         {comparison_dir}')
    if args.export_reports:
        print(f'  Excel/PDF/CSV:             {comparison_dir / args.reports_prefix}.*')
    if args.checklist:
        print(f'  Checklist-aligned Excel:   {output_dir / "checklist-reports"}')

    _write_run_summary(output_dir, {
        'mode': 'full',
        'status': 'complete',
        'target': app_path,
        'is_ios': bool(is_ios),
        'output_dir': output_dir,
        'artifacts': {
            'mobsf_reports': mobsf_reports_dir,
            'mobsf_mastg': mobsf_mastg_dir,
            'mobsf_dynamic_report': dynamic_report if args.dynamic else None,
            'standalone_dynamic_report': standalone_dynamic_report if args.standalone_dynamic else None,
            'drozer_report': drozer_report if args.drozer else None,
            'merged_dynamic_report': merged_dynamic_report,
            'dynamic_mastg': mobsf_dynamic_mastg_dir if merged_dynamic_report else None,
            'beetle_reports': beetle_reports_dir,
            'beetle_mastg': beetle_mastg_dir,
            'jadx_sources': jadx_output_dir,
            'ios_static_evidence': ios_evidence if (is_ios and ios_evidence) else None,
            'android_static_evidence': android_evidence if (not is_ios and android_evidence) else None,
            'comparison_report': comparison_dir,
            'checklist_excel': (output_dir / 'checklist-reports') if args.checklist else None,
        },
    })
    return 0


if __name__ == '__main__':
    sys.exit(main())