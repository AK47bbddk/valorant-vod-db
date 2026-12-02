# Valorant ランクVOD検索DB — v1.4 Tier1選手・チーム辞書 再照合レポート

- 実施日: 2026-12-03
- 指示書: [SPEC-v1.4-players.md](file:///C:/Users/Aokki/programing/valorant-vod-db/SPEC-v1.4-players.md) / [FEEDBACK.md](file:///C:/Users/Aokki/programing/valorant-vod-db/FEEDBACK.md)
- 対象: v1.3 完了時点の全 **395** 本（[vod.db](file:///C:/Users/Aokki/programing/valorant-vod-db/vod.db)）

---

## 1. 辞書の規模と出典

- **選手辞書** ([players.yaml](file:///C:/Users/Aokki/programing/valorant-vod-db/players.yaml)): **395 名**
  - Tier1: 361 名 / 元Tier1: 31 名 / Tier2: 2 名 / Radiant: 1 名
- **チーム辞書** ([teams.yaml](file:///C:/Users/Aokki/programing/valorant-vod-db/teams.yaml)): **65 チーム**
- **出典**: Liquipedia VCT 2025–2026 各国際リーグ（Americas / EMEA / Pacific / China）および個別チームページ（MURASH GAMING / FENNEL / S2G Esports 等）、vlr.gg、Twitch（各辞書ファイルのヘッダに全URLを記録済み）
- 下書きファイル（[players_draft.yaml](file:///C:/Users/Aokki/programing/valorant-vod-db/players_draft.yaml)、[teams_draft.yaml](file:///C:/Users/Aokki/programing/valorant-vod-db/teams_draft.yaml)、[roster_check.md](file:///C:/Users/Aokki/programing/valorant-vod-db/roster_check.md)）は保持済み。

---

## 2. `player` 特定率の前後

| 時点 | 特定数 / 総数 | 特定率 | 備考 |
|---|---:|---:|---|
| **v1.3 完了時（適用前）** | 368 / 395 | **93.2%** | 未特定 27 本 |
| **v1.4 適用後** | 395 / 395 | **100.0%** | 未特定 0 本（**+27 本回収**） |

---

## 3. v1.3 未特定 27 本の個別結果（回収: 27 / 27 本）

| # | `video_id` | チャンネル | 判定 | 採用 `player` | 照合パターン / `evidence` | タイトル |
|---:|---|---|---|---|---|---|
| 1 | `xxr85gYwv-k` | Daily Dose of Radiant | 回収 | **Ruxic** | `v1.4:title_dash_team_player:Gentle Mates Ruxic` | THAT'S WHAT HE DOES! - M8 Ruxic [EU] #MatchMVP |
| 2 | `XW-9kCh8lpI` | Daily Dose of Radiant | 回収 | **kabzi** | `v1.4:title_dash_player:kabzi` | OUTSTANDING! - kabzi [EU] #MatchMVP |
| 3 | `rNXZelpMN9g` | Daily Dose of Radiant | 回収 | **ComeBack** | `v1.4:title_dash_team_player:BBL Esports ComeBack` | Almost 40 without Overtime!! - BBL ComeBack [EU] #MatchMVP |
| 4 | `KeH4W5bvQs8` | Daily Dose of Radiant | 回収 | **Xdll** | `v1.4:title_dash_team_player:MURASH GAMING Xdll` | What More Can One Clove Do?! - MRG Xdll [APAC] #MatchMVP |
| 5 | `n8jRSkpsnik` | Daily Dose of Radiant | 回収 | **nikku** | `v1.4:title_dash_player:nikku` | 100% KAST with Fade! - nikku [APAC] #MatchMVP |
| 6 | `VvfLmvayQvA` | Daily Dose of Radiant | 回収 | **Hals** | `v1.4:title_dash_team_player:FENNEL Hals` | TOP #10 IN APAC! - FENNEL Hals #MatchMVP |
| 7 | `vLB3uR1X--Q` | Radiant Pro VODs | 回収 | **Derrek** | `v1.4:title_team_player:Cloud9 Derrek` | C9 Derrek Recon Brimstone🛰 Bind MVP VOD! |
| 8 | `wenumpccqEI` | Valorant Pro VODs | 回収 | **Derrek** | `v1.4:title_player_solo:DERREK` | 20 KILLS! DERREK FADE SPLIT PRO RADIANT VALORANT GAMEPLAY! FULL MATCH VOD |
| 9 | `zz3gxOtbsn0` | Valorant Pro VODs | 回収 | **Derrek** | `v1.4:title_player_solo:DERREK` | MVP! 29 KILLS! DERREK SOVA ASCENT PRO RADIANT VALORANT GAMEPLAY! FULL MATCH VOD |
| 10 | `hvyjX1JTWpQ` | Valorant Pro VODs | 回収 | **Derrek** | `v1.4:title_player_solo:DERREK` | MVP! 24 KILLS! DERREK SKYE SPLIT PRO RADIANT VALORANT GAMEPLAY! FULL MATCH VOD |
| 11 | `FOpz_pEltmg` | Valorant Pro VODs | 回収 | **Eggster** | `v1.4:title_player_solo:EGGSTER` | EGGSTER YORU SUNSET PRO RADIANT VALORANT GAMEPLAY! FULL MATCH VOD |
| 12 | `GFOG5r35uqY` | Valorant Pro VODs | 回収 | **Zander** | `v1.4:title_player_solo:ZANDERFPS` | MVP! 22 KILLS! ZANDERFPS ASTRA SUMMIT PRO RADIANT VALORANT GAMEPLAY! FULL MATCH VOD |
| 13 | `YBzY5qT8z0c` | dopamine valorant | 回収 | **Eggster** | `v1.4:title_player_solo:Eggsterr` | 28 KILLS! Eggsterr YORU on ABYSS - Full VOD \| VALORANT RANKED GAMEPLAY |
| 14 | `5Wj0SyIAbIM` | dopamine valorant | 回収 | **Marved** | `v1.4:title_player_solo:Marved` | MVP! Marved - This Is How To Play Sova On Ascent \| PRO VALORANT RANKED GAMEPLAY |
| 15 | `RORG45n4siQ` | Valorant Day | 回収 | **Jamppi** | `v1.4:title_team_player:Team Liquid JAMPPI` | MVP! LIQUID JAMPPI PRO 27+ KILLS SOVA GAMEPLAY IN SUNSET [FULL VOD] |
| 16 | `bS070FtGV_0#m1` | Valorant Day | 回収 | **Jamppi** | `v1.4:title_team_player:Team Liquid JAMPPI` | LIQUID JAMPPI 25 FRAGS SOVA RADIANT GAMEPLAY IN BREEZE [FULL VOD] [Early round engagements] |
| 17 | `bS070FtGV_0#m2` | Valorant Day | 回収 | **Jamppi** | `v1.4:title_team_player:Team Liquid JAMPPI` | LIQUID JAMPPI 25 FRAGS SOVA RADIANT GAMEPLAY IN BREEZE [FULL VOD] [Economic and utility focus] |
| 18 | `bS070FtGV_0#m3` | Valorant Day | 回収 | **Jamppi** | `v1.4:title_team_player:Team Liquid JAMPPI` | LIQUID JAMPPI 25 FRAGS SOVA RADIANT GAMEPLAY IN BREEZE [FULL VOD] [Closing the competitive gap] |
| 19 | `oSysIy8zdYw` | Valorant Day | 回収 | **qck** | `v1.4:title_team_player:LOUD QCK` | TOP FRAG! LOUD QCK JETT RADIANT GAMEPLAY IN ICEBOX [FULL VOD] |
| 20 | `EdWqCY1bOTs` | Valorant Day | 回収 | **Jamppi** | `v1.4:title_team_player:Team Liquid JAMPPI` | MVP! LIQUID JAMPPI 23+ KILLS VIPER GAMEPLAY IN ICEBOX [FULL VOD] |
| 21 | `QUSyBIOLzxM` | Valorant Day | 回収 | **qck** | `v1.4:title_team_player:LOUD QCK` | MVP! LOUD QCK JETT RADIANT GAMEPLAY IN BREEZE MAP [FULL VOD] |
| 22 | `bC7vA3Mlwhw` | Valorant Day | 回収 | **Jamppi** | `v1.4:title_team_player:Team Liquid JAMPPI` | MVP! LIQUID JAMPPI 22+ FRAGS SKYE GAMEPLAY IN SPLIT [FULL VOD] |
| 23 | `fCA2QZhnLuQ` | Valorant Day | 回収 | **qck** | `v1.4:title_team_player:LOUD QCK` | MVP! LOUD QCK 27+ KILLS JETT RADIANT GAMEPLAY IN BIND [FULL VOD] |
| 24 | `HO3jtOB2Jow` | Valorant Day | 回収 | **Jamppi** | `v1.4:title_team_player:Team Liquid JAMPPI` | LIQUID JAMPPI BREACH RADIANT GAMEPLAY IN LOTUS MAP [FULL VOD] |
| 25 | `JjSyw8IzRho` | Valorant MVPs | 回収 | **batujnax** | `v1.4:title_dash_team_player:S2G Esports Batujnax` | Ranked #1 EU Plays Big BRAIN OMEN In Ranked! - S2G Batujnax \| Insane Valorant Ranked Ascent VOD |
| 26 | `YUI6aABoYxE` | Valorant MVPs | 回収 | **nightz** | `v1.4:title_dash_player:Nightz1x` | This is How Ranked #1 NA Plays Neon - Nightz1x \| Insane Valorant Ranked Ascent VOD |
| 27 | `tS1uXCqNCJw` | Valorant MVPs | 回収 | **hiro** | `v1.4:title_dash_team_player:Fnatic Hiro` | This is How #1 EU Plays CYPHER! - FNC Hiro \| Ranked Valorant Split VOD |

---

## 4. 既存特定済み選手の上書き変更一覧（計 22 件）

辞書照合が `high` 確度で既存値と食い違い、既存値が `medium` 確度であったもの、または既存の `title_match` より構造的に明確な型（型1「` - `」、型2「チーム名＋選手名」）・表記正規化に該当するもののみを上書きした。

| # | `video_id` | 変更前 (`conf`) | 変更後 (`conf`) | 変更後 `evidence` | タイトル |
|---:|---|---|---|---|---|
| 1 | `eqOJIY1vIsE` | `brawk` (high) | **canezerra** (high) | `v1.4:title_team_player:Sentinels Canezerra` | Sentinels Duo is GOATED 😭 SEN Canezerra & Brawk Dominate on Haven \| Radiant Clove |
| 2 | `tjfcxhWSd9c` | `TenZ` (high) | **f0rsakeN** (high) | `v1.4:title_dash_team_player:Paper Rex f0rsakeN` | WHEN F0RSAKEN AND TENZ TAKE OVER!!  - PRX f0rsakeN [APAC] #MatchMVP |
| 3 | `_qoeSSbZW0c` | `Aspas` (high) | **Demon1** (high) | `v1.4:title_dash_player:Demon1` | Demon1 Took Over a Lobby With Aspas, florescent & NRG mada! - Demon1 [NA] #MatchMVP |
| 4 | `Sfu54acNKvc` | `Ion` (high) | **ion2x** (high) | `v1.4:title_dash_team_player:ENVY ion` | THE FUTURE of VALORANT - ENVY ion  [NA] |
| 5 | `snLlYzKNq0I` | `TenZ` (medium) | **Mazino** (high) | `v1.4:title_team_player:MIBR MAZINO` | MIBR MAZINO INSANE 28 KILLS RANKED POV VIPER (w/ Timotino) \| VALORANT REPLAY |
| 6 | `sWxAltLAQ-c` | `TenZ` (medium) | **mwzera** (high) | `v1.4:title_team_player:KRÜ Esports MWZERA` | KRÜ MWZERA +30 KILLS RANKED POV CHAMBER \| VALORANT REPLAY |
| 7 | `oaSM_iFAJsA` | `TenZ` (medium) | **Timotino** (high) | `v1.4:title_team_player:100 Thieves Timotino` | 100T Timotino POV Hush on Haven 28-10 K/D |
| 8 | `3eMNsasbjks` | `TenZ` (medium) | **Timotino** (high) | `v1.4:title_team_player:100 Thieves Timotino` | 100T Timotino POV Phoenix on Ascent 36-17 K/D (VALORANT Pro POV) |
| 9 | `E3qscB_ypz8` | `Cryo` (high) | **Cryocells** (high) | `v1.4:title_team_player:100 Thieves Cryo` | 100T Cryo Carry Cypher👁️‍🗨️ Haven MVP VOD! ft. eeiu |
| 10 | `u_odwFDgBQ0` | `brawk` (high) | **canezerra** (high) | `v1.4:title_team_player:Sentinels canezerra` | SEN canezerra Cyrax Hush🧲 POV! ft. brawk |
| 11 | `OI_aeIGkcP4` | `Cryo` (high) | **Cryocells** (high) | `v1.4:title_dash_team_player:100 Thieves Cryocells` | Cryocells DROPS 28 IN RANKED!! - 100T Cryocells on Cypher |
| 12 | `m41_phKwTZQ` | `Ion` (high) | **ion2x** (high) | `v1.4:title_player_solo:ion` | ion DROPS 30+ KILLS & MVP! on Jett \| INSANE Carry on Lotus \| |
| 13 | `J2KODo-Roeo` | `Aspas` (medium) | **Derrek** (high) | `v1.4:title_team_player:Evil Geniuses DERREK` | MVP! 26 ELIMS! EG DERREK PRO SOVA! VALORANT RADIANT GAMEPLAY |
| 14 | `Qusxp-RTzmM` | `Aspas` (medium) | **Eggster** (high) | `v1.4:title_player_solo:EGGSTERR` | MVP! EGGSTERR YORU! VALORANT RADIANT GAMEPLAY |
| 15 | `1Z21MJFCgdg` | `Aspas` (medium) | **Derrek** (high) | `v1.4:title_player_solo:DERREK` | FRACTURE! DERREK PRO CHAMBER! VALORANT RADIANT GAMEPLAY |
| 16 | `52T8OwU-pX8` | `Cryo` (high) | **Cryocells** (high) | `v1.4:title_player_solo:CRYO` | MVP! CRYO INSANE VYSE! VALORANT RADIANT GAMEPLAY |
| 17 | `LUSBqp2buWs` | `Aspas` (medium) | **Derrek** (high) | `v1.4:title_team_player:Evil Geniuses DERREK` | HAVEN! EG DERREK PRO SOVA! VALORANT RADIANT GAMEPLAY |
| 18 | `lInZckxMJSk` | `Aspas` (medium) | **Derrek** (high) | `v1.4:title_player_solo:DERREK` | SPLIT! DERREK PRO CHAMBER! VALORANT RADIANT GAMEPLAY |
| 19 | `U7y6rVqs3eE` | `Cryo` (high) | **Cryocells** (high) | `v1.4:title_player_solo:CRYO` | split! MVP! CRYO! VALORANT RADIANT GAMEPLAY |
| 20 | `M4wqzTfaA0c` | `s0m` (high) | **canezerra** (high) | `v1.4:title_dash_team_player:ENVY Canezerra` | HARD CARRYING S0M ON JETT! - ENVY Canezerra [NA] #MatchMVP |
| 21 | `CY8oMoTvyvQ` | `Curry` (medium) | **ion2x** (high) | `v1.4:title_team_player:ENVY Ion2x` | ENVY Ion2x MVP Performance in Radiant Lobbys \| +Kills 34 Clove Ascend #MatchMVP |
| 22 | `AlPAbxRwGoI` | `Subroza` (high) | **Zander** (high) | `v1.4:title_team_player:100 Thieves Zander` | 100T Zander Carries TSM Subroza in Ranked with BRIM! \| Ranked Valorant Bind VOD |

---

## 5. `conflicts` 一覧（計 1 件）

推測で確定せず、既存値を維持した上で `source_evidence.conflicts.player` に記録した案件:

- `FTZ5LHwNOB8`: 既存 `Oxy` (high, `title_match:oxy`) vs v1.4候補 [`canezerra` (v1.4:title_player_solo:Canezerra), `OXY` (v1.4:title_player_solo:OXY)] — タイトル: This Duo is UNSTOPPABLE 🔥 Canezerra & OXY Dominate Radiant Lobby | Iso 25 Kills

---

## 6. テスト実行結果

- コマンド: `pytest -v`
- 結果: **25 passed**（既存22件 + v1.4辞書・照合ルール・DB再照合テスト3件）
