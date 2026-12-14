#!/usr/bin/env python3
"""
Optimized Android static analysis scanner aligned with OWASP MASTG.
Limits heavy smali scanning to the application's own package (as declared in
the manifest), with a framework/third-party exclusion fallback for obfuscated
or multi-dex builds.
"""

import argparse
import re
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

DEFAULT_ROOT = pathlib.Path('C:/Users/shha0925/Downloads/Kryak-master/tmp/android-assessment/extracted')
DEFAULT_REPORT_DIR = pathlib.Path('C:/Users/shha0925/Downloads/Kryak-master/tmp/android-assessment')

ROOT = DEFAULT_ROOT
REPORT_DIR = DEFAULT_REPORT_DIR

findings = []


def add_finding(fid, title, severity, category, mastg, paths, evidence, recommendation, confidence='medium'):
    findings.append({
        'id': fid,
        'title': title,
        'severity': severity,
        'category': category,
        'mastg': mastg,
        'impacted_paths': sorted(set(paths)) if isinstance(paths, list) else [paths],
        'evidence': evidence,
        'recommendation': recommendation,
        'confidence': confidence,
    })


def analyze_manifest():
    print('Analyzing AndroidManifest.xml...')
    manifest = (ROOT / 'AndroidManifest.xml').read_text(encoding='utf-8', errors='replace')

    if 'android:allowBackup="true"' in manifest:
        add_finding('A01', 'App allows full backup', 'High', 'Storage',
                    'MSTG-STORAGE-2', 'AndroidManifest.xml',
                    'android:allowBackup="true" present.',
                    'Set android:allowBackup="false" or define backup rules excluding sensitive data.')
    else:
        add_finding('A01-G', 'Backup disabled', 'Good Practice', 'Storage',
                    'MSTG-STORAGE-2', 'AndroidManifest.xml',
                    'android:allowBackup="false"',
                    'Backup disabled.')

    if 'android:debuggable="true"' in manifest:
        add_finding('A02', 'App is debuggable', 'Critical', 'Code Quality',
                    'MSTG-CODE-4', 'AndroidManifest.xml',
                    'android:debuggable="true"',
                    'Ensure release builds set debuggable="false".')

    if 'android:usesCleartextTraffic="true"' in manifest:
        add_finding('A03', 'Global cleartext traffic enabled', 'High', 'Network',
                    'MSTG-NETWORK-1', 'AndroidManifest.xml',
                    'android:usesCleartextTraffic="true"',
                    'Disable cleartext traffic or scope exceptions tightly.')
    else:
        add_finding('A03-G', 'Cleartext traffic disabled globally', 'Good Practice', 'Network',
                    'MSTG-NETWORK-1', 'AndroidManifest.xml',
                    'android:usesCleartextTraffic="false" or not set',
                    'No global cleartext traffic.')

    nsc_match = re.search(r'android:networkSecurityConfig="@xml/([^"]+)"', manifest)
    if nsc_match:
        nsc_file = ROOT / 'res' / 'xml' / f'{nsc_match.group(1)}.xml'
        if nsc_file.exists():
            nsc = nsc_file.read_text(encoding='utf-8', errors='replace')
            paths = [f'res/xml/{nsc_file.name}']
            evidence = []
            if 'cleartextTrafficPermitted="true"' in nsc:
                evidence.append('cleartextTrafficPermitted="true"')
            if '<pin-set' not in nsc:
                evidence.append('No certificate pinning (<pin-set>) found.')
            if '<trust-anchors>' in nsc and 'src="user"' in nsc:
                evidence.append('User-installed trust anchors allowed.')
            if evidence:
                add_finding('A04', 'Network security config weaknesses', 'Medium', 'Network',
                            'MSTG-NETWORK-3/4', paths,
                            '; '.join(evidence),
                            'Use certificate pinning and avoid user CAs/cleartext exceptions.')
            else:
                add_finding('A04-G', 'Network security config present', 'Good Practice', 'Network',
                            'MSTG-NETWORK-3/4', paths,
                            'Network security config defined; no obvious weaknesses.',
                            'Review pinning coverage and trust anchors.')

    for tag in ['activity', 'service', 'receiver', 'provider']:
        blocks = re.findall(rf'<{tag}\s+([^>]*android:exported="true"[^>]*)>', manifest, re.DOTALL)
        for block in blocks:
            name = re.search(r'android:name="([^"]+)"', block)
            if name and 'android:permission=' not in block:
                add_finding(
                    f'A05-{tag}',
                    f'Exported {tag} without permission restriction',
                    'Medium' if tag != 'provider' else 'High',
                    'Platform',
                    'MSTG-PLATFORM-1/2',
                    'AndroidManifest.xml',
                    f'{tag}: {name.group(1)} exported="true" without android:permission.',
                    f'Add a permission requirement to {tag} or set exported="false" if not needed.'
                )

    if 'spay_debug_api_key' in manifest:
        m = re.search(r'android:name="spay_debug_api_key"\s+android:value="([^"]+)"', manifest)
        if m:
            add_finding('A06', 'Hardcoded Samsung Pay debug API key in manifest',
                        'High', 'Hardcoded Secrets',
                        'MSTG-STORAGE-1/4', 'AndroidManifest.xml',
                        f'Samsung Pay debug API key present: {m.group(1)[:16]}...',
                        'Remove debug keys from release builds; load secrets from secure backend/key store.')

    if 'com.huawei.hms.client.appid' in manifest:
        m = re.search(r'android:name="com.huawei.hms.client.appid"\s+android:value="([^"]+)"', manifest)
        if m:
            add_finding('A07', 'Hardcoded Huawei App ID in manifest',
                        'Low', 'Hardcoded Secrets',
                        'MSTG-STORAGE-1', 'AndroidManifest.xml',
                        f'Huawei App ID: {m.group(1)}',
                        'App IDs are less sensitive than API keys, but verify if this is intended for public release.')

    if 'com.facebook.react.devsupport.DevSettingsActivity' in manifest:
        add_finding('A08', 'React Native DevSettingsActivity present',
                    'Medium', 'Code Quality',
                    'MSTG-CODE-4', 'AndroidManifest.xml',
                    'com.facebook.react.devsupport.DevSettingsActivity declared.',
                    'Remove developer-only activities from release builds.')

    schemes = re.findall(r'android:scheme="([^"]+)"', manifest)
    custom_schemes = sorted(set(s for s in schemes if s not in ['https', 'http']))
    if custom_schemes:
        add_finding('A09', 'Custom URL schemes defined',
                    'Info', 'Platform',
                    'MSTG-PLATFORM-3', 'AndroidManifest.xml',
                    f'Custom schemes: {", ".join(custom_schemes)}',
                    'Validate incoming deep-link data and require exported="false" where possible.')


