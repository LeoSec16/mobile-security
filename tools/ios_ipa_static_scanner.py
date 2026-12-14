#!/usr/bin/env python3
r"""
iOS IPA Static Analyzer -- Windows / Python only
------------------------------------------------
Performs static security checks on an .ipa archive from a Windows host.
No jailbroken device, Frida runtime, or macOS toolchain is required.

Usage:
    python ios_ipa_static_scanner.py "C:\path\to\App.ipa" [--out report.md]
"""

import argparse
import json
import os
import pathlib
import plistlib
import re
import shutil
import sqlite3
import struct
import subprocess
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fnmatch import fnmatch

# Ensure UTF-8 stdout on Windows so reports with non-ASCII characters can be printed.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Mach-O constants
MH_MAGIC_64 = 0xFEEDFACF
MH_MAGIC = 0xFEEDFACE
LC_SEGMENT_64 = 0x19
LC_SYMTAB = 0x02
LC_LOAD_DYLIB = 0x0C
LC_LOAD_WEAK_DYLIB = 0x18
LC_CODE_SIGNATURE = 0x1D
MH_PIE = 0x200000

# Static signatures used for detection
SUSPICIOUS_STORAGE = [
    "NSUserDefaults", "NSKeyedArchiver", "NSKeyedUnarchiver",
    "unarchiveObjectWithData", "writeToFile:atomically", "plist",
    "kSecClassGenericPassword", "kSecAttrAccount", "kSecValueData",
    "UIPasteboard", "generalPasteboard", "setString:"
]

INSECURE_CRYPTO = [
    "DES", "3DES", "RC4", "MD5", "SHA1", "ECB", "NoPadding",
    "kCCAlgorithmDES", "kCCOptionECBMode", "CC_MD5", "CC_SHA1",
    "CommonCrypto", "CryptoKit.Insecure"
]

# Secret patterns used for static scans.
# Each tuple is (label, compiled_regex, require_context).
# require_context=True means the match is only reported when found inside a
# human-readable file or a framework config; this dramatically reduces false
# positives from random binary strings.
SECRETS_PATTERNS = [
    # label, regex, require_context
    # require_context=True means the surrounding text must contain one of the
    # keywords listed in SECRET_CONTEXT_KEYWORDS for that label. This avoids
    # false positives from random binary/data strings.
    ("Google API Key", re.compile(r"AIza[0-9A-Za-z_-]{35}"), False),
    ("Firebase Cloud Messaging Token", re.compile(r"AAAA[A-Za-z0-9_-]{7}:[A-Za-z0-9_-]{140}"), False),
    ("Google OAuth Client ID", re.compile(r"[0-9]+-[a-z0-9]+\.apps\.googleusercontent\.com"), False),
    ("AdMob App ID", re.compile(r"ca-app-pub-[0-9]+/[0-9]+"), False),
    ("AWS Access Key ID", re.compile(r"AKIA[0-9A-Z]{16}"), False),
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA |DSA |EC |OPENSSH )?PRIVATE KEY-----"), False),
    ("Generic API Key Assignment", re.compile(r"(?i)(api[_-]?key|apikey|auth[_-]?token|access[_-]?token|client[_-]?secret)\s*[:=]\s*['\"](?!access_token|refresh_token|token_type|expires_in|client_id|client_secret|api_key|auth_token)([^\"\'\s]{8,})['\"]"), False),
]

SECRET_CONTEXT_KEYWORDS: dict[str, list[str]] = {}

INSECURE_NETWORK = [
    "NSAllowsArbitraryLoads", "allowsInvalidCertificates",
    "AFSSLPinningModeNone", "validatesDomainName",
    "NSURLAuthenticationChallenge", "canAuthenticateAgainstProtectionSpace",
    "SSLPinning", "TrustKit", "AFNetwork", "Alamofire"
]

JAILBREAK_RE = re.compile(
    r"/Applications/Cydia\.app|/usr/sbin/sshd|/bin/bash|/etc/apt|"
    r"MobileSubstrate|SubstrateLoader|cycript|frida|CydiaSubstrate|"
    r"TrollStore|checkra1n|unc0ver|Dopamine|Palera1n|Liberty|Shadow|"
    r"HideJB|A-Bypass|xcon|tsProtector", re.IGNORECASE
)

DEBUG_RE = re.compile(
    r"NSLog|os_log|printf\(|print\(|#if DEBUG|_DEBUG|DEBUG=1|"
    r"BuildConfig|verbose|developer|backdoor|test123|admin123", re.IGNORECASE
)


def _terms_re(terms, case_insensitive=False):
    """Build a single compiled regex that matches any of the given terms."""
    if not terms:
        return None
    flags = re.IGNORECASE if case_insensitive else 0
    return re.compile('|'.join(re.escape(t) for t in terms), flags)


