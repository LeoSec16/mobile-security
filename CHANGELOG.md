# Changelog

All notable changes to the `mobile-security` skill are documented in this file.

## [1.6.1] - 2026-12-02

### Added

- **`run-summary.json` output contract** for `tools/mobile_assessment_pipeline.py`. On completion (full and `--reports-only` modes) the pipeline writes a machine-readable summary — mode, status, target, artifact paths, `generated_at` — into the output directory so agents/orchestrators can consume results without scraping stdout. Documented in `SKILL.md` (including the exit-code contract).
- **`tools/_common.py`** shared helper module (`apk_md5`, `file_sha256`, `which`). The byte-identical `_apk_md5` implementation that was copied verbatim into four tools now delegates to it.
- **`tools/test_mobile_tools.py`** — first unit tests for the skill (18 stdlib tests) covering the pure mapping/classification layer of `beetle_mastg_mapper`, `mobsf_mastg_mapper`, `compare_mobsf_beetle`, and `verify_google_api_keys`.

### Changed

- `SKILL.md` `version` aligned to the changelog (was stale at `1.4.0`).
- Documented the `drozer_analyzer.py` and `android_dynamic_hooks.js` tools in the `SKILL.md` `operations:` frontmatter and "Reference artifacts" table (previously referenced only in README/PROMPT).
- Replaced hardcoded per-user default paths (`C:\Users\<user>\Downloads\...`) for `MOBSF_DIR` / `BEETLE_DIR` / `JADX_EXE` with neutral workspace-relative defaults (env/CLI still take precedence).
- Reconciled parallel-execution docs with the code: `--parallel` / `--max-workers` are deprecated/ignored and `--fast` only skips jadx — `SKILL.md` and `PROMPT.md` no longer describe stages as running concurrently.
- Clarified division of responsibility between `verify_google_api_keys.py` (canonical Google API key verifier) and `react_native_config_exploit_poc.py` (Maps/OAuth/Basic-Auth).
- Reordered CHANGELOG entries into descending version order.

### Removed

- Committed `.bak` files (`generate_checklist_report.py.bak`, `mobile_assessment_pipeline.py.bak`), `__pycache__/`, and stray `tmp/` directories. `.gitignore` now also ignores `*.bak` / `*.orig`.

## [1.6.0] - 2026-11-19

### Added

- **react-native-config `.env` extractor** `tools/extract_react_native_config.py`. Reads the `Frameworks/react_native_config.framework/react_native_config` Mach-O binary and reconstructs the plaintext `.env` block as ordered `KEY=value` text. React Native Config compiles the whole `.env` into the binary as NUL-separated ASCII strings, so this recovers hardcoded API keys, OAuth client secrets, MIGS/payment access codes, APM keys, and backend URLs. Confirms the Mach-O magic, anchors on the first env key, distinguishes keys (UPPER_SNAKE_CASE) from values (excludes pure-hex tokens), preserves empty values, writes an optional all-strings dump, and prints a masked sensitive-key summary.
- **Pipeline stage**: `tools/mobile_assessment_pipeline.py` runs the extractor automatically for iOS IPAs, locating the framework binary **directly inside the IPA zip** (no full extraction) and writing `react-native-config/react_native_config_env.txt` and `react_native_config_strings.txt`. Also runs in `--reports-only` mode. New flag: `--no-rnc-extract`.

## [1.5.0] - 2026-11-19

### Added

