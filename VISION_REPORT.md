# Vision 判定レポート (`VISION_REPORT.md`)

`pending_vision.json` に含まれる判定待ち 32 本について、外部 API（Gemini API / OpenRouter 等）を一切使用せず、ローカルの `thumbnails/` 配下のサムネイル画像を直接目視（Vision）で確認して `agent` および `map` を特定し、`vod.db` に反映した結果を報告する。

---

## 1. 成功率の前後比較 (`vod-db stats`)

対象データベース: `vod.db`（全 80 本）

| 項目 | 変更前 | 変更後 | 変化 |
|---|---:|---:|---:|
| **agent** | 61/80 (**76.2%**) `[high=36, medium=25, none=19]` | 69/80 (**86.2%**) `[high=47, medium=22, none=11]` | **+8本 (+10.0 pt)** |
| **map** | 49/80 (**61.3%**) `[high=25, medium=24, none=31]` | 68/80 (**85.0%**) `[high=43, medium=25, none=12]` | **+19本 (+23.7 pt)** |
| player | 69/80 (86.2%) `[high=67, medium=2, none=11]` | 69/80 (86.2%) `[high=67, medium=2, none=11]` | ±0 |
| patch | 79/80 (98.8%) `[high=0, medium=79, none=1]` | 79/80 (98.8%) `[high=0, medium=79, none=1]` | ±0 |

### 既存文字マッチ結果への上書き・追記ルール適用結果
- **high 信頼度による誤判定の上書き（2件）**:
  - `gCizagqp9YA`: 既存 `Reyna (medium)` → Vision `Clove (high)` で上書き
  - `MNL2AIHv7WM`: 既存 `Jett (medium)` → Vision `Sova (high)` で上書き
- **high 信頼度による既存判定の裏付け・昇格（2件）**:
  - `rjdnaikAVOY`: 既存 `Fade (medium)` → `Fade (high)`
  - `tjfcxhWSd9c`: 既存 `Hush (medium)` → `Hush (high)`
- **非 high（`unknown`）のため既存値を維持し `source_evidence` に追記（1件）**:
  - `IT93LHzi7h8`: 既存 `map=Split (medium)` を維持し、`source_evidence` に Vision 判定（左右分割サムネイルのため `unknown`）を追記

---

## 2. 判定待ち 32 本の Vision 判定結果一覧

