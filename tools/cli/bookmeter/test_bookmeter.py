#!/usr/bin/env python3
"""bookmeter CLI のテスト。実行: python3 test_bookmeter.py

ネットワークは使わない。fetch_all のページングは get_json を差し替えて検証する。
"""

import datetime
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


class FetchDiffTest(unittest.TestCase):
    """差分取り込み（known_ids による打ち切り）と merge_raw の検証。"""

    def _run(self, pages, known_ids, stop_pages=2):
        calls = []
        orig = bm.get_json

        def fake(url, retries=3, retry_wait=10.0):
            calls.append(url)
            return pages[len(calls) - 1]

        bm.get_json = fake
        try:
            got = bm.fetch_all("reviews", 9828, interval=0,
                               known_ids=known_ids, stop_pages=stop_pages)
        finally:
            bm.get_json = orig
        return got, calls

    def test_stops_after_known_pages(self):
        # 既知レコードだけで2ページ続いたら打ち切り（新規1件+既知2ページ=3ページ取得）
        pages = [
            {"metadata": {"count": 9}, "resources": [{"id": 9}]},
            {"metadata": {"count": 9}, "resources": [{"id": 1}, {"id": 2}]},
            {"metadata": {"count": 9}, "resources": [{"id": 3}, {"id": 4}]},
            {"metadata": {"count": 9}, "resources": [{"id": 5}, {"id": 6}]},
        ]
        got, calls = self._run(pages, {1, 2, 3, 4, 5, 6, 7, 8})
        self.assertEqual(len(calls), 3)
        self.assertEqual([r["id"] for r in got], [9, 1, 2, 3, 4])

    def test_known_page_after_new_records_resets_run(self):
        # 既知レコードを含むページでは打ち切りカウンタをリセットする
        pages = [
            {"metadata": {"count": 7}, "resources": [{"id": 9}]},
            {"metadata": {"count": 7}, "resources": [{"id": 1}]},
            {"metadata": {"count": 7}, "resources": [{"id": 2}, {"id": 10}]},  # 新規を含む
            {"metadata": {"count": 7}, "resources": [{"id": 3}, {"id": 4}]},
            {"metadata": {"count": 7}, "resources": [{"id": 5}, {"id": 6}]},
        ]
        got, calls = self._run(pages, {1, 2, 3, 4, 5, 6, 7, 8})
        self.assertEqual(len(calls), 5)
        self.assertEqual([r["id"] for r in got], [9, 1, 2, 10, 3, 4, 5, 6])

    def test_merge_raw_keeps_old_beyond_stop(self):
        fetched = [book_rec(id=9, created="2026/12/13")]
        old = [book_rec(id=8, created="2026/12/01"),
               book_rec(id=9, created="2026/12/13")]
        merged = bm.merge_raw(fetched, old)
        self.assertEqual([r["id"] for r in merged], [9, 8])
        # 取得側を優先するため、同じ id の既存レコードは1件だけ
        self.assertEqual(len([r for r in merged if r["id"] == 9]), 1)

    def test_merge_raw_sorts_by_date_desc(self):
        fetched = [book_rec(id=1, created="2026/12/13")]
        old = [book_rec(id=2, created="2026/11/01"),
               book_rec(id=3, created="2027/01/01")]
        merged = bm.merge_raw(fetched, old)
        self.assertEqual([r["id"] for r in merged], [3, 1, 2])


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


class RecentAuthorsTest(unittest.TestCase):
    def test_window_filter_and_merge(self):
        books = [
            book_rec(id=1, author="宮本 輝", created="2026/12/01"),
            book_rec(id=2, author="宮本輝", created="2026/11/01"),
            book_rec(id=3, author="宮本 輝", created="2024/01/01"),  # 窓外
        ]
        top = bm.recent_authors(books, months=12, today=datetime.date(2026, 12, 6))
        self.assertEqual(top, [{"author": "宮本 輝", "records": 2}])


