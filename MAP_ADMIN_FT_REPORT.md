# Valorant ランクVOD検索DB — v2.7 管理者修正の仕組み＋マップ精査＋Ft選手誤認修正レポート

実施日: 2026-12-07 JST  
指示書: `C:\Users\Aokki\voddb_mapadmin_dispatch\SPEC-v2.7-map-admin-ft-fix.md`  
開始時点コミット: `0c5c215` (`chore: update VOD data (2026-12-07 10:02)`)

---

## 1. 開始時・終了時の実測サマリー

### 開始時点の実測値
- **`git log -n 5 --oneline`**:
  - `0c5c215 chore: update VOD data (2026-12-07 10:02)`
  - `7855e51 chore: update VOD data (2026-12-06 10:02)`
  - `c33a948 chore: update VOD data (2026-12-05 10:01)`
  - `c82d70e chore: complete v2.6 map blind vision audit and export site`
  - `97f792c chore: update VOD data (2026-12-04 10:01)`
- **`git status`**: ブランチ `master`（`origin/master` と一致）、未コミット変更は `M channel_candidates_draft.md` のみ（未接触・コミット除外）。
- **`vod-db stats`（開始時）**:
  - 総数: **1,358件**
  - `agent`: **1,292/1,358 (95.1%)** `[high=1015, medium=277, none=66]`
  - `map`: **1,307/1,358 (96.2%)** `[high=885, medium=422, none=51]`
  - `player`: **1,300/1,358 (95.7%)** `[high=1265, medium=35, none=58]`
  - `patch`: **1,358/1,358 (100.0%)** `[high=0, medium=1358, none=0]`
  - `Conflicts`: **4**
- **公開JSON件数 (`site/data/videos.json`, 開始時)**: **1,234件**
- **既存テスト**: **45 passed**

### 終了時の実測値と変化

| 項目 | 開始時（実測） | 終了時（実測） | 変化 |
|---|---:|---:|---:|
| **DB総数 (`vod.db`)** | 1,358件 | 1,358件 | ±0件 |
| **公開JSON件数 (`site/data/videos.json`)** | 1,234件 | **1,235件** | **+1件**（`3OjonMQqiRs` を `unknown → Lotus` 救済） |
| **map 特定率 (`vod-db stats`)** | 1,307/1,358 (96.2%) `[high=885, medium=422, none=51]` | **1,308/1,358 (96.3%)** `[high=897, medium=411, none=50]` | **+1件**（high確度 **+12件**） |
| **player 特定率 (`vod-db stats`)** | 1,300/1,358 (95.7%) | **1,300/1,358 (95.7%)** | ±0件（12件の客演誤認を真のPOV選手へ修正） |
| **テスト結果 (`pytest -v`)** | 45 passed | **51 passed** | **+6件**（全件パス） |
| **`channel_candidates_draft.md`** | modified（未接触） | modified（未接触・コミット除外） | — |

---

## 2. 管理者修正の仕組み（上書き防止・最優先適用）

