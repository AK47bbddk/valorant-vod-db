# Valorant ランクVOD検索DB — v1.4 Tier1選手・チーム辞書 指示書

Argon 相談: 可（Muse 許可 2026-12-03）※ロスター調査に Argon を使ってよい

作成: 2026-12-03 / 窓口: Muse / 調査: Argon（モデルIDは起動前に agy models で確認する。前回判明の正IDは gemini-pro-orchestrator-argon）/ 実装: Hydrogen（gemini-4-hydrogen-medium 固定）
前提: v1.3（IDENTIFY_REPORT.md、コミット 5fd52b5）まで完了済みのリポジトリで作業する。FEEDBACK.md の内容を必ず読むこと。

## 青木の提案（採用が確定済み）
Tier1プロの選手名とリーグチーム名のリストを外部ロスターから作り、タイトル等をそのリストに引っ掛けて照合する方式にする。
理由: 従来の player_handles.yaml は特定済み動画からの自動生成で、一度も特定できていない選手が辞書に入らない欠陥があった。

## 作業1: 辞書の構築（調査は Argon、整形は Hydrogen）
- 正本ソース: Liquipedia の VCT 関連ページ（各リーグ Pacific / Americas / EMEA / CN のチームとロスター）を第一候補とし、不足分を vlr.gg 等で補う。取得元URLを辞書ファイルのヘッダに記録する。
- 範囲: 2025〜2026シーズンの Tier1（VCT国際リーグ）全チームと所属選手。加えて、ランクVODに頻出する元Tier1選手（例: TenZ、Marved のような、現在は配信中心でも大会実績のある選手）も「元Tier1」として含める。
- 青木が確認済みの例（辞書に必ず入っていること）: Marved、TenZ、DGZIN、JAMPPI、Ruxic（M8）、Xdll（MRG）、Derrek（C9）、Eggster、Zander、Hals（FENNEL）、ComeBack（BBL）、kabzi、nikku、Hiro（FNC）、qck（LOUD）、Batujnax（S2G）、Nightz1x
- 成果物: `players.yaml`（選手ごとに canonical 表記、別表記・別名、所属/元所属チーム、Tier区分）、`teams.yaml`（チーム名、略称、別表記）。チーム名の略称（例: M8、MRG、C9、FNC、BBL、LOUD、SEN、EG 等）と正式名の対応も持つ。

## 作業2: 照合ルールの実装（FEEDBACK.md の型を実装する）
正規化: 大文字小文字を統一して照合、[EU]・[APAC]・[NA] 等の地域タグは除去、選手名末尾の FPS 等の接尾辞は落として照合（例: ZANDERFPS → Zander）。
型:
1. 「 - 」の後のセグメント: 先頭がチーム名（teams.yaml）なら次の語を選手名、そうでなければ先頭の語を選手名として、players.yaml と照合する。
2. ハイフンなし形: タイトル冒頭や文中の「チーム名＋選手名」（例: C9 Derrek、LIQUID JAMPPI、LOUD QCK）も照合する。チーム名は正式名・略称の両方を対象にする。
3. 選手名単独（例: EGGSTER、MARVED）も、辞書に一意にあれば採用する。ただし一般語と衝突する名前（例: 一般名詞と同形）は、単独形では採用せず前後の文脈（エージェント名や KILLS 等の共起）がある場合のみ採用し、その旨を evidence に残す。
- 既存の特定済み選手を上書きするのは、辞書照合が high 確度で既存値と食い違う場合のみとし、変更は全てレポートに列挙する。決着しない食い違いは conflicts に出す。

## 作業3: 再照合と測定
- 全395本（作業開始時点の全件）のタイトル・概要に適用し、player 特定率の前後を出す。
- 特に未特定だった27本が何本回収できたか、1本ずつ結果をレポートに書く（回収できなかったものは理由）。
- 成果物: `PLAYERS_REPORT.md`（辞書の規模=選手数・チーム数、出典、特定率の前後、27本の個別結果、conflicts、上書き変更の一覧）
- テスト追加・実行、ローカルコミットまで。push・GitHub作成・マージ禁止。秘密情報は扱わない。動画本体のダウンロード禁止。
