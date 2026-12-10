---
name: ontology-v2
description: >
  Microsoft Fabric IQ の Ontology（新しい体験 / V2 / TMDL）を、この教材の決定的ヘルパー
  （scripts/lab.py ontology / ontology-ask）で生成・作成・更新・読み戻し・自然言語照会する専用スキル。
  fabric-skills プラグイン同梱の ontology-cli（authoring が旧体験 V1 JSON 専用）より優先して使う。
  Triggers: "Ontology", "オントロジー", "onto_taxi", "Ontology V2", "新しい体験",
  "ask_ontology", "ontology-ask", "Lab 07", "エンティティ・プロパティ・関係",
  "Manhattan で乗車して Brooklyn で降車".
---

# Fabric IQ Ontology V2（新しい体験 / TMDL）専用スキル

このリポジトリでは、Fabric IQ の **Ontology（新しい体験 / V2）** を扱います。
導入済みプラグイン `fabric-skills` の `ontology-cli` に含まれる `authoring` モードは **旧体験（V1）の JSON 定義（`EntityTypes/.../definition.json`）専用**であり、V2 の作成・更新には使えません。

このリポジトリで Ontology を作成・更新・確認・質問するときは、**必ずこの `ontology-v2` スキルの手順と `scripts/lab.py` を使い、`ontology-cli` の `authoring` フロー（V1 JSON）を呼ばないでください。**

---

## 1. V1（旧体験）と V2（新しい体験）の境界

| 項目 | 旧体験（V1 — 本教材では使用禁止） | 新しい体験（V2 — 本教材の標準） |
|---|---|---|
| 定義フォーマット | `EntityTypes/.../definition.json`（独自 JSON） | **TMDL**（`.platform` `version: "2.0"`、`database.tmdl` `compatibilityLevel: 1000000`、`tables/`、`entities/`、`relationships.tmdl`、`entityRelationships.tmdl`、`namespaces/`、`model.tmdl`） |
| バインド方式 | V1 DataBindings JSON | Lakehouse SQL 分析エンドポイントへの Direct Lake パーティション（`Sql.Database("<sqlEndpointHost>", "<sqlEndpointId>")`） |
| 作成・更新 API | `ontology-cli` authoring（V1 専用） | 汎用 Items API（`POST /v1/workspaces/{ws}/items` `type: "Ontology"` / `updateDefinition` / `getDefinition`）を `scripts/lab.py ontology --apply` で実行 |
| 自然言語照会（MCP） | 非対応（`ask_ontology` が存在しない） | 対応（`POST /v1/mcp/dataPlane/workspaces/{ws}/items/{id}/ontologyEndpoint` の `ask_ontology`）を `scripts/lab.py ontology-ask` で実行 |
| Data Agent 接続 | 制限あり | `fabric-data-agent-sdk` の `add_staging_ontology`（Lab 08 `nb_08_create_agents`）で接続可能 |

---

## 2. 標準ワークフロー（Lab 07）

### Step 0: 接続確認と事前テーブルの準備（Lab 07-1）

1. 操作前に必ず `python3 scripts/lab.py check` を実行し、`.github/student.local.md` のアカウント・テナント・ワークスペースと一致することを確認します。
2. Ontology のバインド元テーブル（`onto_trips`・`onto_zones`・`onto_vendors`）は、[`notebooks/specs/nb_07_prepare_ontology.md`](../../../notebooks/specs/nb_07_prepare_ontology.md) の仕様に従って `work/notebooks/nb_07_prepare_ontology.ipynb` を生成し、`python3 scripts/lab.py notebook check nb_07_prepare_ontology` → `python3 scripts/lab.py notebook deploy-run nb_07_prepare_ontology` で準備します。

### Step 1: V2 TMDL 定義のプレビューと説明（Lab 07-2 前半）

```bash
python3 scripts/lab.py ontology
```

