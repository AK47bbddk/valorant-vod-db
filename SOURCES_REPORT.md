# Valorant Ranked VOD Search DB — v1.1 ソース方針変更レポート

実施日: 2026-12-02  
指示書: [SPEC-v1.1-sources.md](file:///C:/Users/Aokki/programing/valorant-vod-db/SPEC-v1.1-sources.md)

## 1. チャンネル増減サマリー

- **変更前チャンネル数**: 8ch（`replay_aggregator` 6ch / `streamer_vod` 1ch / `pro_clip` 1ch）
- **除外チャンネル数**: 2ch（計 20本をDBから削除）
- **新規追加チャンネル数**: 8ch（すべて `replay_aggregator`）
- **最終チャンネル数**: **14ch**（すべて `replay_aggregator`）

> `@ValoProReplays` についてはハンドル照合の結果、既存の `Valo Pro Replays`（`UCh7NCnaTPe4aghPmJz4qRRQ`）と同一チャンネルであることを確認したため、重複追加を行わずに既存エントリを維持しました。

### 除外したチャンネル（2ch / 20本削除）

| チャンネル名 | ID | 旧カテゴリ | 削除本数 | 削除理由 |
|---|---|---|---|---|
| `Meiyの切り抜きch【公認】` | `UCK4TL7Of5GqNY0Hy4W-gNnQ` | `pro_clip` | 10 | v1.1方針により `pro_clip` カテゴリを廃止し、切り抜きチャンネルを除外するため |
| `strikerval` | `UCeCg65tIPokGMJ8QL7EvJMw` | `streamer_vod` | 10 | v1.1方針により配信者・選手本人のチャンネルを除外するため |

### 維持した既存チャンネル（6ch / 60本保持）

| チャンネル名 | ID | カテゴリ | DB件数 |
|---|---|---|---|
| `Valorant DAILY` | `UCOR8JcMRg_cFKx0etV5zXBQ` | `replay_aggregator` | 10 |
| `Pro Games Vault` | `UCBAi7A4S68Ko4_mcYPBEMpA` | `replay_aggregator` | 10 |
| `RadiantOnly` | `UCC4dPnuJY4P1zO84UgTswIQ` | `replay_aggregator` | 10 |
| `Observo – Pro POVs` | `UC8ijiXL9tLtSkRfu_tFZNWg` | `replay_aggregator` | 10 |
| `Valo Pro Replays` (`@ValoProReplays`) | `UCh7NCnaTPe4aghPmJz4qRRQ` | `replay_aggregator` | 10 |
| `VALOPIUM` | `UC-nK_RyvYeSikYYhklfLjbQ` | `replay_aggregator` | 10 |

### 新規追加したチャンネル（8ch / 75本収集）

| チャンネル名 | ID | 収集本数 | 選定理由 |
|---|---|---|---|
| `Radiant MVPS` (`@radiantmvps`) | `UCMDPWwB2ktPaNgZHwdAo_HQ` | 10 | 1試合単位のPro #MatchMVPリプレイ投稿、タイトル/サムネに選手・エージェントの手がかりあり |
| `Daily Dose of Radiant` (`@DailyDoseOfRadiant`) | `UCsF_z4z9DKMCFDc8uMWKpow` | 10 | 高頻度の1試合単位Radiant/Pro #MatchMVPリプレイ投稿、サムネにエージェント/マップの手がかりあり |
| `Valorant Pro Vods` (`@ValorantPro_Vods`) | `UCID09EBzwuDjF9BtQ7b7DDA` | 10 | 1試合単位のRadiant Ranked Pro POV投稿、タイトルに選手・エージェント名あり |
| `Elite MVPs VALORANT` (`@EliteMVPS`) | `UCXqxAKJXbTADQLEKm5JL-wg` | 10 | 1試合単位のRadiant Pro POV投稿、タイトルに選手・エージェント名あり |
| `VALORANT Pro Player POVs` (`@VALORANTProPlayerPOVs`) | `UCSLuTlbWckf6IlGOSktI3JQ` | 10 | 1試合単位のPro POVリプレイ投稿、タイトルに選手・エージェント・マップを明記 |
| `Valorant Replays VODs` (`@ValorantReplaysVODs`) | `UCQVBYjWWnEfVwhYt94ladZA` | 5 | 1試合単位のPro Ranked POVリプレイ投稿（チャンネル公開中の全5本を収集） |
| `ONE CLIP MIND` (`@ONECLIPMIND`) | `UCdDpLdQr_q_EQKLhuls5bPw` | 10 | 1試合単位のRadiant Ranked投稿、タイトルに選手・エージェント・マップを明記 |
| `Radiant Vods` (`@RadiantVodsVlr`) | `UCUcLr2-viYPowgFhZLCtpjw` | 10 | 1試合単位のPro/Radiant Ranked VOD投稿、タイトルに選手・エージェント・マップを明記 |

---

## 2. 動画総数の推移

| 項目 | 本数 | 備考 |
|---|---:|---|
| 変更前（v1 Vision反映後） | 80 | 8ch × 10本 |
| 除外した本数 | -20 | `Meiyの切り抜きch【公認】` 10本、`strikerval` 10本 |
| 残存ベース | 60 | 既存6ch分（v1 Vision特定結果を維持） |
| 新規収集した本数 | +75 | 新規8ch分（文字マッチ＋ローカルOCRで特定、未特定22件は `pending_vision.json` に保留） |
| **変更後（最終動画総数）** | **135** | **14ch合計** |

---

## 3. フィールド別特定成功率（最新値: 135本）

| フィールド | 特定数 / 総数 | 成功率 | 内訳（high / medium / none） |
|---|---:|---:|---|
| `agent` | 122 / 135 | **90.4%** | high=94 / medium=28 / none=13 |
| `map` | 112 / 135 | **83.0%** | high=66 / medium=46 / none=23 |
| `player` | 103 / 135 | **76.3%** | high=93 / medium=10 / none=32 |
| `patch` | 135 / 135 | **100.0%** | high=0 / medium=135 / none=0 |

※ 新規収集75本のうち、`agent` または `map` が `unknown` の **22件** は `pending_vision.json` に出力済み（Visionラウンドは次回実施）。

---

## 4. 複数試合動画の分割結果・`start_sec` 対応

- **DBスキーマ**: `videos` テーブルに `start_sec INTEGER`（NULL可）を追加し、既存DBへのマイグレーション処理を実装。
- **分割ロジック**: チャプターまたは概要欄タイムスタンプに複数試合の区切り根拠がある場合のみ `1試合=1エントリ`（`&t=<開始秒>s` 付きURL、`source_evidence.split_evidence` 記録）に分割。ラウンド区切り等の誤分割は抑止。
- **実データ検査結果**:
  - **分割した動画数**: **0本**（新規75本・既存60本の計135本についてチャプターおよび概要欄タイムスタンプを検査した結果、複数試合の区切り根拠を持つ動画は該当なし）
  - **生成された分割エントリ数**: **0件**
  - **根拠なしで分割保留とした動画**: **1本**（`jKd7WDc30EQ` / タイトル: `Hush Masterclasses BACK TO BACK 🔥 Canezerra Keeps Framing Radiant Lobby on Bind` → `source_evidence.multi_match_note` に `複数試合の可能性あり (duration=671s, no match-boundary timestamps)` を記録）
- **Web UI / CLI**: `search_videos`・CLI `search` 出力・Web UIカードに `start_sec` バッジと `&t=<開始秒>s` リンクを反映。

---

## 5. エージェント別件数（最新表: 全135本）

| Agent | 件数 | Agent | 件数 | Agent | 件数 |
|---|---:|---|---:|---|---:|
| Jett | 22 | Skye | 4 | Breach | 0 |
| Hush | 14 | Cypher | 2 | Gekko | 0 |
| Clove | 13 | Sage | 2 | Harbor | 0 |
| unknown | 13 | Sova | 2 | Iso | 0 |
| Neon | 12 | Astra | 1 | Killjoy | 0 |
| Viper | 10 | Brimstone | 1 | Miks | 0 |
| Reyna | 9 | Deadlock | 1 | Tejo | 0 |
| Fade | 7 | KAY/O | 1 | Veto | 0 |
| Chamber | 6 | Omen | 1 | | |
| Phoenix | 6 | Vyse | 1 | | |
| Raze | 5 | Waylay | 1 | | |
| | | Yoru | 1 | | |

---

## 6. テスト実行結果

- コマンド: `pytest -v`
- 結果: **13 passed in 0.57s**
  - `tests/test_collector_split.py`（3件）: チャプター分割、概要欄タイムスタンプ分割、ラウンドチャプター非分割およびタイムスタンプなし複数試合候補の `multi_match_note` 記録
  - `tests/test_db_and_cli.py`（3件）: DB upsert/search/stats、CLI search/stats、`start_sec` スキーママイグレーション・`&t=1845s` URL出力・`delete_channels`
  - `tests/test_dictionaries.py`（4件）: 日英辞書マッチ・単語境界ガード
  - `tests/test_identifier.py`（3件）: パッチ推定・`pending_vision.json` 出力
