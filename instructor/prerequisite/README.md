# ローカル PC 環境構築ガイド・自動化スクリプト（Codespaces / Docker 不要）

GitHub Codespaces やローカル Docker（Dev Container）を利用できない環境向けに、検証済みツール・固定バージョン CLI・Copilot プラグイン・Windows 互換設定をセットアップするための資料一式です。

## 同梱ファイル一覧

| ファイル / フォルダー | 内容 |
|---|---|
| [`fabric-handson-lab-v5-local-setup-guide.md`](fabric-handson-lab-v5-local-setup-guide.md) | Step-by-Step 完全セットアップ手順書（コピペ用 PowerShell ワンライナー集、管理者権限あり／なし両対応、認証・WAM 対策、トラブルシュート、macOS 付録、片付け手順） |
| [`setup-fabric-lab-local.ps1`](setup-fabric-lab-local.ps1) | Windows PowerShell 5.1 / PowerShell 7 両対応の冪等セットアップスクリプト（UTF-8 BOM 付き。`-DryRun`、`-Scope User`、`-IncludeSqlcmd`、`-PluginsOnly`、`-RestoreOriginalScripts` 対応） |
| [`figures/`](figures/) | 手順書内で参照している 16:9 補足説明図（SVG・PNG・`manifest.json`・フォント／アイコンライセンス） |

## クイックスタート（Windows PowerShell）

```powershell
# 1. 事前確認（変更なし）
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-fabric-lab-local.ps1 -DryRun

# 2. 実行（管理者権限がない貸与 PC の場合は -Scope User を追加）
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-fabric-lab-local.ps1 -IncludeSqlcmd -DisableAzureWamBroker

# 3. GitHub Copilot CLI サインイン後、プラグイン登録と環境診断を実行
copilot login
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-fabric-lab-local.ps1 -PluginsOnly
```

詳細な手順やスクリプトを使わないワンライナー実行手順は [`fabric-handson-lab-v5-local-setup-guide.md`](fabric-handson-lab-v5-local-setup-guide.md) を参照してください。
