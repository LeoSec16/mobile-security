#requires -Version 5.1
<#
.SYNOPSIS
    Bootstrap / verify prerequisites for the mobile-security skill.

.DESCRIPTION
    Checks and, when possible, installs the dependencies required by the
    mobile-security skill. It uses Chocolatey when available and admin rights
    are present, and falls back to portable ZIP/JAR downloads into a user
    directory. Rancher Desktop is preferred over Docker Desktop in corporate
    environments where Docker Desktop is restricted.

.PARAMETER InstallDir
    Base directory for portable tools and cloned projects.
    Default: $env:USERPROFILE\Downloads\mobile-security-tools

.PARAMETER SkillDir
    Path to the mobile-security skill directory.
    Default: directory containing this script.

.PARAMETER Silent
    Run without prompts. Use defaults and fail/continue on decisions.

.PARAMETER Force
    Reinstall tools even if they already exist.

.PARAMETER SkipPythonDeps
    Skip installing Python packages from requirements.txt.

.PARAMETER SkipMobSF
    Skip MobSF clone/setup.

.PARAMETER SkipBeetle
    Skip Beetle clone/setup.

.PARAMETER SkipDynamicTools
    Skip adb and Genymotion setup.

.PARAMETER SkipDrozer
    Skip drozer (Python venv + agent APK) setup.

.PARAMETER MobSFRepoUrl
    Git URL for MobSF.

.PARAMETER BeetleRepoUrl
    Git URL for Beetle (required unless Beetle is pre-staged).

.PARAMETER GenymotionInstallerPath
    Path to a downloaded Genymotion installer EXE.

.PARAMETER LogFile
    Path to write a setup log.

.EXAMPLE
    .\setup_environment.ps1

.EXAMPLE
    .\setup_environment.ps1 -Silent -BeetleRepoUrl "https://git.example.com/beetle.git"

.EXAMPLE
    .\setup_environment.ps1 -InstallDir "C:\Tools\mobile-security" -Force
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$InstallDir = (Join-Path $env:USERPROFILE 'Downloads\mobile-security-tools'),
    [string]$SkillDir = '',
    [switch]$Silent,
    [switch]$Force,
    [switch]$SkipPythonDeps,
    [switch]$SkipMobSF,
    [switch]$SkipBeetle,
    [switch]$SkipDynamicTools,
    [switch]$SkipDrozer,
    [string]$MobSFRepoUrl = 'https://github.com/MobSF/Mobile-Security-Framework-MobSF.git',
    [string]$BeetleRepoUrl = '',
    [string]$GenymotionInstallerPath = '',
    [string]$LogFile = ''
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($SkillDir)) {
    $SkillDir = Split-Path -Parent $MyInvocation.MyCommand.Path
}
$ModulePath = Join-Path $SkillDir 'MobileSecurityInstaller.psm1'
if (-not (Test-Path -LiteralPath $ModulePath)) {
    throw "Installer module not found: $ModulePath"
}
Import-Module $ModulePath -Force

if ([string]::IsNullOrWhiteSpace($LogFile)) {
    $logDir = Join-Path $InstallDir 'logs'
    New-Item -ItemType Directory -Path $logDir -Force | Out-Null
    $LogFile = Join-Path $logDir "setup_$(Get-Date -Format 'yyyyMMdd_HHmmss').log"
}
Set-InstallerLogFile -Path $LogFile
Write-InstallerLog "Starting mobile-security setup. InstallDir=$InstallDir Silent=$Silent" 'INFO'

if (-not (Test-IsAdmin)) {
    Write-InstallerLog 'Running without administrator rights. System-wide installs and Chocolatey will be skipped; portable tools will be downloaded to the user profile.' 'WARN'
}

New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null

# ---------------------------------------------------------------------------
# Helper: ask user if not in silent mode
# ---------------------------------------------------------------------------
function Request-Confirmation {
    param([string]$Message)
    if ($Silent) { return $true }
    $resp = Read-Host "$Message [y/N]"
    return $resp -match '^[Yy]'
}

# ---------------------------------------------------------------------------
# 1. Python baseline
# ---------------------------------------------------------------------------
Write-InstallerLog '--- Python baseline ---'
$pyVer = Get-PythonVersion
if ($pyVer -and $pyVer.Major -eq 3 -and $pyVer.Minor -ge 10) {
    Write-InstallerLog "Python $pyVer found." 'SUCCESS'
}
else {
    Write-InstallerLog 'Python 3.10+ not found.' 'WARN'
    if ((Test-IsAdmin) -and (Request-Confirmation 'Install Python via Chocolatey?')) {
        Install-ChocolateyPackage -PackageName 'python' -ExecutableName 'python' -Force:$Force
    }
    else {
        Write-InstallerLog 'Please install Python 3.10+ manually from https://www.python.org/downloads/' 'ERROR'
    }
}

