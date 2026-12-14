---
name: mobile-security
description: iOS and Android mobile application security testing using OWASP MASTG. Use when asked to analyse an IPA/APK, convert Android pentest guides to iOS, write mobile static-analysis tooling, or plan MASTG-aligned mobile assessments. Includes Windows/Python static iOS and Android APK analysers, a bash secrets scanner for extracted IPAs, a report generator for Markdown/CSV/Excel/PDF findings, MobSF/Beetle integration, an end-to-end pipeline, and MobSF+Frida dynamic analysis for Android APKs with an SSL certificate-pinning bypass module.
version: 1.6.1
type: skill
category: security
tags:
  - mobile
  - ios
  - ipa
  - android
  - apk
  - mastg
  - static-analysis
  - reverse-engineering
  - windows
operations:
  - id: ios-static-guide
    file: ref/OWASP_MASTG_iOS_IPA_Static_Pentest_Guide_Windows.md
    summary: Static-only iOS IPA pentest guide with Windows and Python commands
  - id: android-static-guide
    file: ref/OWASP_MASTG_Android_APK_Static_Pentest_Guide_Windows.md
    summary: Static-only Android APK pentest guide with Windows, apktool, and Python commands
  - id: ios-static-scanner
    file: tools/ios_ipa_static_scanner.py
    summary: Python static analyser for iOS .ipa archives (Windows-compatible, no jailbreak)
  - id: ios-secrets-scan
    file: tools/ios_secrets_scan.sh
    summary: Bash secrets scanner for extracted iOS .app bundles (macOS/Linux, pattern-based grep/strings)
  - id: android-static-scanner
    file: tools/android_apk_static_scanner.py
    summary: Python static analyser for Android .apk archives (Windows-compatible, apktool-based)
  - id: api-key-exploit-guide
    file: ref/Hardcoded_API_Key_Exploitation_Tests.md
    summary: Manual/automated tests to verify whether extracted API keys, OAuth, and Basic-Auth secrets are usable
  - id: api-key-exploit-script
    file: tools/react_native_config_exploit_poc.py
    summary: Automated POC for Maps/OAuth/Basic-Auth secret exploitability with Excel report
  - id: generate-findings-reports
    file: tools/generate_findings_reports.py
    summary: Generate Markdown, CSV, Excel, and PDF reports from a structured findings JSON file
  - id: android-dynamic-analyzer
    file: tools/android_dynamic_analyzer.py
    summary: Standalone MobSF-free Android dynamic analyzer (Frida) with URL/TLS/storage/IPC hooks, exported-activity tester, and optional SSL pinning bypass
  - id: android-dynamic-hooks
    file: tools/android_dynamic_hooks.js
    summary: Frida instrumentation payload used by android_dynamic_analyzer.py (Java bridge hooks plus native libc DNS/connect fallback)
  - id: drozer-analyzer
    file: tools/drozer_analyzer.py
    summary: Drozer-based Android IPC/attack-surface analyzer (exported activities/providers/services, manifest + dumpsys metadata) producing MASTG-aligned findings
  - id: ssl-pinning-bypass
    file: tools/ssl_pinning_bypass.js
    summary: Frida 17-safe TLS certificate-pinning bypass module (Conscrypt, SSLContext, OkHttp, TrustKit, WebView, exception auto-patcher) emitting structured bypass events
  - id: ssl-pinning-bypass-guide
    file: ref/Android_Dynamic_SSL_Pinning_Bypass.md
    summary: Field guide for Android SSL pinning bypass with Frida — Frida 17 migration, hook coverage, emulator pitfalls (VideoRenderQualityTracker, spawn/setArgV0), proxy setup, verdict semantics
  - id: mobsf-static-scan
    file: tools/mobsf_scanner.py
    summary: Automate MobSF static and/or dynamic analysis for APK/IPA, start the local server if needed, and fetch JSON/PDF reports
  - id: jadx-decompile
    file: tools/jadx_decompile.py
    summary: Decompile an Android APK to Java sources and resources with jadx
  - id: mobsf-mastg-mapper
    file: tools/mobsf_mastg_mapper.py
    summary: Map a MobSF static JSON report to OWASP MASTG test cases and optionally verify file references against jadx output
  - id: mobsf-dynamic-mastg-mapper
    file: tools/mobsf_dynamic_mastg_mapper.py
    summary: Map a MobSF dynamic JSON report (URLs, domains, files, TLS tests, trackers, API monitor, Frida logs) to OWASP MASTG test cases
  - id: mobsf-mastg-reference
    file: ref/MobSF_to_MASTG_Mapping.md
    summary: Reference table mapping MobSF findings to OWASP MASTG test IDs
  - id: beetle-static-scan
    file: tools/beetle_scanner.py
    summary: Automate Beetle static analysis for APK/IPA, start the Docker Compose stack if needed, and fetch JSON/SARIF/PDF reports
  - id: beetle-mastg-mapper
    file: tools/beetle_mastg_mapper.py
    summary: Map a Beetle findings JSON to OWASP MASTG test cases and optionally verify file references against jadx output
  - id: mobsf-beetle-comparison
    file: tools/compare_mobsf_beetle.py
    summary: Compare MobSF and Beetle findings grouped by OWASP MASTG test ID
  - id: generate-checklist-report
    file: tools/generate_checklist_report.py
    summary: Build a MASVS/MSTG checklist-aligned final Excel report with MobSF, Beetle, dynamic, and manual-check columns plus code snippets
  - id: mobile-assessment-pipeline
    file: tools/mobile_assessment_pipeline.py
    summary: End-to-end pipeline that runs MobSF, Beetle, jadx, both MASTG mappers, the cross-tool comparison, and an optional checklist-aligned Excel report
---

# Mobile Security Skill

Provides MASTG-aligned mobile application security testing workflows and reusable artifacts.

> **First-time setup:** read `PREREQUISITES.md` for the full checklist, then run `setup_environment.ps1` to verify (and optionally install) the required tools.

## Coverage

* **iOS static analysis** from a Windows host:
  * Extract and inspect `.ipa` bundles
  * Parse `Info.plist`, entitlements, embedded provisioning profile, Mach-O headers
  * Search for insecure storage, hardcoded secrets, weak cryptography, ATS bypasses, WebView/JS bridge exposure, jailbreak/anti-debug symbols, and third-party libraries
* **Android static analysis** from a Windows host:
  * Extract `.apk` with apktool
  * Inspect `AndroidManifest.xml`, `network_security_config.xml`, smali, resources/assets, and native libraries
  * Search for exported components, insecure storage, hardcoded secrets, weak cryptography, cleartext endpoints, WebView/JS bridge exposure, and anti-tamper/root symbols