def get_app_smali_files():
    files = []
    package = _read_package_name()
    # apktool places the application's own smali under the package path.
    package_parts = package.replace('-', '_').split('.') if package and package != 'unknown' else []
    # Discover all smali directories (apktool can produce smali_classesN for any N).
    smali_dirs = sorted(p for p in ROOT.iterdir() if p.is_dir() and (p.name == 'smali' or p.name.startswith('smali_classes')))
    if not smali_dirs:
        return files
    for smali_dir in smali_dirs:
        if package_parts:
            p = smali_dir / pathlib.Path(*package_parts)
            if p.exists():
                files.extend(p.rglob('*.smali'))
    # Fallback: if the package path yielded nothing (obfuscation, multi-dex,
    # non-package code such as React Native modules), collect app smali by
    # excluding well-known framework/third-party directories.
    if not files:
        third_party_prefixes = {
            'android', 'androidx', 'com/google', 'com/facebook', 'com/huawei',
            'com/samsung', 'io/uqudo', 'org', 'javax', 'kotlin', 'kotlinx',
            'okhttp3', 'retrofit2', 'dagger', 'butterknife', 'glide', 'leakcanary',
            '_coroutine', 'mcofeq',
        }
        for smali_dir in smali_dirs:
            for p in smali_dir.rglob('*.smali'):
                rel_parts = p.relative_to(smali_dir).parts
                lower_path = '/'.join(rel_parts).lower()
                if not any(lower_path.startswith(prefix) for prefix in third_party_prefixes):
                    files.append(p)
    return files


def scan_smali_app_only():
    """Run legacy smali checks and return the collected (rel_path, text) pairs.

    The returned list is reused by scan_mastg_v2_android() so the smali tree is
    walked and each file read from disk only once.
    """
    print('Scanning app smali only...')
    smali_files = get_app_smali_files()
    print(f'{len(smali_files)} app smali files')

    crypto_found = set()
    webview_found = set()
    storage_issues = []
    log_found = set()
    root_found = set()
    biometric = False
    clipboard = False
    shared_prefs = False
    http_url = False
    collected = []

    # Track the real file path for each finding category so reports cite the
    # actual impacted files instead of a placeholder prefix.
    crypto_paths = set()
    webview_paths = set()
    shared_prefs_paths = set()
    log_paths = set()
    root_paths = set()
    biometric_paths = set()
    clipboard_paths = set()
    http_paths = set()

    for i, p in enumerate(smali_files):
        if i % 500 == 0:
            print(f'  {i}/{len(smali_files)}')
        try:
            text = p.read_text(encoding='utf-8', errors='replace')
        except Exception:
            continue
        try:
            relp = str(p.relative_to(ROOT))
        except Exception:
            relp = str(p)
        collected.append((relp, text))

        # Crypto
        if 'MessageDigest;->getInstance' in text and ('"MD5"' in text or 'MD5' in text.upper()):
            crypto_found.add('MD5')
            crypto_paths.add(relp)
        if re.search(r'"SHA-?1"', text, re.IGNORECASE):
            crypto_found.add('SHA1')
            crypto_paths.add(relp)
        if '"DES"' in text or 'DES/' in text:
            crypto_found.add('DES')
            crypto_paths.add(relp)
        if '/ECB' in text or 'NoPadding' in text:
            crypto_found.add('ECB/NoPadding')
            crypto_paths.add(relp)
        if 'Ljava/util/Random;-><init>' in text:
            crypto_found.add('java.util.Random')
            crypto_paths.add(relp)
        if 'IvParameterSpec' in text or 'SecretKeySpec' in text:
            crypto_found.add('manual key/IV')
            crypto_paths.add(relp)

        # WebView
        if 'setJavaScriptEnabled' in text:
            webview_found.add('JavaScript toggle')
            webview_paths.add(relp)
        if 'setAllowFileAccessFromFileURLs' in text or 'setAllowUniversalAccessFromFileURLs' in text:
            webview_found.add('file URL access')
            webview_paths.add(relp)
        if 'addJavascriptInterface' in text:
            webview_found.add('JS bridge')
            webview_paths.add(relp)
        if 'setWebContentsDebuggingEnabled' in text:
            webview_found.add('WebView debugging')
            webview_paths.add(relp)

        # Storage
        if 'getSharedPreferences' in text:
            shared_prefs = True
            shared_prefs_paths.add(relp)
        if 'MODE_WORLD_READABLE' in text or 'MODE_WORLD_WRITEABLE' in text:
            storage_issues.append(relp)

        # Logging
        if re.search(r'Landroid/util/Log;->[vdiew]\(', text):
            log_found.add('Android Log')
            log_paths.add(relp)
        if 'Ljava/io/PrintStream;->println' in text:
            log_found.add('System.out')
            log_paths.add(relp)
        if 'printStackTrace' in text:
            log_found.add('printStackTrace')
            log_paths.add(relp)

        # Root
        root_checks = ['su', '/system/bin/su', '/system/xbin/su', 'Superuser',
                       'com.koushikdutta.superuser', 'com.thirdparty.superuser',
                       'de.robv.android.xposed', 'com.saurik.substrate', 'Magisk',
                       'isDeviceRooted', 'TestKeys', 'ro.debuggable', 'ro.secure']
        for c in root_checks:
            if c in text:
                root_found.add(c)
                root_paths.add(relp)

        # Biometric
        if 'BiometricPrompt' in text or 'FingerprintManager' in text:
            biometric = True
            biometric_paths.add(relp)

        # Clipboard
        if 'Landroid/content/ClipboardManager;->setPrimaryClip' in text:
            clipboard = True
            clipboard_paths.add(relp)

        if 'http://' in text:
            http_url = True
            http_paths.add(relp)

    if crypto_found:
        add_finding('A10', 'Weak/insecure crypto patterns in app smali',
                    'Medium', 'Cryptography',
                    'MSTG-CRYPTO-1/2/3/4', sorted(crypto_paths)[:10] or ['smali*/'],
                    f'Detected: {", ".join(crypto_found)}',
                    'Use AES-GCM, SHA-256+, SecureRandom, and derive IVs/keys securely.')

    if webview_found:
        add_finding('A11', 'WebView settings observed in app smali',
                    'Medium', 'Platform',
                    'MSTG-PLATFORM-5/6/7', sorted(webview_paths)[:10] or ['smali*/'],
                    '; '.join(webview_found),
                    'Disable JavaScript where possible, validate loaded URLs, and avoid exposing native bridges to untrusted content.')

    if shared_prefs:
        add_finding('A12', 'SharedPreferences usage detected',
                    'Info', 'Storage',
                    'MSTG-STORAGE-1', sorted(shared_prefs_paths)[:10] or ['smali*/'],
                    'getSharedPreferences found in app smali.',
                    'Do not store sensitive data in SharedPreferences; use EncryptedSharedPreferences or Keystore-backed storage.')

    if storage_issues:
        add_finding('A13', 'World-readable/writeable SharedPreferences',
                    'High', 'Storage',
                    'MSTG-STORAGE-1', storage_issues[:10],
                    'MODE_WORLD_READABLE or MODE_WORLD_WRITEABLE found.',
                    'Use MODE_PRIVATE.')

    if log_found:
        add_finding('A14', 'Logging detected in release build',
                    'Medium', 'Code Quality',
                    'MSTG-STORAGE-3', sorted(log_paths)[:10] or ['smali*/'],
                    f'Found: {", ".join(log_found)}',
                    'Remove verbose logging from release builds.')

    if root_found:
        add_finding('A15-G', 'Root/tamper detection symbols present',
                    'Good Practice', 'Resilience',
                    'MSTG-RESILIENCE-1', sorted(root_paths)[:10] or ['smali*/'],
                    f'Root-related strings: {", ".join(sorted(root_found)[:15])}',
                    'Verify checks are effective and not trivially bypassable.')
    else:
        add_finding('A15', 'No obvious root/anti-tamper checks',
                    'Medium', 'Resilience',
                    'MSTG-RESILIENCE-1', ['smali*/'],
                    'No su/xposed/Magisk/root detection strings found.',
                    'Implement root detection, anti-debug, and integrity checks for a financial/telecom app.')

    if biometric:
        add_finding('A16-G', 'Biometric prompt usage detected',
                    'Good Practice', 'Authentication',
                    'MSTG-AUTH-8', sorted(biometric_paths)[:10] or ['smali*/'],
                    'BiometricPrompt/FingerprintManager found.',
                    'Confirm secrets are bound to KeyGenParameterSpec with user-authentication validity duration.')

    if clipboard:
        add_finding('A17', 'Clipboard usage detected',
                    'Low', 'Platform',
                    'MSTG-PLATFORM-4', sorted(clipboard_paths)[:10] or ['smali*/'],
                    'ClipboardManager setPrimaryClip found.',
                    'Avoid copying sensitive data to clipboard or clear it immediately.')

    if http_url:
        add_finding('A23', 'Hardcoded http:// URLs in app code',
                    'Medium', 'Network',
                    'MSTG-NETWORK-1', sorted(http_paths)[:10] or ['smali*/'],
                    'http:// URLs found in app smali.',
                    'Use https:// for all endpoints.')

    return collected


