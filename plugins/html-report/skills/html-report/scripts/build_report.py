#!/usr/bin/env python3
"""単一HTMLレポートの組み立てツール.

Markdown 本文をテンプレート (assets/template.html) の最上部
`<script type="text/markdown">` に流し込み、末尾にライブラリ
(markdown-it / KaTeX / texmath / highlight.js / Plotly / Mermaid) を
配置した 1 枚の HTML を生成する。

主な機能:
  - cdn / inline モード (inline はライブラリ + KaTeX フォントを同梱しオフライン可)
  - ローカル画像 (matplotlib の PNG/SVG 等) を data URI として自動同梱
    (markdown 画像は参照形式に変換し、巨大 base64 は本文末尾へ退避して編集性を保つ)
  - --attach で任意ファイルを base64 同梱し、末尾にダウンロードリンクを生成
  - ビルド時の簡易 lint (Plotly JSON / コードフェンス / $$ / 画像存在 / HTML タグ)

使い方:
  python build_report.py --content report.md --out report.html                 # cdn (default)
  python build_report.py --content report.md --out report.html --inline        # 自己完結
  python build_report.py --content report.md --out report.html --attach data.csv fig.png
  python build_report.py --freeze report.html --out report.offline.html        # cdn -> inline 変換
  python build_report.py --check --content report.md                           # 構文チェックのみ
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import re
import sys
import urllib.request
from pathlib import Path

# ---------------------------------------------------------------------------
# ライブラリのバージョンと取得元 (jsDelivr / cdnjs)。
# ここを書き換えれば採用バージョンを変更できる。
# ---------------------------------------------------------------------------
SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = SKILL_DIR / "assets" / "template.html"
# vendor キャッシュは安定したユーザーキャッシュに置く (plugin として配布されると
# インストール先がバージョンごとに変わるため、スキル内ではなく ~/.cache を使う)。
# HTML_REPORT_VENDOR 環境変数で上書き可能。
VENDOR_DIR = Path(os.environ.get("HTML_REPORT_VENDOR") or (Path.home() / ".cache" / "html-report-builder"))

# バージョンは固定。更新時はここを書き換える (lib のメジャー更新時は再描画テスト推奨)。
JS_LIBS: list[tuple[str, str]] = [
    # (キャッシュ名, URL) — 読み込み順に並べる (texmath は katex の後)。
    ("markdown-it.min.js", "https://cdn.jsdelivr.net/npm/markdown-it@14.2.0/dist/markdown-it.min.js"),
    ("katex.min.js", "https://cdn.jsdelivr.net/npm/katex@0.17.0/dist/katex.min.js"),
    ("texmath.min.js", "https://cdn.jsdelivr.net/npm/markdown-it-texmath@1.0.0/texmath.min.js"),
    ("highlight.min.js", "https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11.11.1/highlight.min.js"),
    ("plotly.min.js", "https://cdn.jsdelivr.net/npm/plotly.js-dist-min@3.6.0/plotly.min.js"),
    ("mermaid.min.js", "https://cdn.jsdelivr.net/npm/mermaid@11.15.0/dist/mermaid.min.js"),
    # AG Grid Community (UMD)。v33+ の Theming API は CSS を JS が注入するため、
    # この 1 ファイルだけで描画・テーマとも完結する (inline 時も追加 CSS 不要)。
    ("ag-grid-community.min.js", "https://cdn.jsdelivr.net/npm/ag-grid-community@35.3.1/dist/ag-grid-community.min.js"),
]

KATEX_CSS = ("katex.min.css", "https://cdn.jsdelivr.net/npm/katex@0.17.0/dist/katex.min.css")
KATEX_FONT_BASE = "https://cdn.jsdelivr.net/npm/katex@0.17.0/dist/"
HLJS_CSS = (
    "highlight-github.min.css",
    "https://cdn.jsdelivr.net/npm/@highlightjs/cdn-assets@11.11.1/styles/github.min.css",
)

IMG_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".svg": "image/svg+xml",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
}

# 画像参照のパターン
IMG_MD_RE = re.compile(r"!\[(?P<alt>[^\]]*)\]\(\s*(?P<path>[^)\s]+)(?:\s+(?P<title>\"[^\"]*\"|'[^']*'))?\s*\)")
IMG_HTML_RE = re.compile(r"<img\b[^>]*?\bsrc\s*=\s*(?P<q>[\"'])(?P<path>.*?)(?P=q)[^>]*>", re.IGNORECASE)
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")

# Plotly トレースが「データを持つ」と判断するためのキー集合。これらが 1 つも無い
# トレースは type もデータ系列も欠けており、ほぼ確実に書きかけ。判定の取りこぼし
# より誤検出ゼロを優先し、よく使うキーを広めに列挙する。
PLOTLY_TRACE_KEYS = {
    "type", "x", "y", "z", "r", "theta", "values", "labels", "lat", "lon",
    "a", "b", "c", "cells", "header", "locations", "open", "close", "high",
    "low", "dimensions", "parents", "ids", "link", "node", "value",
}


# ---------------------------------------------------------------------------
# ダウンロード + キャッシュ
# ---------------------------------------------------------------------------
def fetch(name: str, url: str, *, binary: bool = False) -> bytes | str:
    """vendor/ にキャッシュしつつ URL を取得する。キャッシュがあればそれを使う。"""
    VENDOR_DIR.mkdir(exist_ok=True)
    cache = VENDOR_DIR / name
    if cache.exists():
        data = cache.read_bytes()
    else:
        req = urllib.request.Request(url, headers={"User-Agent": "html-report-builder"})
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 (信頼できる固定CDN)
            data = resp.read()
        cache.write_bytes(data)
    return data if binary else data.decode("utf-8")


def inline_katex_css(css: str) -> str:
    """KaTeX CSS 内の woff2 フォント参照を data URI に置換し、オフラインでも崩れないようにする."""
    seen: dict[str, str] = {}

    def repl(m: re.Match[str]) -> str:
        rel = m.group(1)  # 例: fonts/KaTeX_Main-Regular.woff2
        if rel not in seen:
            font = fetch(Path(rel).name, KATEX_FONT_BASE + rel, binary=True)
            b64 = base64.b64encode(font).decode("ascii")
            seen[rel] = f"url(data:font/woff2;base64,{b64})"
        return seen[rel]

    return re.sub(r"url\((fonts/[^)]+\.woff2)\)", repl, css)


# ---------------------------------------------------------------------------
# 画像 / 添付ファイルの同梱
# ---------------------------------------------------------------------------
def _is_local(path: str) -> bool:
    return not SCHEME_RE.match(path) and not path.startswith("data:")


def _resolve(base_dir: Path | None, path: str) -> Path:
    p = Path(path)
    if p.is_absolute() or base_dir is None:
        return p
    return base_dir / p


def _image_data_uri(f: Path) -> str:
    mime = IMG_MIME.get(f.suffix.lower(), "application/octet-stream")
    b64 = base64.b64encode(f.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def inline_images(content: str, base_dir: Path | None) -> str:
    """ローカル画像を data URI 化する。markdown 画像は参照形式に変換し編集性を保つ。"""
    refs: list[str] = []
    counter = {"n": 0}

    def md_repl(m: re.Match[str]) -> str:
        path = m.group("path")
        if not _is_local(path):
            return m.group(0)
        f = _resolve(base_dir, path)
        if not f.exists():
            return m.group(0)  # 存在エラーは validate が報告済み
        counter["n"] += 1
        label = f"__img{counter['n']}"
        title = m.group("title")
        refs.append(f"[{label}]: {_image_data_uri(f)}" + (f" {title}" if title else ""))
        return f"![{m.group('alt')}][{label}]"

    content = IMG_MD_RE.sub(md_repl, content)

    def html_repl(m: re.Match[str]) -> str:
        path = m.group("path")
        if not _is_local(path):
            return m.group(0)
        f = _resolve(base_dir, path)
        if not f.exists():
            return m.group(0)
        return m.group(0).replace(path, _image_data_uri(f))

    content = IMG_HTML_RE.sub(html_repl, content)

    if refs:
        content = content.rstrip() + "\n\n" + "\n".join(refs) + "\n"
    return content


def _size_label(nbytes: int) -> str:
    if nbytes < 1024:
        return f"{nbytes} B"
    if nbytes < 1024 * 1024:
        return f"{nbytes / 1024:.1f} KB"
    return f"{nbytes / 1024 / 1024:.1f} MB"


def build_attachments(paths: list[str]) -> str:
    """任意ファイルを base64 同梱用の <script> 要素群に変換する。"""
    if not paths:
        return ""
    parts = []
    for p in paths:
        f = Path(p)
        if not f.exists():
            sys.exit(f"error: 添付ファイルが見つかりません: {p}")
        raw = f.read_bytes()
        b64 = base64.b64encode(raw).decode("ascii")
        mime = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        name = f.name.replace('"', "")
        parts.append(
            f'<script type="application/octet-stream" data-name="{name}" '
            f'data-mime="{mime}" data-size="{_size_label(len(raw))}">{b64}</script>'
        )
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# 簡易 lint
# ---------------------------------------------------------------------------
def _code_mask(lines: list[str]) -> tuple[list[bool], bool]:
    """各行がコードフェンス内かどうかのマスクと、未閉鎖フラグを返す."""
    mask = []
    in_fence = False
    for line in lines:
        if FENCE_RE.match(line):
            mask.append(True)
            in_fence = not in_fence
        else:
            mask.append(in_fence)
    return mask, in_fence


# 完全なインライン数式 $...$ (texmath の dollars 記法相当)。開き $ の直前が数字だと
# 通貨レンジ ($5-$10 等) を拾うので除外し、閉じ $ の直後が数字でも通貨として除外する。
_INLINE_MATH_RE = re.compile(r"(?<!\d)\$(?=\S)(?:[^$\n\\]|\\.)*?\$(?!\d)")
# 「数式の開き $」らしさ: $ の直前が数字でなく、直後が非空白かつ非数字。通貨 $5 は
# $ の直後が数字なので除外され、誤検出を避けられる。
_MATH_OPENER_RE = re.compile(r"(?<!\d)\$(?=\S)(?!\d)")


def _inline_math_unclosed(text: str) -> int:
    """非コード本文から、閉じられていないインライン数式 ($...$) の疑いを数える.

    ディスプレイ数式 ($$...$$) とエスケープ済み \\$、完全な $...$ ペアを取り除いた
    うえで、なお「開き $ らしい」$ が残ればその数を返す (0 なら問題なし)。通貨表記
    ($5 など) は意図的に拾わない。
    """
    t = re.sub(r"\$\$.*?\$\$", "", text, flags=re.DOTALL)  # ディスプレイ数式を除去
    t = t.replace("$$", "")                                # 余った $$ も除去
    t = t.replace("\\$", "")                               # エスケープ済み \$ を除去
    t = _INLINE_MATH_RE.sub("", t)                         # 完全な $...$ ペアを除去
    return len(_MATH_OPENER_RE.findall(t))


def _iter_local_image_paths(content: str):
    for m in IMG_MD_RE.finditer(content):
        if _is_local(m.group("path")):
            yield m.group("path")
    for m in IMG_HTML_RE.finditer(content):
        if _is_local(m.group("path")):
            yield m.group("path")


def validate(content: str, base_dir: Path | None) -> list[tuple[str, str]]:
    """簡易構文チェック。(level, message) のリストを返す (level: error / warning)."""
    issues: list[tuple[str, str]] = []
    if not content.strip():
        return [("error", "本文が空です。")]

    lines = content.split("\n")
    mask, unclosed = _code_mask(lines)
    if unclosed:
        issues.append(("error", "コードフェンス (``` / ~~~) が閉じられていません。"))

    text = "\n".join(ln for ln, m in zip(lines, mask, strict=True) if not m)

    # ディスプレイ数式 $$ の対
    dd = text.count("$$")
    if dd % 2 != 0:
        issues.append(("warning", f"ディスプレイ数式 $$ が奇数個 ({dd}) です。閉じ忘れの可能性。"))

    # インライン数式 $...$ の閉じ忘れ (通貨 $5 等は誤検出しない)
    n_open = _inline_math_unclosed(text)
    if n_open:
        issues.append(("warning", f"インライン数式 $ の閉じ忘れが疑われます ({n_open} 箇所)。$x$ のように閉じてください。"))

    # Plotly ブロック
    for i, block in enumerate(
        re.findall(r"^[ \t]*```plotly[ \t]*\n(.*?)\n[ \t]*```", content, re.DOTALL | re.MULTILINE), 1
    ):
        try:
            obj = json.loads(block)
        except json.JSONDecodeError as e:
            issues.append(("error", f"Plotly ブロック #{i}: JSON 解析エラー ({e.msg}, line {e.lineno})。"))
            continue
        if not isinstance(obj, dict) or not isinstance(obj.get("data"), list):
            issues.append(("error", f"Plotly ブロック #{i}: トップレベルは object で 'data' に配列が必要です。"))
            continue
        data = obj["data"]
        if not data:
            issues.append(("warning", f"Plotly ブロック #{i}: 'data' が空配列です (グラフが描画されません)。"))
        for j, tr in enumerate(data):
            if not isinstance(tr, dict):
                issues.append(("error", f"Plotly ブロック #{i}: data[{j}] が object ではありません。"))
            elif not (PLOTLY_TRACE_KEYS & set(tr.keys())):
                issues.append(("warning", f"Plotly ブロック #{i}: data[{j}] に type やデータ系列キー (x/y 等) がありません。"))

    # AG Grid ブロック
    for i, block in enumerate(
        re.findall(r"^[ \t]*```aggrid[ \t]*\n(.*?)\n[ \t]*```", content, re.DOTALL | re.MULTILINE), 1
    ):
        try:
            obj = json.loads(block)
        except json.JSONDecodeError as e:
            issues.append(("error", f"AG Grid ブロック #{i}: JSON 解析エラー ({e.msg}, line {e.lineno})。"))
            continue
        if not isinstance(obj, dict):
            issues.append(("error", f"AG Grid ブロック #{i}: トップレベルは object が必要です。"))
            continue
        if not isinstance(obj.get("columnDefs"), list):
            issues.append(("error", f"AG Grid ブロック #{i}: 'columnDefs' に列定義の配列が必要です。"))
        if not isinstance(obj.get("rowData"), list):
            issues.append(("warning", f"AG Grid ブロック #{i}: 'rowData' 配列がありません。"))
        elif not obj["rowData"]:
            issues.append(("warning", f"AG Grid ブロック #{i}: 'rowData' が空です。"))
        # columnDefs の field が rowData のどのキーにも無い = 空列。取り違えの典型。
        cols, rows = obj.get("columnDefs"), obj.get("rowData")
        if isinstance(cols, list) and isinstance(rows, list) and rows:
            row_keys: set[str] = set()
            for r in rows:
                if isinstance(r, dict):
                    row_keys.update(r.keys())
            for c in cols:
                if isinstance(c, dict) and isinstance(c.get("field"), str) and c["field"] not in row_keys:
                    issues.append(
                        ("warning", f"AG Grid ブロック #{i}: field '{c['field']}' が rowData のどのキーにも無い (空列になります)。")
                    )

    # Mermaid ブロック (空チェックのみ)
    for i, block in enumerate(
        re.findall(r"^[ \t]*```mermaid[ \t]*\n(.*?)\n[ \t]*```", content, re.DOTALL | re.MULTILINE), 1
    ):
        if not block.strip():
            issues.append(("warning", f"Mermaid ブロック #{i} が空です。"))

    # ローカル画像の存在
    for path in _iter_local_image_paths(content):
        if not _resolve(base_dir, path).exists():
            issues.append(("error", f"画像が見つかりません: {path}"))

    # HTML コンテナタグの開閉 (簡易)
    for tag in ("div", "details", "section", "table"):
        opens = len(re.findall(rf"<{tag}(?:\s|>)", text, re.IGNORECASE))
        closes = len(re.findall(rf"</{tag}>", text, re.IGNORECASE))
        if opens != closes:
            issues.append(("warning", f"<{tag}> の開き {opens} / 閉じ {closes} が不一致です。"))

    # </script> 混入
    if re.search(r"</script", content, re.IGNORECASE):
        issues.append(
            ("warning", "本文に '</script>' があります。ビルド時に退避しますがコード表示で '\\' が出る場合があります。")
        )

    return issues


def report_issues(issues: list[tuple[str, str]]) -> int:
    """issues を stderr に出力し、エラー件数を返す."""
    n_err = 0
    for level, msg in issues:
        if level == "error":
            n_err += 1
            print(f"  [ERROR] {msg}", file=sys.stderr)
        else:
            print(f"  [warn ] {msg}", file=sys.stderr)
    return n_err


# ---------------------------------------------------------------------------
# HEAD / LIBS 断片の生成
# ---------------------------------------------------------------------------
def build_assets(mode: str) -> tuple[str, str]:
    """(head_assets, libs) を mode に応じて返す."""
    if mode == "cdn":
        head = f'<link rel="stylesheet" href="{KATEX_CSS[1]}">\n<link rel="stylesheet" href="{HLJS_CSS[1]}">'
        libs = "\n".join(f'<script src="{url}"></script>' for _, url in JS_LIBS)
        return head, libs

    # inline
    katex_css = inline_katex_css(fetch(*KATEX_CSS))  # type: ignore[arg-type]
    hljs_css = fetch(*HLJS_CSS)
    head = f"<style>\n{katex_css}\n</style>\n<style>\n{hljs_css}\n</style>"
    blobs = []
    for name, url in JS_LIBS:
        js = fetch(name, url)
        blobs.append(f"<script>\n{js}\n</script>")
    return head, "\n".join(blobs)


def protect_script_tag(markdown: str) -> str:
    """本文中の文字列 </script> を退避してパース破壊を防ぐ (まれな edge case)."""
    if re.search(r"</script", markdown, re.IGNORECASE):
        return re.sub(r"</(script)", r"<\\/\1", markdown, flags=re.IGNORECASE)
    return markdown


def assemble(content: str, title: str, mode: str, attachments: str = "", lang: str = "ja") -> str:
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    head_assets, libs = build_assets(mode)
    html = template.replace("{{TITLE}}", title)
    html = html.replace("{{LANG}}", lang)
    html = html.replace("{{CONTENT}}", protect_script_tag(content))
    html = html.replace("{{HEAD_ASSETS}}", head_assets)
    html = html.replace("{{ATTACHMENTS}}", attachments)
    html = html.replace("{{LIBS}}", libs)
    return html


# ---------------------------------------------------------------------------
# freeze: 既存の cdn 版 HTML を inline 版へ変換
# ---------------------------------------------------------------------------
def extract_content(html: str) -> str:
    m = re.search(
        r'<script type="text/markdown" id="content">\n(.*?)\n</script>',
        html,
        re.DOTALL,
    )
    if not m:
        sys.exit('error: <script type="text/markdown" id="content"> ブロックが見つかりません。')
    return m.group(1)


def extract_title(html: str) -> str:
    m = re.search(r"<title>(.*?)</title>", html, re.DOTALL)
    return m.group(1).strip() if m else "レポート"


def extract_lang(html: str) -> str:
    m = re.search(r"<html\b[^>]*\blang\s*=\s*[\"']([^\"']*)[\"']", html, re.IGNORECASE)
    return m.group(1).strip() if m and m.group(1).strip() else "ja"


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def _load_source(args: argparse.Namespace) -> tuple[str, str, Path | None, str, str]:
    """(content, title, base_dir, mode, lang) を返す."""
    if args.freeze:
        src = args.freeze.read_text(encoding="utf-8")
        # freeze は元 HTML の lang を踏襲する (--lang が明示されたらそちらを優先)。
        lang = args.lang if args.lang_explicit else extract_lang(src)
        return extract_content(src), extract_title(src), args.freeze.parent, "inline", lang
    if args.content:
        return args.content.read_text(encoding="utf-8"), args.title, args.content.parent, args.mode, args.lang
    return "", args.title, None, args.mode, args.lang


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="単一HTMLレポートを組み立てる")
    p.add_argument("--content", type=Path, help="Markdown 本文ファイル")
    p.add_argument("--freeze", type=Path, help="既存HTMLを読み込み inline 版に変換する")
    p.add_argument("--out", type=Path, help="出力先 .html (--check 時は不要)")
    p.add_argument("--title", default="レポート", help="ページタイトル (--content 時)")
    p.add_argument("--lang", default=None, help="<html lang> 属性 (既定 ja。例: en)")
    p.add_argument("--attach", nargs="*", default=[], help="同梱する任意ファイル (複数可)")
    p.add_argument("--check", action="store_true", help="構文チェックのみ実行 (出力しない)")
    p.add_argument("--force", action="store_true", help="検証エラーがあっても続行する")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument(
        "--inline", action="store_const", dest="mode", const="inline", help="ライブラリを同梱 (オフライン)"
    )
    mode.add_argument("--cdn", action="store_const", dest="mode", const="cdn", help="CDN 参照 (default)")
    p.set_defaults(mode="cdn")
    args = p.parse_args(argv)

    # --lang が明示されたか記録し、未指定は ja にフォールバック。
    # (freeze 時は明示が無ければ元 HTML の lang を踏襲するため、この区別が要る。)
    args.lang_explicit = args.lang is not None
    if args.lang is None:
        args.lang = "ja"

    if not args.content and not args.freeze:
        p.error("--content か --freeze のどちらかが必要です。")

    content, title, base_dir, mode, lang = _load_source(args)

    # --- 検証 ---
    issues = validate(content, base_dir)
    if issues:
        print("構文チェック:", file=sys.stderr)
        n_err = report_issues(issues)
    else:
        n_err = 0
        print("構文チェック: 問題なし", file=sys.stderr)

    if args.check:
        return 1 if n_err else 0

    if n_err and not args.force:
        sys.exit(f"検証エラー {n_err} 件のため中断しました (--force で続行可)。")

    if not args.out:
        p.error("--out が必要です。")

    # --- 同梱 ---
    if not args.freeze:
        content = inline_images(content, base_dir)
    attachments = build_attachments(args.attach)

    html = assemble(content, title, mode, attachments, lang)
    args.out.write_text(html, encoding="utf-8")
    size_kb = len(html.encode("utf-8")) / 1024
    extra = f", attach={len(args.attach)}" if args.attach else ""
    print(f"wrote {args.out} ({size_kb:.0f} KB, mode={mode}{extra})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
