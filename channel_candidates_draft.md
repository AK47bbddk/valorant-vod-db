# Valorant ランクVOD検索DB — v1.2 チャンネル候補リスト（下書き）

- 作成日: 2026-12-02
- 指示書: [SPEC-v1.2-channels.md](file:///C:/Users/Aokki/programing/valorant-vod-db/SPEC-v1.2-channels.md)
- 既存ソース: [sources.yaml](file:///C:/Users/Aokki/programing/valorant-vod-db/sources.yaml)（14チャンネル登録済み）
- パッチ対象期間参照: [patch_table.yaml](file:///C:/Users/Aokki/programing/valorant-vod-db/patch_table.yaml)（2024-01-08 〜 2026-12-01）

## 1. 探索・選定サマリー

- **探索手法**: `yt-dlp` の `ytsearch` を用いた日英中心（＋韓国語・エージェント別・マップ別・主要プロ名）計128クエリおよびWeb検索により、延べ354チャンネルを抽出。既存 `sources.yaml` の14チャンネルとの重複（チャンネルID／ハンドル照合）を除外した上で、リプレイ専門候補および境界候補（切り抜き系・本人系・大会系・解説系）の計60チャンネルについて `/videos` 一覧（直近最大12本）および最新動画メタデータを精査した。
- **選定条件（`replay_aggregator` のみ）**:
  1. プロ／イモータル以上のランク試合を、1試合単位の動画で投稿していること
  2. タイトルまたはサムネイルに選手・キャラ・マップの手がかりがあること
  3. 切り抜き系（複数試合まとめ・リアクション・短尺クリップ集）および本人系（本人の配信VOD・公式サブch）は対象外とすること
  4. 既に `sources.yaml` に登録されているチャンネルと重複しないこと（チャンネルID／ハンドルで照合）
  5. （参考・実運用観点）`patch_table.yaml` の対象期間（2024〜2026年）に含まれる投稿があること

| 項目 | 件数 | 備考 |
|---|---:|---|
| 候補総数（精査対象） | **60** | `sources.yaml` 既存14chとの重複は除外済み |
| **採用見込み**（適合） | **27** | フルVOD系 15ch / 短縮1試合VOD系 10ch / 2024年更新停止（対象期間内） 2ch |
| **見送り** | **33** | 一部適合（本数極少・2023以前停止） 5ch / 不適合（切り抜き・本人・大会・解説等） 28ch |

---

## 2. 候補一覧（全60チャンネル）

| チャンネル名 | URLまたはハンドル | チャンネルID | 言語 | 投稿形式 | 適合判定 | 採用見込み／見送りとその理由 |
|---|---|---|---|---|---|---|
| Valorant Pro VODs | https://www.youtube.com/@ValorantProVods_ | `UCjZTend97TmoVDf31M-Tacg` | en | 1試合フルVOD（24〜53分・中央値32分、最新2026-07） | 適合 | **採用見込み**: プロ／Radiantの1試合フルマッチVOD。全タイトルに選手・キャラ・マップ明記、概要欄にTrackerリンクあり。既存 `@ValorantPro_Vods` とは別ID。 |
| Radiant Pro VODs | https://www.youtube.com/@radiantprovod4review | `UCMdeP_OZiBy0FvGKvxX7JSA` | en | 1試合フルVOD（21〜38分・中央値31分、最新2026-12） | 適合 | **採用見込み**: VCTプロ等の1試合フルVODを高頻度投稿。タイトルに選手・キャラ、概要欄にマップを明記。 |
| 世界のヴァロ視点 \| RADIANT VIEW | https://www.youtube.com/@jpvalorantmvp | `UCvpKuotLH0e6PNFMZP5dBSg` | ja | 1試合ノーカットフルVOD・日本語字幕付（28〜56分・中央値40分、最新2026-12） | 適合 | **採用見込み**: 貴重な日本語リプレイ専門ch。海外プロ／Radiantの1試合ノーカットVODで、全タイトルに選手・キャラ・マップ・スコアを明記。 |
| Ranked Rewind | https://www.youtube.com/@RankedRewind.official | `UC9WduZA5NKRbTBXJ0WneGoQ` | en | 1試合フルVOD（14〜25分・中央値19分、最新2026-12） | 適合 | **採用見込み**: プロの1試合単位ランクVODを毎日投稿。タイトル・概要欄に選手・キャラ・マップ明記、元配信クレジット付き。 |
| Valorant DAYS | https://www.youtube.com/@SWalidSs | `UC9Uuh81BB6x6iHph6d2fV2A` | en | 1試合フルVOD（23〜46分・中央値33分、最新2026-12） | 適合 | **採用見込み**: プロ／Radiantの1試合フルマッチ。タイトルに選手・キャラ（一部マップ）明記。※既存 `Valorant DAILY` と概要欄文面が酷似しており姉妹chの可能性あり（別ID・動画は別だが収集時に重複試合がないか要確認）。 |
| Valorant Radiant | https://www.youtube.com/@ValorantHere | `UCEufyvx-Eb27tAaPZEGk4OA` | en | 1試合フルVOD（20〜44分・中央値31分、最新2026-05） | 適合 | **採用見込み**: Radiant／プロの1試合フルVOD。全タイトルに選手・キャラ・マップ明記。 |
| dopamine valorant | https://www.youtube.com/@dopaminevalorant | `UCF5-CEO0aQsPSTk8oBM5Oeg` | en | 1試合フルVOD（11〜44分・中央値28分、最新2026-10） | 適合 | **採用見込み**: 直近12本すべてがプロの1試合フルVODで、タイトルに選手・キャラ・マップ＋Full VODを明記。※チャンネル概要にclip言及が残るため収集時は長尺VODのみ確認推奨。 |
| Warmup Valorant POVs | https://www.youtube.com/@warmupvlr | `UCX4T57APqtaWhNYULlbxwdQ` | en | 1試合フルPOV VOD（18〜47分・中央値31分、最新2025-12） | 適合 | **採用見込み**: 全タイトルが `[AGENT PRO POV/VOD MAP]` 形式で選手・キャラ・マップ完備。Killjoy/Skye/Waylay/Iso/Sova等の収録も豊富。 |
| Valorant VODS Pro | https://www.youtube.com/@valorantvodspro | `UCRMf3B51HpeWAc4w7Vq-FYQ` | en | 1試合フルVOD（25〜46分・中央値37分、最新2026-05） | 適合 | **採用見込み**: プロ／Radiantの1試合フルVOD。全タイトルに選手・キャラ・マップ明記。 |
| Valorant PRO VODS | https://www.youtube.com/@valorantprovods-v | `UCb5vgvm7nVUunPIzZnhqxBQ` | en | 1試合フルVOD（17〜41分・中央値32分、最新2026-06） | 適合 | **採用見込み**: `PLAYER \| AGENT on MAP - VALORANT RANKED VOD` 形式でメタデータが非常に明瞭。※直近1本のみデスマッチPOV混在（残り11本はランク1試合VOD）。既存 `@ValorantPro_Vods` とは別ID。 |
| VALORANT PRO POV HIGHLIGHTS | https://www.youtube.com/@valorantpropov | `UC2qZyCJrVfwHRQ1tJJnUxUA` | en | 1試合フルPOV VOD（22〜38分・中央値34分、最新2025-04） | 適合 | **採用見込み**: 名称にHIGHLIGHTSとあるが実態は全本22〜38分の1試合フルPOV。タイトルに選手・キャラ・マップ明記。 |
| Valorant pros radiant | https://www.youtube.com/@Valorantprosradiant | `UCsn6NHaKStdEYU7a6BbqZwQ` | en | 1試合VOD（14〜30分・中央値19分、最新2025-02） | 適合 | **採用見込み**: `PLAYER - [ Map - Agent ] #matchmvp` の統一形式で選手・マップ・キャラを確実に特定可能。Tejo・Chamber等も豊富。 |
| AkaiValorant - Topic | https://www.youtube.com/@AkaiRe | `UC2MPVsnSZ0ZDnvY6o3u77Tw` | en | 1試合編集VOD（11〜24分・中央値17分、最新2026-12） | 適合 | **採用見込み**: APAC/NA/EMEAプロ（SugarZ3ro, f0rsakeN, d4v41, TenZ等）の1試合ランクVOD。タイトルに選手・キャラ・マップ明記。※一部TDMウォームアップ混在（12本中1本）。 |
| Pro Val VODs | https://www.youtube.com/@ProValVODs | `UC6yPY44GH3MsIcGqXwylfGg` | en | 1試合フルVOD（15〜48分・中央値23分、公開5本・最新2026-06） | 適合 | **採用見込み**: 公開5本すべてがDFM Meiy・Demon1等の1試合フルVODで選手・キャラ・マップ明記。※公開5本のみ（既存の `Valorant Replays VODs` と同規模）。 |
| VALORANT Cortes | https://www.youtube.com/@VALORANTCortesValorant | `UCCy2C3Ro0q__ohsBg5SXKCg` | pt | 1試合フルVOD（20〜38分・中央値29分、最新2026-12） | 適合 | **採用見込み**: 名称にCortesとあるが実態は20〜38分の1試合フルマッチ。BR/Americasプロ（Sato, tkzin, cortezia, Less, mwzera等）中心でタイトルに選手・キャラ・マップあり。 |
| RadiantMatches | https://www.youtube.com/@RadiantMatches | `UC5_MZufI_c5Iv_FqLr5rPqg` | en | 1試合短縮VOD（12〜19分・中央値15分、最新2026-12） | 適合 | **採用見込み**: 不要時間カットの1試合丸ごとRadiant POV（`#MatchMVP`）。タイトルに選手・キャラ、サムネにキャラ・マップの手がかりあり。 |
| Duelist VOD's | https://www.youtube.com/@DuelistVODs | `UC2-CiKls8GtWWGqJEiEtciA` | en | 1試合短縮VOD（10〜17分・中央値14分、最新2026-12） | 適合 | **採用見込み**: デュエリスト系プロの1試合単位VOD（`#MatchMVP`）。タイトルに選手・キャラ、サムネにマップ・キャラの手がかりあり。 |
| ValoPros | https://www.youtube.com/@ValoPros-s9c | `UCxq26MpAsWJ-uxWBZ9mrvJg` | en | 1試合短縮VOD（9〜22分・中央値13分、最新2026-12） | 適合 | **採用見込み**: 1試合単位のRadiantランクVODを高頻度投稿。タイトル・概要欄ともに選手・キャラ・マップ明記。 |
| Radiant Raw VODs | https://www.youtube.com/@RadiantRawVODs | `UCWmf6iJXjbK0o95NOm83AZg` | en | 1試合短縮VOD（7〜19分・中央値12分、最新2026-12） | 適合 | **採用見込み**: プロの1試合単位Radiant POV（`#MatchMVP`）。タイトルに選手・キャラ、概要欄にTrackerリンク・設定あり。 |
| Valorant-highlights | https://www.youtube.com/@Valorant-highlights-1 | `UCk0dEJ1RNs3h3hoIOftdKtw` | en | 1試合短縮VOD（10〜22分・中央値13分、最新2026-09） | 適合 | **採用見込み**: 名称にhighlightsとあるが1試合単位の `#MatchMVP` POVで、全タイトルに選手・キル数・キャラ・マップ明記（複数試合切り抜き集ではない）。 |
| Radiant Valorant Daily | https://www.youtube.com/@radiantvalorantdaily | `UCKV15QKH_5hor79XFd7oSkA` | en | 1試合短縮VOD（13〜27分・中央値15分、最新2026-03） | 適合 | **採用見込み**: `#MatchMVP` 形式の1試合単位POV。タイトルに選手名、概要欄・サムネにキャラ・マップ明記。 |
| Radiant VODS | https://www.youtube.com/@radiantvods-q3q | `UC6sxeKPIyi9Qhh6tDGwCOCg` | en | 1試合短縮VOD（8〜17分・中央値11分、最新2026-12） | 適合 | **採用見込み**: `#MatchMVP`/`#TeamMVP` 形式の1試合単位POV。タイトルに選手名、概要欄・サムネにキャラ・マップ明記。既存 `Radiant Vods (@RadiantVodsVlr)` とは別ID。 |
| ValoSanity | https://www.youtube.com/@ValoSanity | `UCawiz_BfduOf3Pm6ZVb6qZQ` | en | 1試合短縮VOD（8〜15分・中央値11分、最新2026-12） | 適合 | **採用見込み**: 不要パートをカットした1試合単位のFull Radiant POV。タイトルに選手名、概要欄・サムネにキャラ・マップの手がかりあり。 |
| ValoGrind | https://www.youtube.com/@ValoGrind-vg | `UCxha5BlexalALLoCi5uDmdQ` | en | 1試合短縮VOD（8〜12分・中央値9.5分、最新2026-10） | 適合 | **採用見込み**: 1試合単位の短縮編集 `#matchmvp` POV。タイトルに選手名、概要欄・サムネにキャラ・マップ明記（※やや短尺寄り）。 |
| Radiant Replays | https://www.youtube.com/@RadiantReplays-o4o | `UCRIcRDbTwJA9-JoMKkfIBhQ` | en | 1試合短縮VOD（10〜16分・中央値13分、公開3本・最新2026-11） | 適合 | **採用見込み**: 2026年11月開始の新規ch。公開3本のみだが全本1試合単位の `#MVP` Radiant POVでタイトル・概要欄に選手・キャラ・マップあり（※本数少なめ）。 |
| Valorant MVPs | https://www.youtube.com/@Valorant-MVPs | `UCU2i03EZTAAYTvH6vWdo-5w` | en | 1試合短縮〜フルVOD（10〜26分・中央値17分、最新2024-11） | 適合 | **採用見込み**: 全タイトルに選手・キャラ・マップ明記の1試合ランクVOD（Astra/Omen等も収録）。※2024年11月で更新停止だが `patch_table.yaml`（2024〜2026）対象内。 |
| Valorant Day | https://www.youtube.com/@ValorantDay | `UCI9PQH75bj-IgDNP6ruQrdw` | en | 1試合フルVOD（20〜49分・中央値33分、最新2024-04） | 適合 | **採用見込み**: 全タイトルに選手・キャラ・マップ＋`[FULL VOD]` 明記のノーカット1試合VOD。※2024年4月で更新停止だが `patch_table.yaml`（2024〜2026）対象内。 |
| RadiantDaily | https://www.youtube.com/@RadiantDailyVODs | `UCdKca7uctYgTzqZE07zAP0g` | en | 1試合短縮編集（4〜11分・中央値9.5分、公開4本・最新2026-11） | 一部適合 | **見送り**: 公開4本のみと母数が少なく、最新作が4分22秒とハイライト寄りの短尺カットになっているため様子見。 |
| Radiant VODs | https://www.youtube.com/@Radiant_VODs | `UCHQ6RAlJWCK6SHX1tUfS59g` | en | 1試合フルVOD（25〜33分、公開2本・最新2025-08） | 一部適合 | **見送り**: 形式は条件適合だが公開2本のみで2025年8月以降更新停止しているため見送り。 |
| Insomnia pov | https://www.youtube.com/@Insomniapov | `UCoQuTKeymeImRN-GcQoXBqQ` | en | 1試合POV（17分、公開1本） | 一部適合 | **見送り**: 公開動画が1本のみでチャンネルとしての継続性・実績が確認できないため見送り。 |
| Valorant PRO VOD | https://www.youtube.com/@valorantprovod9832 | `UCf8jS7scfsgX5eaQgjUlupQ` | en | 1試合フルVOD（18〜41分・中央値33分、最新2023-05） | 一部適合 | **見送り**: 形式は1試合フルVODだが2023年5月で更新停止しており、`patch_table.yaml`（2024〜2026）の対象外かつ旧環境のため見送り。 |
| Radiant Replays | https://www.youtube.com/@RadiantReplays | `UCLS9xYDLPeBWd0XxqXWO_iw` | en | 1試合短縮編集（8〜15分・中央値9分、最新2023-08） | 一部適合 | **見送り**: 2023年8月で更新停止（`patch_table.yaml` 対象外・旧環境）かつ8〜9分の短縮編集が中心のため見送り。 |
| Valorant Replays | https://www.youtube.com/@valorantreplays6259 | `UCfmG4hZWRkkt9NrBa0BhMxQ` | en | 1試合VOD＋ミーム短尺混在（27秒〜40分、最新2022-01） | 不適合 | **見送り**: 2022年1月で更新停止（対象外）かつ直近動画が27〜29秒のミーム動画のため見送り。 |
| Pros in Action | https://www.youtube.com/@ProValReplays | `UCEaEGC5YjZ-pW9QKFh1Z_7g` | en | 複数試合・DM混在（30〜60分、公開5本・最新2024-07） | 不適合 | **見送り**: 公開5本のみ・2024年7月停止に加え、57分のデスマッチ動画や3試合まとめ動画が混在し1試合単位の要件を満たさない。 |
| Valorant-RePlay | https://www.youtube.com/@valorant-replay | `UCy2X2AKksDEzlqHJgLJevKw` | en | 名場面・企画・編集VOD混在（9〜15分・中央値11.5分、最新2026-12） | 不適合 | **見送り**: 「5-Kill Round」「Keeoh Challenge」等のクリップ・企画動画が多く、タイトルのキャラ・マップ手がかりも乏しいため見送り。 |
| VALORANT Spikeace | https://www.youtube.com/@VLRSpikeAce | `UC2ArBb_iWk0HLvwJ_7DmivA` | en | VCT大会・2試合まとめ・短縮編集混在（8〜16分・中央値9分、最新2026-11） | 不適合 | **見送り**: VCT公式大会動画や `(2in1)` 複数試合動画・短尺ハイライトが混在するため見送り。 |
| Valorant Mure | https://www.youtube.com/@valorantmure | `UCzfQmuLyGVaTidNBfOC_YIw` | en | ハイライト集・短縮編集混在（8〜15分・中央値8.6分、最新2026-02） | 不適合 | **見送り**: 直近動画がVCTクラッチ集・エース集など切り抜きまとめへ移行しているため見送り。 |
| PRX Primmie | https://www.youtube.com/@PRXPrimmieFAN | `UCfA7rk95apDeRLoNfFStB1g` | en | リアクション切り抜き・編集VOD混在（6〜30分・中央値11分、最新2026-11） | 不適合 | **見送り**: FNSリアクション切り抜きや単選手スペシャル動画と `#matchmvp` が混在しておりリプレイ専門ではない。 |
| ValorenTV | https://www.youtube.com/@ValorenTV | `UCJXnDA0MWbPS_xrnF0thq8A` | en | VCT短尺クリップ主体（51秒〜13分・中央値85秒） | 不適合 | **見送り**: VCTや配信者の短尺クリップが主体の切り抜き系チャンネルのため対象外。 |
| Valorant Dodi | https://www.youtube.com/@ValorantDodi | `UCWUAIlIL0HZWwkQ7XfahzPA` | en | VCT大会リアクション編集（8〜38分・中央値26分） | 不適合 | **見送り**: VCT大会に対するストリーマーのリアクションまとめ専門（切り抜き系・ランク試合ではない）。 |
| Valorant Repack | https://www.youtube.com/@ValorantRepack | `UCDgVefIBjEjHuImh-wJU7HA` | en | VCT大会リアクションまとめ（20〜48分・中央値31分） | 不適合 | **見送り**: VCT予選等のストリーマーリアクション集（切り抜き系・ランク試合ではない）。 |
| VCT Val | https://www.youtube.com/@Vctval | `UCES_9PPMlBWcPpYIwrz5URA` | en | VCTニュース・リアクション・大会クリップ（8〜36分） | 不適合 | **見送り**: VCT大会のハイライトおよびリアクション切り抜き専門のため対象外。 |
| Daily Valorant | https://www.youtube.com/@DailyValorantqq | `UC_9W6Z5Y3lDpLk47Y_y5ITQ` | en | VCT公式大会ハイライト（18〜40分・中央値30分） | 不適合 | **見送り**: VCT公式大会の試合ハイライト専門であり、ランク試合の1選手POVリプレイではない。 |
| WOTO | https://www.youtube.com/@woto-96 | `UCX-U4cUuBNVWoUBWHEs_zjw` | en/zh | VCT CNプロ複数人ハイライト集（7〜14分・中央値9.6分） | 不適合 | **見送り**: 複数選手・複数試合の好プレーをまとめた切り抜き集であり、1試合単位ではない。 |
| VALORANT - Protatomonster | https://www.youtube.com/@VALORANTProtatomonster | `UCdlvbGGgwfF97wlH7rC8Qng` | en | 珍プレー・好プレーまとめ（13〜21分） | 不適合 | **見送り**: クリップ投稿を編集したハイライト・エンタメまとめch（切り抜き系）のため対象外。 |
| Keizz | https://www.youtube.com/@1keizz | `UCSZN8yY8J1NsnwB9DeCc1Bw` | en | VCT・プロ選手モンタージュ集（5〜31分） | 不適合 | **見送り**: VCTベストフリック・エース集などの切り抜きモンタージュ専門のため対象外。 |
| haunt | https://www.youtube.com/@hauntVLR | `UCbcCXkUzOm4Hxfy1sTuPuDg` | en | 単選手（PRX something）編集・モンタージュ（10〜20分、最新2026-08） | 不適合 | **見送り**: 特定1選手（something）専属のファン切り抜き／モンタージュ寄り編集chのため対象外。 |
| DemonFan | https://www.youtube.com/@Demonfan11 | `UC8BKXQWxI1UkWVlZb9HgHZw` | en | 単選手ファン雑多アーカイブ（5分〜110分） | 不適合 | **見送り**: Demon1中心だがデスマッチ・サーフィン・約2時間無編集配信等が混在し、1試合単位のランクVOD専門ではない。 |
| BOMMAN ESPORTS | https://www.youtube.com/@bomman91 | `UCPlbTGyorIBNXL3pPnaOxzg` | vi | POV解説・スクリム・リアクション混在（15〜67分、最新2026-12） | 不適合 | **見送り**: ベトナムの配信者・解説者によるPOV分析／リアクション／スクリム混在ch（他タイトル言及もあり）で純粋なリプレイ専門ではない。 |
| E-Sports_GG【VALORANT 大会ハイライト】 | https://www.youtube.com/@EsportsGG-VALORANT | `UC0FUMakBJHsRrfKCGQuWnRA` | ja | 競技大会ハイライト集（17〜77分） | 不適合 | **見送り**: VCT/VCJなど公式大会の選手・チーム別ハイライト集であり、ランク1試合VODではない。 |
| Car Official | https://www.youtube.com/@CarOfficial | `UCbf5oODO11kvNP0sTt02kVw` | en | 公式大会・オフシーズン大会試合（22〜56分） | 不適合 | **見送り**: VCTやオフシーズン大会のチーム戦投稿が中心で、ランク試合POVではない。 |
| Hamilton | https://www.youtube.com/@arwischiu | `UCWeg2V4qzEivKeT55RZaa0Q` | zh-TW | 雑多ゲーム個人ch（1分〜19分、公開9本） | 不適合 | **見送り**: Lethal Company等の雑多ゲームが主体の個人chで、VALORANT動画はごく一部。 |
| TenZ Replay | https://www.youtube.com/@tenzreplay | `UC1_PJ9hWfuurTjmcBkNlo4A` | en | 本人公式サブchのランク動画（19〜31分） | 不適合 | **見送り**: チャンネル概要欄に "Official 2nd channel of @TenZ" と明記された本人系チャンネルのため対象外。 |
| oxyRAW | https://www.youtube.com/@oxy_RAW | `UCG-rLa571fsOGeolWSLWy1A` | en | 本人公式サブchの無編集ランク動画（18〜54分） | 不適合 | **見送り**: チャンネル概要欄に "Official 2nd Channel of Oxy" と明記された本人系チャンネルのため対象外。 |
| Haeyoday | https://www.youtube.com/@haeyoday | `UCHUMCTTBmxODFAdibMC7v7Q` | en | 本人プレイ・ガイド動画（9〜66分） | 不適合 | **見送り**: 元Radiant1位プレイヤー本人のチャンネル（本人系・ガイド系）のため対象外。 |
| Im Muted - Valorant | https://www.youtube.com/@ImMutedValorant | `UC-fxXNYKuaVHb7a5qIOT0nQ` | en | 本人無実況フルゲームプレイ（18〜42分） | 不適合 | **見送り**: 投稿者自身のプレイ動画ch（本人系）であり、プロ／イモータル以上の確証もないため対象外。 |
| wintR | https://www.youtube.com/@itswinterval | `UCruhxNVjFZghfjT5HjBYxyQ` | en | 本人プレイ・設定動画（9〜34分） | 不適合 | **見送り**: 一般Immortalプレイヤー本人のチャンネル（本人系）のため対象外。 |
| HyeopJun | https://www.youtube.com/@Hyeopjun | `UCc5LaJlWqlQ6d2whZa5bjYQ` | ko | 本人プレイ動画（9〜15分） | 不適合 | **見送り**: 韓国Radiant Phoenix専プレイヤー本人のチャンネル（本人系）のため対象外。 |
| KGL | https://www.youtube.com/@KGLoff | `UCvxtKOR6P6RYu11TvIZee6w` | en | イニシエーター解説・VODレビュー（14〜33分） | 不適合 | **見送り**: コーチング・解説系チャンネルであり、1試合リプレイ専門ではない。 |
| ごしお | https://www.youtube.com/@gosiofps | `UCQTBBwHEoi9yunJwNPvlsXQ` | ja | 立ち回り解説・分析動画（20分前後） | 不適合 | **見送り**: 元Radiantによる立ち回り解説・分析系チャンネルであり、1試合リプレイ専門ではない。 |

---

## 3. 実装フェーズ（Hydrogen）向け申し送りメモ

1. **既存chとの類似名・別IDの確認済み事項**:
   - `Valorant Pro VODs (@ValorantProVods_ / UCjZTend97TmoVDf31M-Tacg)` と `Valorant PRO VODS (@valorantprovods-v / UCb5vgvm7nVUunPIzZnhqxBQ)` は、いずれも既存の `Valorant Pro Vods (@ValorantPro_Vods / UCID09EBzwuDjF9BtQ7b7DDA)` とは別チャンネルID・別動画であることを確認済み。
   - `Radiant VODS (@radiantvods-q3q / UC6sxeKPIyi9Qhh6tDGwCOCg)` は、既存の `Radiant Vods (@RadiantVodsVlr / UCUcLr2-viYPowgFhZLCtpjw)` とは別チャンネルIDであることを確認済み。
   - `Valorant DAYS (@SWalidSs / UC9Uuh81BB6x6iHph6d2fV2A)` は、既存の `Valorant DAILY (UCOR8JcMRg_cFKx0etV5zXBQ)` と概要欄の定型文が同一であり同一運営者の姉妹チャンネルの可能性がある（ID・投稿動画は別）。収集時に試合内容の重複がないか確認推奨。
2. **デスマッチ／TDMの軽微混在（収集時フィルタ推奨）**:
   - `Valorant PRO VODS (@valorantprovods-v)`: 直近12本中1本が `DEATHMATCH (DM)` POV。
   - `AkaiValorant - Topic (@AkaiRe)`: 直近12本中1本が `Drift TDM` ウォームアップ動画。
   - `dopamine valorant (@dopaminevalorant)`: 直近12本はすべてFull VODだが、チャンネル概要欄にclip文言が残っているため念のためタイトル確認推奨。
3. **本数・更新時期の補足**:
   - `Pro Val VODs`（公開5本）、`Radiant Replays (@RadiantReplays-o4o)`（公開3本）は10本未満の小規模チャンネル。
   - `Valorant MVPs`（最終2024-11）および `Valorant Day`（最終2024-04）は現在更新停止中だが、`patch_table.yaml` の対象期間（2024〜2026）内の良質な1試合VODのため採用見込みに含めている。
4. **多言語の有望チャンネル**:
   - 日本語: `世界のヴァロ視点 | RADIANT VIEW (@jpvalorantmvp)`（1試合ノーカット・日本語字幕付）
   - ポルトガル語: `VALORANT Cortes (@VALORANTCortesValorant)`（BR/Americasプロ中心の1試合フルVOD）

---

## 4. 参考: `sources.yaml` 既存登録済みチャンネル（14ch・重複除外対象）

| チャンネル名 | チャンネルID |
|---|---|
| `Valorant DAILY` | `UCOR8JcMRg_cFKx0etV5zXBQ` |
| `Pro Games Vault` | `UCBAi7A4S68Ko4_mcYPBEMpA` |
| `RadiantOnly` | `UCC4dPnuJY4P1zO84UgTswIQ` |
| `Observo – Pro POVs` | `UC8ijiXL9tLtSkRfu_tFZNWg` |
| `Valo Pro Replays` (`@ValoProReplays`) | `UCh7NCnaTPe4aghPmJz4qRRQ` |
| `VALOPIUM` | `UC-nK_RyvYeSikYYhklfLjbQ` |
| `Radiant MVPS` (`@radiantmvps`) | `UCMDPWwB2ktPaNgZHwdAo_HQ` |
| `Daily Dose of Radiant` (`@DailyDoseOfRadiant`) | `UCsF_z4z9DKMCFDc8uMWKpow` |
| `Valorant Pro Vods` (`@ValorantPro_Vods`) | `UCID09EBzwuDjF9BtQ7b7DDA` |
| `Elite MVPs VALORANT` (`@EliteMVPS`) | `UCXqxAKJXbTADQLEKm5JL-wg` |
| `VALORANT Pro Player POVs` (`@VALORANTProPlayerPOVs`) | `UCSLuTlbWckf6IlGOSktI3JQ` |
| `Valorant Replays VODs` (`@ValorantReplaysVODs`) | `UCQVBYjWWnEfVwhYt94ladZA` |
| `ONE CLIP MIND` (`@ONECLIPMIND`) | `UCdDpLdQr_q_EQKLhuls5bPw` |
| `Radiant Vods` (`@RadiantVodsVlr`) | `UCUcLr2-viYPowgFhZLCtpjw` |
