#!/usr/bin/env python3
"""Jadx APK decompilation helper.

Decompiles an Android APK to Java sources and XML resources using the local
jadx CLI executable (bundled with jadx-gui on Windows). The output is a
structured directory that can be used alongside a MobSF report to trace
findings back to real code locations.
"""
from __future__ import annotations

import argparse
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

DEFAULT_JADX_EXE = Path(os.environ.get('JADX_EXE', 'jadx/bin/jadx.bat'))
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent.parent.parent / 'tmp' / 'jadx-decompiled'

logger = logging.getLogger('jadx_decompile')


def _find_jadx(jadx_arg: Optional[Path]) -> Path:
    """Resolve the jadx executable from CLI arg, environment, or default.

    Falls back to the default CLI path if the environment variable points to
    a non-existent file or to the GUI-only executable.
    """
    if jadx_arg:
        return jadx_arg
    env_path = os.environ.get('JADX_EXE')
    if env_path:
        env = Path(env_path)
        if env.exists() and not str(env).lower().endswith(('jadx-gui.exe', 'jadx-gui')):
            return env
        logger.warning('JADX_EXE points to an unusable path (%s); using default CLI instead', env_path)
    return DEFAULT_JADX_EXE


def _run_jadx(
    jadx_exe: Path,
    apk_path: Path,
    output_dir: Path,
    threads: int,
    no_res: bool,
    no_src: bool,
    export_gradle: bool,
    memory: Optional[str],
    jvm_args: Optional[list[str]],
) -> None:
    """Execute jadx to decompile the APK."""
    if output_dir.exists():
        logger.warning('Output directory already exists, deleting: %s', output_dir)
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        str(jadx_exe),
        '-d', str(output_dir),
        '-j', str(threads),
    ]
    if no_res:
        cmd.append('-r')
    if no_src:
        cmd.append('-s')
    if export_gradle:
        cmd.append('-e')
    cmd.append(str(apk_path))

    env = os.environ.copy()
    jvm_options: list[str] = []
    if memory:
        jvm_options.append(f'-Xmx{memory}')
        jvm_options.append(f'-Xms{memory}')
    if jvm_args:
        jvm_options.extend(jvm_args)
    if jvm_options:
        # jadx reads JVM options via _JAVA_OPTIONS.
        existing = env.get('_JAVA_OPTIONS', '')
        env['_JAVA_OPTIONS'] = ' '.join(jvm_options) + (' ' + existing if existing else '')
        logger.info('JVM options: %s', env['_JAVA_OPTIONS'])

    # Windows batch files (.bat/.cmd) cannot be executed directly by CreateProcess,
    # so run them through the shell with proper quoting.
    is_batch = str(jadx_exe).lower().endswith(('.bat', '.cmd'))
    if is_batch:
        cmd_str = subprocess.list2cmdline(cmd)
        logger.info('Running via shell: %s', cmd_str)
    else:
        cmd_str = cmd
        logger.info('Running: %s', ' '.join(cmd))

    proc = subprocess.run(
        cmd_str,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding='utf-8',
        errors='replace',
        env=env,
        shell=is_batch,
    )
    if proc.returncode != 0:
        logger.warning('jadx exited with code %s (common when some classes cannot be decompiled)', proc.returncode)
        # jadx often returns 1 while still emitting a usable partial output.
        # Guard the iterdir() probe: jadx may fail before creating the dir at all.
        has_output = output_dir.exists() and any(output_dir.iterdir())
        if not has_output:
            # Surface the tail of jadx output so the real cause is visible, not
            # buried in 47k lines of package logs.
            tail = '\n'.join((proc.stdout or '').splitlines()[-25:])
            logger.error('jadx produced no output (exit %s). Last output:\n%s',
                         proc.returncode, tail)
            raise RuntimeError(f'jadx decompilation failed with exit code {proc.returncode} and no output')
        logger.warning('jadx wrote partial output despite exit %s; continuing with usable sources',
                       proc.returncode)
    logger.info('jadx completed (return code: %s)', proc.returncode)


def _summarize_output(output_dir: Path) -> dict[str, int]:
    """Return a simple summary of the decompiled output."""
    stats: dict[str, int] = {
        'java_files': 0,
        'xml_files': 0,
        'other_files': 0,
    }
    for root, _dirs, files in os.walk(output_dir):
        for f in files:
            path = Path(root) / f
            if path.suffix == '.java':
                stats['java_files'] += 1
            elif path.suffix == '.xml':
                stats['xml_files'] += 1
            else:
                stats['other_files'] += 1
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Decompile an Android APK with jadx into Java sources and resources.',
    )
    parser.add_argument(
        '-f', '--file',
        required=True,
        type=Path,
        help='Path to the APK file to decompile.',
    )
    parser.add_argument(
        '-o', '--output-dir',
        type=Path,
        default=Path(os.environ.get('JADX_OUTPUT_DIR', DEFAULT_OUTPUT_DIR)),
        help=f'Output directory for decompiled sources. Default: {DEFAULT_OUTPUT_DIR}',
    )
    parser.add_argument(
        '-j', '--jadx-exe',
        type=Path,
        default=_find_jadx(None),
        help=f'Path to the jadx executable. Default: {DEFAULT_JADX_EXE}',
    )
    parser.add_argument(
        '-t', '--threads',
        type=int,
        default=int(os.environ.get('JADX_THREADS', '4')),
        help='Number of decompilation threads. Default: 4',
    )
    parser.add_argument(
        '-m', '--memory',
        type=str,
        default=os.environ.get('JADX_MEMORY'),
        help='Maximum JVM heap size for jadx, e.g. 8g, 12g. Sets -Xmx/-Xms via _JAVA_OPTIONS.',
    )
    parser.add_argument(
        '--jvm-arg',
        action='append',
        default=[],
        help='Additional JVM option passed to jadx (can be used multiple times).',
    )
    parser.add_argument(
        '--no-res',
        action='store_true',
        help='Skip decoding resources.',
    )
    parser.add_argument(
        '--no-src',
        action='store_true',
        help='Skip decompiling source code (resources only).',
    )
    parser.add_argument(
        '--export-gradle',
        action='store_true',
        help='Save as a Gradle project.',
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

    apk_path: Path = args.file
    if not apk_path.exists():
        logger.error('APK not found: %s', apk_path)
        return 1
    if apk_path.suffix.lower() != '.apk':
        logger.error('Input must be an .apk file, got: %s', apk_path.suffix)
        return 1

    jadx_exe = _find_jadx(args.jadx_exe)
    if not jadx_exe.exists():
        logger.error('jadx executable not found: %s', jadx_exe)
        return 1

    _run_jadx(
        jadx_exe,
        apk_path,
        args.output_dir,
        args.threads,
        args.no_res,
        args.no_src,
        args.export_gradle,
        args.memory,
        args.jvm_arg,
    )

    stats = _summarize_output(args.output_dir)
    print('\nJadx Decompilation Summary')
    print('==========================')
    print(f'APK:          {apk_path}')
    print(f'Output:       {args.output_dir.resolve()}')
    print(f'Java files:   {stats["java_files"]}')
    print(f'XML files:    {stats["xml_files"]}')
    print(f'Other files:  {stats["other_files"]}')

    return 0


if __name__ == '__main__':
    sys.exit(main())
