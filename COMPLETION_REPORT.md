# Valorant ランクVOD検索DB プロトタイプ v1 完了レポート

## 1. リポジトリ情報・コミットハッシュ
- リポジトリ: `C:\Users\Aokki\programing\valorant-vod-db`（ローカル `git init` 済み、push・GitHub作成なし）
- 実装コミットハッシュ: `a4f342b3ebb5887b9735354ef7625c1c1220ac04` (`a4f342b`)
- ブランチ: `master`

## 2. 選定チャンネル数と取得動画数
- 選定チャンネル数: **8 チャンネル**（[sources.yaml](sources.yaml) に選定理由・`rank_tier` を記録）
  - 英語圏 Radiant / Pro POV リプレイ系 6ch (`Valorant DAILY`, `Pro Games Vault`, `RadiantOnly`, `Observo – Pro POVs`, `Valo Pro Replays`, `VALOPIUM`)
  - 英語圏 Radiant 配信者 VOD 1ch (`strikerval`)
  - 日本語 Pro 切り抜き系 1ch (`Meiyの切り抜きch【公認】`)
- 取得動画数: **80 本**（各チャンネル直近 10 本、APIキー不要の `yt-dlp --skip-download --dump-json` でメタデータ取得、動画本体は未ダウンロード）
- サムネイル: `thumbnails/` にローカル保存（特定用途のみ）。ローカル OCR (`rapidocr-onnxruntime`) を実行済み。

## 3. 評価結果（フィールド別特定成功率・confidence別内訳・エージェント別件数）

実行コマンド: `vod-db stats`

### フィールド別特定成功率（分母: 80 本）
| フィールド | 特定数 / 全数 | 成功率 | high | medium | none |
| --- | --- | --- | --- | --- | --- |
| `agent` | 61 / 80 | **76.2%** | 36 | 25 | 19 |
| `map` | 49 / 80 | **61.3%** | 25 | 24 | 31 |
| `player` | 69 / 80 | **86.2%** | 67 | 2 | 11 |
| `patch` | 79 / 80 | **98.8%** | 0 | 79 | 1 |

- パッチ特定は [patch_table.yaml](patch_table.yaml)（公式パッチノート日付 2024〜2026）を使用し、投稿日≠プレイ日の可能性があるため `confidence: medium` 固定（[README.md](README.md) に明記済み）。
- 特定できなかった項目は推測で埋めず `unknown` と理由を `source_evidence` に記録し、エージェント/マップ未特定の **32 本** を `pending_vision.json` に判定待ちリストとして出力。

### エージェント別件数（全30エージェント + unknown）
| Agent | 件数 | Agent | 件数 | Agent | 件数 |
| --- | --- | --- | --- | --- | --- |
| `unknown` | 19 | `Phoenix` | 2 | `Harbor` | 0 |
| `Neon` | 10 | `Raze` | 2 | `Iso` | 0 |
| `Jett` | 8 | `Waylay` | 2 | `KAY/O` | 0 |
| `Clove` | 7 | `Astra` | 1 | `Killjoy` | 0 |
| `Hush` | 7 | `Brimstone` | 1 | `Miks` | 0 |
| `Viper` | 6 | `Omen` | 1 | `Sova` | 0 |
| `Fade` | 4 | `Sage` | 1 | `Tejo` | 0 |
| `Reyna` | 4 | `Skye` | 1 | `Veto` | 0 |
| `Chamber` | 2 | `Breach` | 0 | `Vyse` | 0 |
| `Cypher` | 2 | `Deadlock` | 0 | `Yoru` | 0 |

## 4. 検索 CLI / Web UI 動作確認

### CLI 動作確認
```powershell
vod-db search --agent Jett --limit 5
```
出力結果（5件ヒット）:
- `[Jett | Abyss | Patch 13.11 | tarik] Tarik With His CLEAN Jett Entry | MVP ABYSS RANKED GAMEPLAY (2026-12-01) -> https://www.youtube.com/watch?v=1v__4jUhEm0`
- `[Jett | Abyss | Patch 13.10 | unknown] OPTIMAL Jett Movement 🔥 SEN Canezerra Farms Performance Score | Jett on Abyss (2026-11-30) -> https://www.youtube.com/watch?v=J1sXf31LkHE`
- `[Jett | Abyss | Patch 13.10 | unknown] He is on His Legendary Climb 🔥 Everybody's Out Partying EXCEPT SEN Canezerra | Jett on Abyss (2026-11-28) -> https://www.youtube.com/watch?v=aDk-hw-M1_k`
- `[Jett | unknown | Patch 13.10 | t3xture] Nobody Plays Jett Like t3xture! - GEN t3xture [APAC] #MatchMVP (2026-11-27) -> https://www.youtube.com/watch?v=mcrrMdAT_Ko`
- `[Jett | Corrode | Patch 13.10 | t3xture] HE'S LOCKED IN! - GEN t3xture [APAC] #MatchMVP (2026-11-25) -> https://www.youtube.com/watch?v=7UyeQZl6QLQ`

