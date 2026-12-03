# Valorant ランクVOD検索DB — v2.3 エージェント誤認 全件監査レポート

実施日: 2026-12-03 JST  
仕様書: `C:\Users\Aokki\voddb_audit_dispatch\SPEC-v2.3-audit.md`  
開始時点コミット: `bbd56ac` (`docs: add v2.4 slow backfill report`)  

---

## 1. 開始時・終了時の実測サマリー

| 項目 | 開始時（実測） | 終了時（実測） | 変化 |
|---|---:|---:|---:|
| **DB総数 (`vod.db`)** | 1,220件 | 1,220件 | ±0件 |
| **公開JSON件数 (`site/data/videos.json`)** | 1,051件 | **1,052件** | **+1件** |
| **agent 特定率 (`vod-db stats`)** | 1,199/1,220 (98.3%) | **1,201/1,220 (98.4%)** | **+2件** (`+0.1pt`) |
| **Viper ラベル件数** | 47件 | **42件** | **-5件**（21件除去・16件新規流入） |
| **Clove ラベル件数** | 112件 | **150件** | **+38件** |
| **Chamber ラベル件数** | 79件 | **88件** | **+9件** |
| **未コミットファイル (`channel_candidates_draft.md`)** | modified | modified（未接触・コミット除外） | — |

---

## 2. Viper ラベル全件検証（最優先）

- **Viper ラベル総件数**: **47件**
- **検証した件数**: **47件**（全件サムネイルVisionでブラインド再判定。うち既存ストーリーボードキャッシュがあったもの・追加取得分3件はストーリーボードでも確認）
- **誤認確定の件数**: **21件**（誤認率 44.7%、正当 26件）
- **要確認（未確定）**: **0件**（47件すべて高確度で決着）
- **誤認の内訳（本当は何だったか）**:
  - **Clove**: **14件**
  - **Chamber**: **4件**
  - **Reyna**: **2件**
  - **Neon**: **1件**

### Viper 誤認確定 21件一覧

| video_id | 再判定 | 旧evidence（原因段階） | 視覚根拠 |
|---|---|---|---|
| `-CrFQ1Nh2Ho` | **Chamber** | `description_match (viper)` | Chamber icon top-right + Chamber HUD bottom-center |
| `1RtLLw59d20` | **Chamber** | `description_match (viper)` | Chamber portrait left + Chamber HUD bottom-center |
| `2-uhh_M5x6A` | **Clove** | `description_match (viper)` | Clove icon top-right + Clove HUD |
| `6l5ok-OIDBU` | **Clove** | `description_match (viper)` | Clove icon top-right + Clove HUD bottom-center |
| `BNB2AqAfAQI` | **Clove** | `description_match (viper)` | Storyboard: Clove Ruse map + Clove HUD |
| `C0eIGCnHbT4` | **Clove** | `description_match (viper)` | Clove portrait left + Clove HUD bottom-center |
| `FOb1BS607LA` | **Clove** | `description_match (viper)` | Clove icon top-right + Clove HUD |
| `Kx-wXd8-IdU` | **Chamber** | `description_match (viper)` | Chamber portrait left + Chamber HUD |
| `QQYOwi-Wt0E` | **Reyna** | `title_match (viper)` | Reyna Leer + Reyna HUD bottom-center |
| `RTG8kwE9z1E` | **Neon** | `description_match (viper)` | Neon icon top-right + Neon HUD |
| `TDXOYlg9oC8` | **Clove** | `description_match (viper)` | Clove icon + portrait + Clove HUD |
| `TGI2gJjyvcs` | **Clove** | `description_match (viper)` | Clove icon top-right + Clove HUD bottom-center |
| `VOvo0-5eu1c` | **Clove** | `description_match (viper)` | Storyboard: Clove Ruse map + Clove HUD |
| `Zewzvn3Unjo` | **Reyna** | `title_match (viper)` | Reyna HUD bottom-center |
| `dbSwTD9Olbs` | **Clove** | `description_match (viper)` | Clove icon top-right + Clove HUD |
| `hSga-oBHHMw` | **Clove** | `description_match (viper)` | Clove portrait left + Clove HUD bottom-center |
| `jv6ALueakbs` | **Clove** | `description_match (viper)` | Storyboard: Clove HUD bottom-center |
| `kd5mX0TkYS4` | **Clove** | `description_match (viper)` | Clove icon top-right + Clove HUD bottom-center |
| `ltyDTyA5O_k` | **Clove** | `description_match (viper)` | Clove icon top-right + portrait + Clove HUD |
| `sH9vdDYKes0` | **Clove** | `description_match (viper)` | Clove icon top-right + Clove HUD |
| `yCNhDKZ3aOE` | **Chamber** | `description_match (viper)` | Chamber icon top-right + Chamber HUD |

