# Valorant ランクVOD検索DB — v2.5 パイプライン恒久対策レポート

実施日: 2026-12-03 JST  
仕様書: `C:\Users\Aokki\voddb_pipefix_dispatch\SPEC-v2.5-pipeline-fix.md`  
監査レポート: [`AUDIT_REPORT.md`](file:///C:/Users/Aokki/programing/valorant-vod-db/AUDIT_REPORT.md)  

---

## 1. 開始時の実測値

| 項目 | 開始時の実測値 |
|---|---|
| **最新コミット (`git log -n 5`)** | `961ab52` (`style: simplify public site design for v2.2`) |
| **作業ツリー (`git status`)** | `M channel_candidates_draft.md`（未接触・コミット除外） |
| **DB総数 (`vod-db stats`)** | 1,220件 |
| **agent 特定率 (`vod-db stats`)** | 1,201/1,220 (98.4%) `[high=926, medium=275, none=19]` |
| **map 特定率 (`vod-db stats`)** | 1,078/1,220 (88.4%) `[high=683, medium=395, none=142]` |
| **player 特定率 (`vod-db stats`)** | 1,173/1,220 (96.1%) `[high=1140, medium=33, none=47]` |
| **patch 特定率 (`vod-db stats`)** | 1,220/1,220 (100.0%) `[high=0, medium=1220, none=0]` |
| **公開JSON件数 (`site/data/videos.json`)** | **1,052件** |

---

## 2. 実装したルール変更の要点

### (1) 概要欄マッチの厳格化 (`src/valorant_vod_db/identifier.py`)
1. **概要欄単独での agent 確定を禁止**:
   - `_identify_field_from_texts(..., is_agent=True)` において、`description_match` の確度を `"medium"` → **`"low"`** に引き下げた。
   - `fuse_field_candidates(..., min_confirm_confidence="medium")` を導入し、`identify_videos` の agent 統合に `min_confirm_confidence="medium"` を指定した。これにより、タイトル・チャプター・サムネイルOCR・Vision 等の裏付け（`medium` 以上）が無い場合、概要欄のみの一致では `agent="unknown"` となり `pending_vision` に回る。また `medium` 以上の候補がある場合は `low` 候補による不要な conflict を起こさないようにした。
2. **機材・設定・定型セクション・SNSリンクの除外 (`clean_description_for_agent_match`, `match_agent_from_description`)**:
   - URL (`https?://...`) およびハッシュタグ (`#...`) を除去（過去の流用タグ `#veto`, `#clove`, `#viper` 等を除外）。
   - 定型セクション見出し（`Settings & Info:`, `PC Specs:`, `Gear:`, `Peripherals:`, `Socials:`, `Credits:`, `Timestamps:` 等）配下のブロックを空行までスキップ。
   - 機材・設定行ラベル（`Mouse:`, `Mousepad:`, `Keyboard:`, `Sens:`, `Crosshair:`, `Res:`, `Credit:`, `Edited by:` 等の英語・日本語表記）、周辺機器ブランド・Viperマウス型番（`Razer`, `Viper Mini`, `Viper V2/V3/V4`, `Viper Pro`, `Logitech`, `Zowie`, `Wooting` 等）、SNS/スポンサー定型句を含む行を除外。
   - 残った文面でも、マッチ前後 ±40文字以内に機材・設定語（`mouse`, `razer`, `dpi`, `crosshair` 等）がある場合はインライン除外する。

### (2) タイトルマッチの改善 (`src/valorant_vod_db/identifier.py`)
1. **複数エージェント登場時のプレイ主体優先 (`match_agent_from_title`)**:
   - 従来の `match_dictionary` は `AGENT_ALIASES` の辞書定義順で最初の1件を返していたため、タイトル位置や文脈を無視していた。
   - `match_agent_from_title` ではタイトル内の全エージェント一致スパンを抽出し、文脈スコアで順位付けするように変更した：
     - **減点（対戦相手・相方・過去のメイン）**: `(vs ...)`, `(ft. ...)`, `(w/ ...)` 内および `vs / versus / against / ft. / w/` の直後（`-100`）、`<Agent> Main`（`-50`）。すべての候補が `-50` 以下の場合は `None` を返す。
     - **加点（POV主体位置）**: `Plays / Playing / Locks in / Picks / on / with / de` の直後（`+40`）、直後が `POV / Gameplay / VOD / Masterclass / on <Map>`（`+30`）、` - ` または ` | ` より後のセグメント（`+20`）。
2. **Hush / Veto / Fade の誤認実例分析とルール化**:
   - `AUDIT_REPORT.md` および `vod.db` / `audit_progress/final_fixes.json` を全件照合した結果：
     - **Hush**（`title_match` 16件誤認 / タイトル含有75件中）: `SATO HUSH CORRODE`, `new Agent Hush MVP!` 等、配信者・切り抜きチャンネルがタイトル自体に別キャラ名 `HUSH` を誤記・釣り記載していたケース。
     - **Veto**（`title_match` 4件 + `description_match` 1件誤認 / DB内正解0件）: `[VETO PRO POV/VOD]`, `NS Ivy Veto POV` 等のタイトル誤記および `#veto` タグ残置。
     - **Fade**（`title_match` 12件誤認 / タイトル含有27件中）: `DERREK FADE LOTUS`, `Boaster Proves Why FADE...` 等のタイトル誤記、および `6WxT4n4Evb4`（`When the Sova Main Plays Fade...`）。
   - 単一エージェント名の誤記自体はテキスト段階だけでは覆せない（Vision/Storyboard検証が必要）一方、構造的に防げる共通パターンとして以下をルール化した：
     - `Sova Main` vs `Plays Fade` のような複数エージェント文脈の識別。
     - エージェント以外の一般語句ガード（`map veto`, `veto phase`, `fade away`, `fade out`, `hush up`, `sage mode`, `iso <number>`）。
     - 概要欄ハッシュタグ `#veto` 等の除外。

### (3) 対象外ゲームの除外 (`src/valorant_vod_db/collector.py`)
- `detect_non_valorant_game(title, description)` を新設し、既存の `detect_non_ranked_mode` 内に組み込んだ。
- **保守的判定**: タイトルに別ゲーム名（`GTA 6`, `GTA V`, `Fortnite`, `Apex Legends`, `Overwatch`, `CS2`, `CS:GO`, `League of Legends`, `Minecraft`, `Call of Duty`, `Marvel Rivals` 等。ただし Valorant エージェント名でもある `Deadlock` は除外対象外）が含まれ、**かつ** `title + description` に Valorant 信号（`valorant`, `ヴァロラント`, `vct`, `radiant`, `immortal`, `ascendant`, `playvalorant`, `tracker.gg/valorant`）が一切無い場合のみ `non_valorant_game:<keyword>` として除外する。

---

## 3. 回帰テストの結果

### 正解データの作り方と保存先
- 保存先: [`tests/fixtures/audit_regression_ground_truth.json`](file:///C:/Users/Aokki/programing/valorant-vod-db/tests/fixtures/audit_regression_ground_truth.json)（1,220件、2,166.5 KB）
- 生成元: `vod.db` 全1,220件のメタデータ（`title`, `description`, `chapters_json`, 監査後 `agent`）に `audit_progress/final_fixes.json`（165件）と `audit_progress/final_review_list.json`（10件）の分類を結合。
- 区分内訳: `audit_fixed` 165件、`audit_confirmed` 1,043件、`review_pending` 10件、`non_valorant` 2件。
- 回帰比較の評価対象: `audit_fixed` + `audit_confirmed` のうち `expected_agent != "unknown"` の **1,191件**（文字段階のみ `use_ocr=False` で再実行）。

### 対策前後の誤認件数比較（評価対象 1,191件）

| 指標 | 対策前（旧ルール） | 対策後（v2.5ルール） | 変化 |
|---|---:|---:|---:|
| **誤認件数（誤ったエージェントを出力）** | **147件** | **112件** | **-35件** |
| **未確定 (`unknown` / pending)** | 133件 | 399件 | +266件 |
| **正解件数** | 911件 | 680件 | -231件 |

#### 段階別・誤認件数内訳

| 段階 | 対策前 | 対策後 | 備考 |
|---|---:|---:|---|
| `title_match` | 112件 | 111件 | -1件（`6WxT4n4Evb4` のみ `Sova` → `Fade` に移動し、`Sova` 誤認が減少） |
| `description_match` | **35件** | **0件** | **全件解消（-35件）** |
| `stage1` (`chapters_match`) | 0件 | 1件 | 従来 `description_match` と競合していた1件で `chapters_match` のみが残存 |

#### エージェント別（予測値ベース）誤認件数内訳（主要・変化分）

| 予測エージェント | 対策前 | 対策後 | 変化 |
|---|---:|---:|---:|
| **Viper** | **22件** | **2件** | **-20件**（概要由来19件＋他1件が全滅、残2件は `title_match`） |
| Phoenix | 4件 | 2件 | -2件 |
| Clove | 7件 | 2件 | -5件 |
| Jett | 8件 | 4件 | -4件 |
| Raze | 10件 | 8件 | -2件 |
| Sova | 9件 | 8件 | -1件 |
| Veto | 5件 | 4件 | -1件（概要由来の `b0Lw5VjvAh8` 解消） |
| Reyna | 7件 | 6件 | -1件 |
| Fade | 12件 | 13件 | +1件（`6WxT4n4Evb4`: `Sova Main Plays Fade` で意図どおり `Fade` を選択。真値は `Reyna`） |
| Hush | 16件 | 16件 | ±0件（タイトル自体に `Hush` 記載のケース） |

### 必須条件・新たに壊れた件数・対象外ゲーム除外
- **概要由来 Viper 誤認19件の再発**: **0件（再発なし）**。
- **新たに壊れた件数（対策前は正解 → 対策後に不正解）**:
  - **別エージェントへの誤認**: **0件**
  - **pending 落ち（`unknown` 化）**: **231件**（内訳: 概要欄単独一致による `unconfirmed_low` 187件、ハッシュタグ・定型文除去による `no_match` 44件）。いずれも仕様方針「概要欄のエージェント名言及だけでは確定させず、裏付けが無ければ pending に回す」による意図した挙動。
- **対象外ゲーム除外（GTA 6 2件）**: `7kfgJSMsAG0`, `CFDro13GDio` ともに `detect_non_ranked_mode` で `excluded=True` (`non_valorant_game:GTA 6`) となることを確認。

---

## 4. 既存DBデータとの食い違い・書き換え提案

- ルール変更に際し、既存 `vod.db` のデータは一切書き換えていない。
- 対策後ルールで非 `unknown` の別エージェントを出力し、かつ監査確定値（`audit_confirmed` または対策前正解）と食い違った件数: **0件**。
- 対策後ルールで `unknown` となった 231件は、既存DBでは v2.3 監査や Vision 等により正解エージェントが確定済みであるため、**既存DBの書き換えは不要**。
- **参考提案（対象外動画）**: `AUDIT_REPORT.md` セクション7で報告済みの GTA 6 動画2件（`7kfgJSMsAG0`, `CFDro13GDio`）は、新規収集では `detect_non_ranked_mode` により自動除外されるようになったが、既存 `vod.db` には `agent=unknown, map=unknown, player=unknown` のまま残置されている（公開JSONには未出力）。必要であれば既存DBからの削除または除外フラグ化を提案する。

---

## 5. `update.py` への新ルール適用確認

- `update.py` の `run_update()` は以下を直接経由していることを確認した：
  1. `collect_all()` および `run_update()` 内の `detect_non_ranked_mode()` → 新設の `detect_non_valorant_game()` が有効。
  2. `identify_videos()` → 新しい `match_agent_from_title()`, `match_agent_from_description()`, `min_confirm_confidence="medium"` が有効。
- 単体テスト `test_update_py_applies_v25_rules` により、GTA 6 動画の事前除外、Viper マウス概要欄動画の `pending_vision.json` 送り（公開 `videos.json` 除外）、複数エージェントタイトル動画の正常確定をモック環境で検証済み。

---

## 6. テスト結果・コミット・変更ファイル

- **テスト総数・結果**: `pytest -v` 実行結果 **44 passed in 3.77s**（既存38件 + 新規6件 [`tests/test_pipeline_fix_v25.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/tests/test_pipeline_fix_v25.py)）。
- **新規コミット**:
  - コード・テスト・回帰フィクスチャ: `8f20bc2` (`fix: harden agent text matching and non-Valorant filtering (v2.5)`)
  - レポート: 本ファイルコミット
- **変更・追加した主要ファイル**:
  - [`src/valorant_vod_db/identifier.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/identifier.py)（概要欄クリーニング・確度低下・タイトル文脈スコアリング・idiomガード）
  - [`src/valorant_vod_db/collector.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/collector.py)（`detect_non_valorant_game` 追加および `detect_non_ranked_mode` 統合）
  - [`tests/fixtures/audit_regression_ground_truth.json`](file:///C:/Users/Aokki/programing/valorant-vod-db/tests/fixtures/audit_regression_ground_truth.json)（1,220件の監査正解データ）
  - [`tests/test_pipeline_fix_v25.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/tests/test_pipeline_fix_v25.py)（v2.5単体テスト・回帰テスト・`update.py` 配線テスト）
  - [`PIPELINE_FIX_REPORT.md`](file:///C:/Users/Aokki/programing/valorant-vod-db/PIPELINE_FIX_REPORT.md)（本レポート）
