---
name: html-report
description: Markdown を、Plotly グラフ・Mermaid 図・KaTeX 数式・並べ替え可能な表・画像・生 HTML を埋め込んだ「単一の HTML ファイル」レポートに変換する。レポート・分析結果のまとめ・共有用の1枚 HTML・グラフや数式・図表を含むドキュメントを求められたら、明示的に "html-report" と言われなくても積極的に使う。ただし成果物が Word/PowerPoint/Excel/PDF やサーバ/ビルドを伴う Web アプリ(React 等)は対象外 — 単一 HTML が要件のときに使う。
---

# html-report

Markdown 本文を、Plotly / AG Grid / highlight.js / Mermaid / KaTeX / 生 HTML を
内蔵した **1 枚の HTML レポート**へ組み立てるスキル。

## 設計の要点 (なぜこの形か)

- **本文は最上部の `<script type="text/markdown" id="content">` に入る。** この
  ブロックの中身はブラウザに実行・解釈されない生テキスト (script data) なので、
  Markdown の `<`, `&`, コメント等が壊れず逐語的に保持される (`<template>` だと
  HTML パースされて壊れる)。人間も Claude も**ここだけ編集すればよい**。
- **ライブラリは末尾にまとめて配置。** `<meta charset>` を先頭に保ったまま本文を
  上部に置けるので、編集対象がファイルの先頭に来て扱いやすい。巨大なライブラリ
  blob は末尾なので、編集時は先頭スライスだけ読めば済む。
- **クライアントサイド描画。** ソース (=編集対象) と成果物が同一ファイル。ビルド工程は
  ライブラリ配置の 1 回だけで、本文修正に再ビルドは不要。

## ワークフロー

1. **本文を Markdown で書く。** 通常の Markdown + 生 HTML に加え、数式・コード・
   Mermaid・Plotly が使える。各記法は `references/authoring.md` を参照。
   `examples/sample.md` が全要素入りの実例。
2. **組み立てる。** スクリプトでテンプレートに流し込み、ライブラリを配置する:

   ```bash
   # CDN 参照版 (軽量・閲覧にネット必須。デフォルト)
   python "${CLAUDE_PLUGIN_ROOT}/skills/html-report/scripts/build_report.py" --content report.md --out report.html --title "タイトル"

   # 自己完結版 (ライブラリ + KaTeX フォントを同梱。オフライン共有用)
   python "${CLAUDE_PLUGIN_ROOT}/skills/html-report/scripts/build_report.py" --content report.md --out report.html --inline --title "タイトル"

   # 画像同梱 + ファイル添付 + 自己完結
   python "${CLAUDE_PLUGIN_ROOT}/skills/html-report/scripts/build_report.py" --content report.md --out report.html --inline \
     --attach data.csv fig.png

   # 構文チェックのみ (出力しない)
   python "${CLAUDE_PLUGIN_ROOT}/skills/html-report/scripts/build_report.py" --check --content report.md
   ```

   `${CLAUDE_PLUGIN_ROOT}` はプラグインのルート (Claude Code が自動設定)。スクリプトは
   依存ライブラリのない素の Python 3.10+ で動く (uv 環境なら `uv run` でもよい)。
   `--inline` 時は CDN からライブラリを取得して `~/.cache/html-report-builder/` に
   キャッシュするため初回のみネットが要る (`HTML_REPORT_VENDOR` で保存先変更可)。
   ビルド時に簡易 lint が走り、エラーがあれば中断する (`--force` で続行可)。
   日本語以外のレポートは `--lang en` のように `<html lang>` を指定できる (既定 `ja`。
   `--freeze` 変換時は元 HTML の言語を引き継ぐ)。
3. **確認する。** `report.html` をブラウザで開く。プレビュー手段があれば描画崩れ
   (グラフ・数式・図) を必ず目視確認する。
4. **以後はビルド済み `report.html` が唯一の正本。** 修正は `report.html` 先頭の
   `<script type="text/markdown">` ブロック内を直接 Edit する (Read は先頭スライス
   のみでよい)。ライブラリ部は触らず、再ビルドも不要。
   **入力 `report.md` はビルド後は不要** — 削除してよい。残すと HTML 側の編集が
   反映されず乖離するので、編集は HTML に一本化する。Markdown を取り戻したいときは
   生成 HTML の「⧉ 全コピー」ボタンでいつでも本文を復元できる
   (新しいローカル画像を足すときだけは data URI 同梱のため `.md` から再ビルドする)。

## CDN 版 / 自己完結版の使い分け

- **CDN 版 (default):** ファイルが小さく編集しやすい。閲覧時にネット接続が要る。
  作成・反復作業中はこちらが快適。
- **自己完結版 (`--inline`):** ライブラリと KaTeX の woff2 フォントまで data URI で
  埋め込むので、オフライン・メール添付・長期保管に強い。代わりに数 MB になる
  (Plotly が大半)。**配布が目的なら最終的にこちらにする。**
