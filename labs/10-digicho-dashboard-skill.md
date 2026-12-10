# Lab 10 — カスタムスキル拡張: デジタル庁デザインでレポートを作り直す

所要時間: 約 20 分　／　前提: [Lab 06](06-powerbi-report.md) 完了（`rpt_taxi_analysis` が自分のワークスペースに公開済み）

> 🎫 **ライセンス注意**: Power BI レポートの編集・公開には **Pro / PPU 相当**が必要です（[サインイン手順](fabric-portal-login.md) を参照）。

このラボでは、**[デジタル庁 ダッシュボードデザインの実践ガイドブック](https://www.digital.go.jp/resources/dashboard-guidebook)** の公式テンプレートを **プロジェクトのカスタムスキル** として読み込み、Lab 06 で作った `rpt_taxi_analysis` を **数値の正しさを保ったまま** 組織標準デザインに作り直します。

---

## 🧩 学びのポイント: 標準の Fabric Skills に「自社・組織の型」を重ねる

Lab 06 では Microsoft 公式プラグイン（`powerbi-authoring` の `powerbi-report-cli`）を使って PBIR レポートを作成しました。
実務では、そこに **自社のブランドカラー・レイアウト規約・現場環境固有の回避策** を重ねたい場面がよくあります。

Copilot CLI は `.github/skills/<スキル名>/SKILL.md` に置かれた **プロジェクトカスタムスキル** を自動で認識します。

```text
[標準プラグイン] powerbi-authoring / powerbi-report-cli
   └─ PBIR のファイル構造・powerbi-report-author validate・Fabric への公開手順を担当
        ▲
        │ 重ね合わせる（拡張）
[カスタムスキル] .github/skills/powerbi-digicho-dashboard-authoring/
   └─ デジタル庁の公式 7 パレット・左スライサー rail・1280×720 規格・PBIR 検証クリーンアップ・KPI 回避策を担当
```

汎用プラグインを書き換えずに `.github/skills/` に組織標準を置くだけで、チーム全員が同じ品質・デザイン規約でプロンプト駆動開発を行えます。

---

## 📊 このラボで作るデザイン構成（Blue パレット）

| 領域 | ビジュアル | バインドする `sm_taxi` の項目 |
|---|---|---|
| 左サイド rail（縦並び） | タイトル / 青ヒーロー KPI / スライサー ×3 / 出典フッター | 総トリップ数 `[Trips]`（`#0017C1` 背景で強調）、乗車区 `pickup_borough`・サービスゾーン `pickup_service_zone`・ベンダー `vendor_name` |
| 上段 | KPI タイル ×3 | 売上合計 `[Total Amount]`・平均運賃 `[Avg Fare]`・平均距離 `[Avg Trip Distance]` |
| 中段 | ドーナツ / エリア / 縦棒 | 乗車区別の構成比・日別売上の推移（`pickup_date`）・時間帯別トリップ数（`pickup_hour`） |
| 下段 | 100% 積み上げ横棒 / サマリー表 | 乗車区 × サービスゾーン構成比・乗車区別サマリー（データバー付き） |

> 🎨 角丸グレーカード（`#F8F8FB`・角丸半径 12）・左寄せ太字タイトル・青系グラデーションは **デジタル庁の公式テーマ JSON** が自動適用します。7 つの公式パレット（Blue / LightBlue / Cyan / Green / Orange / Red / SolidGray）から選択できます。

---

## 10-1. カスタムスキルの認識を確認する

🤖 **Copilot に入力**

```text
このリポジトリの .github/skills にあるカスタムスキルを確認して、
powerbi-digicho-dashboard-authoring が標準の powerbi-report-cli に何を拡張しているか簡潔に説明して。
```

🤖 **Copilot の動き**

- [`.github/skills/powerbi-digicho-dashboard-authoring/SKILL.md`](../.github/skills/powerbi-digicho-dashboard-authoring/SKILL.md) と [`references/digicho-design-system.md`](../.github/skills/powerbi-digicho-dashboard-authoring/references/digicho-design-system.md) を読み、公式テーマ取得・PBIR 検証用クリーンアップ・左スライサー rail レイアウト・`pivotTable` KPI 回避策の役割を要約します。

---

## 10-2. デジタル庁スタイル（Blue）にレポートを作り直す

🤖 **Copilot に入力**

```text
自分のワークスペースの rpt_taxi_analysis を、powerbi-digicho-dashboard-authoring スキルに従って
デジタル庁のダッシュボードデザインテンプレート（Blue パレット）風に作り直して。
変更前のレポートは rpt_taxi_analysis_v1 として残して。
- 左サイドにタイトル、総トリップ数の青ヒーロー KPI、スライサー 3 つ（乗車区・サービスゾーン・ベンダー）を縦に並べる
- 上段に売上合計・平均運賃・平均距離の KPI タイル（空白カード回避のため pivotTable 方式）
- 中段に乗車区別ドーナツ、日別売上合計のエリアチャート、時間帯別トリップ数の縦棒
- 下段に乗車区×サービスゾーンの 100% 積み上げ横棒と、データバー付きの乗車区別サマリー表
検証エラーが 0 件であることを確認してから公開して、KPI の数値が変わっていないか確認して。
```

🤖 **Copilot の動き**

1. `getDefinition` で現行の `rpt_taxi_analysis` の定義（PBIR）を取得し、退避用に `rpt_taxi_analysis_v1` を作成します。
2. 公式リポジトリ [`digital-go-jp/policy-dashboard-assets`](https://github.com/digital-go-jp/policy-dashboard-assets) から `CustomThemeBlueDefault_2026.json` を取得し、PBIR 検証で非互換となるプロパティ（`barWidth` スカラー・`lineStyles` 等）をクリーンアップして `RegisteredResources` に登録します。
3. **1280×720** キャンバス上に左スライサー rail + 青ヒーロー KPI + KPI ×3 + チャート ×5 を配置します（KPI は `cardVisual` が空白になる事象を避け、ヘッダーをマスクした `pivotTable` で構成します）。
4. `powerbi-report-author validate` で **errors: 0** を確認し、`updateDefinition` でワークスペースへ再公開します。

✅ **期待する結果**

```text
rpt_taxi_analysis_v1: saved (backup)
テーマ「DigitalAgencyBlue.json」を登録
validate: succeeded (errors: 0)
rpt_taxi_analysis: updated (Status: Succeeded)
```

---

## 10-3. 仕上がりと数値の一致を確認する

🌐 **ブラウザ**

1. Copilot が表示したリンクから `rpt_taxi_analysis` を開きます。
2. 左にスライサーが縦に並び、青いヒーロー KPI（`#0017C1`）と角丸グレーカード・各チャートがデジタル庁スタイルで表示されることを確認します。
3. デザイン変更の前後で数値が変わっていないことを確認します。
   - 総トリップ数: **37,948**
   - 売上合計: **$687,602.60** ／ 平均運賃: **$11.92** ／ 平均距離: **3.49**
   - スライサーで `Manhattan` やベンダーを選択し、全ビジュアルが連動して絞り込まれること（例: Manhattan の総トリップ数 **9,937**）

![完成イメージ（デジタル庁 Blue スタイル例）](https://github.com/user-attachments/assets/f965217b-da32-4312-ae09-59f27ef2e506)

---

## 10-4. （応用）ワンプロンプトで別の公式パレットに切り替える

🤖 **Copilot に入力**

```text
rpt_taxi_analysis のテーマをデジタル庁の公式 Green パレットに切り替えて、検証エラー 0 件を確認してから再公開して。
```

🤖 **Copilot の動き**: `CustomThemeGreenDefault_2026.json` を取得・クリーンアップしてカスタムテーマを差し替え、ビジュアル構造と数値を保ったまま配色だけを公式 Green パレットへ切り替えます（Blue / LightBlue / Cyan / Green / Orange / Red / SolidGray の 7 色に対応）。

---

## ✅ チェックポイント

- [ ] `.github/skills/powerbi-digicho-dashboard-authoring/` が標準スキルを拡張する仕組みを確認した
- [ ] `rpt_taxi_analysis_v1` を残したうえで、`rpt_taxi_analysis` にデジタル庁公式テーマ（Blue）が適用された
- [ ] 左縦並びスライサー・青ヒーロー KPI・5 種のチャートが表示され、KPI 数値（37,948 / $687,602.60 / $11.92 / 3.49）が変わっていない
- [ ] `powerbi-report-author validate` エラー 0 件で再公開できた

## 🧹 トラブルシュート

| 症状 | 🤖 Copilot に入力 |
|---|---|
| KPI が空白の箱になる | 「`powerbi-digicho-dashboard-authoring` の手順どおり、`cardVisual` ではなく `pivotTable` で KPI タイルを作り直して」 |
| テーマ適用で `validate` エラーが出る | 「`references/digicho-design-system.md` のテーマ検証クリーンアップ一覧に従って非互換キーを除去してから再検証して」 |
| KPI や表の見出しが英語のまま | 「ビジュアルタイトル（VCO `title.text`）に日本語ラベルを設定し、`pivotTable` KPI の英語列ヘッダーは背景色と同色でマスクして」 |
| Power BI Desktop なしで描画を確認したい | 「Power BI の ExportTo API で PDF に書き出して描画崩れがないか確認して」 |

次は、Fabric App（Rayfin）側でもデザインシステムとインタラクティブな業務アプリ開発を体験する **[Lab 11 — アプリライクな UX 開発: Fabric App をデザインシステムで磨く](11-rayfin-app-ux.md)** です。