- `.lab/ontology/` 配下に V2 TMDL 一式を生成します（この時点では Fabric への書き込みは行いません）。
- 生成されたエンティティ（`Trip`・`Zone`・`Vendor`）、キー、プロパティ、および 3 つの名前付き関係（`pickedUpIn`・`droppedOffIn`・`recordedBy`）を図または表で受講者に説明します。
  - **重要**: `expressions.tmdl` の `Sql.Database(host, id)` 第 2 引数には Lakehouse アイテム ID ではなく **SQL 分析エンドポイント ID** を使います（`lab.py` が自動解決します）。Lakehouse ID を渡すと `ask_ontology` が「評価可能なバインド済みデータソースがない」で失敗します。
  - **重要**: `Trip` から `Zone` へは乗車地（`pickedUpIn`）と降車地（`droppedOffIn`）の 2 本の関係があるため、`rel_droppedOffIn` を `isActive: false` として定義し、`entityRelationships.tmdl` でラベル・説明付きの `pickedUpIn` / `droppedOffIn` としてバインドします。

### Step 2: REST API による V2 作成・更新と `getDefinition` 読み戻し（Lab 07-2 後半）

```bash
python3 scripts/lab.py ontology --apply
```

- 実行前に Lakehouse の SQL 分析エンドポイントのメタデータ（`refreshMetadata`）を自動同期し、直前に作成した Delta テーブルを確実に認識させます。
- 汎用 Items API（`type: "Ontology"`、ヘッダー `x-ms-fabric-skill: ontology-cli`）で `onto_taxi` を作成（既存なら `updateDefinition` で更新）し、`x-ms-operation-id` で LRO 完了を待ちます。
- 完了後に `getDefinition` でサーバー上の定義を読み戻し、`returnedParts` に `.platform`、`database.tmdl`、`entities/Trip.tmdl`、`entities/Vendor.tmdl`、`entities/Zone.tmdl`、`entityRelationships.tmdl`、`expressions.tmdl`、`model.tmdl`、`namespaces/default.tmdl`、`relationships.tmdl`、`tables/*.tmdl` が揃っていることを確認します。

### Step 3: Ontology Agent MCP（`ask_ontology`）での自然言語照会（Lab 07-3）

MCP ツール一覧（V2 サポートゲート）だけを確認する場合:

```bash
python3 scripts/lab.py ontology-ask --list
```

自然言語で質問する場合:

```bash
python3 scripts/lab.py ontology-ask "Manhattan で乗車して Brooklyn で降車したトリップは何件？"
```

- 裏側では `POST https://api.fabric.microsoft.com/v1/mcp/dataPlane/workspaces/{ws}/items/{id}/ontologyEndpoint`（ヘッダー `x-ms-fabric-skill: ontology-cli`）に対し、必ず先に `tools/list` を呼んで `ask_ontology` の存在を確認してから `tools/call` を 1 回だけ送信します。
- 応答全文は `.lab/ontology-last-answer.json` に保存されます。**1 回の `ask_ontology` 呼び出しが課金対象のエージェント会話になるため、表示整形のためだけに同じ質問を再送しないでください。**
- 生テーブルへ SQL / KQL を直接投げて Ontology の回答の代わりにすることは禁止です。

---

## 3. 既知の仕様・API 制限（遭遇時は隠さずそのまま報告すること）

1. **初回照会のウォームアップ**: `onto_taxi` 作成直後の最初の `ask_ontology` は準備に 30〜90 秒ほどかかる場合や、直後は「データがない」と返る場合があります。その場合は 1〜2 分待ってから再実行します。
2. **自動生成される GraphModel の `RefreshGraph`**: V2 Ontology を作成するとワークスペースに `<名前>_graph_<guid>`（GraphModel）と `<名前>_eh_<guid>`（Eventhouse / KQLDatabase）が自動生成されることがあります。API だけで TMDL を配置した場合、GraphModel の `RefreshGraph` ジョブは `Graph has no saved version` を返しますが、`ask_ontology` はバインド先の SQL 分析エンドポイントを直接評価するため **Graph の手動更新なしで動作します**（無理に `RefreshGraph` を直す必要はありません）。
3. **サービスプリンシパル非対応**: Ontology MCP エンドポイントは委任ユーザー認証（`az login`）のみ対応しており、サービスプリンシパルでは呼び出せません。
4. **セマンティックモデルへのバインド制限**: 公式既知事項として、セマンティックモデルにバインドした Ontology は Data Agent で動作しないため、本教材では Lakehouse の Delta テーブルにバインドしています。