class TitleTest(unittest.TestCase):
    def test_normalize_title(self):
        self.assertEqual(
            bm.normalize_title("君が手にするはずだった\u3000黄金"), "君が手にするはずだった黄金"
        )
        self.assertEqual(
            bm.normalize_title("君が手にするはずだった 黄金"), "君が手にするはずだった黄金"
        )


BOOKLOG_FIXTURE = '''
        <div class="itemListArea">
                <div class="itemListImage">
                  <a href="/item/1/4122078504" onclick="track('search','item','image');">
                </div>
                <div class="itemListInfo">
<h3 class="b10M">
  <a href="/item/1/4122078504" class="title">風に立つ (中公文庫)</a>
</h3>
<div class="descMini">
  <div class="itemInfoElmBox">
        <span class="itemInfoElm">
            <a class="author" href="/author/%E6%9F%9A%E6%9C%88%E8%A3%95%E5%AD%90">柚月裕子</a>
          </span>
        <span class="itemInfoElm">
    本
    </span>
        <span class="itemInfoElm">
    2026年10月21日
    </span>
'''
BOOKLOG_FIXTURE2 = BOOKLOG_FIXTURE.replace("4122078504", "9999999999").replace(
    "風に立つ (中公文庫)", "誓いの証言 &amp; 続編").replace(
    "2026年10月21日", "2026年3月26日")


class BooklogParseTest(unittest.TestCase):
    def test_parse_blocks(self):
        got = bm.booklog_parse(BOOKLOG_FIXTURE + BOOKLOG_FIXTURE2)
        self.assertEqual(len(got), 2)
        self.assertEqual(got[0]["title"], "風に立つ (中公文庫)")
        self.assertEqual(got[0]["author"], "柚月裕子")
        self.assertEqual(got[0]["published"], "2026-10-21")
        self.assertEqual(got[0]["link"], "https://booklog.jp/item/1/4122078504")
        self.assertEqual(got[1]["title"], "誓いの証言 & 続編")

    def test_no_date_block_skipped(self):
        chunk = BOOKLOG_FIXTURE.replace("2026年10月21日", "発売日未定")
        self.assertEqual(bm.booklog_parse(chunk), [])


class NewBooksTest(unittest.TestCase):
    def test_read_marker_uses_title_match(self):
        books = [book_rec(id=1, title="風に立つ", book_page=100)]
        authors = [{"author": "柚月裕子", "records": 1}]
        orig = bm.get_html
        bm.get_html = lambda url: BOOKLOG_FIXTURE
        try:
            rows = bm.new_books_for_authors(books, authors, lookback=24)
        finally:
            bm.get_html = orig
        self.assertEqual(rows[0]["read"], True)
        self.assertEqual(rows[0]["published"], "2026-10-21")

    def test_type_filter_keeps_bunko_only(self):
        books = []
        authors = [{"author": "柚月裕子", "records": 1}]
        html = BOOKLOG_FIXTURE + BOOKLOG_FIXTURE2  # 「(中公文庫)」と「(単行本扱いでない)」
        # 2件目はタイトルに文庫を含まない
        orig = bm.get_html
        bm.get_html = lambda url: html
        try:
            rows = bm.new_books_for_authors(
                books, authors, lookback=24, type_filter="文庫"
            )
        finally:
            bm.get_html = orig
        self.assertEqual([r["title"] for r in rows], ["風に立つ (中公文庫)"])


class IsbnTest(unittest.TestCase):
    def test_amazon_isbn_from_book(self):
        rec = book_rec()
        rec["book"]["amazon_urls"] = {"registration": "https://www.amazon.co.jp/dp/4101069719"}
        self.assertEqual(bm.amazon_isbn(rec["book"]), "4101069719")
        self.assertIsNone(bm.amazon_isbn(book_rec()["book"]))  # amazon_urlsなし

    def test_booklog_isbn_from_link(self):
        self.assertEqual(bm.booklog_isbn("https://booklog.jp/item/1/4122078504"), "4122078504")
        self.assertEqual(bm.booklog_isbn("https://booklog.jp/item/1/410106971X"), "410106971X")
        self.assertIsNone(bm.booklog_isbn("https://booklog.jp/item/1/41010697"))