def _candidate_resource_files():
    """Yield candidate files for secret/endpoint scanning.

    Avoids walking the smali* directories (which can contain tens of thousands of
    files) unless the smali scan was skipped and explicit .smali endpoint checks
    are requested elsewhere.
    """
    text_extensions = {'.xml', '.json', '.strings', '.txt', '.properties', '.yml', '.yaml', '.config', '.java', '.kt', '.js', '.ts', '.tsx'}
    # Primary directories where secrets and endpoints live.
    search_roots = [
        ROOT / 'res',
        ROOT / 'assets',
        ROOT / 'lib',
        ROOT,  # root-level config files (but not recursive into subdirs)
    ]
    for base in search_roots:
        if not base.exists():
            continue
        if base == ROOT:
            # Only top-level files, not descend into subdirectories.
            for p in base.iterdir():
                if p.is_file() and p.suffix.lower() in text_extensions:
                    yield p
        else:
            for p in base.rglob('*'):
                if p.is_file() and p.suffix.lower() in text_extensions:
                    yield p


def scan_resources():
    print('Scanning resources/assets...')
    extensions = {'.xml', '.json', '.strings', '.txt', '.properties', '.yml', '.yaml', '.config', '.java', '.kt', '.js', '.ts', '.tsx'}
    url_extensions = extensions | {'.smali'}

    # Secret patterns aligned with the iOS static scanner for consistent coverage.
    secret_patterns = [
        ('Google API Key', re.compile(r'AIza[0-9A-Za-z_-]{35}')),
        ('Google OAuth Client ID', re.compile(r'[0-9]+-[a-z0-9]+\.apps\.googleusercontent\.com')),
        ('Firebase Cloud Messaging Token', re.compile(r'AAAA[A-Za-z0-9_-]{7}:[A-Za-z0-9_-]{140}')),
        ('AdMob App ID', re.compile(r'ca-app-pub-[0-9]+/[0-9]+')),
        ('AWS Access Key ID', re.compile(r'AKIA[0-9A-Z]{16}')),
        ('Private Key Block', re.compile(r'-----BEGIN (RSA |DSA |EC |OPENSSH )?PRIVATE KEY-----')),
        ('Generic API Key Assignment', re.compile(r'(?i)(api[_-]?key|apikey|auth[_-]?token|access[_-]?token|client[_-]?secret)\s*[:=]\s*["\'](?!access_token|refresh_token|token_type|expires_in|client_id|client_secret|api_key|auth_token)([^"\'\s]{8,})["\']')),
    ]
    url_pattern = re.compile(r'https?://[^\s"\'<>\)\]\}]+')
    url_skip = {'schemas.android.com', 'w3.org', 'xmlns', 'apache.org', 'android.com',
                'adobe.com', 'microsoft.com', 'dashif.org', 'g.co', 'java.sun.com',
                'json.org', 'purl.org', 'opengis.net', 'google.com', 'facebook.com',
                'xmlsoap.org', 'ipv6.microsoft.com', 'youtube.com', 'skype.com'}
    url_keywords = {'corp.local', 'preprod', 'staging', 'regression-', 'localhost', '127.0.0.1', '192.168'}

    secret_evidence = []
    seen_values = set()
    hits = []
    paths = set()
    urls = []
    url_paths = set()

    for p in _candidate_resource_files():
        try:
            text = p.read_text(encoding='utf-8', errors='replace')
        except Exception:
            continue
        rel = str(p.relative_to(ROOT))

        # Secret scan
        if len(hits) <= 300:
            for name, pat in secret_patterns:
                for m in pat.finditer(text):
                    val = m.group(0)
                    if len(val) > 200:
                        val = val[:200] + '...'
                    line_no = text[:m.start()].count('\n') + 1
                    start = max(0, m.start() - 80)
                    end = min(len(text), m.end() + 80)
                    snippet = text[start:end].replace('\n', ' ')
                    if (name, val) not in seen_values:
                        seen_values.add((name, val))
                        secret_evidence.append({
                            'pattern': name,
                            'file': rel,
                            'line': line_no,
                            'match': val,
                            'snippet': snippet,
                            'confidence': 'high' if name in (
                                'Google API Key', 'Google OAuth Client ID',
                                'Private Key Block', 'Firebase Cloud Messaging Token'
                            ) else 'medium',
                        })
                    hits.append((name, val, rel))
                    paths.add(rel)

        # Endpoint scan (reuse the same text)
        if len(urls) <= 300 and p.suffix.lower() in url_extensions:
            for m in url_pattern.finditer(text):
                url = m.group(0)
                if len(url) <= 8:
                    continue
                lower = url.lower()
                if any(s in lower for s in url_skip):
                    continue
                if url.startswith('http://') or any(k in lower for k in url_keywords):
                    urls.append((url, rel))
                    url_paths.add(rel)

    if hits:
        sample = hits[:30]
        evidence = '\n'.join(f'{name}: {val} in {path}' for name, val, path in sample)
        add_finding('A18', 'Potential hardcoded secrets in resources/assets/code',
                    'High', 'Hardcoded Secrets',
                    'MSTG-STORAGE-1/4', list(paths)[:20],
                    evidence,
                    'Move secrets to server-side or secure key stores; never ship in APK.')

    # Persist structured evidence so the checklist generator can embed key values.
    if secret_evidence:
        evidence_payload = {
            'metadata': {
                'target': 'android',
                'generated': datetime.now(timezone.utc).isoformat() + 'Z',
            },
            'secret_findings': secret_evidence,
        }
        (REPORT_DIR / 'android_secrets_evidence.json').write_text(
            json.dumps(evidence_payload, indent=2, ensure_ascii=False), encoding='utf-8')

    if urls:
        seen = set()
        unique = []
        for url, rel in urls:
            if url not in seen and len(seen) < 50:
                seen.add(url)
                unique.append((url, rel))
        evidence = '\n'.join(f'{url} ({rel})' for url, rel in unique)
        add_finding('A19', 'Internal/non-production endpoints in bundled files',
                    'Medium', 'Network',
                    'MSTG-NETWORK-1/2', list(url_paths)[:20],
                    evidence,
                    'Remove internal endpoints from release builds; inject via CI/CD or remote config.')


