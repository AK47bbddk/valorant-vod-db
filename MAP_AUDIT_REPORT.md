# Valorant ランクVOD検索DB — v2.6 マップ誤認 全件監査レポート

実施日: 2026-12-05 JST  
指示書: `C:\Users\Aokki\voddb_mapaudit_dispatch\SPEC-v2.6-map-audit.md`  
開始時点コミット: `97f792c` (`chore: update VOD data (2026-12-04 10:01)`)  

---

## 1. 開始時・終了時の実測サマリー

| 項目 | 開始時（実測） | 終了時（実測） | 変化 |
|---|---:|---:|---:|
| **DB総数 (`vod.db`)** | 1,260件 | 1,260件 | ±0件 |
| **公開JSON件数 (`site/data/videos.json`)** | 1,074件 | **1,185件** | **+111件** |
| **map 特定率 (`vod-db stats`)** | 1,107/1,260 (87.9%) | **1,240/1,260 (98.4%)** | **+133件 (`+10.5pt`)** |
| **Lotus ラベル件数** | 143件 | **160件** | **+17件**（3件除去・20件新規流入） |
| **未コミットファイル (`channel_candidates_draft.md`)** | modified | modified（未接触・コミット除外） | — |

---

## 2. Lotus ラベル全件検証（最優先）

- **Lotus ラベル総件数**: **143件**
- **検証した件数**: **143件**（全件サムネイルVisionでブラインド再判定。食い違い・不鮮明案件は高解像度サムネイルおよび既存ストーリーボードキャッシュで再確認）
- **誤認確定の件数**: **3件**（誤認率 2.1%、正当 139件）
- **要確認（未確定）**: **1件**（`O6D0L5BrXT8`: Haven のキーアート背景のみでゲームプレイのミニマップ・HUDなし）
- **誤認の内訳（本当はどのマップだったか）**:
  - **Bind**: **1件**（`h7Ty0pUTIEQ` — サムネイル左上 `A Bath` 表記＋Bind Showers通路）
  - **Sunset**: **1件**（`hezUPiJHaDo` — サムネイル左上 `Mid Courtyard` 表記＋Sunset Mid建物）
  - **Haven**: **1件**（`rNXZelpMN9g` — 既存ストーリーボード `rNXZelpMN9g_sb0.jpg` 左上の3サイトミニマップが Haven）

### Lotus 誤認確定 3件一覧

| video_id | 再判定 | 旧evidence（原因段階） | 視覚根拠 |
|---|---|---|---|
| `h7Ty0pUTIEQ` | **Bind** | `stage2:thumbnail_vision` | `A Bath` callout + Bind Showers corridor |
| `hezUPiJHaDo` | **Sunset** | `stage2:thumbnail_vision` | `Mid Courtyard` callout + Sunset Mid architecture |
| `rNXZelpMN9g` | **Haven** | `stage2:thumbnail_vision` | Storyboard `sb0` shows Haven 3-site minimap and Haven interior |

---

## 3. 全体照合・混同行列・系統的混同の有無

- **全体の照合件数**: **1,260件**（欠損サムネイル42件をCDNから補完し、全1,260件をブラインドコンタクトシートで一次判定。一次照合で食い違い・未確定となった808件を3×3高解像度シート 854×480 で再検証し、さらに既存ストーリーボードあり67件および残余404件を再確認）
- **最終的な食い違い件数**: **649件**（一致 **611件**、不一致・未確定 **649件**）
  - うち高確度で誤認確定（DB修正対象）: **64件**（Lotus 3件 + Lotus以外 61件）
  - うち `unknown` からの高確度新規救済（DB修正対象）: **133件**（うち111件が公開JSONに新規反映）
  - うち要確認リストとして未修正: **452件**（バナー・スモーク等でマップ判別不能 `106件`、単一シーンでミニマップ・固有コールアウト等の決定的根拠が不足する低/中確度・保留 `346件`）

### 混同行列（現在のラベル × 再判定の結果）

