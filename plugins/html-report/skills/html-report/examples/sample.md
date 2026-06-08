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
