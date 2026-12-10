---
name: powerbi-digicho-dashboard-authoring
description: >
  デジタル庁「ダッシュボードデザインの実践ガイドブック」公式 Power BI テーマ（Blue / LightBlue / Cyan /
  Green / Orange / Red / SolidGray の 7 パレット）を Microsoft Fabric の Power BI レポート（PBIR）に
  適用する拡張カスタムスキル。powerbi-authoring プラグインの powerbi-report-cli スキルの上に、
  組織標準のデザインシステム（左縦並びスライサー rail、青ヒーロー KPI、角丸グレーカード #F8F8FB、
  1280×720 グリッド、PBIR 検証クリーンアップ、pivotTable ベースの KPI 回避策）を重ねる。
  Triggers: "デジタル庁", "デジ庁", "ダッシュボードデザイン実践ガイドブック", "digicho",
  "digital agency dashboard", "Blue パレット", "Green パレット", "Lab 10".
---

# Power BI デジタル庁ダッシュボードデザイン — カスタム拡張スキル

このスキルは、`powerbi-authoring` プラグインの **`powerbi-report-cli`** スキル（PBIR の構造編集・`powerbi-report-author validate`・Fabric への公開）を土台として、**[デジタル庁 ダッシュボードデザインの実践ガイドブック](https://www.digital.go.jp/resources/dashboard-guidebook)** の公式デザインテンプレートを重ねる **組織標準カスタムスキル** です。

PBIR のファイル操作・CLI 検証そのものは `powerbi-report-cli` のルールに従い、このスキルは **公式テーマ登録・配色・1280×720 レイアウト規格・Fabric 特有の描画回避策** を定義します。詳細な仕様は [references/digicho-design-system.md](references/digicho-design-system.md) を参照してください。

---

## 1. 厳守ルール（MUST / PREFER / AVOID）

### MUST

- **公式テーマ JSON を取得してカスタムテーマとして登録する**:
  [`digital-go-jp/policy-dashboard-assets`](https://github.com/digital-go-jp/policy-dashboard-assets)（`powerbi-templates/powerbi-theme-json/CustomTheme<Palette>Default_2026.json`、PDL-1.0）を取得し、`StaticResources/RegisteredResources/` に登録します。手動で配色だけ似せた JSON を自作しないでください（公式テーマは全ビジュアルに角丸グレー背景 `#F8F8FB`・角丸半径 12・左寄せ太字タイトルを自動適用します）。
- **検証前に非互換プロパティを JSON パースで除去する**:
  公式テーマ JSON には Power BI サービスでは無視されるものの `powerbi-report-author validate` でエラーになるキー（`barWidth` スカラー、`columnChart` の `lineStyles`、`labels.maximumOffset` など）が含まれます。[references/digicho-design-system.md](references/digicho-design-system.md#3-テーマ検証クリーンアップ) の一覧に従って除去し、`validate` エラー 0 件を確認してから公開してください。
- **セマンティックモデル接続を維持する**:
  既存レポートを更新する際は `definition.pbir`（`sm_taxi` への `byConnection`）を壊さないでください。退避版（例: `rpt_taxi_analysis_v1`）の保存を求められた場合は、更新前に別名アイテムとして作成してから本番レポートを更新します。
- **テレメトリヘッダー**:
  `api.fabric.microsoft.com` への呼び出しには `x-ms-fabric-skill: powerbi-report-cli` ヘッダーを付与し、`.github/student.local.md` のワークスペースに対してのみ操作します。

### PREFER

- **1280×720 グリッド + 左縦並びスライサー rail（幅約 224px）**:
  左カラムに「レポートタイトル → 青ヒーロー KPI（`#0017C1` 背景・白文字） → ドロップダウンスライサー 3 個 → 出典・期間フッター」を縦に揃え、右メイン領域に KPI 行とチャート 2 段を 16px ガターで配置します。
- **KPI タイルは `pivotTable`（行・列なし、値に 1 メジャー）で構成する**:
  Fabric 環境（Direct Lake / DirectQuery）で `cardVisual` が空白の箱になったり PDF エクスポートが 0% で停止する事象を防ぐため、KPI タイルは `pivotTable` で作成し、ビジュアルタイトル（VCO `title.text`）で日本語ラベルを表示します。

### AVOID

- チャートごとに手動で系列色をハードコードすること（テーマの `dataColors` に任せ、赤 `#FE3939` はマイナス・注意喚起専用にします）。
- 既存のメジャー定義やデータの意味を変更すること（デザイン変更の前後で KPI 数値が完全に一致することを確認します）。

---

## 2. 標準レイアウト構成（1280×720）

```text
┌──────────────┬───────────────────────────────────────────────────┐
│ タイトル      │  [KPI 売上合計]   [KPI 平均運賃]   [KPI 平均距離]  │  <- pivotTable KPI タイル
│ ヒーロー KPI  │ ┌──────────────┬───────────────┬────────────────┐ │
│  (#0017C1)   │ │ ドーナツ      │ エリア(日次推移)│ 縦棒(時間帯別)  │ │  <- donut / area / column
│ スライサー 1  │ ├──────────────┴───────┬───────┴────────────────┤ │
│ スライサー 2  │ │ 100% 積み上げ横棒     │ サマリー表(データバー)  │ │  <- 100% bar / pivotTable
│ スライサー 3  │ └──────────────────────┴────────────────────────┘ │
│ 出典フッター  │                                                   │
└──────────────┴───────────────────────────────────────────────────┘
  左 rail (x=16, w=224)                    メイン領域 (x=256..1264)
```

---

## 3. 実行ワークフロー

1. `python3 scripts/lab.py check` で接続先ワークスペースを確認し、対象レポート（`rpt_taxi_analysis`）の定義を `POST /v1/workspaces/{ws}/items/{id}/getDefinition`（または `/reports/{id}/getDefinition`）で取得して展開します。
2. 公式リポジトリから指定パレット（既定は `Blue`）のテーマ JSON をダウンロードし、[references/digicho-design-system.md](references/digicho-design-system.md#3-テーマ検証クリーンアップ) に従って不要キーを除去して `StaticResources/RegisteredResources/` と `report.json` に登録します。
3. 1280×720 ページ上に左スライサー rail + 青ヒーロー KPI + KPI 3 枚 + チャート 5 個を配置し、各ビジュアルに日本語タイトルと `padding` を設定します。
4. `powerbi-report-author validate` を実行し、**errors: 0** であることを確認します。
5. `updateDefinition`（LRO 完了待ち）でワークスペースへ反映し、`getDefinition` 読み戻しおよび DAX 期待値（総トリップ数 `37,948`、売上合計 `$687,602.60`、平均運賃 `$11.92`、平均距離 `3.49`、Manhattan → Brooklyn `2,340` 件）との一致を確認してリンクを案内します。