| 現在のラベル | 総数 | 一致 | 食い違い | 再判定結果の内訳（件数） |
|---|---:|---:|---:|---|
| Abyss | 119 | 50 | 69 | Split: 15, unknown: 14, Icebox: 12, Pearl: 8, Corrode: 7, Bind: 6, Lotus: 2, Sunset: 2, Ascent: 1, Fracture: 1, Summit: 1 |
| Ascent | 79 | 29 | 50 | Corrode: 10, Bind: 7, Icebox: 6, Split: 6, Sunset: 6, Abyss: 3, Lotus: 3, Breeze: 2, Haven: 2, Pearl: 2, Summit: 2, Fracture: 1 |
| Bind | 131 | 79 | 52 | unknown: 18, Abyss: 6, Corrode: 5, Icebox: 5, Haven: 3, Lotus: 3, Split: 3, Breeze: 2, Fracture: 2, Pearl: 2, Ascent: 1, Summit: 1, Sunset: 1 |
| Breeze | 34 | 6 | 28 | Corrode: 10, unknown: 6, Bind: 4, Haven: 3, Ascent: 2, Split: 2, Icebox: 1 |
| Corrode | 100 | 44 | 56 | unknown: 13, Bind: 9, Sunset: 8, Lotus: 6, Split: 6, Abyss: 5, Ascent: 4, Icebox: 3, Haven: 2 |
| Fracture | 27 | 9 | 18 | Split: 4, unknown: 3, Abyss: 2, Corrode: 2, Haven: 2, Icebox: 2, Lotus: 2, Bind: 1 |
| Haven | 129 | 82 | 47 | Bind: 12, Split: 11, unknown: 6, Ascent: 5, Abyss: 4, Corrode: 3, Icebox: 3, Lotus: 2, Breeze: 1 |
| Icebox | 22 | 14 | 8 | Abyss: 1, Corrode: 1, Fracture: 1, Lotus: 1, Split: 1, Summit: 1, Sunset: 1, unknown: 1 |
| Lotus | 143 | 139 | 4 | Bind: 1, Haven: 1, Sunset: 1, unknown: 1 |
| Pearl | 45 | 13 | 32 | unknown: 13, Split: 7, Abyss: 4, Haven: 2, Sunset: 2, Ascent: 1, Bind: 1, Lotus: 1, Summit: 1 |
| Split | 98 | 54 | 44 | unknown: 10, Haven: 6, Icebox: 5, Abyss: 4, Ascent: 4, Bind: 4, Sunset: 4, Fracture: 2, Lotus: 2, Summit: 2, Corrode: 1 |
| Summit | 69 | 17 | 52 | Abyss: 11, Lotus: 9, Corrode: 5, unknown: 5, Bind: 4, Icebox: 4, Split: 4, Ascent: 3, Sunset: 3, Haven: 2, Pearl: 2 |
| Sunset | 111 | 62 | 49 | Bind: 11, Split: 9, unknown: 9, Abyss: 5, Corrode: 4, Icebox: 4, Ascent: 3, Lotus: 3, Summit: 1 |
| unknown | 153 | 13 | 140 | Split: 30, Bind: 23, Lotus: 19, Abyss: 15, Sunset: 13, Haven: 10, Corrode: 9, Icebox: 7, Ascent: 6, Breeze: 6, Pearl: 2 |

### 系統的な混同と逆方向の混同

1. **マルチマッチ分割動画（`#m1..#m3`）および配信タイトル誤記による誤認**:
   - `bS070FtGV_0#m1..#m3`（`Breeze → Corrode` 3件）など、1本のVOD内に複数マップが含まれる動画で親動画タイトルのマップ名が全分割レコードに継承されていたケース。
   - `U2wU32bpeZA`（`Haven → Lotus`：逆方向の混同。タイトルが Haven だがサムネイルには `LOTUS • RANKED VOD` と明記）や `qbKeYXVL1ms`（`Bind → Fracture`）、`5xdPbBzAtqc`（`Sunset → Corrode`）など、タイトル記載と実際のプレイマップが異なるケース。