class ReadMatchTest(unittest.TestCase):
    def test_read_by_isbn_even_with_edition_suffix(self):
        # 本棚のレコードはAmazon ISBNで照合され、帯番号の有無に左右されない
        books = [book_rec(id=1, title="風に立つ", book_page=100)]
        books[0]["book"]["amazon_urls"] = {"registration": "https://www.amazon.co.jp/dp/4122078504"}
        authors = [{"author": "柚月裕子", "records": 1}]
        orig = bm.get_html
        bm.get_html = lambda url: BOOKLOG_FIXTURE  # link = /item/1/4122078504
        try:
            rows = bm.new_books_for_authors(books, authors, lookback=24)
        finally:
            bm.get_html = orig
        self.assertEqual(rows[0]["read"], True)
        self.assertEqual(rows[0]["isbn"], "4122078504")


class WorkTitleTest(unittest.TestCase):
    def test_strip_format_bracket(self):
        self.assertEqual(bm.work_title("八月の御所グラウンド (文春文庫)"), "八月の御所グラウンド")
        self.assertEqual(bm.work_title("風に立つ (中公文庫 ゆ 6-3)"), "風に立つ")

    def test_keep_volume_number(self):
        self.assertEqual(
            bm.work_title("少女ファイト(16) (イブニングKCDX)"), "少女ファイト(16)"
        )

    def test_nested_bracket(self):
        # ネストした括弧も1組として剥がれる
        self.assertEqual(
            bm.work_title("赤い月の香り (集英社文庫(日本) 透明な夜の香り)"), "赤い月の香り"
        )
        self.assertEqual(bm.work_title("虞姫寂静"), "虞姫寂静")


class ReadBooksByAuthorTest(unittest.TestCase):
    def test_merge_work_variants_keep_latest_with_link(self):
        reviews = [{"id": 55}]
        books = [
            book_rec(id=55, title="風に立つ (中公文庫 ゆ 6-3)", author="柚月裕子",
                     author_name="柚月裕子", created="2026/11/07"),
            book_rec(id=2, title="風に立つ (中公文庫)", author="柚月裕子",
                     author_name="柚月裕子", created="2026/10/21"),
            book_rec(id=3, title="暴虎の牙 上 (角川文庫)", author="柚月裕子",
                     author_name="柚月裕子", created="2026/11/23"),
        ]
        got = bm.read_books_by_author(books, reviews)[bm.author_key("柚月裕子")]
        titles = [g["title"] for g in got]
        self.assertEqual(titles, ["暴虎の牙 上 (角川文庫)", "風に立つ (中公文庫 ゆ 6-3)"])
        self.assertEqual(got[1]["date"], "2026-11-07")
        # 感想つきレコードはレビューURL、なしなら書籍ページ
        self.assertEqual(got[1]["link"], "https://bookmeter.com/reviews/55")
        self.assertEqual(got[0]["link"], "https://bookmeter.com/books/100")


class AllAuthorsTest(unittest.TestCase):
    def test_all_authors_includes_undated(self):
        books = [
            book_rec(id=1, author="A", created="2026/01/01"),
            book_rec(id=2, author="B", created=""),  # 読了日未登録
        ]
        got = bm.all_authors(books)
        self.assertEqual([e["author"] for e in got], ["A", "B"])
        # recent_authorsは未登録を除外する
        got2 = bm.recent_authors(books, months=12, today=datetime.date(2026, 12, 6))
        self.assertEqual([e["author"] for e in got2], ["A"])


if __name__ == "__main__":
    unittest.main()
