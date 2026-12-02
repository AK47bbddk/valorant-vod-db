# Valorant ランクVOD検索DB — v2 公開・自動更新 完了レポート

実施日: 2026-12-03

## 1. DM／TDM除外の実施結果
- **既存DBからの削除本数**: **2本**（削除前 395本 → 削除後 393本）
  - `6ulQk59PT6w`: `PRO AIM WARMUP! T1 TenZ Shows AIM | VALORANT Drift TDM #5`（TenZ / Drift TDM）
  - `JO9romdm0JI`: `EG DGZIN | 3x MVP DEATHMATCH (DM)  |VALORANT PRO POV`（dgzin / Deathmatch）
- **判定ルールの概要** (`src/valorant_vod_db/collector.py` の `detect_non_ranked_mode`):
  - タイトル・概要のキーワード判定（単語境界 `\b` 付きで `deathmatch` / `team deathmatch` / `tdm`、タイトル内の `dm`、日本語 `デスマッチ` / `チームデスマッチ` / `チーデス`）
  - TDM専用マップ判定（`Drift` / `Kasbah` / `Piazza`、および TDM/warmup 文脈を伴う `District` / `Glitch`）
  - 誤判定防止: `admin`・`diamond`・`random` 等の部分一致、`stick drift`、概要欄の `DM me`、単なる `glitch` 等は除外しない
  - 除外時は `video_id`・判定根拠・タイトルをログ出力し、DBへ登録しない
- **テスト結果**:
  - `pytest -q`: **29 passed**（新規追加: `tests/test_mode_filter.py`、`tests/test_export_site.py` を含む全29件パス）

## 2. 静的サイト・公開状況
- **公開状態**: **サイト一式は完成・ローカルコミット済み・pushだけ未実施**
  - 理由: 本PCに `gh` CLI がインストールされておらず、GitHubリポジトリの新規作成とリモートpushを実行できなかったため。
- **公開リポジトリURL（予定）**: `https://github.com/AK47bbddk/valorant-vod-db`
- **GitHub Pages URL（予定）**: `https://ak47bbddk.github.io/valorant-vod-db/`
- **公開動画件数**: **405件**（`site/data/videos.json` 出力件数。必須4項目＝エージェント・マップ・選手・パッチがすべて確定済みの動画のみ公開）
- **作成した主なファイル**:
  - 書き出しコマンド: `vod-db export-site`（`src/valorant_vod_db/db.py` の `export_confirmed_videos`、`src/valorant_vod_db/cli.py`）
  - 静的サイト: `site/index.html`, `site/style.css`, `site/app.js`, `site/data/videos.json`, `site/data/videos.js`（サーバー不要・日本語UI・エージェント/マップ/選手/パッチ絞り込み・キーワード検索・並び替え対応）
  - Pages用ワークフロー: `.github/workflows/pages.yml`
  - `README.md` にサイトURL・データ出典・更新方法を追記

## 3. 自動更新（`update.py` ＋ タスクスケジューラ）
- **更新スクリプト**: `update.py`
  - `sources.yaml` の全チャンネルから新着メタデータを取得し、未登録動画のみにモード除外＋文字段階の特定（辞書照合含む）を実施
  - 確定分のみ `site/data/videos.json` に書き出し、未確定は `vod.db` / `pending_vision.json` に pending として保持（非公開）
  - 公開JSONに差分がある場合のみ自動コミット＆push（リモート未設定時はローカルコミットのみ）
- **Windowsタスクスケジューラ**:
  - タスク名: `VodDbDailyUpdate`
  - 状態: `Ready`
  - スケジュール: 毎日 `21:00`（`2026-12-03T21:00:00+09:00`〜）
  - 未実行時設定: `StartWhenAvailable = True`（PC停止等で21:00に実行できなかった場合、次回起動・ログオン時に実行）
- **初回手動実行結果** (`python update.py --per-channel 5`):
  - 取得候補: 203件（うち既存の除外対象2件 `JO9romdm0JI`, `6ulQk59PT6w` をモード除外でブロック）
  - 未登録ランク候補: 23件
  - 特定結果: **確定 12件**（公開JSONへ追加）／ **未確定 11件**（pending として内部保持・非公開）
  - 公開JSON出力件数: **405件**（393件 → 405件）
  - Git処理: ローカルコミット完了（`chore: update VOD data (2026-12-03 01:20)`）、pushはリモート未設定のためスキップ

## 4. 相談票（GitHub作成・push・Pages有効化の手順）

| 項目 | 内容 |
|---|---|
| 事象 | `gh` CLI がPCに無いため、`AK47bbddk/valorant-vod-db` の作成・push・GitHub Pages有効化のみ未実施 |
| 影響 | サイト・データ・自動更新タスクはローカルで動作準備完了しているが、GitHub上の公開と自動pushがまだ繋がっていない |
| 青木にお願いしたい手順 | 下記1〜3の順で操作をお願いします（約2分） |

### 青木が実施する手順
1. **GitHubで新規リポジトリを作成する**
   - GitHub（アカウント `AK47bbddk`）にログインし、右上の `+` → **New repository** を開く
   - Repository name に `valorant-vod-db` を入力（Public を選択、README や `.gitignore` は追加せず空のまま **Create repository**）
2. **ローカルから初回 push する**
   - PowerShell でリポジトリフォルダを開き、以下を実行：
     ```powershell
     cd C:\Users\Aokki\programing\valorant-vod-db
     git remote add origin https://github.com/AK47bbddk/valorant-vod-db.git
     git push -u origin master
     ```
   - （もし既に `origin` がある場合は `git push -u origin master` のみ）
3. **GitHub Pages を有効化する**
   - リポジトリの **Settings** → 左メニュー **Pages** を開く
   - **Build and deployment** の **Source** を **GitHub Actions** に変更する（同梱の `.github/workflows/pages.yml` が自動で `site/` を公開します）
   - 数分後、`https://ak47bbddk.github.io/valorant-vod-db/` で公開が確認できます。以後は `update.py`（および毎日の `VodDbDailyUpdate`）が差分を自動で `git push` し、Pages も自動更新されます。