* **Android → iOS test-case conversion** using the original MASTG card structure
* **Companion Windows/Python iOS scanner** that produces a Markdown findings report from an `.ipa`
* **Companion Windows/Python Android scanner** that produces a Markdown findings report from an `.apk` (apktool required)
* **Companion bash secrets scanner** that pattern-searches text and binary files inside an extracted iOS `.app` bundle for hardcoded keys, tokens, and passwords
* **Companion report generator** that converts a structured findings JSON into Markdown, CSV, Excel, and PDF deliverables
* **Companion hardcoded-secret exploitation tests** (manual curl + automated Python POC) for Google Maps keys, Google API keys, OAuth client credentials, and Apigee/Basic-Auth pairs extracted from mobile binaries
* **Companion Google API key verifier** (`tools/verify_google_api_keys.py`) that extracts every `AIza...` key from a MobSF report (or a supplied list) and classifies each one as `live_unrestricted`, `live_restricted`, `app_restricted`, `api_not_enabled`, or `revoked` by sending a bounded set of probes (max 4 per key). Emits a Markdown/JSON matrix plus an `api_key_evidence.json` drop-in for the checklist report. Has `--no-network` / `--dry-run` modes. Runs automatically inside the pipeline unless `--no-api-key-verify` is passed.
* **Companion react-native-config extractor** (`tools/extract_react_native_config.py`) that reads the `Frameworks/react_native_config.framework/react_native_config` Mach-O binary inside an IPA and reconstructs the plaintext `.env` block as readable `KEY=value` text. React Native Config compiles the entire `.env` — API keys, OAuth client secrets, MIGS/payment access codes, APM keys, backend URLs — into the framework binary as NUL-separated ASCII strings, so this is a high-value secret source. Runs automatically inside the pipeline for IPAs unless `--no-rnc-extract` is passed.
  * **Standalone Android dynamic analysis (no MobSF)** with Frida: URL/DNS/connect capture, TLS negotiation events, storage and IPC hooks, crypto API monitoring, native fallbacks when the Java bridge is absent, and an exported-activity tester
  * **SSL/TLS certificate-pinning bypass** for dynamic testing: a Frida 17-safe hook module (`--ssl-bypass`) that neutralises Conscrypt `TrustManagerImpl`, `SSLContext.init`, OkHttp `CertificatePinner`, hostname verifiers, TrustKit/Appmattus/Netty/IBM pinning, and WebView SSL errors, plus a stack-walking auto-patcher for obfuscated pinning. Results are reported as an `ssl_bypass` verdict aligned to MASTG-NETWORK-4
  * **Companion MobSF static + dynamic-analysis automation** that uploads an APK/IPA to a local MobSF server, runs static analysis, optionally runs dynamic analysis (activity/TLS/Frida) on a rooted Android emulator, and downloads JSON/PDF reports
 * **Companion jadx decompilation helper** that produces a readable Java/XML source tree from an APK for manual finding validation
 * **Companion MobSF static → MASTG mapper** that cross-references MobSF findings with OWASP MASTG test cases and jadx-decompiled source locations
 * **Companion MobSF dynamic → MASTG mapper** that cross-references runtime findings (URLs, files, TLS tests, trackers, Frida logs, API monitor) with OWASP MASTG test cases
 * **Companion Beetle static-analysis automation** that uploads an APK/IPA to a local Beetle Docker instance, starts the stack if it is down, triggers the scan, and downloads JSON/SARIF/PDF reports
 * **Companion Beetle → MASTG mapper** that cross-references Beetle findings with OWASP MASTG test cases and jadx-decompiled source locations
 * **Companion MobSF vs Beetle comparison** that normalizes both reports and highlights common, MobSF-only, and Beetle-only MASTG coverage
  * **Companion MASVS checklist-aligned final Excel report** with an Executive Summary dashboard, a severity-sorted Findings register, an Informational Findings reference sheet, a compact MASVS Compliance sheet, and a separate Not Tested Items sheet
 * **Companion end-to-end mobile assessment pipeline** that runs MobSF, Beetle, jadx, both MASTG mappers, the cross-tool comparison, and the checklist-aligned Excel report in one command

## When to use

* The user uploads or mentions an `.ipa` or `.apk` and asks for security analysis.
* The user asks to convert an Android MASTG guide to iOS, or vice versa.
* The user wants static mobile testing commands without jailbreaking a device or running Frida.
* The user asks for mobile reverse-engineering, mobile privacy checks, or MASTG-style test cards.

## Reference artifacts

| Artifact | Path | Purpose |
|---|---|---|
| Prerequisites checklist | `PREREQUISITES.md` | Complete list of tools, environment variables, and verification commands |
| Environment setup script | `setup_environment.ps1` | Windows helper that checks prerequisites and can bootstrap apktool/jadx |
| Python dependencies | `requirements.txt` | pip packages required by the scanners and report generators |
| Static iOS test guide | `ref/OWASP_MASTG_iOS_IPA_Static_Pentest_Guide_Windows.md` | One test card per MASTG ID with Windows/Python commands |
| iOS IPA scanner | `tools/ios_ipa_static_scanner.py` | Automated static checks and Markdown report generation |
| iOS secrets scanner | `tools/ios_secrets_scan.sh` | Pattern-based hardcoded-secrets scan for extracted `.app` bundles (text + `strings` on binaries) |
| Android APK scanner | `tools/android_apk_static_scanner.py` | Automated static checks and Markdown/CSV report generation from an `.apk` (requires apktool) |
| API-key exploitation guide | `ref/Hardcoded_API_Key_Exploitation_Tests.md` | Manual curl test cases for Maps keys, Google API keys, OAuth, and Basic-Auth secrets |
| Google API key verifier | `tools/verify_google_api_keys.py` | Extract `AIza...` keys from a MobSF report and classify each one as live/restricted/revoked using a bounded set of probes |
| API-key verification guide | `ref/Google_API_Key_Verification.md` | Verifier usage, curl fall-backs, classification table, Google Cloud remediation, with a synthetic worked example |
| react-native-config extractor | `tools/extract_react_native_config.py` | Reconstruct the plaintext `.env` block from the `react_native_config` Mach-O binary inside an IPA |
| API-key exploitation POC | `tools/react_native_config_exploit_poc.py` | Automated Maps/OAuth/Basic-Auth exploitability test with Excel output. For Google `AIza...` API keys prefer `verify_google_api_keys.py`; this POC covers Maps keys, OAuth grants, and Apigee/Basic-Auth pairs |
| Findings report generator | `tools/generate_findings_reports.py` | Convert structured findings JSON into Markdown, CSV, Excel, and PDF reports |
| Standalone dynamic analyzer | `tools/android_dynamic_analyzer.py` | MobSF-free Frida dynamic analysis with URL/TLS/storage/IPC hooks and optional `--ssl-bypass` |
| Android dynamic hooks | `tools/android_dynamic_hooks.js` | Frida instrumentation payload used by the standalone analyzer (Java bridge hooks + native libc DNS/connect fallback) |
| Drozer analyzer | `tools/drozer_analyzer.py` | Drozer-based Android IPC/attack-surface analysis (exported components, manifest + dumpsys metadata) with MASTG-aligned findings |
| SSL pinning bypass module | `tools/ssl_pinning_bypass.js` | Frida 17-safe certificate-pinning bypass hook module; emits structured `bypass` events |
| SSL pinning bypass guide | `ref/Android_Dynamic_SSL_Pinning_Bypass.md` | Field guide: Frida 17 migration, hook coverage, emulator pitfalls, proxy setup, verdict semantics |
| MobSF scanner | `tools/mobsf_scanner.py` | Automate MobSF upload, static/dynamic scan, JSON/PDF report retrieval for APK/IPA; auto-starts local MobSF if needed |
| jadx decompiler | `tools/jadx_decompile.py` | Decompile an Android APK to Java sources and XML resources using the local jadx executable |
| MobSF static → MASTG mapper | `tools/mobsf_mastg_mapper.py` | Map MobSF static JSON findings to OWASP MASTG test cases and verify file references in jadx output |
| MobSF dynamic → MASTG mapper | `tools/mobsf_dynamic_mastg_mapper.py` | Map MobSF dynamic JSON report findings (URLs, domains, files, TLS tests, trackers, API monitor, Frida logs) to OWASP MASTG test cases |
| MobSF → MASTG reference | `ref/MobSF_to_MASTG_Mapping.md` | Reference table mapping common MobSF rules to OWASP MASTG test IDs |
| Beetle static scanner | `tools/beetle_scanner.py` | Automate Beetle upload, scan, JSON/SARIF/PDF report retrieval for APK/IPA; auto-starts the Docker Compose stack if needed |
| Beetle → MASTG mapper | `tools/beetle_mastg_mapper.py` | Map Beetle findings JSON to OWASP MASTG test cases and verify file references in jadx output |
| MobSF vs Beetle comparison | `tools/compare_mobsf_beetle.py` | Compare MobSF and Beetle findings grouped by MASTG test ID |
| MASVS checklist-aligned report | `tools/generate_checklist_report.py` | Build a polished MASVS-aligned Excel workbook: Executive Summary, severity-sorted Findings register, Informational findings, compact Compliance sheet, and Not Tested Items sheet |
| MASTG/MASVS ID helpers | `tools/mastg_ids.py` | Bridge legacy `MSTG-XXX-N` and modern `MASVS-XXX-N` / `MASTG-TEST-NNNN` identifiers; v2-aware category resolution used by the report |
| MASTG v2 added-coverage reference | `ref/MASTG_v2_added_coverage.json` | The 60 MASTG v2 test cases added in the 2026-12 upgrade (id, title, MASVS control, platform, type) |
| Mobile assessment pipeline | `tools/mobile_assessment_pipeline.py` | End-to-end pipeline that runs MobSF, Beetle, jadx, both MASTG mappers, the comparison, and the checklist report |