$venvDir = Join-Path $InstallDir 'venv'
$venvPython = Join-Path $venvDir 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $venvPython)) {
    Write-InstallerLog "Creating mobile-security Python virtual environment at $venvDir ..."
    $proc = Start-Process -FilePath 'python' -ArgumentList @('-m', 'venv', "$venvDir") -Wait -PassThru -NoNewWindow
    if ($proc.ExitCode -ne 0) {
        Write-InstallerLog 'Failed to create mobile-security virtual environment; Python dependencies will be installed into the active interpreter.' 'WARN'
        $venvPython = 'python'
    }
}

if (-not $SkipPythonDeps) {
    $reqFile = Join-Path $SkillDir 'requirements.txt'
    Install-RequiredPythonModules -RequirementsFile $reqFile -PythonExe $venvPython | Out-Null
}

# ---------------------------------------------------------------------------
# 2. Java baseline
# ---------------------------------------------------------------------------
Write-InstallerLog '--- Java baseline ---'
$javaVer = Get-JavaVersion
if ($javaVer -and $javaVer.Major -ge 17) {
    Write-InstallerLog "Java $javaVer found." 'SUCCESS'
}
else {
    Write-InstallerLog 'Java 17+ not found.' 'WARN'
    if (Request-Confirmation 'Install Java 17 via Chocolatey?') {
        Install-JavaRuntime -UseChocolatey:(Test-IsAdmin) -InstallDir $InstallDir | Out-Null
    }
}

# ---------------------------------------------------------------------------
# 3. apktool
# ---------------------------------------------------------------------------
Write-InstallerLog '--- apktool ---'
if (-not (Test-CommandExists 'apktool')) {
    if ((Test-IsAdmin) -and (Request-Confirmation 'Install apktool via Chocolatey?')) {
        Install-ChocolateyPackage -PackageName 'apktool' -ExecutableName 'apktool' | Out-Null
    }
    elseif (Request-Confirmation 'Download portable apktool?') {
        Install-ApktoolPortable -InstallDir $InstallDir | Out-Null
    }
}
else {
    Write-InstallerLog "apktool found at $(Get-CommandPathSafe 'apktool')" 'SUCCESS'
}

# ---------------------------------------------------------------------------
# 4. jadx
# ---------------------------------------------------------------------------
Write-InstallerLog '--- jadx ---'
$jadxResolved = $null
foreach ($candidate in @($env:JADX_EXE, (Join-Path $InstallDir 'jadx-1.5.6\bin\jadx.bat'), 'jadx', 'jadx.exe')) {
    if ([string]::IsNullOrWhiteSpace($candidate)) { continue }
    if ((Test-Path -LiteralPath $candidate) -or (Test-CommandExists $candidate)) {
        $jadxResolved = $candidate
        break
    }
}
if (-not $jadxResolved) {
    if (Request-Confirmation 'Download portable jadx 1.5.6?') {
        Install-JadxPortable -InstallDir $InstallDir | Out-Null
    }
}
else {
    Write-InstallerLog "jadx found at $jadxResolved" 'SUCCESS'
    if (Test-Path -LiteralPath $jadxResolved) {
        Set-UserEnvironmentVariable -Name 'JADX_EXE' -Value $jadxResolved
    }
}

# ---------------------------------------------------------------------------
# 5. Docker / Rancher Desktop
# ---------------------------------------------------------------------------
Write-InstallerLog '--- Docker / Rancher Desktop ---'
if (-not (Test-CommandExists 'docker')) {
    Write-InstallerLog 'docker not on PATH.' 'WARN'
    if (Request-Confirmation 'Install Rancher Desktop via Chocolatey?') {
        Install-RancherDesktop -UseChocolatey:(Test-IsAdmin) | Out-Null
    }
}
Start-RancherDesktopIfNeeded -TimeoutSeconds 180 | Out-Null

# ---------------------------------------------------------------------------
# 6. MobSF
# ---------------------------------------------------------------------------
if (-not $SkipMobSF) {
    Write-InstallerLog '--- MobSF ---'
    $mobsfDir = Join-Path $InstallDir 'Mobile-Security-Framework-MobSF'
    if ((Test-Path -LiteralPath $mobsfDir) -and (-not $Force)) {
        Write-InstallerLog "MobSF found at $mobsfDir" 'SUCCESS'
        Set-UserEnvironmentVariable -Name 'MOBSF_DIR' -Value $mobsfDir
    }
    else {
        if (Request-Confirmation "Clone MobSF from $MobSFRepoUrl ?") {
            Install-MobSF -InstallDir $InstallDir -RepoUrl $MobSFRepoUrl -Force:$Force | Out-Null
        }
    }
}

