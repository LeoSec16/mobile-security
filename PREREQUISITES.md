# Mobile Security Skill — Prerequisites & Environment Setup

This document lists everything a user needs before running the `mobile-security` skill. Use it as a pre-flight checklist or publish it alongside the skill so consumers know what to install.

> **Scope note:** The skill supports both **static-only** analysis (no jailbreak, no rooted device, no Frida) and **dynamic** analysis for Android when a suitable emulator/device is available. iOS dynamic analysis is out of scope on a Windows host.

## Quick start: automated setup

The skill now includes an installer that can automatically download, install, and configure most prerequisites.

```powershell
# Interactive setup (prompts before large downloads/installs)
.\skills\mobile-security\setup_environment.ps1

# Fully unattended setup
.\skills\mobile-security\setup_environment.ps1 -Silent -BeetleRepoUrl "https://git.example.com/beetle.git"

# Use a custom tools directory
.\skills\mobile-security\setup_environment.ps1 -InstallDir "C:\Tools\mobile-security"
```

The installer can bootstrap:

- Python packages (`requests`, `openpyxl`, `fpdf2`)
- Java 17+ (via Chocolatey when admin rights are available)
- apktool and jadx (portable ZIP/JAR downloads)
- Rancher Desktop (recommended for corporate environments where Docker Desktop is restricted)
- MobSF (clone + venv setup)
- Beetle (clone + Docker Compose check)
- adb / Android platform-tools
- Genymotion Personal Edition (opens download page if installer not supplied)

The installer also creates a launcher batch file (`run-mobile-security-shell.bat`) with all environment variables pre-loaded.

---

## 1. Required baseline (every workflow)

| # | Component | Why it is needed | How to verify |
|---|-----------|------------------|---------------|
| 1.1 | **Python 3.10+** | All automation tools are written in Python. | `python --version` |
| 1.2 | **pip** | To install Python dependencies from `requirements.txt`. | `python -m pip --version` |
| 1.3 | **Git** | To clone MobSF and/or Beetle if you do not already have them. | `git --version` |
| 1.4 | **PowerShell 5.1+ or PowerShell 7+** | Most example commands are written for PowerShell on Windows. | `$PSVersionTable.PSVersion` |

### Install Python dependencies

```powershell
python -m pip install -r skills/mobile-security/requirements.txt
```

The Python packages required are:

- `requests` — REST API calls to MobSF and Beetle.
- `openpyxl` — Excel report generation.
- `fpdf2` — PDF report generation.

---

## 2. Static-only Android analysis

| # | Component | Why it is needed | How to verify |
|---|-----------|------------------|---------------|
| 2.1 | **apktool** 2.8+ | Decompiles APKs to smali/resources. | `apktool --version` |
| 2.2 | **Java 17+** | Required by apktool and jadx. | `java -version` |

> Android-only tools such as `adb`, `aapt`, `drozer`, `objection`, and `Frida` are **only required for dynamic/runtime testing**; they are not needed for static analysis from this skill.

### apktool install hints