def scan_native_libs():
    print('Scanning native libraries...')
    lib_dir = ROOT / 'lib'
    if not lib_dir.exists():
        return
    interesting = ['libsqlcipher.so', 'libsigner.so', 'libreactnative.so', 'libhermes.so', 'libjsc.so', 'libd742.so']
    found = []
    names = []
    for p in lib_dir.rglob('*.so'):
        if any(i in p.name for i in interesting):
            found.append(str(p.relative_to(ROOT)))
            if p.name not in names:
                names.append(p.name)
    if found:
        add_finding('A20-G', 'Key native libraries identified',
                    'Info', 'Code Quality',
                    'MSTG-CODE-9', found,
                    f'Native libs: {", ".join(names)}',
                    'Verify libraries are up to date and compiled for supported ABIs only.')


def scan_apk_signature(apk_path: pathlib.Path | None = None):
    """Best-effort APK signature checks (MASTG-TEST-0224 / 0225).

    Uses apksigner and/or keytool/unzip when available. Returns silently when the
    APK file or the tools are not present (e.g. scanning an extracted dir with no
    tools installed) so the scanner never crashes on missing dependencies.
    """
    if apk_path is None:
        apk_path = globals().get('_APK_PATH')
    if not apk_path or not pathlib.Path(apk_path).exists():
        return
    apk_path = pathlib.Path(apk_path)
    evidence = []
    severity = 'Low'

    # apksigner: scheme version + cert details
    apksigner = shutil.which('apksigner')
    if apksigner:
        try:
            r = subprocess.run([apksigner, 'verify', '--verbose', '--print-certs', str(apk_path)],
                               capture_output=True, text=True, encoding='utf-8', errors='replace')
            out = (r.stdout or '') + (r.stderr or '')
            schemes = [s for s in ('v1 scheme', 'v2 scheme', 'v3 scheme', 'v4 scheme') if s in out]
            only_v1 = ('v1 scheme (JAR signing): true' in out
                       and 'v2 scheme' not in out and 'v3 scheme' not in out)
            if only_v1:
                evidence.append('Only v1 (JAR) signature scheme present — insecure.')
                severity = 'Medium'
            if 'CN=Android Debug' in out:
                evidence.append('Signed with Android Debug certificate.')
                severity = 'High'
            # Key size heuristic for RSA
            m = re.search(r'(\d+)[-\s]bit', out)
            if m and int(m.group(1)) < 2048:
                evidence.append(f'Signature key size {m.group(1)} bits (<2048).')
                severity = 'High'
            if schemes:
                evidence.append('Schemes: ' + ', '.join(schemes))
        except Exception:
            pass

    # keytool/unzip fallback for cert details
    if not evidence:
        cert = None
        try:
            with __import__('zipfile').ZipFile(apk_path) as zf:
                for n in zf.namelist():
                    if n.upper().startswith('META-INF/') and n.upper().endswith(('.RSA', '.DSA', '.EC')):
                        cert = n
                        break
                if cert:
                    data = zf.read(cert)
        except Exception:
            data = None
        if data:
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=pathlib.Path(cert).suffix, delete=False) as tf:
                tf.write(data)
                tmp_cert = tf.name
            try:
                keytool = shutil.which('keytool')
                if keytool:
                    r = subprocess.run([keytool, '-printcert', '-file', tmp_cert],
                                       capture_output=True, text=True, encoding='utf-8', errors='replace')
                    out = r.stdout or ''
                    if 'CN=Android Debug' in out:
                        evidence.append('Signed with Android Debug certificate.')
                        severity = 'High'
                    m = re.search(r'(\d+)[-\s]bit', out)
                    if m and int(m.group(1)) < 2048:
                        evidence.append(f'Certificate key size {m.group(1)} bits (<2048).')
                        severity = 'High'
            except Exception:
                pass
            finally:
                try:
                    pathlib.Path(tmp_cert).unlink()
                except Exception:
                    pass

    if evidence:
        add_finding('V2-A24', 'APK signing scheme / key strength issues',
                    severity, 'Resilience', 'MASTG-TEST-0224 / 0225 / MASVS-RESILIENCE-1',
                    str(apk_path), '; '.join(evidence),
                    'Use v2/v3 signing with an RSA>=2048-bit (or EC) release key; never ship debug certs.')