- **Google API key verifier** `tools/verify_google_api_keys.py`. Extracts every `AIza...` key from a MobSF report (or a supplied list) and classifies it as `live_unrestricted`, `live_restricted`, `app_restricted`, `api_not_enabled`, `revoked`, or `unknown` by sending a bounded set of probes (Directions, Geocode, Places Text Search, Identity Toolkit; at most `--max-probes` = 4 requests per key). Sends no headers first, then retries with `X-iOS-Bundle-Id` (IPA) or `X-Android-Package` + `X-Android-Cert` (APK) to detect app-restriction bypasses. Writes `api_key_verification.json`, `api_key_verification.md`, and a drop-in `api_key_evidence.json` containing both `secret_findings[]` and `custom_findings[]`. Supports `--no-network` and `--dry-run` for restricted engagements.
- **`--custom-findings` on `tools/generate_checklist_report.py`**: merges a list of manually-triaged issues (`mastg_id`, `title`, `severity`, `description`, `paths`, `snippet`, `recommendation`) into the Findings sheet under their MASTG rows.
- **Repeatable evidence flags**: `--secrets-evidence` / `--ios-evidence` on `tools/generate_checklist_report.py` now accept `action='append'` and are merged, so iOS scanner evidence and API-key evidence can be combined in one report.
- **API-key verification stage** in `tools/mobile_assessment_pipeline.py`, run immediately after the MobSF static scan and before the MASTG mapping. Auto-detects the iOS bundle id / Android package from the MobSF report and the APK signing SHA1 when available. New flags: `--no-api-key-verify`, `--no-api-key-network`, `--api-key-bundle-id`, `--api-key-package`, `--api-key-sha1`. New env vars: `API_KEY_VERIFY_BUNDLE_ID`, `API_KEY_VERIFY_PACKAGE`, `API_KEY_VERIFY_SHA1`, `API_KEY_VERIFY_TIMEOUT`.
- **Reference guide** `ref/Google_API_Key_Verification.md` with the verification workflow, classification table, manual curl fall-backs, Google Cloud remediation, and a synthetic worked example.

### Changed

- **iOS checklist generation no longer requires Beetle.** `tools/mobile_assessment_pipeline.py` builds the checklist-aligned Excel report on iOS IPAs even when Beetle is missing or skipped, attaching the iOS secret evidence and the API-key verification evidence through `--secrets-evidence` / `--custom-findings`.
- **`--reports-only`** now also runs the API-key verification stage against an existing MobSF report and produces the checklist report.

## [1.4.0] - 2026-11-06

### Added

- **SSL/TLS certificate-pinning bypass for dynamic analysis**. New `tools/ssl_pinning_bypass.js` module, enabled with `--ssl-bypass` on `tools/android_dynamic_analyzer.py` and `--standalone-dynamic-ssl-bypass` on `tools/mobile_assessment_pipeline.py`. It neutralises Conscrypt `TrustManagerImpl` (`checkTrustedRecursive`, `checkServerTrusted`, `verifyChain`), `SSLContext.init`, `HttpsURLConnection` hostname verifiers, OkHttp `CertificatePinner` (including `check$okhttp`), OkHttp `OkHostnameVerifier`, TrustKit, Appmattus certificate transparency, Netty fingerprint pinning, IBM MobileFirst/Worklight, and `WebViewClient.onReceivedSslError`; plus a stack-walking `SSLPeerUnverifiedException` auto-patcher for obfuscated pinning.
- **`ssl_bypass` report section** with a verdict (`bypass_effective`, `hooks_installed_no_traffic`, `no_pinning_observed`, `java_bridge_unavailable`, `not_run`), the hooks that fired, libraries absent from the app, and a Markdown summary.
- **MSTG-NETWORK-4 mapping**: `tools/mobsf_dynamic_mastg_mapper.py` now consumes `ssl_bypass` and turns bypass evidence into certificate-pinning findings.
- **Field guide** `ref/Android_Dynamic_SSL_Pinning_Bypass.md` covering the Frida 17 `Java` bridge removal, overload drift, return-type crashes, bundling pitfalls, emulator bugs, and proxy setup.

### Fixed

- **Frida 17 incompatibility**: legacy unpinning scripts fail with `ReferenceError: 'Java' is not defined`. The bypass module resolves `globalThis.Java` lazily so it works when bundled ahead of the agent that installs the bridge.
- **Bundling two compiled scripts**: concatenating the bypass onto the prebuilt `_agent.js` produced a `SyntaxError`. `_load_agent_source()` now bundles from `agent.ts` source via `frida.Compiler`.

