#!/usr/bin/env python3
"""bookmeter-cooper の build_corpus.py のテスト。実行: python3 test_build_corpus.py

ネットワークは使わない。CORPUS/INDEX をテスト用一時ディレクトリへ差し替え、
--data-dir でサンプル CSV を渡して main() を実行する。
"""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from importlib.machinery import SourceFileLoader

_here = Path(__file__).parent
_loader = SourceFileLoader("bc_bookmeter", str(_here / "scripts" / "build_corpus.py"))
_spec = importlib.util.spec_from_loader("bc_bookmeter", _loader)
bc = importlib.util.module_from_spec(_spec)
sys.modules["bc_bookmeter"] = bc
_loader.exec_module(bc)

CSV_HEADER = "読了日,タイトル,著者,ページ数,感想,感想URL,もらったいいね数\n"


def run_main(tmp: Path, csv_text: str):
    data_dir = tmp / "data"
    data_dir.mkdir()
    (data_dir / "bookmeter_books_reviews.csv").write_text(csv_text, encoding="utf-8")
    corpus = tmp / "corpus"
    index = tmp / "index.tsv"
    old = bc.CORPUS, bc.INDEX
    bc.CORPUS, bc.INDEX = corpus, index
    try:
        old_argv = sys.argv
        sys.argv = ["build_corpus.py", "--data-dir", str(data_dir)]
        rc = bc.main()
    finally:
        sys.argv = old_argv
        bc.CORPUS, bc.INDEX = old
    return rc, corpus, index


class BuildCorpusTest(unittest.TestCase):
    def test_review_url_becomes_file_id(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            csv_text = CSV_HEADER + (
                "2026-12-06,スプリントゴールで価値を駆動しよう,,288,"
                "スクラムやってるなら、当然スプリントゴールが出てくる。,"
                "https://bookmeter.com/reviews/139429014,3\n"
            )
            rc, corpus, index = run_main(tmp, csv_text)
            self.assertEqual(rc, 0)
            md = corpus / "139429014.md"
            self.assertTrue(md.exists())
            text = md.read_text(encoding="utf-8")
            self.assertIn('title: "スプリントゴールで価値を駆動しよう"', text)
            self.assertIn("date: \"2026-12-06\"", text)
            self.assertIn("https://bookmeter.com/reviews/139429014", text)
            self.assertIn("スクラムやってるなら", text)
            self.assertIn("has_review: true", text)

            rows = index.read_text(encoding="utf-8").strip().split("\n")
            self.assertEqual(rows[0], "id\tdate\ttitle\tauthor\turl")
            self.assertIn("139429014\t2026-12-06\tスプリントゴールで価値を駆動しよう", rows[1])

    def test_no_review_gets_stable_hash_and_marker(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            row = "2026-11-01,本文のない本,著者A,200,（感想なし）,,\n"
            rc, corpus, index = run_main(tmp, CSV_HEADER + row)
            self.assertEqual(rc, 0)
            files = list(corpus.glob("*.md"))
            self.assertEqual(len(files), 1)
            self.assertRegex(files[0].name, r"^[0-9a-f]{12}\.md$")
            text = files[0].read_text(encoding="utf-8")
            self.assertIn("has_review: false", text)
            self.assertIn("（感想なし）", text)

    def test_same_row_same_id(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            row = "2026-11-01,本文のない本,著者A,200,（感想なし）,,\n"
            rc, corpus1, _ = run_main(tmp, CSV_HEADER + row)
            self.assertEqual(rc, 0)
            # 同じ入力からは同じハッシュIDが生成される
            files = list(corpus1.glob("*.md"))
            self.assertEqual(len(files), 1)
            self.assertEqual(files[0].stem, bc.entry_id("", "本文のない本", "2026-11-01"))

    def test_stale_files_are_pruned(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            corpus = tmp / "corpus"
            corpus.mkdir(parents=True)
            (corpus / "999999999999.md").write_text("古いファイル\n", encoding="utf-8")
            csv_text = CSV_HEADER + (
                "2026-12-06,新しい本,,100,感想。,https://bookmeter.com/reviews/1,\n"
            )
            rc, corpus2, _ = run_main(tmp, csv_text)
            self.assertEqual(rc, 0)
            self.assertFalse((corpus2 / "999999999999.md").exists())
            self.assertTrue((corpus2 / "1.md").exists())

    def test_title_with_quote_is_json_escaped(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            title = '「"引用"付き: タイトル」'
            csv_text = CSV_HEADER + f"2026-01-01,{title},著者,100,感想。,,\n"
            rc, corpus, _ = run_main(tmp, csv_text)
            self.assertEqual(rc, 0)
            text = list(corpus.glob("*.md"))[0].read_text(encoding="utf-8")
            self.assertIn(f"title: {json.dumps(title, ensure_ascii=False)}", text)


if __name__ == "__main__":
    unittest.main()