- **Run the installer:** `setup_environment.ps1` downloads the portable `apktool.jar` + Windows wrapper and adds it to your user PATH.
- **Chocolatey:** `choco install apktool` (requires elevated prompt).
- **Windows (manual):** Download the latest `apktool.jar` + wrapper script from [https://apktool.org/](https://apktool.org/), place both in a folder on your `PATH`, and ensure `JAVA_HOME` is set.

---

## 3. Enhanced Android analysis (jadx decompilation)

| # | Component | Why it is needed | How to verify |
|---|-----------|------------------|---------------|
| 3.1 | **jadx 1.4.x+ (CLI bundle)** | Decompiles APKs to readable Java sources and XML resources for manual validation. | `<jadx> --version` |

The pipeline expects the jadx CLI executable at:

```text
C:\Users\<username>\Downloads\jadx-1.5.4\bin\jadx.bat
```

You can override the path with the `JADX_EXE` environment variable or the `--jadx-exe` CLI flag. Note that the GUI-only `jadx-gui-*.exe` from `jadx-gui-<version>-win.zip` is **not** suitable for headless decompilation.

### jadx install hints

- **Run the installer:** `setup_environment.ps1` downloads and extracts the jadx CLI bundle, registers it on PATH, and sets `JADX_EXE`.
- **Chocolatey:** `choco install jadx` (requires elevated prompt).
- **Windows (manual):**
  1. Download `jadx-<version>.zip` (the CLI bundle, **not** `jadx-gui-<version>-win.zip`) from [https://github.com/skylot/jadx/releases](https://github.com/skylot/jadx/releases).
  2. Extract it to a folder of your choice, e.g. `C:\Users\<username>\Downloads\jadx-1.5.4`.
  3. Set `JADX_EXE` to the full path of `bin\jadx.bat` (Windows) or `bin/jadx` (Linux/macOS).

---

## 4. Static-only iOS analysis

| # | Component | Why it is needed | How to verify |
|---|-----------|------------------|---------------|
| 4.1 | **Python 3.10+** | The `ios_ipa_static_scanner.py` uses only the Python standard library. | `python --version` |
| 4.2 | **tar or `Expand-Archive`** | IPA files are ZIP archives; either PowerShell or `tar` can extract them. | `tar --version` |

> Optional: `ios_secrets_scan.sh` is a Bash script for extracted `.app` bundles. It requires **Git Bash / WSL / macOS / Linux** and the following POSIX tools: `bash`, `find`, `grep`, `file`, `strings`.

---

## 5. MobSF integration (static + optional dynamic)

| # | Component | Why it is needed | How to verify |
|---|-----------|------------------|---------------|
| 5.1 | **MobSF local installation** | The automation script talks to a local MobSF REST API. | Directory exists at `C:\Users\<username>\Downloads\Mobile-Security-Framework-MobSF` |
| 5.2 | **MobSF Python virtual environment** | The script starts MobSF by activating `venv\Scripts\activate.bat` and running `run.bat`. | `MobSF\venv\Scripts\activate.bat` exists |
| 5.3 | **MobSF REST API key** | The scanner authenticates to the MobSF API. | `~/.MobSF/secret` exists, or set `MOBSF_API_KEY` |
| 5.4 | **Rooted Android emulator or device** *(dynamic only)* | MobSF dynamic analysis installs instrumentation on the device. | Configure `ANALYZER_IDENTIFIER` in `~/.MobSF/config.py` |

### MobSF install hints

- **Run the installer:** `setup_environment.ps1 -BeetleRepoUrl ...` will clone MobSF into `InstallDir\Mobile-Security-Framework-MobSF`, create its Python venv, and run `setup.bat`.
- **Manual:**
  1. Clone the repository:

     ```powershell
     git clone https://github.com/MobSF/Mobile-Security-Framework-MobSF.git
     ```

  2. Follow the official Windows setup guide to create the `venv` and run `setup.bat`.
  3. The first run creates `~/.MobSF/secret`; keep this file secret.

### Dynamic-analysis requirements

- A Genymotion or Android Studio emulator with **root/writable system**.
- The emulator must be reachable via adb (configure `ANALYZER_IDENTIFIER` in `~/.MobSF/config.py`).
- Dynamic analysis is **Android-only**; iOS IPAs get static analysis only.

---

## 6. Beetle integration (static SAST)

| # | Component | Why it is needed | How to verify |
|---|-----------|------------------|---------------|
| 6.1 | **Beetle project directory** | Contains `docker-compose.yml` and the Beetle backend/frontend services. | Directory exists at `C:\Users\<username>\Downloads\beetle` |
| 6.2 | **Docker Engine + Docker Compose v2** | Beetle runs as a set of containers. | `docker --version` and `docker compose version` |
| 6.3 | **Beetle login credentials** | The scanner logs in and obtains a JWT. | Default is `beetle` / `beetle`; change in production |

### Beetle install hints

- **Run the installer:** `setup_environment.ps1 -BeetleRepoUrl "https://git.example.com/beetle.git"` clones Beetle into `InstallDir\beetle`.
- **Manual:**
  1. Obtain the Beetle source/docker-compose project (internal/team distribution or repository).
  2. Ensure Docker Desktop, Rancher Desktop, or another Docker Engine is running.
  3. The scanner will run `docker compose up -d` automatically if Beetle is not already reachable.

---

## 7. End-to-end pipeline (everything together)

To run `tools/mobile_assessment_pipeline.py`, you need **all** of the above static-analysis components:

- Python + `requirements.txt` packages
- apktool + Java
- jadx
- MobSF (for static scan; dynamic is optional)
- Beetle + Docker

The pipeline will skip Android-only steps automatically for iOS IPAs.

---

## 8. Optional: hardcoded-secret exploitability tests

| # | Component | Why it is needed | How to verify |
|---|-----------|------------------|---------------|
| 8.1 | **Internet access** | The POC script calls real Google Maps/ OAuth/ Apigee endpoints to verify leaked keys. | `curl https://maps.googleapis.com` |
| 8.2 | **`openpyxl`** | Already covered by `requirements.txt`. | `python -c "import openpyxl"` |

---

## 9. Quick pre-flight checklist

Before running any tool, confirm the following commands succeed:

```powershell
python --version                     # 3.10+
python -m pip --version              # pip available
python -c "import requests, openpyxl, fpdf"  # Python deps installed
apktool --version                    # 2.8+
java -version                        # 17+
& "C:\Users\...\jadx-1.5.4\bin\jadx.bat" --version   # CLI jadx
docker --version                     # if using Beetle
docker compose version               # if using Beetle
Test-Path ~/.MobSF/secret            # if using MobSF auto-start
```

---

## 10. Environment variables summary

| Variable | Used by | Default |
|----------|---------|---------|
| `JADX_EXE` | `jadx_decompile.py`, pipeline | `C:\Users\<username>\Downloads\jadx-1.5.4\bin\jadx.bat` |
| `JADX_OUTPUT_DIR` | `jadx_decompile.py` | `<workspace>\tmp\jadx-decompiled` |
| `JADX_THREADS` | `jadx_decompile.py` | `4` |
| `JADX_MEMORY` | `jadx_decompile.py` | *(none)* |
| `MOBSF_DIR` | `mobsf_scanner.py`, pipeline | `C:\Users\<username>\Downloads\Mobile-Security-Framework-MobSF` |
| `MOBSF_SERVER_URL` | `mobsf_scanner.py` | `http://127.0.0.1:8000` |
| `MOBSF_API_KEY` | `mobsf_scanner.py` | derived from `~/.MobSF/secret` |
| `MOBSF_OUTPUT_DIR` | `mobsf_scanner.py` | `<workspace>\tmp\mobsf-reports` |
| `BEETLE_DIR` | `beetle_scanner.py` | `C:\Users\<username>\Downloads\beetle` |
| `BEETLE_SERVER_URL` | `beetle_scanner.py` | `http://127.0.0.1:9005` |
| `BEETLE_USERNAME` / `BEETLE_PASSWORD` | `beetle_scanner.py` | `beetle` / `beetle` |
| `BEETLE_OUTPUT_DIR` | `beetle_scanner.py` | `<workspace>\tmp\beetle-reports` |
| `MOBILE_ASSESSMENT_OUTPUT_DIR` | pipeline | `<workspace>\tmp\mobile-assessment` |
| `MOBILE_PIPELINE_MAX_WORKERS` | pipeline | `3` |

> **Security note:** Never commit real API keys, MobSF secrets, or Beetle credentials to version control.

---

## 11. Automated vs. manual installation

| Component | Automated by `setup_environment.ps1`? | Notes |
|-----------|--------------------------------------|-------|
| Python packages | ✅ Yes | Installs from `requirements.txt`. |
| Java 17+ | ✅ Yes (Chocolatey, admin required) | Falls back to manual-install message if no admin rights. |
| apktool | ✅ Yes | Portable download; Chocolatey if admin. |
| jadx | ✅ Yes | Portable download into `InstallDir`. |
| Rancher Desktop / Docker | ✅ Rancher Desktop via Chocolatey (admin) | If Docker is already on PATH, the script validates it. |
| MobSF | ✅ Yes | Clones repo and runs `setup.bat` to create venv. |
| Beetle | ✅ Yes | Clones repo; you must supply `-BeetleRepoUrl`. |
| adb | ✅ Yes | Downloads Android platform-tools ZIP. |
| Genymotion | ⚠️ Assisted | Auto-detects existing install; downloads/runs installer if `-GenymotionInstallerPath` is supplied; otherwise opens the Genymotion download page. |
| Rooted Android device / AVD | ❌ No | Requires user configuration and hardware acceleration. |

> **Corporate Docker note:** Docker Desktop is often restricted. The installer defaults to **Rancher Desktop** (free for commercial use) and adds its `docker.exe` directory to PATH. Native `docker` and `docker compose` commands work with Rancher Desktop.

---

## 12. Platform support

| Workflow | Windows | macOS | Linux |
|----------|---------|-------|-------|
| iOS static (Python scanner) | ✅ | ✅ | ✅ |
| iOS secrets scan (`ios_secrets_scan.sh`) | ✅ via WSL/Git Bash | ✅ | ✅ |
| Android static with apktool | ✅ | ✅ | ✅ |
| Android jadx decompile | ✅ | ✅ | ✅ |
| MobSF static scan | ✅ | ✅ | ✅ |
| MobSF dynamic scan | ✅ (emulator required) | ✅ (emulator/device) | ✅ (emulator/device) |
| Beetle SAST | ✅ (Docker required) | ✅ (Docker required) | ✅ (Docker required) |

---

## 13. Need help?

If a prerequisite check fails:

1. Look at the **How to verify** column above and run the command manually.
2. Set the matching environment variable to point to your installation.
3. For MobSF/Beetle, start the server manually first and pass `--no-auto-start` to the scanner.
4. For `android_dynamic_analyzer.py` reporting `Java bridge unavailable` on an Android Studio emulator, try the `--spawn` flag or switch to a rooted ARM system image / physical device.
5. Open `skills/mobile-security/PREREQUISITES.md` and `setup_environment.ps1` for the latest checklist.