---

## 3. 全体照合・混同行列・系統的混同の有無

- **全体の照合件数**: **1,220件**（全件サムネイル取得済み・ブラインドVision実施。初期480×270シートで食い違いが出た234件は960×540高解像度シートで全件再検証し、さらにストーリーボードあり37件を確認）
- **最終的な食い違い件数**: **175件**（14.3%）
  - うち高確度で誤認確定（DB修正対象）: **165件**（Viper 21件 + Viper以外 144件）
  - うち確度低・材料不足（要確認リストとして未修正）: **10件**（全て Viper 以外）

### 混同行列（現在のラベル × 再判定の結果）

| 現在のラベル | 総数 | 一致 | 食い違い | 再判定結果の内訳（件数） |
|---|---:|---:|---:|---|
| Astra | 8 | 7 | 1 | Chamber: 1 |
| Breach | 1 | 0 | 1 | Cypher: 1 |
| Brimstone | 8 | 8 | 0 | — |
| Chamber | 79 | 69 | 10 | Clove: 2, unknown: 2, Astra: 1, Jett: 1, Omen: 1, Skye: 1, Vyse: 1, Waylay: 1 |
| Clove | 112 | 107 | 5 | Fade: 1, Neon: 1, Reyna: 1, Sage: 1, unknown: 1 |
| Cypher | 32 | 30 | 2 | Brimstone: 1, Viper: 1 |
| Deadlock | 6 | 6 | 0 | — |
| Fade | 32 | 20 | 12 | Clove: 4, Chamber: 2, Omen: 2, Iso: 1, Jett: 1, Skye: 1, Waylay: 1 |
| Harbor | 8 | 6 | 2 | Viper: 1, Vyse: 1 |
| Hush | 119 | 99 | 20 | Clove: 5, Omen: 5, Chamber: 3, Viper: 2, Fade: 1, Miks: 1, Reyna: 1, Vyse: 1, Waylay: 1 |
| Iso | 24 | 17 | 7 | Clove: 2, Cypher: 1, Fade: 1, Omen: 1, Viper: 1, unknown: 1 |
| Jett | 167 | 157 | 10 | unknown: 4, Clove: 2, Viper: 2, Chamber: 1, Cypher: 1 |
| KAY/O | 1 | 1 | 0 | — |
| Killjoy | 16 | 11 | 5 | Viper: 2, Clove: 1, Jett: 1, KAY/O: 1 |
| Miks | 2 | 0 | 2 | Clove: 1, Waylay: 1 |
| Neon | 118 | 112 | 6 | Harbor: 2, Clove: 1, Jett: 1, Raze: 1, Tejo: 1 |
| Omen | 16 | 12 | 4 | Raze: 1, Reyna: 1, Sova: 1, Yoru: 1 |
| Phoenix | 53 | 48 | 5 | Hush: 2, Chamber: 1, Jett: 1, Yoru: 1 |
| Raze | 70 | 59 | 11 | Clove: 3, Skye: 2, Jett: 1, Killjoy: 1, Sova: 1, Tejo: 1, Vyse: 1, Yoru: 1 |
| Reyna | 91 | 80 | 11 | Clove: 4, Cypher: 1, Fade: 1, Iso: 1, Omen: 1, Sova: 1, Viper: 1, Waylay: 1 |
| Sage | 11 | 8 | 3 | Clove: 1, Raze: 1, Skye: 1 |
| Skye | 23 | 21 | 2 | Chamber: 1, Viper: 1 |
| Sova | 44 | 33 | 11 | Viper: 5, Fade: 3, Reyna: 2, unknown: 1 |
| Tejo | 7 | 4 | 3 | Chamber: 2, Waylay: 1 |
| Veto | 5 | 0 | 5 | Harbor: 2, Chamber: 1, Phoenix: 1, Tejo: 1 |
| Viper | 47 | 26 | 21 | Clove: 14, Chamber: 4, Reyna: 2, Neon: 1 |
| Vyse | 7 | 5 | 2 | Cypher: 1, unknown: 1 |
| Waylay | 37 | 33 | 4 | Clove: 1, Omen: 1, Phoenix: 1, Sova: 1 |
| Yoru | 55 | 47 | 8 | Jett: 2, Omen: 2, Astra: 1, Neon: 1, Phoenix: 1, Sova: 1 |
| unknown | 21 | 19 | 2 | Chamber: 1, Clove: 1 |