2. **概要欄テンプレート・過去配信情報の誤マッチ（`description_match` 14件）**:
   - タイトルにマップ名がない動画で、概要欄の定型文や別動画への言及から誤ったマップが付与されていた（例: `g7zy16-w5do` `Abyss → Split`、`NmXhS8ze_sI` `Fracture → Icebox`、`M1JXL8s9otE` `Fracture → Haven`）。
3. **`unknown` への大量取り逃し（133件救済）**:
   - タイトル・概要欄にマップ名がなく Stage 2/3 が未実施だった 153件のうち、133件はサムネイル内のミニマップ・HUD・サイト建築から高確度で特定可能だった（うち `Lotus` 19件）。

---

## 4. 原因の切り分け（段階別の誤認件数）

高確度で誤認が確定した **64件**（`unknown` からの新規救済 133件を除く）について、元の `source_evidence["map"]` から段階を特定した結果:

| 段階 | 件数 (64件) | 割合 | Lotusのみ (3件) |
|---|---:|---:|---:|
| **文字段階 (`text`)** | **47件** | **73.4%** | **0件** |
| **サムネイルVision (`thumbnail_vision`)** | **16件** | **25.0%** | **3件** |
| **ストーリーボード (`storyboard`)** | **1件** | **1.6%** | **0件** |

### 文字段階（47件）のマッチ内訳

- **`title_match`（タイトル一致）**: **33件**
  - 主な内訳: タイトル誤記・別マップ配信タイトルの流用、`#m1..#m3` 分割動画への親タイトル継承（`bS070FtGV_0#m1..#m3` 等）。
- **`description_match`（概要欄一致）**: **14件**
  - 主な内訳: 概要欄の定型文・関連動画リンク・前日配信情報の残置による誤マッチ。
- **`thumbnail_ocr`（サムネOCR一致）**: **0件**

---

## 5. 修正した件数・video_id一覧 と 要確認リスト

- **DB修正件数**: **197件**（誤認修正 **64件** + `unknown` からの新規救済 **133件**。すべて高確度のもののみ `map`・`confidence_json['map']`・`source_evidence['map']`・`source_evidence['audit_v2_6']` を更新）

### 誤認修正 64件一覧（`video_id`: 旧 → 新）

`hZZ1kviIusw` (Bind→Ascent), `gYhZDd3Wh8g` (Summit→Abyss), `qv-NBV8g358` (Ascent→Split), `n71SEL_wFaQ` (Ascent→Abyss), `qbKeYXVL1ms` (Bind→Fracture), `FUeSzWtl_qc` (Abyss→Split), `2q4RyLCNM_g` (Haven→Ascent), `FOpz_pEltmg` (Sunset→Icebox), `l3xwyBbN21k` (Corrode→Split), `hJV9CLtK-7c` (Fracture→Corrode), `NmXhS8ze_sI` (Fracture→Icebox), `DhFTcacVBHw` (Split→Summit), `kU3Dw2nFVTA` (Split→Icebox), `lnRk9O-UKUU` (Abyss→Corrode), `8GrH_5TqAsM` (Summit→Split), `1NJt8mkP1-A` (Pearl→Split), `5xdPbBzAtqc` (Sunset→Corrode), `Rrye27VWRd8` (Split→Fracture), `JGCBnIdh530` (Summit→Abyss), `g7zy16-w5do` (Abyss→Split), `uFctrDhcdrc` (Abyss→Icebox), `TDlvaipEo-0` (Abyss→Pearl), `IS8DxJduVwI` (Abyss→Split), `FTZ5LHwNOB8` (Bind→Haven), `jij_ZVYOEtI` (Pearl→Haven), `nAFxpZ51smM` (Pearl→Ascent), `p1Oli5Qs9x8` (Ascent→Sunset), `0H_MMZBPR7Y` (Ascent→Icebox), `jEK5uYkZmXk` (Abyss→Icebox), `bS070FtGV_0#m1` (Breeze→Corrode), `bS070FtGV_0#m2` (Breeze→Corrode), `bS070FtGV_0#m3` (Breeze→Corrode), `QUSyBIOLzxM` (Breeze→Corrode), `fCA2QZhnLuQ` (Bind→Abyss), `tS1uXCqNCJw` (Split→Haven), `M22aloPpuYE` (Bind→Icebox), `MF62DAtRkbU` (Abyss→Summit), `utgmYUwPgUM` (Split→Icebox), `6kU7vGjHVk8` (Bind→Icebox), `6XJ4fa9n5JQ` (Sunset→Bind), `fHWFa3WWqgc` (Split→Summit), `Ud_qHZOeaME` (Bind→Abyss), `lJpiPLt98CU` (Breeze→Icebox), `iOih5MCGyAE` (Haven→Bind), `LxZO1dMceUI` (Abyss→Split), `h7Ty0pUTIEQ` (Lotus→Bind), `oNFNAO8djKc` (Pearl→Split), `n5Riy7uumDE` (Pearl→Split), `qx1IM6hwQGo` (Sunset→Icebox), `wsdKwFgH8ek` (Bind→Breeze), `P2urMznyuOI` (Sunset→Summit), `fWzKZTDoN1M` (Breeze→Bind), `hezUPiJHaDo` (Lotus→Sunset), `qgfLB5sQHB4` (Summit→Ascent), `XA0XGHjw8_I` (Abyss→Split), `eb6fl_2pvsk` (Ascent→Corrode), `3HcznXBGpz8` (Breeze→Corrode), `M1JXL8s9otE` (Fracture→Haven), `pxrTqVyGhtk` (Bind→Haven), `vNt3irdYBuI` (Breeze→Split), `U2wU32bpeZA` (Haven→Lotus), `R8bIa5Xeslg` (Sunset→Split), `pJ16YCnMHp8` (Breeze→Haven), `rNXZelpMN9g` (Lotus→Haven)