def scan_js_bundle():
    print('Scanning React Native bundle...')
    bundle = ROOT / 'assets' / 'index.android.bundle'
    if not bundle.exists():
        return
    text = bundle.read_text(encoding='utf-8', errors='replace')
    issues = []
    if 'http://' in text:
        issues.append('http:// URLs found')
    if '192.168.' in text or 'localhost' in text or '127.0.0.1' in text:
        issues.append('local/debug host references')
    if '__DEV__' in text or 'REACT_NATIVE_SERVER' in text:
        issues.append('Development React Native artifacts')
    if issues:
        add_finding('A22', 'React Native bundle contains debug/local references',
                    'Medium', 'Code Quality',
                    'MSTG-CODE-4', 'assets/index.android.bundle',
                    '; '.join(issues),
                    'Ensure Hermes release bundle is used and debug/local endpoints removed.')


def analyze_network_security_config():
    # Already done in manifest
    pass


# ---------------------------------------------------------------------------
# MASTG v2 additional static checks (2026-12 upgrade)
#
# These extend the scanner to cover MASTG v2 test cases that the original
# rule set did not address. Each finding is tagged with its v2 MASTG-TEST id
# and MASVS control so reports reconcile with the OWASP MASTG v2 / MASVS v2
# taxonomy (MASVS-XXX-N + MASTG-TEST-NNNN).
# ---------------------------------------------------------------------------

def _iter_smali_text(collected=None):
    """Yield (relative_path, text) for app smali, best-effort.

    When *collected* (a list of (rel, text) produced by scan_smali_app_only) is
    provided, it is reused to avoid a second disk walk/read of the smali tree.
    """
    if collected is not None:
        yield from collected
        return
    for p in get_app_smali_files():
        try:
            yield str(p.relative_to(ROOT)), p.read_text(encoding='utf-8', errors='replace')
        except Exception:
            continue


def _iter_text_files(exts):
    """Yield (relative_path, text) for resource/config files with given extensions."""
    for base in [ROOT / 'res', ROOT / 'assets', ROOT]:
        if not base.exists():
            continue
        if base == ROOT:
            iterator = (p for p in base.iterdir() if p.is_file())
        else:
            iterator = base.rglob('*')
        for p in iterator:
            try:
                if p.is_file() and p.suffix.lower() in exts:
                    yield str(p.relative_to(ROOT)), p.read_text(encoding='utf-8', errors='replace')
            except Exception:
                continue


def _grep(haystack, needle):
    return needle in haystack