### Viper 以外で見つかった系統的な混同

1. **Clove への過少判定（各エージェント → Clove）**:
   - Viper 以外でも `Hush → Clove` (5件), `Fade → Clove` (4件), `Reyna → Clove` (4件), `Raze → Clove` (3件), `Chamber → Clove` (2件), `Iso → Clove` (2件), `Jett → Clove` (2件) 等、多数のキャラクターが Clove を誤って他キャラに分類されていた（計26件、Viper 14件と合わせると40件が Clove の取り逃し）。主な原因は配信タイトル・概要欄の誤記・テンプレート流用。
2. **Hush / Veto / Fade のタイトル誤認**:
   - `Hush` は 119件中 20件が誤認（`Hush → Clove` 5, `Hush → Omen` 5, `Hush → Chamber` 3 等）。
   - `Veto` は 5件全件が誤認（`Veto → Harbor` 2, `Chamber` 1, `Phoenix` 1, `Tejo` 1）。
   - `Fade` は 32件中 12件が誤認（`Fade → Clove` 4, `Chamber` 2, `Omen` 2 等）。
   - 配信タイトルに別エージェント名や定型句（例: `SATO HUSH ...`, `VETO PRO POV`, `... Fade Gameplay`）が記載されているが、実際のゲームプレイHUDは別エージェントであるケースが多数確認された。
3. **Sova → Viper (5件)**:
   - `Sova` と判定された動画のうち 5件が実際には `Viper` だった（うち3件は `bS070FtGV_0#m1..m3` の分割動画）。

---

## 4. 原因の切り分け（段階別の誤認件数）

誤認確定 **165件** について、元の `source_evidence["agent"]` から段階を特定した結果:

| 段階 | 全体 (165件) | 割合 | Viperのみ (21件) |
|---|---:|---:|---:|
| **文字段階 (`text`)** | **144件** | **87.3%** | **21件** |
| **サムネイルVision (`thumbnail_vision`)** | **19件** | **11.5%** | **0件** |
| **ストーリーボード (`storyboard`)** | **0件** | **0.0%** | **0件** |
| **未特定 (`unknown` からの新規救済)** | **2件** | **1.2%** | **0件** |

### 文字段階（144件）のマッチ内訳

- **`title_match`（タイトル一致）**: **112件**
  - 主な誤認語: `hush` (16), `fade` (12), `sova` (9), `raze` (9), `yoru` (8), `iso` (6), `reyna` (6), `killjoy` (5), `neon` (5), `chamber` (4), `veto` (4), `jett` (4), `omen` (3), `viper` (2), その他 (19)
  - 原因: 配信者・切り抜きチャンネルによるタイトル誤記、前動画タイトルの流用、または別キャラ言及。