## MASTG v2 coverage (2026-12 upgrade)

The static scanners and mappers were extended to cover **60 additional MASTG v2
test cases** that the original rule set did not address. Findings raised by these
checks are tagged with their modern `MASTG-TEST-NNNN / MASVS-XXX-N` identifiers,
and the mappers now emit `MASVS-XXX-N` (MASTG v2) instead of legacy `MSTG-XXX-N`.
The full list lives in `ref/MASTG_v2_added_coverage.json`; the authoritative step
guidance is the OWASP MASTG v2 Manual Test Guide.

**Android (`android_apk_static_scanner.py`, new `V2-A*` findings):**
- Crypto: weak primitives / insufficient key sizes (`MASTG-TEST-0208`), weak RNG (`0205`)
- Resilience: WebView debugging (`0227`), StrictMode APIs (`0265`), APK signature scheme/key size (`0224`/`0225`)
- Code: object deserialization (`0337`), implicit intents (`0372`/`0374`/`0375`), enforced-update APIs (`0392`), SafeBrowsing/file access (`0399`), low minSdk (`0245`)
- Network: custom TrustManager / hostname bypass (`0234`/`0283`), WebView SSL-error `proceed()` (`0284`), GMS ProviderInstaller (`0295`)
- Platform: PendingIntent without `FLAG_IMMUTABLE` (`0381`), notifications (`0315`), WebView cleanup (`0320`/`0400`), accessibility data sensitivity (`0404`), FLAG_SECURE (`0291`), content providers (`0357`/`0356`), app links (`0393`)
- Auth: biometric without `CryptoObject` (`0329`); Privacy: third-party SDKs (`0319`/`0206`)

**iOS (`ios_ipa_static_scanner.py`, new report sections 14–18):**
- Crypto key strength (`0209`/`0317`); ARC/PIE/stack-canary hardening (`0230`); code-signature format (`0220`)
- Pasteboard usage/expiry (`0276`/`0278`/`0279`); dependency/SBOM framework versions (`0273`/`0275`)
- ATS pinning (`0385`) and TLS protocol config (`0343`); custom keyboard restriction (`0389`/`0390`); enforced updating (`0383`); deserialization (`0386`); Universal Link validation (`0395`)

Both scanners still work unchanged for the legacy rule set; the new checks are
additive and default-on.


## MobSF static + dynamic analysis automation

Use `tools/mobsf_scanner.py` to run a local MobSF server against an APK or IPA.

### What it does

1. Validates the supplied file (APK/IPA).
2. Checks whether the MobSF REST API is reachable.
3. Starts the local MobSF server automatically if it is down by activating `venv\Scripts\activate` and then running `run.bat`.
4. Uploads the binary.
5. Triggers static analysis and downloads the JSON/PDF reports.
6. Optionally runs dynamic analysis on a connected/emulated Android device, including activity tests, TLS tests, and Frida instrumentation.
7. Optionally shuts down the server if the script started it.

### API key

The script obtains the MobSF REST API key in this order of precedence:

1. `--api-key` / `MOBSF_API_KEY` environment variable.
2. SHA-256 hash of the raw secret in `~/.MobSF/secret`.

The raw secret file is never printed or logged.

### Examples

```powershell
# Static scan of an APK using defaults (server at http://127.0.0.1:8000, reports in <workspace>\tmp\mobsf-reports)
python skills/mobile-security/tools/mobsf_scanner.py -f "C:\path\to\app.apk"

# Static scan of an IPA and keep the server running
python skills/mobile-security/tools/mobsf_scanner.py -f "C:\path\to\app.ipa"

# Static + dynamic scan on an Android emulator at 192.168.235.101:5555
python skills/mobile-security/tools/mobsf_scanner.py -f "C:\path\to\app.apk" --dynamic --dynamic-duration 60 --dynamic-activity-test --dynamic-tls-test --dynamic-frida

# Dynamic-only scan (avoids re-running static upload/scan when the APK is already on the server)
python skills/mobile-security/tools/mobsf_scanner.py -f "C:\path\to\app.apk" --skip-static --dynamic --dynamic-duration 60 --dynamic-tls-test --dynamic-frida

# Dynamic scan with only specific Frida default hooks and an auxiliary script
python skills/mobile-security/tools/mobsf_scanner.py -f "C:\path\to\app.apk" --dynamic --dynamic-frida --dynamic-frida-hooks "ssl_pinning_bypass,root_bypass" --dynamic-frida-aux "dump_clipboard" --dynamic-duration 45

# Custom output directory and skip PDF
python skills/mobile-security/tools/mobsf_scanner.py -f "C:\path\to\app.apk" -o "C:\MobSF_Reports" --no-pdf

# Do not auto-start the server; fail if it is not running
python skills/mobile-security/tools/mobsf_scanner.py -f "C:\path\to\app.apk" --no-auto-start

# Auto-start the server and shut it down when finished
python skills/mobile-security/tools/mobsf_scanner.py -f "C:\path\to\app.apk" --shutdown
```

