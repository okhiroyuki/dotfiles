#!/usr/bin/env python3
"""tabelog-cooper の build_corpus.py のテスト。実行: python3 test_build_corpus.py

ネットワークは使わない。CORPUS/INDEX をテスト用一時ディレクトリへ差し替え、
--data-dir でサンプルの raw/reviews.json を渡して main() を実行する。
"""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from importlib.machinery import SourceFileLoader

_here = Path(__file__).parent
_loader = SourceFileLoader("bc_tabelog", str(_here / "scripts" / "build_corpus.py"))
_spec = importlib.util.spec_from_loader("bc_tabelog", _loader)
bc = importlib.util.module_from_spec(_spec)
sys.modules["bc_tabelog"] = bc
_loader.exec_module(bc)


def rec(bid="B531138775", store="月と太陽", genre="ネパール料理・カレー",
        visit="2026-04", update="2026-05-01", score="4.0", meal="lunch",
        comment="10種を選ぶほどのお気に入り。", photos=None):
    return {
        "bid": bid,
        "store": store,
        "area": "中津",
        "area_genre": genre,
        "visit": visit,
        "update": update,
        "score": score,
        "meal": meal,
        "budget": "￥1,000〜￥1,999",
        "comment": comment,
        "photos": photos or [],
        "store_url": "https://tabelog.com/osaka/A3301/A330102/9999/",
        "review_url": f"https://tabelog.com/rvwr/002547624/rvwdtl/{bid}/",
    }


def run_main(tmp: Path, records: list):
    data_dir = tmp / "data"
    (data_dir / "raw").mkdir(parents=True)
    (data_dir / "raw" / "reviews.json").write_text(
        json.dumps(records, ensure_ascii=False), encoding="utf-8"
    )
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
    def test_full_record(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            rc, corpus, index = run_main(tmp, [rec()])
            self.assertEqual(rc, 0)
            md = corpus / "B531138775.md"
            self.assertTrue(md.exists())
            text = md.read_text(encoding="utf-8")
            self.assertIn('store: "月と太陽"', text)
            self.assertIn("visit: \"2026-04\"", text)
            self.assertIn("score: \"4.0\"", text)
            self.assertIn("review_url: \"https://tabelog.com/rvwr/002547624/rvwdtl/B531138775/\"", text)
            self.assertIn("2026-04訪問", text)  # 見出し配下のヘッダ行
            self.assertIn("昼 4.0", text)  # meal ラベル
            self.assertIn("10種を選ぶほどのお気に入り。", text)

            rows = index.read_text(encoding="utf-8").strip().split("\n")
            self.assertEqual(rows[0], "bid\tvisit\tupdate\tstore\tarea_genre\tscore\treview_url")
            self.assertIn("B531138775\t2026-04\t2026-05-01\t月と太陽", rows[1])

    def test_score_only_record(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            rc, corpus, _ = run_main(tmp, [rec(comment="", bid="B111111111")])
            self.assertEqual(rc, 0)
            text = (corpus / "B111111111.md").read_text(encoding="utf-8")
            self.assertIn("（本文なし・点数のみの投稿）", text)

    def test_missing_bid_is_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            rc, corpus, index = run_main(tmp, [rec(bid="")])
            self.assertEqual(rc, 0)
            self.assertEqual(list(corpus.glob("*.md")), [])
            rows = index.read_text(encoding="utf-8").strip().split("\n")
            self.assertEqual(len(rows), 1)  # ヘッダのみ

    def test_stale_files_are_pruned(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            corpus = tmp / "corpus"
            corpus.mkdir(parents=True)
            (corpus / "B000000000.md").write_text("古いファイル\n", encoding="utf-8")
            rc, corpus2, _ = run_main(tmp, [rec()])
            self.assertEqual(rc, 0)
            self.assertFalse((corpus2 / "B000000000.md").exists())
            self.assertTrue((corpus2 / "B531138775.md").exists())

    def test_store_with_quote_is_json_escaped(self):
        with tempfile.TemporaryDirectory() as d:
            tmp = Path(d)
            store = '店"名"前: テスト'
            rc, corpus, _ = run_main(tmp, [rec(store=store, bid="B222222222")])
            self.assertEqual(rc, 0)
            text = (corpus / "B222222222.md").read_text(encoding="utf-8")
            self.assertIn(f"store: {json.dumps(store, ensure_ascii=False)}", text)


if __name__ == "__main__":
    unittest.main()
