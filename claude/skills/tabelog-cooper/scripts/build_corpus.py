#!/usr/bin/env python3
"""tabelog エクスポートの raw/reviews.json から、スキルのコーパスと index.tsv を生成する。

読み込み先: tabelog エクスポートの raw/reviews.json
（既定は ~/Documents/Default Project/tabelog-export、--data-dir で変更可。
 tabelog fetch が生成する。要素の主なキー: bid, store, area, area_genre,
 visit, update, score, meal, budget, comment, photos, store_url, review_url）

書き込み先:
  references/corpus/<bid>.md   口コミ1件あたり1ファイル（フロントマンダ + 本文）
  references/index.tsv         bid, visit, update, store, area_genre, score, review_url

bid は口コミ詳細URL内の口コミID（B…）。raw に存在しない投稿のファイルは削除する。
前回生成ファイルとの差分更新のため、本文が変わったものだけ書き直す。
標準ライブラリのみ使用。
"""
import json
import os
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
CORPUS = SKILL_DIR / "references" / "corpus"
INDEX = SKILL_DIR / "references" / "index.tsv"
DEFAULT_DATA_DIR = os.environ.get(
    "TABELOG_DATA_DIR",
    str(Path.home() / "Documents" / "Default Project" / "tabelog-export"),
)


def j(v) -> str:
    return json.dumps(v, ensure_ascii=False) if v is not None else '""'


def meal_label(meal: str) -> str:
    if meal == "lunch":
        return "昼"
    if meal == "dinner":
        return "夜"
    return ""


def corpus_md(rec: dict) -> str:
    score = rec.get("score")
    score_s = f"{meal_label(rec.get('meal') or '')} {score}".strip() if score is not None else ""
    visit = (rec.get("visit") or "").strip()
    comment = (rec.get("comment") or "").strip() or "（本文なし・点数のみの投稿）"
    head = " / ".join(
        x
        for x in [
            f"{visit}訪問" if visit else "",
            score_s,
            rec.get("area_genre") or rec.get("area") or "",
            rec.get("budget") or "",
        ]
        if x
    )
    photos = "\n".join(f"![写真]({p})" for p in (rec.get("photos") or []))
    return (
        "---\n"
        f"bid: {j(rec.get('bid'))}\n"
        f"store: {j(rec.get('store'))}\n"
        f"visit: {j(visit)}\n"
        f"update: {j(rec.get('update'))}\n"
        f"score: {j(str(score) if score is not None else '')}\n"
        f"meal: {j(rec.get('meal'))}\n"
        f"area_genre: {j(rec.get('area_genre'))}\n"
        f"budget: {j(rec.get('budget'))}\n"
        f"store_url: {j(rec.get('store_url'))}\n"
        f"review_url: {j(rec.get('review_url'))}\n"
        "---\n\n"
        f"# {visit + ' ' if visit else ''}{rec.get('store') or ''}（{score_s or '点数なし'}）\n\n"
        + (f"{head}\n\n" if head else "")
        + f"{comment}\n\n{photos}\n"
    )


def main() -> int:
    data_dir = (
        Path(sys.argv[sys.argv.index("--data-dir") + 1])
        if "--data-dir" in sys.argv
        else Path(DEFAULT_DATA_DIR)
    )
    raw_path = data_dir / "raw" / "reviews.json"
    if not raw_path.exists():
        print(f"reviews.json not found: {raw_path}", file=sys.stderr)
        return 1

    records = json.loads(raw_path.read_text(encoding="utf-8"))
    CORPUS.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    rows_out = []
    for rec in sorted(records, key=lambda r: (r.get("visit") or "", r.get("update") or "")):
        bid = rec.get("bid")
        if not bid:
            continue
        seen.add(bid)
        path = CORPUS / f"{bid}.md"
        md = corpus_md(rec)
        if not path.exists() or path.read_text(encoding="utf-8") != md:
            path.write_text(md, encoding="utf-8")
        rows_out.append(
            (
                bid,
                rec.get("visit") or "",
                rec.get("update") or "",
                rec.get("store") or "",
                rec.get("area_genre") or "",
                "" if rec.get("score") is None else str(rec.get("score")),
                rec.get("review_url") or "",
            )
        )

    for p in CORPUS.glob("*.md"):
        if p.stem not in seen:
            p.unlink()

    with INDEX.open("w", encoding="utf-8") as f:
        f.write("bid\tvisit\tupdate\tstore\tarea_genre\tscore\treview_url\n")
        for row in rows_out:
            f.write("\t".join(row) + "\n")

    n_comment = sum(1 for r in records if (r.get("comment") or "").strip())
    print(
        f"wrote {len(rows_out)} entries ({n_comment} with comment) to {CORPUS}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
