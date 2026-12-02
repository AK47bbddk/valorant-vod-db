# Valorant ランクVOD検索DB — v1.1 ソース方針変更 指示書

作成: 2026-12-02 / 窓口: Muse / 実装メイン: Agy Gemini 4 Hydrogen（--model gemini-4-hydrogen-medium 固定）
前提: v1（コミット a4f342b / 380ae5b / Vision 8962eed）の続き。SPEC-v1.md の決定事項はこの指示書と矛盾する点だけ置き換える。

## 青木の決定（2026-12-02、一覧レビュー後のフィードバック）
1. **切り抜きチャンネルはやめる。** カテゴリ pro_clip は廃止。Meiyの切り抜きch は sources から外し、その動画はDBから除外する（削除理由をレポートに残す）。
2. **本人の動画（配信者・選手本人のチャンネル）もできるだけやめる。** strikerval（streamer_vod）は sources から外し、その動画もDBから除外する。
3. **複数試合が1本に入っている動画は、1試合=1エントリに割る。** 各エントリのURLは時間指定（https://www.youtube.com/watch?v=<id>&t=<開始秒>s）にし、DBに start_sec を持たせる。対象は残すソースの中で該当する動画（長い配信VOD形式のもの）。試合の区切りが特定できない動画は無理に割らず、1エントリのまま「複数試合の可能性あり」と evidence に残す。
4. **リプレイ専門チャンネルを増やす。** 青木の提示例: @ValoProReplays、@radiantmvps、および YouTube 検索「Valorant Replay」で見つかる同系統のチャンネル。
   - 既存の replay_aggregator 6ch（Valorant DAILY / Pro Games Vault / RadiantOnly / Observo – Pro POVs / Valo Pro Replays / VALOPIUM）は維持する。@ValoProReplays が既存 Valo Pro Replays と同一チャンネルかはハンドルで照合し、同一なら重複追加しない。
   - 新規は合計 12〜15 チャンネル程度を目安に、replay_aggregator のみを追加する。選定条件: プロ／イモータル以上のランク試合を1試合単位で投稿している、タイトルかサムネイルに選手・キャラ・マップの手がかりがある。切り抜き系・本人系は選ばない。
   - 各チャンネルの選定理由を sources.yaml に1行ずつ記録する。

## 作業内容（1起動=この1タスク）
1. sources.yaml を上記で更新（clip / streamer_vod を除去、replay_aggregator を追加）。
2. DBを作り直すか、差分で更新する: 除外チャンネルの動画をDBから消し、新規チャンネルから各10本を目安に収集・特定（文字マッチ＋OCR、未特定は pending_vision に残す。Visionラウンドは次回に分けてよい）。
3. 複数試合動画の分割: スキーマに start_sec（NULL可）を追加し、分割したエントリは url に &t= を付ける。分割の根拠（チャプター・概要欄のタイムスタンプ等）を evidence に残す。根拠が無いものは分割しない。
4. Web UI / CLI の検索結果に start_sec が反映されること（リンクが時間指定になる）。
5. テストを追加・実行し、結果をレポートに書く。

## 完了レポート（SOURCES_REPORT.md に数字で）
- チャンネルの増減（外したもの・足したものと理由）、最終チャンネル数
- 動画総数の前後、除外した本数、新規収集した本数
- フィールド別特定成功率（agent / map / player / patch）の最新値
- 分割した動画とエントリ数（根拠があったものだけ）
- エージェント別件数の最新表

## 禁止・境界（v1から継続）
- 動画の再アップ・本体ダウンロード禁止（サムネイルのローカル保存は特定用のみ可）
- 秘密情報は扱わない。APIキーが必要になったら作らず相談票で止める
- push・GitHub作成・マージ禁止。ローカルコミットまで
- 取れない情報は推測で埋めない（unknown＋理由）
