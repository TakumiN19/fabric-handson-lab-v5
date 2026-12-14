# Microsoft Fabric × GitHub Copilot CLI ハンズオン Lab V5 — ローカル PC 環境構築 完全ガイド（Codespaces / Docker 不要）

本ガイドは、[`TakumiN19/fabric-handson-lab-v5`](https://github.com/TakumiN19/fabric-handson-lab-v5) を **GitHub Codespaces やローカル Docker（Dev Container）を使えない PC** で受講・運営するための環境構築手順書です。

リポジトリ内の `.devcontainer/` 定義・`config/versions.env`・`scripts/doctor.py`・`scripts/lab.py` の全要件を網羅しています。特に **Windows（PowerShell 5.1 / PowerShell 7）実機で発生する非互換ポイント** を事前に解消し、Lab 00〜Lab 11（および任意 B：Microsoft Foundry 連携）をそのまま完走できる状態を作ります。

---

## 目次

1. [全体像：Dev Container が行っていることとローカル環境の対応](#1-全体像dev-container-が行っていることとローカル環境の対応)
2. [クイックスタート：PowerShell スクリプト／ワンライナーで一括構築する](#2-クイックスタートpowershell-スクリプトワンライナーで一括構築する)
   - [2-A. セットアップスクリプト（setup-fabric-lab-local.ps1）を使う方法](#2-a-セットアップスクリプトsetup-fabric-lab-localps1を使う方法推奨)
   - [2-B. スクリプト保存不要：PowerShell コピペ用フェーズ別ワンライナー集](#2-b-スクリプト保存不要powershell-コピペ用フェーズ別ワンライナー集)
3. [詳細 Step-by-Step 手順（手動実行・仕組みの解説・管理者権限なし代替）](#3-詳細-step-by-step-手順手動実行仕組みの解説管理者権限なし代替)
   - [Step 1: PowerShell の起動と実行ポリシーの設定](#step-1-powershell-の起動と実行ポリシーの設定)
   - [Step 2: OS 基盤ツールとランタイムの導入（管理者権限あり／なし両対応）](#step-2-os-基盤ツールとランタイムの導入管理者権限ありなし両対応)
   - [Step 3: 教材リポジトリの取得](#step-3-教材リポジトリの取得)
   - [Step 4: Windows 固有の互換性調整（python3 シムと lab.py の az.cmd 対応）](#step-4-windows-固有の互換性調整python3-シムと-labpy-の-azcmd-対応)
   - [Step 5: 検証済み npm グローバル CLI 3 種の固定バージョン導入](#step-5-検証済み-npm-グローバル-cli-3-種の固定バージョン導入)
   - [Step 6: GitHub Copilot CLI サインインと検証済みプラグインの導入](#step-6-github-copilot-cli-サインインと検証済みプラグインの導入)
   - [Step 7: 環境診断（doctor.py）とハンズオン本編（Lab 00・01・09）への接続](#step-7-環境診断doctorpyとハンズオン本編lab-000109への接続)
4. [トラブルシューティング逆引き表](#4-トラブルシューティング逆引き表)
5. [付録 A：macOS（Homebrew / zsh）向けセットアップ手順とワンライナー](#5-付録-amacoshomebrew--zsh向けセットアップ手順とワンライナー)
6. [付録 B：ワークショップ終了後のクリーンアップ手順](#6-付録-bワークショップ終了後のクリーンアップ手順)

---

## 1. 全体像：Dev Container が行っていることとローカル環境の対応

`fabric-handson-lab-v5` の Dev Container は、`Dockerfile`・`devcontainer.json`・`.devcontainer/scripts/setup.sh` の 3 ファイルで環境を組み立てています。ローカル PC で再現する際は、下図の 4 層を置き換えます。

![Dev Container の 4 層とローカル導入手段の対応表](figures/01-devcontainer-vs-local-map.svg)

### 必要なツール・パッケージ・プラグイン一覧（`config/versions.env` 準拠）

| 区分 | ツール / パッケージ | 基準バージョン | 必須 / 任意 | 主な用途・使用する Lab | ローカル導入時の扱い |
|---|---|---|---|---|---|
| 基本ツール | **Git** | 最新安定版 | **必須** | リポジトリ取得、`skills-for-fabric` タグ固定取得 | `winget`（`Git.Git`）互換版 |
| 言語ランタイム | **Python** | `3.12.11`（3.12 系） | **必須** | `doctor.py`、`lab.py`、`rayfin_az.py`（すべて標準ライブラリのみで動作） | `winget`（`Python.Python.3.12`）互換版（※マイナー/パッチ差は `doctor.py` で `WARN` 表示・進行可） |
| 言語ランタイム | **Node.js / npm** | `22.22.0` / `10.9.4`（`>=22.18.0` 必須） | **必須** | Copilot CLI、Rayfin アプリ開発（Lab 09・11）、Power BI CLI（Lab 06・10）、MCP 起動（`npx`） | Node 22 LTS（または 24 系）で `doctor.py` が `OK` 判定 |
| クラウド CLI | **Azure CLI (`az`)** | `2.89.1` | **必須** | Lab 01〜11 の Fabric REST API / OneLake / Power BI API / Data Agent MCP / Rayfin 認証ラッパー | `winget`（`Microsoft.AzureCLI`）互換版または v2.89.1 ポータブル ZIP |
| npm グローバル CLI | **`@github/copilot`** | `1.0.114-0` | **必須** | ハンズオン全体の日本語プロンプト実行基盤 | `npm install -g` で**バージョン固定導入** |
| npm グローバル CLI | **`@microsoft/rayfin-cli`** | `2.0.1` | **必須** | Fabric App `taxi-insights` の作成・型生成・公開（Lab 09・11） | `npm install -g` で**バージョン固定導入** |
| npm グローバル CLI | **`@microsoft/powerbi-report-authoring-cli`** | `0.5.0` | **必須** | `powerbi-report-author` コマンドによる PBIR 生成・検証（Lab 06・10） | `npm install -g` で**バージョン固定導入** |
| 任意 CLI | **`go-sqlcmd` (`sqlcmd`)** | `1.10.0` | 任意 | Lab 04 で Warehouse へ手動 SQL 接続して確認したい場合のみ（未導入時は `WARN`） | `winget`（`Microsoft.Sqlcmd` `--version 1.10.0`）または公式 ZIP |
| 任意 Python 依存 | **`pandas` / `pyarrow`** | `2.3.3` / `21.0.0` | 任意（講師・開発者用） | リポジトリ整合テスト `tests/validate_repo.py` のサンプル Parquet 検証のみ | `.venv` に分離導入（※受講者の Lab データ加工ではローカル pandas 使用禁止） |
| Copilot マーケットプレイス① | **`microsoft/skills-for-fabric`** | タグ `v0.3.23`（コミット `540c3c58...`） | **必須** | `fabric-collection` としてローカル登録し、`fabric-skills` と `powerbi-authoring` を導入 | タグ・コミット SHA 照合付きでローカル clone 登録 |
| Copilot マーケットプレイス② | **`microsoft/rayfin`** | リポジトリ最新 | **必須** | `rayfin-skills` として登録し、`rayfin` プラグインを導入（Lab 09・11） | `copilot plugin marketplace add microsoft/rayfin` |
| プロジェクト同梱スキル | **`.github/skills/*`** | リポジトリ同梱 | **必須**（自動） | `ontology-v2`（Lab 07 V2 TMDL）、`powerbi-digicho-dashboard-authoring`（Lab 10 デジタル庁テーマ） | リポジトリを clone / 展開するだけで自動認識 |
| エディター・ブラウザ | **VS Code** ＋ **Edge / Chrome** | 最新版 | **推奨 / 必須** | 作業用ターミナル、ポート `5173` プレビュー、InPrivate ウィンドウでの認証・ポータル確認 | 導入済みのものをそのまま利用可 |

> **前提アカウント・ライセンス（ローカルでも Codespaces と共通）**
> - Copilot CLI が許可された **GitHub アカウント（Copilot ライセンス付き）**
> - 講師から配布された **student 番号と Fabric アカウント**（有料 Fabric 容量上のワークスペース、Lab 05・06・10 では Power BI Pro / PPU 相当または無料試用版が必要）

---

## 2. クイックスタート：PowerShell スクリプト／ワンライナーで一括構築する

全体の作業フローは下図の 3 段構成です。スクリプトおよびワンライナーは**何度実行しても壊れない冪等（べきとう）設計**になっており、本人のブラウザ承認が必要なサインイン操作だけを対話で行います。

![ローカル環境セットアップの 3 段フローと認証ゲート](figures/02-setup-pipeline-flow.svg)

---

### 2-A. セットアップスクリプト（`setup-fabric-lab-local.ps1`）を使う方法（推奨）

同梱の `setup-fabric-lab-local.ps1` を使うと、OS 権限の自動判定（管理者権限あり／なし）から Windows 互換調整、固定バージョン導入、`doctor.py` 診断までを自動で進めます（Windows PowerShell 5.1 / PowerShell 7 両対応）。

#### ① 事前確認（ドライラン：環境を一切変更せずに実行予定コマンドを確認）

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-fabric-lab-local.ps1 -DryRun
```

#### ② ツール導入・リポジトリ取得・Windows 互換調整の実行

- **標準の PC（`winget` の UAC 昇格が可能な場合）**:
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-fabric-lab-local.ps1 -IncludeSqlcmd -DisableAzureWamBroker
  ```

- **管理者権限がない企業貸与 PC（すべてユーザー領域 `%LOCALAPPDATA%` / `%APPDATA%` 内で完結させる場合）**:
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-fabric-lab-local.ps1 -Scope User -IncludeSqlcmd -DisableAzureWamBroker
  ```

#### ③ GitHub Copilot CLI にサインインし、プラグイン登録を完了する

初回実行時に Copilot CLI が未サインインの場合は案内が表示されます。新しい PowerShell（または VS Code ターミナル）を開き、以下の 2 コマンドで完了します。

```powershell
# 1. GitHub Copilot CLI にサインイン（ブラウザが開かない場合は copilot login --device-code）
copilot login

# 2. 必須プラグイン 3 種（Fabric 側 v0.3.23 固定 + rayfin）の登録と環境診断を実行
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-fabric-lab-local.ps1 -PluginsOnly
```

`[OK] 環境診断が FAIL 0 件で完了しました！` と表示されたら、`cd .\fabric-handson-lab-v5` から `copilot` を起動し、[Lab 00 の 0-5（student 番号登録）](https://github.com/TakumiN19/fabric-handson-lab-v5/blob/main/labs/00-setup.md#0-5-自分の-student-番号を一度だけ登録する) へ進めます。

---

### 2-B. スクリプト保存不要：PowerShell コピペ用フェーズ別ワンライナー集

`.ps1` ファイルを配置せず、PowerShell ウィンドウへコマンドを貼り付けながら段階的に進めたい場合は、以下の **フェーズ ①〜⑤** を上から順に実行してください。

#### フェーズ ①：実行ポリシー設定 ＋ OS 基盤ツール一括導入（`winget`）

```powershell
Set-ExecutionPolicy RemoteSigned -Scope CurrentUser -Force; foreach ($id in @('Git.Git','Python.Python.3.12','OpenJS.NodeJS.LTS','Microsoft.AzureCLI')) { winget install --id $id --exact --accept-package-agreements --accept-source-agreements }; $env:Path = [Environment]::GetEnvironmentVariable('Path','User') + ';' + [Environment]::GetEnvironmentVariable('Path','Machine')
```

> ※ 任意の `go-sqlcmd` v1.10.0 も入れる場合は続けて次を実行します：
> ```powershell
> winget install --id Microsoft.Sqlcmd --exact --version 1.10.0 --accept-package-agreements --accept-source-agreements; $env:Path = [Environment]::GetEnvironmentVariable('Path','User') + ';' + [Environment]::GetEnvironmentVariable('Path','Machine')
> ```

#### フェーズ ②：リポジトリ取得 ＋ Windows 互換調整（`python3.cmd` シム ＆ `lab.py` の `az.cmd` 対応）

```powershell
git clone https://github.com/TakumiN19/fabric-handson-lab-v5.git; Set-Location .\fabric-handson-lab-v5; $bin = "$env:LOCALAPPDATA\fabric-handson-lab\bin"; New-Item -ItemType Directory -Path $bin -Force | Out-Null; $py = (Get-Command py.exe -ErrorAction SilentlyContinue | ForEach-Object { & $_.Source -3.12 -c "import sys;print(sys.executable)" 2>$null }); if (-not $py) { $py = (Get-Command python.exe -All | Where-Object { $_.Source -notlike '*\WindowsApps\*' } | Select-Object -First 1).Source }; [IO.File]::WriteAllText("$bin\python3.cmd", "@echo off`r`n`"$($py.Trim())`" %*`r`n", (New-Object Text.UTF8Encoding($false))); $up = [Environment]::GetEnvironmentVariable('Path','User'); if ($up -notlike "$bin*") { [Environment]::SetEnvironmentVariable('Path', "$bin;$up", 'User') }; $env:Path = "$bin;$env:APPDATA\npm;$env:Path"; python3 -c "import pathlib,re; p=pathlib.Path('scripts/lab.py'); t=p.read_text('utf-8'); pathlib.Path('.lab/backups').mkdir(parents=True,exist_ok=True); b=pathlib.Path('.lab/backups/lab.py.orig'); b.exists() or b.write_text(t,'utf-8'); t=re.sub(r'^import re\s*$','import re\nimport shutil',t,count=1,flags=re.M) if 'import shutil' not in t else t; old='result = subprocess.run([\"az\", *args, \"--only-show-errors\", \"-o\", \"json\"], capture_output=True, text=True)'; new='az_exe = shutil.which(\"az\") or shutil.which(\"az.cmd\") or \"az\"\n    result = subprocess.run([az_exe, *args, \"--only-show-errors\", \"-o\", \"json\"], capture_output=True, text=True)'; p.write_text(t.replace(old,new),'utf-8') if 'shutil.which(\"az.cmd\")' not in t else None; print('Windows compat ready')"
```

#### フェーズ ③：検証済みバージョンの npm グローバル CLI 3 種を一括導入

```powershell
npm install --global --no-audit --no-fund "@github/copilot@1.0.114-0" "@microsoft/rayfin-cli@2.0.1" "@microsoft/powerbi-report-authoring-cli@0.5.0"
```

#### フェーズ ④：Copilot CLI サインイン ＋ 検証済みプラグイン 3 種の固定登録

まず本人認証を行います：

```powershell
copilot login
```

サインイン完了後、次のワンライナーで `skills-for-fabric`（`v0.3.23` コミット照合付き）と `rayfin` を登録します：

```powershell
$mp = "$env:LOCALAPPDATA\fabric-handson-lab\skills-for-fabric-v0.3.23"; if (-not (Test-Path "$mp\.git")) { git -c advice.detachedHead=false clone --quiet --depth 1 --branch v0.3.23 https://github.com/microsoft/skills-for-fabric.git $mp }; $sha = (git -C $mp rev-parse HEAD).Trim(); if ($sha -ne '540c3c58abc804c2715c6632026784f04b342388') { throw "Unexpected commit: $sha" }; copilot plugin marketplace add $mp; copilot plugin install fabric-skills@fabric-collection; copilot plugin install powerbi-authoring@fabric-collection; copilot plugin marketplace add microsoft/rayfin; copilot plugin install rayfin@rayfin-skills
```

#### フェーズ ⑤：環境診断と Copilot 起動

```powershell
az config set core.enable_broker_on_windows=false; python3 scripts/doctor.py
```

`0 FAIL` であることを確認したら、そのまま `copilot` を実行してハンズオンを開始します。

---

## 3. 詳細 Step-by-Step 手順（手動実行・仕組みの解説・管理者権限なし代替）

ここからは、各ステップで何を行っているか、確認方法、および **管理者権限（UAC 昇格）が使えない PC での代替手順** を 1 つずつ詳しく説明します。

---

### Step 1: PowerShell の起動と実行ポリシーの設定

Windows PowerShell 5.1（標準搭載の `powershell.exe`）および PowerShell 7（`pwsh.exe`）のどちらでも作業できます。
ただし Windows PowerShell 5.1 の既定ではスクリプト実行ポリシーが `Restricted` になっており、後続で導入する `npm`（`npm.ps1`）や `copilot`（`copilot.ps1`）の呼び出しがブロックされます。

#### 実行コマンド（管理者権限は不要）

```powershell
# 現在のユーザー領域のみ RemoteSigned を許可
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser -Force

# 確認（RemoteSigned または Unrestricted / Bypass であれば OK）
Get-ExecutionPolicy -List
```

> **補足**: グループポリシー（`MachinePolicy` / `UserPolicy`）で上書き固定されている環境では、現プロセスのみ有効化する `powershell -ExecutionPolicy Bypass` を使うか、コマンド末尾に `.cmd`（例：`npm.cmd`、`copilot.cmd`）を付けることでも回避できます。

---

### Step 2: OS 基盤ツールとランタイムの導入（管理者権限あり／なし両対応）

#### 2-A. 標準手順（`winget` がそのまま使える PC）

PowerShell で以下を順に実行します（既に導入済みの項目はスキップして構いません）。

```powershell
# 1. Git for Windows
winget install --id Git.Git --exact --accept-package-agreements --accept-source-agreements

# 2. Python 3.12
winget install --id Python.Python.3.12 --exact --accept-package-agreements --accept-source-agreements

# 3. Node.js 22 LTS（Rayfin は >= 22.18.0 が必須）
winget install --id OpenJS.NodeJS.LTS --exact --accept-package-agreements --accept-source-agreements

# 4. Azure CLI
winget install --id Microsoft.AzureCLI --exact --accept-package-agreements --accept-source-agreements

# 5.（任意）go-sqlcmd v1.10.0 — Lab 04 の手動確認用
winget install --id Microsoft.Sqlcmd --exact --version 1.10.0 --accept-package-agreements --accept-source-agreements

# 6.（未導入の場合・推奨）Visual Studio Code
winget install --id Microsoft.VisualStudioCode --exact --accept-package-agreements --accept-source-agreements
```

インストール直後に現在の PowerShell ウィンドウへ新しい `PATH` を反映するには、ウィンドウを開き直すか次を実行します：

```powershell
$env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" + [Environment]::GetEnvironmentVariable("Path", "Machine")
```

---

#### 2-B. 代替手順：管理者権限なし（UAC 昇格不可）の企業貸与 PC の場合

`OpenJS.NodeJS.LTS` や `Microsoft.AzureCLI` の標準 MSI インストーラーはマシン領域（`C:\Program Files`）への書き込み権限を要求します。UAC 昇格が許可されていない端末では、**ユーザー領域インストーラー（`--scope user`）と公式ポータブル ZIP** を組み合わせて、`%LOCALAPPDATA%\fabric-handson-lab\tools` 配下だけで環境を完結できます。

```powershell
$ToolsRoot = "$env:LOCALAPPDATA\fabric-handson-lab\tools"
New-Item -ItemType Directory -Path $ToolsRoot -Force | Out-Null

# 1. Git と Python 3.12 はユーザー領域スコープに対応
winget install --id Git.Git --exact --scope user --accept-package-agreements --accept-source-agreements
winget install --id Python.Python.3.12 --exact --scope user --accept-package-agreements --accept-source-agreements

# 2. Node.js v22.22.0 公式ポータブル ZIP をユーザー領域に展開（x64 の例。ARM64 PC は win-arm64 に変更）
$NodeVer = "22.22.0"
$NodeZip = "$env:TEMP\node-v$NodeVer-win-x64.zip"
Invoke-WebRequest -Uri "https://nodejs.org/dist/v$NodeVer/node-v$NodeVer-win-x64.zip" -OutFile $NodeZip
Expand-Archive -Path $NodeZip -DestinationPath "$ToolsRoot\nodejs" -Force
Remove-Item $NodeZip -Force

# 3. Azure CLI v2.89.1 公式ポータブル ZIP をユーザー領域に展開（展開に数分かかります）
$AzVer = "2.89.1"
$AzZip = "$env:TEMP\azure-cli-$AzVer-x64.zip"
Invoke-WebRequest -Uri "https://azcliprod.blob.core.windows.net/msi/azure-cli-$AzVer-x64.zip" -OutFile $AzZip
Expand-Archive -Path $AzZip -DestinationPath "$ToolsRoot\azure-cli-$AzVer" -Force
Remove-Item $AzZip -Force

# 4.（任意）go-sqlcmd v1.10.0 ポータブル ZIP（SHA-256 検証付き）
$SqlZip = "$env:TEMP\sqlcmd-windows-amd64.zip"
Invoke-WebRequest -Uri "https://github.com/microsoft/go-sqlcmd/releases/download/v1.10.0/sqlcmd-windows-amd64.zip" -OutFile $SqlZip
if ((Get-FileHash $SqlZip -Algorithm SHA256).Hash.ToLower() -ne "a4c28332fcc6e497d655e53ac8f4939f4ab170f9cfd32d0fa5081b60f4d9d691") {
    throw "go-sqlcmd SHA-256 mismatch"
}
Expand-Archive -Path $SqlZip -DestinationPath "$ToolsRoot\sqlcmd-1.10.0" -Force
Remove-Item $SqlZip -Force

# 5. 展開した 3 つの bin フォルダーをユーザー環境変数 PATH の先頭へ登録
$AddPaths = @(
    "$ToolsRoot\nodejs\node-v$NodeVer-win-x64",
    "$ToolsRoot\azure-cli-$AzVer\bin",
    "$ToolsRoot\sqlcmd-1.10.0"
) | Where-Object { Test-Path $_ }
$CurUserPath = [Environment]::GetEnvironmentVariable("Path", "User")
$MergedUserPath = (($AddPaths + ($CurUserPath -split ";")) | Where-Object { $_ } | Select-Object -Unique) -join ";"
[Environment]::SetEnvironmentVariable("Path", $MergedUserPath, "User")
$env:Path = "$MergedUserPath;" + [Environment]::GetEnvironmentVariable("Path", "Machine")
```

#### Step 2 の動作確認

```powershell
git --version
python --version    # または py -3.12 --version
node --version      # v22.18.0 以上（基準 v22.22.0）
npm --version
az version -o table
```

---

### Step 3: 教材リポジトリの取得

作業用フォルダー（例：`$HOME\work` など任意の場所。OneDrive 同期配下は `node_modules` 生成時の同期負荷が高くなるため、**OneDrive 外のローカルパス**を推奨します）に移動してリポジトリを取得します。

```powershell
# 作業用ディレクトリの作成・移動（OneDrive 外を推奨）
New-Item -ItemType Directory -Path "$HOME\workshops" -Force | Out-Null
Set-Location "$HOME\workshops"

# Git で取得する場合
git clone https://github.com/TakumiN19/fabric-handson-lab-v5.git
Set-Location .\fabric-handson-lab-v5
```

> **Git が使えない環境のフォールバック（PowerShell で ZIP 取得・展開）**:
> ```powershell
> Invoke-WebRequest -Uri "https://github.com/TakumiN19/fabric-handson-lab-v5/archive/refs/heads/main.zip" -OutFile "$env:TEMP\lab-v5.zip"
> Expand-Archive -Path "$env:TEMP\lab-v5.zip" -DestinationPath "$HOME\workshops" -Force
> Rename-Item "$HOME\workshops\fabric-handson-lab-v5-main" "fabric-handson-lab-v5"
> Set-Location "$HOME\workshops\fabric-handson-lab-v5"
> ```

---

### Step 4: Windows 固有の互換性調整（`python3` シムと `lab.py` の `az.cmd` 対応）

Linux コンテナー前提で書かれた教材を Windows ローカルでそのまま動かすと、以下の **4 つの非互換・競合** に遭遇します。ここでまとめて解消しておきます。

![Windows ローカルで止まる 4 つの非互換と対策](figures/03-windows-pitfalls-and-fixes.svg)

#### 4-1. `python3.cmd` シムの作成（Microsoft Store エイリアス競合の解消）

教材内の `.github/copilot-instructions.md`、全 Lab 手順、およびカスタムスキルはすべて `python3 scripts/lab.py ...` と記述しています。一方、Windows の公式 Python 3.12 インストーラーは `python.exe` と `py.exe` のみを導入し、`python3.exe` を作りません。さらに Windows 11 既定では `%LOCALAPPDATA%\Microsoft\WindowsApps\python3.exe`（Microsoft Store 誘導エイリアス）が存在するため、`python3` を実行すると Microsoft Store が開くかエラー終了します。

PowerShell の `Set-Alias` は現シェル内でしか効かず、**Copilot CLI が裏側で起動するサブプロセスからは見えない**ため、ユーザー `PATH` の先頭に軽量な `python3.cmd` シムを配置するのが最も確実です。

```powershell
$ShimDir = "$env:LOCALAPPDATA\fabric-handson-lab\bin"
New-Item -ItemType Directory -Path $ShimDir -Force | Out-Null

# WindowsApps 以外の本物の Python 3.12（または 3.10+）のフルパスを特定
$PyExe = (& py -3.12 -c "import sys; print(sys.executable)" 2>$null)
if (-not $PyExe) {
    $PyExe = (Get-Command python.exe -All | Where-Object { $_.Source -notlike "*\Microsoft\WindowsApps\*" } | Select-Object -First 1).Source
}
$PyExe = $PyExe.Trim()

# python3.cmd シムを作成し、ユーザー PATH の先頭（WindowsApps より前）へ配置
[System.IO.File]::WriteAllText("$ShimDir\python3.cmd", "@echo off`r`n`"$PyExe`" %*`r`n", (New-Object System.Text.UTF8Encoding($false)))
$UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
$Cleaned = ($UserPath -split ";" | Where-Object { $_ -and ($_.TrimEnd("\") -ne $ShimDir) }) -join ";"
[Environment]::SetEnvironmentVariable("Path", "$ShimDir;$Cleaned", "User")
$env:Path = "$ShimDir;$env:Path"

# 確認（Microsoft Store が開かず、Python 3.12.x と表示されれば成功）
Get-Command python3
python3 --version
```

> **補足**: Windows の **［設定］›［アプリ］›［アプリの詳細設定］›［アプリ実行エイリアス］** から「アプリ インストーラー (`python.exe` / `python3.exe`)」をオフにしておくとさらに確実です。

---

#### 4-2. `scripts/lab.py`（および `scripts/instructor/workspaces.py`）の `az.cmd` 解決パッチ適用

**なぜ必要か（実機検証済み）**:
- `scripts/doctor.py` と `scripts/rayfin_az.py` は `shutil.which("az") or shutil.which("az.cmd")` を使って Windows のバッチファイルを解決しています。
- しかし **`scripts/lab.py`（123 行目 `az_json()`）は `subprocess.run(["az", ...])` を直接呼んでいます**。Windows 版 Azure CLI の実体は `az.exe` ではなく `az.cmd` であるため、Python の `CreateProcess`（`shell=False`）は `.cmd` を検索せず、**Lab 01〜11 のすべての `lab.py` コマンドおよび `rayfin_az.py` が `FileNotFoundError: [WinError 2]` で停止します**。

リポジトリのルート（`fabric-handson-lab-v5`）で次のコマンドを実行すると、`.lab/backups/`（`.gitignore` 対象）に元ファイルの控えを保存したうえで、2 行の互換パッチを冪等に適用します。

```powershell
@'
import pathlib, py_compile, re

targets = [
    (
        pathlib.Path("scripts/lab.py"),
        "lab.py.orig",
        'result = subprocess.run(["az", *args, "--only-show-errors", "-o", "json"], capture_output=True, text=True)',
        'az_exe = shutil.which("az") or shutil.which("az.cmd") or "az"\n    result = subprocess.run([az_exe, *args, "--only-show-errors", "-o", "json"], capture_output=True, text=True)',
    ),
    (
        pathlib.Path("scripts/instructor/workspaces.py"),
        "workspaces.py.orig",
        'result = subprocess.run(["az", "ad", "user", "show",',
        'az_exe = shutil.which("az") or shutil.which("az.cmd") or "az"\n    result = subprocess.run([az_exe, "ad", "user", "show",',
    ),
]

backup_dir = pathlib.Path(".lab/backups")
backup_dir.mkdir(parents=True, exist_ok=True)

for path, backup_name, old_call, new_call in targets:
    if not path.exists():
        continue
    text = path.read_text(encoding="utf-8")
    if 'shutil.which("az.cmd")' in text:
        print(f"[OK] Already patched: {path}")
        continue
    backup_path = backup_dir / backup_name
    if not backup_path.exists():
        backup_path.write_text(text, encoding="utf-8")
    if not re.search(r"^import shutil\s*$", text, flags=re.MULTILINE):
        if re.search(r"^import re\s*$", text, flags=re.MULTILINE):
            text = re.sub(r"^import re\s*$", "import re\nimport shutil", text, count=1, flags=re.MULTILINE)
        else:
            text = re.sub(r"^import subprocess\s*$", "import shutil\nimport subprocess", text, count=1, flags=re.MULTILINE)
    assert old_call in text, f"Target pattern not found in {path}"
    patched = text.replace(old_call, new_call, 1)
    path.write_text(patched, encoding="utf-8", newline="\n")
    py_compile.compile(str(path), doraise=True)
    print(f"[OK] Patched: {path} (backup: {backup_path})")
'@ | python3 -
```

パッチ後に `az.cmd` が Python から正常に呼び出せることを確かめます：

```powershell
python3 -c "import sys; sys.path.insert(0, 'scripts'); import lab; print('Azure CLI via lab.py:', lab.az_json('version')['azure-cli'])"
```

`Azure CLI via lab.py: 2.89.1`（導入済みのバージョン）が表示されれば完了です。

---

### Step 5: 検証済み npm グローバル CLI 3 種の固定バージョン導入

`.devcontainer/scripts/setup.sh` および `config/versions.env` とまったく同じバージョンを指定して、3 つの npm グローバル CLI を導入します。

```powershell
# npm のグローバル導入先が書き込み可能なユーザー領域（%APPDATA%\npm）であることを確認
$NpmPrefix = (npm config get prefix).Trim()
if ($NpmPrefix -like "$env:ProgramFiles*") {
    npm config set prefix "$env:APPDATA\npm"
}

# 3 つの必須 CLI を検証済みバージョンで導入
npm install --global --no-audit --no-fund `
  "@github/copilot@1.0.114-0" `
  "@microsoft/rayfin-cli@2.0.1" `
  "@microsoft/powerbi-report-authoring-cli@0.5.0"
```

#### Step 5 の動作確認（VS Code の `copilot-shim` 優先順に注意）

```powershell
# %APPDATA%\npm が VS Code 同梱の copilot-shim より前に解決されるか確認
Get-Command copilot, rayfin, powerbi-report-author | Select-Object Name, Source

copilot --version
rayfin --version
powerbi-report-author --version
```

> **重要メモ（VS Code 統合ターミナル利用時）**:
> VS Code の最新リリースは `...\Microsoft VS Code\bin\copilot-shim\copilot.exe` を PATH に追加する場合があります。`Get-Command copilot` の `Source` が `%APPDATA%\npm\copilot.ps1`（または `copilot.cmd`）ではなく `copilot-shim` を指している場合は、以下で `%APPDATA%\npm` をユーザー `PATH` の先頭へ配置してください：
> ```powershell
> $NpmBin = "$env:APPDATA\npm"
> $Cur = ([Environment]::GetEnvironmentVariable("Path", "User") -split ";" | Where-Object { $_ -and ($_.TrimEnd("\") -ne $NpmBin) }) -join ";"
> [Environment]::SetEnvironmentVariable("Path", "$NpmBin;$Cur", "User")
> $env:Path = "$NpmBin;$env:Path"
> ```

#### （任意・講師／リポジトリ開発者のみ）`tests/validate_repo.py` 用 Python パッケージの導入

受講者が Lab 00〜11 を進めるうえでは Python の外部パッケージは一切不要です（業務データの取り込み・加工はローカルの pandas ではなく Fabric Notebook 上で実行するのが教材のルールです）。
講師や教材開発者がローカルで `python3 tests/validate_repo.py` のサンプル Parquet 整合チェックまで実行したい場合のみ、仮想環境 `.venv` に導入します：

```powershell
python3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install "pandas==2.3.3" "pyarrow==21.0.0"
.\.venv\Scripts\python.exe tests/validate_repo.py
```

---

### Step 6: GitHub Copilot CLI サインインと検証済みプラグインの導入

#### 6-1. GitHub Copilot CLI へサインインする（本人操作）

```powershell
copilot login
```

- ローカル PC では既定のブラウザが自動で開きます。開かない場合や別プロファイルのブラウザで認証したい場合は次を実行します：
  ```powershell
  copilot login --device-code
  ```
- 表示されたワンタイムコードを `https://github.com/login/device` に入力し、**Copilot ライセンスが有効な GitHub アカウント**で承認します。

#### 6-2. `microsoft/skills-for-fabric`（`v0.3.23` 固定版）マーケットプレイスとプラグインの登録

単に `copilot plugin marketplace add microsoft/skills-for-fabric` を実行すると最新の `main` ブランチが取得され、`doctor.py` のバージョン検査で `WARN` が出るほか、仕様変更の影響を受ける可能性があります。`.devcontainer/scripts/setup.sh` と同様に、**検証済みタグ `v0.3.23`（コミット `540c3c58abc804c2715c6632026784f04b342388`）をローカルへ clone してコミット SHA を検証してから登録**します。

```powershell
$SkillsTag    = "v0.3.23"
$ExpectedSha  = "540c3c58abc804c2715c6632026784f04b342388"
$MarketParent = "$env:LOCALAPPDATA\fabric-handson-lab"
$MarketDir    = "$MarketParent\skills-for-fabric-$SkillsTag"

New-Item -ItemType Directory -Path $MarketParent -Force | Out-Null

if (-not (Test-Path "$MarketDir\.git")) {
    git -c advice.detachedHead=false -c credential.helper= clone --quiet --depth 1 `
      --branch $SkillsTag "https://github.com/microsoft/skills-for-fabric.git" $MarketDir
}

# コミットハッシュの厳密照合
$ActualSha = (git -C $MarketDir rev-parse HEAD).Trim()
if ($ActualSha -ne $ExpectedSha) {
    throw "skills-for-fabric のコミットが期待値と一致しません: $ActualSha"
}

# 既存の fabric-collection が別パスを指していれば入れ替え
$MpList = (copilot plugin marketplace list) -join "`n"
if ($MpList -notlike "*$MarketDir*") {
    if ($MpList -match "fabric-collection\s*\(") {
        copilot plugin marketplace remove fabric-collection --force
    }
    copilot plugin marketplace add $MarketDir
}

# 必須プラグイン 2 種を導入
copilot plugin install fabric-skills@fabric-collection
copilot plugin install powerbi-authoring@fabric-collection
```

#### 6-3. `microsoft/rayfin` マーケットプレイスとプラグインの登録

```powershell
$MpList = (copilot plugin marketplace list) -join "`n"
if ($MpList -notmatch "rayfin-skills") {
    copilot plugin marketplace add microsoft/rayfin
}
copilot plugin install rayfin@rayfin-skills

# 導入済みプラグイン一覧の確認
copilot plugin list
```

> **注意（非推奨プラグインの重複回避）**:
> 以前に `skills-for-fabric`、`fabric-authoring`、`fabric-consumption`、`fabric-operations` を導入していた場合、`fabric-skills` と同じ MCP サーバーが重複登録されて `doctor.py` が `WARN` を出します。表示された場合は `copilot plugin uninstall <別名>@fabric-collection`（または無効化）で整理してください。
> なお、`fabric-skills` と `powerbi-authoring` の両方が `powerbi-modeling-mcp` を定義しているため、Copilot 起動時に `also defined by plugin` という案内が 1 行出ることがありますが、これは教材仕様どおりであり動作に影響はありません。

---

### Step 7: 環境診断（`doctor.py`）とハンズオン本編（Lab 00・01・09）への接続

教材リポジトリのルート（`fabric-handson-lab-v5`）にいることを確認し、読み取り専用の診断スクリプトを実行します。

```powershell
python3 scripts/doctor.py
```

#### 期待される診断結果（Lab 00 開始時点）

```text
[OK  ] node                       22.22.0
[OK  ] npm                        10.9.4
[OK  ] az                         2.89.1
[OK  ] copilot                    1.0.114-0
[OK  ] python                     3.12.11
[OK  ] sqlcmd                     1.10.0          # 未導入の場合は [WARN]（任意のため進行可）
[OK  ] powerbi-report-author      0.5.0
[OK  ] plugin:fabric-skills       有効
[OK  ] plugin:powerbi-authoring   有効
[OK  ] plugin:rayfin              有効
[WARN] azure-login                未サインイン（Lab 01 で実施）
[OK  ] skill:ontology-v2          同梱済み
[OK  ] skill:powerbi-digicho-dashboard-authoring  同梱済み
[WARN] student                    未登録（Lab 00 の 0-5 で登録）

14 checks: 0 FAIL, 2 WARN
```

- **`0 FAIL` であれば環境構築は完了です！**
  - `python`・`az`・`npm`・`copilot` のパッチバージョンが `config/versions.env` とわずかに異なる場合も `[WARN] <実測値>（検証済み: <基準値>）` と表示されますが、終了コード `0`（`0 FAIL`）であればそのまま進行できます。
  - `azure-login` と `student` の `[WARN]` は、直後の Lab 00-5 と Lab 01 で解消するため正常です。

---

#### ローカル Windows PC でハンズオン本編（Lab 00〜11）を進める際の 3 つの実践ポイント

##### ポイント ①：Lab 00 は「0-5（student 番号登録）」から合流できる
Step 6〜7 まで終えていれば、Lab 00 の `0-1`〜`0-4` はすでに完了しています。リポジトリルートで `copilot` を起動し、そのまま **[Lab 00 の 0-5](https://github.com/TakumiN19/fabric-handson-lab-v5/blob/main/labs/00-setup.md#0-5-自分の-student-番号を一度だけ登録する)** のプロンプトを入力してください：

```powershell
copilot
```

##### ポイント ②：Lab 01（Azure CLI サインイン）で会社の既存アカウントと混線させないコツ
普段業務で使っている Windows PC では、Windows の認証ブローカー（WAM）が会社の Entra ID アカウントを自動選択したり、`User cancelled the Accounts Control Operation` エラーになったりすることがあります。以下の 2 点を設定しておくと確実です。

1. **WAM ブローカーを無効化し、InPrivate ウィンドウ＋デバイスコード方式を使う**:
   ```powershell
   az config set core.enable_broker_on_windows=false
   ```
   Lab 01-1 で Copilot にサインインを指示する際も「デバイスコード方式にして」と伝えます。表示された `https://microsoft.com/devicelogin` を **Edge / Chrome の InPrivate（シークレット）ウィンドウ** で開き、配布された `student<番号>@...` アカウントでサインインしてください。

2. **（強く推奨）普段の Azure CLI サインイン状態（`~/.azure`）を一切書き換えたくない場合**:
   `copilot` を起動する**前**に、PowerShell で環境変数 `AZURE_CONFIG_DIR` をリポジトリ内の `.lab\azure`（Git 管理外）へ向けておくと、ハンズオン用の認証トークンが完全に分離され、既存の業務 Azure 環境に影響を与えません：
   ```powershell
   $env:AZURE_CONFIG_DIR = (Join-Path $PWD ".lab\azure")
   New-Item -ItemType Directory -Path $env:AZURE_CONFIG_DIR -Force | Out-Null
   az config set core.enable_broker_on_windows=false
   copilot
   ```
   （※新しいターミナルを開いた際も、同じ `$env:AZURE_CONFIG_DIR` を設定してから `copilot` を起動してください。）

##### ポイント ③：Lab 09・Lab 11（Rayfin アプリ開発・公開）の認証とローカルプレビュー
- ローカル PC では `rayfin login` も利用できます。ただし会社のアカウントと `student` アカウントが混在する PC では、Codespaces と同じ **教材同梱の認証ラッパー（`python3 ../../scripts/rayfin_az.py ...`）を使う方が確実** です。アカウント・テナント・Workspace ID の一致検査が自動で働き、キーチェーンにもトークンを残しません（Step 4-2 のパッチにより Windows でもそのまま動作します）。
- ローカル開発プレビュー時はポート `5173`（`http://localhost:5173`）が使用されます。Windows Defender ファイアウォールの確認ダイアログが表示された場合は、プライベートネットワーク（またはキャンセルしてもループバック `localhost` 接続は可）で進めてください。

---

## 4. トラブルシューティング逆引き表

| 症状・エラーメッセージ | 原因 | 解決方法（PowerShell コマンド） |
|---|---|---|
| `このシステムではスクリプトの実行が無効になっているため、ファイル ...\npm.ps1 を読み込むことができません` | Windows PowerShell 5.1 の `ExecutionPolicy` が `Restricted` になっている | `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser -Force` を実行 |
| `python3` を実行すると Microsoft Store が開く、または終了コード `9009` になる | Windows 11 のアプリ実行エイリアス（`WindowsApps\python3.exe`）が先に呼ばれている | [Step 4-1](#4-1-python3cmd-シムの作成microsoft-store-エイリアス競合の解消) の `python3.cmd` シムを作成し、新しいターミナルを開く（または Windows 設定「アプリ実行エイリアス」でオフにする） |
| `lab.py check` や `rayfin_az.py` 実行時に `FileNotFoundError: [WinError 2] 指定されたファイルが見つかりません` | `scripts/lab.py` の `subprocess.run(["az", ...])` が Windows の `az.cmd` を解決できていない | [Step 4-2](#4-2-scriptslabpyおよび-scriptsinstructorworkspacespyの-azcmd-解決パッチ適用) のパッチ、または `setup-fabric-lab-local.ps1` を実行 |
| `doctor.py` で `[WARN] sqlcmd`（導入したはずなのに未検出／バージョン不一致） | SQL Server / SSMS 同梱の旧 ODBC 版 `SQLCMD.EXE`（`C:\Program Files\Microsoft SQL Server\...`）が PATH で先行している | `Get-Command sqlcmd -All` で確認し、`C:\Program Files\SqlCmd`（またはポータブル版配置先）をユーザー `PATH` の先頭へ移動する（なお Lab 04 本編は T-SQL Notebook で進むため `WARN` のままでも支障なし） |
| `doctor.py` で `plugins` が `[FAIL] copilot plugin list を実行できません` | ① `copilot login` 未実施、または ② VS Code の `copilot-shim` が先に呼ばれている | ① `copilot login` を実行、② `Get-Command copilot` を確認し [Step 5](#step-5-検証済み-npm-グローバル-cli-3-種の固定バージョン導入) の手順で `%APPDATA%\npm` をユーザー `PATH` 先頭に設定 |
| `doctor.py` で `[WARN] plugin:fabric-skills-version` が出る | `microsoft/skills-for-fabric` をタグ指定なしで登録し、`v0.3.23` 以外が入っている | [Step 6-2](#6-2-microsoftskills-for-fabricv0323-固定版マーケットプレイスとプラグインの登録) の手順で `v0.3.23` ローカルディレクトリへ再登録 |
| `az login` で `User cancelled the Accounts Control Operation` が出る／会社のアカウントが勝手に選ばれる | Windows WAM（認証ブローカー）が既存のサインイン資格情報を使用している | `az config set core.enable_broker_on_windows=false` を実行したうえで、`az login --tenant <tenantId> --allow-no-subscriptions --use-device-code` を使い InPrivate ウィンドウで認証 |
| Lab 09 で `npx @microsoft/create-rayfin@2.0.1` 実行時に `EBADENGINE` または型実行エラー | Node.js のバージョンが 20 系以下または `22.18.0` 未満 | `node --version` を確認し、Node.js `22.22.0`（22.18 以上）へ更新して PATH 先頭に配置 |
| OneDrive 配下にリポジトリを置いたら `apps/taxi-insights` の `npm install` が遅い／ロックされる | 大量の `node_modules` 小ファイルを OneDrive が逐次同期しようとしている | `$HOME\workshops\fabric-handson-lab-v5` など **OneDrive 管理外のローカルフォルダー** へ移動して実施 |

---

## 5. 付録 A：macOS（Homebrew / zsh）向けセットアップ手順とワンライナー

macOS では Linux と同じく `python3` や `az` が実行ファイル／シェルスクリプトとしてそのまま `subprocess.run` から解決されるため、Step 4（シム・`lab.py` パッチ）は不要です。

### macOS 一括セットアップ（zsh 貼り付け用）

```zsh
# 1. Homebrew で基盤ツールを導入（Node 22 LTS, Python 3.12, Azure CLI, 任意で go-sqlcmd）
brew install node@22 python@3.12 azure-cli microsoft/mssql-release/mssql-tools18 || brew install node@22 python@3.12 azure-cli
brew install sqlcmd || true

# node@22 と python@3.12 を PATH 先頭へ追加（keg-only 対策）
export PATH="$(brew --prefix node@22)/bin:$(brew --prefix python@3.12)/libexec/bin:$PATH"
grep -Fq 'node@22/bin' ~/.zshrc 2>/dev/null || echo 'export PATH="$(brew --prefix node@22)/bin:$(brew --prefix python@3.12)/libexec/bin:$PATH"' >> ~/.zshrc

# 2. 教材リポジトリを取得
mkdir -p ~/workshops && cd ~/workshops
git clone https://github.com/TakumiN19/fabric-handson-lab-v5.git
cd fabric-handson-lab-v5

# 3. 固定バージョンの npm グローバル CLI 3 種を導入（権限エラーを避けるためユーザー prefix を推奨）
mkdir -p ~/.npm-global
npm config set prefix ~/.npm-global
export PATH="$HOME/.npm-global/bin:$PATH"
grep -Fq '.npm-global/bin' ~/.zshrc 2>/dev/null || echo 'export PATH="$HOME/.npm-global/bin:$PATH"' >> ~/.zshrc

npm install --global --no-audit --no-fund \
  "@github/copilot@1.0.114-0" \
  "@microsoft/rayfin-cli@2.0.1" \
  "@microsoft/powerbi-report-authoring-cli@0.5.0"

# 4. Copilot CLI にサインイン（本人操作）
copilot login

# 5. skills-for-fabric (v0.3.23 SHA 照合付き) と rayfin プラグインを登録
MARKET_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/fabric-handson-lab/skills-for-fabric-v0.3.23"
mkdir -p "$(dirname "$MARKET_DIR")"
if [[ ! -d "$MARKET_DIR/.git" ]]; then
  git -c advice.detachedHead=false clone --quiet --depth 1 --branch v0.3.23 \
    https://github.com/microsoft/skills-for-fabric.git "$MARKET_DIR"
fi
[[ "$(git -C "$MARKET_DIR" rev-parse HEAD)" == "540c3c58abc804c2715c6632026784f04b342388" ]] || { echo "SHA mismatch"; exit 1; }

copilot plugin marketplace add "$MARKET_DIR"
copilot plugin install fabric-skills@fabric-collection
copilot plugin install powerbi-authoring@fabric-collection
copilot plugin marketplace add microsoft/rayfin
copilot plugin install rayfin@rayfin-skills

# 6. 環境診断
python3 scripts/doctor.py
```

---

## 6. 付録 B：ワークショップ終了後のクリーンアップ手順

ハンズオン終了後、ローカル PC に追加した設定や一時ファイルを元の状態に戻したい場合は、必要な項目だけを選んで実行してください。

```powershell
# 1. リポジトリ内のスクリプト（lab.py 等）へ適用したパッチを元に戻す場合
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-fabric-lab-local.ps1 -RestoreOriginalScripts

# 2. ハンズオンで追加した Copilot プラグイン・マーケットプレイスを外す場合
copilot plugin uninstall rayfin@rayfin-skills
copilot plugin uninstall powerbi-authoring@fabric-collection
copilot plugin uninstall fabric-skills@fabric-collection
copilot plugin marketplace remove rayfin-skills --force
copilot plugin marketplace remove fabric-collection --force

# 3. ユーザー領域の作成ファイル（python3.cmd シム・固定マーケットプレイス・ポータブルツール）を削除する場合
$LabRoot = "$env:LOCALAPPDATA\fabric-handson-lab"
$CleanUserPath = ([Environment]::GetEnvironmentVariable("Path", "User") -split ";" |
    Where-Object { $_ -and ($_ -notlike "$LabRoot*") }) -join ";"
[Environment]::SetEnvironmentVariable("Path", $CleanUserPath, "User")
if (Test-Path $LabRoot) {
    Remove-Item -Path $LabRoot -Recurse -Force
}

# 4.（任意）Azure CLI の WAM ブローカー設定を既定（有効）に戻す場合
az config set core.enable_broker_on_windows=true
```
