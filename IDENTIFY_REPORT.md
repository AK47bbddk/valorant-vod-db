# Valorant ランクVOD検索DB — v1.3 特定率・選手名改善レポート

- 実施日: 2026-12-02
- 指示書: [SPEC-v1.3-identification.md](file:///C:/Users/Aokki/programing/valorant-vod-db/SPEC-v1.3-identification.md)
- 対象: v1.2 完了時点の全 **395** 本（41チャンネル）
- 選手ハンドル辞書: [player_handles.yaml](file:///C:/Users/Aokki/programing/valorant-vod-db/player_handles.yaml)（自動生成 **57** 件）

---

## 1. 段階ごとのアブレーション（特定率推移）

| 段階 | `agent` | `map` | `player` | 備考 |
|---|---:|---:|---:|---|
| **開始時点（v1.2 完了時）** | 375 / 395 (**94.9%**) | 329 / 395 (**83.3%**) | 290 / 395 (**73.4%**) | `high`/`medium` 合算 |
| **段階1後（文字情報拡張＋融合）** | 375 / 395 (**94.9%**, +0) | 329 / 395 (**83.3%**, +0) | 305 / 395 (**77.2%**, +15 net / +17新規, -2 conflict) | 下記内訳・conflicts参照 |
| **段階2後（サムネイル Vision）** | 393 / 395 (**99.5%**, +18) | 390 / 395 (**98.7%**, +61) | 368 / 395 (**93.2%**, +63) | `pending_vision.json` 144件を目視判定、段階1 conflict 4件を全解消 |
| **段階3後（ストーリーボード Vision）** | 394 / 395 (**99.7%**, +1) | 394 / 395 (**99.7%**, +4) | 368 / 395 (**93.2%**, +0) | 段階2残件35件の切り出しフレームを確認（`agent` +1, `map` +4） |

> 注記: 段階1では融合ルール適用により、従来 `description_match`（medium）で暫定採用されていた2件（`x3aMqReRdo4`, `K6VdHEHm38M`）が段階1候補と食い違い（どちらも `high` でない）として `unknown`（conflict）へ戻されたため、純増は `+17 - 2 = +15` 件となっている。

---

## 2. 段階1の内訳（文字情報の拡張）

### 2.1 選手名の段階1新規特定内訳（計 17 件）

| 手法 | 新規特定件数 | 詳細 |
|---|---:|---|
| 概要欄ハンドル抽出（`player_handles.yaml`） | **1** | DB内タイトル特定済み選手から 57 ハンドル（`twitch/`, `x/`, `youtube/`）を自動生成して適用 |
| チャンネル別タイトル型（`title_template`） | **16** | 8チャンネルで一意な型を学習し適用（型が一意でないチャンネルは非適用） |
| 概要欄・チャプター辞書マッチ | **0** | 既存マッチおよび上記手法でカバー |
| **合計（新規特定）** | **17** | （融合ルールによる conflict 戻し 2件を含めた純増は +15 件） |

### 2.2 学習されたチャンネル別タイトル型（8チャンネル）

| チャンネル名 | 左アンカー | 右アンカー |
|---|---|---|
| `Valo Pro Replays` | `" - "` | `" ["` |
| `Radiant MVPS` | `" - "` | `" ["` |
| `RadiantMatches` | `" - "` | `" ["` |
| `Radiant VODS` | `" - "` | `" ["` |
| `ValoSanity` | `" - "` | `" ["` |
| `Elite MVPs VALORANT` | `"^"` | `" on "` |
| `Warmup Valorant POVs` | `"^"` | `" - "` |
| `Valorant pros radiant` | `"^"` | `" - ["` |

---

## 3. `conflicts` 一覧（段階1検出 4 件 → 段階2解消後 **0 件**）

融合ルール（どちらも `high` でなく食い違う場合は `unknown` のまま `conflicts` へ列挙）により段階1で検出された 4 件は、段階2サムネイル Vision で印字された選手名テキスト（`high`）を読み取ったことで **全 4 件が解消** され、最終的な未解消 `conflicts` は **0 件** となった。

1. `x3aMqReRdo4` (`player`): 段階1競合 `t3xture` (medium) vs `Hiro` (medium) → 段階2サムネイル印字テキスト `"NAVI Hiro"` (`high`) により **`Hiro`** を採用
2. `7WxaxBnNyR8` (`player`): 段階1競合 `Ion` (medium) vs `ion2x` (medium) → 段階2サムネイル印字テキスト `"ION2X"` (`high`) により **`ion2x`** を採用
3. `YXQznDsFiPM` (`player`): 段階1競合 `Ion` (medium) vs `ion2x` (medium) → 段階2サムネイル印字テキスト `"ION2X"` (`high`) により **`ion2x`** を採用
4. `K6VdHEHm38M` (`player`): 段階1競合 `Subroza` (medium) vs `yay` (medium) vs `Yayster` (medium) → 段階2サムネイル印字テキスト `"YAYSTER"` (`high`) により **`yay`** を採用

---

## 4. `pending_vision.json`（3フィールド対応）と段階2・段階3実施結果

- `pending_vision.json` 出力件数: **144** 件（`agent` / `map` / `player` のいずれかが `unknown`）
  - 欠損内訳: `player` のみ 73件 / `map` のみ 41件 / `map, player` 10件 / `agent, map` 9件 / `agent, map, player` 6件 / `agent` のみ 4件 / `agent, player` 1件
- 素材準備状況:
  - サムネイル画像（`thumbnails/`）: **144 / 144** 件 揃い済み
  - ストーリーボードフレーム（`storyboards/`、yt-dlp storyboard シートから各4フレーム切り出し）: **144 / 144** 件 揃い済み（取得不可: 0件）
- 段階2（サムネイル Vision）追加特定: `agent` **+18** / `map` **+61** / `player` **+63**（計 142 フィールド特定、うち4件は段階1 conflict 解消を含む）
- 段階3（ストーリーボード Vision）追加特定: 段階2残件 35 本のフレームを確認し、`agent` **+1**（`e6oVzv8D7Og`: Neon スキルバー）、`map` **+4**（`rjdnaikAVOY`: Ascent, `OSUhJnEluN4`: Sunset, `qv-NBV8g358`: Ascent, `vvPY9VSCSBY`: Bind）を特定

---

## 5. 最後まで `unknown` の件数と理由分類（計 29 本）

| フィールド | 残 `unknown` 件数 | 理由分類 | 対象 `video_id` |
|---|---:|---|---|
| `agent` | **1** / 395 | **デスマッチ連続集（単一試合・単一エージェントでない）** | `JO9romdm0JI`（3連続デスマッチ動画で単一エージェント特定不可） |
| `map` | **1** / 395 | **ランク対象外マップ（TDM専用マップ）** | `6ulQk59PT6w`（チームデスマッチ専用マップ「Drift」のため標準5v5対象外） |
| `player` | **27** / 395 | **サムネイル印字選手名なし＋ストーリーボードHUD判読不可** | `xxr85gYwv-k`, `XW-9kCh8lpI`, `rNXZelpMN9g`, `KeH4W5bvQs8`, `n8jRSkpsnik`, `VvfLmvayQvA`, `vLB3uR1X--Q`, `wenumpccqEI`, `zz3gxOtbsn0`, `hvyjX1JTWpQ`, `FOpz_pEltmg`, `GFOG5r35uqY`, `YBzY5qT8z0c`, `5Wj0SyIAbIM`, `RORG45n4siQ`, `bS070FtGV_0#m1`, `bS070FtGV_0#m2`, `bS070FtGV_0#m3`, `oSysIy8zdYw`, `EdWqCY1bOTs`, `QUSyBIOLzxM`, `bC7vA3Mlwhw`, `fCA2QZhnLuQ`, `HO3jtOB2Jow`, `JjSyw8IzRho`, `YUI6aABoYxE`, `tS1uXCqNCJw` |

> 注記: 顔の同一性による選手判定禁止ルール（`SPEC-v1.3-identification.md`）を厳守し、サムネイルに印字された選手名テキストまたはオーバーレイ表記がない動画は顔写真があっても `unknown` としている。ストーリーボード（320×180）でもHUD・チャット欄の選手名は判読不可のため無理に推定せず `unknown` とし、各動画の `source_evidence.vision_notes` に理由を記録した。

---

## 6. テスト実行結果

- コマンド: `pytest -v`
- 結果: **22 passed in 0.49s**
  - 既存21件 + 新規1件（`test_apply_vision_stages_to_db_resolves_conflict_and_records_notes`: Stage 2/3 融合、high信頼度によるconflict解消、`vision_notes` 記録）