### Dynamic analysis setup

* Configure the analyzer device in `~/.MobSF/config.py`: `ANALYZER_IDENTIFIER = '<host>:<adb_port>'` (e.g. `192.168.235.101:5555`).
* The device/emulator must be rooted/writable so MobSF can install its instrumentation.
* Use a Genymotion Android emulator if the Android Studio emulator fails due to dm-verity or adb offline issues.
* Dynamic reports are saved as `<app>_<hash>_dynamic.json`; Frida artifacts are saved as `<app>_<hash>_frida.json`.
* Default Frida hooks: `ssl_pinning_bypass`, `debugger_check_bypass`, `root_bypass`, `api_monitor`.
* Auxiliary scripts can be found under `mobsf/DynamicAnalyzer/tools/frida_scripts/android/auxiliary/` in the MobSF source tree.

### Environment variables

| Variable | Description |
|---|---|
| `MOBSF_SERVER_URL` | MobSF base URL (default: `http://127.0.0.1:8000`) |
| `MOBSF_DIR` | Path to the local MobSF installation (default: `Mobile-Security-Framework-MobSF`; set this env var or pass `-m` to point at your install) |
| `MOBSF_OUTPUT_DIR` | Directory for downloaded reports (default: `<workspace>\tmp\mobsf-reports`) |
| `MOBSF_API_KEY` | MobSF REST API key (optional; derived from `~/.MobSF/secret` if omitted) |
| `MOBSF_START_TIMEOUT` | Seconds to wait for the server to become ready (default: `120`) |
| `MOBSF_SCAN_TIMEOUT` | Seconds to wait for the static analysis to complete (default: `600`) |
| `MOBSF_DYNAMIC_START_TIMEOUT` | Seconds to wait for dynamic analysis to start (default: `120`) |
| `MOBSF_DYNAMIC_STOP_TIMEOUT` | Seconds to wait for dynamic analysis to stop (default: `120`) |
| `MOBSF_ACTIVITY_TEST_TIMEOUT` | Seconds to wait for the activity tester (default: `600`) |
| `MOBSF_TLS_TEST_TIMEOUT` | Seconds to wait for TLS tests (default: `300`) |
| `MOBSF_FRIDA_TIMEOUT` | Seconds to wait for Frida instrument/api-monitor/logs calls (default: `120`) |

## Standalone Android dynamic analysis and SSL pinning bypass

Use `tools/android_dynamic_analyzer.py` to run an APK under Frida on a rooted
device/emulator without MobSF. It hooks URL/DNS/connect, TLS, storage, IPC, and
crypto APIs, optionally exercises exported activities, and writes a JSON report
whose schema feeds `tools/mobsf_dynamic_mastg_mapper.py`.

Pass `--ssl-bypass` to install `tools/ssl_pinning_bypass.js` alongside the agent.
The module neutralises certificate pinning so pinned HTTPS traffic reaches an
interception proxy, and reports what it bypassed under the `ssl_bypass` key.

### What the bypass covers

| Layer | Hooks |
|---|---|
| Conscrypt (Android 7+) | `TrustManagerImpl.checkTrustedRecursive`, `checkServerTrusted`, `verifyChain` |
| JSSE | `SSLContext.init` (TrustManager replacement), `HttpsURLConnection` hostname verifiers |
| OkHttp | `CertificatePinner.check`, `check$okhttp`, `internal.tls.OkHostnameVerifier` |
| Third party | TrustKit, Appmattus CT, Netty fingerprint pinning, IBM MobileFirst/Worklight |
| WebView | `WebViewClient.onReceivedSslError` → `proceed()` |
| Obfuscated pinning | `SSLPeerUnverifiedException` stack-walking auto-patcher |

### Examples

```powershell
# Dynamic analysis with SSL pinning bypass (spawn mode, 60s)
python skills/mobile-security/tools/android_dynamic_analyzer.py `
  -f "C:\path\to\app.apk" --ssl-bypass --spawn --duration 60

# Push and start frida-server automatically from a matching binary
python skills/mobile-security/tools/android_dynamic_analyzer.py `
  -f "C:\path\to\app.apk" --ssl-bypass `
  --frida-server "frida-server-17.23.3-android-x86_64"

# Attach to an already-running install (use on API 36/37 images where spawn is broken)
python skills/mobile-security/tools/android_dynamic_analyzer.py `
  -f "C:\path\to\app.apk" --ssl-bypass --no-install --duration 60

# Dynamic analysis plus exported-activity testing, no install
python skills/mobile-security/tools/android_dynamic_analyzer.py `
  -f "C:\path\to\app.apk" --ssl-bypass --no-install --activity-test --duration 90
```

### Reading the `ssl_bypass` verdict

| Verdict | Meaning | Next step |
|---|---|---|
| `bypass_effective` | A pinning hook fired on live traffic | Capture with Burp/mitmproxy |
| `hooks_installed_no_traffic` | Hooks loaded but never triggered | Generate traffic; raise `--duration` |
| `no_pinning_observed` | No pinning library present and nothing fired | Verify with the proxy anyway |
| `java_bridge_unavailable` | Bypass could not attach | Check Frida client/server version and ABI |
| `not_run` | `--ssl-bypass` not passed | Enable it |

### Known environment constraints

* **Frida 17 removed the global `Java` bridge.** Legacy `frida -l script.js`
  unpinning scripts fail with `ReferenceError: 'Java' is not defined`. The agent
  injects the bridge; the bypass module resolves it lazily.
* **API 36/37 emulator images crash video apps** in
  `libstagefright`'s `VideoRenderQualityTracker` during `MediaCodec` creation —
  this is an image bug, reproducible with Frida detached. Use an **API 30**
  x86_64 image for dynamic work.
* **`spawn` fails on API 36/37** with
  `unable to locate android.os.Process.setArgV0() slot`. Attach instead, or use
  API 30.
* Keep `frida` (host) and `frida-server` (device) versions identical, and match
  the device ABI.

See `ref/Android_Dynamic_SSL_Pinning_Bypass.md` for the full field guide.

## jadx APK decompilation

Use `tools/jadx_decompile.py` to turn an APK into readable Java sources and XML resources before manually triaging MobSF findings.

```powershell
# Decompile an APK using defaults (output in <workspace>\tmp\jadx-decompiled)
python skills/mobile-security/tools/jadx_decompile.py -f "C:\path\to\app.apk"