- CDN 版を後から自己完結版へ変換することもできる:

  ```bash
  python "${CLAUDE_PLUGIN_ROOT}/skills/html-report/scripts/build_report.py" --freeze report.html --out report.offline.html
  ```

ユーザーがオフライン/配布要件を明言していない場合は、デフォルト (CDN) で作成し、
「共有・オフライン保存するなら `--inline` で同梱版も作れる」と一言添えるとよい。

## 本文の書き方

特殊ブロック (Plotly / Mermaid / 数式 / コード) の具体的な記法と注意点は
`references/authoring.md` にまとめてある。新しいレポートを書く前に一読すること。
要点だけ:

- 数式: `$...$` / `$$...$$`
- コード: 言語付きフェンスドブロック ` ```python ` など
- Mermaid: ` ```mermaid ` ブロック
- Plotly: ` ```plotly ` ブロックに `{"data":[...], "layout":{...}}` の JSON
- AG Grid: ` ```aggrid ` ブロックに `{"columnDefs":[...], "rowData":[...]}` の JSON
  (ソート・フィルタ・リサイズ可能なインタラクティブ表)。**既定では使わない** —
  下記「表の使い分け」を参照
- 画像: `![alt](fig.png)` でローカル画像を参照 → ビルド時に data URI 同梱 (matplotlib 等)
- 生 HTML はそのまま埋め込み可

## 表の使い分け (Markdown 表 vs AG Grid)

**既定は通常の Markdown 表を使うこと。** AG Grid (` ```aggrid `) は仮想スクロール
する動的コンポーネントで、**印刷・PDF・PNG 画像化ではまともに表示できない**
(スクリーンショットだと一部しか写らない/崩れる)。レポートは印刷や画像で共有される
ことが多いので、静的な表のほうが安全。

AG Grid を使うのは次のいずれかのときだけ:

- **データが非常に多く**、画面上での並べ替え・絞り込み・ページングが実用上必要なとき。
- **ユーザーが明示的に**「インタラクティブな表で」「ソートできる表で」「AG Grid で」
  などと指示したとき。

迷ったら Markdown 表にする。少数行のデータを AG Grid にしない。印刷/画像での共有が
前提のレポートでは AG Grid を避ける (使う場合はその旨ユーザーに一言添える)。

## 追加機能

- **インタラクティブな表** (AG Grid): ` ```aggrid ` ブロックの `columnDefs` /
  `rowData` で、ソート・フィルタ・列リサイズ・CSV ダウンロード・全画面表示ができる
  表になる (テーマ CSS も JS 内蔵なので `--inline` でもそのまま動く)。**使いどころは
  上記「表の使い分け」を厳守。** 高さの既定 (約 5 行で表内スクロール)・テーマ等の
  詳細は `references/authoring.md`。
- **画像同梱**: ローカル画像を指す `![](...)` / `<img>` はビルド時に data URI 化され
  単一 HTML に同梱される。Markdown は参照形式に変換し base64 を末尾へ退避するので
  編集性を損なわない。matplotlib で図を保存して参照するのが定番。
- **ファイル添付** (`--attach FILE ...`): 任意ファイルを base64 同梱し、末尾の
  「添付ファイル」セクションから Blob ダウンロードできる。
- **コピーボタン**: 生成 HTML のタイトル横に「全コピー」、各見出し横に「見出し単位
  コピー」が自動で付く (執筆側の対応は不要)。
- **目次サイドバー**: 見出しが 3 つ以上あると、ウィンドウ幅が広い (約 1400px 以上)
  ときだけ左側に追従型の目次が自動生成される (スクロール連動ハイライト付き)。
  狭い画面では出ず本文レイアウトには影響しない。執筆側の対応は不要。
- **印刷 / PDF**: 画面専用 UI を隠し、背景色を保ち、改ページを調整した印刷用 CSS を
  内蔵。Cmd/Ctrl+P から PDF 保存できる。AG Grid は印刷時に全行展開を試みるが、
  動的コンポーネントゆえ完全には再現されないので、印刷前提なら Markdown 表にする。
- **構文チェック**: ビルド時に Plotly / AG Grid の JSON 妥当性と中身 (data 系列の
  有無・`field` と `rowData` キーの整合)、コードフェンスや数式 `$` / `$$` の閉じ忘れ、
  ローカル画像存在、HTML タグ開閉、`</script>` 混入を検査。`--check` で検証のみ、
  `--force` で続行。

## 注意点

- 本文中に文字列 `</script>` を入れると `<script>` ブロックが閉じてしまう。
  スクリプトが自動退避するが、手編集で足す場合は `<\/script>` とエスケープする。
- ライブラリのバージョンは `scripts/build_report.py` 冒頭で固定。変更したい場合は
  そこの URL を編集する。
