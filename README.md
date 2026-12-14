# Mobile Security Skill

A complete, OWASP MASTG-aligned mobile application security testing toolkit for Android (`.apk`) and iOS (`.ipa`) applications. It covers static analysis, MobSF/Beetle SAST integration, optional dynamic analysis (Frida + adb), MASTG mapping, and polished Markdown/CSV/Excel/PDF reporting.

> **Authorized testing only.** This project is intended exclusively for security assessments you are legally authorized to perform — on applications you own, or for which you hold explicit written permission. Do not use it against systems you do not have permission to test. See [License and disclaimer](#license-and-disclaimer).

- **Aligned with:** [OWASP Mobile Application Security Testing Guide (MASTG)](https://mas.owasp.org/MASTG/) and [MASVS](https://mas.owasp.org/MASVS/).
- **Runs on:** Windows (primary), Linux, or macOS. A **static-only Docker image** is also provided (see [Docker](#docker-static-only-image)).
- **Integrations:** MobSF, Beetle (SAST), Frida, jadx, apktool, drozer.

## Docker (static-only image)

A prebuilt image is published to the GitHub Container Registry. It contains everything needed for static analysis — Python 3.12, JRE, apktool 2.9.3, jadx 1.5.1, and the Python dependencies — so no local tool setup is required.

```bash
# Pull the published image (public, no auth needed)
docker pull ghcr.io/leosec16/mobile-security:latest

# Static-scan an APK, writing the report into ./out
docker run --rm \
  -v "$PWD/target.apk:/data/target.apk:ro" \
  -v "$PWD/out:/data/out" \
  ghcr.io/leosec16/mobile-security:latest \
  --apk /data/target.apk --out-dir /data/out
```

Prefer to build it yourself? A plain clone builds with no extra artifacts (apktool/jadx are downloaded at build time):

```bash
git clone https://github.com/LeoSec16/mobile-security.git
cd mobile-security
docker build -t mobile-security .
docker run --rm -v "$PWD/target.apk:/data/target.apk:ro" -v "$PWD/out:/data/out" \
  mobile-security --apk /data/target.apk --out-dir /data/out
```

The image's default entrypoint is `android_apk_static_scanner.py`. Use `--entrypoint` to run other tools, e.g.:

```bash
docker run --rm --entrypoint python3 ghcr.io/leosec16/mobile-security:latest /skill/tools/ios_ipa_static_scanner.py --help
docker run --rm --entrypoint python3 ghcr.io/leosec16/mobile-security:latest /skill/tools/generate_findings_reports.py --help
```

The Docker image is **static analysis only**. Dynamic pieces (MobSF, Beetle, Frida, adb, an Android device/emulator) are out of scope for the image — run those on the host. The image (JRE + jadx + Python deps) is roughly **~0.9 GB**.

---

## Using this skill with opencode / Kryak-master

The easiest way to use this skill is inside an opencode workspace.

### Already inside Kryak-master

If your workspace already contains `Kryak-master/`, the skill is already in the correct location:

```text
Kryak-master/
  skills/
    mobile-security/
      SKILL.md
      PROMPT.md
      README.md
      ...
```

The root `opencode.json` discovers skills from the `skills/` folder:

```json
{
  "skills": {
    "paths": ["skills"]
  }
}
```

No additional configuration is needed.

### Using it in another opencode workspace

1. Copy the entire `mobile-security/` folder into the target workspace's `skills/` directory:

   ```powershell
   Copy-Item -Path "skills/mobile-security" `
     -Destination "C:\path\to\other-workspace\skills\mobile-security" -Recurse
   ```

2. Ensure the target workspace's `opencode.json` includes:

   ```json
   {
     "skills": {
       "paths": ["skills"]
     }
   }
   ```

3. Restart opencode or reload the workspace.

---

## Table of contents

1. [What this skill does](#what-this-skill-does)
2. [Choosing an assessment mode](#choosing-an-assessment-mode)
3. [Quick start](#quick-start)
4. [Prerequisites and automated setup](#prerequisites-and-automated-setup)
5. [Usage workflows](#usage-workflows)
   - [iOS static analysis](#ios-static-analysis)
   - [Android static analysis](#android-static-analysis)
   - [MobSF static + dynamic analysis](#mobsf-static--dynamic-analysis)
   - [Standalone Android dynamic analyzer](#standalone-android-dynamic-analyzer-mobsf-free)
   - [Beetle static analysis](#beetle-static-analysis)
   - [End-to-end pipeline](#end-to-end-pipeline)
   - [Hardcoded-secret exploitation tests](#hardcoded-secret-exploitation-tests)
6. [Tool and artifact reference](#tool-and-artifact-reference)
7. [Environment variables](#environment-variables)
8. [Directory structure](#directory-structure)
9. [Troubleshooting](#troubleshooting)
10. [License and disclaimer](#license-and-disclaimer)

---

## What this skill does

The skill provides:

- **iOS static analysis** from a Windows host: extract `.ipa`, inspect `Info.plist`, entitlements, Mach-O headers, embedded frameworks, and search for insecure storage, hardcoded secrets, weak cryptography, ATS bypasses, WebView/JS bridges, jailbreak symbols, and third-party SDKs.
- **Android static analysis** from a Windows host: decompile `.apk` with apktool/jadx, inspect `AndroidManifest.xml`, `network_security_config.xml`, smali, resources, native libraries, exported components, dangerous permissions, privacy/tracking SDK references, and anti-tamper/root symbols.
- **MobSF integration**: upload APK/IPA to a local MobSF server, run static analysis, optionally run dynamic analysis (activity/TLS/Frida) on a rooted Android emulator, and download JSON/PDF reports.
- **Standalone Android dynamic analyzer**: run MobSF-free dynamic analysis directly with Frida + adb, capturing URLs, domains, files, crypto/SSL/storage/API events, and exported-activity behavior.
- **Beetle integration**: upload APK/IPA to a local Beetle Docker instance and download JSON/SARIF/PDF reports.
- **MASTG mapping**: map MobSF and Beetle findings to OWASP MASTG test IDs, with optional file-reference verification against jadx-decompiled sources.
- **Cross-tool comparison**: compare MobSF and Beetle findings grouped by MASTG ID.
- **Deliverables**: generate Markdown, CSV, Excel, and PDF reports, plus a MASVS checklist-aligned final Excel workbook.
- **Hardcoded-secret exploitability tests**: verify whether extracted Maps keys, OAuth credentials, or Basic-Auth pairs are usable outside the app.

---

## Choosing an assessment mode

When you first provide an Android `.apk` to opencode, you will be asked to pick one of two modes:

1. **Static Analysis** — No device needed. The skill decompiles the APK with apktool/jadx, runs the static scanner, maps findings to OWASP MASTG, and produces Markdown/CSV/Excel/PDF reports.
2. **Full Security Assessment** — Static analysis plus runtime testing. This runs MobSF static analysis, MobSF dynamic analysis on a configured rooted Android emulator or device (TLS, activity, Frida), and Beetle SAST if available, then produces the consolidated checklist-aligned Excel report.

iOS `.ipa` files only support **Static Analysis** on a Windows host because dynamic/runtime testing requires macOS or a jailbroken device.

Pick the mode that matches your environment and goals; the skill will not start scanning until you choose.

---

## Quick start

1. Clone or copy the skill into your AI workspace `skills/` folder.
2. Run the automated setup:

   ```powershell
   cd skills/mobile-security
   .\setup_environment.ps1
   ```

3. Run a static scan:

   ```powershell
   # Android
   python tools/android_apk_static_scanner.py

   # iOS
   python tools/ios_ipa_static_scanner.py "C:\path\to\app.ipa"
   ```

4. Or run the full MobSF + Beetle + jadx pipeline:

   ```powershell
   python tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk"
   ```

---

## Prerequisites and automated setup

See `PREREQUISITES.md` for the full checklist.

The included `setup_environment.ps1` script can automatically install and configure most dependencies:

```powershell
# Interactive setup
.\setup_environment.ps1

# Fully unattended setup
.\setup_environment.ps1 -Silent -BeetleRepoUrl "https://git.example.com/beetle.git"

# Custom install directory
.\setup_environment.ps1 -InstallDir "C:\Tools\mobile-security"
```

The installer bootstraps:

- Python 3.10+ and packages from `requirements.txt`
- Java 17+ (via Chocolatey when admin rights are available)
- apktool and jadx (portable downloads)
- Rancher Desktop as the Docker engine (preferred in corporate environments where Docker Desktop is restricted)
- MobSF (clone + venv setup)
- Beetle (clone + Docker Compose check; provide `-BeetleRepoUrl`)
- adb / Android platform-tools
- Genymotion Personal Edition (detects existing install, runs supplied installer, or opens download page)

After setup, a launcher batch file is created at:

```text
<InstallDir>\run-mobile-security-shell.bat
```

Open a fresh PowerShell window or use that launcher so PATH changes take effect.

---

## Usage workflows

### iOS static analysis

```powershell
# Generate a Markdown report from an IPA
python tools/ios_ipa_static_scanner.py "C:\path\to\app.ipa" --out report.md
# Also produces report.evidence.json with exact key values, file paths, and line numbers.
```

For extracted `.app` bundles on macOS/Linux/WSL, use the bash secrets scanner:

```bash
./tools/ios_secrets_scan.sh /path/to/Payload/MyApp.app
```

### Android static analysis

```powershell
# Run from an APK (auto-extracts with apktool; fast resource/native/JS scan)
python tools/android_apk_static_scanner.py --apk app.apk --out-dir reports

# Or run from an already apktool-extracted directory
python tools/android_apk_static_scanner.py --extracted-dir extracted --out-dir reports

# Include the slow smali-code scan for crypto/logging/root checks
python tools/android_apk_static_scanner.py --apk app.apk --out-dir reports

# (Optional) Decompile to Java sources with jadx for the MobSF/Beetle pipeline
python tools/jadx_decompile.py -f app.apk -o sources
```

### MobSF static + dynamic analysis

```powershell
# Static scan only
python tools/mobsf_scanner.py -f "C:\path\to\app.apk"

# Static + dynamic with Frida on a rooted Android emulator
python tools/mobsf_scanner.py -f "C:\path\to\app.apk" `
  --dynamic --dynamic-duration 60 --dynamic-activity-test --dynamic-tls-test --dynamic-frida
```

Configure the analyzer device in `~/.MobSF/config.py`:

```python
ANALYZER_IDENTIFIER = '192.168.235.101:5555'
```

### Standalone Android dynamic analyzer (MobSF-free)

If you prefer not to run the full MobSF server for dynamic testing, the skill includes a lightweight Frida-based dynamic analyzer.

Prerequisites:

- `frida` Python package installed (`python -m pip install frida frida-tools`)
- Rooted Android **ARM** emulator or physical device for full Java hook coverage
- `frida-server` running on the device, or pass the Android `frida-server` binary with `--frida-server`

```powershell
# Basic dynamic run (60 seconds)
python tools/android_dynamic_analyzer.py -f "C:\path\to\app.apk"

# With exported-activity exercise and a custom duration
python tools/android_dynamic_analyzer.py -f "C:\path\to\app.apk" `
  --duration 90 --activity-test

# Stimulate UI interaction during the run to trigger network traffic
python tools/android_dynamic_analyzer.py -f "C:\path\to\app.apk" `
  --duration 60 --monkey-events 50

# Spawn the app with Frida (often works better on Android Studio emulator images)
python tools/android_dynamic_analyzer.py -f "C:\path\to\app.apk" `
  --spawn --duration 60 --monkey-events 50

# Push/start frida-server automatically
python tools/android_dynamic_analyzer.py -f "C:\path\to\app.apk" `
  --frida-server "C:\Tools\frida-server-android-arm64"
```

The analyzer attaches to the running app (or spawns it with Frida via `--spawn`) and hooks Java runtime APIs (URL/HTTP, crypto, storage, IPC, WebView, root/debug checks). If the Frida Java bridge is unavailable on your device (common on some x86_64 emulator images), it automatically falls back to native `libc` hooks for DNS (`getaddrinfo`) and outbound sockets (`connect`), and still captures runtime package metadata, network sockets, and logcat context.

The report produced by this tool uses the same JSON schema as MobSF dynamic analysis, so it can be fed directly into `tools/mobsf_dynamic_mastg_mapper.py` or `tools/generate_checklist_report.py --dynamic`.

### Beetle static analysis

```powershell
python tools/beetle_scanner.py -f "C:\path\to\app.apk"
```

### End-to-end pipeline

```powershell
# Full static pipeline
python tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk"

# Parallel MobSF + Beetle + jadx, plus MobSF dynamic + Frida
python tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" `
  --parallel --dynamic --dynamic-duration 60 --dynamic-tls-test --dynamic-frida

# Include MASVS checklist-aligned Excel report
python tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" `
  --checklist "C:\path\to\Mobile_App_Security_Checklist.xlsx"

# Android: also run the custom static scanner so hardcoded secret values appear
# in the checklist Code Snippet column (auto-extracts APK with apktool)
python tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" `
  --run-android-static --checklist "C:\path\to\Mobile_App_Security_Checklist.xlsx"

# Android: reuse an already apktool-extracted directory
python tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" `
  --run-android-static --android-extracted-dir "C:\path\to\extracted" `
  --checklist "C:\path\to\Mobile_App_Security_Checklist.xlsx"

# Fast mode: skip jadx, run static stages in parallel (no servers/devices)
python tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" `
  --fast --checklist "C:\path\to\Mobile_App_Security_Checklist.xlsx"

# Reports-only: regenerate mappings/comparison/checklist from cached scan JSONs
python tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" `
  --reports-only --checklist "C:\path\to\Mobile_App_Security_Checklist.xlsx"

# Do not kill stale MobSF/jadx Java processes before heavy scans
python tools/mobile_assessment_pipeline.py -f "C:\path\to\app.apk" --no-cleanup
```

### Final MASVS checklist report

```powershell
# Basic Android report from MobSF + Beetle findings
python tools/generate_checklist_report.py `
  -c "Mobile_App_Security_Checklist.xlsx" `
  -m "mobsf_report.json" -b "beetle_findings.json" `
  -o "reports"

# iOS report enriched with exact hardcoded secret values in the Code Snippet column
python tools/generate_checklist_report.py `
  -c "Mobile_App_Security_Checklist.xlsx" `
  -m "mobsf_report.json" `
  --secrets-evidence "report.evidence.json" `
  -o "reports" -t "MyApp iOS"

# Combine multiple evidence files and manual triage
python tools/generate_checklist_report.py `
  -c "Mobile_App_Security_Checklist.xlsx" `
  -m "mobsf_report.json" --no-beetle `
  --secrets-evidence "report.evidence.json" `
  --secrets-evidence "api-key-verification\api_key_evidence.json" `
  --custom-findings "manual-triage.json" `
  --custom-findings "api-key-verification\api_key_evidence.json" `
  -o "reports" -t "MyApp iOS"
```

`--secrets-evidence` (alias `--ios-evidence`) embeds structured secret evidence from `ios_ipa_static_scanner.py` or `android_apk_static_scanner.py` directly into the `Findings` sheet, so key values, file paths, and line numbers appear in the **Code Snippet** column. It is repeatable — pass it once per evidence file and the entries are merged.

`--custom-findings` merges manually-triaged issues (a JSON list under `custom_findings[]` with `mastg_id`, `title`, `severity`, `description`, `paths`, `snippet`, `recommendation`) into the matching MASTG rows. Also repeatable.

### Google API key verification

`tools/verify_google_api_keys.py` extracts every `AIza...` key from a MobSF report and tells you which ones are actually live.

```powershell
# Verify keys found in a MobSF report (at most 4 requests per key)
python tools/verify_google_api_keys.py `
  -r "mobsf_report.json" -o "api-key-verification" `
  --bundle-id "com.example.app"

# Extract only, no network traffic
python tools/verify_google_api_keys.py -r "mobsf_report.json" --no-network

# Print the requests without sending them
python tools/verify_google_api_keys.py -r "mobsf_report.json" --dry-run
```

Each key is classified as `live_unrestricted` (High), `live_restricted` (High), `app_restricted`, `api_not_enabled`, `revoked`, or `unknown`. The output directory gets `api_key_verification.json`, `api_key_verification.md`, and `api_key_evidence.json`, which drops straight into the checklist report via `--secrets-evidence` and `--custom-findings`. See `ref/Google_API_Key_Verification.md`.

The pipeline runs this stage automatically — disable with `--no-api-key-verify`, or use `--no-api-key-network` to extract without live probes.

### react-native-config `.env` extraction

React Native apps using `react-native-config` compile their whole `.env` into `Frameworks/react_native_config.framework/react_native_config` (a Mach-O binary). Recover the plaintext secrets with:

```powershell
python tools/extract_react_native_config.py `
  "Payload/SampleApp.app/Frameworks/react_native_config.framework/react_native_config" `
  -o react_native_config_env.txt --strings react_native_config_strings.txt
```

The tool writes the `.env` as readable `KEY=value` text (API keys, OAuth client secrets, MIGS/payment access codes, APM keys, backend URLs) and prints a masked list of sensitive keys. The pipeline runs it automatically for IPAs (reads the binary straight from the IPA zip) — disable with `--no-rnc-extract`.

### Hardcoded-secret exploitation tests

```powershell
python tools/react_native_config_exploit_poc.py `
  --maps-key "AIza..." --api-url "https://..."
```

---

## Tool and artifact reference

| Artifact | Path | Purpose |
|---|---|---|
| Prerequisites checklist | `PREREQUISITES.md` | Full list of tools, env vars, and verification commands |
| Setup script | `setup_environment.ps1` | Automated installer and prerequisite checker |
| Installer module | `MobileSecurityInstaller.psm1` | Reusable PowerShell install functions |
| Python dependencies | `requirements.txt` | `requests`, `openpyxl`, `fpdf2`, optional `frida` |
| iOS static guide | `ref/OWASP_MASTG_iOS_IPA_Static_Pentest_Guide_Windows.md` | MASTG-aligned iOS test cards |
| Android static guide | `ref/OWASP_MASTG_Android_APK_Static_Pentest_Guide_Windows.md` | MASTG-aligned Android test cards |
| API-key exploitation guide | `ref/Hardcoded_API_Key_Exploitation_Tests.md` | Manual curl test cases |
| Google API key verifier | `tools/verify_google_api_keys.py` | Classify `AIza...` keys as live / restricted / revoked |
| API-key verification guide | `ref/Google_API_Key_Verification.md` | Workflow, classification table, remediation, worked example |
| react-native-config extractor | `tools/extract_react_native_config.py` | Rebuild the plaintext `.env` block from the `react_native_config` Mach-O binary |
| MobSF to MASTG reference | `ref/MobSF_to_MASTG_Mapping.md` | Mapping table |
| iOS scanner | `tools/ios_ipa_static_scanner.py` | Automated iOS static checks |
| Android scanner | `tools/android_apk_static_scanner.py` | Automated Android static checks |
| Android dynamic analyzer | `tools/android_dynamic_analyzer.py` | Standalone Frida-based dynamic analyzer |
| Android dynamic hooks | `tools/android_dynamic_hooks.js` | Frida instrumentation used by the dynamic analyzer |
| iOS secrets scanner | `tools/ios_secrets_scan.sh` | Bash pattern scanner for extracted `.app` |
| Findings report generator | `tools/generate_findings_reports.py` | Markdown/CSV/Excel/PDF reports |
| API-key exploit POC | `tools/react_native_config_exploit_poc.py` | Automated Maps/OAuth/Basic-Auth exploit tests |
| MobSF scanner | `tools/mobsf_scanner.py` | MobSF upload, scan, report download |
| jadx helper | `tools/jadx_decompile.py` | APK to Java/XML sources |
| MobSF static mapper | `tools/mobsf_mastg_mapper.py` | MobSF static findings -> MASTG IDs |
| MobSF dynamic mapper | `tools/mobsf_dynamic_mastg_mapper.py` | MobSF dynamic findings -> MASTG IDs |
| Beetle scanner | `tools/beetle_scanner.py` | Beetle upload, scan, report download |
| Beetle mapper | `tools/beetle_mastg_mapper.py` | Beetle findings -> MASTG IDs |
| Cross-tool comparison | `tools/compare_mobsf_beetle.py` | MobSF vs Beetle grouped by MASTG ID |
| Checklist report | `tools/generate_checklist_report.py` | MASVS-aligned final Excel workbook |
| End-to-end pipeline | `tools/mobile_assessment_pipeline.py` | MobSF + Beetle + jadx + mappers + comparison |

---

## Environment variables

| Variable | Used by | Default |
|---|---|---|
| `JADX_EXE` | jadx, pipeline | `C:\Users\shha0925\Downloads\jadx-1.5.4\bin\jadx.bat` |
| `JADX_OUTPUT_DIR` | jadx | `<workspace>\tmp\jadx-decompiled` |
| `JADX_THREADS` | jadx | `4` |
| `JADX_MEMORY` | jadx | *(none)* |
| `MOBSF_DIR` | MobSF scanner, pipeline | `<InstallDir>\Mobile-Security-Framework-MobSF` |
| `MOBSF_SERVER_URL` | MobSF scanner | `http://127.0.0.1:8000` |
| `MOBSF_API_KEY` | MobSF scanner | derived from `~/.MobSF/secret` |
| `MOBSF_OUTPUT_DIR` | MobSF scanner | `<workspace>\tmp\mobsf-reports` |
| `BEETLE_DIR` | Beetle scanner | `<InstallDir>\beetle` |
| `BEETLE_SERVER_URL` | Beetle scanner | `http://127.0.0.1:9005` |
| `BEETLE_USERNAME` / `BEETLE_PASSWORD` | Beetle scanner | `beetle` / `beetle` |
| `BEETLE_OUTPUT_DIR` | Beetle scanner | `<workspace>\tmp\beetle-reports` |
| `MOBILE_ASSESSMENT_OUTPUT_DIR` | pipeline | `<workspace>\tmp\mobile-assessment` |
| `MOBILE_PIPELINE_MAX_WORKERS` | pipeline | `3` |
| `DYNAMIC_MANIFEST_CACHE_DIR` | standalone analyzer, drozer, pipeline | `<workspace>\tmp\mobile-assessment\manifest-cache` when run through the pipeline; otherwise `<tempdir>\mobile_manifest_cache` |
| `DROZER_VENV` | setup, launcher | `<InstallDir>\venv` |
| `DROZER_EXE` | setup, launcher, pipeline | `<InstallDir>\venv\Scripts\drozer.exe` |
| `DROZER_AGENT_APK` | setup, launcher, pipeline | `<InstallDir>\drozer-agent-3.1.0.apk` |

> **Security note:** never commit real API keys, MobSF secrets, or Beetle credentials to version control.

---

## Directory structure

```text
mobile-security/
|-- README.md                      # This file
|-- SKILL.md                       # opencode skill metadata and usage
|-- PROMPT.md                      # LLM/system prompt for the skill
|-- PREREQUISITES.md               # Full prerequisite checklist
|-- requirements.txt               # Python dependencies
|-- setup_environment.ps1          # Automated setup script
|-- MobileSecurityInstaller.psm1   # PowerShell install module used by setup
|-- ref/                           # Reference guides and mappings
|   |-- OWASP_MASTG_iOS_IPA_Static_Pentest_Guide_Windows.md
|   |-- OWASP_MASTG_Android_APK_Static_Pentest_Guide_Windows.md
|   |-- Hardcoded_API_Key_Exploitation_Tests.md
|   |-- MobSF_to_MASTG_Mapping.md
|   |-- findings_schema_example.json
|-- tools/                         # Automation scripts
|   |-- ios_ipa_static_scanner.py
|   |-- android_apk_static_scanner.py
|   |-- android_dynamic_analyzer.py
|   |-- android_dynamic_hooks.js
|   |-- ios_secrets_scan.sh
|   |-- generate_findings_reports.py
|   |-- react_native_config_exploit_poc.py
|   |-- mobsf_scanner.py
|   |-- jadx_decompile.py
|   |-- mobsf_mastg_mapper.py
|   |-- mobsf_dynamic_mastg_mapper.py
|   |-- beetle_scanner.py
|   |-- beetle_mastg_mapper.py
|   |-- compare_mobsf_beetle.py
|   |-- verify_google_api_keys.py
|   |-- extract_react_native_config.py
|   |-- generate_checklist_report.py
|   |-- mobile_assessment_pipeline.py
```

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `setup_environment.ps1` says admin rights needed | Run PowerShell as Administrator, or use `-InstallDir` under your user profile so portable tools are downloaded there |
| Docker commands not found after Rancher Desktop install | Open a fresh PowerShell window or run `<InstallDir>\run-mobile-security-shell.bat` |
| MobSF secret not found | Start MobSF once manually; it creates `~/.MobSF/secret` |
| Beetle clone fails | Provide `-BeetleRepoUrl` with the correct internal repository URL |
| Genymotion not auto-downloaded | Genymotion Personal requires a login; the installer opens the download page for you. Download the installer and pass `-GenymotionInstallerPath` |
| jadx/apktool downloads fail | Check internet access and proxy settings. The script uses TLS 1.2+ and falls back between BITS and Invoke-WebRequest |
| `android_dynamic_analyzer.py` reports `Java bridge unavailable` | The Frida Java bridge is often unavailable on x86_64 Android Studio emulator images. Try: 1) run with `--spawn` so Frida starts the app before ART is fully initialized; 2) use a rooted ARM system image or physical ARM device; 3) use Genymotion. The report now includes runtime diagnostics (platform, arch, Frida version, Java error) to help confirm the root cause. Native hooks, logcat, and package metadata are still collected as fallback. |

---

## License and disclaimer

Released under the MIT License — see [LICENSE](LICENSE).

**Authorized security testing only.** These tools are provided as-is for authorized security testing, research, and education. Only use them on applications and systems you own or have explicit written permission to test. You are responsible for complying with all applicable laws and agreements (including application store terms and third-party service terms) before testing any target. The authors accept no liability for misuse or for any damage caused by these tools.

This project is not affiliated with or endorsed by OWASP. "MASTG", "MASVS", "Android", "iOS" and other names are trademarks of their respective owners.