# Custom output directory and fewer threads
python skills/mobile-security/tools/jadx_decompile.py -f "C:\path\to\app.apk" -o "C:\APK_Sources" -t 2

# Allocate more memory (useful for large/protected APKs)
python skills/mobile-security/tools/jadx_decompile.py -f "C:\path\to\app.apk" -m 12g

# Additional JVM options
python skills/mobile-security/tools/jadx_decompile.py -f "C:\path\to\app.apk" --jvm-arg "-XX:+UseG1GC" --jvm-arg "-XX:MaxGCPauseMillis=200"
```

### Environment variables

| Variable | Description |
|---|---|
| `JADX_EXE` | Path to the jadx CLI executable (default: `jadx/bin/jadx.bat`; set this env var or pass `--jadx-exe` to point at your install) |
| `JADX_OUTPUT_DIR` | Default output directory for decompiled sources |
| `JADX_THREADS` | Default number of decompilation threads |
| `JADX_MEMORY` | Default JVM max heap size, e.g. `8g` |

## MobSF → MASTG mapping

Use `tools/mobsf_mastg_mapper.py` to cross-reference a MobSF JSON report with OWASP MASTG test cases. If you also provide the path to a jadx-decompiled source tree (or the MobSF `java_source` directory under `~/.MobSF/uploads/<md5>/`), the mapper verifies whether the Java/XML files referenced by MobSF actually exist.

```powershell
# Map report only
python skills/mobile-security/tools/mobsf_mastg_mapper.py -r "tmp\mobsf-reports\app_hash.json"

# Map report and validate file references against jadx output
python skills/mobile-security/tools/mobsf_mastg_mapper.py -r "tmp\mobsf-reports\app_hash.json" -d "tmp\jadx-decompiled"

# Use MobSF's own decompiled sources directly
python skills/mobile-security/tools/mobsf_mastg_mapper.py -r "tmp\mobsf-reports\app_hash.json" -d "$env:USERPROFILE\.MobSF\uploads\<md5>\java_source"

# Exclude secure/good findings to focus on issues
python skills/mobile-security/tools/mobsf_mastg_mapper.py -r "tmp\mobsf-reports\app_hash.json" --exclude-secure

# Include binary/native analysis findings
python skills/mobile-security/tools/mobsf_mastg_mapper.py -r "tmp\mobsf-reports\app_hash.json" --include-binary
```

The output is a Markdown report in `tmp\mobsf-mastg-mappings\`. For the detailed mapping rules, see `ref/MobSF_to_MASTG_Mapping.md`.

## MobSF dynamic → MASTG mapping

Use `tools/mobsf_dynamic_mastg_mapper.py` to map a MobSF dynamic-analysis JSON report to OWASP MASTG test cases.

Runtime findings are categorized based on the data they expose or the APIs they exercise:

* URLs/domains → MSTG-NETWORK-1/2/6 (cleartext traffic, secure channels, third-party endpoints)
* Files created at runtime → MSTG-STORAGE-1/2/6 (SQLite, SharedPreferences, clipboard files, general files)
* TLS test results → MSTG-NETWORK-3/4 (certificate validation/pinning)
* Trackers → MSTG-PLATFORM-1/ MSTG-STORAGE-12 (telemetry/analytics)
* API monitor / Frida logs → MSTG-CRYPTO-*, MSTG-NETWORK-4, MSTG-PLATFORM-4, MSTG-RESILIENCE-*

```powershell
# Map a MobSF dynamic report
python skills/mobile-security/tools/mobsf_dynamic_mastg_mapper.py -r "tmp\mobsf-reports\app_hash_dynamic.json"

# Custom output directory
python skills/mobile-security/tools/mobsf_dynamic_mastg_mapper.py -r "tmp\mobsf-reports\app_hash_dynamic.json" -o "C:\Dynamic_MASTG"
```

The output is a Markdown report in `tmp\mobsf-dynamic-mastg-mappings\`.

## Beetle static-analysis automation

Use `tools/beetle_scanner.py` to run a local Beetle instance against an APK or IPA.

### What it does

1. Validates the supplied file (APK/IPA).
2. Checks whether the Beetle backend API (`/api/health`) is reachable.
3. Starts Beetle with `docker compose up` in the project directory if it is down.
4. Logs in with the configured credentials and obtains a JWT.
5. Uploads the binary.
6. Polls the scan status until completion.
7. Downloads the full results JSON, findings JSON, SARIF export, and optional PDF reports.
8. Optionally stops the Docker Compose stack after the scan.

### Requirements

- Docker and Docker Compose must be installed and available on `PATH`.
- The Beetle project directory must contain a valid `docker-compose.yml`.
- Default credentials are `beetle` / `beetle` (change these in production).

### Examples

```powershell
# Scan an APK using defaults (server at http://127.0.0.1:9005, reports in <workspace>\tmp\beetle-reports)
python skills/mobile-security/tools/beetle_scanner.py -f "C:\path\to\app.apk"

# Scan an IPA
python skills/mobile-security/tools/beetle_scanner.py -f "C:\path\to\app.ipa"

# Custom output directory, skip PDFs, keep server running
python skills/mobile-security/tools/beetle_scanner.py -f "C:\path\to\app.apk" -o "C:\Beetle_Reports" --no-pdf --no-compliance-pdf

# Do not auto-start the Docker stack; fail if Beetle is not running
python skills/mobile-security/tools/beetle_scanner.py -f "C:\path\to\app.apk" --no-auto-start

# Start the stack and shut it down when finished
python skills/mobile-security/tools/beetle_scanner.py -f "C:\path\to\app.apk" --shutdown
```

### Environment variables

| Variable | Description |
|---|---|
| `BEETLE_SERVER_URL` | Beetle base URL (default: `http://127.0.0.1:9005`) |
| `BEETLE_DIR` | Path to the Beetle project directory (default: `beetle`; set this env var or pass `-b` to point at your install) |
| `BEETLE_OUTPUT_DIR` | Directory for downloaded reports (default: `<workspace>\tmp\beetle-reports`) |
| `BEETLE_USERNAME` | Beetle admin username (default: `beetle`) |
| `BEETLE_PASSWORD` | Beetle admin password (default: `beetle`) |
| `BEETLE_START_TIMEOUT` | Seconds to wait for Beetle to become ready (default: `180`) |
| `BEETLE_SCAN_TIMEOUT` | Seconds to wait for the scan to complete (default: `1200`) |

## Beetle → MASTG mapping

Use `tools/beetle_mastg_mapper.py` to cross-reference a Beetle findings JSON with OWASP MASTG test cases. The mapper first uses the `masvs` tag embedded in each Beetle finding, and falls back to keyword/title matching when the tag is missing or unknown. If you provide a jadx-decompiled source tree, it also verifies whether referenced Java/XML files exist.

