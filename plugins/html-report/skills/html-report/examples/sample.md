# 四半期レポート サンプル

このファイルは `html-report` スキルの入力例です。`build_report.py` に通すと
1 枚の HTML になります。

## 概要

本レポートは Markdown / 数式 / コード / 図 / グラフを **単一 HTML** に同居させる
デモです。指標の伸びは前年同期比で確認できます。

> ポイント: 本文はすべてここ (Markdown) に書き、ライブラリは末尾に自動配置されます。

## 主要指標

| 指標 | Q1 | Q2 | Q3 |
|------|----|----|----|
| 新規ユーザー | 1,200 | 1,850 | 2,400 |
| 継続率 | 68% | 71% | 75% |

## 明細データ (AG Grid)

並べ替え・絞り込み・列リサイズができるインタラクティブな表。右上に「⬇ CSV」
ダウンロードと「⛶ 全画面」拡大ボタンがある。既定では**約 5 行ぶんの高さ**で表示し、
残りは表内スクロール (全画面ボタンで全体を大きく見られる)。

> 表は既定では通常の Markdown 表を使う。AG Grid は**データが非常に多くインタラ
> クティブ性が要るとき**や**ユーザーの明示指示があるとき**だけ使う (印刷/PDF/画像化
> では崩れるため)。ここではデモとして少数行で示している。

```aggrid
{
  "caption": "チャネル別の月次実績 (クリックでソート / ヘッダーで絞り込み)",
  "columnDefs": [
    {"field": "channel", "headerName": "チャネル"},
    {"field": "month", "headerName": "月"},
    {"field": "users", "headerName": "新規ユーザー", "type": "numericColumn"},
    {"field": "retention", "headerName": "継続率(%)", "type": "numericColumn"},
    {"field": "revenue", "headerName": "売上(万円)", "type": "numericColumn"}
  ],
  "rowData": [
    {"channel": "オーガニック", "month": "1月", "users": 420, "retention": 70, "revenue": 110},
    {"channel": "オーガニック", "month": "2月", "users": 510, "retention": 72, "revenue": 142},
    {"channel": "広告",         "month": "1月", "users": 380, "retention": 64, "revenue": 96},
    {"channel": "広告",         "month": "2月", "users": 640, "retention": 66, "revenue": 168},
    {"channel": "紹介",         "month": "1月", "users": 120, "retention": 81, "revenue": 54},
    {"channel": "紹介",         "month": "2月", "users": 150, "retention": 83, "revenue": 71}
  ]
}
```

## 売上推移 (Plotly)

```plotly
{
  "data": [
    {"x": ["Q1","Q2","Q3"], "y": [320, 480, 610], "type": "bar", "name": "売上(万円)"},
    {"x": ["Q1","Q2","Q3"], "y": [68, 71, 75], "type": "scatter", "yaxis": "y2", "name": "継続率(%)"}
  ],
  "layout": {
    "title": "売上と継続率",
    "yaxis": {"title": "売上 (万円)"},
    "yaxis2": {"title": "継続率 (%)", "overlaying": "y", "side": "right"}
  }
}
```

## 計算ロジック (数式)

継続率 $r$ から推定 LTV は次式で求める:

$$
\mathrm{LTV} = \frac{\text{ARPU}}{1 - r}
$$

ARPU が一定なら、$r$ が $0.68 \to 0.75$ に上がるだけで LTV は約 $1.28$ 倍になる。

## 集計コード (highlight)

```python
def ltv(arpu: float, retention: float) -> float:
    return arpu / (1 - retention)

print(ltv(1000, 0.75))  # => 4000.0
```

## データフロー (Mermaid)

```mermaid
graph LR
  A[アプリ計測] --> B[BigQuery]
  B --> C[集計バッチ]
  C --> D[このレポート]
```
