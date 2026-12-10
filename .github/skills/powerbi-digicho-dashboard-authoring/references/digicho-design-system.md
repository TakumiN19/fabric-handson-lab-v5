# デジタル庁ダッシュボードデザインシステム — PBIR 実装リファレンス

出典: [`digital-go-jp/policy-dashboard-assets`](https://github.com/digital-go-jp/policy-dashboard-assets)（`powerbi-templates/powerbi-theme-json/`、ライセンス PDL-1.0）および [デジタル庁 ダッシュボードデザインの実践ガイドブック](https://www.digital.go.jp/resources/dashboard-guidebook)。

---

## 1. 公式 7 カラーパレット

各パレットは `CustomTheme<Palette>Default_2026.json` として公開されています。

| パレット | ファイル名 | 主な用途 |
|---|---|---|
| Blue（既定） | `CustomThemeBlueDefault_2026.json` | 標準の政策・業務ダッシュボード（デジタル庁ブルー `#0017C1` 基調） |
| Light Blue | `CustomThemeLightBlueDefault_2026.json` | 落ち着いた補助トーン |
| Cyan | `CustomThemeCyanDefault_2026.json` | 爽やかな寒色アクセント |
| Green | `CustomThemeGreenDefault_2026.json` | 環境・達成・ポジティブ指標 |
| Orange | `CustomThemeOrangeDefault_2026.json` | 暖色アクセント |
| Red | `CustomThemeRedDefault_2026.json` | 注意喚起・重点監視テーマ |
| Solid Gray | `CustomThemeSolidGrayDefault_2026.json` | 無彩色・印刷向け |

Blue パレットの `dataColors`:

```text
#0017C1  プライマリネイビー（ヒーロー KPI・単一系列棒グラフ）
#3460FB  ブルー（第 2 系列・データバー正値）
#7096F8  ライトブルー
#C5D7FB  ペールブルー
#E8F1FE  極薄ブルー
#FE3939  レッド（減少・ネガティブ表現専用）
#FFBBBB  ピンク（減少・補助）
#F8F8FB  カード背景グレー
```

公式テーマの `visualStyles."*"."*"` により、すべてのビジュアルに **背景 `#F8F8FB`・角丸 `12px`・パディング `12px`・左寄せ太字タイトル** が自動適用されます。

---

## 2. PBIR へのカスタムテーマ登録手順

1. テーマファイルを `definition/StaticResources/RegisteredResources/<ThemeFileName>.json`（PBIR フォルダ構成に合わせる）に保存します。
2. テーマ JSON 内のトップレベル `"name"` をファイル名（`<ThemeFileName>.json`）と一致させます。
3. `report.json` の `themeCollection.customTheme` と `resourcePackages` に登録します（既存の `baseTheme` は維持します）。

```json
{
  "themeCollection": {
    "baseTheme": {
      "name": "CY24SU10",
      "reportVersionAtImport": { "visual": "1.8.95", "report": "2.0.95", "page": "1.3.95" },
      "type": "SharedResources"
    },
    "customTheme": {
      "name": "DigitalAgencyBlue.json",
      "reportVersionAtImport": { "visual": "2.9.0", "report": "3.3.0", "page": "2.1.0" },
      "type": "RegisteredResources"
    }
  },
  "resourcePackages": [
    {
      "name": "RegisteredResources",
      "type": "RegisteredResources",
      "items": [
        {
          "name": "DigitalAgencyBlue.json",
          "path": "DigitalAgencyBlue.json",
          "type": "CustomTheme"
        }
      ]
    }
  ]
}
```

パレットを切り替える場合（例: Blue → Green）は、新しい公式テーマ JSON を同じくクリーンアップして登録し、`report.json` の参照ファイル名を更新するだけで全ビジュアルの配色が切り替わります。

---

## 3. テーマ検証クリーンアップ

公式テーマ JSON をそのまま登録すると、`powerbi-report-author validate` でスキーマ厳密検査エラーが出る場合があります。Python または Node.js で JSON をパースし、以下の非互換キーを除去してから保存してください。

| 検証エラー種別 | 除去対象 |
|---|---|
| `PBIR_THEME_VISUAL_CARD_NOT_ARRAY` | `visualStyles.columnChart."*".barWidth`、`visualStyles.clusteredColumnChart."*".barWidth`（スカラー値） |
| `PBIR_FORMATTING_OBJECT_UNKNOWN` | `visualStyles.columnChart."*".lineStyles`、`visualStyles.clusteredColumnChart."*".lineStyles` |
| `PBIR_THEME_VISUAL_PROP_UNKNOWN` | 各配列要素内の `legend.defaultToCircle`、`valueAxis.gridLineShow`、`general.responsive`、`labels.maximumOffset`、`labels.minimumOffset`、`dataPoint.lineTransparency`、`y2Axis.fontFamily`、`tableEx` の `columnHeaders.titleAlignment` / `values.bandedRowHeaders`、`advancedSlicerVisual` の `outline.width` |

クリーンアップ用の Python スニペット例:

```python
DROP_WHOLE_CARDS = {
    "columnChart": {"barWidth", "lineStyles"},
    "clusteredColumnChart": {"barWidth", "lineStyles"},
}
DROP_PROPS = {
    "legend": {"defaultToCircle"},
    "valueAxis": {"gridLineShow"},
    "general": {"responsive"},
    "labels": {"maximumOffset", "minimumOffset"},
    "dataPoint": {"lineTransparency"},
    "y2Axis": {"fontFamily"},
    "columnHeaders": {"titleAlignment"},
    "values": {"bandedRowHeaders"},
    "outline": {"width"},
}

def clean_digicho_theme(theme: dict, target_name: str) -> dict:
    theme["name"] = target_name
    vs = theme.get("visualStyles", {})
    for vtype, styles in list(vs.items()):
        if not isinstance(styles, dict):
            continue
        for style_id, cards in list(styles.items()):
            if not isinstance(cards, dict):
                continue
            for bad_card in DROP_WHOLE_CARDS.get(vtype, set()):
                cards.pop(bad_card, None)
            for card_name, arr in list(cards.items()):
                if not isinstance(arr, list):
                    cards.pop(card_name, None)
                    continue
                bad_props = DROP_PROPS.get(card_name, set())
                for item in arr:
                    if isinstance(item, dict):
                        for prop in bad_props:
                            item.pop(prop, None)
    return theme
```

`PBIR_THEME_SCHEMA_UNREACHABLE`（警告のみ）はエラーではないためそのままで問題ありません。

---

## 4. ビジュアル別の実装レシピ（`sm_taxi` 対応）

| 領域 | 種類 | バインド項目（`sm_taxi`） | ポイント |
|---|---|---|---|
| 左 rail 上部 | `textbox` | — | 「NYC グリーンタクシー乗車分析（2026年4月）」太字 |
| 左 rail ヒーロー KPI | `pivotTable` | `Values`: `fact_trips[Trips]` | 背景・枠線 `#0017C1`、タイトル・値とも `#FFFFFF`、ヘッダー色を `#0017C1` にして英語メジャー名を隠す |
| 左 rail スライサー ×3 | `slicer` | `dim_pickup_zone[pickup_borough]` / `dim_pickup_zone[pickup_service_zone]` / `dim_vendor[vendor_name]` | `objects.data.mode = 'Dropdown'`、VCO `title.text` に日本語名、必ず `padding` を明示 |
| 上段 KPI ×3 | `pivotTable` | `fact_trips[Total Amount]` / `[Avg Fare]` / `[Avg Trip Distance]` | カード背景 `#F8F8FB`、値フォント 28〜30pt 太字 `#1A1A1A`、`stylePreset: 'None'` |
| 中段左 | `donutChart` | `Category`: `dim_pickup_zone[pickup_borough]`, `Y`: `[Trips]` | 乗車区別の構成比 |
| 中段中央 | `areaChart` | `Category`: `fact_trips[pickup_date]`, `Y`: `[Total Amount]` | 日別の売上合計推移 |
| 中段右 | `columnChart` | `Category`: `fact_trips[pickup_hour]`, `Y`: `[Trips]` | 時間帯別の乗車件数分布 |
| 下段左 | `hundredPercentStackedBarChart` | `Category`: `dim_pickup_zone[pickup_borough]`, `Series`: `dim_pickup_zone[pickup_service_zone]`, `Y`: `[Trips]` | 乗車区 × サービスゾーンの 100% 構成比 |
| 下段右 | `pivotTable` | `Rows`: `dim_pickup_zone[pickup_borough]`, `Values`: `[Trips]`, `[Total Amount]`, `[Avg Fare]` | `[Trips]` または `[Total Amount]` に `columnFormatting.dataBars`（正値 `#3460FB`）を設定 |

---

## 5. なぜ `cardVisual` ではなく `pivotTable` を使うのか

Fabric サービス上のセマンティックモデル接続レポートでは、`cardVisual` が空白の枠だけ表示されたり、Power BI REST API の `ExportTo`（PDF レンダリング検証）が `0%` のまま停止する既知事象があります。
行・列を持たない `pivotTable` にメジャーを 1 つだけ配置し、`columnHeaders` / `rowHeaders` の文字色・背景色をカード背景色（`#0017C1` または `#F8F8FB`）に揃えて VCO `title.text` に日本語見出しを出すことで、見た目と描画安定性の両方を満たせます。
