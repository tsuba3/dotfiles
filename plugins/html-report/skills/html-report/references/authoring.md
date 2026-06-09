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
- [AG Grid (インタラクティブな表)](#ag-grid-インタラクティブな表)
- [画像の埋め込み (matplotlib 等)](#画像の埋め込み-matplotlib-等)
- [ファイル添付](#ファイル添付)
- [Markdown コピーボタン](#markdown-コピーボタン)
- [目次サイドバー (TOC)](#目次サイドバー-toc)
- [印刷 / PDF 出力](#印刷--pdf-出力)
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

## AG Grid (インタラクティブな表)

> **使いどころは `SKILL.md` の「表の使い分け」を参照（重要）。** 既定は Markdown 表。
> AG Grid は印刷・PDF・画像化で崩れるため、データが非常に多くインタラクティブ性が
> 実用上要るとき、またはユーザーの明示指示があるときだけ使う。以下は記法の説明。

データが多くインタラクティブ性が要るときは ` ```aggrid ` ブロックに
[AG Grid](https://www.ag-grid.com/) の **gridOptions の JSON** を書く。**列ヘッダ
クリックでソート・各列でフィルタ・列幅リサイズ**ができ、右上の「⬇ CSV」ボタンで
表データをダウンロードできる。

````markdown
```aggrid
{
  "columnDefs": [
    {"field": "name", "headerName": "名前"},
    {"field": "score", "headerName": "スコア", "type": "numericColumn"}
  ],
  "rowData": [
    {"name": "Alice", "score": 92},
    {"name": "Bob", "score": 78}
  ]
}
```
````

- 中身は AG Grid の `gridOptions` ほぼそのもの。最低限 **`columnDefs`(列定義の配列)**
  と **`rowData`(行データの配列)** を書く。`columnDefs[].field` が `rowData` の各
  オブジェクトのキーに対応する。
- 何も指定しなくても **ソート・フィルタ・リサイズが既定で有効**（`defaultColDef` を
  自分で書けば上書きできる）。列幅は既定で均等割り (`flex: 1`)。
- よく使う gridOptions: `pagination`(true で改ページ) / `paginationPageSize` /
  `rowSelection` / `defaultColDef` など。AG Grid Community の機能はそのまま使える。
- **高さの扱い**（既定はコンパクト）:
  - 既定（`height` / `pagination` なし）→ **初期は約 5 行ぶんの高さ**で表示し、残りは
    表内スクロール（ヘッダは固定）。表がページを占有しないようにするため。行数が 5
    未満ならその行数ぴったり（スクロール無し）。
  - `pagination: true` → **1 ページ分にフィットする高さ**。`paginationPageSize` を
    大きくすると表も高くなる。
  - `"height"` を明示 → その固定高 + 内部スクロール。
  - `"domLayout": "autoHeight"` を明示 → 全行をそのまま表示（高さが伸びる）。
  - **上限**: いずれも高さがビューポートの約 80% を超えると **80vh で頭打ち**になり、
    ヘッダ固定の内部スクロールになる（前後の見出しが画面外へ押し出されないため）。
- **全画面ボタン**: 各表の右上「⛶ 全画面」で表を画面いっぱいに拡大できる（`Esc` か
  「✕ 閉じる」で戻る）。コンパクト表示のまま、必要なときだけ全体を大きく見られる。
  CSV ダウンロードボタンの隣にある。
- **非標準の追加キー**（このスキル独自・任意）:
  - `"height"`: 固定高 + 内部スクロール (CSS 値。`"domLayout": "normal"` 相当)。
  - `"caption"`: 表の上に出す説明文。
  - `"theme"`: `"quartz"`(既定) / `"balham"` / `"material"` / `"alpine"` の文字列。
- テーマ CSS も JS バンドル (v33+ Theming API) に内蔵されるので、`--inline` の
  オフライン版でも追加ファイル無しでそのまま表示できる。
- **注意:** JSON なのでコメント不可・末尾カンマ不可・キーは必ずダブルクォート。
- 印刷時は全行展開 (AG Grid の print レイアウト) を試みるが、動的コンポーネント
  ゆえ完全には再現されない。**印刷/PDF/画像が目的なら Markdown 表を使う。**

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

## 目次サイドバー (TOC)

見出しが **3 つ以上**あるレポートには、左側に**目次サイドバー**が自動生成される
（執筆時に書くものは無い）。

- 対象は `h2` / `h3` の見出し（先頭見出し＝タイトルは除外）。
- **ウィンドウ幅が一定以上（約 1400px）のときだけ表示**される。狭い画面や本文幅に
  余白が足りない場合は出ない（本文レイアウトには影響しない）。
- スクロールに追従し、**現在読んでいるセクションがハイライト**される。クリックで
  その見出しへスムーズスクロールする。
- 印刷／PDF では非表示。

短いメモのように見出しが少ないときは出ないので、節を分けたい場合は `##` 見出しを
付けていく。

## 印刷 / PDF 出力

ブラウザの印刷（Cmd/Ctrl+P → PDF 保存）に最適化した CSS を内蔵している。

- 目次サイドバー・コピーボタン・CSV ボタン・添付セクションなど**画面専用 UI は
  非表示**になる。
- コード・表・引用の**背景色を維持**したまま印刷する（`print-color-adjust`）。
- 見出し直後の改ページや、コードブロック・表・グラフ・図の途中改ページを避ける。
- AG Grid は**全行展開**されるので、画面で改ページしていても PDF には全行が載る。
- 余白は `@page { margin: 14mm }`。本文は中央寄せを解除して全幅で出力する。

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
| Plotly トレースが object でない | error |
| Plotly の `data` が空 / トレースに `type` もデータ系列キーも無い | warning |
| AG Grid ブロックの JSON 妥当性・`columnDefs` 配列の有無 | error |
| AG Grid ブロックの `rowData` 欠如 / 空 | warning |
| AG Grid の `field` が `rowData` のどのキーにも無い（空列） | warning |
| コードフェンス ` ``` ` / `~~~` の閉じ忘れ | error |
| ローカル画像の不在 | error |
| ディスプレイ数式 `$$` の数が奇数 | warning |
| インライン数式 `$...$` の閉じ忘れ（通貨 `$5` は誤検出しない） | warning |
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
