#!/usr/bin/env python3
"""bookmeter CLI のテスト。実行: python3 test_bookmeter.py

ネットワークは使わない。fetch_all のページングは get_json を差し替えて検証する。
"""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

_here = Path(__file__).parent
from importlib.machinery import SourceFileLoader
_loader = SourceFileLoader("bookmeter", str(_here / "bookmeter"))
_spec = importlib.util.spec_from_loader("bookmeter", _loader)
bm = importlib.util.module_from_spec(_spec)
sys.modules["bookmeter"] = bm
_loader.exec_module(bm)


def book_rec(id=1, book_id=100, title="本", author="", author_name="",
             page=None, book_page=None, created="2026/01/02"):
    return {
        "id": id,
        "created_at": created,
        "page": page,
        "author_name": author_name,
        "book": {
            "id": book_id,
            "title": title,
            "page": book_page,
            "author": {"name": author},
        },
    }


def review(id=1, book_id=100, content="感想", nice=0, created="2026/01/02"):
    return {
        "id": id,
        "created_at": created,
        "content": content,
        "nice": {"count": nice},
        "contents": {"book": {"id": book_id, "title": "本", "page": None, "author": {"name": ""}}},
        "user": {"id": 9828, "name": "okhiroyuki"},
    }


class FmtDateTest(unittest.TestCase):
    def test_slash_to_hyphen(self):
        self.assertEqual(bm.fmt_date("2026/09/06"), "2026-09-06")

    def test_invalid_kept_as_is(self):
        self.assertEqual(bm.fmt_date(""), "")
        self.assertEqual(bm.fmt_date("読了日未登録"), "読了日未登録")


class AuthorTest(unittest.TestCase):
    def test_legacy_csv_uses_book_author_only(self):
        # 旧出力形式: book.author.name のみ。record.author_name は見ない
        rec = book_rec(author="村上春樹", author_name="村上 春樹")
        self.assertEqual(bm.author_of(rec, fallback=False), "村上春樹")

    def test_fallback_for_stats(self):
        rec = book_rec(author="", author_name="安部 龍太郎")
        self.assertEqual(bm.author_of(rec), "安部 龍太郎")

    def test_fullwidth_space_normalized(self):
        rec = book_rec(author="小川\u3000哲")
        self.assertEqual(bm.author_of(rec), "小川 哲")


class PageTest(unittest.TestCase):
    def test_legacy_csv_uses_book_page(self):
        # 旧出力形式: book.page のみ。record.page は見ない
        rec = book_rec(page=320, book_page=314)
        self.assertEqual(bm.page_of(rec), 314)

    def test_zero_page_is_blank(self):
        rec = book_rec(book_page=0, page=282)
        self.assertEqual(bm.page_of(rec), "")


class TopAuthorsTest(unittest.TestCase):
    def test_space_variants_merged(self):
        books = [
            book_rec(id=1, author="宮本 輝"),
            book_rec(id=2, author="宮本輝"),
            book_rec(id=3, author="宮本 輝"),
        ]
        top = bm.top_authors(books, top=5)
        self.assertEqual(top, [{"author": "宮本 輝", "records": 3}])

    def test_year_filter(self):
        books = [
            book_rec(id=1, author="A", created="2025/01/01"),
            book_rec(id=2, author="A", created="2026/01/01"),
        ]
        top = bm.top_authors(books, year=2026)
        self.assertEqual(top[0]["records"], 1)


class SummarizeTest(unittest.TestCase):
    def test_counts(self):
        books = [
            book_rec(id=1, book_id=100, book_page=100),
            book_rec(id=2, book_id=100, book_page=100),  # 再読
            book_rec(id=3, book_id=101, book_page=None),
        ]
        s = bm.summarize(books, [review()])
        self.assertEqual(s["records"], 3)
        self.assertEqual(s["unique_books"], 2)
        self.assertEqual(s["pages"], 200)
        self.assertEqual(s["reviews"], 1)


class FetchAllTest(unittest.TestCase):
    def test_paging_until_count(self):
        pages = [
            {"metadata": {"count": 3}, "resources": [{"id": 1}, {"id": 2}]},
            {"metadata": {"count": 3}, "resources": [{"id": 3}]},
        ]
        calls = []
        orig = bm.get_json

        def fake(url, retries=3, retry_wait=10.0):
            calls.append(url)
            return pages[len(calls) - 1]

        bm.get_json = fake
        try:
            got = bm.fetch_all("reviews", 9828, interval=0)
        finally:
            bm.get_json = orig
        self.assertEqual(len(got), 3)
        self.assertEqual(calls[0].count("offset=0"), 1)
        self.assertEqual("limit=24" in calls[0], True)

    def test_stop_on_empty_page(self):
        orig = bm.get_json
        bm.get_json = lambda url, **kw: {"metadata": {"count": 0}, "resources": []}
        try:
            self.assertEqual(bm.fetch_all("reviews", 9828, interval=0), [])
        finally:
            bm.get_json = orig


class ExportTest(unittest.TestCase):
    def test_csv_row_join_by_review_id(self):
        books = [book_rec(id=7, book_id=100, title="タイトル", author="著者",
                          book_page=200, created="2026/09/06")]
        reviews = [review(id=7, book_id=100, content="よかった", nice=3)]
        rows = bm.csv_rows(books, reviews)
        self.assertEqual(
            rows[0],
            ["2026-09-06", "タイトル", "著者", 200, "よかった",
             "https://bookmeter.com/reviews/7", 3],
        )

    def test_csv_row_without_review(self):
        books = [book_rec(id=8, book_id=101)]
        rows = bm.csv_rows(books, [])
        self.assertEqual(rows[0], ["2026-01-02", "本", "", "", "", "", ""])


if __name__ == "__main__":
    unittest.main()