def scan_mastg_v2_android(smali_texts=None):
    """Static checks for MASTG v2 Android test cases not covered before.

    Findings are grouped per MASTG-TEST id. Only genuine signals raise a finding;
    absence-of-control checks are reported as Info/Low so they read as testable
    observations rather than false positives.

    *smali_texts* is the list of (rel, text) already collected by
    scan_smali_app_only(); when provided it is reused to avoid re-reading the
    smali tree.
    """
    print('Running MASTG v2 additional Android checks...')
    manifest = ''
    try:
        manifest = (ROOT / 'AndroidManifest.xml').read_text(encoding='utf-8', errors='replace')
    except Exception:
        pass

    # Accumulators
    weak_key_sizes = set()            # 0208
    insecure_rng = set()              # 0205
    strictmode = set()                # 0265
    deserialization = set()           # 0337
    pendingintent_unsafe = set()      # 0381
    implicit_intent = set()           # 0372 / 0374 / 0375
    updater = set()                   # 0392
    safebrowsing = set()              # 0399
    webview_debug = set()             # 0227
    custom_trust = set()              # 0234 / 0283
    trust_bypass_strong = set()       # 0234 / 0283 (empty checkServerTrusted body)
    ssl_error_proceed = set()         # 0284
    provider_installer = set()        # 0295
    notification_vis = set()          # 0315
    webview_cleanup = set()           # 0320 / 0400
    keystore_purpose = set()          # 0307 / 0308
    biometric_cryptoobject = set()    # 0329
    auth_no_action = set()            # 0329
    accessibility_data = set()        # 0404
    flag_secure = set()               # 0291
    screen_capture = set()
    priv_sdk = set()                  # 0319
    provider_export = set()           # 0357 / 0356
    app_link_verified = set()         # 0393

    for rel, text in _iter_smali_text(smali_texts):
        # 0208 Insufficient key sizes (DES/3DES/RC4)
        if 'Cipher;->getInstance' in text or 'MessageDigest;->getInstance' in text:
            up = text.upper()
            for weak in ('"DES"', '"DESEDE"', '3DES', '"RC4"', 'DES/ECB'):
                if weak in up:
                    weak_key_sizes.add(weak.strip('"'))
        # 0205 non-random sources
        if 'Ljava/util/Random;-><init>' in text or 'Ljava/lang/Math;->random' in text:
            insecure_rng.add('java.util.Random / Math.random')
        if 'SecureRandom;->setSeed' in text:
            insecure_rng.add('SecureRandom.setSeed (fixed seed risk)')
        # 0265 StrictMode APIs
        for tok in ('Landroid/os/StrictMode;->', 'setThreadPolicy', 'setVmPolicy',
                    'detectAll', 'penaltyLog'):
            if tok in text:
                strictmode.add(tok)
        # 0337 object deserialization
        for tok in ('Ljava/io/ObjectInputStream;->readObject',
                    'Ljava/io/ObjectInputStream;-><init>',
                    'Ljava/io/Serializable;'):
            if tok in text:
                deserialization.add(tok)
        # 0381 insecure PendingIntent (implicit / missing FLAG_IMMUTABLE)
        if 'Landroid/app/PendingIntent;->get' in text:
            if 'FLAG_IMMUTABLE' not in text:
                pendingintent_unsafe.add(rel)
        # 0372/0374/0375 implicit intents
        if 'Landroid/content/Intent;-><init>(' in text and 'setPackage' not in text and 'setComponent' not in text:
            implicit_intent.add(rel)
        # 0392 enforced updating APIs
        for tok in ('AppUpdateManager', 'immediateUpdate', 'flexibleUpdate', 'InstallStatus'):
            if tok in text:
                updater.add(tok)
        # 0399 SafeBrowsing / WebView file access
        for tok in ('setSafeBrowsingEnabled', 'setAllowFileAccessFromFileURLs',
                    'setAllowUniversalAccessFromFileURLs'):
            if tok in text:
                safebrowsing.add(tok)
        # 0227 WebView debugging
        if 'setWebContentsDebuggingEnabled' in text:
            webview_debug.add('setWebContentsDebuggingEnabled')
        # 0234/0283 custom trust manager / hostname verifier bypass.
        # NOTE: onReceivedSslError is NOT a trust-bypass indicator by itself; it is
        # handled separately as MASTG-TEST-0284 (V2-A11). Only count genuine bypass
        # tokens here, and treat bare checkServerTrusted presence as informational
        # (it is legitimate unless the implementation is empty/permissive).
        for tok in ('ALLOW_ALL_HOSTNAME_VERIFIER', 'setHostnameVerifier',
                    'X509TrustManager', 'checkServerTrusted'):
            if tok in text:
                custom_trust.add(tok)
        # Stronger signal: an explicitly empty TrustManager check body.
        if ('checkServerTrusted' in text and re.search(r'checkServerTrusted[^}]{0,80}\{\s*(return-void|\.locals)', text)):
            trust_bypass_strong.add(rel)
        # 0284 SSL error proceed() in WebView
        if 'onReceivedSslError' in text and 'proceed' in text:
            ssl_error_proceed.add(rel)
        # 0295 ProviderInstaller / GMS security provider
        for tok in ('ProviderInstaller', 'installIfNeeded', 'GoogleApiAvailability'):
            if tok in text:
                provider_installer.add(tok)
        # 0315 notification visibility / public version
        for tok in ('setVisibility', 'VISIBILITY_PRIVATE', 'VISIBILITY_SECRET',
                    'setPublicVersion', 'setContentText'):
            if tok in text:
                notification_vis.add(tok)
        # 0320/0400 WebView shouldOverrideUrlLoading / cleanup
        for tok in ('shouldOverrideUrlLoading', 'clearCache', 'clearHistory',
                    'loadUrl'):
            if tok in text:
                webview_cleanup.add(tok)
        # 0307/0308 keystore purposes
        for tok in ('PURPOSE_ENCRYPT', 'PURPOSE_DECRYPT', 'PURPOSE_SIGN', 'PURPOSE_VERIFY'):
            if tok in text:
                keystore_purpose.add(tok)
        # 0329 biometric without CryptoObject / auth without user action
        if 'BiometricPrompt' in text or 'FingerprintManager' in text:
            if 'CryptoObject' in text:
                biometric_cryptoobject.add(rel)
            if 'authenticate' in text and 'CryptoObject' not in text:
                auth_no_action.add(rel)
        # 0404 accessibility data sensitivity
        for tok in ('importantForAccessibility', 'setAccessibilityDataSensitive',
                    'accessibilityDataSensitive', 'AccessibilityService'):
            if tok in text:
                accessibility_data.add(tok)
        # 0291 FLAG_SECURE screen capture prevention
        for tok in ('FLAG_SECURE', 'setRecentsScreenshotEnabled', 'setSecure',
                    'setFlags'):
            if tok in text:
                flag_secure.add(tok)
                screen_capture.add(tok)
        # 0319 privacy SDKs
        for tok in ('firebase', 'appsflyer', 'adjust', 'branch', 'amplitude',
                    'mixpanel', 'crashlytics', 'webengage', 'clevertap'):
            if tok.lower() in text.lower():
                priv_sdk.add(tok)
        # 0357/0356 content provider access
        for tok in ('ContentResolver;->openFile', 'ContentResolver;->openInputStream',
                    'ContentProvider'):
            if tok in text:
                provider_export.add(tok)
        # 0393 verified app links
        for tok in ('autoVerify', 'setPackage', 'AppLinks'):
            if tok in text:
                app_link_verified.add(tok)

    # Manifest-based: providers exported, app links
    for m in re.finditer(r'<provider\s+[^>]*android:exported="true"[^>]*>', manifest, re.DOTALL):
        provider_export.add('exported provider in manifest')
    if 'android:autoVerify="true"' in manifest:
        app_link_verified.add('android:autoVerify="true"')

    # --- Emit findings per MASTG-TEST ---
    if weak_key_sizes:
        add_finding('V2-A01', 'Weak/insecure cipher or hash primitives (DES/3DES/RC4/ECB)',
                    'High', 'Cryptography', 'MASTG-TEST-0208 / MASVS-CRYPTO-1',
                    'smali*/', f'Weak primitives: {", ".join(sorted(weak_key_sizes))}',
                    'Use AES-GCM/ChaCha20 and SHA-256+; never DES/RC4/ECB.')

    if insecure_rng:
        add_finding('V2-A02', 'Non-random / weakly-seeded random source',
                    'High', 'Cryptography', 'MASTG-TEST-0205 / MASVS-CRYPTO-1',
                    'smali*/', '; '.join(sorted(insecure_rng)),
                    'Use java.security.SecureRandom; never seed it with a constant/clock.')

    if strictmode:
        add_finding('V2-A03', 'StrictMode / verbose diagnostics APIs present',
                    'Low', 'Resilience', 'MASTG-TEST-0265 / MASVS-RESILIENCE-1',
                    'smali*/', f'StrictMode tokens: {", ".join(sorted(strictmode))}',
                    'Ensure StrictMode/logging is disabled in release builds.')

    if deserialization:
        add_finding('V2-A04', 'Object deserialization of potentially untrusted data',
                    'Medium', 'Code Quality', 'MASTG-TEST-0337 / MASVS-CODE-1',
                    'smali*/', f'Deserialization tokens: {", ".join(sorted(deserialization))}',
                    'Validate class types on deserialization or use safe parsers (JSON).')

    if pendingintent_unsafe:
        add_finding('V2-A05', 'PendingIntent created without FLAG_IMMUTABLE',
                    'Medium', 'Platform', 'MASTG-TEST-0381 / MASVS-PLATFORM-1',
                    sorted(pendingintent_unsafe)[:10],
                    'PendingIntent.get*() without FLAG_IMMUTABLE/FLAG_MUTABLE.',
                    'Use FLAG_IMMUTABLE and an explicit component.')

    if implicit_intent:
        add_finding('V2-A06', 'Implicit intents used for internal communication',
                    'Medium', 'Code Quality', 'MASTG-TEST-0372 / 0374 / 0375 / MASVS-CODE-1',
                    sorted(implicit_intent)[:10],
                    'Intent constructed without setPackage()/setComponent().',
                    'Use explicit intents and validate returned data; avoid sensitive extras.')

    if updater:
        add_finding('V2-A07', 'In-app update API detected',
                    'Info', 'Code Quality', 'MASTG-TEST-0392 / MASVS-CODE-1',
                    'smali*/', f'Update API tokens: {", ".join(sorted(updater))}',
                    'Verify the update is actually enforced and cannot be bypassed.')

    if safebrowsing:
        add_finding('V2-A08', 'WebView SafeBrowsing / file access configuration',
                    'Medium', 'Code Quality', 'MASTG-TEST-0399 / MASVS-CODE-1',
                    'smali*/', f'WebView tokens: {", ".join(sorted(safebrowsing))}',
                    'Keep SafeBrowsing enabled and never enable file/universal access from file URLs.')

    if webview_debug:
        add_finding('V2-A09', 'WebView debugging enabled',
                    'High', 'Resilience', 'MASTG-TEST-0227 / MASVS-RESILIENCE-1',
                    'smali*/', 'setWebContentsDebuggingEnabled found in app code.',
                    'Never enable WebView debugging in release builds.')

    strong_trust = trust_bypass_strong or any(
        t in custom_trust for t in ('ALLOW_ALL_HOSTNAME_VERIFIER', 'setHostnameVerifier'))
    if strong_trust:
        add_finding('V2-A10', 'Custom TrustManager / hostname-verifier bypass',
                    'High', 'Network', 'MASTG-TEST-0234 / 0283 / MASVS-NETWORK-1',
                    'smali*/',
                    f'Bypass tokens: {", ".join(sorted(custom_trust))}'
                    + (f'; empty checkServerTrusted body in {len(trust_bypass_strong)} file(s)' if trust_bypass_strong else ''),
                    'Do not override certificate/hostname validation; use system trust + pinning.')
    elif custom_trust:
        # X509TrustManager/checkServerTrusted present but not clearly bypassed: review.
        add_finding('V2-A10', 'Custom TrustManager referenced (verify it validates the chain)',
                    'Low', 'Network', 'MASTG-TEST-0234 / 0283 / MASVS-NETWORK-1',
                    'smali*/', f'Custom trust tokens: {", ".join(sorted(custom_trust))}',
                    'Manually confirm checkServerTrusted throws on invalid chains (no empty/permissive body).')

    if ssl_error_proceed:
        add_finding('V2-A11', 'WebView SSL error handler calls proceed()',
                    'High', 'Network', 'MASTG-TEST-0284 / MASVS-NETWORK-1',
                    sorted(ssl_error_proceed)[:10],
                    'onReceivedSslError calls proceed() — accepts invalid certificates.',
                    'Call handler.cancel() instead of proceed().')

    if provider_installer:
        add_finding('V2-A12', 'GMS ProviderInstaller security provider update',
                    'Low', 'Network', 'MASTG-TEST-0295 / MASVS-NETWORK-1',
                    'smali*/', f'Provider tokens: {", ".join(sorted(provider_installer))}',
                    'Confirm ProviderInstaller.installIfNeeded() is used on old API levels.',
                    confidence='low')

    if notification_vis:
        add_finding('V2-A13', 'Notification content/visibility handling in code',
                    'Low', 'Platform', 'MASTG-TEST-0315 / MASVS-PLATFORM-1',
                    'smali*/', f'Notification tokens: {", ".join(sorted(notification_vis))}',
                    'Use VISIBILITY_PRIVATE/SECRET and setPublicVersion() for sensitive notifications.',
                    confidence='low')

    if webview_cleanup:
        add_finding('V2-A14', 'WebView URL handling / cleanup APIs present',
                    'Low', 'Platform', 'MASTG-TEST-0320 / 0400 / MASVS-PLATFORM-1',
                    'smali*/', f'WebView tokens: {", ".join(sorted(webview_cleanup))}',
                    'Validate loaded URLs and clear WebView state after sensitive flows.',
                    confidence='low')

    if keystore_purpose:
        add_finding('V2-A15', 'Keystore key purposes in use',
                    'Info', 'Cryptography', 'MASTG-TEST-0307 / 0308 / MASVS-CRYPTO-1',
                    'smali*/', f'Purposes: {", ".join(sorted(keystore_purpose))}',
                    'Ensure one key purpose per key; avoid multi-purpose key aliases.',
                    confidence='low')

    if biometric_cryptoobject:
        add_finding('V2-A16', 'Biometric authentication present (CryptoObject bound)',
                    'Good Practice', 'Authentication', 'MASTG-TEST-0329 / MASVS-AUTH-1',
                    sorted(biometric_cryptoobject)[:10],
                    'BiometricPrompt/FingerprintManager with CryptoObject referenced.',
                    'Confirm CryptoObject is required and key has setUserAuthenticationRequired(true).')
    if auth_no_action:
        add_finding('V2-A17', 'BiometricPrompt.authenticate() without CryptoObject (event-bound)',
                    'Medium', 'Authentication', 'MASTG-TEST-0329 / MASVS-AUTH-1',
                    sorted(auth_no_action)[:10],
                    'authenticate() called without CryptoObject — auth is event-bound only.',
                    'Tie authentication to a Keystore CryptoObject.',
                    confidence='high')

    if accessibility_data:
        add_finding('V2-A18', 'Accessibility data-sensitivity APIs referenced',
                    'Low', 'Platform', 'MASTG-TEST-0404 / MASVS-PLATFORM-1',
                    'smali*/', f'Accessibility tokens: {", ".join(sorted(accessibility_data))}',
                    'Mark credential/OTP/balance views setAccessibilityDataSensitive or importantForAccessibility="no".',
                    confidence='low')

    if flag_secure:
        add_finding('V2-A19', 'Screen-capture protection APIs referenced (FLAG_SECURE)',
                    'Info', 'Platform', 'MASTG-TEST-0291 / 0289 / MASVS-PLATFORM-1',
                    'smali*/', f'Screen protection tokens: {", ".join(sorted(flag_secure))}',
                    'Confirm FLAG_SECURE / setRecentsScreenshotEnabled is applied to sensitive screens.',
                    confidence='low')
    else:
        # Only meaningful for manifest-reviewable apps without the flag anywhere.
        pass

    if priv_sdk:
        add_finding('V2-A20', 'Third-party SDKs known to handle sensitive data',
                    'Low', 'Privacy', 'MASTG-TEST-0319 / 0206 / MASVS-PRIVACY-1',
                    'smali*/', f'SDK tokens: {", ".join(sorted(priv_sdk))}',
                    'Review SDKs for PII egress; confirm data minimization and consent.')

    if provider_export:
        add_finding('V2-A21', 'Content provider access / exported provider surface',
                    'Medium', 'Platform', 'MASTG-TEST-0357 / 0356 / MASVS-PLATFORM-1',
                    'smali*/ + AndroidManifest.xml', f'Provider tokens: {", ".join(sorted(provider_export))}',
                    'Restrict exported providers with permissions and validate incoming URIs.')

    if app_link_verified:
        add_finding('V2-A22', 'App link / verified intent handling',
                    'Info', 'Platform', 'MASTG-TEST-0393 / MASVS-PLATFORM-1',
                    'smali*/ + AndroidManifest.xml', f'App link tokens: {", ".join(sorted(app_link_verified))}',
                    'Enable android:autoVerify="true" for HTTPS app links and validate deep-link input.')

    # Platform-version / API-level check (0245) and signature checks (0224/0225)
    m_sdk = re.search(r'android:minSdkVersion="(\d+)"', manifest)
    t_sdk = re.search(r'android:targetSdkVersion="(\d+)"', manifest)
    if m_sdk:
        min_sdk = int(m_sdk.group(1))
        if min_sdk < 24:
            add_finding('V2-A23', 'Low minSdkVersion (<24) weakens platform protections',
                        'Medium', 'Code Quality', 'MASTG-TEST-0245 / 0295 / MASVS-CODE-1',
                        'AndroidManifest.xml',
                        f'minSdkVersion={min_sdk}, targetSdkVersion={t_sdk.group(1) if t_sdk else "?"}',
                        'Raise minSdkVersion to >=24 to use modern TLS/crypto and updates.')

    # APK signature checks (0224/0225) via apksigner/keytool if available (best-effort).
    scan_apk_signature()



