#!/usr/bin/env python3
"""bookmeter エクスポートCSVから、スキルのコーパスと index.tsv を再生成する。

読み込み先: bookmeter エクスポートの bookmeter_books_reviews.csv
（既定は ~/Documents/Default Project/bookmeter-export、--data-dir で変更可。
 列: 読了日,タイトル,著者,ページ数,感想,感想URL,もらったいいね数）

書き込み先:
  references/corpus/<id>.md   書籍1冊あたり1ファイル（フロントマンダ + 感想全文）
  references/index.tsv        id, 読了日, タイトル, 著者, URL

id は感想URL内のレビューID。感想のない本は URL がないため、タイトルと読了日から
生成したハッシュを使う（再実行で変わらない安定値）。前回生成したファイルのうち
CSV に現れないものは削除する（同一書籍の再読の統合などに追従）。
前回生成ファイルとの差分更新のため、本文が変わったものだけ書き直す。
標準ライブラリのみ使用。
"""
import csv
import hashlib
import json
import os
import re
import sys
from pathlib import Path

REVIEW_URL = re.compile(r"/reviews/(\d+)")
SKILL_DIR = Path(__file__).resolve().parent.parent
CORPUS = SKILL_DIR / "references" / "corpus"
INDEX = SKILL_DIR / "references" / "index.tsv"
DEFAULT_DATA_DIR = os.environ.get(
    "BOOKMETER_DATA_DIR",
    str(Path.home() / "Documents" / "Default Project" / "bookmeter-export"),
)


def entry_id(url: str, title: str, date: str) -> str:
    m = REVIEW_URL.search(url or "")
    if m:
        return m.group(1)
    seed = f"{title}\n{date}"
    return hashlib.md5(seed.encode("utf-8")).hexdigest()[:12]


def main() -> int:
    data_dir = Path(sys.argv[sys.argv.index("--data-dir") + 1]) if "--data-dir" in sys.argv else Path(DEFAULT_DATA_DIR)
    csv_path = data_dir / "bookmeter_books_reviews.csv"
    if not csv_path.exists():
        print(f"CSV not found: {csv_path}", file=sys.stderr)
        return 1

    CORPUS.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    rows_out = []
    with csv_path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            date = (row.get("読了日") or "").strip()
            title = (row.get("タイトル") or "").strip()
            author = (row.get("著者") or "").strip()
            pages = (row.get("ページ数") or "").strip()
            review = (row.get("感想") or "").strip()
            url = (row.get("感想URL") or "").strip()
            likes = (row.get("もらったいいね数") or "").strip()
            if not title:
                continue
            eid = entry_id(url, title, date)
            has_review = review not in ("", "（感想なし）")
            body = review if has_review else "（感想なし）"
            md = (
                "---\n"
                f"title: {json.dumps(title, ensure_ascii=False)}\n"
                f"author: {json.dumps(author, ensure_ascii=False)}\n"
                f"date: {json.dumps(date, ensure_ascii=False)}\n"
                f"pages: {json.dumps(pages, ensure_ascii=False)}\n"
                f"url: {json.dumps(url, ensure_ascii=False)}\n"
                f"likes: {json.dumps(likes, ensure_ascii=False)}\n"
                f"has_review: {str(has_review).lower()}\n"
                "---\n\n"
                f"# {date}「{title}」\n\n"
                f"{body}\n"
            )
            path = CORPUS / f"{eid}.md"
            # 変化があったファイルだけ書き直す（qmd の再埋め込み対象を絞る）
            if not path.exists() or path.read_text(encoding="utf-8") != md:
                path.write_text(md, encoding="utf-8")
            seen.add(eid)
            rows_out.append((eid, date, title, author, url))

    for p in CORPUS.glob("*.md"):
        if p.stem not in seen:
            p.unlink()

    with INDEX.open("w", encoding="utf-8") as f:
        f.write("id\tdate\ttitle\tauthor\turl\n")
        for eid, date, title, author, url in rows_out:
            f.write(f"{eid}\t{date}\t{title}\t{author}\t{url}\n")

    n_url = sum(1 for r in rows_out if r[4])
    print(f"wrote {len(rows_out)} entries ({n_url} with review URL) to {CORPUS}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