### 新規救済 133件一覧（`video_id`: unknown → 新）

`mk6gKY6Q5fo` (Split), `ndV9M0o8mDA` (Abyss), `hZHVxMCWVjA` (Abyss), `FkkwFgim6nw` (Haven), `mQpgTCvbBhw` (Haven), `djDbBAfMddI` (Lotus), `ROD_YPjMDHE` (Sunset), `qB5PkeaqHFk` (Bind), `QDFcsOQuzWg` (Abyss), `PrHtOgA0FY8` (Icebox), `RHkPFPi66sg` (Pearl), `F4ItbdZPEas` (Split), `_7DiVUOZgKY` (Haven), `XiAjtBP6j6M` (Sunset), `E5xyhOhapvc` (Haven), `EaH9RpL7xyA` (Bind), `xkqN_IZyQXw` (Bind), `hvDyzgauEq0` (Bind), `_g_vDlJWtw0` (Icebox), `hpLt1JmD2JQ` (Split), `Q3JHAOMqD7I` (Lotus), `6hUOfIeNM54` (Split), `95c4A9ZXabk` (Haven), `nmJhoZIDcnY` (Corrode), `TzOnRpH3sCk` (Haven), `OH-OsHey7bw` (Split), `iRq4m7vQsqQ` (Abyss), `LneFBgyrk8g` (Lotus), `RnJOSCzvwfc` (Bind), `mKVT3onR26M` (Sunset), `6D68-xuv4ms` (Breeze), `hU5uwKCNUEI` (Lotus), `xYtego2GNSg` (Split), `_p74kQvUebA` (Bind), `R2gbBo_I2eI` (Split), `-WeH467A0CM` (Lotus), `J2FfJs-G0x0` (Lotus), `qBPlaKDipeg` (Icebox), `OIZZ70g80D8` (Split), `bdjwcOpCGEc` (Sunset), `2rUwg_EGBMA` (Bind), `4uo4qpCnChg` (Pearl), `r0ue5bNDCDs` (Lotus), `uh4vXMmoopw` (Split), `HwHVilgMfzg` (Split), `qM7waC83hgI` (Split), `PddOX9-W8NY` (Corrode), `J_LZVGSVkDg` (Bind), `7z7Pvkm1_wI` (Split), `N2p46DyR_h4` (Sunset), `jHu5VkOyEwg` (Split), `2DlYO8Rhw5w` (Bind), `Fiz8KcpxW3w` (Ascent), `HGLVgXzSpRk` (Bind), `D6JBd8CFxpU` (Bind), `OyjAReOozdE` (Sunset), `guIMJc1a_Xc` (Corrode), `KnJjyobKCCQ` (Sunset), `jxZwB8Metdg` (Lotus), `obefO6foKVk` (Lotus), `GamSwKANYj8` (Split), `4YDcK7xAfOI` (Bind), `AQ2Pz3Slv1A` (Icebox), `8LwH57dbEvU` (Icebox), `4ABrU9QWvJ0` (Bind), `qQ-GiN3zOZw` (Lotus), `2eS5sH3zhAI` (Split), `XmKZjD2eBF4` (Bind), `59VTk6v6Rm4` (Split), `PXItYAeekjE` (Sunset), `tz16WODc_KU` (Lotus), `bF_l_ZHQybw` (Sunset), `cdS4fvom9fA` (Bind), `wEf2Es9byUc` (Abyss), `bqN-yIfiNS8` (Bind), `ifH568TOhQc` (Lotus), `8HkLkCNcrtU` (Breeze), `v1DgYnaQWiA` (Corrode), `xIXXhkqrm1c` (Abyss), `aNQ3dKSWmUw` (Lotus), `8ohJ-mEDWXE` (Haven), `J8Upy_XG6DY` (Haven), `gh4t-k2BXUI` (Lotus), `Mojop7g_siU` (Corrode), `Gucxfuwx_B4` (Split), `qiBggzRNS80` (Abyss), `H5G7zxOigMY` (Split), `Po21pWBTNfY` (Corrode), `fA-M3hciG3Q` (Abyss), `X-U6GFYUP_Y` (Icebox), `vbglGFRV76c` (Sunset), `PH_Ulr9Rvis` (Ascent), `_44xB5Q8pao` (Abyss), `H10gplXmvPE` (Lotus), `YCcebcE335s` (Haven), `GlTxlF2mKGY` (Ascent), `rJbBYd-fI6U` (Breeze), `uuDwIdNUpgw` (Ascent), `zevOHDi6Mec` (Split), `vH1yjIgXwJU` (Corrode), `ruTzbo3JnXs` (Abyss), `8v22xXf2w2k` (Split), `GnQQ4GsU0yA` (Ascent), `cfqWsY7meWo` (Lotus), `6wCN85XnQLI` (Sunset), `FNhLq8MmHVI` (Abyss), `zXd37GYfZnc` (Abyss), `a5dBXgAKdnI` (Abyss), `O0O1wzEDfEk` (Breeze), `esU9mqJT4Yg` (Lotus), `1WnAPsmYNIE` (Breeze), `3xepvVK298w` (Bind), `6WxT4n4Evb4` (Split), `BXPAtjCRHEw` (Icebox), `sTk2OBuLy08` (Sunset), `XGfy1a5SOT0` (Split), `5zAYPvzpC-o` (Bind), `F2-kx5FpACI` (Abyss), `Bt5aGlEVH0E` (Lotus), `pFo8Knbzu6I` (Haven), `yigedv00dcI` (Split), `BQv05mzAfnE` (Split), `CwiJpYxNapA` (Lotus), `RTuFX0NFCUg` (Ascent), `EKPTbUBMvKA` (Corrode), `-NYUGV4xS8s` (Abyss), `cvEjN9aMSmY` (Split), `OL1c8LvwZBA` (Split), `kkPiClpbeTI` (Sunset), `s-GpKd5cakc` (Breeze), `qXeLOzVjsCs` (Bind), `eU1p4LLKDZ0` (Bind), `tDp7b6w35Co` (Split)