def _resolve_apktool() -> str:
    """Return a runnable apktool command (resolves apktool.bat on Windows)."""
    for name in ('apktool', 'apktool.bat', 'apktool.cmd'):
        found = shutil.which(name)
        if found:
            return found
    return 'apktool'


def _extract_apk(apk_path: pathlib.Path, out_dir: pathlib.Path) -> pathlib.Path:
    """Extract an APK using apktool to a deterministic sub-directory."""
    extracted_dir = out_dir / 'extracted'
    if extracted_dir.exists():
        shutil.rmtree(extracted_dir, ignore_errors=True)
    extracted_dir.mkdir(parents=True, exist_ok=True)
    cmd = [_resolve_apktool(), 'd', '-f', '-o', str(extracted_dir), str(apk_path)]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if result.returncode != 0:
        raise RuntimeError(f'apktool extraction failed: {result.stderr}')
    return extracted_dir


def _read_package_name() -> str:
    """Read the package name from AndroidManifest.xml."""
    manifest_path = ROOT / 'AndroidManifest.xml'
    if not manifest_path.exists():
        return 'unknown'
    try:
        text = manifest_path.read_text(encoding='utf-8', errors='replace')
        match = re.search(r'package="([^"]+)"', text)
        if match:
            return match.group(1)
    except Exception:
        pass
    return 'unknown'