```powershell
# Map a Beetle findings JSON
python skills/mobile-security/tools/beetle_mastg_mapper.py -r "tmp\beetle-reports\app_hash_findings.json"

# Map and validate file references against jadx output
python skills/mobile-security/tools/beetle_mastg_mapper.py -r "tmp\beetle-reports\app_hash_findings.json" -d "tmp\jadx-decompiled"

# Exclude secure/good findings to focus on issues
python skills/mobile-security/tools/beetle_mastg_mapper.py -r "tmp\beetle-reports\app_hash_findings.json" --exclude-secure
```

The output is a Markdown report in `tmp\beetle-mastg-mappings\`.

### Environment variables

| Variable | Description |
|---|---|
| `BEETLE_MASTG_OUTPUT_DIR` | Directory for the mapping report (default: `<workspace>\tmp\beetle-mastg-mappings`) |

## MobSF vs Beetle comparison

Use `tools/compare_mobsf_beetle.py` to compare MobSF and Beetle findings for the same APK. Findings are grouped by the OWASP MASTG test IDs they map to, so you can see which test areas both tools covered and which findings are unique to one tool.

```powershell
# Compare MobSF JSON report with Beetle findings JSON
python skills/mobile-security/tools/compare_mobsf_beetle.py -m "tmp\mobsf-reports\app_hash.json" -b "tmp\beetle-reports\app_hash_findings.json"

# Custom output directory and app name for the report header
python skills/mobile-security/tools/compare_mobsf_beetle.py -m "tmp\mobsf-reports\app_hash.json" -b "tmp\beetle-reports\app_hash_findings.json" -o "C:\Comparisons" -n "MyApp"

# Also write a structured findings JSON for generate_findings_reports.py
python skills/mobile-security/tools/compare_mobsf_beetle.py -m "tmp\mobsf-reports\app_hash.json" -b "tmp\beetle-reports\app_hash_findings.json" --json-out
```

The output is a Markdown report in `tmp\mobsf-beetle-comparisons\`; with `--json-out` it also writes a JSON file that can be fed into `tools/generate_findings_reports.py` to produce Excel, PDF, and CSV deliverables.

### Environment variables

| Variable | Description |
|---|---|
| `COMPARE_OUTPUT_DIR` | Directory for the comparison report (default: `<workspace>\tmp\mobsf-beetle-comparisons`) |

## Google API key verification

Use `tools/verify_google_api_keys.py` to turn "MobSF says there are hardcoded secrets" into "these specific keys are live / restricted / revoked". It works on any APK or IPA because it consumes the MobSF JSON report. It is deliberately bounded — at most `--max-probes` (default 4) requests per key.

### Workflow

1. Extract every `AIza...` key from the MobSF report (`-r`) or a supplied list (`-k` / `--key`).
2. Probe with **no headers** first: a `status: OK` here means the key is unrestricted (a billing-abuse vector).
3. If the server replies "not authorized to use this API key", re-probe with the app-restriction header (`X-iOS-Bundle-Id` for IPAs, `X-Android-Package` + `X-Android-Cert` for APKs). Success means the restriction is only on a spoofable header.
4. Classify and write three artefacts in `-o`:
   * `api_key_verification.json` — structured results
   * `api_key_verification.md` — human-readable matrix
   * `api_key_evidence.json` — drop-in to `generate_checklist_report.py --secrets-evidence ... --custom-findings ...`

### Examples

```powershell
# Verify keys found in a MobSF report (live HTTP probes)
python skills/mobile-security/tools/verify_google_api_keys.py `
  -r "tmp\mobsf-reports\app_hash.json" `
  -o "tmp\api-key-verification" `
  --bundle-id "com.example.app"

# Extract the keys only, no network (engagements where live probing is not allowed)
python skills/mobile-security/tools/verify_google_api_keys.py `
  -r "tmp\mobsf-reports\app_hash.json" --no-network

# Print the exact requests without sending them
python skills/mobile-security/tools/verify_google_api_keys.py `
  -r "tmp\mobsf-reports\app_hash.json" --dry-run

# Feed the evidence into the checklist report
python skills/mobile-security/tools/generate_checklist_report.py `
  -c "C:\path\to\Mobile_App_Security_Checklist.xlsx" `
  -m "tmp\mobsf-reports\app_hash.json" `
  --no-beetle `
  --secrets-evidence "tmp\api-key-verification\api_key_evidence.json" `
  --custom-findings "tmp\api-key-verification\api_key_evidence.json"
```

### Classification table

| Classification | Meaning | Severity |
|---|---|---|
| `live_unrestricted` | An unauthenticated request returned the API's data | High |
| `live_restricted` | Only works when the app-restriction header is spoofed — the fingerprint (bundle/package/SHA1) is public and extractable | High |
| `app_restricted` | Rejected with "not authorized to use this API key" even with headers | Info (correctly locked) |
| `api_not_enabled` | Key exists but the tested APIs are not activated for the project | Info |
| `revoked` | Key rejected as invalid / revoked | Info |
| `unknown` | No conclusive result | Low |

The verifier is **integrated into the pipeline** and runs by default after the MobSF static scan. Control it with:

| Pipeline flag | Effect |
|---|---|
| `--no-api-key-verify` | Skip the verifier stage entirely |
| `--no-api-key-network` | Extract the keys but do not send any HTTP request (passes `--no-network`) |
| `--api-key-bundle-id` | Bundle id for the iOS header (default: auto-detected from MobSF, else `API_KEY_VERIFY_BUNDLE_ID`) |
| `--api-key-package` / `--api-key-sha1` | Android restriction headers (default: env `API_KEY_VERIFY_PACKAGE` / `API_KEY_VERIFY_SHA1`) |

See `ref/Google_API_Key_Verification.md` for the manual curl equivalents, the interpretation matrix, and Google Cloud remediation steps.

## react-native-config `.env` extraction

React Native apps built with `react-native-config` compile their **entire `.env` file into a framework binary** — `Frameworks/react_native_config.framework/react_native_config`. The file is a Mach-O binary (you cannot open it as text), but the keys and values are stored as plain ASCII strings separated by NUL bytes. They typically include hardcoded API keys, OAuth client secrets, payment-gateway access codes, APM keys, and backend URLs.

Use `tools/extract_react_native_config.py` to reconstruct the block as readable `KEY=value` text:

```powershell
# From an extracted .app bundle
python skills/mobile-security/tools/extract_react_native_config.py `
  "C:\...\Payload\SampleApp.app\Frameworks\react_native_config.framework\react_native_config" `
  -o react_native_config_env.txt --strings react_native_config_strings.txt