### 方式（ファイル名・形式・適用優先度）
- **修正記録ファイル**: リポジトリ直下の [`corrections.yaml`](file:///C:/Users/Aokki/programing/valorant-vod-db/corrections.yaml)（Git管理）。本番データはテスト修正残置ゼロの `corrections: {}`。
- **コアモジュール**: [`src/valorant_vod_db/corrections.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/corrections.py)
  - 対象フィールド: `map`, `agent`, `player`, `patch`（任意メタ情報: `note`, `reason`, `updated_at`, `by`）。
  - `map`・`agent` は日英エイリアス・アクセント正規化・`unknown`（公開対象からの除外指定）に対応し、不正値は `ValueError` で即時検出。
  - `resolve_corrections_path(db_path)` により、通常時は `vod.db` と同階層の `corrections.yaml` を自動参照。
- **全パイプラインでの最優先適用と保護**:
  1. **公開JSON生成 (`export_confirmed_videos` in [`db.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/db.py))**: SQLite 読み込み後、公開フィルタ判定の前に `corrections.yaml` を**最優先で上書き適用**。`unknown` 指定による非公開化や、`unknown` からの手動確定・公開も即時反映。
  2. **DB保存 (`upsert_videos` in [`db.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/db.py))**: upsert 実行前に `corrections.yaml` を適用し、`source_evidence["stages"][field] = "admin"` と `admin_correction:<val>` を記録。
  3. **日次更新 ([`update.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/update.py))**: `identify_videos`・`upsert_videos`・`apply_corrections_to_db`・`export_confirmed_videos` の全段階へ `corrections_path` を通し、新着がない日でも `corrections.yaml` の変更を DB・公開JSONへ同期。
  4. **再特定・監査系関数の保護**: [`identifier.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/identifier.py)（`identify_videos`, `apply_stage1_to_db`, `apply_vision_stages_to_db`, `apply_v14_players_to_db`, `apply_ft_player_fixes`）、[`audit.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/audit.py)（`apply_audit_fixes`, `apply_map_audit_fixes`）、[`map_scrutiny.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/map_scrutiny.py)（`apply_map_scrutiny_fixes`）のすべてで、`corrections.yaml` 登録済み項目および `stages[field] == "admin"` 項目を上書き禁止として保護。

### 青木の操作手順（[`README.md`](file:///C:/Users/Aokki/programing/valorant-vod-db/README.md) 記載済み）
1. **ファイルに1行書く方法（最小手順）**:
   対象動画の YouTube URL `https://www.youtube.com/watch?v=<VIDEO_ID>` から 11 文字の動画ID（複数試合分割動画は `<VIDEO_ID>#m1`）を確認し、`corrections.yaml` の `corrections:` 配下に 1 行追加する（初期状態の `{}` は削除）:
   ```yaml
   corrections:
     h7Ty0pUTIEQ: { map: Bind }
     OSUhJnEluN4: { map: Bind, agent: Vyse, player: inspire, note: "2026-12-07 目視確認" }
     O6D0L5BrXT8: { map: unknown, note: "マップ判別不能のため非公開化" }
   ```
   その後、`vod-db export-site`（または次回の `python update.py`）を実行し、変更をコミット＆push する。
2. **CLI を使う方法（任意）**:
   ```bash
   vod-db correct h7Ty0pUTIEQ --map Bind --note "2026-12-07 目視確認"
   ```
   （`corrections.yaml` への追記・`vod.db` 同期・`site/data/videos.json` 再生成を一括実行）

### 再特定・日次更新で消えないことの確認方法と結果
- **確認方法（本番 `vod.db` の一時コピーを用いた実機検証）**:
  1. 本番 `vod.db` を一時ディレクトリへ複製し、実在の確定レコード `hZZ1kviIusw`（元値: `map=Ascent, agent=Cypher, player=Demon1`）に対し、一時 `corrections.yaml` へテスト用修正 `{ map: Bind, player: TestAdminPlayer, note: "persistence_test" }` を登録して `apply_corrections_to_db` を実行。
  2. 同レコードに対して `identify_videos`（タイトル再特定）＋ `upsert_videos`、さらに `apply_v14_players_to_db`（v1.4 選手再照合）を実行。
  3. 最後に日次更新相当として `update.run_update()`（`collect_all` モックが同動画に矛盾するタイトル `"TenZ Jett on Ascent"` を返し、かつ新規動画1件を含むケース）を実行。
- **検証結果**:
  - `apply_v14_players_to_db` の上書き対象は `[]`（保護）。
  - `update.run_update()` 完了後の SQLite `vod.db` および出力 `videos.json` の双方で `hZZ1kviIusw` は `map="Bind"`, `player="TestAdminPlayer"`, `stages={"map": "admin", "player": "admin"}` のまま保持された（`VERIFIED: DB=Bind/TestAdminPlayer (stages=admin/admin), JSON=Bind/TestAdminPlayer`）。
  - 自動単体・結合テスト `test_admin_corrections_highest_priority_and_persistence_across_pipelines` でも `apply_stage1_to_db` / `apply_vision_stages_to_db` / `apply_map_audit_fixes` / `apply_map_scrutiny_fixes` / `apply_ft_player_fixes` / `vod-db correct` 全経路での保持を確認。
  - **本番データのクリーン確認**: 本番 [`corrections.yaml`](file:///C:/Users/Aokki/programing/valorant-vod-db/corrections.yaml) は `corrections: {}` であり、テスト用修正は本番 DB・公開 JSON のいずれにも一切残っていないことを確認済み。

---

## 3. マップ精査（要確認452件＋新規未特定分）

### 精査手段の説明（[`src/valorant_vod_db/map_scrutiny.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/map_scrutiny.py) / `vod-db scrutinize-maps`）
- **再開可能バッチ処理**: 50件単位で `audit_progress/v2_7_map_scrutiny/batch_00.json`〜`batch_10.json` と `state.json` をアトミック保存。`--resume` により完了済み項目を再利用し中断箇所から再開可能。
- **テキスト突合とSEOスパム／ハッシュタグ単独一致の検出 (`analyze_map_text_signals`)**:
  - Unicode アクセント除去によるタイトル再照合（例: ポルトガル語 `LOTÚS` → `Lotus`）。
  - 概要欄に 3 マップ以上列挙する SEO キーワードスパム（`is_desc_seo_spam`）および、`#ハッシュタグ`／URL を除くとマップ言及が消える `description_match`（`is_desc_hashtag_only`）を自動検出。
- **既存ストーリーボードキャッシュ活用**: 新規ダウンロードを行わず、既存の `storyboards/<id>_sb0..sb3.jpg` とサムネイルを 1 枚のラベル付き比較シート（`sb_sheets/<id>_composite.jpg`）へ統合し、複数フレームで判定可能にした。
- **優先度付き精査リスト出力**: `review_list.json` および `review_list.md`（YouTube URL と `corrections.yaml` コピペひな形付き）を出力。
- **anti-bot 対策**: 新規ストーリーボード取得はデフォルト無効（`fetch_missing_storyboards=False`）。有効化時も `fetch_storyboard_safely_serial` により直列・低速（5〜10秒間隔）で実行し、HTTP 429 / `"Sign in to confirm you're not a bot"` / `yt_dlp_no_metadata` を検知した時点で即時打ち切り（バイパス処理なし）。**今回の精査では新規ストーリーボード取得は 0件**。

### 精査対象・確定修正・残数の内訳
- **精査対象総数**: **537件**（重複あり和集合: v2.6 要確認リスト **452件**、DB `map=unknown` **51件**、SEOスパム／ハッシュタグ単独由来 `description_match` **70件**）
- **新たに確定・修正した件数**: **21件**（すべて推測なしの高確度根拠のみ適用）
  - **Tier 1（タイトル・アクセント正規化テキスト確定）**: **1件**
  - **Tier 2（既存ストーリーボード 4フレーム＋サムネイル精査確定）**: **10件**（※他に 13件は既存DBラベルと一致することを複数フレームで確認し変更せず）
  - **Tier 3（ハッシュタグ単独一致の誤認解除＋高解像度サムネ確証）**: **10件**
- **要確認の残数（精査後 `state.json` 実測）**: **516件**
  - うち v2.6 要確認枠の残数: **432件**（452件から 20件確定・修正）
  - うち DB `map=unknown` 残数: **50件**（51件から 1件確定・修正）
  - うち SEOスパム／ハッシュタグ単独枠の残数: **60件**（70件から 10件確定・修正）
  - Tier 別内訳: `tier2_storyboard_cached` **17件**（13件DB一致確認済み＋4件不鮮明・混在保留）、`tier3_desc_spam_or_hashtag` **60件**、`tier4_vision_needed` **346件**、`tier5_banner_or_unverifiable` **93件**

### 新規確定・修正 21件一覧

| # | `video_id` | 修正前 `map` | 修正後 `map` | 手法 (`method`) | 根拠 (`evidence` / 視覚・テキスト確認内容) |
|---:|---|---|---|---|---|
| 1 | `3OjonMQqiRs` | `unknown` | **Lotus** | `text:accent_folded_title` | タイトル `SATO ESTÁ ABSURDO DE CHAMBER NA LOTÚS! 🔥` のアクセント付 `LOTÚS` |
| 2 | `w6GbAoFXaR8` | `Abyss` | **Pearl** | `storyboard_cache` | サムネ `A Lobby`＋Pearlミニマップ、SB2/SB3 Pearl B/Mid Art |
| 3 | `OSUhJnEluN4` | `Sunset` | **Bind** | `storyboard_cache` | SB2 Bind A Short/Lamps、SB3 Bind B Site/Elbow |
| 4 | `hT5QOVL36Lk` | `Abyss` | **Icebox** | `storyboard_cache` | サムネ `A 지점`＋Icebox A Site、SB1 Icebox A Rafters/Pipes |
| 5 | `vlJqQjFlV6g` | `Sunset` | **Bind** | `storyboard_cache` | サムネ `A Site`＋Bind A Site、SB2 Bind B Site |
| 6 | `TLz1eDWcuYk` | `Split` | **Bind** | `storyboard_cache` | SB0 Bind B Elbow、SB1 Bind A Short、SB3 Bind B Site |
| 7 | `sCUrDcBzbpY` | `Ascent` | **Pearl** | `storyboard_cache` | サムネ `B Lobby`＋Pearlタコ壁画、SB0〜SB3 Pearl |
| 8 | `GFOG5r35uqY` | `Summit` | **Lotus** | `storyboard_cache` | SB0 Lotus円形石トンネル、SB1 Lotus `A`柱、SB2 Lotus C Site |
| 9 | `L8nyq5zIcgA` | `Split` | **Ascent** | `storyboard_cache` | サムネ `A Site` Ascent A Site、SB1 Ascent Mid Market/Pizza |
| 10 | `Qusxp-RTzmM` | `Pearl` | **Haven** | `storyboard_cache` | サムネ＋SB0〜SB3 全フレーム左上の Haven 3サイトミニマップ |
| 11 | `YUI6aABoYxE` | `Ascent` | **Sunset** | `storyboard_cache` | サムネ `A Site` Sunset A Site、SB0〜SB3 Sunset A Main/Alley/Courtyard |
| 12 | `TGI2gJjyvcs` | `Corrode` | **Lotus** | `hashtag_debunk_thumb` | 旧値は `#corrode` タグ単独由来。サムネ `A Link`＋Lotus石造アーチ |
| 13 | `kd5mX0TkYS4` | `Corrode` | **Bind** | `hashtag_debunk_thumb` | 旧値は `#corrode` タグ単独由来。サムネ `A Site`＋Bind A Site/Lamps |
| 14 | `7UyeQZl6QLQ` | `Corrode` | **Ascent** | `hashtag_debunk_thumb` | 旧値は `#corrode` タグ単独由来。サムネ Ascent A Mainアーチ＋緑シャッター |
| 15 | `K48wbIOMGSs` | `Bind` | **Abyss** | `hashtag_debunk_thumb` | 旧値は `#bind` タグ単独由来。サムネ `Точка B`＋左上に Abyss ミニマップ |
| 16 | `FeV9AHGgNl4` | `Haven` | **Abyss** | `hashtag_debunk_thumb` | 旧値は `#haven` タグ単独由来。サムネ `B Site`＋Abyss B Site金属壁・円形紋章 |
| 17 | `Gy9uUsB7pVk` | `Abyss` | **Bind** | `hashtag_debunk_thumb` | 旧値は `#abyss` タグ単独由来。サムネ Bind B Site壁の`B`表記＋緑コンテナ |
| 18 | `VNXK0Ru5s-k` | `Bind` | **Pearl** | `hashtag_debunk_thumb` | 旧値は `#bind` タグ単独由来。サムネ `A Site`＋Pearl A Main青いアーチ |
| 19 | `WrC6UF9vvB4` | `Corrode` | **Sunset** | `hashtag_debunk_thumb` | 旧値は `#corrode` タグ単独由来。サムネ Sunset Mid Courtyard掲示板＋Market窓 |
| 20 | `68RpcfT51jg` | `Split` | **Icebox** | `hashtag_debunk_thumb` | 旧値は `#split` タグ単独由来。サムネ `A 메인`＋Icebox A Main鉄骨トラス |
| 21 | `Cd_Ic8AAXlA` | `Ascent` | **Sunset** | `hashtag_debunk_thumb` | 旧値は `#ascent` タグ単独由来。サムネ `Mid Cubby`＋Sunsetネオン壁画 |

---

## 4. 「Ft○○」客演選手の誤認修正

### パイプライン修正内容（[`src/valorant_vod_db/identifier.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/identifier.py)）
- **`strip_guest_player_clauses` を新設**し、`match_player_v14_text`・`match_player_aliases_text`・`identify_videos`・`apply_stage1_to_db`・チャンネルテンプレート学習のすべてで客演区間を POV 候補から除外。
- **対応した客演表記**:
  - 括弧内: `(vs ...)`, `(versus ...)`, `(against ...)`, `(ft. ...)`, `(feat. ...)`, `(featuring ...)`, `(with ...)`, `(w/ ...)`
  - 区切りまでの客演句: `ft.`, `Ft.`, `FT.`, `ft`, `feat.`, `feat`, `featuring`, `w/`, `W/` 以降、次の主要区切り（` - `, ` — `, `|`, `｜`, `[`, `]`, `)`, `#`, 行末）までを除外（`10 ft` や `New Feature` を誤爆しない境界ガード付き）。
  - **対象限定 `with <player>` 除外**: 一般語（`with Fade`, `with Clove`, `42 WITH NO OVERTIME`, `with OP`, `with him` 等）を切らないよう、`with` 直後が既知選手（エージェント・マップ名・一般語衝突語を除外、または `チーム名 + 選手名`）に続く客演リストのみを除外。
- **POV 優先ルール改善**: `match_player_aliases_text` で辞書定義順ではなく客演除外後の**最左位置**を優先し、v1.4 の Pattern 1/2（`- [Team] Player`・`Team Player`）一致がある場合は `PLAYER_ALIASES` の競合候補を追加しないよう修正。

### 既存DB監査・修正結果（[`audit_progress/v2_7_ft_audit.json`](file:///C:/Users/Aokki/programing/valorant-vod-db/audit_progress/v2_7_ft_audit.json)）
- **洗い出した件数**: 全 **1,358件** のうち、客演区間（`ft.`/`Ft.`/`W/`/`with <player>` 等）を含むタイトル **51件**。うち現在の `player` が客演区間由来と特定された件数は **12件**。
- **修正した件数**: **12件**（全件タイトル前半・概要欄双方で真の POV 選手を確認）
- **要確認の残数**: **0件**（修正後に `audit_ft_player_misidentifications` を再実行し、客演由来疑い `0件`・保留 `0件` を確認）

### Ft誤認 修正 12件一覧

| # | `video_id` | 修正前 `player` | 修正後 `player` | タイトルおよび根拠（タイトル前半＋概要欄照合） |
|---:|---|---|---|---|
| 1 | `C35TXpAfT8w` | `Oxy` | **canezerra** | `55 BOMBS TOGETHER! - SEN Canezerra ft. SEN Oxy [NA] #MatchMVP`（`v1.4:title_dash_team_player:Sentinels Canezerra` ＋概要欄 `SEN Canezerra`） |
| 2 | `jAplVXh2LMw` | `Demon1` | **brawk** | `SEN brawk Sova🏹 Champs MVPs Duo POV! ft. Demon1`（`v1.4:title_team_player:Sentinels brawk` ＋概要欄 `brawk plays with Demon1`） |
| 3 | `xLQg4GWBIW4` | `brawk` | **canezerra** | `SEN canezerra MVP Jett🔪 Radiant Aim POV! ft. brawk`（`v1.4:title_team_player:Sentinels canezerra` ＋概要欄 `canzerra plays with brawk`） |
| 4 | `aAF7xEw_RlA` | `jawgemo` | **Derrek** | `EG DERREK RAZE RADIANT GAMEPLAY IN SPLIT W/ EG JAWGEMO [FULL VOD]`（`v1.4:title_team_player:Evil Geniuses DERREK` ＋概要欄 `Derrek Raze`） |
| 5 | `UX-2yVqH-mc` | `Oxy` | **canezerra** | `HIS SKYE IS DIFFERENT 😤 SEN Canezerra Takes Over Against Eggster on Abyss \| Ft. Oxy`（`v1.4:title_team_player:Sentinels Canezerra` ＋概要欄 `SEN Canezerra`） |
| 6 | `MI1CWgYZb9Y` | `yay` | **florescent** | `Florescent ft. Yay BROKE Sunset - [NA] #MatchMVP`（`v1.4:title_player_solo:Florescent` ＋概要欄 `FLORESCENT SETTINGS & GEAR`） |
| 7 | `u6CCwWAV7vc` | `Oxy` | **Xeppaa** | `ENVY Xeppaa Protocol Phoenix🔥 Summit VOD! ft. v1c, icy and Derrek vs. canezerra and OXY`（`v1.4:title_team_player:ENVY Xeppaa` ＋概要欄 `Xeppaa plays with ...`） |
| 8 | `AG5VwCqZHjo` | `Oxy` | **johnqt** | `SEN johnqt MVP Chamber🔫 Operator Agent VOD! ft. OXY vs. N4RRATE`（`v1.4:title_team_player:Sentinels johnqt` ＋概要欄 `johnqt plays with OXY`） |
| 9 | `r7Rk0GdYa7Y` | `tarik` | **N4RRATE** | `KC N4RRATE Reaver Chamber🔫 Abyss VOD! ft. tarik vs. Governor, ethos and ShahZaM`（`v1.4:title_team_player:Karmine Corp N4RRATE` ＋概要欄 `N4RRATE plays with tarik`） |
| 10 | `9Yvh3HXLAz8` | `tarik` | **N4RRATE** | `KC N4RRATE Yoru🌀 Ninja Aim POV! ft. tarik`（`v1.4:title_team_player:Karmine Corp N4RRATE` ＋概要欄 `N4RRATE plays tarik`） |
| 11 | `3M9KUtNvIdc` | `Oxy` | **canezerra** | `SEN canezerra Waylay⏱ Lotus POV! ft. OXY vs. zekken`（`v1.4:title_team_player:Sentinels canezerra` ＋概要欄 `canezerra plays with OXY`） |
| 12 | `tafK6YfBSa8` | `tarik` | **N4RRATE** | `KC N4RRATE Assassin Aim Yoru🌀 Bind MVP VOD! ft. tarik`（`v1.4:title_team_player:Karmine Corp N4RRATE` ＋概要欄 `N4RRATE plays tarik`） |

### 回帰テスト結果（[`tests/test_v27_map_admin_and_ft.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/tests/test_v27_map_admin_and_ft.py)）
- 実誤認タイトル 12件すべてで客演が選ばれず POV 選手が選ばれること、表記ゆれ（`FT.`, `feat.`, `featuring`, `ft. ... |`, `with <player>`, `WITH <team> <player>`, `With A, B & Team C`）、一般英語（`WITH NO OVERTIME`, `with Fade`, `With CLOVE`, `WITH OP`, `with him`, `New Feature`, `10 ft`）が誤って切り落とされないことを検証し、全件パス。

---

## 5. テスト・公開JSON再生成・コミット・push・変更ファイル

- **公開JSON再生成**: `python -m valorant_vod_db.cli export-site` 実行後、`site/data/videos.json` の公開件数は **1,234件 → 1,235件（+1件）** となった。
- **テスト総数と結果**: `python -m pytest -v` 実行結果 **51 passed in 9.36s**（既存 45件＋新規 v2.7 テスト 6件、失敗 0件）。
- **コミット・push 状況**:
  - 実装・テスト・公開JSONコミット: `ade9004` (`feat: add admin corrections, resumable map scrutiny, and Ft player fix (v2.7)`)
  - `git push origin master`: **成功**（`0c5c215..ade9004 master -> master`）。レポート追加コミットも本ファイル作成後にコミット＆push を実施。
  - `channel_candidates_draft.md` の未コミット変更には一切触れず、コミットにも含めていない。
- **追加・変更した主要ファイル**:
  - [`corrections.yaml`](file:///C:/Users/Aokki/programing/valorant-vod-db/corrections.yaml)（新規: 管理者手動修正ファイル、本番は `corrections: {}`）
  - [`src/valorant_vod_db/corrections.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/corrections.py)（新規: 修正の検証・最優先適用・1行追記）
  - [`src/valorant_vod_db/map_scrutiny.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/map_scrutiny.py)（新規: 再開可能バッチマップ精査・SEOスパム/ハッシュタグ検出・ストーリーボード比較シート・anti-bot即時打ち切り）
  - [`src/valorant_vod_db/db.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/db.py)（変更: `upsert_videos` / `export_confirmed_videos` での管理者修正最優先適用）
  - [`src/valorant_vod_db/identifier.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/identifier.py)（変更: Ft 客演区間除外、DB監査・修正関数、管理者修正保護）
  - [`src/valorant_vod_db/dictionaries.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/dictionaries.py)（変更: `strip_accents` 追加、`Lotus` に `lotús` 追加）
  - [`src/valorant_vod_db/audit.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/audit.py)（変更: 監査修正での管理者修正保護）
  - [`src/valorant_vod_db/cli.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/src/valorant_vod_db/cli.py)（変更: `correct`, `apply-corrections`, `scrutinize-maps`, `export-site --corrections` 追加）
  - [`update.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/update.py)（変更: 日次更新経路での管理者修正同期・保持）
  - [`README.md`](file:///C:/Users/Aokki/programing/valorant-vod-db/README.md)（変更: 管理者修正手順とバッチ精査手順を追記）
  - [`tests/test_v27_map_admin_and_ft.py`](file:///C:/Users/Aokki/programing/valorant-vod-db/tests/test_v27_map_admin_and_ft.py)（新規: v2.7 回帰・単体・結合テスト 6件）
  - [`site/data/videos.json`](file:///C:/Users/Aokki/programing/valorant-vod-db/site/data/videos.json), [`site/data/videos.js`](file:///C:/Users/Aokki/programing/valorant-vod-db/site/data/videos.js)（変更: 再生成後の公開データ）
  - [`MAP_ADMIN_FT_REPORT.md`](file:///C:/Users/Aokki/programing/valorant-vod-db/MAP_ADMIN_FT_REPORT.md)（新規: 本レポート）
