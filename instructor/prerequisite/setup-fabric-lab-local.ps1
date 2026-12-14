<#
.SYNOPSIS
  TakumiN19/fabric-handson-lab-v5 ローカル PC 環境構築スクリプト（Codespaces / Docker 不要）

.DESCRIPTION
  Dev Container（.devcontainer/Dockerfile, devcontainer.json, setup.sh, config/versions.env）が
  構成するツール・固定バージョン npm CLI・Copilot プラグイン・Windows 互換設定を、
  ローカルの Windows PC（PowerShell 5.1 / PowerShell 7）へ冪等にセットアップします。

  主な処理:
    1. PowerShell 実行ポリシーの確認・設定（CurrentUser = RemoteSigned）
    2. OS 基盤ツールの確認・導入（Git, Python 3.12, Node.js 22 LTS, Azure CLI, 任意で go-sqlcmd）
       - 管理者権限あり（Machine）と管理者権限なし（User: --scope user / 公式ポータブル ZIP）の両対応
    3. リポジトリの取得（git clone または ZIP 展開）と config/versions.env の読み込み
    4. Windows 互換調整:
       - %LOCALAPPDATA%\fabric-handson-lab\bin\python3.cmd シム作成とユーザー PATH 先頭配置
       - scripts/lab.py（および scripts/instructor/workspaces.py）の az.cmd 解決パッチ冪等適用
    5. 検証済みバージョンの npm グローバル CLI 3 種の導入
       - @github/copilot, @microsoft/rayfin-cli, @microsoft/powerbi-report-authoring-cli
    6. GitHub Copilot CLI マーケットプレイス（skills-for-fabric v0.3.23 コミット照合付き・rayfin）と
       必須プラグイン 3 種（fabric-skills, powerbi-authoring, rayfin）の導入
    7. python3 scripts/doctor.py による読み取り専用診断の実行

.EXAMPLE
  # 標準実行（自動判定モード）
  .\setup-fabric-lab-local.ps1

.EXAMPLE
  # 管理者権限がない貸与 PC でのユーザー領域セットアップ（任意ツール sqlcmd も含む）
  .\setup-fabric-lab-local.ps1 -Scope User -IncludeSqlcmd -DisableAzureWamBroker

.EXAMPLE
  # 変更を加えずに実行予定のコマンドだけを確認（ドライラン）
  .\setup-fabric-lab-local.ps1 -DryRun

.EXAMPLE
  # copilot login 完了後にプラグイン登録と環境診断だけを実行
  .\setup-fabric-lab-local.ps1 -PluginsOnly
#>

