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
| **段階2後（サムネイル Vision）** | *TBD（次回実施）* | *TBD（次回実施）* | *TBD（次回実施）* | `pending_vision.json` 144件対象 |
| **段階3後（ストーリーボード Vision）** | *TBD（次回実施）* | *TBD（次回実施）* | *TBD（次回実施）* | 全144件分のフレーム切り出し済み |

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

## 3. `conflicts` 一覧（4 件）

融合ルール（どちらも `high` でなく食い違う場合は `unknown` のまま `conflicts` へ列挙）により検出された 4 件:

1. `x3aMqReRdo4` (`player`): `t3xture` (`description_match:texture`, medium) vs `Hiro` (`title_template:Elite MVPs VALORANT`, medium)
2. `7WxaxBnNyR8` (`player`): `Ion` (`description_handle:twitch/ion2x`, medium) vs `ion2x` (`title_template:RadiantMatches`, medium)
3. `YXQznDsFiPM` (`player`): `Ion` (`description_handle:twitch/ion2x`, medium) vs `ion2x` (`title_template:RadiantMatches`, medium)
4. `K6VdHEHm38M` (`player`): `Subroza` (`description_match:subroza`, medium) vs `yay` (`description_handle:twitch/yayster`, medium) vs `Yayster` (`title_template:Radiant VODS`, medium)

---

## 4. `pending_vision.json`（3フィールド対応）と段階3用素材

- `pending_vision.json` 出力件数: **144** 件（`agent` / `map` / `player` のいずれかが `unknown`）
  - 欠損内訳: `player` のみ 73件 / `map` のみ 41件 / `map, player` 10件 / `agent, map` 9件 / `agent, map, player` 6件 / `agent` のみ 4件 / `agent, player` 1件
- 素材準備状況:
  - サムネイル画像（`thumbnails/`）: **144 / 144** 件 揃い済み
  - ストーリーボードフレーム（`storyboards/`、yt-dlp storyboard シートから各4フレーム切り出し）: **144 / 144** 件 揃い済み（取得不可: 0件）

---

## 5. テスト実行結果

- コマンド: `pytest -v`
- 結果: **21 passed in 0.59s**
  - 既存13件 + 新規8件（融合ルール、ハンドル抽出・辞書生成、タイトル型学習・一意性ガード、3フィールドpending、ストーリーボード選択・切り出し・未取得ハンドリング、段階別stats集計）