def generate_reports(apk_path: pathlib.Path | None = None):
    print('Generating reports...')
    findings_data = REPORT_DIR / 'android_findings_data.json'
    findings_data.write_text(json.dumps(findings, indent=2), encoding='utf-8')

    package = _read_package_name()
    target = str(apk_path) if apk_path else str(ROOT)
    md = []
    md.append('# Android Static Security Assessment Report')
    md.append('')
    md.append(f'**Target:** `{target}`')
    md.append(f'**Package:** `{package}`')
    md.append(f'**Scope:** Static-only / OWASP MASTG-aligned')
    md.append(f'**Generated:** {datetime.now(timezone.utc).isoformat()} UTC')
    md.append('')
    md.append(f'**Total findings:** {len(findings)}')
    md.append('')

    sev_order = {'Critical': 0, 'High': 1, 'Medium': 2, 'Low': 3, 'Info': 4, 'Good Practice': 5}
    for f in sorted(findings, key=lambda x: (sev_order.get(x['severity'], 99), x['id'])):
        md.append(f"### {f['id']}: {f['title']}")
        md.append(f"**Severity:** {f['severity']} | **Category:** {f['category']} | **MASTG:** {f['mastg']} | **Confidence:** {f.get('confidence', 'medium')}")
        md.append('')
        md.append('**Impacted paths:**')
        for p in f['impacted_paths']:
            md.append(f'- `{p}`')
        md.append('')
        md.append(f"**Evidence:** {f['evidence']}")
        md.append('')
        md.append(f"**Recommendation:** {f['recommendation']}")
        md.append('')

    (REPORT_DIR / 'Android_Security_Assessment_Report.md').write_text('\n'.join(md), encoding='utf-8')

    csv_path = REPORT_DIR / 'Android_Security_Assessment_Findings.csv'
    import csv
    with csv_path.open('w', newline='', encoding='utf-8') as cf:
        writer = csv.writer(cf)
        writer.writerow(['ID', 'Title', 'Severity', 'Confidence', 'Category', 'MASTG', 'Impacted Paths', 'Evidence', 'Recommendation'])
        for f in findings:
            writer.writerow([f['id'], f['title'], f['severity'], f.get('confidence', 'medium'), f['category'], f['mastg'],
                             '; '.join(f['impacted_paths']), f['evidence'], f['recommendation']])

    print(f'Wrote {findings_data}')
    print(f'Wrote {REPORT_DIR / "Android_Security_Assessment_Report.md"}')
    print(f'Wrote {csv_path}')


def main():
    global ROOT, REPORT_DIR
    parser = argparse.ArgumentParser(
        description='Static Android APK analyzer aligned with OWASP MASTG.',
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        '--apk',
        type=pathlib.Path,
        help='Path to the APK file to analyze (will be extracted with apktool).',
    )
    group.add_argument(
        '--extracted-dir',
        type=pathlib.Path,
        help='Path to an already apktool-extracted APK directory.',
    )
    parser.add_argument(
        '--out-dir',
        type=pathlib.Path,
        default=DEFAULT_REPORT_DIR,
        help='Directory for generated reports and the secrets evidence JSON.',
    )
    parser.add_argument(
        '--timeout-smali',
        type=int,
        default=0,
        help='Optional per-file timeout in seconds for smali scanning (0 = no timeout).',
    )
    parser.add_argument(
        '--skip-smali',
        action='store_true',
        help='Skip the slow smali-code scan (manifest/resources/native/JS scans still run).',
    )
    args = parser.parse_args()

    apk_path: pathlib.Path | None = None
    if args.apk:
        apk_path = args.apk.resolve()
        if not apk_path.exists():
            print(f'[!] APK not found: {apk_path}', file=sys.stderr)
            return 1
        REPORT_DIR = args.out_dir.resolve()
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        print(f'Extracting {apk_path} with apktool...')
        ROOT = _extract_apk(apk_path, REPORT_DIR)
    else:
        ROOT = args.extracted_dir.resolve()
        REPORT_DIR = args.out_dir.resolve()
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        if not (ROOT / 'AndroidManifest.xml').exists():
            print(f'[!] AndroidManifest.xml not found in {ROOT}; is this an apktool extraction?', file=sys.stderr)
            return 1

    analyze_manifest()
    smali_texts = None
    if not args.skip_smali:
        smali_texts = scan_smali_app_only()
    else:
        print('Skipping smali scan (--skip-smali).')
    scan_resources()
    scan_native_libs()
    scan_js_bundle()
    globals()['_APK_PATH'] = apk_path
    scan_mastg_v2_android(smali_texts)
    generate_reports(apk_path)
    print(f'\nTotal findings: {len(findings)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