#Requires -Version 5.1
[CmdletBinding()]
param(
    [Parameter(Mandatory = $false)]
    [string]$RepoDir = "",

    [Parameter(Mandatory = $false)]
    [string]$RepoUrl = "https://github.com/TakumiN19/fabric-handson-lab-v5.git",

    [Parameter(Mandatory = $false)]
    [ValidateSet("Auto", "Machine", "User")]
    [string]$Scope = "Auto",

    [Parameter(Mandatory = $false)]
    [switch]$IncludeSqlcmd,

    [Parameter(Mandatory = $false)]
    [switch]$IncludeRepoValidatorDeps,

    [Parameter(Mandatory = $false)]
    [switch]$DisableAzureWamBroker,

    [Parameter(Mandatory = $false)]
    [switch]$SkipOsPackages,

    [Parameter(Mandatory = $false)]
    [switch]$SkipRepoClone,

    [Parameter(Mandatory = $false)]
    [switch]$SkipPython3Shim,

    [Parameter(Mandatory = $false)]
    [switch]$SkipWindowsCompatPatch,

    [Parameter(Mandatory = $false)]
    [switch]$RestoreOriginalScripts,

    [Parameter(Mandatory = $false)]
    [switch]$SkipCopilotPlugins,

    [Parameter(Mandatory = $false)]
    [switch]$SkipNpmTools,

    [Parameter(Mandatory = $false)]
    [switch]$SkipDoctor,

    [Parameter(Mandatory = $false)]
    [switch]$PluginsOnly,

    [Parameter(Mandatory = $false)]
    [string]$LocalDataRoot = "",

    [Parameter(Mandatory = $false)]
    [switch]$SessionPathOnly,

    [Parameter(Mandatory = $false)]
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# ---------------------------------------------------------------------------
# 既定バージョン（config/versions.env と同一。リポジトリ取得後にファイルから再読込）
# ---------------------------------------------------------------------------
$DefaultVersions = @{
    PYTHON_VERSION                = "3.12.11"
    NODE_VERSION                  = "22.22.0"
    NPM_VERSION                   = "10.9.4"
    AZURE_CLI_VERSION             = "2.89.1"
    COPILOT_CLI_VERSION           = "1.0.114-0"
    RAYFIN_CLI_VERSION            = "2.0.1"
    POWERBI_AUTHORING_CLI_VERSION = "0.5.0"
    SQLCMD_VERSION                = "1.10.0"
    FABRIC_SKILLS_VERSION         = "0.3.23"
    FABRIC_SKILLS_TAG             = "v0.3.23"
    FABRIC_SKILLS_COMMIT          = "540c3c58abc804c2715c6632026784f04b342388"
    RAYFIN_SKILLS_MARKETPLACE     = "microsoft/rayfin"
}

# go-sqlcmd v1.10.0 公式 Windows ポータブル ZIP の SHA-256（microsoft/winget-pkgs マニフェスト準拠）
$SqlcmdZipSha256 = @{
    x64   = "a4c28332fcc6e497d655e53ac8f4939f4ab170f9cfd32d0fa5081b60f4d9d691"
    arm64 = "ac6f257dce55e7f34d618ea9af736d9077854cadb6af6fdb0259c90d42e0b8d2"
}

$LabAppDataRoot = if ($LocalDataRoot) {
    [System.IO.Path]::GetFullPath($LocalDataRoot)
} else {
    Join-Path $env:LOCALAPPDATA "fabric-handson-lab"
}
$LabBinDir      = Join-Path $LabAppDataRoot "bin"
$LabToolsDir    = Join-Path $LabAppDataRoot "tools"

# ---------------------------------------------------------------------------
# ログ・ユーティリティ関数
# ---------------------------------------------------------------------------
function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Write-Ok {
    param([string]$Message)
    Write-Host "  [OK]   $Message" -ForegroundColor Green
}

function Write-Info {
    param([string]$Message)
    Write-Host "  [INFO] $Message" -ForegroundColor Gray
}

function Write-WarnMsg {
    param([string]$Message)
    Write-Host "  [WARN] $Message" -ForegroundColor Yellow
}

function Write-Dry {
    param([string]$Message)
    Write-Host "  [DRY]  $Message" -ForegroundColor Magenta
}

function Test-IsElevated {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-HostCpuArch {
    $arch = $env:PROCESSOR_ARCHITECTURE
    if ($env:PROCESSOR_ARCHITEW6432) {
        $arch = $env:PROCESSOR_ARCHITEW6432
    }
    if ($arch -match "ARM64") {
        return "arm64"
    }
    return "x64"
}

function Update-SessionPath {
    $machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath    = [Environment]::GetEnvironmentVariable("Path", "User")
    $combined = @()
    if (Test-Path $LabBinDir) {
        $combined += $LabBinDir
    }
    foreach ($raw in @($userPath, $machinePath)) {
        if ($raw) {
            foreach ($entry in ($raw -split ";")) {
                $trimmed = $entry.Trim()
                if ($trimmed -and ($combined -notcontains $trimmed)) {
                    $combined += $trimmed
                }
            }
        }
    }
    $npmUserPrefix = Join-Path $env:APPDATA "npm"
    if ((Test-Path $npmUserPrefix) -and ($combined -notcontains $npmUserPrefix)) {
        $combined = @($npmUserPrefix) + $combined
    }
    $env:Path = ($combined -join ";")
}

function Invoke-NativeCapture {
    param(
        [Parameter(Mandatory = $true)][string]$ExePath,
        [string[]]$Arguments = @()
    )
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $out = & $ExePath @Arguments 2>&1
        $code = $LASTEXITCODE
        $text = ($out | ForEach-Object { "$_" }) -join "`n"
        return @{
            ExitCode = $code
            Output   = $text.Trim()
        }
    } finally {
        $ErrorActionPreference = $prevEap
    }
}

function Add-UserPathEntry {
    param(
        [Parameter(Mandatory = $true)][string]$DirPath,
        [switch]$Prepend
    )
    if ($DryRun) {
        $pos = if ($Prepend) { "先頭" } else { "末尾" }
        Write-Dry "ユーザー環境変数 PATH の${pos}に '$DirPath' を追加します"
        return
    }
    if ($SessionPathOnly) {
        $parts = @($env:Path -split ";" | ForEach-Object { $_.Trim() } | Where-Object { $_ -and ($_.TrimEnd("\") -ne $DirPath.TrimEnd("\")) })
        $env:Path = if ($Prepend) { (@($DirPath) + $parts) -join ";" } else { ($parts + @($DirPath)) -join ";" }
        return
    }
    $currentUserPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $entries = @()
    if ($currentUserPath) {
        foreach ($item in ($currentUserPath -split ";")) {
            $t = $item.Trim()
            if ($t -and ($t.TrimEnd("\") -ne $DirPath.TrimEnd("\"))) {
                $entries += $t
            }
        }
    }
    if ($Prepend) {
        $newEntries = @($DirPath) + $entries
    } else {
        $newEntries = $entries + @($DirPath)
    }
    [Environment]::SetEnvironmentVariable("Path", ($newEntries -join ";"), "User")
    Update-SessionPath
}

function Resolve-TargetRepoDir {
    param([string]$InputDir)
    if ($InputDir) {
        return [System.IO.Path]::GetFullPath($InputDir)
    }
    if ((Test-Path (Join-Path $PWD "config\versions.env")) -and (Test-Path (Join-Path $PWD "scripts\doctor.py"))) {
        return $PWD.Path
    }
    return (Join-Path $PWD.Path "fabric-handson-lab-v5")
}

function Read-VersionsEnv {
    param([string]$TargetDir)
    $result = @{}
    foreach ($k in $DefaultVersions.Keys) {
        $result[$k] = $DefaultVersions[$k]
    }
    $envPath = Join-Path $TargetDir "config\versions.env"
    if (Test-Path $envPath) {
        $lines = Get-Content -Path $envPath -Encoding UTF8
        foreach ($line in $lines) {
            $trimmed = $line.Trim()
            if ($trimmed -and (-not $trimmed.StartsWith("#")) -and ($trimmed -match "^([^=]+)=(.*)$")) {
                $result[$Matches[1].Trim()] = $Matches[2].Trim()
            }
        }
    }
    return $result
}

function Find-RealPythonExe {
    # WindowsApps の Microsoft Store リダイレクターを除外して Python 3.10+ 実行ファイルを探す
    $pyLauncher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        $r312 = Invoke-NativeCapture -ExePath $pyLauncher.Source -Arguments @("-3.12", "-c", "import sys; print(sys.executable)")
        if ($r312.ExitCode -eq 0 -and $r312.Output -and (Test-Path $r312.Output)) {
            return $r312.Output
        }
        $r3 = Invoke-NativeCapture -ExePath $pyLauncher.Source -Arguments @("-3", "-c", "import sys; print(sys.executable if sys.version_info >= (3,10) else '')")
        if ($r3.ExitCode -eq 0 -and $r3.Output -and (Test-Path $r3.Output)) {
            return $r3.Output
        }
    }

    $candidates = @(Get-Command python.exe -All -ErrorAction SilentlyContinue)
    foreach ($cand in $candidates) {
        if ($cand.Source -like "*\Microsoft\WindowsApps\*") {
            continue
        }
        if ($cand.Source -like "$LabBinDir*") {
            continue
        }
        $verRes = Invoke-NativeCapture -ExePath $cand.Source -Arguments @("-c", "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')")
        if ($verRes.ExitCode -eq 0 -and $verRes.Output -match "^3\.(1[0-9]|[2-9][0-9])\.") {
            return $cand.Source
        }
    }

    # 代表的なユーザー領域インストール先も探索
    $localPyPattern = Join-Path $env:LOCALAPPDATA "Programs\Python\Python3*\python.exe"
    $foundLocal = @(Get-Item $localPyPattern -ErrorAction SilentlyContinue | Sort-Object FullName -Descending)
    if ($foundLocal.Count -gt 0) {
        return $foundLocal[0].FullName
    }
    return $null
}

function Invoke-WingetInstall {
    param(
        [Parameter(Mandatory = $true)][string]$PackageId,
        [Parameter(Mandatory = $true)][string]$EffectiveScope,
        [string]$ExactVersion = ""
    )
    $wingetCmd = Get-Command winget.exe -ErrorAction SilentlyContinue
    if (-not $wingetCmd) {
        throw "winget.exe が見つかりません。Microsoft Store の『アプリ インストーラー』を更新するか、手順書のポータブル導入を使用してください。"
    }
    $wgArgs = @(
        "install",
        "--id", $PackageId,
        "--exact",
        "--accept-package-agreements",
        "--accept-source-agreements",
        "--disable-interactivity"
    )
    if ($ExactVersion) {
        $wgArgs += @("--version", $ExactVersion)
    }
    if ($EffectiveScope -eq "User") {
        $wgArgs += @("--scope", "user")
    }
    if ($DryRun) {
        Write-Dry ("winget " + ($wgArgs -join " "))
        return $true
    }
    Write-Info ("実行中: winget " + ($wgArgs -join " "))
    & $wingetCmd.Source @wgArgs
    $code = $LASTEXITCODE
    Update-SessionPath
    return ($code -eq 0)
}

function Install-PortableNodeJs {
    param([string]$NodeVersion)
    $arch = Get-HostCpuArch
    $folderName = "node-v$NodeVersion-win-$arch"
    $destParent = Join-Path $LabToolsDir "nodejs"
    $destDir    = Join-Path $destParent $folderName
    $nodeExe    = Join-Path $destDir "node.exe"

    if (Test-Path $nodeExe) {
        Add-UserPathEntry -DirPath $destDir -Prepend
        Write-Ok "ポータブル Node.js v$NodeVersion は展開済みです: $destDir"
        return
    }

    $zipUrl = "https://nodejs.org/dist/v$NodeVersion/$folderName.zip"
    if ($DryRun) {
        Write-Dry "Node.js ポータブル ZIP を取得して展開します: $zipUrl -> $destDir"
        return
    }

    New-Item -ItemType Directory -Path $destParent -Force | Out-Null
    $tempZip = Join-Path ([System.IO.Path]::GetTempPath()) "$folderName.zip"
    try {
        Write-Info "Node.js v$NodeVersion ポータブル版をダウンロード中: $zipUrl"
        Invoke-WebRequest -Uri $zipUrl -OutFile $tempZip -UseBasicParsing
        Expand-Archive -Path $tempZip -DestinationPath $destParent -Force
        Add-UserPathEntry -DirPath $destDir -Prepend
        Write-Ok "ポータブル Node.js v$NodeVersion を導入しました: $destDir"
    } finally {
        if (Test-Path $tempZip) {
            Remove-Item $tempZip -Force -ErrorAction SilentlyContinue
        }
    }
}

function Install-PortableSqlcmd {
    param([string]$SqlcmdVersion)
    $arch = Get-HostCpuArch
    $asset = if ($arch -eq "arm64") { "sqlcmd-windows-arm64.zip" } else { "sqlcmd-windows-amd64.zip" }
    $expectedHash = $SqlcmdZipSha256[$arch]
    $destDir = Join-Path $LabToolsDir "sqlcmd-$SqlcmdVersion"
    $exePath = Join-Path $destDir "sqlcmd.exe"

    if (Test-Path $exePath) {
        Add-UserPathEntry -DirPath $destDir -Prepend
        Write-Ok "ポータブル go-sqlcmd v$SqlcmdVersion は展開済みです: $destDir"
        return
    }

    $url = "https://github.com/microsoft/go-sqlcmd/releases/download/v$SqlcmdVersion/$asset"
    if ($DryRun) {
        Write-Dry "go-sqlcmd v$SqlcmdVersion ポータブル ZIP を取得（SHA-256 照合）します: $url -> $destDir"
        return
    }

    New-Item -ItemType Directory -Path $destDir -Force | Out-Null
    $tempZip = Join-Path ([System.IO.Path]::GetTempPath()) $asset
    try {
        Write-Info "go-sqlcmd v$SqlcmdVersion をダウンロード中: $url"
        Invoke-WebRequest -Uri $url -OutFile $tempZip -UseBasicParsing
        if ($expectedHash -and ($SqlcmdVersion -eq "1.10.0")) {
            $actualHash = (Get-FileHash -Path $tempZip -Algorithm SHA256).Hash.ToLowerInvariant()
            if ($actualHash -ne $expectedHash.ToLowerInvariant()) {
                throw "go-sqlcmd の SHA-256 が一致しません（期待値: $expectedHash / 実測値: $actualHash）"
            }
        }
        Expand-Archive -Path $tempZip -DestinationPath $destDir -Force
        Add-UserPathEntry -DirPath $destDir -Prepend
        Write-Ok "ポータブル go-sqlcmd v$SqlcmdVersion を導入しました: $destDir"
    } finally {
        if (Test-Path $tempZip) {
            Remove-Item $tempZip -Force -ErrorAction SilentlyContinue
        }
    }
}

function Install-PortableAzureCli {
    param([string]$AzVersion)
    $arch = Get-HostCpuArch
    $asset = if ($arch -eq "arm64") { "azure-cli-$AzVersion-arm64.zip" } else { "azure-cli-$AzVersion-x64.zip" }
    $destDir = Join-Path $LabToolsDir "azure-cli-$AzVersion"
    $wbinDir = Join-Path $destDir "bin"
    $azCmd   = Join-Path $wbinDir "az.cmd"

    if (Test-Path $azCmd) {
        Add-UserPathEntry -DirPath $wbinDir -Prepend
        Write-Ok "ポータブル Azure CLI v$AzVersion は展開済みです: $wbinDir"
        return
    }

    $url = "https://azcliprod.blob.core.windows.net/msi/$asset"
    if ($DryRun) {
        Write-Dry "Azure CLI v$AzVersion ポータブル ZIP を取得して展開します: $url -> $destDir"
        return
    }

    New-Item -ItemType Directory -Path $destDir -Force | Out-Null
    $tempZip = Join-Path ([System.IO.Path]::GetTempPath()) $asset
    try {
        Write-Info "Azure CLI v$AzVersion ポータブル版をダウンロード中（展開に少し時間がかかります）: $url"
        Invoke-WebRequest -Uri $url -OutFile $tempZip -UseBasicParsing
        Expand-Archive -Path $tempZip -DestinationPath $destDir -Force
        if (Test-Path $azCmd) {
            Add-UserPathEntry -DirPath $wbinDir -Prepend
            Write-Ok "ポータブル Azure CLI v$AzVersion を導入しました: $wbinDir"
        } else {
            $altCmd = Get-ChildItem -Path $destDir -Filter "az.cmd" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($altCmd) {
                Add-UserPathEntry -DirPath $altCmd.DirectoryName -Prepend
                Write-Ok "ポータブル Azure CLI v$AzVersion を導入しました: $($altCmd.DirectoryName)"
            } else {
                throw "展開後のアーカイブ内に az.cmd が見つかりませんでした: $destDir"
            }
        }
    } finally {
        if (Test-Path $tempZip) {
            Remove-Item $tempZip -Force -ErrorAction SilentlyContinue
        }
    }
}

# ---------------------------------------------------------------------------
# Windows 互換調整関数（python3 シム ＆ lab.py の az.cmd パッチ）
# ---------------------------------------------------------------------------
function Set-Python3Shim {
    $pyExe = Find-RealPythonExe
    if (-not $pyExe) {
        if ($DryRun) {
            Write-Dry "Python 3.12 導入後に '$LabBinDir\python3.cmd' シムを作成し、ユーザー PATH 先頭へ追加します"
            return
        }
        throw "Python 3.10 以上の実体が見つからないため python3.cmd シムを作成できません。Python 3.12 を先に導入してください。"
    }

    $shimPath = Join-Path $LabBinDir "python3.cmd"
    $shimBody = "@echo off`r`n`"$pyExe`" %*`r`n"

    if ($DryRun) {
        Write-Dry "'$shimPath' -> `"$pyExe`" を作成し、ユーザー PATH 先頭へ登録します"
        return
    }

    New-Item -ItemType Directory -Path $LabBinDir -Force | Out-Null
    $asciiEnc = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($shimPath, $shimBody, $asciiEnc)
    Add-UserPathEntry -DirPath $LabBinDir -Prepend
    $verRes = Invoke-NativeCapture -ExePath $shimPath -Arguments @("--version")
    Write-Ok "python3 シムを構成しました: $shimPath -> $pyExe ($($verRes.Output))"
}

function Repair-RepoAzSubprocessForWindows {
    param([Parameter(Mandatory = $true)][string]$TargetRepoDir)

    $backupDir = Join-Path $TargetRepoDir ".lab\backups"
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)

    $targets = @(
        @{
            RelPath   = "scripts\lab.py"
            BackupName = "lab.py.orig"
            OldCall   = 'result = subprocess.run(["az", *args, "--only-show-errors", "-o", "json"], capture_output=True, text=True)'
            NewCall   = "az_exe = shutil.which(`"az`") or shutil.which(`"az.cmd`") or `"az`"`n    result = subprocess.run([az_exe, *args, `"--only-show-errors`", `"-o`", `"json`"], capture_output=True, text=True)"
            Marker    = 'shutil.which("az.cmd")'
        },
        @{
            RelPath    = "scripts\instructor\workspaces.py"
            BackupName = "workspaces.py.orig"
            OldCall    = 'result = subprocess.run(["az", "ad", "user", "show",'
            NewCall    = "az_exe = shutil.which(`"az`") or shutil.which(`"az.cmd`") or `"az`"`n    result = subprocess.run([az_exe, `"ad`", `"user`", `"show`","
            Marker     = 'shutil.which("az.cmd")'
        }
    )

    foreach ($item in $targets) {
        $filePath = Join-Path $TargetRepoDir $item.RelPath
        if (-not (Test-Path $filePath)) {
            continue
        }
        $rawText = [System.IO.File]::ReadAllText($filePath, $utf8NoBom)
        $normalized = $rawText -replace "`r`n", "`n"

        if ($normalized.Contains($item.Marker)) {
            Write-Ok "$($item.RelPath) は既に Windows (az.cmd) 対応済みです"
            continue
        }

        if (-not $normalized.Contains($item.OldCall)) {
            Write-WarnMsg "$($item.RelPath) の該当行が想定と異なるためスキップしました（既に上流で修正済みの可能性があります）"
            continue
        }

        if ($DryRun) {
            Write-Dry "$($item.RelPath) に Windows 用 az.cmd 解決パッチを適用します（バックアップ: .lab\backups\$($item.BackupName)）"
            continue
        }

        New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
        $backupPath = Join-Path $backupDir $item.BackupName
        if (-not (Test-Path $backupPath)) {
            [System.IO.File]::WriteAllText($backupPath, $rawText, $utf8NoBom)
        }

        $patched = $normalized
        if ($patched -notmatch "(?m)^import shutil\s*$") {
            if ($patched -match "(?m)^import re\s*$") {
                $patched = [regex]::Replace($patched, "(?m)^import re\s*$", "import re`nimport shutil", 1)
            } else {
                $patched = [regex]::Replace($patched, "(?m)^import subprocess\s*$", "import shutil`nimport subprocess", 1)
            }
        }
        $patched = $patched.Replace($item.OldCall, $item.NewCall)
        [System.IO.File]::WriteAllText($filePath, $patched, $utf8NoBom)
        Write-Ok "$($item.RelPath) に Windows (az.cmd) 対応パッチを適用しました（控え: .lab\backups\$($item.BackupName)）"
    }
}

function Restore-RepoScriptsFromBackup {
    param([Parameter(Mandatory = $true)][string]$TargetRepoDir)
    $backupDir = Join-Path $TargetRepoDir ".lab\backups"
    $pairs = @(
        @{ Backup = "lab.py.orig";        Dest = "scripts\lab.py" },
        @{ Backup = "workspaces.py.orig"; Dest = "scripts\instructor\workspaces.py" }
    )
    foreach ($p in $pairs) {
        $src = Join-Path $backupDir $p.Backup
        $dst = Join-Path $TargetRepoDir $p.Dest
        if (Test-Path $src) {
            if ($DryRun) {
                Write-Dry "$src から $dst を復元します"
            } else {
                Copy-Item -Path $src -Destination $dst -Force
                Write-Ok "$($p.Dest) をオリジナルへ復元しました"
            }
        } else {
            Write-Info "バックアップが見つかりません（未適用または復元済み）: $src"
        }
    }
}

# ---------------------------------------------------------------------------
# メイン処理開始
# ---------------------------------------------------------------------------
$TargetRepo = Resolve-TargetRepoDir -InputDir $RepoDir
$IsAdmin = Test-IsElevated
$EffectiveScope = if ($Scope -eq "Auto") {
    if ($IsAdmin) { "Machine" } else { "User" }
} else {
    $Scope
}

Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host " Fabric Hands-on Lab V5 — ローカル環境セットアップ" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Info "対象フォルダー : $TargetRepo"
Write-Info "管理者昇格状態 : $IsAdmin（適用インストールスコープ: $EffectiveScope）"
if ($DryRun) {
    Write-Dry "DryRun モードが有効です（変更は行いません）"
}

Update-SessionPath

if ($RestoreOriginalScripts) {
    Write-Step "スクリプトのバックアップ復元"
    Restore-RepoScriptsFromBackup -TargetRepoDir $TargetRepo
    exit 0
}

# ---------------------------------------------------------------------------
# Step 1: PowerShell 実行ポリシーの確認（npm.ps1 / copilot.ps1 ブロック回避）
# ---------------------------------------------------------------------------
Write-Step "Step 1: PowerShell 実行ポリシーの確認"
$effectivePolicy = Get-ExecutionPolicy
if ($effectivePolicy -in @("Restricted", "AllSigned")) {
    if ($DryRun) {
        Write-Dry "Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force"
    } else {
        Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force
        Write-Ok "CurrentUser の ExecutionPolicy を RemoteSigned に設定しました"
    }
} else {
    Write-Ok "ExecutionPolicy は実行可能な状態です ($effectivePolicy)"
}

# ---------------------------------------------------------------------------
# Step 2: OS 基盤ツールの確認・導入（PluginsOnly 時はスキップ）
# ---------------------------------------------------------------------------
$Pins = Read-VersionsEnv -TargetDir $TargetRepo

if ((-not $PluginsOnly) -and (-not $SkipOsPackages)) {
    Write-Step "Step 2: OS 基盤ツール（Git / Python 3.12 / Node.js 22 / Azure CLI）の確認・導入"

    # 2-1. Git
    $gitCmd = Get-Command git.exe -ErrorAction SilentlyContinue
    if ($gitCmd) {
        Write-Ok "Git 検出済み: $($gitCmd.Source)"
    } else {
        Write-Info "Git を導入します..."
        $ok = Invoke-WingetInstall -PackageId "Git.Git" -EffectiveScope $EffectiveScope
        if (-not $ok) {
            throw "Git の自動導入に失敗しました。https://git-scm.com/download/win から導入するか、ZIP 展開版リポジトリを使用してください。"
        }
    }

    # 2-2. Python 3.12
    $pyExe = Find-RealPythonExe
    if ($pyExe) {
        $pyVerRes = Invoke-NativeCapture -ExePath $pyExe -Arguments @("--version")
        Write-Ok "Python 検出済み: $($pyVerRes.Output) ($pyExe)"
    } else {
        Write-Info "Python 3.12 を導入します..."
        $ok = Invoke-WingetInstall -PackageId "Python.Python.3.12" -EffectiveScope $EffectiveScope
        if (-not $ok) {
            throw "Python 3.12 の自動導入に失敗しました。winget または python.org インストーラー（Add python.exe to PATH にチェック）で導入してください。"
        }
    }

    # 2-3. Node.js 22 LTS (>= 22.18.0)
    $nodeCmd = Get-Command node.exe -ErrorAction SilentlyContinue
    $needNode = $true
    if ($nodeCmd) {
        $nodeRes = Invoke-NativeCapture -ExePath $nodeCmd.Source -Arguments @("--version")
        $nodeVerRaw = $nodeRes.Output.TrimStart("v")
        $parts = $nodeVerRaw -split "\."
        $major = [int]$parts[0]
        $minor = if ($parts.Count -ge 2) { [int]$parts[1] } else { 0 }
        if (($major -eq 22 -and $minor -ge 18) -or ($major -eq 24)) {
            Write-Ok "Node.js 検出済み: v$nodeVerRaw ($($nodeCmd.Source))"
            $needNode = $false
        } else {
            Write-WarnMsg "Node.js v$nodeVerRaw が見つかりましたが、教材は Node 22.18 以上（基準 $($Pins.NODE_VERSION)）を要求します"
        }
    }
    if ($needNode) {
        if ($EffectiveScope -eq "User") {
            # OpenJS.NodeJS.LTS の MSI は管理者権限が必要なため、User スコープでは公式ポータブル ZIP を使用
            Install-PortableNodeJs -NodeVersion $Pins.NODE_VERSION
        } else {
            $ok = Invoke-WingetInstall -PackageId "OpenJS.NodeJS.LTS" -EffectiveScope "Machine"
            if (-not $ok) {
                Write-WarnMsg "winget による Node.js 導入に失敗したため、ユーザー領域へのポータブル版導入へ切り替えます"
                Install-PortableNodeJs -NodeVersion $Pins.NODE_VERSION
            }
        }
    }

    # 2-4. Azure CLI
    $azCmd = Get-Command az.cmd, az.exe -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($azCmd) {
        Write-Ok "Azure CLI 検出済み: $($azCmd.Source)"
    } else {
        if ($EffectiveScope -eq "User") {
            Install-PortableAzureCli -AzVersion $Pins.AZURE_CLI_VERSION
        } else {
            $ok = Invoke-WingetInstall -PackageId "Microsoft.AzureCLI" -EffectiveScope "Machine"
            if (-not $ok) {
                Write-WarnMsg "winget による Azure CLI 導入に失敗したため、ユーザー領域へのポータブル版導入へ切り替えます"
                Install-PortableAzureCli -AzVersion $Pins.AZURE_CLI_VERSION
            }
        }
    }

    # 2-5. go-sqlcmd v1.10.0（任意）
    if ($IncludeSqlcmd) {
        $needSqlcmd = $true
        $sqlCmdFound = Get-Command sqlcmd.exe -ErrorAction SilentlyContinue
        if ($sqlCmdFound) {
            $sqlRes = Invoke-NativeCapture -ExePath $sqlCmdFound.Source -Arguments @("--version")
            if ($sqlRes.Output -match "Version:\s*v$([regex]::Escape($Pins.SQLCMD_VERSION))") {
                Write-Ok "go-sqlcmd v$($Pins.SQLCMD_VERSION) 検出済み: $($sqlCmdFound.Source)"
                $needSqlcmd = $false
            } else {
                Write-WarnMsg "既存の sqlcmd ($($sqlCmdFound.Source)) は go-sqlcmd v$($Pins.SQLCMD_VERSION) ではありません（旧 ODBC 版の可能性があります）"
            }
        }
        if ($needSqlcmd) {
            if ($EffectiveScope -eq "User") {
                Install-PortableSqlcmd -SqlcmdVersion $Pins.SQLCMD_VERSION
            } else {
                $ok = Invoke-WingetInstall -PackageId "Microsoft.Sqlcmd" -EffectiveScope "Machine" -ExactVersion $Pins.SQLCMD_VERSION
                if (-not $ok) {
                    Install-PortableSqlcmd -SqlcmdVersion $Pins.SQLCMD_VERSION
                }
            }
        }
    }
}

# ---------------------------------------------------------------------------
# Step 3: リポジトリの取得と config/versions.env の読み込み
# ---------------------------------------------------------------------------
if ((-not $PluginsOnly) -and (-not $SkipRepoClone)) {
    Write-Step "Step 3: 教材リポジトリの確認・取得"
    if (Test-Path (Join-Path $TargetRepo "scripts\doctor.py")) {
        Write-Ok "教材リポジトリは既に存在します: $TargetRepo"
    } elseif ($DryRun) {
        Write-Dry "git clone $RepoUrl `"$TargetRepo`""
    } else {
        $gitExe = Get-Command git.exe -ErrorAction SilentlyContinue
        if ($gitExe) {
            Write-Info "git clone を実行中: $RepoUrl -> $TargetRepo"
            & $gitExe.Source clone $RepoUrl $TargetRepo
            if ($LASTEXITCODE -ne 0) {
                throw "git clone に失敗しました: $RepoUrl"
            }
            Write-Ok "リポジトリを clone しました: $TargetRepo"
        } else {
            $zipUrl = ($RepoUrl -replace "\.git$", "") + "/archive/refs/heads/main.zip"
            Write-Info "Git が未導入のため ZIP アーカイブを取得します: $zipUrl"
            $tempRepoZip = Join-Path ([System.IO.Path]::GetTempPath()) "fabric-handson-lab-v5-main.zip"
            $tempExtract = Join-Path ([System.IO.Path]::GetTempPath()) ("fabric-lab-extract-" + [guid]::NewGuid().ToString("N"))
            try {
                Invoke-WebRequest -Uri $zipUrl -OutFile $tempRepoZip -UseBasicParsing
                Expand-Archive -Path $tempRepoZip -DestinationPath $tempExtract -Force
                $inner = Get-ChildItem -Path $tempExtract -Directory | Select-Object -First 1
                Move-Item -Path $inner.FullName -Destination $TargetRepo -Force
                Write-Ok "ZIP からリポジトリを展開しました: $TargetRepo"
            } finally {
                Remove-Item $tempRepoZip -Force -ErrorAction SilentlyContinue
                Remove-Item $tempExtract -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
    }
}

# リポジトリ内の config/versions.env から検証済みバージョンを再読込
$Pins = Read-VersionsEnv -TargetDir $TargetRepo

# ---------------------------------------------------------------------------
# Step 4: Windows 固有の互換性調整（python3 シム ＆ lab.py az.cmd パッチ）
# ---------------------------------------------------------------------------
if (-not $PluginsOnly) {
    Write-Step "Step 4: Windows 互換調整（python3 シム・lab.py の az.cmd 解決・WAM 設定）"
    if (-not $SkipPython3Shim) {
        Set-Python3Shim
    }
    if ((-not $SkipWindowsCompatPatch) -and (Test-Path $TargetRepo)) {
        Repair-RepoAzSubprocessForWindows -TargetRepoDir $TargetRepo
    }
    if ($DisableAzureWamBroker) {
        $azExeForCfg = Get-Command az.cmd, az.exe -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($DryRun) {
            Write-Dry "az config set core.enable_broker_on_windows=false"
        } elseif ($azExeForCfg) {
            & $azExeForCfg.Source config set core.enable_broker_on_windows=false --only-show-errors | Out-Null
            Write-Ok "Azure CLI の Windows WAM ブローカーを無効化しました（ブラウザ／デバイスコード認証が安定します）"
        }
    }
}

# ---------------------------------------------------------------------------
# Step 5: 固定バージョン npm グローバル CLI の導入（＋任意の検証用 Python 依存）
# ---------------------------------------------------------------------------
if ((-not $PluginsOnly) -and (-not $SkipNpmTools)) {
    Write-Step "Step 5: 検証済み npm グローバル CLI 3 種の確認・導入"
    $npmCmd = Get-Command npm.cmd, npm.ps1, npm.exe -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $npmCmd) {
        if ($DryRun) {
            Write-Dry ("npm install --global --no-audit --no-fund " +
                "`"@github/copilot@$($Pins.COPILOT_CLI_VERSION)`" " +
                "`"@microsoft/rayfin-cli@$($Pins.RAYFIN_CLI_VERSION)`" " +
                "`"@microsoft/powerbi-report-authoring-cli@$($Pins.POWERBI_AUTHORING_CLI_VERSION)`"")
        } else {
            throw "npm が見つかりません。Node.js 22 LTS の導入と PATH を確認してください。"
        }
    } else {
        # 書き込み可能なユーザー npm prefix を保証
        $prefixRes = Invoke-NativeCapture -ExePath $npmCmd.Source -Arguments @("config", "get", "prefix")
        $npmPrefix = $prefixRes.Output
        $userNpmPrefix = Join-Path $env:APPDATA "npm"
        if ($npmPrefix -like "$env:ProgramFiles*") {
            if ($DryRun) {
                Write-Dry "npm config set prefix `"$userNpmPrefix`""
            } else {
                New-Item -ItemType Directory -Path $userNpmPrefix -Force | Out-Null
                [void](Invoke-NativeCapture -ExePath $npmCmd.Source -Arguments @("config", "set", "prefix", $userNpmPrefix))
                Add-UserPathEntry -DirPath $userNpmPrefix -Prepend
                Write-Ok "npm グローバル導入先をユーザー領域へ設定しました: $userNpmPrefix"
            }
        } else {
            Add-UserPathEntry -DirPath $npmPrefix
        }

        $desiredNpm = @(
            @{ Name = "@github/copilot";                        Version = $Pins.COPILOT_CLI_VERSION }
            @{ Name = "@microsoft/rayfin-cli";                  Version = $Pins.RAYFIN_CLI_VERSION }
            @{ Name = "@microsoft/powerbi-report-authoring-cli"; Version = $Pins.POWERBI_AUTHORING_CLI_VERSION }
        )

        $listRes = Invoke-NativeCapture -ExePath $npmCmd.Source -Arguments @("list", "--global", "--depth=0", "--json")
        $globalJsonRaw = $listRes.Output
        $installedMap = @{}
        if ($globalJsonRaw) {
            try {
                $parsed = $globalJsonRaw | ConvertFrom-Json
                if ($parsed.dependencies) {
                    foreach ($prop in $parsed.dependencies.PSObject.Properties) {
                        $installedMap[$prop.Name] = [string]$prop.Value.version
                    }
                }
            } catch {
            }
        }

        $toInstall = @()
        foreach ($pkg in $desiredNpm) {
            $cur = if ($installedMap.ContainsKey($pkg.Name)) { $installedMap[$pkg.Name] } else { "" }
            if ($cur -eq $pkg.Version) {
                Write-Ok "$($pkg.Name)@$cur は導入済みです"
            } else {
                $toInstall += "$($pkg.Name)@$($pkg.Version)"
            }
        }

        if ($toInstall.Count -gt 0) {
            if ($DryRun) {
                Write-Dry ("npm install --global --no-audit --no-fund " + ($toInstall -join " "))
            } else {
                Write-Info ("npm グローバル CLI を導入中: " + ($toInstall -join ", "))
                & $npmCmd.Source install --global --no-audit --no-fund @toInstall
                if ($LASTEXITCODE -ne 0) {
                    throw "npm install --global に失敗しました。"
                }
                Update-SessionPath
                Write-Ok "検証済み npm CLI の導入が完了しました"
            }
        }
    }

    if ($IncludeRepoValidatorDeps -and (Test-Path $TargetRepo)) {
        Write-Step "Step 5-B（任意）: リポジトリ検証用 Python 仮想環境 (.venv) の準備"
        $pyExe = Find-RealPythonExe
        $venvDir = Join-Path $TargetRepo ".venv"
        if ($DryRun) {
            Write-Dry "`"$pyExe`" -m venv `"$venvDir`" && pip install pandas==2.3.3 pyarrow==21.0.0"
        } elseif ($pyExe) {
            if (-not (Test-Path (Join-Path $venvDir "Scripts\python.exe"))) {
                & $pyExe -m venv $venvDir
            }
            $venvPy = Join-Path $venvDir "Scripts\python.exe"
            & $venvPy -m pip install --quiet "pandas==2.3.3" "pyarrow==21.0.0"
            Write-Ok ".venv に pandas==2.3.3 / pyarrow==21.0.0 を導入しました（tests/validate_repo.py 検証用）"
        }
    }
}

# ---------------------------------------------------------------------------
# Step 6: Copilot マーケットプレイス（skills-for-fabric v0.3.23・rayfin）とプラグイン導入
# ---------------------------------------------------------------------------
if (-not $SkipCopilotPlugins) {
    Write-Step "Step 6: GitHub Copilot CLI マーケットプレイスと必須プラグインの構成"

    $marketplaceParent = $LabAppDataRoot
    $marketplaceDir    = Join-Path $marketplaceParent ("skills-for-fabric-" + $Pins.FABRIC_SKILLS_TAG)
    $skillsRepoUrl     = "https://github.com/microsoft/skills-for-fabric.git"

    # 6-1. skills-for-fabric の固定タグ clone とコミット SHA 検証
    if ($DryRun) {
        Write-Dry "git clone --depth 1 --branch $($Pins.FABRIC_SKILLS_TAG) $skillsRepoUrl `"$marketplaceDir`" （SHA 照合: $($Pins.FABRIC_SKILLS_COMMIT)）"
        Write-Dry "copilot plugin marketplace add `"$marketplaceDir`""
        Write-Dry "copilot plugin install fabric-skills@fabric-collection"
        Write-Dry "copilot plugin install powerbi-authoring@fabric-collection"
        Write-Dry "copilot plugin marketplace add $($Pins.RAYFIN_SKILLS_MARKETPLACE)"
        Write-Dry "copilot plugin install rayfin@rayfin-skills"
    } else {
        New-Item -ItemType Directory -Path $marketplaceParent -Force | Out-Null
        $gitExe = Get-Command git.exe -ErrorAction SilentlyContinue
        if (-not $gitExe) {
            throw "skills-for-fabric のタグ固定取得には git.exe が必要です。"
        }

        if (-not (Test-Path (Join-Path $marketplaceDir ".git"))) {
            if (Test-Path $marketplaceDir) {
                throw "マーケットプレイス配置先が Git リポジトリではない状態で存在します: $marketplaceDir"
            }
            $tempClone = Join-Path $marketplaceParent (".skills-for-fabric." + [guid]::NewGuid().ToString("N").Substring(0, 8))
            try {
                Write-Info "skills-for-fabric ($($Pins.FABRIC_SKILLS_TAG)) を取得中..."
                $env:GIT_TERMINAL_PROMPT = "0"
                & $gitExe.Source -c advice.detachedHead=false -c credential.helper= clone --quiet --depth 1 --branch $Pins.FABRIC_SKILLS_TAG $skillsRepoUrl $tempClone
                if ($LASTEXITCODE -ne 0) {
                    throw "skills-for-fabric の clone に失敗しました。"
                }
                $actualSha = (& $gitExe.Source -C $tempClone rev-parse HEAD).Trim()
                if ($actualSha -ne $Pins.FABRIC_SKILLS_COMMIT) {
                    throw "skills-for-fabric のコミット SHA が期待値と一致しません（期待値: $($Pins.FABRIC_SKILLS_COMMIT) / 実測値: $actualSha）"
                }
                Move-Item -Path $tempClone -Destination $marketplaceDir
            } finally {
                if (Test-Path $tempClone) {
                    Remove-Item $tempClone -Recurse -Force -ErrorAction SilentlyContinue
                }
            }
        }

        $verifiedSha = (& $gitExe.Source -C $marketplaceDir rev-parse HEAD).Trim()
        if ($verifiedSha -ne $Pins.FABRIC_SKILLS_COMMIT) {
            throw "固定マーケットプレイスのコミットが変化しています: $verifiedSha ($marketplaceDir)"
        }
        Write-Ok "skills-for-fabric $($Pins.FABRIC_SKILLS_TAG) コミット照合完了: $verifiedSha"

        # 6-2. Copilot CLI ログイン状態の確認とプラグイン登録
        $copilotCmd = Get-Command copilot.cmd, copilot.ps1, copilot.exe -ErrorAction SilentlyContinue | Select-Object -First 1
        if (-not $copilotCmd) {
            throw "copilot コマンドが見つかりません。新しい PowerShell ウィンドウを開いて再実行してください。"
        }

        $mpListRes = Invoke-NativeCapture -ExePath $copilotCmd.Source -Arguments @("plugin", "marketplace", "list")
        $mpListOut = $mpListRes.Output
        if ($mpListRes.ExitCode -ne 0) {
            Write-WarnMsg "Copilot CLI にまだサインインしていないため、プラグイン導入を保留しました。"
            Write-Host ""
            Write-Host "次の 2 コマンドを実行して、サインイン後にプラグイン登録を完了してください:" -ForegroundColor Yellow
            Write-Host "  1) copilot login" -ForegroundColor White
            Write-Host "  2) .\setup-fabric-lab-local.ps1 -RepoDir `"$TargetRepo`" -PluginsOnly" -ForegroundColor White
            Write-Host ""
        } else {
            if ($mpListOut -notlike "*$marketplaceDir*") {
                if ($mpListOut -match "fabric-collection\s*\(") {
                    Write-Info "既存の fabric-collection マーケットプレイスを固定版へ置き換えます..."
                    [void](Invoke-NativeCapture -ExePath $copilotCmd.Source -Arguments @("plugin", "marketplace", "remove", "fabric-collection", "--force"))
                }
                Write-Info "fabric-collection マーケットプレイスを登録中..."
                $addRes = Invoke-NativeCapture -ExePath $copilotCmd.Source -Arguments @("plugin", "marketplace", "add", $marketplaceDir)
                if ($addRes.ExitCode -ne 0) { throw "fabric-collection の登録に失敗しました: $($addRes.Output)" }
            }

            Write-Info "必須プラグイン（fabric-skills / powerbi-authoring）を有効化中..."
            [void](Invoke-NativeCapture -ExePath $copilotCmd.Source -Arguments @("plugin", "install", "fabric-skills@fabric-collection"))
            [void](Invoke-NativeCapture -ExePath $copilotCmd.Source -Arguments @("plugin", "install", "powerbi-authoring@fabric-collection"))

            $mpListRes2 = Invoke-NativeCapture -ExePath $copilotCmd.Source -Arguments @("plugin", "marketplace", "list")
            if ($mpListRes2.Output -notmatch "rayfin-skills") {
                Write-Info "rayfin-skills マーケットプレイスを登録中..."
                $addRayRes = Invoke-NativeCapture -ExePath $copilotCmd.Source -Arguments @("plugin", "marketplace", "add", $Pins.RAYFIN_SKILLS_MARKETPLACE)
                if ($addRayRes.ExitCode -ne 0) { throw "rayfin-skills の登録に失敗しました: $($addRayRes.Output)" }
            }
            Write-Info "必須プラグイン（rayfin）を有効化中..."
            [void](Invoke-NativeCapture -ExePath $copilotCmd.Source -Arguments @("plugin", "install", "rayfin@rayfin-skills"))
            Write-Ok "必須プラグイン 3 種の登録が完了しました"
        }
    }
}

# ---------------------------------------------------------------------------
# Step 7: 環境診断（scripts/doctor.py）の実行
# ---------------------------------------------------------------------------
if (-not $SkipDoctor) {
    Write-Step "Step 7: 環境診断（scripts/doctor.py）"
    $doctorPath = Join-Path $TargetRepo "scripts\doctor.py"
    if ($DryRun) {
        Write-Dry "Push-Location `"$TargetRepo`"; python3 scripts/doctor.py; Pop-Location"
    } elseif (Test-Path $doctorPath) {
        $py3Cmd = Get-Command python3.cmd, python3.exe, python.exe -ErrorAction SilentlyContinue |
            Where-Object { $_.Source -notlike "*\Microsoft\WindowsApps\*" } |
            Select-Object -First 1
        if ($py3Cmd) {
            Push-Location $TargetRepo
            try {
                & $py3Cmd.Source "scripts\doctor.py"
                $docExit = $LASTEXITCODE
            } finally {
                Pop-Location
            }
            Write-Host ""
            if ($docExit -eq 0) {
                Write-Ok "環境診断が FAIL 0 件で完了しました！ 'cd `"$TargetRepo`"' して 'copilot' を起動し、Lab 00 の 0-5（student 番号登録）へ進めます。"
            } else {
                Write-WarnMsg "上記で [FAIL] と表示された項目を確認してください（copilot login 未実施の場合はログイン後に -PluginsOnly を実行してください）。"
            }
        }
    } else {
        Write-WarnMsg "doctor.py が見つかりません: $doctorPath"
    }
}