| # | video_id | agent | map | confidence | 根拠（画像のどこを見たか） |
|---:|---|---|---|---|---|
| 1 | `m9jb2GLyC48` | Omen | Split | high | 右上にOmenの顔アイコンと下部にOmenのスキルバー、左上に「Окно Мид(Mid Window)」表記とSplit Mid Windowの景観・ミニマップを確認 |
| 2 | `4M-c3JmcAz8` | Reyna | Sunset | high | 右上にReynaの顔アイコンとスキルバー、左上に「A 연결부(A Link)」表記とSunsetの「NEW & USED」看板・路地景観を確認 |
| 3 | `hZZ1kviIusw` | Cypher | Bind | high | 右上にCypherの顔アイコンとスキルバー、左上に「Окно B(B Window)」表記とBind B Windowからテレポーター出口を望む景観・ミニマップを確認 |
| 4 | `EXRHp7lOE4c` | Neon | Ascent | high | 右上にNeonの顔アイコンとスキルバー、左上に「B 메인(B Main)」表記とAscent B Mainの「B」紋章付き石造りアーチを確認 |
| 5 | `IJNR09hOGQY` | Clove | Ascent | high | 下部スキルバーがCloveのスキル構成、左上に「B Link」表記とAscent B Linkのミニマップ・通路景観を確認 |
| 6 | `rjdnaikAVOY` | Fade | unknown | high | エージェント選択画面でFadeの3Dモデルと「FADE」表記を確認、背景は選択画面の汎用空背景のためマップ特定不可 |
| 7 | `tjfcxhWSd9c` | Hush | Ascent | high | 中央上にHushの顔アイコンと下部スキルバー、左上に「A Site」表記とAscent A Siteのミニマップ・石壁を確認 |
| 8 | `3gtWTmFJ72w` | Clove | Icebox | high | 中央上にCloveの顔アイコンと下部スキルバー、左上に「B Exit」表記とIcebox特有の三角発光パネル・金属グレーチング床を確認 |
| 9 | `_qoeSSbZW0c` | Jett | Bind | high | 中央上にJettの顔アイコンと下部スキルバー、左上に「Выход B(B Exit)」表記とBind B Siteの緑箱・Hookah窓・ミニマップを確認 |
| 10 | `6YJXQX5R0EA` | Clove | Lotus | high | 中央上にCloveの顔アイコンと下部スキルバー、Lotus A Rubble/A Treeの遺跡壁・回転扉スイッチ・石柱を確認 |
| 11 | `mcrrMdAT_Ko` | Jett | Ascent | medium | 中央上にJettの顔アイコンと下部スキルバー(high)、オレンジ色のレンガ壁・猫の落書き・木箱からAscentと判定(ミニマップ隠れのためmapはmedium) |
| 12 | `mnaDdQm2sp4` | Clove | Haven | high | 中央上にCloveの顔アイコンと下部スキルバー、左上に「Defender Side Spawn」表記とHaven防衛側リスポーンの木造階段・建物を確認 |
| 13 | `1WSSR0PYIW4` | Sage | Breeze | high | 中央上にSageの顔アイコンと下部スキルバー、左上に「A Cave」表記とBreeze A Caveの洞窟壁・タペストリーを確認 |
| 14 | `gCizagqp9YA` | Clove | Haven | high | 中央上にCloveの顔アイコンと下部スキルバー(既存OCRのReyna誤判定を上書き)、左上に「B Site」とHaven B Siteの緑木箱・木梁を確認 |
| 15 | `0V0CMdNBi-4` | Vyse | Pearl | high | 中央上にVyseの顔アイコンと下部スキルバー、左上に「B Site」表記とPearl特有のアーチ型彫像壁・水中窓ガラス・ミニマップを確認 |
| 16 | `MNL2AIHv7WM` | Sova | Icebox | high | 中央上にSovaの顔アイコンと「Hunter's Fury」表示(既存OCRのJett誤判定を上書き)、左上に「A Main」とIcebox A Mainの黄青壁を確認 |
| 17 | `BnK1XCG_Hqs` | unknown | unknown | low | 右側は配信者Meiyのオリジナルアバターでエージェント不明、背景は射撃場(LOADING DOCK)のため標準5v5マップ対象外でunknown |
| 18 | `LShnBQj29Lo` | unknown | unknown | low | MeiyのアバターとSNS投稿スクリーンショットのみで構成され、背景も強くぼかされているためエージェント・マップ共に特定不可 |
| 19 | `RMTpEwdF8po` | Jett | unknown | high | 「最強ジェットウルト」の文字とJettブレードストームUIでエージェントはJett(high)、背景は複数場面の縦分割モンタージュでマップ特定不可 |
| 20 | `agtHkaFzdko` | unknown | unknown | low | Meiyのアバターと選手本人の実写写真のみで構成されており、ゲーム画面がないためエージェント・マップ共に特定不可 |
| 21 | `i_74dZltlmg` | Sova | unknown | high | 中央左にSovaの公式立ち絵が大きく配置されておりエージェントはSova(high)、背景は強いぼかしのためマップ特定不可 |
| 22 | `GAdaJiuHses` | unknown | unknown | low | Meiyのアバターと解説テロップのみで、背景も強くぼかされているためエージェント・マップ共に特定不可 |
| 23 | `eYo6TXVX9QU` | unknown | unknown | low | MeiyのアバターとAimLab(グリッドショット)の画面のみで、Valorantのゲーム画面がないためエージェント・マップ共に特定不可 |
| 24 | `8qiGlWSFCnM` | unknown | Lotus | high | HUDが文字で隠れておりエージェント不明、オペレーターのスコープ内にLotus特有の蓮模様の石柱と遺跡アーチを明確に確認 |
| 25 | `kkan5JyULzw` | unknown | unknown | low | Meiyのアバターとランクバッジ・解説文字のみで、背景も強くぼかされているためエージェント・マップ共に特定不可 |
| 26 | `5tYAjiNZ5B8` | unknown | unknown | low | Meiyのアバターとチームデスマッチ専用マップ「ドリフト(Drift)」の俯瞰図であり、標準5v5マップ対象外かつエージェント不明 |
| 27 | `IT93LHzi7h8` | unknown | unknown | low | 左右2分割の解説サムネイルでHUDがなくエージェント特定不可、左右で別マップ(Ascent系/Haven系)が映っており単一マップ特定不可 |
| 28 | `7mMi8Ok7Izw` | unknown | unknown | low | 左右2分割の解説サムネイルでHUDがなくエージェント特定不可、左右で別マップ(右側はHaven C Site)が映っており単一マップ特定不可 |
| 29 | `9zVDUGuOcX0` | Jett | Sunset | medium | 左側モノクロ背景にSunsetの「Pickles DELI」看板を確認(map=high)、最下部に薄くJettのスキルアイコンが見えるためagent=medium |
| 30 | `jojXBNGr5i8` | unknown | unknown | low | キャリア戦績画面(複数試合の一覧とRadiant #1表示)を撮影した画像であり、単一のエージェント・マップの特定不可 |
| 31 | `448K-4HPimY` | Waylay | Abyss | high | 右上キルログの「Me」がWaylayアイコン、かつ特徴的な八角形の金色天井装飾と壁の金線装飾からAbyssと確認 |
| 32 | `NCoNP8H8z7A` | Clove | Lotus | high | 「CLOVE DOMINATION」表記と下部Cloveスキルバー、左上の「A Main」表記とLotus A Mainの蔓・石壁・緑地を確認 |

---

## 3. `unknown` のまま残った本数とその理由

### `agent` が `unknown` のまま残った動画: **11 本**（DB全体 11/80）
1. **雑談・解説系切り抜き（ゲーム内HUD/立ち絵なし） — 7本**
   - `BnK1XCG_Hqs`, `LShnBQj29Lo`, `agtHkaFzdko`, `GAdaJiuHses`, `eYo6TXVX9QU`, `kkan5JyULzw`, `5tYAjiNZ5B8`
   - 配信者（Meiy）のアバター・実写写真・SNSスクリーンショット・AimLab画面・TDMマップ俯瞰図などで構成され、エージェントの立ち絵やスキルHUDが存在しない。
2. **HUDが文字で隠れているゲーム画面 — 1本**
   - `8qiGlWSFCnM`（下部のスキルバーが大きなテロップで隠れており、武器とスコープ視界のみ）
3. **2分割比較の解説サムネイル（HUD非表示） — 2本**
   - `IT93LHzi7h8`, `7mMi8Ok7Izw`（複数クリップの比較でHUDがなく、1つのエージェントを特定できない）
4. **キャリア戦績画面 — 1本**
   - `jojXBNGr5i8`（複数試合の一覧画面であり、単一試合のエージェントを特定できない）

### `map` が `unknown` のまま残った動画: **12 本**（DB全体 12/80）
（※ `IT93LHzi7h8` は既存 `Split (medium)` を保持したため DB上は `unknown` に含まれない）
1. **背景が強くぼかされている / ゲーム画面がない — 6本**
   - `LShnBQj29Lo`, `agtHkaFzdko`, `i_74dZltlmg`, `GAdaJiuHses`, `eYo6TXVX9QU`, `kkan5JyULzw`
2. **標準5v5マップ以外のモード・画面 — 3本**
   - `rjdnaikAVOY`（エージェント選択画面の汎用背景）
   - `BnK1XCG_Hqs`（射撃場 / The Range の `LOADING DOCK` 背景）
   - `5tYAjiNZ5B8`（チームデスマッチ専用マップ `Drift`）
3. **複数場面・複数試合が混在 — 3本**
   - `RMTpEwdF8po`（5キル分の縦分割モンタージュで背景が隠れている）
   - `7mMi8Ok7Izw`（左右2分割で別マップが映っている）
   - `jojXBNGr5i8`（複数試合の戦績一覧画面）

---

## 4. テスト実行結果

`pytest` を実行し、全 9 件がパスしたことを確認した。

```text
$ pytest
collected 9 items

tests\test_db_and_cli.py ..                                              [ 22%]
tests\test_dictionaries.py ....                                          [ 66%]
tests\test_identifier.py ...                                             [100%]

============================== 9 passed in 0.29s ==============================
```