# Pre-compiled category regexes for fast scanning of extracted strings.
_RE_SUSPICIOUS_STORAGE = _terms_re(SUSPICIOUS_STORAGE)
_RE_INSECURE_CRYPTO = _terms_re(INSECURE_CRYPTO, case_insensitive=True)
_RE_INSECURE_NETWORK = _terms_re(INSECURE_NETWORK)
_RE_FILE_PROTECTION = _terms_re([
    "NSFileProtection", "NSURLFileProtectionKey",
    "NSFileProtectionComplete", "NSFileProtectionCompleteUnlessOpen",
    "NSFileProtectionCompleteUntilFirstUserAuthentication", "NSFileProtectionNone"
])
_RE_WEBVIEW = _terms_re([
    "WKWebView", "UIWebView", "setJavaScriptEnabled",
    "addScriptMessageHandler", "WKScriptMessageHandler",
    "allowsInlineMediaPlayback", "allowFileAccessFromFileURLs",
    "WKURLSchemeHandler"
])
_RE_AUTH = _terms_re([
    "LAContext", "LAPolicy", "biometry", "SecureEnclave",
    "evaluatePolicy", "kSecAccessControlBiometry",
    "kSecAccessControlUserPresence", "LocalAuthentication"
])
_RE_ANTI_DEBUG = _terms_re([
    "PT_DENY_ATTACH", "ptrace", "P_TRACED", "isatty",
    "MACH_EXCEPTION", "debugserver", "lldb"
])
_RE_INTEGRITY = _terms_re([
    "SecCode", "CodeResources", "CMSDecoder", "SecCodeCheckValidity",
    "getSignatures", "checksum", "hash"
])
_RE_SCREEN_LOCK = _terms_re([
    "canEvaluatePolicy", "LAPolicyDeviceOwnerAuthentication",
    "LAPolicyDeviceOwnerAuthenticationWithBiometrics", "setCredential",
    "LAPolicyDeviceOwnerAuthenticationWithBiometricsOrWatch"
])
_RE_MEM_UNSAFE = _terms_re([
    "strcpy", "strcat", "sprintf", "gets", "memcpy", "scanf",
    "malloc", "free", "UnsafePointer", "unsafeBitCast"
])
_RE_UI_ACTIVITY = _terms_re([
    "UIActivityViewController", "UIActivityItemProvider",
    "UIActivityItemSource", "setActivityItems"
])
_RE_PERMISSION_APIS = _terms_re([
    "requestAccess", "requestWhenInUseAuthorization",
    "requestAlwaysAuthorization", "AVCaptureDevice", "CNContactStore",
    "CLLocationManager", "requestAuthorization"
])
_RE_TRACKING_DOMAINS = _terms_re([
    "facebook.com", "google-analytics.com", "googletagmanager.com",
    "doubleclick.net", "adjust.com", "appsflyer.com", "mixpanel.com",
    "segment.io", "branch.io", "crashlytics.com", "firebase.google.com"
])
_RE_INTERESTING_FILES = _terms_re([
    "provision", "entitlements", ".plist", ".sqlite", ".db", "secret", "key", "config", "settings", "google", "firebase"
])


def log(msg):
    print(msg)


_ASCII_STR_PATTERNS = {}


def _ascii_str_pattern(min_len):
    """Return a cached compiled bytes pattern for printable ASCII runs."""
    pat = _ASCII_STR_PATTERNS.get(min_len)
    if pat is None:
        pat = re.compile(rb"[\x20-\x7E]{%d,}" % min_len)
        _ASCII_STR_PATTERNS[min_len] = pat
    return pat


def extract_strings(data: bytes, min_len=4):
    """Yield (encoding, offset, string) for printable ASCII / UTF-8 strings."""
    ascii_pat = _ascii_str_pattern(min_len)
    for m in ascii_pat.finditer(data):
        yield "ascii", m.start(), m.group().decode("ascii", errors="ignore")