### 要確認リスト（452件・未修正）

内訳:
- バナー・スモーク等でマップ判別不能（`blind_map=unknown`）: **99件**（うち Lotus 1件: `O6D0L5BrXT8`）
- `unknown` かつサムネイルがバナーのみ（`unknown->banner`）: **7件**（`9sK0--2C7Is`, `zNTgaNcXdY0`, `W3DRRALrZNI`, `4_-1GVlkjOw`, `e2vqZCxK4L0`, `aEpLJBmlQLE`, `u_OXAVOEi1M`）
- 単一シーンでミニマップ・固有コールアウト等の決定的根拠が不足（`low/medium-conf or single-scene mismatch`）: **346件**（`OSUhJnEluN4`, `TLz1eDWcuYk`, `Qusxp-RTzmM` 等の既取得ストーリーボード再確認推奨案件を含む）

代表例（抜粋）:

| video_id | 現在のラベル | 再判定候補 | 確度 | 理由 |
|---|---|---|---|---|
| `O6D0L5BrXT8` | Lotus | unknown | low | Haven key art background without gameplay minimap |
| `OSUhJnEluN4` | Sunset | Bind | high | sb0 Bind A/B (existing stage3 claimed Sunset minimap; needs sb1/sb2 check) |
| `TLz1eDWcuYk` | Split | Bind | high | sb0 Bind A/B (existing stage2 claimed Split minimap; needs sb1/sb2 check) |
| `Qusxp-RTzmM` | Pearl | Haven | high | sb0 Haven minimap (existing stage2 claimed Pearl minimap; needs sb1/sb2 check) |
| `3gtWTmFJ72w` | Icebox | unknown | low | B Exit cyan triangle, needs storyboard |
| `hlqCDykYLH4` | Haven | unknown | none | Jawgemo Phoenix scoreboard banner |