# ---------------------------------------------------------------------------
# 7. Beetle
# ---------------------------------------------------------------------------
if (-not $SkipBeetle) {
    Write-InstallerLog '--- Beetle ---'
    $beetleDir = Join-Path $InstallDir 'beetle'
    if ((Test-Path -LiteralPath $beetleDir) -and (-not $Force)) {
        Write-InstallerLog "Beetle found at $beetleDir" 'SUCCESS'
        Set-UserEnvironmentVariable -Name 'BEETLE_DIR' -Value $beetleDir
    }
    else {
        if ([string]::IsNullOrWhiteSpace($BeetleRepoUrl)) {
            Write-InstallerLog 'BeetleRepoUrl not provided. Skipping Beetle clone. Use -BeetleRepoUrl or stage the project manually.' 'WARN'
        }
        elseif (Request-Confirmation "Clone Beetle from $BeetleRepoUrl ?") {
            Install-Beetle -InstallDir $InstallDir -RepoUrl $BeetleRepoUrl -Force:$Force | Out-Null
        }
    }
}

# ---------------------------------------------------------------------------
# 8. Dynamic analysis tools
# ---------------------------------------------------------------------------
if (-not $SkipDynamicTools) {
    Write-InstallerLog '--- ADB / Android platform-tools ---'
    if (-not (Test-CommandExists 'adb')) {
        if (Request-Confirmation 'Download Android platform-tools (adb)?') {
            Install-AdbPortable -InstallDir $InstallDir | Out-Null
        }
    }
    else {
        Write-InstallerLog "adb found at $(Get-CommandPathSafe 'adb')" 'SUCCESS'
    }

    Write-InstallerLog '--- Genymotion ---'
    Install-Genymotion -InstallDir $InstallDir -InstallerPath $GenymotionInstallerPath | Out-Null
}

# ---------------------------------------------------------------------------
# 9. drozer
# ---------------------------------------------------------------------------
if (-not $SkipDrozer) {
    Write-InstallerLog '--- drozer ---'
    Install-Drozer -InstallDir $InstallDir | Out-Null
}

# ---------------------------------------------------------------------------
# 10. Launcher script and final verification
# ---------------------------------------------------------------------------
New-LauncherScript -InstallDir $InstallDir -SkillDir $SkillDir

Write-InstallerLog '--- Final verification ---'
$checks = @(
    @{ Name = 'python'; Test = { (Get-PythonVersion) -ne $null } }
    @{ Name = 'requests'; Test = { (cmd /c "python -c `"import requests`" 2>&1"); return $LASTEXITCODE -eq 0 } }
    @{ Name = 'openpyxl'; Test = { (cmd /c "python -c `"import openpyxl`" 2>&1"); return $LASTEXITCODE -eq 0 } }
    @{ Name = 'fpdf'; Test = { (cmd /c "python -c `"import fpdf`" 2>&1"); return $LASTEXITCODE -eq 0 } }
    @{ Name = 'java'; Test = { (Get-JavaVersion) -ne $null } }
    @{ Name = 'apktool'; Test = { Test-CommandExists 'apktool' } }
    @{ Name = 'jadx'; Test = { (-not [string]::IsNullOrWhiteSpace($env:JADX_EXE)) -or (Test-CommandExists 'jadx') } }
    @{ Name = 'docker'; Test = { Test-CommandExists 'docker' } }
    @{ Name = 'git'; Test = { Test-CommandExists 'git' } }
    @{ Name = 'drozer'; Test = { (-not [string]::IsNullOrWhiteSpace($env:DROZER_EXE)) -and (Test-Path -LiteralPath $env:DROZER_EXE) } }
)
$failures = 0
foreach ($c in $checks) {
    $ok = & $c.Test
    if ($ok) {
        Write-InstallerLog "[PASS] $($c.Name)" 'SUCCESS'
    }
    else {
        Write-InstallerLog "[FAIL] $($c.Name)" 'WARN'
        $failures++
    }
}

Write-InstallerLog "Setup log saved to: $LogFile" 'INFO'
if ($failures -eq 0) {
    Write-InstallerLog 'All core prerequisites are satisfied.' 'SUCCESS'
}
else {
    Write-InstallerLog "$failures prerequisite(s) still missing. Review the log and install them manually." 'WARN'
}
Write-InstallerLog "Launch a fresh PowerShell window (or use $InstallDir\run-mobile-security-shell.bat) so PATH changes take effect." 'INFO'
