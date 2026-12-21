#!/usr/bin/env python3
"""index.tsv の記事 ID から本文を取得し、references/corpus/<id>.md を作る。

差分更新: corpus に既にある ID はスキップする（--force で再取得）。
新着記事を拾うには、先に build_index.py で index.tsv を更新しておく。
フロントマンダに title / date / url / tags を書く（検索時に日付と URL を必ず
示すため）。本文は私的利用のローカルコピーであり、コミットしない
（.gitignore 対象。再配布をしない限り index.tsv の方針に反しない）。
標準ライブラリのみ使用。所要時間は未取得記事数に比例する（0.5 秒間隔で巡回）。
"""
import html
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

URL = "https://www.ryuzee.com/contents/blog/{}"
CORPUS = Path(__file__).resolve().parent.parent / "references" / "corpus"
INDEX = Path(__file__).resolve().parent.parent / "references" / "index.tsv"
BODY = re.compile(r'<div class="entry-content[^"]*">(.*?)</div>\s*(?:<div class="(?:si-share|post-navigation|entry-meta-tags|clear)|</div>\s*</div>)', re.S)
DELAY = 0.5  # サーバ負荷への配慮


def fetch(aid: str) -> tuple[str, str, str]:
    """(タイトル, 日付, 本文プレーンテキスト) を返す。"""
    req = urllib.request.Request(URL.format(aid), headers={"User-Agent": "ryuzee-agile-advisor/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        page = r.read().decode("utf-8", "replace")
    title = re.search(r'<div class="entry-title"><h1[^>]*>(.*?)</h1>', page, re.S)
    date = re.search(r'<i class="icon-calendar3"></i>\s*([\d/]+)', page)
    body = BODY.search(page)
    if not body:
        raise RuntimeError(f"本文が見つからない: {aid}")
    return (
        html.unescape(title.group(1)).strip() if title else aid,
        date.group(1) if date else "不明",
        to_text(body.group(1)),
    )


def to_text(fragment: str) -> str:
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", fragment, flags=re.S)
    s = re.sub(r"<br\s*/?>|</p>|</li>|</h[1-6]>|</div>", "\n", s)
    s = re.sub(r"<li[^>]*>", "- ", s)
    s = re.sub(r"<h[1-6][^>]*>", "\n## ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    lines = [ln.strip() for ln in s.splitlines()]
    out, blank = [], False
    for ln in lines:
        if not ln:
            if not blank and out:
                out.append("")
            blank = True
        else:
            out.append(ln)
            blank = False
    return "\n".join(out).strip()


def render(row: dict[str, str], title: str, text: str) -> str:
    """corpus の 1 記事分の Markdown を返す。

    フロントマターの値は json.dumps でクォートする。クォートしないと、タイトルに
    「: 」や「#」を含む記事で YAML が壊れ、qmd がメタデータ付き検索から外す。
    JSON の文字列は YAML の二重引用符スカラーとしてそのまま読める。
    """
    fm = "".join(
        f"{k}: {json.dumps(row[k], ensure_ascii=False)}\n"
        for k in ("title", "date", "url", "tags")
    )
    return f"---\n{fm}---\n\n# {title}\n\n{text}\n"


def main() -> int:
    force = "--force" in sys.argv[1:]
    rows: list[dict[str, str]] = []
    with INDEX.open(encoding="utf-8") as f:
        header = next(f)
        cols = header.rstrip("\n").split("\t")
        for line in f:
            rows.append(dict(zip(cols, line.rstrip("\n").split("\t"))))

    CORPUS.mkdir(parents=True, exist_ok=True)
    todo = [r for r in rows if force or not (CORPUS / f"{r['id']}.md").exists()]
    print(f"{len(rows)} entries, {len(todo)} to fetch", file=sys.stderr)
    ok = fail = 0
    for i, r in enumerate(todo, 1):
        try:
            title, date, text = fetch(r["id"])
        except Exception as e:  # noqa: BLE001 (1件の失敗で全件止めない)
            print(f"fail {r['id']}: {e}", file=sys.stderr)
            fail += 1
            time.sleep(DELAY)
            continue
        (CORPUS / f"{r['id']}.md").write_text(render(r, title, text), encoding="utf-8")
        ok += 1
        if i % 50 == 0:
            print(f"{i}/{len(todo)} (ok={ok}, fail={fail})", file=sys.stderr)
        time.sleep(DELAY)
    print(f"done: ok={ok}, fail={fail}, total={len(todo)}", file=sys.stderr)
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