### Known environment constraints (documented, not code fixes)

- Android 36/37 x86_64 emulator images crash ExoPlayer/Media3 apps in `libstagefright`'s `VideoRenderQualityTracker` during `MediaCodec` creation. Reproduces with Frida detached; use an API 30 image.
- Frida `spawn` fails on API 36/37 (`setArgV0` slot not found). Attach instead, or use API 30.

## [1.3.0] - 2026-10-22

### Added

- **Sequential pipeline execution**: `tools/mobile_assessment_pipeline.py` now runs stages strictly one at a time. Removed the `--parallel` / `ThreadPoolExecutor` path; the flags are deprecated and ignored to avoid breaking existing scripts.
- **Real-time stage progress**: `_run_step()` now streams stdout/stderr from each stage and logs every emitted line, plus explicit `[STAGE] STARTING` / `FINISHED in Xs` messages.
- **Per-stage hard timeout and cleanup**: `_run_stage()` catches timeouts/failures, kills the process tree with `taskkill /T /F`, and runs pattern-based cleanup before continuing.
- **Explicit server shutdown between stages**: added `_shutdown_mobsf()` and `_shutdown_beetle()` helpers so the MobSF and Beetle servers are stopped after each stage unless `--keep-servers-running` is used.
- **Single jadx instance guarantee**: stale jadx processes are killed before a new jadx stage, and MobSFâ€™s own decompiled `java_source` directory is reused when available to avoid a redundant second jadx run.
- **MSTG-RESILIENCE noise suppression**: `tools/generate_checklist_report.py` now skips generic bundled third-party-library hardening findings using an explicit exclusion list. Applies to both APK and IPA paths; skipped items are logged at DEBUG level.

### Changed

- `--fast` no longer enables parallel execution; it only skips jadx decompilation.
- `--parallel` and `--max-workers` are deprecated and ignored.
- `_run_jadx()` signature extended with the APK MD5 so it can locate MobSFâ€™s decompiled output.
- Manual-check failure findings in `tools/generate_checklist_report.py` are now titled by MASTG ID (`Manual check failed: MSTG-XXXX`) instead of `Customer`/`Dealer` labels; the description still records the failing manual verification status.

### Fixed

- Prevented two jadx instances from running simultaneously during a full pipeline run.
- Eliminated silent stage hangs by streaming subprocess output and enforcing timeouts.
- Fixed `_run_ios_static_scanner` to create the output directory before invoking the scanner, preventing `FileNotFoundError` on fresh pipeline runs.
## [1.2.1] - 2026-10-15

### Added

- **Pipeline fast mode (`--fast`)**: skips jadx decompilation and enables `--parallel` for quicker triage runs.
- **Reports-only mode (`--reports-only`)**: regenerates MASTG mappings, MobSF vs Beetle comparison, and the checklist-aligned Excel report from cached scan artifacts without starting any servers or devices.
- **Stale-process cleanup**: added `--no-cleanup` flag; by default the pipeline kills lingering `mobsf`/`MobSF`/`jadx` Java processes before heavy scans to prevent RAM exhaustion/hangs.
- **Server-side scan reuse**:
  - `tools/mobsf_scanner.py`: queries `/api/v1/scans` by file hash and downloads the existing JSON/PDF report when available; added `--rescan` to force a fresh upload/scan.
  - `tools/beetle_scanner.py`: queries `/api/scans` by hash and reuses completed results/findings/SARIF; added `--rescan` to force a fresh upload/scan.