# Or point it straight at an IPA (it will skip; pass the extracted binary instead)
```

The tool:
1. Confirms the Mach-O magic (`CF FA ED FE` = 64-bit little-endian).
2. Anchors on the first env key (`APPDYNAMICS_APP_KEY` / `GEOLOCATION_API_KEY` / `CLIENT_ID`) and reads until the Swift metadata region.
3. Treats UPPER_SNAKE_CASE tokens as keys, everything else as values, and excludes pure-hex tokens from being mistaken for keys.
4. Writes ordered `KEY=value` pairs, preserves empty values as `KEY=`, and prints a **masked** list of sensitive keys to the console.

The pipeline runs this automatically for IPAs (reads the binary straight from the IPA zip, no full extraction) and writes `react-native-config/react_native_config_env.txt` + `react_native_config_strings.txt`. Disable with `--no-rnc-extract`.

## MASVS checklist-aligned final Excel report

Use `tools/generate_checklist_report.py` to produce a final report that aligns every finding with the rows of the OWASP MASVS checklist Excel file.

### What it contains

The workbook is split into focused sheets so stakeholders see the signal, not the noise:

1. **Executive Summary** — risk metrics, status counts, severity/category breakdowns, top 10 issues, and charts.
2. **Findings** — the main issue register. One row per unique genuine issue (Critical/High/Medium/Low), severity-sorted, with color-coded severity, source(s), impacted paths, a smarter code snippet, and a remediation recommendation.
3. **Informational Findings** — Info-level findings kept for reference but separated from the main issue list.
4. **MASVS Compliance** — compact checklist traceability (one row per MASTG ID with counts and final status).
5. **Not Tested Items** — MASTG rows with no tool or manual coverage, moved out of the main sheets.
6. **Report Metadata** — generation details and counts.

### Enriching findings with evidence and manual triage

Two opt-in flags let you inject higher-fidelity evidence that MobSF's generic rules cannot produce:

| Flag | What it does |
|---|---|
| `--secrets-evidence <file>` (alias `--ios-evidence`) | Loads `secret_findings[]` from a static-scanner evidence JSON (e.g. `ios_ipa_static_scanner.py` output or `api_key_evidence.json` from the API-key verifier). Each secret becomes a MSTG-CRYPTO-1 entry with the exact value + location. **Repeatable** — pass multiple times to merge several evidence files. |
| `--custom-findings <file>` | Loads `custom_findings[]` — a list of manually-triaged issues with `mastg_id`, `title`, `severity`, `description`, `paths`, `snippet`, `recommendation`. Each one is merged into the Findings sheet under its MASTG row. **Repeatable.** |

These are what let a static-only IPA assessment reach High-conviction results (e.g. Emirates ID in `sessionStorage`, WebView allow-list trusting internal IPs).

### Examples

```powershell
# Build the checklist report from existing MobSF, Beetle, and jadx artifacts
python skills/mobile-security/tools/generate_checklist_report.py `
  -c "C:\path\to\Mobile_App_Security_Checklist.xlsx" `
  -m "tmp\mobsf-reports\app_hash.json" `
  -b "tmp\beetle-reports\app_hash_findings.json" `
  -j "tmp\jadx-decompiled" `
  -t "MyApp"

# Include MobSF dynamic results
python skills/mobile-security/tools/generate_checklist_report.py `
  -c "C:\path\to\Mobile_App_Security_Checklist.xlsx" `
  -m "tmp\mobsf-reports\app_hash.json" `
  -b "tmp\beetle-reports\app_hash_findings.json" `
  -d "tmp\mobsf-reports\app_hash_dynamic.json" `
  -j "tmp\jadx-decompiled" `
  -t "MyApp" `
  -o "C:\ChecklistReports"

# iOS static-only with merged secret evidence + manual triage
python skills/mobile-security/tools/generate_checklist_report.py `
  -c "C:\path\to\Mobile_App_Security_Checklist.xlsx" `
  -m "tmp\mobsf-reports\app_hash.json" `
  --no-beetle `
  --secrets-evidence "tmp\ios-static-reports\app.evidence.json" `
  --secrets-evidence "tmp\api-key-verification\api_key_evidence.json" `
  --custom-findings "tmp\manual-triage.json" `
  --custom-findings "tmp\api-key-verification\api_key_evidence.json" `
  -t "MyApp"
```

The output is an `.xlsx` workbook in `tmp\mobile-assessment\checklist-reports\` by default.

## End-to-end mobile assessment pipeline

Use `tools/mobile_assessment_pipeline.py` to run the whole MobSF + Beetle + jadx + static/dynamic MASTG mapping + comparison + checklist-aligned Excel workflow in one command. The pipeline accepts both Android `.apk` and iOS `.ipa` files and automatically skips Android-only steps for IPAs.

### What it does

1. Runs MobSF static scan (or reuses a server-side scan or an existing local JSON report by file hash).
2. Runs Beetle scan (or reuses a server-side scan or existing local findings by file hash). **After the Beetle stage, the pipeline fully tears down the container VM** (`docker compose down` + `wsl --terminate` of the Rancher Desktop distros, up to ~60s wait) before jadx runs, so an 8g-heap decompile is not starved by a multi-GB WSL/Docker reservation left up by a Docker daemon the scanner did not start. Skipped with `--keep-servers-running`.
3. For Android APKs: decompiles the APK with jadx. **jadx is only run when that is genuinely needed** — the pipeline first reuses an existing non-empty jadx output, then MobSF's own decompiled `~/.MobSF/uploads/<md5>/java_source` (linked via a directory junction, no second decompile). A fresh jadx run only happens if neither exists; it auto-retries once with a reduced 4g heap on failure (OOM guard) and logs a clear error if it still produces no `.java` output. Skips with `--no-jadx` or `--fast`.
   All stages run sequentially (the former `--parallel` / `--max-workers` flags are accepted but ignored for backward compatibility).
4. Maps MobSF static findings to OWASP MASTG, including iOS-specific sections (`info_plist_analysis`, `ats_analysis`, `permissions`, `insecure_connections`, binary analysis).
5. **Verifies every Google API key (`AIza...`) extracted by MobSF** with `tools/verify_google_api_keys.py`, producing `api-key-verification/api_key_verification.{json,md}` and `api_key_evidence.json`. Runs by default; skip with `--no-api-key-verify` or extract-only with `--no-api-key-network`.
6. **For iOS IPAs, extracts the react-native-config `.env`** with `tools/extract_react_native_config.py` (reads `Frameworks/react_native_config.framework/react_native_config` directly from the IPA zip), writing `react-native-config/react_native_config_env.txt` and `react_native_config_strings.txt`. Runs by default; skip with `--no-rnc-extract`.
7. For Android APKs, optionally runs MobSF dynamic analysis with activity/TLS/Frida tests (requires a configured rooted Android emulator). Dynamic/Frida analysis is skipped for iOS IPAs and is **opt-in** (`--dynamic`).
8. Maps MobSF dynamic findings to OWASP MASTG (Android only).
9. Optionally runs the standalone MobSF-free dynamic analyzer (`--standalone-dynamic`) or drozer (`--drozer`) for additional runtime/IPC evidence. Pass `--standalone-dynamic-ssl-bypass` to install the certificate-pinning bypass during that run so pinned HTTPS traffic is captured.
10. Maps Beetle findings to OWASP MASTG.
11. Produces the MobSF vs Beetle comparison report.
12. Optionally produces the MASVS checklist-aligned Excel report (`--checklist`). On iOS IPAs the pipeline now generates this report even when Beetle is missing, attaching the iOS secret evidence and the API-key verification evidence via `--secrets-evidence` / `--custom-findings`.

The pipeline also caches decoded `AndroidManifest.xml` files across runs and can kill lingering MobSF/jadx Java processes before heavy scans to avoid resource exhaustion.

### Output contract (for agents / automation)

On success the pipeline writes a machine-readable `run-summary.json` into the output directory (default `<workspace>\tmp\mobile-assessment`) so a calling agent or orchestrator can consume results without scraping stdout:

```json
{
  "mode": "full",            // "full" | "reports-only"
  "status": "complete",
  "target": "C:\\path\\to\\app.apk",
  "is_ios": false,
  "output_dir": "...",
  "artifacts": {
    "mobsf_reports": "...", "mobsf_mastg": "...", "beetle_reports": "...",
    "beetle_mastg": "...", "jadx_sources": "...", "comparison_report": "...",
    "checklist_excel": "...", "merged_dynamic_report": "...", "...": "..."
  },
  "generated_at": "2026-...Z"
}
```

Absent/None artifact keys are omitted. **Exit codes:** `0` = pipeline completed; `1` = a fatal error aborted the run (an individual stage failure is logged and the pipeline continues where possible — check `run-summary.json` / per-stage logs to see which artifacts are present).

### Examples

```powershell
# Full static pipeline with default output directory
python skills/mobile-security/tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk"