- **`description_match`（概要欄一致）**: **26件**
  - 主な誤認語: **`viper` (19)**, `phoenix` (3), `jett` (1), `raze` (1), `sage` (1), `skye` (1)
  - 原因: 概要欄の定型文・機材表記（例: マウス `Viper` や過去タグのテンプレ残置）に引っかかり、特に `Viper` 誤認 21件中 **19件** がこの `description_match (viper)` だった。
- **`thumbnail_ocr`（サムネOCR一致）**: **6件**
  - `chamber` (1), `hush` (1), `killjoy` (1), `omen` (1), `raze` (1), `sova` (1)

---

## 5. 修正した件数・video_id一覧 と 要確認リスト

- **DB修正件数**: **165件**（すべて高確度で誤認確定したもののみ `agent`・`confidence_json['agent']`・`source_evidence` を更新）

### 修正した全165件一覧（`video_id`: 旧 → 新）

`-6JRJ7zyPNY` (Miks→Waylay), `-CrFQ1Nh2Ho` (Viper→Chamber), `-WeH467A0CM` (Omen→Yoru), `-ZxRh9ARB30` (Killjoy→KAY/O), `-ucbiylMmTg` (Fade→Clove), `1486XKNI-ak` (Raze→Clove), `1M1ULxkNuKQ` (Iso→Clove), `1RtLLw59d20` (Viper→Chamber), `1Z21MJFCgdg` (Chamber→Skye), `1el8OxfK_Io` (Chamber→Vyse), `2-uhh_M5x6A` (Viper→Clove), `2AHWMTZ71Jg` (Neon→Harbor), `2AZNPcJgsWA` (Phoenix→Yoru), `2q4RyLCNM_g` (Fade→Chamber), `3_y01RXFQi4` (Veto→Tejo), `3emlpLccqsg` (Omen→Raze), `4YDcK7xAfOI` (Sage→Raze), `4ra06XU1yGc` (Cypher→Brimstone), `52T8OwU-pX8` (Vyse→Cypher), `5Wj0SyIAbIM` (Sova→Viper), `5zAYPvzpC-o` (Chamber→Waylay), `6WxT4n4Evb4` (Sova→Reyna), `6l5ok-OIDBU` (Viper→Clove), `6m4Ts-1MMPo` (Raze→Clove), `9L2iD09U8ws` (Cypher→Viper), `A7rhDaxgQ00` (Harbor→Vyse), `A840UM44Cv8` (Skye→Viper), `AlioNnliMqY` (Yoru→Jett), `B0XQ0RNP3T0` (Sova→Viper), `BEDL1rxI3LI` (Hush→Omen), `BL_7xuU7KNM` (Veto→Harbor), `BNB2AqAfAQI` (Viper→Clove), `BlhdWQ6SYVw` (Killjoy→Viper), `Bt5aGlEVH0E` (Sova→Fade), `C0eIGCnHbT4` (Viper→Clove), `D9iY3XtKgvE` (Chamber→Clove), `EEu7UqicynA` (Hush→Chamber), `EaH9RpL7xyA` (Iso→Omen), `Ebhyg0SL88Y` (Reyna→Viper), `FEBt2QHDlgU` (Phoenix→Hush), `FNhLq8MmHVI` (unknown→Clove), `FOb1BS607LA` (Viper→Clove), `FOpz_pEltmg` (Yoru→Phoenix), `GO7QAKZ12XU` (Jett→Viper), `HAwGnqO8Oew` (Sage→Clove), `HJw2_NVpBD4` (Astra→Chamber), `HO3jtOB2Jow` (Breach→Cypher), `J57f0lf16PE` (Neon→Harbor), `J8Upy_XG6DY` (Clove→Fade), `JGCBnIdh530` (Chamber→Astra), `JIlv7nlPr3w` (Phoenix→Hush), `JtGSTPcExfA` (Sova→Reyna), `KbWJyPKzxTU` (Clove→Neon), `Kx-wXd8-IdU` (Viper→Chamber), `LUSBqp2buWs` (Sova→Fade), `Lxw89iL0Cv0` (Reyna→Clove), `M1JXL8s9otE` (Iso→Clove), `M22aloPpuYE` (Hush→Omen), `MLSYCHJrIbc` (unknown→Chamber), `MUF7FLhfwjY` (Chamber→Jett), `MbHQz-86l2M` (Hush→Waylay), `N0T2byY05QA` (Hush→Clove), `NmXhS8ze_sI` (Fade→Clove), `O4D3O0EYQL8` (Tejo→Chamber), `OH-OsHey7bw` (Yoru→Omen), `OIZZ70g80D8` (Hush→Clove), `PVbOQf75pJs` (Killjoy→Viper), `Q3JHAOMqD7I` (Hush→Vyse), `Q6PvDLm5WXA` (Jett→Chamber), `QQYOwi-Wt0E` (Viper→Reyna), `Qm67IljMGcQ` (Skye→Chamber), `QmnuIWdExXo` (Raze→Sova), `QofznU4K2YI` (Hush→Omen), `QqsdnWQLXW0` (Harbor→Viper), `QrdvBTB6F4U` (Hush→Viper), `Qusxp-RTzmM` (Yoru→Omen), `RTG8kwE9z1E` (Viper→Neon), `S3838Bxxh_U` (Fade→Omen), `SEHE9ikxGac` (Fade→Waylay), `Sg7ZSGfu4wY` (Waylay→Omen), `T6DGyIHJIDs` (Fade→Iso), `TDXOYlg9oC8` (Viper→Clove), `TDeHm6qz9p8` (Hush→Miks), `TGI2gJjyvcs` (Viper→Clove), `TzOnRpH3sCk` (Neon→Jett), `VOvo0-5eu1c` (Viper→Clove), `Ve3x7SVoAf0` (Reyna→Clove), `VvfLmvayQvA` (Tejo→Waylay), `WC2keqjeOeE` (Hush→Omen), `Wgbg1yoCOiU` (Yoru→Astra), `WwjuPoxJ2OY` (Reyna→Clove), `X-U6GFYUP_Y` (Raze→Jett), `XA0XGHjw8_I` (Waylay→Clove), `XW-9kCh8lpI` (Reyna→Cypher), `Xj5Ijfk_XFo` (Phoenix→Jett), `XmKZjD2eBF4` (Hush→Clove), `YBzY5qT8z0c` (Yoru→Sova), `YHaUmyigy5s` (Raze→Skye), `YuJGaHz7bto` (Fade→Clove), `ZCfs1_xJWO4` (Reyna→Iso), `ZcOFHKgSJT0` (Hush→Viper), `Zewzvn3Unjo` (Viper→Reyna), `_CxuCXPxhK4` (Hush→Clove), `_JRVqdCvBnU` (Miks→Clove), `a5dBXgAKdnI` (Reyna→Clove), `aAF7xEw_RlA` (Raze→Tejo), `aNQ3dKSWmUw` (Clove→Sage), `aciLIjeE_Ks` (Raze→Yoru), `b0Lw5VjvAh8` (Veto→Chamber), `bF_l_ZHQybw` (Raze→Vyse), `bS070FtGV_0#m1` (Sova→Viper), `bS070FtGV_0#m2` (Sova→Viper), `bS070FtGV_0#m3` (Sova→Viper), `cGtq29op_rY` (Veto→Phoenix), `cVar6MKb_jc` (Fade→Skye), `dbSwTD9Olbs` (Viper→Clove), `eB1TvvLmbgg` (Fade→Jett), `fAPsM1a3NFg` (Jett→Clove), `fNGdFEtxGo8` (Raze→Skye), `fQ-5X-e5TAU` (Waylay→Sova), `fWzKZTDoN1M` (Iso→Viper), `gh4t-k2BXUI` (Chamber→Clove), `h970QZQWvBQ` (Hush→Chamber), `hSga-oBHHMw` (Viper→Clove), `hXKGkK0fEuA` (Waylay→Phoenix), `hwdiAZt_i_8` (Killjoy→Clove), `iRq4m7vQsqQ` (Sage→Skye), `jhwbfEe9JCY` (Killjoy→Jett), `jv6ALueakbs` (Viper→Clove), `kJZM0-yx0pE` (Phoenix→Chamber), `kZ9ze2opcGw` (Raze→Clove), `k_pCjHtonEE` (Neon→Tejo), `kd5mX0TkYS4` (Viper→Clove), `kfuYpd-B9nE#m2` (Yoru→Neon), `l3xwyBbN21k` (Hush→Clove), `ltyDTyA5O_k` (Viper→Clove), `m41_phKwTZQ` (Jett→Clove), `nLJ9FHh9qWs` (Neon→Raze), `nzhmvZUwUv8` (Reyna→Sova), `oNFNAO8djKc` (Iso→Cypher), `obefO6foKVk` (Hush→Fade), `p7ES7RR3QT0` (Fade→Chamber), `pPrZ8M3ed4k` (Veto→Harbor), `qHlE1w7t0VU` (Reyna→Waylay), `qQ-GiN3zOZw` (Clove→Reyna), `qaI5qrvItgM` (Fade→Clove), `qpVY4A8U39k` (Jett→Viper), `sH9vdDYKes0` (Viper→Clove), `uSlWfvkgBEA` (Omen→Reyna), `ufl8bJiOP4g` (Iso→Fade), `uh4vXMmoopw` (Hush→Chamber), `uuDwIdNUpgw` (Tejo→Chamber), `v8ESJIL64iQ` (Jett→Cypher), `vvPY9VSCSBY` (Neon→Clove), `w6GbAoFXaR8` (Hush→Reyna), `wQV8EN1whB0` (Omen→Sova), `wenumpccqEI` (Fade→Omen), `x8pYwUuRyaI` (Raze→Killjoy), `xIXXhkqrm1c` (Reyna→Fade), `xkqN_IZyQXw` (Hush→Omen), `xxr85gYwv-k` (Chamber→Omen), `yCNhDKZ3aOE` (Viper→Chamber), `yXoh5kCy3iw` (Yoru→Jett), `ydmtzZ99aag` (Reyna→Omen), `zz3gxOtbsn0` (Sova→Fade)

