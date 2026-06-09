# html-report

Markdown 1 ファイルを、Plotly グラフ・AG Grid の並べ替え可能な表・コードハイライト・
Mermaid 図・KaTeX 数式・matplotlib 等の画像・生 HTML を内蔵した **単一の HTML
ファイル** に変換するスキル。成果物は 1 枚の `.html` なので、メール添付・ファイル共有・
オフライン保管・印刷 (PDF) がそのままできる。

![サンプルレポートの描画結果](examples/example.png)

> 上の画像は [`examples/sample.md`](examples/sample.md) をビルドした
> [`examples/example.html`](examples/example.html) の描画結果
> ([`examples/example.png`](examples/example.png))。表・AG Grid・Plotly 2 軸グラフ・
> 数式・コードハイライト・Mermaid 図が 1 枚に同居しているのが分かる。

## 特長

- **編集しやすい**: 本文は HTML 先頭の Markdown ブロックに置かれ、ビルド後は
  **本文だけ直接編集**できる (ライブラリ部は触らない・再ビルド不要)。
- **配布しやすい**: CDN 参照版 (軽量) と自己完結版 (`--inline`、ライブラリと
  KaTeX フォントまで同梱しオフライン可) を選べる。
- **壊れにくい**: ビルド時に簡易 lint が走り、Plotly / AG Grid の JSON 妥当性、
  数式・コードフェンスの閉じ忘れ、ローカル画像の不在などを検出する。
- **依存なし**: 素の Python 3.10+ で動く (外部ライブラリ不要)。

## 使い方

```bash
# CDN 参照版 (軽量・閲覧時にネット必須。デフォルト)
python scripts/build_report.py --content report.md --out report.html --title "タイトル"

# 自己完結版 (ライブラリ同梱・オフライン/メール添付向き)
python scripts/build_report.py --content report.md --out report.html --inline

# 任意ファイルを同梱 (末尾からダウンロード可能に)
python scripts/build_report.py --content report.md --out report.html --attach data.csv fig.png

# 英語など言語を指定 (<html lang>。既定 ja)
python scripts/build_report.py --content report.md --out report.html --lang en

# 構文チェックのみ (出力しない)
python scripts/build_report.py --check --content report.md

# CDN 版 → 自己完結版へ変換
python scripts/build_report.py --freeze report.html --out report.offline.html
```

> Claude Code (プラグイン) から使う場合、パスは
> `"${CLAUDE_PLUGIN_ROOT}/skills/html-report/scripts/build_report.py"` の形になる。

ビルド後は `report.html` が正本。修正は先頭の `<script type="text/markdown">`
ブロックを直接編集する (入力 `report.md` は破棄してよい)。

## 本文に書ける要素

| 記法 | 用途 |
|---|---|
| 通常の Markdown + 生 HTML | 見出し・表・リスト・リンク・`<details>` など |
| `$...$` / `$$...$$` | KaTeX 数式 |
| ` ```python ` など | highlight.js によるコードハイライト |
| ` ```mermaid ` | Mermaid 図 (flowchart / sequence / gantt …) |
| ` ```plotly ` | Plotly グラフ (figure の JSON) |
| ` ```aggrid ` | AG Grid のインタラクティブ表 (※下記参照) |
| `![alt](fig.png)` | ローカル画像を data URI 同梱 (matplotlib 等) |

記法の詳細・注意点は [`references/authoring.md`](references/authoring.md) を参照。

生成 HTML には、見出し単位の Markdown コピーボタン・追従型の目次サイドバー
(広い画面のみ)・印刷/PDF 用 CSS が自動で付く (執筆側の対応は不要)。

> **表は既定で通常の Markdown 表を使う。** AG Grid は仮想スクロールする動的
> コンポーネントで、印刷・PDF・画像化では崩れる。データが非常に多くインタラクティブ性が
> 実用上要るとき、またはユーザーの明示指示があるときだけ AG Grid にする。

## ファイル構成

```
html-report/
├── SKILL.md                 # Claude 向けスキル定義
├── README.md                # このファイル
├── scripts/build_report.py  # 組み立てツール
├── assets/template.html     # 出力 HTML のテンプレート
├── references/authoring.md  # 本文の書き方 (記法リファレンス)
└── examples/
    ├── sample.md            # 入力例 (全要素入り)
    ├── example.html         # sample.md のビルド結果 (CDN 版)
    └── example.png          # example.html の描画スクリーンショット
```

## ライブラリのバージョン

採用しているライブラリ (markdown-it / KaTeX / texmath / highlight.js / Plotly /
Mermaid / AG Grid) のバージョンは [`scripts/build_report.py`](scripts/build_report.py)
冒頭の `JS_LIBS` で固定している。更新する場合はそこの URL を書き換える
(メジャー更新時は描画テスト推奨)。