def macho_info(path: pathlib.Path):
    """Parse a Mach-O file and return flags, dylibs, segments, symbols."""
    result = {
        "magic": 0,
        "is_64": False,
        "flags": 0,
        "filetype": 0,
        "dylibs": [],
        "segments": [],
        "symbols": [],
        "pie": False,
        "error": None,
    }
    try:
        raw = path.read_bytes()
    except Exception as e:
        result["error"] = str(e)
        return result

    if len(raw) < 4:
        result["error"] = "file too small"
        return result

    magic = struct.unpack("<I", raw[:4])[0]
    if magic == MH_MAGIC_64:
        fmt = "<IIIIIIII"
        is_64 = True
        hdrlen = 32
    elif magic == MH_MAGIC:
        fmt = "<IIIIIII"
        is_64 = False
        hdrlen = 28
    else:
        # Could be a universal binary or a framework binary; try fat magic
        if raw[:4] in (b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe", b"\xce\xfa\xed\xfe"):
            result["error"] = "fat/universal binary or wrong endian -- skipping Mach-O deep parse"
        else:
            result["error"] = f"not a Mach-O file (magic {magic:#x})"
        return result

    try:
        header = struct.unpack(fmt, raw[:hdrlen])
    except struct.error as e:
        result["error"] = f"unpack header: {e}"
        return result

    # header layout: magic, cputype, cpusubtype, filetype, ncmds, sizeofcmds, flags[, reserved]
    result["magic"] = magic
    result["is_64"] = is_64
    result["filetype"] = header[3]
    ncmds = header[4]
    result["flags"] = header[6]
    result["pie"] = bool(result["flags"] & MH_PIE)

    off = hdrlen
    symtab = None
    for _ in range(ncmds):
        if off + 8 > len(raw):
            break
        cmd, cmdsize = struct.unpack("<II", raw[off:off + 8])
        if cmd == LC_LOAD_DYLIB or cmd == LC_LOAD_WEAK_DYLIB:
            if off + 24 <= len(raw):
                _, _, str_offset, _, _, _ = struct.unpack("<IIIIII", raw[off:off + 24])
                start = off + str_offset
                end = raw.find(b"\x00", start, off + cmdsize)
                if end == -1:
                    end = off + cmdsize
                name = raw[start:end].decode("utf-8", errors="ignore")
                result["dylibs"].append(name)
        elif cmd == LC_SEGMENT_64:
            if off + 72 <= len(raw):
                segname = raw[off + 8:off + 24].split(b"\x00")[0].decode("utf-8", errors="ignore")
                vmaddr, vmsize, fileoff, filesize = struct.unpack("<QQQQ", raw[off + 24:off + 56])
                result["segments"].append({"name": segname, "vmsize": vmsize, "filesize": filesize})
        elif cmd == LC_SYMTAB:
            if off + 24 <= len(raw):
                symoff, nsyms, stroff, strsize = struct.unpack("<IIII", raw[off + 8:off + 24])
                symtab = (symoff, nsyms, stroff, strsize)
        off += cmdsize
        if cmdsize == 0:
            break

    if symtab:
        symoff, nsyms, stroff, strsize = symtab
        if stroff and strsize and stroff + strsize <= len(raw):
            strtab = raw[stroff:stroff + strsize]
            for s in strtab.split(b"\x00"):
                if s:
                    result["symbols"].append(s.decode("utf-8", errors="ignore"))
    return result


def mobileprovision_to_plist(mobileprovision_path: pathlib.Path):
    """Extract entitlements XML plist from embedded.mobileprovision using openssl or regex fallback."""
    data = mobileprovision_path.read_bytes()
    # 1. try openssl (often available on Windows via WSL or Git Bash)
    try:
        proc = subprocess.run(
            ["openssl", "smime", "-in", str(mobileprovision_path), "-inform", "der",
             "-verify", "-noverify", "-out", "-"],
            capture_output=True, timeout=30,
        )
        if proc.returncode == 0 and b"<?xml" in proc.stdout:
            return proc.stdout
    except Exception:
        pass
    # 2. regex fallback: an XML plist exists inside the CMS blob
    m = re.search(rb"<\?xml version=\"1\.0\".*?<plist version=\"1\.0\">.*?</plist>", data, re.DOTALL)
    if m:
        return m.group(0)
    return None


def load_plist_bytes(data: bytes):
    try:
        return plistlib.loads(data)
    except Exception:
        return None


def is_sqlite(path: pathlib.Path):
    try:
        with path.open("rb") as f:
            hdr = f.read(16)
            return hdr.startswith(b"SQLite format 3")
    except Exception:
        return False


def scan_sqlite(path: pathlib.Path, patterns):
    hits = []
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='tables'")
        tables = [r[0] for r in cursor.fetchall()]
        for table in tables:
            try:
                cursor.execute(f"SELECT * FROM [{table}]")
                for row in cursor.fetchall():
                    row_text = " ".join(str(v) for v in row)
                    for pat_name, pat, _ in patterns:
                        for m in pat.finditer(row_text):
                            hits.append((str(path.relative_to(path.parent.parent)), table, pat_name, m.group()))
            except Exception:
                continue
        conn.close()
    except Exception:
        pass
    return hits


def scan_for_secrets(app_dir, all_file_paths, all_strings_by_file, binary_strings):
    """Scan all files and binary strings for hardcoded secrets with context.

    Returns a list of dicts:
        {
            'pattern': label,
            'file': relative file path or '<binary strings>',
            'line': line number or None,
            'match': the actual secret value,
            'snippet': surrounding context,
            'confidence': 'high' | 'medium' | 'low',
        }
    """
    findings = []
    seen = set()

    # Patterns that need human-readable context (skip binary-only hits and
    # require context even in text files to avoid base64/image data false positives).
    context_required = {label for label, _, req in SECRETS_PATTERNS if req}

    def _has_context(label: str, text: str) -> bool:
        lowered = text.lower()
        return any(kw.lower() in lowered for kw in SECRET_CONTEXT_KEYWORDS.get(label, []))

    # 1. Text-based files (plists, json, xml, config, swift, etc.)
    text_exts = {".plist", ".json", ".xml", ".strings", ".txt", ".config",
                 ".swift", ".m", ".h", ".mm", ".storyboard", ".xib", ".entitlements",
                 ".pbxproj", ".mobileprovision", ".xcconfig"}
    for f in all_file_paths:
        if not f.is_file():
            continue
        ext = f.suffix.lower()
        is_text = ext in text_exts or f.stat().st_size < 2 * 1024 * 1024
        if not is_text:
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        rel = str(f.relative_to(app_dir))
        lines = text.splitlines()
        for label, pat, _ in SECRETS_PATTERNS:
            for m in pat.finditer(text):
                match_val = m.group(0)
                key = (rel, label, match_val)
                if key in seen:
                    continue
                seen.add(key)
                line_no = text[:m.start()].count("\n") + 1
                start = max(0, m.start() - 80)
                end = min(len(text), m.end() + 80)
                snippet = text[start:end].replace("\n", " ").replace("\x00", " ")
                # Clean control characters for safe output.
                snippet = re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", "", snippet)
                if label in context_required and not _has_context(label, snippet):
                    continue
                confidence = "high" if label in (
                    "Google API Key", "Google OAuth Client ID",
                    "Private Key Block", "Firebase Cloud Messaging Token",
                    "Google Geolocation API Key",
                ) else "medium"
                findings.append({
                    "pattern": label,
                    "file": rel,
                    "line": line_no,
                    "match": match_val,
                    "snippet": snippet,
                    "confidence": confidence,
                })

    # 2. Binary strings (frameworks, main binary) - only patterns that do not
    #    require human-readable context, to avoid false positives.
    for label, pat, _ in SECRETS_PATTERNS:
        if label in context_required:
            continue
        for file_rel, s in all_strings_by_file:
            for m in pat.finditer(s):
                match_val = m.group(0)
                key = (file_rel, label, match_val)
                if key in seen:
                    continue
                seen.add(key)
                start = max(0, m.start() - 60)
                end = min(len(s), m.end() + 60)
                snippet = s[start:end].replace("\x00", " ")
                snippet = re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", "", snippet)
                findings.append({
                    "pattern": label,
                    "file": file_rel,
                    "line": None,
                    "match": match_val,
                    "snippet": snippet,
                    "confidence": "medium" if label in ("Google API Key", "Google OAuth Client ID",
                                                         "Private Key Block") else "low",
                })

    # Sort by confidence then file.
    confidence_order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda x: (confidence_order.get(x["confidence"], 9), x["file"], x["pattern"]))
    return findings