### 要確認リスト（10件・未修正）

| video_id | 現在のラベル | 再判定候補 | 確度 | 理由 |
|---|---|---|---|---|
| `EMQh_TR_uEk` | Jett | unknown | low | HUD abilities partially obscured / unclear |
| `OghwfyraYuY` | Jett | unknown | low | Player dead spectating Sova (SWITCH PLAYER); own agent unclear |
| `T0L6_ewZ6R0` | Chamber | unknown | low | Player dead spectating Fade (SWITCH PLAYER); own agent unclear |
| `ZGqhp3yICSk` | Chamber | unknown | low | Player dead (COMBAT REPORT); own agent unclear |
| `caEG73nRxzo` | Clove | unknown | none | Matchup graphic without single POV agent |
| `esU9mqJT4Yg` | Vyse | unknown | low | Player dead spectating MASARU M MUTE (SWITCH PLAYER); own agent unclear |
| `i0G5mgjiGiI` | Jett | unknown | low | Player dead spectating JaxJabs (SWITCH PLAYER); own agent unclear |
| `iOih5MCGyAE` | Sova | unknown | low | Player dead spectating karful (SWITCH PLAYER); own agent unclear |
| `rbKw09q9ZPU` | Iso | unknown | low | Player dead spectating Kouf (SWITCH PLAYER); own agent unclear |
| `xAy5Y8E64eo` | Jett | unknown | low | Player dead spectating Dream (SWITCH PLAYER); own agent unclear |

