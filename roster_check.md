# Valorant ランクVOD検索DB — v1.4 ロスター調査照合レポート (`roster_check.md`)

- 作成日: 2026-12-03
- 対象指示書: [SPEC-v1.4-players.md](file:///C:/Users/Aokki/programing/valorant-vod-db/SPEC-v1.4-players.md) / [FEEDBACK.md](file:///C:/Users/Aokki/programing/valorant-vod-db/FEEDBACK.md)
- 成果物:
  - [players_draft.yaml](file:///C:/Users/Aokki/programing/valorant-vod-db/players_draft.yaml)
  - [teams_draft.yaml](file:///C:/Users/Aokki/programing/valorant-vod-db/teams_draft.yaml)
- 調査対象範囲: 2025〜2026シーズン VCT 国際リーグ（Americas / EMEA / Pacific / China）全チームおよび所属選手＋ランクVOD頻出の元Tier1選手＋SPEC必須指定選手・チーム

---

## 1. 集計サマリ

### 選手辞書 (`players_draft.yaml`)
- **総選手数: 395 名**（`canonical` の大文字小文字無視での重複: **0 件**）
- Tier別内訳:
  - `Tier1`: **361 名**（2025〜2026 VCT国際リーグ所属選手）
  - `元Tier1`: **31 名**（ランクVODに頻出する大会実績ありの元Tier1選手）
  - `Tier2`: **2 名**（SPEC必須指定: `Hals`, `kabzi`）
  - `Radiant`: **1 名**（SPEC必須指定: `nikku`）

### チーム辞書 (`teams_draft.yaml`)
- **総チーム数: 65 チーム**（`name` の大文字小文字無視での重複: **0 件**）
- 区分別内訳:
  - VCT Americas (2025–2026 Tier1): **13 チーム**
  - VCT EMEA (2025–2026 Tier1): **15 チーム**
  - VCT Pacific (2025–2026 Tier1): **14 チーム**
  - VCT China (2025–2026 Tier1): **12 チーム**
  - SPEC指定・Challengers / ランクVOD頻出チーム: **3 チーム**（`MURASH GAMING`, `FENNEL`, `S2G Esports`）
  - 元Tier1選手参照用の主要過去チーム・Challengersチーム: **8 チーム**（`OpTic Gaming`, `TSM`, `XSET`, `Gambit Esports`, `Acend`, `Bleed Esports`, `XERXIA`, `Fire Flux Esports`）

---

## 2. SPEC必須選手（17名）照合結果

`SPEC-v1.4-players.md` の「必ず入っていること」リスト全17名について、`players_draft.yaml` 内の `canonical` または `aliases`（大文字小文字無視）への収録を確認した。**全17名 OK（17 / 17）**。

| # | SPEC指定名 | 収録 `canonical` | 収録 `aliases` | `team` | `tier` | 判定 | 備考・出典メモ |
|---:|---|---|---|---|---|---|---|
| 1 | `Marved` | `Marved` | `["marved"]` | `OpTic Gaming` | `元Tier1` | OK | ex-OpTic / Sentinels / NRG（Liquipedia） |
| 2 | `TenZ` | `TenZ` | `["tenz", "Tenz", "tenzofficial"]` | `Sentinels` | `元Tier1` | OK | 2024年引退後、2026年11月にT1で競技復帰発表（Liquipedia） |
| 3 | `DGZIN` | `dgzin` | `["DGZIN", "Dgzin"]` | `Evil Geniuses` | `Tier1` | OK | 2025 LOUD / 2026 EG（Liquipedia, vlr.gg） |
| 4 | `JAMPPI` | `Jamppi` | `["JAMPPI", "jamppi"]` | `Team Vitality` | `Tier1` | OK | ex-TL / 2025 BBL / 2026 VIT（Liquipedia） |
| 5 | `Ruxic` | `Ruxic` | `["ruxic", "RuxicVLR", "ruxicfps"]` | `Gentle Mates` | `Tier1` | OK | 2025–2026 NAVI / Nov 2026 M8（Liquipedia） |
| 6 | `Xdll` | `Xdll` | `["xdll", "XdllVL"]` | `MURASH GAMING` | `元Tier1` | OK | ex-ZETA DIVISION VCT 2025 Pacific → MRG（Liquipedia） |
| 7 | `Derrek` | `Derrek` | `["DERREK", "derrek"]` | `Cloud9` | `Tier1` | OK | 2025 EG / Nov 2026 C9（Liquipedia） |
| 8 | `Eggster` | `Eggster` | `["Eggsterr", "EGGSTER", "eggster", "eggsterr"]` | `ENVY` | `Tier1` | OK | VCT 2026 Americas Kickoff ENVY（Liquipedia） |
| 9 | `Zander` | `Zander` | `["ZANDERFPS", "zander", "zanderfps"]` | `100 Thieves` | `Tier1` | OK | VCT 2025 Americas 100 Thieves（Liquipedia） |
| 10 | `Hals` | `Hals` | `["hals", "Halsvlrt"]` | `FENNEL` | `Tier2` | OK | Challengers Japan / FENNEL所属（Liquipedia） |
| 11 | `ComeBack` | `ComeBack` | `["comeback", "ComeBackFPS"]` | `BBL Esports` | `Tier1` | OK | 2025 M8 / 2026 BBL（Liquipedia） |
| 12 | `kabzi` | `kabzi` | `["kabzivl", "Kabzi"]` | `Fire Flux Esports` | `Tier2` | OK | Challengers EMEA / Turkey（vlr.gg, Liquipedia） |
| 13 | `nikku` | `nikku` | `["nikku_vlrt", "nikku_2213", "にっく"]` | `Streamer` | `Radiant` | OK | APAC/日本 Radiant 配信者。プロチーム履歴なし（Twitch: `nikku_vlrt` / vlr.gg調査） |
| 14 | `Hiro` | `hiro` | `["Hiro", "HIRO", "hiroaim"]` | `Natus Vincere` | `Tier1` | OK | ex-FNC / 2025–2026 NAVI（Liquipedia） |
| 15 | `qck` | `qck` | `["QCK", "ambitioN", "qck1"]` | `LOUD` | `元Tier1` | OK | ex-LOUD / FURIA / 2026 2Game Esportsでは`ambitioN`名義（Liquipedia） |
| 16 | `Batujnax` | `batujnax` | `["Batujnax", "BATUJNAX"]` | `Apeks` | `Tier1` | OK | ex-S2G / 2025 Apeks（Liquipedia, vlr.gg） |
| 17 | `Nightz1x` | `nightz` | `["Nightz1x", "nightz1x", "Nightz"]` | `Cloud9` | `Tier1` | OK | Cubert Academy / Nov 2026 C9（Liquipedia, vlr.gg） |

---

## 3. SPEC必須チーム（10組）照合結果

指定チーム10組について、`teams_draft.yaml` 内の `name`・`abbr`・`aliases`（大文字小文字無視）への収録を確認した。**全10組 OK（10 / 10）**。

| # | SPEC指定表記 | 収録 `name` | `abbr` | `aliases` | 判定 | 備考 |
|---:|---|---|---|---|---|---|
| 1 | `M8` | `Gentle Mates` | `M8` | `["M8", "M8s", "GentleMates"]` | OK | VCT EMEA |
| 2 | `MRG` | `MURASH GAMING` | `MRG` | `["MRG", "Murash Gaming", "Murash"]` | OK | Challengers Japan（Xdll所属） |
| 3 | `C9` | `Cloud9` | `C9` | `["C9", "Cloud 9"]` | OK | VCT Americas |
| 4 | `FNC` | `Fnatic` | `FNC` | `["FNC"]` | OK | VCT EMEA |
| 5 | `BBL` | `BBL Esports` | `BBL` | `["BBL"]` | OK | VCT EMEA |
| 6 | `LOUD` | `LOUD` | `LOUD` | `["LLL"]` | OK | VCT Americas |
| 7 | `SEN` | `Sentinels` | `SEN` | `["SEN", "Sentinels"]` | OK | VCT Americas |
| 8 | `EG` | `Evil Geniuses` | `EG` | `["EG"]` | OK | VCT Americas |
| 9 | `FENNEL` | `FENNEL` | `FL` | `["FL", "FNL", "Fennel"]` | OK | Challengers Japan（Hals所属） |
| 10 | `S2G` | `S2G Esports` | `S2G` | `["S2G"]` | OK | EMEA / Turkey（Batujnax元所属） |

---

## 4. 特記事項・後続実装（Hydrogen）への引き継ぎメモ

1. **非Tier1選手の収録理由**
   - `Hals`（`Tier2` / `FENNEL`）、`kabzi`（`Tier2` / `Fire Flux Esports`）、`nikku`（`Radiant` / `Streamer`）は 2025〜2026年のVCT国際リーグ（Tier1）または元Tier1には該当しないが、`SPEC-v1.4-players.md` の必須収録例に指定されているため出典（Liquipedia / vlr.gg / Twitch）を確認した上で収録した。
   - `nikku` は Liquipedia / vlr.gg 上に公式プロチーム履歴が存在しないため、`team: "Streamer"`、`tier: "Radiant"` としている。
2. **`TenZ` の区分について**
   - `SPEC-v1.4-players.md` の指示に基づき `team: "Sentinels"`、`tier: "元Tier1"` として収録している（2024年9月に競技引退後、2026年11月に T1 での競技復帰が発表されている）。
3. **一般語・エージェント名と衝突し得る選手名リスト（作業2「単独形採用制限」向け）**
   - `SPEC-v1.4-players.md` 作業2・型3「一般語と衝突する名前は単独形では採用せず前後の文脈（エージェント名や KILLS 等の共起）がある場合のみ採用する」の実装にあたり、今回の辞書内で一般英単語やエージェント名・ゲーム用語と同形（大文字小文字無視）となり得る選手名を以下に列挙する。
   - **エージェント名と同形**: `Neon`（Leviatán）
   - **一般英単語・ゲーム用語と同形**:
     - `Art`（DFM）, `Life`（DRG）, `Cloud`（FNC）, `Click`（M8）, `Green`（NOVA）, `Spring`（AG）, `ban`（GE）, `seven`（PCIFIC）, `nobody`（TE）, `something`（PRX）, `echo`（EF）, `hype`（APK）, `Elite`（KC）, `Basic`（FUR）, `leaf`（G2）, `Spike`（`spikeziN` の alias `Sp1ke` 等は別綴りだが注意）
     - その他短い単語・語彙衝突候補: `Boo`（TH）, `cb`（NOVA）, `DH`（T1）, `FT`（BLG）, `Rb`（NS）, `Dep`（ZETA）, `icy`（EG）, `bang`（100T）, `penny`（FUR）, `autumn`（GE）, `steel`（元100T）, `coconut`（FPX）, `Verse`（DRG）, `Sharks`（XLG）, `glacier`（WOL）, `splash`（TYL）, `Scales`（TYL）, `Surf`（TLN）, `Exit`（`ExiT`, NAVI）, `Knight`（BLG）, `Darker`（LOUD）, `Sugar` / `Less`（KRU）, `Chronicle`（VIT）, `Governor`（APK）, `Suggest`（DFM）, `Francis`（NS）, `wayne`（TL）, `Victor`（元NRG）, `Flashback`（DRX）, `Flicker`（DRX）, `Inspire`（ENVY）, `Paincakes`（ENVY）, `Redgar`（元TL）, `Laz`（元ZETA）, `Crashies`（T1）, `Meteor`（T1）, `Mindfreak`（PRX）, `Moose`（C9）, `Vanity`（C9）, `Boostio`（100T）, `Supamen`（EG）, `Nature`（`NaturE`, EG）
4. **未特定27本タイトル内の表記揺れ対応**
   - `vod.db` 内の `player` 未特定27本に出現する表記のうち、`ZANDERFPS`（→ `Zander`）、`Eggsterr`（→ `Eggster`）、`Nightz1x`（→ `nightz`）、`LIQUID`（→ `Team Liquid`）、`QCK`（→ `qck`）、`JAMPPI`（→ `Jamppi`）、`FNC Hiro`（→ `hiro` / `Fnatic`）、`M8 Ruxic`（→ `Ruxic` / `Gentle Mates`）、`BBL ComeBack`（→ `ComeBack` / `BBL Esports`）、`MRG Xdll`（→ `Xdll` / `MURASH GAMING`）、`FENNEL Hals`（→ `Hals` / `FENNEL`）、`S2G Batujnax`（→ `batujnax` / `S2G Esports`）、`C9 Derrek`（→ `Derrek` / `Cloud9`）をすべて `aliases` および `teams_draft.yaml` で網羅済み。