def run(ipa_path: pathlib.Path, out_path: pathlib.Path):
    _tmp_root = pathlib.Path(__file__).parent / "tmp"
    _tmp_root.mkdir(parents=True, exist_ok=True)
    tmpdir = pathlib.Path(tempfile.mkdtemp(prefix="ipa_static_", dir=str(_tmp_root)))
    try:
        log(f"[+] Extracting {ipa_path} ...")
        with zipfile.ZipFile(ipa_path, "r") as zf:
            zf.extractall(tmpdir)

        payload = tmpdir / "Payload"
        app_dirs = [d for d in payload.iterdir() if d.suffix == ".app"] if payload.exists() else []
        if not app_dirs:
            log("[!] No .app bundle found in Payload/")
            return 1
        app_dir = app_dirs[0]
        info_plist_path = app_dir / "Info.plist"
        info = None
        if info_plist_path.exists():
            with info_plist_path.open("rb") as f:
                info = plistlib.load(f)

        bundle_id = info.get("CFBundleIdentifier") if info else "unknown"
        bundle_exec = info.get("CFBundleExecutable") if info else "unknown"
        log(f"[+] Bundle: {bundle_id}  Executable: {bundle_exec}")

        all_strings_by_file: list[tuple[str, str]] = []

        main_binary = app_dir / bundle_exec if bundle_exec and bundle_exec != "unknown" else None
        binary_strings = []
        binary_info = None
        if main_binary and main_binary.exists():
            log(f"[+] Extracting strings from main binary ({main_binary.name}) ...")
            binary_raw = main_binary.read_bytes()
            binary_strings = [s for _, _, s in extract_strings(binary_raw, min_len=4)]
            main_rel = str(main_binary.relative_to(app_dir))
            for s in binary_strings:
                all_strings_by_file.append((main_rel, s))
            log(f"[+] Parsing Mach-O headers ...")
            binary_info = macho_info(main_binary)
        else:
            log("[!] Main binary not found")

        # De-duplicate strings up front. Binaries repeat the same literals many
        # times; collapsing them substantially reduces memory and speeds up the
        # many per-category regex scans below (A2 optimization).
        _seen = set(binary_strings)
        framework_strings = []
        frameworks = []
        plugins = []
        all_file_paths = [p for p in app_dir.rglob("*") if p.is_file()]
        for f in all_file_paths:
            if f.suffix == ".framework" or f.parent.suffix == ".framework":
                frameworks.append(f.relative_to(app_dir))
            if f.parent.name == "PlugIns" or f.parent.suffix == ".appex":
                plugins.append(f.relative_to(app_dir))
            # gather strings from dynamically linked shared libraries and frameworks
            if f.suffix in ("", ".dylib") and not f.name.startswith("."):
                try:
                    file_strings = [s for _, _, s in extract_strings(f.read_bytes(), min_len=5)]
                    framework_strings.extend(file_strings)
                    rel = str(f.relative_to(app_dir))
                    for s in file_strings:
                        all_strings_by_file.append((rel, s))
                        _seen.add(s)
                except Exception:
                    pass

        # all_strings is a de-duplicated union used for every category scan.
        all_strings = list(_seen)

        # Collect file tree
        files = [str(p.relative_to(app_dir)) for p in all_file_paths]

        report = []
        report.append(f"# Static iOS IPA Analysis Report")
        report.append(f"- **IPA:** `{ipa_path}`")
        report.append(f"- **Bundle ID:** `{bundle_id}`")
        report.append(f"- **Executable:** `{bundle_exec}`")
        report.append(f"- **Generated:** {datetime.now(timezone.utc).isoformat()} UTC")
        report.append("")

        # 1. GENERAL BUNDLE / ARCHITECTURE
        report.append("## 1. Bundle & Code Signature (Architecture / Build)")
        mobileprovision = app_dir / "embedded.mobileprovision"
        entitlements = {}
        if mobileprovision.exists():
            raw = mobileprovision_to_plist(mobileprovision)
            mp = load_plist_bytes(raw) if raw else None
            if isinstance(mp, dict):
                entitlements = mp.get("Entitlements", {}) or {}
                report.append(f"- TeamName: `{mp.get('TeamName')}`")
                report.append(f"- AppIDName: `{mp.get('AppIDName')}`")
                report.append(f"- get-task-allow: `{entitlements.get('get-task-allow', False)}`")
                report.append(f"- application-identifier: `{entitlements.get('application-identifier')}`")
        else:
            report.append("- No `embedded.mobileprovision` found (app may be stripped or simulator build).")

        if binary_info:
            report.append(f"- Mach-O PIE/ASLR enabled: `{binary_info['pie']}`")
            report.append(f"- Mach-O flags: `{binary_info['flags']:#x}`")
            report.append(f"- Linked dylibs count: {len(binary_info['dylibs'])}")
            if not binary_info['pie']:
                report.append("  - ⚠️ **PIE is disabled** (potential exploit mitigation weakness).")
        report.append("")

        # 2. PERMISSIONS / PRIVACY (Platform Interaction static)
        report.append("## 2. Permissions & Privacy (MSTG-PLATFORM-1 / MSTG-STORAGE-12)")
        if info:
            perm_keys = [k for k in info.keys() if "UsageDescription" in k]
            if perm_keys:
                for k in perm_keys:
                    report.append(f"- `{k}`: {info[k]}")
            else:
                report.append("- No `NS*.UsageDescription` strings found.")
            report.append(f"- Background modes: `{info.get('UIBackgroundModes')}`")
            report.append(f"- ATS: `{info.get('NSAppTransportSecurity')}`")
        report.append("- Associated domains entitlement:")
        report.append(f"  - `{entitlements.get('com.apple.developer.associated-domains')}`")
        report.append("")

        # 3. URL SCHEMES / IPC
        report.append("## 3. URL Schemes & IPC (MSTG-STORAGE-6 / MSTG-PLATFORM-3 / 4)")
        url_types = info.get("CFBundleURLTypes") if info else []
        if url_types:
            for ut in url_types:
                report.append(f"- URL identifier `{ut.get('CFBundleURLName')}` schemes: {ut.get('CFBundleURLSchemes')}")
        else:
            report.append("- No URL schemes declared.")
        app_groups = entitlements.get("com.apple.security.application-groups") or entitlements.get("com.apple.security.application-groups")
        if app_groups:
            report.append(f"- App Groups: {app_groups}")
        keychain_groups = entitlements.get("keychain-access-groups")
        if keychain_groups:
            report.append(f"- Keychain access groups: {keychain_groups}")
        if plugins:
            report.append(f"- Extensions/PlugIns found ({len(plugins)} files):")
            for p in plugins[:10]:
                report.append(f"  - `{p}`")
        report.append("")

        # 4. LOCAL STORAGE / KEYCHAIN (static strings + local files)
        report.append("## 4. Local Storage & Keychain Static Checks (MSTG-STORAGE-1 / 2)")
        storage_hits = [s for s in all_strings if _RE_SUSPICIOUS_STORAGE.search(s)]
        report.append(f"- Storage API / Keychain symbols found: {len(storage_hits)} matches")
        for h in sorted(set(storage_hits))[:15]:
            report.append(f"  - `{h}`")

        # scan all files and binaries for hardcoded secrets with context
        secret_findings = scan_for_secrets(app_dir, all_file_paths, all_strings_by_file, binary_strings)

        # group by pattern and confidence for the report
        secret_by_confidence = {}
        for finding in secret_findings:
            conf = finding["confidence"]
            secret_by_confidence.setdefault(conf, []).append(finding)

        if secret_findings:
            report.append("- ⚠️ Potential hardcoded secrets / API keys detected:")
            for conf in ("high", "medium", "low"):
                items = secret_by_confidence.get(conf, [])
                if not items:
                    continue
                report.append(f"  - **{conf.upper()} confidence** ({len(items)}):")
                for finding in items:
                    loc = finding["file"]
                    line = finding["line"]
                    line_part = f" (line {line})" if line else ""
                    match_val = finding["match"]
                    snippet = finding["snippet"]
                    report.append(f"    - `{finding['pattern']}` in `{loc}{line_part}`")
                    report.append(f"      Match: `{match_val[:120]}`")
                    if snippet and snippet != match_val:
                        report.append(f"      Context: `{snippet[:160]}`")

        # Data protection classes (MASTG-TEST-0299)
        fp_hits = [s for s in all_strings if _RE_FILE_PROTECTION.search(s)]
        if fp_hits:
            report.append("- File protection class API references:")
            for h in sorted(set(fp_hits))[:15]:
                report.append(f"  - `{h}`")
        else:
            report.append("- No NSFileProtection/NSURLFileProtectionKey references found.")
        report.append("")

        # 5. CRYPTO
        report.append("## 5. Cryptography Static Checks (MSTG-CRYPTO)")
        crypto_hits = [s for s in all_strings if _RE_INSECURE_CRYPTO.search(s)]
        if crypto_hits:
            report.append("- ⚠️ Insecure/deprecated crypto references in binary strings:")
            for h in sorted(set(crypto_hits))[:20]:
                report.append(f"  - `{h}`")
        else:
            report.append("- No obvious weak crypto strings found.")

        # High-level summary of binary-only secret hits is already included above.
        # Emit a concise deduplicated list grouped by pattern for quick review.
        if secret_findings:
            from collections import Counter
            pattern_counts = Counter(f["pattern"] for f in secret_findings)
            report.append("- Secret pattern summary:")
            for pat_name, count in pattern_counts.most_common():
                report.append(f"  - `{pat_name}`: {count} occurrence(s)")
        report.append("")

        # 6. NETWORK
        report.append("## 6. Network Security Static Checks (MSTG-NETWORK)")
        ats = info.get("NSAppTransportSecurity") if info else {}
        if ats:
            report.append(f"- NSAppTransportSecurity settings: `{ats}`")
            if ats.get("NSAllowsArbitraryLoads"):
                report.append("  - ⚠️ `NSAllowsArbitraryLoads` is TRUE (allows cleartext HTTP).")
            exceptions = ats.get("NSExceptionDomains", {})
            for domain, cfg in exceptions.items():
                report.append(f"  - ATS exception domain `{domain}`: `{cfg}`")
        else:
            report.append("- No explicit ATS exceptions.")

        network_hits = [s for s in all_strings if _RE_INSECURE_NETWORK.search(s)]
        if network_hits:
            report.append("- Network/pinning-related strings:")
            for h in sorted(set(network_hits))[:15]:
                report.append(f"  - `{h}`")
        # HTTP endpoints discovered
        urls = sorted(set(re.findall(r"https?://[\w\-\.:/]+", "\n".join(all_strings))))
        if urls:
            report.append(f"- HTTP(S) URLs discovered in binary ({len(urls)}):")
            for u in urls[:20]:
                report.append(f"  - `{u}`")
        report.append("")

        # 7. WEBVIEW / JS BRIDGE
        report.append("## 7. WebView & JavaScript Bridge (MSTG-PLATFORM-5 / 6 / 7)")
        web_hits = [s for s in all_strings if _RE_WEBVIEW.search(s)]
        if web_hits:
            report.append("- WebView/JS bridge related strings:")
            for h in sorted(set(web_hits))[:20]:
                report.append(f"  - `{h}`")
        report.append("")

        # 8. AUTH / BIOMETRY static
        report.append("## 8. Authentication & Biometric Static Checks (MSTG-AUTH / MSTG-STORAGE-11)")
        auth_hits = [s for s in all_strings if _RE_AUTH.search(s)]
        if auth_hits:
            report.append("- Local authentication / Keychain access-control strings:")
            for h in sorted(set(auth_hits))[:15]:
                report.append(f"  - `{h}`")
        else:
            report.append("- No LAContext / SecureEnclave references found.")
        report.append("")

        # 9. RESILIENCE
        report.append("## 9. Resilience Against Reverse Engineering (MSTG-RESILIENCE)")
        jb_matches = [s for s in all_strings if JAILBREAK_RE.search(s)]
        if jb_matches:
            report.append("- Jailbreak / RE-tool detection or references:")
            for h in sorted(set(jb_matches))[:15]:
                report.append(f"  - `{h}`")
        else:
            report.append("- No obvious jailbreak or RE-tool strings.")

        ad_hits = [s for s in all_strings if _RE_ANTI_DEBUG.search(s)]
        if ad_hits:
            report.append("- Anti-debug / debugger strings:")
            for h in sorted(set(ad_hits))[:10]:
                report.append(f"  - `{h}`")

        integ_hits = [s for s in all_strings if _RE_INTEGRITY.search(s)]
        if integ_hits:
            report.append("- Code integrity check strings:")
            for h in sorted(set(integ_hits))[:10]:
                report.append(f"  - `{h}`")

        # Screen-lock / passcode detection (MASTG-TEST-0248)
        sl_hits = [s for s in all_strings if _RE_SCREEN_LOCK.search(s)]
        if sl_hits:
            report.append("- Screen-lock / passcode detection API references:")
            for h in sorted(set(sl_hits))[:10]:
                report.append(f"  - `{h}`")
        else:
            report.append("- No screen-lock/passcode detection API references found.")
        report.append("")

        # 10. CODE QUALITY / LIBRARIES
        report.append("## 10. Code Quality & Third-Party Libraries (MSTG-CODE)")
        if binary_info:
            libs = binary_info["dylibs"]
            report.append(f"- Linked system frameworks / dylibs ({len(libs)}):")
            for lib in libs[:20]:
                report.append(f"  - `{lib}`")
            if binary_info["symbols"]:
                readable_syms = [s for s in binary_info["symbols"] if s and s[0].isalpha()]
                report.append(f"- Exported/local symbols present: {len(readable_syms)} (obfuscation check)")
                if readable_syms:
                    report.append(f"  - Examples: {readable_syms[:8]}")
                else:
                    report.append("  - Binary appears stripped -- good for release builds.")

        # frameworks with version info
        fw_versions = []
        for fw in {p.parent for p in all_file_paths if p.suffix == '.framework'}:
            plist = fw / "Info.plist"
            if plist.exists():
                try:
                    p = plistlib.loads(plist.read_bytes())
                    fw_versions.append((fw.name, p.get("CFBundleShortVersionString"), p.get("CFBundleVersion")))
                except Exception:
                    pass
        if fw_versions:
            report.append("- Embedded frameworks with versions:")
            for name, sv, bv in fw_versions:
                report.append(f"  - `{name}`: {sv} ({bv})")

        debug_hits = [s for s in all_strings if DEBUG_RE.search(s)]
        if debug_hits:
            report.append(f"- Debug / verbose logging strings detected ({len(set(debug_hits))} unique):")
            for h in sorted(set(debug_hits))[:15]:
                report.append(f"  - `{h}`")

        mem_hits = [s for s in all_strings if _RE_MEM_UNSAFE.search(s)]
        if mem_hits:
            report.append("- Potentially unsafe memory / pointer strings:")
            for h in sorted(set(mem_hits))[:15]:
                report.append(f"  - `{h}`")
        report.append("")

        # 11. UIACTIVITY SHARING
        report.append("## 11. UIActivity Sharing Static Checks (MASTG-TEST-0071)")
        ui_hits = [s for s in all_strings if _RE_UI_ACTIVITY.search(s)]
        if ui_hits:
            report.append("- UIActivity sharing API references:")
            for h in sorted(set(ui_hits))[:15]:
                report.append(f"  - `{h}`")
        else:
            report.append("- No UIActivityViewController references found.")
        report.append("")

        # 12. PRIVACY & TRACKING
        report.append("## 12. Privacy & Tracking Static Checks (MASVS-PRIVACY)")

        # Privacy manifest (MASTG-TEST-0281)
        privacy_manifests = list(app_dir.rglob("PrivacyInfo.xcprivacy"))
        if privacy_manifests:
            report.append(f"- PrivacyInfo.xcprivacy manifests found: {len(privacy_manifests)}")
            for pm in privacy_manifests[:5]:
                report.append(f"  - `{pm.relative_to(app_dir)}`")
        else:
            report.append("- No PrivacyInfo.xcprivacy manifest found.")

        # Known tracking domains in strings (MASTG-TEST-0281)
        td_hits = [s for s in all_strings if _RE_TRACKING_DOMAINS.search(s)]
        if td_hits:
            report.append("- Potential tracker domain references in strings:")
            for h in sorted(set(td_hits))[:15]:
                report.append(f"  - `{h}`")
        else:
            report.append("- No obvious tracker domain references found.")

        # Purpose strings vs API usage (MASTG-TEST-0360)
        if info:
            usage_descs = [k for k in info.keys() if "UsageDescription" in k]
            if usage_descs:
                report.append(f"- Purpose strings declared ({len(usage_descs)}):")
                for k in usage_descs:
                    report.append(f"  - `{k}`")
            else:
                report.append("- No NS*.UsageDescription purpose strings declared.")

        perm_hits = [s for s in all_strings if _RE_PERMISSION_APIS.search(s)]
        if perm_hits:
            report.append("- Permission/access API references found:")
            for h in sorted(set(perm_hits))[:15]:
                report.append(f"  - `{h}`")

        # Entitlement justification review (MASTG-TEST-0362)
        if entitlements:
            report.append("- Entitlements to review for justification:")
            for k, v in sorted(entitlements.items())[:15]:
                report.append(f"  - `{k}`: `{v}`")
        report.append("")

        # 13. FILE INVENTORY
        report.append("## 13. Interesting File Inventory")
        interesting = [f for f in files if _RE_INTERESTING_FILES.search(f)]
        for f in interesting[:30]:
            report.append(f"- `{f}`")
        report.append("")

        # -------------------------------------------------------------------
        # MASTG v2 additional static checks (2026-12 upgrade)
        # -------------------------------------------------------------------
        combo = binary_strings + framework_strings

        def _matches(pat, source=None):
            """Return the set of strings in *source* matching *pat*.

            *pat* is treated as a regular expression (a compiled pattern is used
            as-is; a string is compiled). Always regex so callers can pass
            ``(?i)...`` prefixed patterns.
            """
            src = source if source is not None else combo
            rx = pat if hasattr(pat, 'search') else re.compile(pat)
            return [s for s in set(src) if rx.search(s)]

        # 14. CRYPTO key size / broken algorithms (MASTG-TEST-0209 / 0317)
        report.append("## 14. Cryptography Key Strength & Modes (MASTG-TEST-0209 / 0317)")
        weak_crypto = _matches(r"(?i)\b(DES|3DES|RC4|MD5|SHA1|kCCAlgorithmDES|kCCOptionECBMode|CC_MD5|CC_SHA1)\b")
        if weak_crypto:
            report.append(f"- Weak/broken crypto indicators ({len(weak_crypto)}):")
            for h in sorted(weak_crypto)[:15]:
                report.append(f"  - `{h}`")
        else:
            report.append("- No DES/3DES/RC4/MD5/SHA1 indicators found.")
        # Insufficient key sizes: look for explicit small RSA/key-size strings
        key_sizes = _matches(r"(?i)\b(512|1024)[\s_-]?(bit|bits)|kSecAttrKeySizeInBits.{0,20}(512|1024)")
        if key_sizes:
            report.append("- Possible insufficient key size (512/1024-bit) references:")
            for h in sorted(key_sizes)[:10]:
                report.append(f"  - `{h}`")
        report.append("")

        # 15. ARC / binary hardening (MASTG-TEST-0230)
        report.append("## 15. Binary Hardening: ARC / PIE / Stack Canaries (MASTG-TEST-0230 / 0228 / 0229)")
        if binary_info:
            report.append(f"- PIE enabled: `{binary_info.get('pie')}`")
        arc_hits = _matches(r"(?i)objc_release|objc_retain|objc_autorelease")
        if arc_hits:
            report.append(f"- ARC runtime symbols present ({len(arc_hits)}) — ARC likely enabled.")
        else:
            report.append("- No objc_retain/objc_release symbols found — verify ARC is enabled (legacy MRC risk).")
        canary = _matches(r"__stack_chk_fail|__stack_chk_guard")
        report.append(f"- Stack canary symbols: {'present' if canary else 'NOT found'}")
        report.append("")

        # 16. Code signature format (MASTG-TEST-0220)
        report.append("## 16. Code Signature Format (MASTG-TEST-0220)")
        if mobileprovision.exists():
            raw = mobileprovision_to_plist(mobileprovision)
            report.append("- embedded.mobileprovision present (developer/ad-hoc/enterprise profile).")
            if isinstance(entitlements, dict):
                if entitlements.get('get-task-allow'):
                    report.append("  - ⚠️ get-task-allow=true (debuggable signing entitlement).")
                report.append(f"  - beta-reports-active: `{entitlements.get('beta-reports-active')}`")
        else:
            report.append("- No embedded.mobileprovision (App Store distribution or simulator build).")
        if binary_info:
            report.append(f"- Linked dylibs={len(binary_info.get('dylibs', []))}; "
                          "verify signatures use modern (>=2) CMS format.")
        report.append("")

        # 17. Pasteboard usage (MASTG-TEST-0276 / 0278 / 0279 / 0277)
        report.append("## 17. Pasteboard Usage (MASTG-TEST-0276 / 0278 / 0279)")
        pb_hits = _matches(r"(?i)UIPasteboard|generalPasteboard|setItems|expirationDate|localOnly")
        if pb_hits:
            report.append(f"- Pasteboard API references ({len(pb_hits)}):")
            for h in sorted(pb_hits)[:15]:
                report.append(f"  - `{h}`")
            if not _matches(r"(?i)expirationDate|localOnly"):
                report.append("  - No expirationDate/localOnly usage seen — pasted data may persist / sync to other devices.")
        else:
            report.append("- No general pasteboard API references found.")
        report.append("")

        # 18. Dependencies / SBOM / ATS pinning / TLS / keyboards / deserialization
        report.append("## 18. Dependencies, ATS Pinning, TLS, Keyboards & Deserialization (MASTG-TEST-0273 / 0275 / 0385 / 0343 / 0389 / 0390 / 0383 / 0386 / 0395)")

        # 0273 / 0275 dependency versions
        if fw_versions:
            report.append("- Embedded frameworks (dependency/SBOM candidates for CVE review):")
            for name, sv, bv in fw_versions[:25]:
                report.append(f"  - `{name}`: {sv} ({bv})")

        # 0385 ATS pinning / 0343 TLS configuration
        ats = info.get('NSAppTransportSecurity') if info else None
        if isinstance(ats, dict):
            if ats.get('NSAllowsArbitraryLoads'):
                report.append("  - ⚠️ NSAllowsArbitraryLoads=true (ATS disabled globally).")
            exceptions = ats.get('NSExceptionDomains') or {}
            for dom, cfg in exceptions.items():
                if isinstance(cfg, dict) and cfg.get('NSExceptionAllowsInsecureHTTPLoads'):
                    report.append(f"  - ATS exception (insecure HTTP allowed): `{dom}`")
        if not _matches(r"(?i)kSecAttrPin|SSLPinning|certificatePinning|SecTrustSetPolicies|pinCertificate"):
            report.append("  - No obvious certificate-pinning APIs found (verify pinning is present for sensitive traffic).")
        else:
            report.append("  - Certificate-pinning API references found.")
        tls_ver = _matches(r"(?i)kTLSProtocol12|kTLSProtocol13|SSLProtocol|TLSMinimumSupportedProtocol|tls_protocol_version")
        if tls_ver:
            report.append(f"- TLS protocol configuration references ({len(tls_ver)}).")

        # 0389 / 0390 custom keyboard restriction
        kb_ext = [str(p.relative_to(app_dir)) for p in all_file_paths if p.suffix == '.appex' or 'Keyboard' in str(p)]
        keyboards = [f for f in files if 'Keyboard' in f or f.endswith('.appex')]
        if keyboards:
            report.append(f"- Keyboard extension artifacts ({len(set(keyboards))}) — review full-access + secureTextEntry.")
        else:
            report.append("- No custom keyboard extension detected.")

        # 0383 enforced updating APIs
        upd = _matches(r"(?i)appVersion|forceUpdate|versionCheck|itms-apps|UIApplicationOpenSettingsURLString|minimumVersion")
        if upd:
            report.append(f"- Update/version-check references ({len(upd)}): {sorted(set(upd))[:8]}")

        # 0386 deserialization of untrusted data
        deser = _matches(r"(?i)NSKeyedUnarchiver|unarchiveObject|NSKeyedArchiver|NSSecureCoding|NSCoding")
        if deser:
            insecure_deser = [s for s in deser if 'unarchiveObjectWithData' in s or 'NSCoding' in s]
            report.append(f"- Deserialization APIs referenced ({len(deser)}); "
                          f"{'insecure (NSCoding/unarchiveObjectWithData) variants present' if insecure_deser else 'prefer NSSecureCoding'}.")

        # 0395 universal link input validation
        assoc = entitlements.get('com.apple.developer.associated-domains') if isinstance(entitlements, dict) else None
        if assoc:
            report.append(f"- Associated domains (Universal Links): `{assoc}` — validate handler input.")
        report.append("")

        # 19. Insufficient permission rationale / privacy minimization (MASTG-TEST-0255/0256 are placeholders in plan; skip)
        # (Covered elsewhere under section 2/12.)

        report_text = "\n".join(report)
        out_path.write_text(report_text, encoding="utf-8")
        log(f"[+] Report saved: {out_path}")

        # Save structured evidence so downstream tools can show exact values.
        evidence_path = out_path.with_name(out_path.stem + ".evidence.json")
        evidence_payload = {
            "metadata": {
                "ipa": str(ipa_path),
                "bundle_id": bundle_id,
                "bundle_exec": bundle_exec,
                "generated": datetime.now(timezone.utc).isoformat() + "Z",
            },
            "secret_findings": secret_findings,
        }
        evidence_path.write_text(json.dumps(evidence_payload, indent=2, ensure_ascii=False), encoding="utf-8")
        log(f"[+] Evidence saved: {evidence_path}")
        log(report_text)
        return 0

    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="Static iOS IPA analyzer for Windows/Python")
    parser.add_argument("ipa", help="Path to the .ipa file")
    parser.add_argument("--out", "-o", default="ios_static_report.md", help="Output report file")
    args = parser.parse_args()
    ipa = pathlib.Path(args.ipa).resolve()
    out = pathlib.Path(args.out).resolve()
    if not ipa.exists():
        print(f"[!] File not found: {ipa}", file=sys.stderr)
        return 1
    return run(ipa, out)


if __name__ == "__main__":
    sys.exit(main())