# iOS IPA static-only with checklist + API-key verification (default behaviour)
python skills/mobile-security/tools/mobile_assessment_pipeline.py `
  -f "C:\path\to\app.ipa" `
  --checklist "C:\path\to\Mobile_App_Security_Checklist.xlsx"

# Extract AIza... keys but do not send live probes (restricted engagements)
python skills/mobile-security/tools/mobile_assessment_pipeline.py `
  -f "C:\path\to\app.ipa" --no-api-key-network

# Android APK: supply the signing fingerprint so the verifier can attempt the
# app-restriction header path
python skills/mobile-security/tools/mobile_assessment_pipeline.py `
  -f "C:\path\to\app.apk" `
  --api-key-package "com.example.app" `
  --api-key-sha1 "AABBCC...FFF"

# Full run: MobSF static + Beetle + jadx, then MobSF dynamic + Frida (all stages sequential)
python skills/mobile-security/tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" --dynamic --dynamic-duration 60 --dynamic-tls-test --dynamic-frida

# Full pipeline including MobSF dynamic + Frida analysis, sequential
python skills/mobile-security/tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" --dynamic --dynamic-duration 60 --dynamic-activity-test --dynamic-tls-test --dynamic-frida

# Standalone dynamic analysis with SSL pinning bypass (captures pinned HTTPS traffic)
python skills/mobile-security/tools/mobile_assessment_pipeline.py `
  -f "C:\path\to\app.apk" `
  --standalone-dynamic --standalone-dynamic-ssl-bypass --standalone-dynamic-duration 90 `
  --checklist "C:\path\to\Mobile_App_Security_Checklist.xlsx"

# Same, but attach instead of spawn (API 36/37 images where Frida spawn fails)
python skills/mobile-security/tools/mobile_assessment_pipeline.py `
  -f "C:\path\to\app.apk" `
  --standalone-dynamic --standalone-dynamic-ssl-bypass `
  --standalone-dynamic-no-spawn --standalone-dynamic-duration 60

# Skip jadx decompilation (e.g., sources already exist)
python skills/mobile-security/tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" --no-jadx

# Allow a longer jadx decompilation timeout (default is 3600 seconds)
python skills/mobile-security/tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" --jadx-timeout 7200

# Increase jadx JVM heap for large/protected APKs (default is 8g)
python skills/mobile-security/tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" --memory 12g

# Force rescan even if reports already exist
python skills/mobile-security/tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" --rescan-mobsf --rescan-beetle --rescan-jadx

# Keep the MobSF and Beetle servers running after the pipeline finishes
python skills/mobile-security/tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" --keep-servers-running

# Generate Excel/PDF/CSV comparison deliverables in addition to Markdown
python skills/mobile-security/tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" --export-reports --reports-prefix "MyApp_mobsf_vs_beetle"

# Also produce the MASVS checklist-aligned final Excel report
python skills/mobile-security/tools/mobile_assessment_pipeline.py `
  -f "C:\path\to\app.apk" `
  --checklist "C:\path\to\Mobile_App_Security_Checklist.xlsx" `
  --export-reports

# iOS IPA static-only pipeline (dynamic/Frida and jadx are automatically skipped)
python skills/mobile-security/tools/mobile_assessment_pipeline.py `
  -f "C:\path\to\app.ipa" `
  --checklist "C:\path\to\Mobile_App_Security_Checklist.xlsx" `
  --export-reports

# Fast mode: skip jadx decompilation (all stages still run sequentially)
python skills/mobile-security/tools/mobile_assessment_pipeline.py `
  -f "C:\path\to\app.apk" `
  --fast `
  --checklist "C:\path\to\Mobile_App_Security_Checklist.xlsx"

# Reports-only: regenerate mappings/comparison/checklist from cached artifacts
python skills/mobile-security/tools/mobile_assessment_pipeline.py `
  -f "C:\path\to\app.apk" `
  --reports-only `
  --checklist "C:\path\to\Mobile_App_Security_Checklist.xlsx"

# Do not kill stale MobSF/jadx Java processes before scans
python skills/mobile-security/tools/mobile_assessment_pipeline.py `
  -f "C:\path\to\app.apk" `
  --no-cleanup
```

### Environment variables

| Variable | Description |
|---|---|
| `MOBILE_ASSESSMENT_OUTPUT_DIR` | Base directory for all pipeline artifacts (default: `<workspace>\tmp\mobile-assessment`) |
| `MOBILE_PIPELINE_MAX_WORKERS` | Retained for backward compatibility only; ignored because the pipeline now runs sequentially |
| `DYNAMIC_MANIFEST_CACHE_DIR` | Directory for cached decoded `AndroidManifest.xml` files used by the standalone analyzer and drozer (default: `<output_dir>\manifest-cache`) |
| `DROZER_VENV` | Path to the mobile-security Python venv that contains drozer (default: `<InstallDir>\venv`) |
| `DROZER_EXE` | Path to the drozer executable (default: `<InstallDir>\venv\Scripts\drozer.exe`) |
| `DROZER_AGENT_APK` | Path to the drozer agent APK downloaded by the setup script |
| `API_KEY_VERIFY_BUNDLE_ID` | Default iOS bundle id used as the `X-iOS-Bundle-Id` header by the API-key verifier |
| `API_KEY_VERIFY_PACKAGE` | Default Android package used as the `X-Android-Package` header |
| `API_KEY_VERIFY_SHA1` | Default Android signing cert SHA1 (no colons) for `X-Android-Cert` |
| `API_KEY_VERIFY_TIMEOUT` | Per-request timeout for API-key probes (default: `10` seconds) |