---

## 6. ストーリーボード取得の打ち切り・未実施状況

- **実施状況**: 既存ストーリーボードキャッシュがあった **67件**（および Lotus `rNXZelpMN9g` 1件の計 **68件**）をストーリーボードで検証。
- **打ち切り理由**: Lotus 要確認案件 `O6D0L5BrXT8` に対して `prepare_storyboard_frames` を1件試行したところ `storyboard_unavailable:yt_dlp_no_metadata`（anti-bot 応答相当）を検出したため、ルールに基づき即座に新規取得を打ち切り（回避・バイパスなし）。
- **未実施件数**: 食い違い・要確認のうち既存キャッシュがなかった **581件**（うち Lotus 要確認1件 `O6D0L5BrXT8` を含む）。高解像度サムネイル（854×480）のミニマップ・固有コールアウト・焼き文字で高確度と判定したもののみ DB を修正し、材料不足の 452件は要確認リストとして残置した。

---

## 7. map 以外で見つけた明らかな誤り（別記・未修正）

- v2.3 監査レポートで別記されていた非 Valorant 動画（`7kfgJSMsAG0`, `CFDro13GDio`）は v2.5 改修等により既に `vod.db` から除外済みであることを確認した。
- 今回のマップ全件監査において、新たに公開対象データへ混入している明らかな非 Valorant 動画や重大な他フィールド誤りは確認されなかった。

---

## 8. 公開JSON・テスト・変更ファイル

- **公開JSON再生成**: `python -m valorant_vod_db.cli export-site` により `site/data/videos.json` および `site/data/videos.js` を再生成。公開件数は **1,074件 → 1,185件（+111件）** となった。
- **テスト結果**: `pytest -v` 実行結果 **45 passed in 4.95s**（既存44件 + 新規マップ監査単体テスト1件 `test_map_audit_helpers_and_apply_fixes`）。
- **主要変更・追加ファイル**:
  - `src/valorant_vod_db/audit.py`（更新: `CANONICAL_MAPS`, `find_existing_storyboards`, `classify_root_cause(..., field="map")`, `build_confusion_matrix`, `apply_map_audit_fixes` を追加）
  - `tests/test_audit.py`（更新: `test_map_audit_helpers_and_apply_fixes` を追加）
  - `site/data/videos.json`, `site/data/videos.js`（更新: 修正後の公開データ再生成）
  - `MAP_AUDIT_REPORT.md`（新規: 本レポート）