- **Manifest caching in `tools/android_dynamic_analyzer.py`**: decoded `AndroidManifest.xml` files are cached per-APK hash, eliminating repeated `apktool d -s -f` calls. Added `--manifest-cache-dir` CLI argument and `DYNAMIC_MANIFEST_CACHE_DIR` environment variable support.
- **Pipeline manifest-cache sharing**: the pipeline sets a shared manifest cache directory and passes it through to the drozer/standalone dynamic stages.
- **Automated drozer setup**:
  - `MobileSecurityInstaller.psm1`: added `Install-Drozer` that creates a dedicated Python venv, installs `drozer>=3.1.0` from PyPI, and downloads the `drozer-agent.apk` from GitHub.
  - `setup_environment.ps1`: installs drozer by default after dynamic tools; added `--SkipDrozer` flag and a final `drozer` verification check.
  - `requirements.txt`: added `drozer>=3.1.0`.
  - Launcher script (`run-mobile-security-shell.bat`) sets `DROZER_EXE`, `DROZER_VENV`, and adds the venv `Scripts` directory to PATH.

### Changed

- `tools/jadx_decompile.py`: updated default `JADX_EXE` path to `C:\Users\shha0925\Downloads\jadx-1.5.6\bin\jadx.bat`; jadx is now allowed to exit with code `1` when partial output is still usable.
- `MobileSecurityInstaller.psm1`: `Install-JadxPortable` now downloads the jadx CLI distribution (`jadx-1.5.6.zip`) into `<InstallDir>\jadx-1.5.6` and sets `JADX_EXE` to `bin\jadx.bat`, matching the new default used by `tools/jadx_decompile.py`.
- `tools/mobile_assessment_pipeline.py`: fixed bug where the MobSF static -> MASTG mapper was skipped when MobSF dynamic analysis was not requested.
- `tools/mobile_assessment_pipeline.py`: `--rescan-mobsf`/`--rescan-beetle` now propagate `--rescan` to the respective scanner scripts so server-side reuse can be overridden.
- `tools/generate_checklist_report.py`:
  - Manual-check failures now include drozer evidence and code-snippet backfill (exact MASTG match, then same-category fallback).
  - Dynamic findings default severity changed from `Info` to `Low` so they appear in the `Findings` sheet with the drozer observation as the `Code Snippet`.
- `tools/mobsf_mastg_mapper.py`: added keyword mappings for `CBC`/`padding oracle`/`ECB`, `clear text` traffic, and `IP address disclosure` to reduce `MSTG-UNKNOWN` rows.
- `tools/beetle_mastg_mapper.py`: added keyword mappings for `attack chain` + `storage`/`insecure local storage` and `DebugProbesKt.bin` to reduce `MSTG-UNKNOWN` rows.
- Installed missing Python dependencies in the assessment venv: `requests`, `openpyxl`, `reportlab`.

### Fixed

- `tools/drozer_analyzer.py`: fixed `_parse_provider_info` for drozer 3.x block format where `Authority:` appears before `Content Provider:`.
- Verified drozer 3.1.0 output capture works correctly; earlier â€œno outputâ€ issue was due to a test package that produced no module output.

## [1.2.0] - Unreleased

### Added

- **Standalone Android dynamic analyzer** (`tools/android_dynamic_analyzer.py` + `tools/android_dynamic_hooks.js`):
  - MobSF-free dynamic testing using Frida + adb.
  - Captures runtime URLs, domains, tracker/analytics traffic, TLS/SSL behavior, crypto API usage, storage/SharedPreferences/SQLite/clipboard events, IPC intents, root/anti-debug indicators, and exported-activity behavior.
  - Added a **native-code fallback** for devices where the Frida Java bridge is unavailable: hooks `libc` `getaddrinfo` (DNS hostnames) and `connect` (outbound sockets) so network activity is still observed.
  - Collects **runtime package metadata** (`dumpsys package`) including requested/granted permissions, exported activities, content providers, and receivers.
  - Captures **logcat** output, parses it for package-specific entries, URLs, TLS/SSL messages, and errors, and merges discovered URLs/domains into the main report.
  - Captures **network sockets** from `/proc/<pid>/net/tcp` and `/proc/<pid>/net/tcp6` to enumerate remote endpoints.
  - Added optional **UI monkey event injection** (`--monkey-events`) to stimulate app interaction and trigger network traffic during collection.
  - Detects and reports Frida Java-bridge availability so users know when to switch to an ARM device/image.
  - Added **`--spawn`** option: Frida can start the app itself, which often makes the Java bridge available on Android Studio emulator images where attach mode fails.
  - Emits richer Java-bridge diagnostics (platform, architecture, pointer size, Frida version, probe error) to simplify troubleshooting.
  - Produces a JSON report with the same schema as MobSF dynamic analysis, so it feeds directly into `tools/mobsf_dynamic_mastg_mapper.py` and `tools/generate_checklist_report.py --dynamic`.
  - Validated on both Genymotion and Android Studio emulators.

