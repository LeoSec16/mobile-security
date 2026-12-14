#!/usr/bin/env python3
"""
extract_react_native_config.py

Extract the plaintext `react-native-config` .env block from an iOS
`react_native_config.framework` Mach-O binary (or any binary that embeds one)
and write it as readable KEY=value text.

Why this works
--------------
React Native Config compiles the `.env` file into a C array of NUL-separated
`KEY` / `value` strings inside the framework binary. The strings are plain
ASCII, but the file itself is a Mach-O binary, so a text editor shows garbage.
This tool scans the printable-ASCII runs, finds the config block, and rebuilds
`KEY=value` pairs in the original order.

Usage
-----
  # default: also parses into KEY=value (auto-detects the env block)
  python extract_react_native_config.py <binary> -o env_readable.txt

  # also dump every printable string (fallback / manual inspection)
  python extract_react_native_config.py <binary> --strings strings.txt

  # a specific framework path from an extracted IPA
  python extract_react_native_config.py \
     "C:\\...\\Payload\\SampleApp.app\\Frameworks\\react_native_config.framework\\react_native_config" \
     -o react_native_config_env.txt

Notes
-----
* Values are separated from keys by a single control byte (usually 0x00).
* A token is treated as a KEY when it is UPPER_SNAKE_CASE and is not a pure
  hex string (hex strings like B0C52587FAAA54E6 are VALUES).
* Empty env values (KEY with no value) are preserved as `KEY=`.
"""

import argparse
import re
import sys
from pathlib import Path

# Mach-O magics
MACHO_MAGICS = {
    b"\xcf\xfa\xed\xfe": "Mach-O 64-bit (LE)",
    b"\xce\xfa\xed\xfe": "Mach-O 32-bit (LE)",
    b"\xfe\xed\xfa\xcf": "Mach-O 64-bit (BE)",
    b"\xfe\xed\xfa\xce": "Mach-O 32-bit (BE)",
    b"\xca\xfe\xba\xbe": "Mach-O universal/fat",
    b"\xbe\xba\xfe\xca": "Mach-O universal/fat (BE)",
}

KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
HEX_RE = re.compile(r"^[0-9A-F]+$")

# Keys that do not contain an underscore but are legitimate env keys
SINGLE_WORD_KEYS = {
    "MERCHANT", "ENV", "CLIENT_ID", "CLIENT_SECRET", "APP_NAME", "ORG_ID",
    "COOKIE_NAME", "PAYMENT_COMMAND", "MIGS_URL", "MIGS_RETURN_URL",
}

# Common first key that anchors the env block (helps locate it precisely)
START_ANCHORS = [b"APPDYNAMICS_APP_KEY", b"GEOLOCATION_API_KEY", b"CLIENT_ID"]


def is_macho(data: bytes) -> str | None:
    for magic, name in MACHO_MAGICS.items():
        if data[: len(magic)] == magic:
            return name
    return None


def is_key(token: str) -> bool:
    if not KEY_RE.match(token):
        return False
    if HEX_RE.match(token):          # pure hex => value, not key
        return False
    if "_" in token:
        return True
    return token in SINGLE_WORD_KEYS


def find_env_block(data: bytes) -> bytes | None:
    """Return the raw byte region that holds the .env block, or None."""
    start = -1
    for anchor in START_ANCHORS:
        i = data.find(anchor)
        if i != -1:
            start = i
            break
    if start == -1:
        return None
    # The block runs until the Swift/metadata region; cut at a known sentinel
    # (react-native-config stops before ObjC type-encoding strings like 'v8@?0').
    end = len(data)
    for sentinel in (b"v8@?0", b"@?0@", b"T@\"NSString\""):
        j = data.find(sentinel, start)
        if j != -1:
            end = min(end, j)
    return data[start:end]


def parse_pairs(block: bytes) -> list[tuple[str, str]]:
    # Render: keep printable ASCII, map every control byte to a separator
    rendered = "".join(
        chr(b) if 32 <= b < 127 else "\u00b7" for b in block
    )
    tokens = [t for t in rendered.split("\u00b7") if t != ""]
    pairs: list[tuple[str, str]] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if is_key(tok):
            val = ""
            if i + 1 < len(tokens) and not is_key(tokens[i + 1]):
                val = tokens[i + 1]
                i += 1
            pairs.append((tok, val))
        i += 1
    return pairs


def dump_strings(data: bytes, min_len: int = 4) -> list[str]:
    return [m.decode("ascii", "replace")
            for m in re.findall(rb"[\x20-\x7E]{%d,}" % min_len, data)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("binary", help="Path to react_native_config Mach-O binary.")
    ap.add_argument("-o", "--output", help="Write KEY=value text here.")
    ap.add_argument("--strings", help="Also write all printable strings here.")
    ap.add_argument("--min-len", type=int, default=4, help="Min string length for --strings.")
    args = ap.parse_args()

    path = Path(args.binary)
    if not path.is_file():
        print(f"[!] Not a file: {path}", file=sys.stderr)
        return 2
    data = path.read_bytes()

    kind = is_macho(data)
    print(f"[*] {path}")
    print(f"    size : {len(data):,} bytes")
    print(f"    type : {kind or 'not Mach-O (continuing anyway)'}")

    block = find_env_block(data)
    if block is None:
        print("[!] Could not locate an env block (no known anchor found).")
        if args.strings:
            lines = dump_strings(data, args.min_len)
            Path(args.strings).write_text("\n".join(lines), encoding="utf-8")
            print(f"    wrote {len(lines)} strings -> {args.strings}")
        return 1

    pairs = parse_pairs(block)
    print(f"[*] Recovered {len(pairs)} env entries from the embedded block")

    out_lines = [
        f"# Extracted .env block from {path.name}",
        "# (react-native-config compiles .env into the framework binary)",
        "",
    ]
    out_lines += [f"{k}={v}" for k, v in pairs]
    text = "\n".join(out_lines)

    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"[*] KEY=value text -> {args.output}")
    else:
        print()
        print(text)

    if args.strings:
        lines = dump_strings(data, args.min_len)
        Path(args.strings).write_text("\n".join(lines), encoding="utf-8")
        print(f"[*] {len(lines)} printable strings -> {args.strings}")

    # Console summary of sensitive-looking keys (values masked)
    sensitive = re.compile(r"SECRET|PASSWORD|ACCESS_CODE|CLIENT_ID|API_KEY|TOKEN|"
                           r"MERCHANT|SECRET_KEY|CBC_KEY|AUTH", re.I)
    hits = [(k, v) for k, v in pairs if sensitive.search(k) and v]
    if hits:
        print("\n[!] Sensitive keys present:")
        for k, v in hits:
            masked = v[:4] + "*" * max(0, len(v) - 8) + v[-4:] if len(v) > 10 else v
            print(f"    {k} = {masked}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
