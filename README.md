# Valorant ランクVOD検索DB (Valorant Ranked VOD Search DB)

Immortal+ / Radiant / Pro 帯の Valorant ランク戦 YouTube VOD を、**エージェント・マップ・選手・パッチ・キーワード**で検索できるデータベースおよび静的Webサイトです。

- **公開サイト (GitHub Pages)**: https://ak47bbddk.github.io/valorant-vod-db/
- **リポジトリ**: https://github.com/AK47bbddk/valorant-vod-db

## データの出典とポリシー
- **出典**: `sources.yaml` に登録された各 YouTube 公開チャンネルの動画メタデータ（タイトル・概要・サムネイルURL・再生数・投稿日）を取得しています。
- **リンク集方式**: 本サイトおよびリポジトリは動画本体のダウンロード・ホスティング・再配布を行わず、元動画の YouTube URL（複数試合動画の場合はチャプター等の開始時間指定付き）へ直接リンクします。
- **公開対象**: デスマッチ（DM）／チームデスマッチ（TDM）を除外し、エージェント・マップ・選手・パッチの必須4項目が確定した動画のみを公開JSON（`site/data/videos.json`）に出力しています。

## 静的サイトをローカルで開く
`site/index.html` をブラウザで直接開くだけで動作します（ローカルサーバー不要）。

## 更新方法

### 自動・手動更新スクリプト（推奨）
全チャンネルの新着を取得し、未登録動画のみにモード除外＋文字段階の特定（辞書照合含む）を行い、確定分を `site/data/videos.json` に反映します。公開JSONに差分がある場合のみコミット＆push（リモート設定済みの場合）します。

```bash
python update.py
```

- Windows タスクスケジューラに日次タスク `VodDbDailyUpdate`（毎日 21:00 / 未実行時は次回ログオン時実行）として登録可能です。

### 個別 CLI コマンド
```bash
pip install -e . --no-build-isolation --no-deps

# 収集・特定・DB更新
vod-db collect --per-channel 10

# 確定済み動画のみを静的サイト用 JSON に書き出す
vod-db export-site

# 統計・検索・ローカルWeb UI
vod-db stats
vod-db search --agent Jett --map Ascent
vod-db serve
```
