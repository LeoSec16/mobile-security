# Mobile Security Skill Installer Module
# Reusable functions for installing and configuring mobile-security prerequisites.

$script:LogFile = $null

function Set-InstallerLogFile {
    param([string]$Path)
    $script:LogFile = $Path
}

function Write-InstallerLog {
    param(
        [Parameter(Mandatory)]
        [string]$Message,
        [ValidateSet('INFO', 'WARN', 'ERROR', 'SUCCESS')]
        [string]$Level = 'INFO'
    )
    $ts = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
    $line = "[$ts] [$Level] $Message"
    switch ($Level) {
        'ERROR'   { Write-Host $line -ForegroundColor Red }
        'WARN'    { Write-Host $line -ForegroundColor Yellow }
        'SUCCESS' { Write-Host $line -ForegroundColor Green }
        default   { Write-Host $line }
    }
    if ($script:LogFile) {
        Add-Content -Path $script:LogFile -Value $line -ErrorAction SilentlyContinue
    }
}

function Test-IsAdmin {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-UrlWithRetry {
    param(
        [Parameter(Mandatory)]
        [string]$Url,
        [Parameter(Mandatory)]
        [string]$OutFile,
        [int]$MaxAttempts = 3,
        [string]$UserAgent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.0'
    )
    # Ensure TLS 1.2+ is enabled for older PowerShell / .NET defaults.
    try {
        [System.Net.ServicePointManager]::SecurityProtocol =
            [System.Net.SecurityProtocolType]::Tls12 -bor
            [System.Net.SecurityProtocolType]::Tls13
    }
    catch { }

    for ($i = 1; $i -le $MaxAttempts; $i++) {
        try {
            Write-InstallerLog "Downloading $Url (attempt $i/$MaxAttempts)..."
            # Try BITS first for large binary files; fall back to Invoke-WebRequest.
            $bitsOk = $false
            if (Get-Command Start-BitsTransfer -ErrorAction SilentlyContinue) {
                try {
                    Start-BitsTransfer -Source $Url -Destination $OutFile -ErrorAction Stop
                    $bitsOk = $true
                }
                catch {
                    Write-InstallerLog "BITS transfer failed, falling back to Invoke-WebRequest: $_" 'WARN'
                }
            }
            if (-not $bitsOk) {
                Invoke-WebRequest -Uri $Url -OutFile $OutFile -UseBasicParsing -UserAgent $UserAgent -MaximumRedirection 5 -ErrorAction Stop
            }
            if ((Test-Path -LiteralPath $OutFile) -and (Get-Item -LiteralPath $OutFile).Length -gt 0) {
                return $true
            }
        }
        catch {
            Write-InstallerLog "Download attempt $i failed: $_" 'WARN'
            Start-Sleep -Seconds 5
        }
    }
    return $false
}

function Add-ToUserPath {
    param([Parameter(Mandatory)][string]$Directory)
    if (-not (Test-Path -LiteralPath $Directory)) {
        Write-InstallerLog "Cannot add to PATH; directory not found: $Directory" 'WARN'
        return
    }
    $current = [Environment]::GetEnvironmentVariable('Path', 'User')
    if ($current -split ';' -contains $Directory) {
        Write-InstallerLog "Already in user PATH: $Directory" 'INFO'
        return
    }
    $newPath = "$current;$Directory" -replace ';+', ';'
    [Environment]::SetEnvironmentVariable('Path', $newPath, 'User')
    $env:Path = "$env:Path;$Directory"
    Write-InstallerLog "Added to user PATH: $Directory" 'SUCCESS'
}

function Set-UserEnvironmentVariable {
    param(
        [Parameter(Mandatory)][string]$Name,
        [Parameter(Mandatory)][string]$Value
    )
    [Environment]::SetEnvironmentVariable($Name, $Value, 'User')
    [Environment]::SetEnvironmentVariable($Name, $Value, 'Process')
    Write-InstallerLog "Set env var $Name=$Value" 'INFO'
}

function Test-CommandExists {
    param([Parameter(Mandatory)][string]$Name)
    return $null -ne (Get-Command $Name -ErrorAction SilentlyContinue)
}

function Get-CommandPathSafe {
    param([Parameter(Mandatory)][string]$Name)
    $cmd = Get-Command $Name -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

function Get-PythonVersion {
    if (-not (Test-CommandExists 'python')) { return $null }
    $verString = cmd /c "python --version 2>&1"
    if ($verString -match 'Python (?<major>\d+)\.(?<minor>\d+)\.(?<patch>\d+)') {
        return [version]"$($Matches['major']).$($Matches['minor']).$($Matches['patch'])"
    }
    return $null
}

function Get-JavaVersion {
    if (-not (Test-CommandExists 'java')) { return $null }
    $verString = cmd /c "java -version 2>&1" | Select-Object -First 1
    # Match either "version \"25\" 2025-...\" or \"version 1.8.0_xxx\" or \"17.0.x\"
    if ($verString -match 'version "?(?<major>\d+)(\.(?<minor>\d+))?(\.(?<patch>\d+))?') {
        $major = [int]$Matches['major']
        $minor = if ($Matches['minor']) { [int]$Matches['minor'] } else { 0 }
        $patch = if ($Matches['patch']) { [int]$Matches['patch'] } else { 0 }
        # Old Java used 1.x scheme
        if ($major -eq 1 -and $Matches['minor']) { $major = $minor }
        return [version]"$major.$minor.$patch"
    }
    return $null
}

function Install-Chocolatey {
    if (Test-CommandExists 'choco') {
        Write-InstallerLog 'Chocolatey already installed.' 'SUCCESS'
        return $true
    }
    if (-not (Test-IsAdmin)) {
        Write-InstallerLog 'Chocolatey not found and admin rights are required to install it.' 'ERROR'
        return $false
    }
    Write-InstallerLog 'Installing Chocolatey...'
    try {
        Set-ExecutionPolicy Bypass -Scope Process -Force
        [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
        $installScript = Join-Path $env:TEMP 'choco_install.ps1'
        Invoke-WebRequest -Uri 'https://community.chocolatey.org/install.ps1' -OutFile $installScript -UseBasicParsing
        & $installScript | Out-Host
        if (Test-CommandExists 'choco') {
            Write-InstallerLog 'Chocolatey installed successfully.' 'SUCCESS'
            return $true
        }
    }
    catch {
        Write-InstallerLog "Failed to install Chocolatey: $_" 'ERROR'
    }
    return $false
}

function Install-ChocolateyPackage {
    param(
        [Parameter(Mandatory)][string]$PackageName,
        [string]$ExecutableName = $PackageName,
        [version]$MinimumVersion = $null,
        [switch]$Force
    )
    if (Test-CommandExists $ExecutableName) {
        Write-InstallerLog "$ExecutableName already on PATH." 'SUCCESS'
        return $true
    }
    if (-not (Test-IsAdmin)) {
        Write-InstallerLog "Admin rights required to install $PackageName via Chocolatey." 'WARN'
        return $false
    }
    if (-not (Test-CommandExists 'choco')) {
        if (-not (Install-Chocolatey)) { return $false }
    }
    $versionArg = if ($MinimumVersion) { "--version=$MinimumVersion" } else { '' }
    Write-InstallerLog "Installing $PackageName via Chocolatey..."
    try {
        $args = @('install', $PackageName, '-y', '--no-progress')
        if ($versionArg) { $args += $versionArg }
        if ($Force) { $args += '--force' }
        $proc = Start-Process -FilePath 'choco' -ArgumentList $args -Wait -PassThru -NoNewWindow
        if ($proc.ExitCode -eq 0) {
            Write-InstallerLog "$PackageName installed via Chocolatey." 'SUCCESS'
            return $true
        }
    }
    catch {
        Write-InstallerLog "Chocolatey install of $PackageName failed: $_" 'WARN'
    }
    return $false
}

function Install-RequiredPythonModules {
    param(
        [Parameter(Mandatory)][string]$RequirementsFile,
        [string]$PythonExe = 'python'
    )
    if (-not (Test-Path -LiteralPath $RequirementsFile)) {
        Write-InstallerLog "requirements.txt not found at $RequirementsFile" 'ERROR'
        return $false
    }
    Write-InstallerLog "Installing Python dependencies from $RequirementsFile using $PythonExe ..."
    try {
        $proc = Start-Process -FilePath $PythonExe -ArgumentList @('-m', 'pip', 'install', '-r', "$RequirementsFile", '--quiet') -Wait -PassThru -NoNewWindow
        if ($proc.ExitCode -eq 0) {
            Write-InstallerLog 'Python dependencies installed.' 'SUCCESS'
            return $true
        }
    }
    catch {
        Write-InstallerLog "pip install failed: $_" 'ERROR'
    }
    return $false
}

function Install-JavaRuntime {
    param(
        [switch]$UseChocolatey,
        [string]$InstallDir
    )
    $existing = Get-JavaVersion
    if ($existing -and $existing.Major -ge 17) {
        Write-InstallerLog "Java $existing already installed." 'SUCCESS'
        return $true
    }
    if ($UseChocolatey -and (Test-IsAdmin)) {
        if (Install-ChocolateyPackage -PackageName 'temurin17' -ExecutableName 'java') {
            return $true
        }
    }
    Write-InstallerLog 'Please install Java 17+ manually (Eclipse Temurin recommended).' 'WARN'
    return $false
}

function Get-GitHubReleaseAssetUrl {
    param(
        [Parameter(Mandatory)][string]$Repo,
        [string]$Version = 'latest',
        [string]$Pattern = '*.jar'
    )
    $apiUrl = if ($Version -eq 'latest') {
        "https://api.github.com/repos/$Repo/releases/latest"
    }
    else {
        "https://api.github.com/repos/$Repo/releases/tags/$Version"
    }
    try {
        $response = Invoke-WebRequest -Uri $apiUrl -UseBasicParsing -UserAgent 'mobile-security-setup' -MaximumRedirection 5 -ErrorAction Stop
        $release = $response.Content | ConvertFrom-Json
        foreach ($asset in $release.assets) {
            if ($asset.name -like $Pattern) {
                return $asset.browser_download_url
            }
        }
    }
    catch {
        Write-InstallerLog "Failed to query GitHub release for $Repo`: $_" 'WARN'
    }
    return $null
}

function Install-ApktoolPortable {
    param(
        [Parameter(Mandatory)][string]$InstallDir,
        [string]$Version = 'latest'
    )
    $apkDir = Join-Path $InstallDir 'apktool'
    $jarFile = Join-Path $apkDir 'apktool.jar'
    $batFile = Join-Path $apkDir 'apktool.bat'
    if ((Test-Path -LiteralPath $jarFile) -and (Test-Path -LiteralPath $batFile)) {
        Add-ToUserPath -Directory $apkDir
        Write-InstallerLog "apktool already present at $apkDir" 'SUCCESS'
        return $true
    }
    New-Item -ItemType Directory -Path $apkDir -Force | Out-Null
    $assetUrl = Get-GitHubReleaseAssetUrl -Repo 'iBotPeaches/Apktool' -Version $Version -Pattern 'apktool_*.jar'
    if (-not $assetUrl) {
        Write-InstallerLog 'Could not determine apktool download URL from GitHub.' 'ERROR'
        return $false
    }
    $ok = Get-UrlWithRetry -Url $assetUrl -OutFile $jarFile
    if (-not $ok) { return $false }
    $ok = Get-UrlWithRetry -Url 'https://raw.githubusercontent.com/iBotPeaches/Apktool/master/scripts/windows/apktool.bat' -OutFile $batFile
    if (-not $ok) { return $false }
    Add-ToUserPath -Directory $apkDir
    Write-InstallerLog "apktool installed at $apkDir" 'SUCCESS'
    return $true
}

function Install-JadxPortable {
    param(
        [Parameter(Mandatory)][string]$InstallDir,
        [string]$Version = '1.5.6'
    )
    $jadxDir = Join-Path $InstallDir "jadx-$Version"
    $jadxExe = Join-Path $jadxDir "bin\jadx.bat"
    $binDir = Join-Path $jadxDir 'bin'
    if (Test-Path -LiteralPath $jadxExe) {
        Add-ToUserPath -Directory $binDir
        Set-UserEnvironmentVariable -Name 'JADX_EXE' -Value $jadxExe
        Write-InstallerLog "jadx already present at $jadxDir" 'SUCCESS'
        return $true
    }
    $zipFile = Join-Path $InstallDir "jadx-$Version.zip"
    $url = "https://github.com/skylot/jadx/releases/download/v$Version/jadx-$Version.zip"
    $ok = Get-UrlWithRetry -Url $url -OutFile $zipFile
    if (-not $ok) { return $false }
    try {
        New-Item -ItemType Directory -Path $jadxDir -Force | Out-Null
        Expand-Archive -Path $zipFile -DestinationPath $jadxDir -Force
        Remove-Item -Path $zipFile -Force -ErrorAction SilentlyContinue
    }
    catch {
        Write-InstallerLog "Failed to extract jadx: $_" 'ERROR'
        return $false
    }
    if (-not (Test-Path -LiteralPath $jadxExe)) {
        Write-InstallerLog "jadx executable not found after extraction at $jadxExe" 'ERROR'
        return $false
    }
    Add-ToUserPath -Directory $binDir
    Set-UserEnvironmentVariable -Name 'JADX_EXE' -Value $jadxExe
    Write-InstallerLog "jadx installed at $jadxExe" 'SUCCESS'
    return $true
}

function Install-AdbPortable {
    param([Parameter(Mandatory)][string]$InstallDir)
    $adbDir = Join-Path $InstallDir 'android-platform-tools'
    $adbExe = Join-Path $adbDir 'adb.exe'
    if (Test-Path -LiteralPath $adbExe) {
        Add-ToUserPath -Directory $adbDir
        Write-InstallerLog "adb already present at $adbExe" 'SUCCESS'
        return $true
    }
    New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
    $zipFile = Join-Path $InstallDir 'platform-tools-latest-windows.zip'
    $ok = Get-UrlWithRetry -Url 'https://dl.google.com/android/repository/platform-tools-latest-windows.zip' -OutFile $zipFile
    if (-not $ok) { return $false }
    try {
        Expand-Archive -Path $zipFile -DestinationPath $InstallDir -Force
        Remove-Item -Path $zipFile -Force -ErrorAction SilentlyContinue
    }
    catch {
        Write-InstallerLog "Failed to extract adb: $_" 'ERROR'
        return $false
    }
    $extracted = Join-Path $InstallDir 'platform-tools'
    if (Test-Path -LiteralPath $extracted) {
        Move-Item -Path $extracted -Destination $adbDir -Force
    }
    if (-not (Test-Path -LiteralPath $adbExe)) {
        Write-InstallerLog "adb.exe not found after extraction" 'ERROR'
        return $false
    }
    Add-ToUserPath -Directory $adbDir
    Write-InstallerLog "adb installed at $adbDir" 'SUCCESS'
    return $true
}

function Install-Drozer {
    param(
        [Parameter(Mandatory)][string]$InstallDir,
        [string]$Version = '3.1.0'
    )
    $venvDir = Join-Path $InstallDir 'venv'
    $venvPython = Join-Path $venvDir 'Scripts\python.exe'
    $venvPip = Join-Path $venvDir 'Scripts\python.exe'
    $drozerExe = Join-Path $venvDir 'Scripts\drozer.exe'

    # Reuse an existing drozer installation in the venv.
    if (Test-Path -LiteralPath $drozerExe) {
        Set-UserEnvironmentVariable -Name 'DROZER_VENV' -Value $venvDir
        Set-UserEnvironmentVariable -Name 'DROZER_EXE' -Value $drozerExe
        Add-ToUserPath -Directory (Join-Path $venvDir 'Scripts')
        Write-InstallerLog "drozer already installed at $drozerExe" 'SUCCESS'
        $installAgent = $true
    }
    else {
        # Ensure a dedicated virtual environment exists.
        if (-not (Test-Path -LiteralPath $venvPython)) {
            Write-InstallerLog "Creating mobile-security virtual environment at $venvDir..."
            New-Item -ItemType Directory -Path $venvDir -Force | Out-Null
            $proc = Start-Process -FilePath 'python' -ArgumentList @('-m', 'venv', "$venvDir") -Wait -PassThru -NoNewWindow
            if ($proc.ExitCode -ne 0) {
                Write-InstallerLog 'Failed to create virtual environment for drozer.' 'ERROR'
                return $false
            }
        }

        Write-InstallerLog "Installing drozer $Version into $venvDir ..."
        $proc = Start-Process -FilePath $venvPip -ArgumentList @('-m', 'pip', 'install', '--upgrade', 'pip', '--quiet') -Wait -PassThru -NoNewWindow
        $proc = Start-Process -FilePath $venvPip -ArgumentList @('-m', 'pip', 'install', "drozer>=$Version", '--quiet') -Wait -PassThru -NoNewWindow
        if ($proc.ExitCode -ne 0) {
            Write-InstallerLog 'drozer installation failed.' 'ERROR'
            return $false
        }

        if (-not (Test-Path -LiteralPath $drozerExe)) {
            Write-InstallerLog "drozer executable not found after pip install at $drozerExe" 'ERROR'
            return $false
        }

        Set-UserEnvironmentVariable -Name 'DROZER_VENV' -Value $venvDir
        Set-UserEnvironmentVariable -Name 'DROZER_EXE' -Value $drozerExe
        Add-ToUserPath -Directory (Join-Path $venvDir 'Scripts')
        Write-InstallerLog "drozer installed at $drozerExe" 'SUCCESS'
        $installAgent = $true
    }

    # Optionally download the drozer agent APK.
    if ($installAgent) {
        $agentFile = Join-Path $InstallDir "drozer-agent-$Version.apk"
        if (Test-Path -LiteralPath $agentFile) {
            Set-UserEnvironmentVariable -Name 'DROZER_AGENT_APK' -Value $agentFile
            Write-InstallerLog "drozer agent APK already present at $agentFile" 'SUCCESS'
        }
        else {
            $agentUrl = "https://github.com/WithSecureLabs/drozer-agent/releases/download/$Version/drozer-agent.apk"
            $ok = Get-UrlWithRetry -Url $agentUrl -OutFile $agentFile
            if ($ok) {
                Set-UserEnvironmentVariable -Name 'DROZER_AGENT_APK' -Value $agentFile
                Write-InstallerLog "drozer agent APK saved to $agentFile" 'SUCCESS'
            }
            else {
                Write-InstallerLog 'Could not download drozer agent APK; install it manually on the test device.' 'WARN'
            }
        }
    }

    return $true
}

function Install-RancherDesktop {
    param(
        [switch]$UseChocolatey,
        [int]$StartTimeoutSeconds = 120
    )
    if (Test-CommandExists 'docker') {
        Write-InstallerLog 'docker command already available.' 'SUCCESS'
        return $true
    }
    $rdPaths = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Rancher Desktop\resources\resources\win32\docker.exe'),
        'C:\Program Files\Rancher Desktop\resources\resources\win32\docker.exe'
    )
    foreach ($p in $rdPaths) {
        if (Test-Path -LiteralPath $p) {
            $dir = Split-Path -Parent $p
            Add-ToUserPath -Directory $dir
            Write-InstallerLog "Rancher Desktop docker found at $p" 'SUCCESS'
            return $true
        }
    }
    if (-not (Test-IsAdmin)) {
        Write-InstallerLog 'Admin rights required to install Rancher Desktop.' 'WARN'
        return $false
    }
    if ($UseChocolatey -and (Test-CommandExists 'choco')) {
        if (Install-ChocolateyPackage -PackageName 'rancher-desktop' -ExecutableName 'docker') {
            return $true
        }
    }
    Write-InstallerLog 'Please install Rancher Desktop manually from https://rancherdesktop.io/' 'WARN'
    return $false
}

function Start-RancherDesktopIfNeeded {
    param([int]$TimeoutSeconds = 180)
    if (Test-CommandExists 'docker') {
        $composeOk = $false
        try {
            $out = cmd /c "docker compose version 2>&1"
            if ($LASTEXITCODE -eq 0) { $composeOk = $true }
        }
        catch { }
        if ($composeOk) {
            Write-InstallerLog 'Docker and docker compose are ready.' 'SUCCESS'
            return $true
        }
    }
    $rdExe = 'C:\Program Files\Rancher Desktop\Rancher Desktop.exe'
    if (-not (Test-Path -LiteralPath $rdExe)) {
        $rdExe = Join-Path $env:LOCALAPPDATA 'Programs\Rancher Desktop\Rancher Desktop.exe'
    }
    if (Test-Path -LiteralPath $rdExe) {
        Write-InstallerLog 'Starting Rancher Desktop...'
        Start-Process -FilePath $rdExe
        $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
        while ((Get-Date) -lt $deadline) {
            Start-Sleep -Seconds 5
            if (Test-CommandExists 'docker') {
                try {
                    $out = cmd /c "docker compose version 2>&1"
                    if ($LASTEXITCODE -eq 0) {
                        Write-InstallerLog 'Rancher Desktop is ready.' 'SUCCESS'
                        return $true
                    }
                }
                catch { }
            }
        }
        Write-InstallerLog 'Rancher Desktop did not become ready within timeout.' 'WARN'
    }
    return $false
}

function Install-MobSF {
    param(
        [Parameter(Mandatory)][string]$InstallDir,
        [string]$RepoUrl = 'https://github.com/MobSF/Mobile-Security-Framework-MobSF.git',
        [switch]$Force
    )
    $mobsfDir = Join-Path $InstallDir 'Mobile-Security-Framework-MobSF'
    if ((Test-Path -LiteralPath $mobsfDir) -and (-not $Force)) {
        Write-InstallerLog "MobSF already present at $mobsfDir" 'SUCCESS'
        Set-UserEnvironmentVariable -Name 'MOBSF_DIR' -Value $mobsfDir
        return $true
    }
    if (Test-Path -LiteralPath $mobsfDir) {
        Remove-Item -Path $mobsfDir -Recurse -Force -ErrorAction SilentlyContinue
    }
    if (-not (Test-CommandExists 'git')) {
        Write-InstallerLog 'git is required to clone MobSF. Install git or provide a pre-staged MobSF directory.' 'ERROR'
        return $false
    }
    Write-InstallerLog "Cloning MobSF from $RepoUrl ..."
    try {
        $proc = Start-Process -FilePath 'git' -ArgumentList @('clone', $RepoUrl, $mobsfDir) -Wait -PassThru -NoNewWindow
        if ($proc.ExitCode -ne 0) {
            Write-InstallerLog "git clone of MobSF failed (exit $proc.ExitCode)" 'ERROR'
            return $false
        }
    }
    catch {
        Write-InstallerLog "Failed to clone MobSF: $_" 'ERROR'
        return $false
    }
    $setupBat = Join-Path $mobsfDir 'setup.bat'
    if (Test-Path -LiteralPath $setupBat) {
        Write-InstallerLog 'Running MobSF setup.bat (this may take several minutes)...'
        $proc = Start-Process -FilePath $setupBat -WorkingDirectory $mobsfDir -Wait -PassThru -NoNewWindow
        if ($proc.ExitCode -ne 0) {
            Write-InstallerLog "MobSF setup.bat exited with code $($proc.ExitCode). Continuing anyway; manual intervention may be needed." 'WARN'
        }
    }
    Set-UserEnvironmentVariable -Name 'MOBSF_DIR' -Value $mobsfDir
    Write-InstallerLog "MobSF installed at $mobsfDir" 'SUCCESS'
    return $true
}

function Install-Beetle {
    param(
        [Parameter(Mandatory)][string]$InstallDir,
        [Parameter(Mandatory)][string]$RepoUrl,
        [switch]$Force
    )
    $beetleDir = Join-Path $InstallDir 'beetle'
    if ((Test-Path -LiteralPath $beetleDir) -and (-not $Force)) {
        Write-InstallerLog "Beetle already present at $beetleDir" 'SUCCESS'
        Set-UserEnvironmentVariable -Name 'BEETLE_DIR' -Value $beetleDir
        return $true
    }
    if (Test-Path -LiteralPath $beetleDir) {
        Remove-Item -Path $beetleDir -Recurse -Force -ErrorAction SilentlyContinue
    }
    if (-not (Test-CommandExists 'git')) {
        Write-InstallerLog 'git is required to clone Beetle. Install git or provide a pre-staged Beetle directory.' 'ERROR'
        return $false
    }
    Write-InstallerLog "Cloning Beetle from $RepoUrl ..."
    try {
        $proc = Start-Process -FilePath 'git' -ArgumentList @('clone', $RepoUrl, $beetleDir) -Wait -PassThru -NoNewWindow
        if ($proc.ExitCode -ne 0) {
            Write-InstallerLog "git clone of Beetle failed (exit $proc.ExitCode)" 'ERROR'
            return $false
        }
    }
    catch {
        Write-InstallerLog "Failed to clone Beetle: $_" 'ERROR'
        return $false
    }
    $composeFile = Join-Path $beetleDir 'docker-compose.yml'
    if (-not (Test-Path -LiteralPath $composeFile)) {
        Write-InstallerLog "docker-compose.yml not found in $beetleDir. Beetle project may be incomplete." 'WARN'
    }
    Set-UserEnvironmentVariable -Name 'BEETLE_DIR' -Value $beetleDir
    Write-InstallerLog "Beetle installed at $beetleDir" 'SUCCESS'
    return $true
}

function Install-Genymotion {
    param(
        [Parameter(Mandatory)][string]$InstallDir,
        [string]$InstallerPath = ''
    )
    $genyDir = Join-Path $env:LOCALAPPDATA 'Genymobile\Genymotion'
    $genyExe = Join-Path $genyDir 'genymotion.exe'
    if (Test-Path -LiteralPath $genyExe) {
        Write-InstallerLog "Genymotion found at $genyExe" 'SUCCESS'
        return $true
    }
    $programFiles = 'C:\Program Files\Genymobile\Genymotion'
    $genyExe2 = Join-Path $programFiles 'genymotion.exe'
    if (Test-Path -LiteralPath $genyExe2) {
        Write-InstallerLog "Genymotion found at $genyExe2" 'SUCCESS'
        return $true
    }
    if ($InstallerPath -and (Test-Path -LiteralPath $InstallerPath)) {
        Write-InstallerLog "Running Genymotion installer $InstallerPath ..."
        try {
            $proc = Start-Process -FilePath $InstallerPath -ArgumentList @('--silent') -Wait -PassThru -NoNewWindow
            if ($proc.ExitCode -eq 0) {
                Write-InstallerLog 'Genymotion installed silently.' 'SUCCESS'
                return $true
            }
            Write-InstallerLog "Genymotion installer exited with code $($proc.ExitCode)." 'WARN'
        }
        catch {
            Write-InstallerLog "Failed to run Genymotion installer: $_" 'ERROR'
        }
        return $false
    }
    Write-InstallerLog 'Genymotion not found. Download Genymotion Personal Edition from https://www.genymotion.com/download/ and re-run with -GenymotionInstallerPath.' 'WARN'
    try {
        Start-Process 'https://www.genymotion.com/download/'
    }
    catch { }
    return $false
}

function New-LauncherScript {
    param(
        [Parameter(Mandatory)][string]$InstallDir,
        [Parameter(Mandatory)][string]$SkillDir
    )
    $bat = Join-Path $InstallDir 'run-mobile-security-shell.bat'
    $mobsfDir = Join-Path $InstallDir 'Mobile-Security-Framework-MobSF'
    $beetleDir = Join-Path $InstallDir 'beetle'
    $adbDir = Join-Path $InstallDir 'android-platform-tools'
    $jadxDir = Join-Path $InstallDir 'jadx-1.5.6'
    $jadxBin = Join-Path $jadxDir 'bin'
    $drozerVenv = Join-Path $InstallDir 'venv'
    $drozerScripts = Join-Path $drozerVenv 'Scripts'
    $lines = @(
        '@echo off',
        'setlocal',
        "set MOBSF_DIR=$mobsfDir",
        "set BEETLE_DIR=$beetleDir",
        "set JADX_EXE=$jadxBin\jadx.bat",
        "set DROZER_VENV=$drozerVenv",
        "set PATH=%PATH%;$adbDir;$jadxBin;$drozerScripts",
        "powershell -NoExit -Command `"cd '$SkillDir'; Write-Host 'Mobile Security Skill environment loaded.'`"",
        'endlocal'
    )
    Set-Content -Path $bat -Value ($lines -join "`r`n") -Encoding ASCII
    Write-InstallerLog "Created launcher script: $bat" 'SUCCESS'
}
