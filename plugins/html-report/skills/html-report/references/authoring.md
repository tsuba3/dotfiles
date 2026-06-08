# レポート本文の書き方 (authoring guide)

本文は **Markdown** で書く。通常の Markdown 記法に加えて、以下の特殊ブロック /
記法が使える。本文は最終的に `report.html` の最上部
`<script type="text/markdown" id="content">` に入り、ブラウザ側で
markdown-it → 各種ライブラリでレンダリングされる。

## 目次
- [基本 Markdown / HTML](#基本-markdown--html)
- [数式 (KaTeX)](#数式-katex)
- [コードスニペット (highlight.js)](#コードスニペット-highlightjs)
- [Mermaid 図](#mermaid-図)
- [Plotly グラフ](#plotly-グラフ)
- [画像の埋め込み (matplotlib 等)](#画像の埋め込み-matplotlib-等)
- [ファイル添付](#ファイル添付)
- [Markdown コピーボタン](#markdown-コピーボタン)
- [構文チェック](#構文チェック)
- [編集時の注意](#編集時の注意)

---

## 基本 Markdown / HTML

見出し・リスト・表・引用・リンク・画像など CommonMark + linkify が使える。
`html: true` なので **生 HTML をそのまま埋め込める**（`<div>`, `<details>`,
`<iframe>` 等）。複雑なレイアウトが必要なら HTML を直接書いてよい。

```markdown
## 見出し
- 箇条書き
| 列A | 列B |
|----|----|
| 1  | 2  |

<details><summary>折りたたみ</summary>HTML も書ける</details>
```

## 数式 (KaTeX)

インラインは `$ ... $`、ディスプレイは `$$ ... $$`。texmath が markdown 処理の
**前**に数式を切り出すので、`$x_1 + x_2$` のように `_` や `*` を含んでも
emphasis として壊れない。

```markdown
質量とエネルギーの関係は $E = mc^2$。

$$
\int_0^1 x^2\,dx = \frac{1}{3}
$$
```

## コードスニペット (highlight.js)

言語を指定したフェンスドコードブロックは自動でハイライトされる。

````markdown
```python
def greet(name: str) -> str:
    return f"Hello, {name}"
```
````

言語名を省略した場合はプレーン表示になる。対応言語名は highlight.js のものに従う
(`python`, `dart`, `typescript`, `bash`, `json`, `yaml`, `sql`, `rust` など)。

## Mermaid 図

` ```mermaid ` ブロックに Mermaid 記法を書く。flowchart / sequence / gantt /
class / state / pie などが使える。

````markdown
```mermaid
graph LR
  A[ユーザー] --> B{認証}
  B -->|OK| C[ダッシュボード]
  B -->|NG| D[ログイン画面]
```
````

## Plotly グラフ

` ```plotly ` ブロックに **Plotly figure の JSON** を書く。トップレベルキーは
`data`(必須), `layout`(任意), `config`(任意)。`data` は Plotly のトレース配列を
そのまま書く。

````markdown
```plotly
{
  "data": [
    {"x": ["1月","2月","3月"], "y": [120, 200, 150], "type": "bar", "name": "売上"}
  ],
  "layout": {"title": "月次売上", "yaxis": {"title": "万円"}}
}
```
````

複数トレース・散布図・折れ線・円グラフなども `data` 配列に Plotly 仕様の
オブジェクトを並べるだけ。`config` は省略時 `{responsive:true, displaylogo:false}`。

**注意:** JSON なのでコメント不可・末尾カンマ不可・キーは必ずダブルクォート。
データ量が多い場合もここに直接 JSON で書けば 1 ファイルに収まる。

## 画像の埋め込み (matplotlib 等)

通常の Markdown 画像記法・`<img>` がそのまま使える。**ローカルファイルを指す画像は
ビルド時に自動で data URI 化**され、単一 HTML に同梱される（オフラインでも表示）。

```markdown
![sin/cos の比較](fig.png "キャプション")
```

- `http(s)://` や `data:` の画像はそのまま（変換しない）。
- ローカルパスは **Markdown ファイルからの相対パス**で解決する。
- matplotlib の典型フロー: 図を PNG/SVG で保存 → 上記記法で参照 → ビルドが同梱。

  ```python
  import matplotlib
  matplotlib.use("Agg")
  import matplotlib.pyplot as plt
  fig, ax = plt.subplots()
  ax.plot([1, 2, 3], [2, 5, 3])
  fig.savefig("fig.png", dpi=120, bbox_inches="tight")
  ```

- 編集性のため、Markdown 画像は内部的に参照形式 `![alt][__imgN]` へ変換され、巨大な
  base64 は本文末尾の参照定義に退避される（本文の見通しを保つ）。SVG はベクタのまま
  data URI 化されるので拡大しても綺麗。

## ファイル添付

レポートに任意ファイル（CSV・PDF・元データ等）を同梱し、末尾の「添付ファイル」
セクションからダウンロードできるようにする。ビルド時に指定する:

```bash
python build_report.py --content report.md --out report.html \
  --attach data.csv raw.json fig.png
```

base64 で同梱されるため**単一 HTML だけで配布可能**。ダウンロードは Blob 経由なので
大きめのファイルや Safari でも安定して保存できる。容量はファイルサイズの約 1.33 倍
増える点に注意。

## Markdown コピーボタン

生成された HTML には編集元 Markdown のコピーボタンが自動で付く（執筆時に書くものは
無い）:

- **タイトル横**: レポート全体の Markdown を一括コピー。
- **各見出し横**（ホバーで出現）: その見出しのセクション単位でコピー。範囲は「次に
  現れる同レベル以上の見出しの直前まで」（＝配下の小見出しも含むひとまとまり）。

印刷時はボタンは非表示になる。

## 構文チェック

ビルド時に簡易 lint が走り、問題を検出するとエラー/警告を表示する。**エラーがあると
ビルドは中断**する（`--force` で続行可）。出力せずチェックだけしたいときは `--check`:

```bash
python build_report.py --check --content report.md
```

検出内容:

| チェック | レベル |
|---|---|
| Plotly ブロックの JSON 妥当性・`data` 配列の有無 | error |
| コードフェンス ` ``` ` / `~~~` の閉じ忘れ | error |
| ローカル画像の不在 | error |
| ディスプレイ数式 `$$` の数が奇数 | warning |
| Mermaid ブロックが空 | warning |
| `<div>`/`<details>`/`<section>`/`<table>` の開閉不一致 | warning |
| 本文への `</script>` 混入 | warning |

## 編集時の注意

- **編集してよいのは最上部の `<script type="text/markdown">` ブロックだけ。**
  末尾のライブラリ部 (machinery) は組み立てスクリプトが生成する領域なので触らない。
- 大きな `report.html` を編集するときは、先頭スライスだけ Read してから Edit する
  (末尾の巨大なライブラリ blob をコンテキストに載せないため)。
- 本文中に文字列 `</script>` を**そのまま**書くと `<script>` ブロックが途中で
  閉じてしまう。コードとして見せたい場合は組み立てスクリプトが自動退避するが、
  手編集で直接足す場合は `<\/script>` のように `/` をエスケープする。
