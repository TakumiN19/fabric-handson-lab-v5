# Microsoft Fabric × GitHub Copilot CLI ハンズオン Lab V5

GitHub Copilot CLI に日本語で指示し、Microsoft Fabric のデータ基盤から Ontology（V2）、Data Agent、
Fabric App（Rayfin）、さらに組織標準カスタムスキルによるレポート刷新・アプリライクな UX 開発までを構築するハンズオンです。

主な特徴は次のとおりです。

| 変更点 | 内容 |
|---|---|
| 講師準備を独立 | [`instructor/`](instructor/00-overview.md) に準備・リハーサル・当日運用・片付けを手順化 |
| 入力先を明示 | 各手順に「🤖 Copilot に入力」「⌨️ ターミナル」「🌐 ブラウザ」のどれか 1 つだけを表示 |
| Notebook も Copilot が書く | 加工・Warehouse 作成・Agent 作成の Notebook は、仕様書から GitHub Copilot がコードを生成し、Fabric の Notebook アイテムとして配置・実行（答え合わせは教材提供の検証 Notebook） |
| Ontology V2 を専用分離 | `fabric-skills` の旧体験 V1 定義と分離し、[`.github/skills/ontology-v2/`](.github/skills/ontology-v2/SKILL.md) と `lab.py` で新しい体験（V2 / TMDL）の作成・読み戻し・`ask_ontology` 照会を実行 |
| Data Agent を比較 | 同じ指示で接続先だけ異なる 2 つの Agent を作成し、同じ質問で比較 |
| Rayfin の認証を修正 | Codespaces でも止まらない認証ラッパーと、プロキシ不要の Data Agent チャット |
| カスタムスキル拡張とアプリ UX | デジタル庁デザインをカスタムスキルとして重ねる Lab 10 と、デザインシステムでアプリライクに磨き込む Lab 11 を収録 |
| Foundry へ拡張できる構成 | Lab 12（拡張予定）として、`onto_taxi` と Data Agent を Microsoft Foundry から再利用する経路を[全体像](#-全体像)に明示（現在は任意 B で先行体験） |
| 期待値を一本化 | [`tests/expected/expected.json`](tests/expected/expected.json) に全 Lab の検証値を集約 |

## 🧭 全体像

![Fabric ハンズオン Lab V5 全体アーキテクチャ（Lab 00〜11 と Lab 12 Microsoft Foundry 拡張）](labs/images/v5-overall-architecture.svg)

GitHub Codespaces 上の GitHub Copilot CLI が、仕様書・公式プラグイン・プロジェクト スキル・補助コマンドで各自のワークスペースを操作します。
データは **01 ソース → 02 メダリオン（Lakehouse → Warehouse）→ 03 Fabric IQ（`sm_taxi` と `onto_taxi` の 2 つの意味づけ）
→ 04 Data Agent → 05 レポート・Fabric App** の順に流れます。右列の **Lab 12（拡張予定）** では、同じ意味づけを作り直さずに
Microsoft Foundry から再利用します（図の生成元: [`scripts/dev/build_architecture_svg.py`](scripts/dev/build_architecture_svg.py)）。

```text
Lab 00 準備 → 01 サインイン → 02 Notebook で加工 → 03 ショートカット → 04 Warehouse
      → 05 セマンティックモデル → 06 Power BI → 07 Ontology (V2) → 08 Data Agent 比較 → 09 Fabric App
      → 10 デジタル庁レポート（カスタムスキル拡張） → 11 アプリライクな UX 開発（Rayfin）
      → 12 Microsoft Foundry 連携（拡張予定。現在は任意 B で先行体験）
```

### Lab 12 への発展パス（Microsoft Foundry）

Lab 12 では、Fabric で定義した業務の意味（`onto_taxi` と Data Agent）を Microsoft Foundry の Agent から再利用し、
外部 AI アプリやマルチエージェントへ広げます。現在は [任意 B](labs/optional-b-foundry-ontology.md) で先行して体験できます。

| 接続経路 | Fabric 側の接続先 | 使いどころ |
|---|---|---|
| ① Foundry IQ ナレッジベース | `onto_taxi`（Fabric IQ を知識源に） | ゼロコピーで再利用する推奨経路 |
| ② Ontology MCP サーバー | `onto_taxi` のエンドポイント | Agent のツールとして直接照会 |
| ③ Data Agent MCP | 公開済みの `taxi_ontology_agent`（`taxi_metrics_agent` も可） | 既存の Agent をそのまま呼ぶ（参考） |

いずれも Azure サブスクリプション、Foundry プロジェクト、同じテナントのアカウントが必要で、追加費用が発生します。

| # | ラボ | Fabric に残る成果物 | 目安 |
|---|---|---|---|
| — | [講師の事前準備](instructor/00-overview.md) | 容量・権限・共有接続・リハーサル結果 | 開催前 |
| 00 | [環境の準備と参加者登録](labs/00-setup.md) | （ローカル設定） | 15 分 |
| 01 | [サインインと接続確認](labs/01-sign-in.md) | — | 15 分 |
| 02 | [Notebook で取り込み・加工・検証](labs/02-notebook-ingest-transform.md) | Lakehouse、Copilot が生成した Notebook、検証 Notebook、Delta 表 | 40 分 |
| 03 | [ショートカットとマスター整備](labs/03-shortcut-dimensions.md) | Shortcut、Copilot が生成した Notebook、検証 Notebook、マスター 5 表 | 20 分 |
| 04 | [Warehouse（T-SQL Notebook）](labs/04-warehouse-tsql-notebook.md) | Warehouse、T-SQL Notebook、検証 Notebook | 25 分 |
| 05 | [セマンティックモデル](labs/05-semantic-model.md) | Direct Lake モデル `sm_taxi` | 20 分 |
| 06 | [Power BI レポート](labs/06-powerbi-report.md) | レポート `rpt_taxi_analysis` | 20 分 |
| 07 | [Ontology（V2）](labs/07-ontology.md) | Ontology `onto_taxi`、準備 Notebook | 25 分 |
| 08 | [Data Agent の比較](labs/08-data-agents.md) | Data Agent 2 つ、作成 Notebook | 30 分 |
| 09 | [Fabric App（Rayfin）](labs/09-rayfin-app.md) | Fabric App `taxi-insights` | 35 分 |
| 10 | [カスタムスキル拡張: デジタル庁デザインでレポートを作り直す](labs/10-digicho-dashboard-skill.md) | デジタル庁スタイルの `rpt_taxi_analysis`（退避版 `rpt_taxi_analysis_v1`） | 20 分 |
| 11 | [アプリライクな UX 開発: Fabric App をデザインシステムで磨く](labs/11-rayfin-app-ux.md) | Midnight Dispatch 適用・クロスフィルタ＆書き込み連携版の `taxi-insights` | 35 分 |
| 12（拡張予定）/ 任意 B | [Microsoft Foundry から Ontology を再利用](labs/optional-b-foundry-ontology.md) | Foundry Agent（別ワークショップ） | 30〜60 分 |
| 📖 | [用語集](labs/glossary.md) | — | — |

所要時間は暫定です（Lab 00〜09 で約 4 時間、Lab 10〜11 を含め約 5 時間）。リハーサル結果で更新してください。

## 🚀 はじめかた（受講者）

1. 講師から student 番号とパスワードを受け取ります。
2. 下のボタンから Codespace を作成し、セットアップ完了まで待ちます（推奨）。

   [![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/TakumiN19/fabric-handson-lab-v5?quickstart=1)

3. [Lab 00](labs/00-setup.md) から順に進めます。

ローカル PC で進める場合は [reference/local-setup.md](reference/local-setup.md) を参照してください。

## 📖 手順書の読み方

各ステップは、入力先を 1 つに限定して記載しています。

| 表示 | 入力先 | 例 |
|---|---|---|
| 🤖 **Copilot に入力** | 起動済みの Copilot CLI のプロンプト | 日本語の作業指示 |
| ⌨️ **ターミナル** | VS Code のターミナル（Copilot を起動する前） | `copilot` の起動、初回ログイン |
| 🌐 **ブラウザ** | ブラウザ | サインイン、コード入力、作成物の確認 |
| 🙋 **あなたの操作** | 本人しかできない操作 | パスワード・MFA、アカウント選択、承認 |

本文のプロンプトはそのまま貼り付けて使えます。student 番号の入力は Lab 00 の 1 回だけです。
Copilot が裏側で実行するコマンドは [reference/manual-commands.md](reference/manual-commands.md) にまとめています。

## 🧰 必要なもの

| 必要なもの | 用意する人 | 備考 |
|---|---|---|
| GitHub アカウントと Copilot ライセンス | 受講者（または講師が付与） | 組織で Copilot CLI が許可されていること |
| 配布された Fabric アカウント | 講師 | 有料 Fabric 容量上の個人ワークスペース |
| ブラウザ（Edge / Chrome） | 受講者 | Codespaces 利用時もサインインに使用 |
| Power BI Pro / PPU 相当 | 講師または受講者のトライアル | Lab 05・06 |

Codespace では次のツールが検証済みバージョンで自動導入されます（[`config/versions.env`](config/versions.env)）。

| ツール | バージョン |
|---|---|
| Python / Node.js / npm | 3.12.11 / 22.22.0 / 10.9.4 |
| Azure CLI | 2.89.1 |
| GitHub Copilot CLI | 1.0.114 |
| Rayfin CLI | 2.0.1 |
| Power BI レポート作成 CLI | 0.5.0 |
| go-sqlcmd | 1.10.0 |
| Copilot プラグイン | `fabric-skills` / `powerbi-authoring` v0.3.23、`rayfin` |

## 🧑‍🏫 講師の方へ

開催前に [instructor/00-overview.md](instructor/00-overview.md) の手順と **技術 Gate** を完了してください。
テナント設定・容量・共有接続・権限は自動では作成されません。

## 🗂️ リポジトリ構成

| パス | 内容 |
|---|---|
| `labs/` | 受講者向け手順書（Lab 00〜11、任意 B ＝ Lab 12 の先行版、用語集） |
| `labs/images/` | 手順書と README の画像（全体アーキテクチャ図 `v5-overall-architecture.svg` を含む） |
| `.github/skills/` | プロジェクト専用のカスタムスキル（`ontology-v2`、`powerbi-digicho-dashboard-authoring`） |
| `instructor/` | 講師向けの準備・運用手順 |
| `reference/` | 手動コマンド、ローカル環境、認証トラブルシュート |
| `notebooks/specs/` | Copilot が Notebook を生成するための仕様書（受講者は `work/notebooks/` に生成。Git 対象外） |
| `notebooks/` | 教材提供の検証 Notebook（読み取り専用の採点役） |
| `reference/notebooks/` | 生成対象 Notebook の模範解答（`--reference` で配置。いずれも `scripts/dev/build_notebooks.py` から生成） |
| `scripts/lab.py` | Copilot が使う Fabric 操作コマンド（確認・配置・実行・検証） |
| `scripts/rayfin_az.py` | Codespaces でも使える Rayfin の認証ラッパー |
| `scripts/dev/build_architecture_svg.py` | README の全体アーキテクチャ図を再生成（文字はアウトライン化、配置の重なりを自動チェック。`--check` で差分確認） |
| `scripts/doctor.py` | 読み取り専用の環境診断 |
| `config/` | 開催設定（秘密情報なし）、Agent 定義、検証済みバージョン |
| `samples/rayfin/` | Data Agent を呼ぶ Rayfin Function の参照実装 |
| `tests/` | 期待値とリポジトリ検証 |

## ✅ リポジトリの検証

```bash
python3 tests/validate_repo.py
```

Notebook の構造、生成物の一致、TMDL の生成、期待値とサンプルデータの一致、Markdown のリンクを検証します。
GitHub Actions でも同じ検証を実行します。
