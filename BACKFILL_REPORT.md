# Valorant ランクVOD検索DB — v2.1 過去動画バックフィル 完了レポート

実施日: 2026-12-03

## 1. サマリー（数値一覧）

| 項目 | 結果 |
|---|---:|
| **収集した候補件数**（`--flat-playlist` スキャン / 未登録候補） | 2,979本スキャン / 未登録 **2,565件** |
| **詳細メタデータ取得対象**（各チャンネル最大40本抽出） | **1,321件** |
| **詳細メタデータ取得完了** | **203件**（残り1,118件はYouTube側ブロックにより未取得） |
| **新規にDBへ入った件数** | **203件**（DB総数: 416件 → **619件**） |
| **モード除外（DM/TDM）で弾いた件数** | **0件**（詳細取得できた203件中） |
| **特定の内訳：文字段階で確定** | **122件**（新規203件のうち） |
| **特定の内訳：Visionで確定（サムネイルVision）** | **80件**（対象92件＝新規未確定81件＋前回pending 11件のうち） |
| **特定の内訳：ストーリーボードVision** | **0件**（YouTube側ブロックにより未実施） |
| **特定の内訳：未確定で pending のままの件数** | **12件**（前回分1件 ＋ 新規分11件） |
| **公開件数の前後**（`site/data/videos.json`） | **405件 → 607件**（**+202件**） |
| **1000件到達の成否** | **未達**（607 / 1,000件、393件不足） |
| **テスト結果**（`pytest -v`） | **29 passed in 1.24s**（全29件パス） |
| **新規コミットハッシュ**（データ更新） | `70be863` (`70be863b923a82a14e8c9f44c3d44d1107a3192b`) |
| **push の成否** | **成功**（`origin/master` へ push 完了） |

---

## 2. 1000件未達の理由と詳細経緯

1. **チャンネル一覧スキャン**:
   - `sources.yaml` の全41チャンネルについて、`yt-dlp --flat-playlist --dump-json --playlist-end 100` で新しい順に最大100本ずつスキャンし、計 **2,979本** を取得。
   - 既存DBの416本（`base_video_id` 含む417ID）をスキップし、**2,565件** の未登録候補を検出した。
2. **詳細メタデータ取得でのブロック**:
   - 各チャンネル最大40本（計 **1,321件**）を抽出し、`yt-dlp --skip-download --dump-json` を12並列で実行して `upload_date`（パッチ特定に必須）・`description`・`chapters` 等の詳細メタデータ取得を開始。
   - **203件目** を過ぎた時点で YouTube 側から `HTTP Error 429: Too Many Requests` および `ERROR: [youtube] ...: Sign in to confirm you’re not a bot.` が返され、残り **1,118件** の詳細取得およびストーリーボード取得がブロックされた。
   - anti-bot challenge の回避・バイパスは禁止境界に該当するため追加リクエストを停止し、取得済みの203件＋既存DBの未確定11件でパイプラインを完遂させた。
3. **次回へのリカバリ案**:
   - `--flat-playlist` で検出済みの残り候補（2,362件）が存在するため、日次自動更新や時間分散・低並列（1〜2並列＋リクエスト間隔確保）での段階的取得を行えば 1,000件到達は十分に可能。

---

## 3. 特定パイプラインの結果詳細

### 文字段階（Stage 1 辞書照合含む）
- 新規 **203件** に対して `detect_non_ranked_mode` → `split_multi_match_video` → `identify_videos` を適用。
- DM/TDM 除外: **0件**
- 文字段階での4項目全確定: **122件** / 未確定（Vision送り）: **81件**

### サムネイル Vision（Stage 2）
- 対象: **92件**（新規未確定 **81件** ＋ 前回 pending **11件**）
- 結果: **80件** が新規確定（前回 pending 11件のうち **10件** が確定、新規81件のうち **70件** が確定）
- 未確定のまま残った **12件**:
  - `2RaL0UlRlnI`: タイトルに `RC Yoshiii` とあるが Tier1 辞書に未登録のため `player=unknown`（agent/map は今回 Vision で Raze/Bind に確定）
  - `afihcFY6Dj8`: 大会ステージ写真サムネイルのため `map=unknown`
  - 他10件（`mk6gKY6Q5fo`, `ndV9M0o8mDA`, `hZHVxMCWVjA`, `FkkwFgim6nw`, `mQpgTCvbBhw`, `djDbBAfMddI`, `ROD_YPjMDHE`, `qB5PkeaqHFk`, `QDFcsOQuzWg`, `PrHtOgA0FY8`）: サムネイル上でミニマップ隠れ・毒霧・マップ未特定等により `map=unknown`

### DB全体統計（`vod-db stats`）
- 総動画数: **619件**
- `agent`: **619/619 (100.0%)** `[high=459, medium=160, none=0]`
- `map`: **608/619 (98.2%)** `[high=407, medium=201, none=11]`
- `player`: **618/619 (99.8%)** `[high=590, medium=28, none=1]`
- `patch`: **619/619 (100.0%)** `[high=0, medium=619, none=0]`

---

## 4. テスト・Git・境界遵守

- **テスト**: `pytest -v` 実行結果 **29 passed in 1.24s**
- **Git状態**:
  - `channel_candidates_draft.md` の未コミット変更には一切触れず、コミット対象から除外。
  - 更新対象（`site/data/videos.json`, `site/data/videos.js`, `BACKFILL_REPORT.md`）のみをコミットし、`origin/master` へ push 完了。