### Changed

- `README.md`, `PROMPT.md`, and `requirements.txt` updated to document the new analyzer, its optional `frida`/`frida-tools` dependencies, the Java-bridge fallback behavior, and the new `--monkey-events`/`--spawn` options.
- `tools/android_dynamic_analyzer.py` attaches to the already-running app process after launch by default; use `--spawn` when the Java bridge is unavailable on the current image.
- Improved `dumpsys package` parsing for exported activities on Android 11+ (only the Activity Resolver Table is used for activity testing).
- Made `_start_frida_server` wait for the device to come back online after `adb root` before running the next command.
- Native IPv6 socket parsing now recognizes IPv4-mapped/compat IPv6 addresses (`::ffff:x.x.x.x` and `::x.x.x.x`) and skips zero/uninitialized remote endpoints.

### Fixed

- `android_dynamic_hooks.js` now attempts a lightweight `Java.perform` probe when `Java.available` is initially `false`, improving detection on some emulator images.
- Java-bridge diagnostics now distinguish between `Java` being undefined and `Java.available` returning `false`.
- `android_dynamic_analyzer.py` refreshes the app PID after the activity tester, preventing `/proc/<pid>/net/tcp*` read failures when the process restarts.
- Network-socket reporting no longer displays raw hex for IPv4-mapped IPv6 connections.

## [1.1.4] - 2026-10-14

### Added

- **Structured hardcoded-secret evidence for iOS and Android scanners:**
  - `tools/ios_ipa_static_scanner.py`: added precise patterns for Google API keys, Google OAuth client IDs, Firebase Cloud Messaging tokens, AdMob app IDs, AWS access key IDs, and private key blocks. Findings now include file path, line number, the exact matched secret value, surrounding context, and a confidence score. A JSON evidence file (`<report>.evidence.json`) is emitted alongside the Markdown report.
  - `tools/android_apk_static_scanner.py`: aligned secret patterns with the iOS scanner and now writes `android_secrets_evidence.json` in the same structured format.
- **`--secrets-evidence` (alias `--ios-evidence`) in `tools/generate_checklist_report.py`:** accepts the structured secret evidence JSON and creates deduplicated hardcoded-secret findings. The exact key/secret values, file locations, and line numbers are embedded in the **Code Snippet** column of the `Findings` sheet.
- **Pipeline integration:**
  - `tools/mobile_assessment_pipeline.py` now runs `ios_ipa_static_scanner.py` for iOS IPAs (parallel or sequential) and automatically passes the produced evidence JSON to `generate_checklist_report.py` when `--checklist` is used. Added `--rescan-ios-static` to force re-running the iOS static scan.
  - For Android APKs, added `--run-android-static`, `--android-extracted-dir`, and `--rescan-android-static`. When enabled, the pipeline extracts the APK with apktool (or uses a pre-extracted directory), runs `android_apk_static_scanner.py` with `--skip-smali` for fast resource/native scans, and passes `android_secrets_evidence.json` to `generate_checklist_report.py`.
- **`tools/android_apk_static_scanner.py` CLI overhaul:** now accepts `--apk`, `--extracted-dir`, and `--out-dir` instead of hardcoded paths; supports `--skip-smali` for fast secret/endpoint scanning; derives the package name from `AndroidManifest.xml` instead of hardcoding it.

### Changed

