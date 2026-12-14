#!/usr/bin/env python3
"""Build the compiled Frida agent using the frida.Compiler Python API.

For Frida 17+ the Python API does not preload the Java bridge. We inject the
Frida CLI's bundled bridge (`frida_tools/bridges/java.js`) into the agent and
alias it as the global ``Java`` object, so the resulting script behaves like
one loaded with ``frida -l script.js``.

Usage:
    python build_agent.py

Output:
    _agent.js
"""
from __future__ import annotations

import sys
from pathlib import Path

try:
    import frida
    import frida_tools
except ImportError as exc:
    print(
        'ERROR: The frida and frida-tools Python packages are required to build the agent.\n'
        'Install them with: python -m pip install frida frida-tools',
        file=sys.stderr,
    )
    raise SystemExit(1) from exc

AGENT_DIR = Path(__file__).resolve().parent
ENTRYPOINT = AGENT_DIR / (sys.argv[1] if len(sys.argv) > 1 else 'agent.ts')
BRIDGE_PATH = AGENT_DIR / 'bridge.js'
OUTPUT = AGENT_DIR / '_agent.js'

if not ENTRYPOINT.exists():
    print(f'ERROR: Agent source not found: {ENTRYPOINT}', file=sys.stderr)
    raise SystemExit(1)

# Inject the CLI-bundled Java bridge as a plain JS file that the TypeScript
# agent imports. If frida-tools is not available, leave a stub so the agent
# can still compile and fall back to native hooks at runtime.
bridge_source_path = Path(frida_tools.__file__).resolve().parent / 'bridges' / 'java.js'
if bridge_source_path.exists():
    bridge_source = bridge_source_path.read_text(encoding='utf-8')
    # The bridge file evaluates to an object named `bridge`. Expose it as the
    # global `Java` object expected by Frida scripts.
    BRIDGE_PATH.write_text(bridge_source + '\nglobalThis.Java = bridge;\n', encoding='utf-8')
    print(f'Injected Java bridge ({len(bridge_source):,} chars) from {bridge_source_path}')
else:
    BRIDGE_PATH.write_text(
        '// Java bridge not found in frida-tools; Java.available will be false.\n'
        'globalThis.Java = undefined;\n',
        encoding='utf-8',
    )
    print('WARNING: Java bridge not found in frida-tools; agent will fall back to native hooks.')

print(f'Building agent from {ENTRYPOINT.name} ...')
compiler = frida.Compiler()
source = compiler.build(str(ENTRYPOINT))
OUTPUT.write_text(source, encoding='utf-8')
print(f'Wrote compiled agent ({len(source):,} chars) to {OUTPUT}')