### Web UI 動作確認
`valorant_vod_db.web.create_handler` によりローカル HTTP サーバを起動し、各エンドポイントへリクエストして正常応答を確認:
- `GET /` -> `200` (HTML 6248 bytes, `VALORANT` タイトル・フィルタUI・サムネイルカード描画確認)
- `GET /api/stats` -> `200` (`total_videos: 80`)
- `GET /api/videos?agent=Jett&map=Abyss` -> `200` (`count: 3`)

## 5. テスト実行結果
```powershell
pytest -v
```
- **9 passed in 0.34s** (`tests/test_db_and_cli.py`, `tests/test_dictionaries.py`, `tests/test_identifier.py`)

## 6. 相談票（詰まった点・確認事項）

### 相談票 1: サムネイル Vision LLM 認識用の API キー未設定
- **件名**: サムネイル画像認識（Vision LLM）用の環境変数キー未設定による判定待ち残存（32本）
- **詰まっていること**: `GEMINI_API_KEY` / `GOOGLE_API_KEY` が PC 側環境変数に設定されていないため、文字マッチおよびローカル OCR（`rapidocr-onnxruntime`）でも特定できなかった 32 本のエージェント/マップ判定（テキストの無いキャラ立ち絵・マップ背景のみのサムネイル）を Vision LLM へ回せず、`unknown` + `pending_vision.json` 出力で停止しています。
- **試したこと**:
  1. 環境変数 `GEMINI_API_KEY` / `GOOGLE_API_KEY` の存在確認（`False`、値は未参照）。
  2. ローカル OCR (`rapidocr-onnxruntime`) を実装・実行し、サムネイル内テキストからの補完を実施（`agent` medium=25件、`map` medium=24件の特定に寄与）。
  3. Gemini Vision 呼び出しフック (`identify_with_gemini_vision`) と判定待ちリスト出力 (`pending_vision.json`) を実装済み。
- **ログ末尾・エラー**: API エラーではなく未設定によるスキップ。`vod-db collect` 出力:
  ```text
  Collected 80 unique videos from sources.yaml.
  Upserted 80 videos into vod.db.
  Pending vision items (missing agent/map & no API key): 32
  ```
- **聞きたいこと**:
  1. AI Pro 特典クレジットの既存プロジェクト等で発行済みの `GEMINI_API_KEY` を PC の環境変数に設定して `vod-db collect` を再実行してよいか？
  2. あるいは v1 時点ではローカル OCR + `pending_vision.json` のまま進め、v2 で Vision バッチ処理を行うか？

---

## 7. 別モデル（Sonnet）レビュー起動文
本環境（`invoke_subagent`）ではレビュー先モデルを Sonnet に固定する指定ができなかったため（`inherit / flash_lite / flash / pro` のみ選択可）、指示書に従い実装完了時点で停止し、以下のレビュー起動文を記載します。

```text
あなたはコードレビュアー（Claude Sonnet）です。
作業ディレクトリ C:\Users\Aokki\programing\valorant-vod-db にある指示書 SPEC-v1.md と、
git show a4f342b3ebb5887b9735354ef7625c1c1220ac04 の差分だけを読み、以下を厳格にレビューしてください。

1. 青木の決定（方式A＝検索DB＋元動画リンク、対象＝イモータル以上のプロ／配信者、言語不問、v1からサムネイル画像認識を入れる）への準拠
2. 禁止・境界（動画ダウンロード/再アップなし、秘密情報の非保存・非露出、ローカルコミットのみ、unknown＋理由の徹底）の遵守
3. DBスキーマ・CLI・Web UI・評価指標・テストの妥当性とバグの有無

指摘事項があれば修正パッチ案または具体的な修正箇所を提示してください。
```
