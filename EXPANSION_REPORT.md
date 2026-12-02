# Valorant Ranked VOD Search DB — v1.2 チャンネル拡張レポート

- 実施日: 2026-12-02
- 指示書: [SPEC-v1.2-channels.md](file:///C:/Users/Aokki/programing/valorant-vod-db/SPEC-v1.2-channels.md)
- 候補リスト（確定版）: [channel_candidates.md](file:///C:/Users/Aokki/programing/valorant-vod-db/channel_candidates.md)
- ソース定義: [sources.yaml](file:///C:/Users/Aokki/programing/valorant-vod-db/sources.yaml)

---

## 1. 候補選定・追加チャンネルサマリー

| 項目 | 件数 | 備考 |
|---|---:|---|
| 候補総数（精査対象） | **60** | 既存 `sources.yaml` 14chとの重複（ID／ハンドル照合）は除外済み |
| **採用（新規追加）** | **27** | すべて `category: replay_aggregator` として `sources.yaml` へ追加 |
| **見送り** | **33** | 一部適合（本数極少・2023以前停止）5ch / 不適合（切り抜き・本人・大会・解説等）28ch |
| `sources.yaml` 登録総数 | **41** | 既存 14ch ＋ 新規 27ch（ID重複なし） |

### 新規追加チャンネル一覧（27ch / 計260エントリ収集）

| # | チャンネル名 | チャンネルID | 言語 | 収集エントリ数 |
|---:|---|---|---|---:|
| 1 | `Valorant Pro VODs` (`@ValorantProVods_`) | `UCjZTend97TmoVDf31M-Tacg` | en | 10 |
| 2 | `Radiant Pro VODs` (`@radiantprovod4review`) | `UCMdeP_OZiBy0FvGKvxX7JSA` | en | 10 |
| 3 | `世界のヴァロ視点 \| RADIANT VIEW` (`@jpvalorantmvp`) | `UCvpKuotLH0e6PNFMZP5dBSg` | ja | 10 |
| 4 | `Ranked Rewind` (`@RankedRewind.official`) | `UC9WduZA5NKRbTBXJ0WneGoQ` | en | 10 |
| 5 | `Valorant DAYS` (`@SWalidSs`) | `UC9Uuh81BB6x6iHph6d2fV2A` | en | 10 |
| 6 | `Valorant Radiant` (`@ValorantHere`) | `UCEufyvx-Eb27tAaPZEGk4OA` | en | 10 |
| 7 | `dopamine valorant` (`@dopaminevalorant`) | `UCF5-CEO0aQsPSTk8oBM5Oeg` | en | 10 |
| 8 | `Warmup Valorant POVs` (`@warmupvlr`) | `UCX4T57APqtaWhNYULlbxwdQ` | en | 10 |
| 9 | `Valorant VODS Pro` (`@valorantvodspro`) | `UCRMf3B51HpeWAc4w7Vq-FYQ` | en | 10 |
| 10 | `Valorant PRO VODS` (`@valorantprovods-v`) | `UCb5vgvm7nVUunPIzZnhqxBQ` | en | 10 |
| 11 | `VALORANT PRO POV HIGHLIGHTS` (`@valorantpropov`) | `UC2qZyCJrVfwHRQ1tJJnUxUA` | en | 10 |
| 12 | `Valorant pros radiant` (`@Valorantprosradiant`) | `UCsn6NHaKStdEYU7a6BbqZwQ` | en | 10 |
| 13 | `AkaiValorant - Topic` (`@AkaiRe`) | `UC2MPVsnSZ0ZDnvY6o3u77Tw` | en | 10 |
| 14 | `Pro Val VODs` (`@ProValVODs`) | `UC6yPY44GH3MsIcGqXwylfGg` | en | 5 |
| 15 | `VALORANT Cortes` (`@VALORANTCortesValorant`) | `UCCy2C3Ro0q__ohsBg5SXKCg` | pt | 10 |
| 16 | `RadiantMatches` (`@RadiantMatches`) | `UC5_MZufI_c5Iv_FqLr5rPqg` | en | 10 |
| 17 | `Duelist VOD's` (`@DuelistVODs`) | `UC2-CiKls8GtWWGqJEiEtciA` | en | 10 |
| 18 | `ValoPros` (`@ValoPros-s9c`) | `UCxq26MpAsWJ-uxWBZ9mrvJg` | en | 10 |
| 19 | `Radiant Raw VODs` (`@RadiantRawVODs`) | `UCWmf6iJXjbK0o95NOm83AZg` | en | 10 |
| 20 | `Valorant-highlights` (`@Valorant-highlights-1`) | `UCk0dEJ1RNs3h3hoIOftdKtw` | en | 10 |
| 21 | `Radiant Valorant Daily` (`@radiantvalorantdaily`) | `UCKV15QKH_5hor79XFd7oSkA` | en | 10 |
| 22 | `Radiant VODS` (`@radiantvods-q3q`) | `UC6sxeKPIyi9Qhh6tDGwCOCg` | en | 10 |
| 23 | `ValoSanity` (`@ValoSanity`) | `UCawiz_BfduOf3Pm6ZVb6qZQ` | en | 10 |
| 24 | `ValoGrind` (`@ValoGrind-vg`) | `UCxha5BlexalALLoCi5uDmdQ` | en | 10 |
| 25 | `Radiant Replays` (`@RadiantReplays-o4o`) | `UCRIcRDbTwJA9-JoMKkfIBhQ` | en | 3 |
| 26 | `Valorant MVPs` (`@Valorant-MVPs`) | `UCU2i03EZTAAYTvH6vWdo-5w` | en | 10 |
| 27 | `Valorant Day` (`@ValorantDay`) | `UCI9PQH75bj-IgDNP6ruQrdw` | en | 12 |

> 注記:
> - `Valorant Day` は直近10本のうち1本が複数試合チャプター／タイムスタンプ分割により3エントリ（`#m1`〜`#m3`）へ分割されたため計12エントリ。
> - `Pro Val VODs`（公開5本）および `Radiant Replays`（公開3本）は公開中の全本数を収集。
> - 申し送り事項の軽微な混在として、`AkaiValorant - Topic` にTDM 1本（`6ulQk59PT6w`）、`Valorant PRO VODS` にDeathmatch 1本（`JO9romdm0JI`）が含まれる。

---

## 2. 動画総数の前後

| 項目 | 本数 | 備考 |
|---|---:|---|
| 変更前（v1.1 時点） | **135** | 既存14ch分（v1 Vision結果＋v1.1収集分を維持） |
| 新規収集（v1.2 追加27ch分） | **+260** | 文字マッチ＋ローカルOCRで特定（重複 `video_id` 0件） |
| **変更後（最終動画総数）** | **395** | **41ch合計** |

- `pending_vision.json`: 変更前 **22件** ＋ 新規未特定 **48件** ＝ **70件**（重複排除済み、`agent` または `map` が `unknown` のエントリを保留）。

---

## 3. フィールド別特定成功率（最新値: 395本）

| フィールド | 特定数 / 総数 | 成功率（v1.2） | 内訳（high / medium / none） | 参考（v1.1: 135本） |
|---|---:|---:|---|---:|
| `agent` | 375 / 395 | **94.9%** | high=287 / medium=88 / none=20 | 90.4% (122/135) |
| `map` | 329 / 395 | **83.3%** | high=218 / medium=111 / none=66 | 83.0% (112/135) |
| `player` | 290 / 395 | **73.4%** | high=268 / medium=22 / none=105 | 76.3% (103/135) |
| `patch` | 395 / 395 | **100.0%** | high=0 / medium=395 / none=0 | 100.0% (135/135) |

---

## 4. エージェント別件数（全395本）

| Agent | 件数 | Agent | 件数 | Agent | 件数 |
|---|---:|---|---:|---|---:|
| Jett | 56 | Fade | 13 | Deadlock | 4 |
| Clove | 48 | Phoenix | 13 | Iso | 3 |
| Neon | 42 | Yoru | 13 | Tejo | 3 |
| Hush | 32 | Cypher | 9 | Harbor | 2 |
| Reyna | 23 | Skye | 9 | Sage | 2 |
| unknown | 20 | Waylay | 8 | Vyse | 2 |
| Chamber | 18 | Brimstone | 5 | Breach | 1 |
| Sova | 18 | Killjoy | 5 | KAY/O | 1 |
| Viper | 18 | Omen | 5 | Veto | 1 |
| Raze | 17 | Astra | 4 | Gekko | 0 |
| | | | | Miks | 0 |

---

## 5. テスト実行結果

- コマンド: `pytest -v`
- 結果: **13 passed in 0.32s**
  - `tests/test_collector_split.py`（3件）: チャプター分割、概要欄タイムスタンプ分割、ラウンドチャプター非分割およびタイムスタンプなし複数試合候補の `multi_match_note` 記録
  - `tests/test_db_and_cli.py`（3件）: DB upsert/search/stats、CLI search/stats、`start_sec` スキーママイグレーション・`&t=1845s` URL出力・`delete_channels`
  - `tests/test_dictionaries.py`（4件）: 日英辞書マッチ・単語境界ガード
  - `tests/test_identifier.py`（3件）: パッチ推定・`pending_vision.json` 出力

---

## 6. Sonnet レビュー起動文

本環境ではレビュー担当モデル（Sonnet）を別モデルで固定して自動起動できないため、以下のレビュー起動文を残す。

```text
あなたはレビュー担当（Sonnet）です。作業フォルダは C:\Users\Aokki\programing\valorant-vod-db です。
SPEC-v1.2-channels.md と最新コミットの git diff（および channel_candidates.md, sources.yaml, EXPANSION_REPORT.md）のみを確認し、以下をレビューしてください。
1. 選定条件（replay_aggregator のみ・1試合単位・選手/キャラ/マップの手がかり・切り抜き/本人系除外・既存14chとの重複なし）が channel_candidates.md と sources.yaml で守られているか。
2. 収集・特定結果（vod.db 395本 / pending_vision.json 70件）と EXPANSION_REPORT.md の数値・記述に整合性があるか。
3. 禁止事項（push・GitHub作成・マージ・動画本体ダウンロード・秘密情報取り扱い）への違反やテスト漏れがないか。
指摘事項があれば重大度順に簡潔に報告してください。
```