- Secret detection in both static scanners now uses confidence scoring and context filtering to reduce false positives (e.g., base64 blobs, certificate data, and common JSON key names are no longer reported as AWS secrets or generic API keys).

## [1.1.3] - 2026-10-14

### Changed

- **Performance tuning**
  - `tools/ios_ipa_static_scanner.py`: replaced repeated `any(term in string)` loops with pre-compiled category regexes; collects the file tree once and deduplicates binary strings before secret scanning.
  - `tools/generate_checklist_report.py`: added an LRU cache for source-file reads during snippet extraction; compiled frequently-used regexes; pre-computed remediation keyword sets and cached MASTG category/color lookups.

## [1.1.1] - 2026-10-13

### Added

- `.gitignore` for Python cache, virtual environments, IDE files, generated reports, and secrets.

### Changed

- Removed accidentally committed `tools/__pycache__` artifacts from the published repository.

## [1.1.0] - 2026-10-13

### Added

- **Android MASTG coverage:** Added 5 missing `MASVS-PRIVACY` static test cards to `ref/OWASP_MASTG_Android_APK_Static_Pentest_Guide_Windows.md`:
  - MASTG-TEST-0254 â€” Dangerous App Permissions
  - MASTG-TEST-0255 â€” Permission Requests Not Minimized
  - MASTG-TEST-0256 â€” Missing Permission Rationale
  - MASTG-TEST-0257 â€” Not Resetting Unused Permissions
  - MASTG-TEST-0318 â€” References to SDK APIs Known to Handle Sensitive User Data
- **iOS MASTG coverage:** Added 6 missing static iOS test cases and a new `MASVS-PRIVACY` section to `ref/OWASP_MASTG_iOS_IPA_Static_Pentest_Guide_Windows.md`.
- **Interactive Pivot Table severity filter:** The checklist-aligned Excel report now includes a severity drop-down on the `Pivot Table` sheet. Selecting `All`, `Critical`, `High`, `Medium`, or `Low` updates the source counts and grand totals automatically.
- **Android assessment mode prompt:** When a user first provides an Android `.apk`, the skill asks whether to run **Static Analysis** or a **Full Security Assessment** (static + dynamic) before starting any scans.

### Changed

- **README restructure:**
  - Moved "Using this skill with opencode / Kryak-master" to the top of the README.
  - Removed the "Publishing to corporate Git" section.
  - Added a "Choosing an assessment mode" section for Android APK workflows.
- **Final Excel report redesign:**
  - Removed the `Informational Findings` sheet to reduce noise.
  - Added a colored `Pivot Table` sheet (MASTG ID vs source counts with category colors and grand totals).
  - Updated `MASTG-UNKNOWN` MobSF mapping to honor explicit `masvs` tags.
  - Improved dynamic finding descriptions by splitting `title: value` strings into title and description fields.
- **Mapper improvements:**
  - `tools/mobsf_mastg_mapper.py`: Fixed `_extract_binary_findings` to skip iOS-style dict input; added keyword-based inference for OFAC/sanctioned country, privacy trackers, insecure APIs, malloc, rpath, binary encryption, and symbols; added `MASTG-TEST-0254` and `MASTG-TEST-0318` mappings.
  - `tools/beetle_mastg_mapper.py`: Added `MASTG-TEST-0254` (permissions) and `MASTG-TEST-0318` (trackers/privacy) mappings.
- **Scanner fixes:**
  - `tools/ios_ipa_static_scanner.py`: Updated to detect the new iOS test cases and fixed a Windows Unicode output crash.
- **Documentation updates:**
  - `PROMPT.md` now instructs the LLM to ask the user to choose between static and full assessment for Android APKs.
  - `README.md` and `PROMPT.md` now mention dangerous permissions, privacy/tracking SDK references, and permission auto-reset flags in the Android static workflow.

### Fixed

- Corrected MobSF mapping fallback so explicit `masvs` tags take precedence over keyword guessing.
- Prevented iOS binary-analysis data from being mis-processed as Android binary findings in the MobSF mapper.