---

## 6. ストーリーボード取得の打ち切り・未実施一覧

- **実施状況**: 食い違い180件のうち、既存キャッシュ36件＋新規取得1件（`VOvo0-5eu1c`）の計 **37件** をストーリーボードで検証。
- **打ち切り理由**: 2件目 `TGI2gJjyvcs` の `yt-dlp --skip-download --dump-json` で anti-bot 応答を検出したため、ルールに基づき即座にストーリーボード取得を打ち切り（回避・バイパスなし）。
- **未実施件数**: **143件**（上記要確認リスト10件のうちキャッシュがなかった9件を含む）。サムネイルVision（960×540高解像度再確認含む）で高確度と判定したものはサムネイル根拠のみで確定し、材料不足の10件は要確認リストとして残置した。

<details>
<summary>ストーリーボード未実施 143件の video_id 一覧</summary>

`TGI2gJjyvcs`, `kd5mX0TkYS4`, `6l5ok-OIDBU`, `SEHE9ikxGac`, `T6DGyIHJIDs`, `2q4RyLCNM_g`, `hXKGkK0fEuA`, `l3xwyBbN21k`, `KbWJyPKzxTU`, `jhwbfEe9JCY`, `pPrZ8M3ed4k`, `Ve3x7SVoAf0`, `m41_phKwTZQ`, `NmXhS8ze_sI`, `yXoh5kCy3iw`, `1Z21MJFCgdg`, `LUSBqp2buWs`, `T0L6_ewZ6R0`, `WC2keqjeOeE`, `_CxuCXPxhK4`, `JGCBnIdh530`, `-CrFQ1Nh2Ho`, `ltyDTyA5O_k`, `GO7QAKZ12XU`, `caEG73nRxzo`, `A7rhDaxgQ00`, `WwjuPoxJ2OY`, `xAy5Y8E64eo`, `M22aloPpuYE`, `3_y01RXFQi4`, `QrdvBTB6F4U`, `qpVY4A8U39k`, `p7ES7RR3QT0`, `2AHWMTZ71Jg`, `Sg7ZSGfu4wY`, `Lxw89iL0Cv0`, `Wgbg1yoCOiU`, `MbHQz-86l2M`, `EEu7UqicynA`, `nzhmvZUwUv8`, `J57f0lf16PE`, `Kx-wXd8-IdU`, `MUF7FLhfwjY`, `fQ-5X-e5TAU`, `1el8OxfK_Io`, `qHlE1w7t0VU`, `2-uhh_M5x6A`, `dbSwTD9Olbs`, `yCNhDKZ3aOE`, `FOb1BS607LA`, `sH9vdDYKes0`, `C0eIGCnHbT4`, `hSga-oBHHMw`, `ZCfs1_xJWO4`, `1RtLLw59d20`, `Zewzvn3Unjo`, `iOih5MCGyAE`, `-ZxRh9ARB30`, `A840UM44Cv8`, `EaH9RpL7xyA`, `xkqN_IZyQXw`, `TDeHm6qz9p8`, `Q3JHAOMqD7I`, `i0G5mgjiGiI`, `S3838Bxxh_U`, `oNFNAO8djKc`, `b0Lw5VjvAh8`, `PVbOQf75pJs`, `TzOnRpH3sCk`, `HJw2_NVpBD4`, `OH-OsHey7bw`, `OghwfyraYuY`, `iRq4m7vQsqQ`, `fWzKZTDoN1M`, `rbKw09q9ZPU`, `BEDL1rxI3LI`, `-WeH467A0CM`, `-ucbiylMmTg`, `fAPsM1a3NFg`, `OIZZ70g80D8`, `6m4Ts-1MMPo`, `qaI5qrvItgM`, `kZ9ze2opcGw`, `uh4vXMmoopw`, `kfuYpd-B9nE#m2`, `aAF7xEw_RlA`, `RTG8kwE9z1E`, `XA0XGHjw8_I`, `1M1ULxkNuKQ`, `x8pYwUuRyaI`, `TDXOYlg9oC8`, `QmnuIWdExXo`, `obefO6foKVk`, `9L2iD09U8ws`, `3emlpLccqsg`, `4YDcK7xAfOI`, `D9iY3XtKgvE`, `Q6PvDLm5WXA`, `JtGSTPcExfA`, `YHaUmyigy5s`, `JIlv7nlPr3w`, `qQ-GiN3zOZw`, `YuJGaHz7bto`, `XmKZjD2eBF4`, `bF_l_ZHQybw`, `FEBt2QHDlgU`, `wQV8EN1whB0`, `M1JXL8s9otE`, `ZGqhp3yICSk`, `cGtq29op_rY`, `1486XKNI-ak`, `4ra06XU1yGc`, `xIXXhkqrm1c`, `aNQ3dKSWmUw`, `O4D3O0EYQL8`, `EMQh_TR_uEk`, `J8Upy_XG6DY`, `gh4t-k2BXUI`, `2AZNPcJgsWA`, `X-U6GFYUP_Y`, `uSlWfvkgBEA`, `ufl8bJiOP4g`, `fNGdFEtxGo8`, `N0T2byY05QA`, `aciLIjeE_Ks`, `uuDwIdNUpgw`, `eB1TvvLmbgg`, `B0XQ0RNP3T0`, `QQYOwi-Wt0E`, `AlioNnliMqY`, `FNhLq8MmHVI`, `a5dBXgAKdnI`, `-6JRJ7zyPNY`, `BL_7xuU7KNM`, `esU9mqJT4Yg`, `Xj5Ijfk_XFo`, `6WxT4n4Evb4`, `5zAYPvzpC-o`, `_JRVqdCvBnU`, `HAwGnqO8Oew`, `Bt5aGlEVH0E`, `nLJ9FHh9qWs`, `MLSYCHJrIbc`

</details>

---

## 7. agent 以外で見つけた明らかな誤り（別記・未修正）

監査中に Valorant 以外の動画が `vod.db` に2件混入していることを確認した（いずれも `agent=unknown, map=unknown, player=unknown` のため公開JSONには未出力、ルールに従い未修正）:
- `7kfgJSMsAG0`（チャンネル: `Pro Games Vault`）: `IShowSpeed STEALS an Old Lady's Scooter in GTA 6 😭💀`（GTA 6 の動画）
- `CFDro13GDio`（チャンネル: `Pro Games Vault`）: `IShowSpeed Tests GTA 6's INSANE NPC AI`（GTA 6 の動画）

---

## 8. 公開JSON・テスト・変更ファイル

- **公開JSON再生成**: `site/data/videos.json` および `site/data/videos.js` を再生成し、公開件数は **1,051件 → 1,052件（+1件）** となった。
- **テスト結果**: `pytest -v` 実行結果 **38 passed in 2.29s**（既存33件 + 新規監査単体テスト5件 `tests/test_audit.py`）。
- **主要変更・追加ファイル**:
  - `src/valorant_vod_db/audit.py`（新規: サムネイル補完、ブラインドコンタクトシート生成、段階・原因分類、混同行列集計、バッチ進捗保存、DB修正適用）
  - `tests/test_audit.py`（新規: 監査ユーティリティの単体テスト5件）
  - `site/data/videos.json`, `site/data/videos.js`（更新: 修正後の公開データ再生成）
  - `.gitignore`（更新: `audit_progress/` を除外）
  - `AUDIT_REPORT.md`（新規: 本レポート）
