#!/usr/bin/env python3
"""tabelog CLI のテスト。実行: python3 test_tabelog.py

ネットワークは使わない。HTMLのパースは実際のマークアップを短く写した
フィクスチャで検証する（壊れたときにここに断片を足していく）。
"""

import importlib.util
import json
import sys
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

_here = Path(__file__).parent
_loader = SourceFileLoader("tabelog", str(_here / "tabelog"))
_spec = importlib.util.spec_from_loader("tabelog", _loader)
tl = importlib.util.module_from_spec(_spec)
sys.modules["tabelog"] = tl
_loader.exec_module(tl)


# 実際の一覧カセットのマークアップ（先頭1件分を短縮したもの）
CASSETTE_HTML = '''
  <div class="rvwrst-cassette__item  " data-rst-id="27076029">
    <a class="rvwrst-cassette__link-wrap" href="/smartphone/reviewer/002547624/review/detail/B452252008/">
      <div class="rvwrst-cassette__inner">
        <div class="rvwrst-cassette__head">
          <div class="rvwrst-cassette__badge-wrap"></div>
          <div class="rvwrst-cassette__rst">立ち呑み食堂 むしかり
          </div>
          <div class="rvwrst-cassette__area-genre">
            大阪/立ち飲み、串カツ
          </div>
        </div>
        <div class="p-rvw-cassette rvwrst-cassette__cassette">
          <div class="rvwrst-cassette__last-visited">
            2022/07訪問
          </div>
          <p class="rvwrst-cassette__data-item">
            <span class="rvwrst-cassette__data-num">3回目</span>
          </p>
          <div class="p-rvw-cassette__score rvwrst-cassette__cassette-score">
            <div class="c-rating-v2 c-rating-v2--val40">
              <span class="c-rating-v2__time c-rating-v2__time--dinner">dinner</span>
              <b class="c-rating-v2__val p-rvw-cassette__score-rating-val">4.0</b>
            </div>
            <p class="p-rvw-cassette__score-used">
              ￥1,000～￥1,999 / 1人
            </p>
          </div>
        </div>
        <div class="p-rvw-cassette__comment rvwrst-cassette__cassette-comment">
          <p class="p-rvw-cassette__comment-text">
            餃子がまずデカい！<br />ビールが進む！<br />これは、美味しいですね。もう一...<span class="p-rvw-cassette__comment-more">詳細を見る</span>
          </p>
        </div>
        <div class="rvwrst-cassette__update">
          2022/08/04 更新
        </div>
      </div>
    </a>
  </div>
'''

PAGING_HTML = (
    CASSETTE_HTML
    + '''
  <div data-item-cnt="48" data-item-perpage="20" data-page-key="PG"
       data-url="/smartphone/reviewer/002547624/reviewed_restaurants/next?Srt=D&amp;my_site_uri=002547624"
       id="paging_data" style="display:none;"></div>
'''
)

NEXT_JSON = json.dumps(
    {"html": '<div class="rvwrst-cassette__item  " data-rst-id="12345">'
    '<a href="/smartphone/reviewer/002547624/review/detail/B535168941/">x</a>'
    "</div>"},
    ensure_ascii=False,
)

# 実際のPC版詳細ページの主要部（モダン構造）
DETAIL_HTML = '''<html><head>
<title>okhiroyukiさんが投稿した大衆酒場 ひらやま（大阪/北浜）の口コミ詳細 [食べログ]</title>
<link rel="canonical" href="https://tabelog.com/osaka/A2701/A270102/27013441/dtlrvwlst/B199086001/">
</head><body>
<div class="rvw-item__single-rvw-info">
  <div class="rvw-item__date"><p>
    <span class="rvw-item__visited-date">2022/07&nbsp;訪問</span></p></div>
  <ul class="rvw-item__single-ratings">
    <p class="c-rating-v2 rvw-item__single-ratings-total c-rating-v2--val40">
      <span class="c-rating-v2__time c-rating-v2__time--dinner"><span class="rvw-item__ratings-time">夜の点数：</span></span>
      <b class="c-rating-v2__val c-rating-v2__val--strong">4.0</b></p>
    <ul class="rvw-item__single-ratings-dtlscore rvw-item__single-ratings-dtlscore--in-japan">
      <li>［ 料理・味<strong class="rvw-item__single-ratings-dtlscore-score">-</strong></li>
      <li><span class="rvw-item__ratings-dtlscore-line">&#124;</span> サービス<strong class="rvw-item__single-ratings-dtlscore-score">3.5</strong></li>
      <li><span class="rvw-item__ratings-dtlscore-line">&#124;</span> 雰囲気<strong class="rvw-item__single-ratings-dtlscore-score">-</strong></li>
      <li><span class="rvw-item__ratings-dtlscore-line">&#124;</span> CP<strong class="rvw-item__single-ratings-dtlscore-score">3.0</strong></li>
      <li><span class="rvw-item__ratings-dtlscore-line">&#124;</span> 酒・ドリンク<strong class="rvw-item__single-ratings-dtlscore-score">4.0</strong> ］</li>
    </ul>
  </ul>
</div>
<div class="rvw-item__rvw-comment" property="v:description">
  <p>
    一行目。<br />二行目&amp; 三行目。<br />
  </p>
</div>
<div class="rvw-photo">
  <a data-id="1" class="js-imagebox-trigger" rel="lightbox" href="https://tblg.k-img.com/restaurant/images/Rvw/210981/640x640_rect_abc.jpg">
  <a data-id="1" class="js-imagebox-trigger" rel="lightbox" href="https://tblg.k-img.com/restaurant/images/Rvw/210981/640x640_rect_abc.jpg">
</div>
</body></html>'''


class ShouldRefetchTest(unittest.TestCase):
    """編集検出（一覧カセットの更新日 vs 既存記録）の判定。"""

    def test_full_always_refetches(self):
        item = {"bid": "B1", "update": "2026/12/19"}
        old = {"bid": "B1", "update": "2026/12/19"}
        self.assertTrue(tl.should_refetch(item, old, full=True))

    def test_new_record_refetches(self):
        item = {"bid": "B2", "update": "2026/12/19"}
        self.assertTrue(tl.should_refetch(item, None, full=False))

    def test_same_update_uses_cache(self):
        item = {"bid": "B1", "update": "2026/12/19"}
        old = {"bid": "B1", "update": "2026/12/19"}
        self.assertFalse(tl.should_refetch(item, old, full=False))

    def test_changed_update_refetches(self):
        item = {"bid": "B1", "update": "2026/12/19"}
        old = {"bid": "B1", "update": "2026/12/01"}
        self.assertTrue(tl.should_refetch(item, old, full=False))

    def test_missing_update_trusts_cache(self):
        item = {"bid": "B1", "update": ""}
        old = {"bid": "B1", "update": "2026/12/01"}
        self.assertFalse(tl.should_refetch(item, old, full=False))


class ParseCassettesTest(unittest.TestCase):
    def test_extract_fields(self):
        got = tl.parse_cassettes(CASSETTE_HTML)
        self.assertEqual(len(got), 1)
        c = got[0]
        self.assertEqual(c["bid"], "B452252008")
        self.assertEqual(c["rst_id"], "27076029")
        self.assertEqual(c["store"], "立ち呑み食堂 むしかり")
        self.assertEqual(c["area_genre"], "大阪/立ち飲み、串カツ")
        self.assertEqual(c["visit"], "2022/07訪問")
        self.assertEqual(c["visit_count"], 3)
        self.assertEqual(c["score"], 4.0)
        self.assertEqual(c["meal"], "dinner")
        self.assertEqual(c["budget"], "￥1,000～￥1,999 / 1人")
        self.assertEqual(c["update"], "2022/08/04")

    def test_snippet_strips_tags_and_entity(self):
        got = tl.parse_cassettes(CASSETTE_HTML)
        self.assertIn("餃子がまずデカい！", got[0]["snippet"])
        self.assertNotIn("<br", got[0]["snippet"])
        self.assertNotIn("詳細を見る", got[0]["snippet"])

    def test_visit_count_missing(self):
        got = tl.parse_cassettes(CASSETTE_HTML.replace("3回目", ""))
        self.assertIsNone(got[0]["visit_count"])


class ParsePagingTest(unittest.TestCase):
    def test_unescape_and_counts(self):
        p = tl.parse_paging(PAGING_HTML)
        self.assertEqual(p["item_cnt"], 48)
        self.assertEqual(p["per_page"], 20)
        self.assertEqual(p["page_key"], "PG")
        # &amp; が & に戻る
        self.assertEqual(p["data_url"], "/smartphone/reviewer/002547624/reviewed_restaurants/next?Srt=D&my_site_uri=002547624")

    def test_missing(self):
        self.assertIsNone(tl.parse_paging(CASSETTE_HTML))


class ParseNextJsonTest(unittest.TestCase):
    def test_html_fragment_parsed(self):
        got = tl.parse_next_json(NEXT_JSON)
        self.assertEqual([c["bid"] for c in got], ["B535168941"])


class ParseDetailTest(unittest.TestCase):
    def test_title_and_store(self):
        rec = tl.parse_detail(DETAIL_HTML, "002547624", "B199086001")
        self.assertEqual(rec["store"], "大衆酒場 ひらやま")
        self.assertEqual(rec["area"], "大阪/北浜")
        self.assertEqual(rec["store_url"], "https://tabelog.com/osaka/A2701/A270102/27013441/dtlrvwlst/B199086001/")
        self.assertEqual(rec["review_url"], "https://tabelog.com/rvwr/002547624/rvwdtl/B199086001/")

    def test_comment_br_to_newline(self):
        rec = tl.parse_detail(DETAIL_HTML, "002547624", "B199086001")
        self.assertEqual(rec["comment"], "一行目。\n二行目& 三行目。")

    def test_score_from_class_and_meal(self):
        rec = tl.parse_detail(DETAIL_HTML, "002547624", "B199086001")
        self.assertEqual(rec["score"], 4.0)
        self.assertEqual(rec["meal"], "dinner")
        self.assertEqual(rec["visit"], "2022/07")  # &nbsp; を含む「2022/07 訪問」から

    def test_sub_scores_dash_is_none(self):
        rec = tl.parse_detail(DETAIL_HTML, "002547624", "B199086001")
        self.assertEqual(
            rec["sub_scores"],
            {"料理・味": None, "サービス": 3.5, "雰囲気": None, "CP": 3.0, "酒・ドリンク": 4.0},
        )

    def test_photos_deduped(self):
        rec = tl.parse_detail(DETAIL_HTML, "002547624", "B199086001")
        self.assertEqual(rec["photos"], ["https://tblg.k-img.com/restaurant/images/Rvw/210981/640x640_rect_abc.jpg"])


class MergeRecordTest(unittest.TestCase):
    def test_list_wins_detail_falls_back(self):
        detail = {"store": "詳細側の店名", "visit": "2022/07", "score": 4.0}
        item = {"store": "", "visit": "2026/12訪問", "budget": "～￥999"}
        got = tl.merge_record(detail, item)
        self.assertEqual(got["store"], "詳細側の店名")  # 一覧が空なら詳細を残す
        self.assertEqual(got["visit"], "2026/12")     # 一覧の値で正規化して上書き
        self.assertEqual(got["budget"], "～￥999")


class AreaGenreSplitTest(unittest.TestCase):
    def test_split(self):
        self.assertEqual(tl.area_genre_split("新潟/中華料理、ラーメン"), ("新潟", ["中華料理", "ラーメン"]))

    def test_no_slash(self):
        self.assertEqual(tl.area_genre_split("カフェ"), ("カフェ", []))

    def test_empty(self):
        self.assertEqual(tl.area_genre_split(""), ("", []))


def make_rec(**kw):
    base = {
        "bid": "B000000001", "store": "店", "area_genre": "大阪/カレー",
        "visit": "2026/11", "update": "2026/11/28", "score": 3.5,
        "meal": "lunch", "budget": "～￥999 / 1人", "comment": "本文",
        "sub_scores": {}, "photos": [], "store_url": "https://tabelog.com/x",
        "review_url": "https://tabelog.com/rvwr/002547624/rvwdtl/B000000001/",
    }
    base.update(kw)
    return base


class CsvRowsTest(unittest.TestCase):
    def test_row_fields_and_sort_desc(self):
        old = make_rec(bid="B000000002", visit="2026/10", score=4.0, meal="dinner",
                       sub_scores={"CP": 3.0, "サービス": None})
        rows = tl.csv_rows([old, make_rec()])
        # 訪問月の降順
        self.assertEqual(rows[0][1], "2026/11")  # 訪問月
        self.assertEqual(rows[1][1], "2026/10")
        r = rows[0]
        self.assertEqual(r[3], "店")
        self.assertEqual(r[4], "大阪")
        self.assertEqual(r[5], "カレー")
        self.assertEqual(r[6], 3.5)
        self.assertEqual(r[7], "昼")
        # sub_scores の未入力は空欄
        self.assertEqual(r[9], "")

    def test_score_only_review(self):
        rows = tl.csv_rows([make_rec(comment="", photos=[])])
        self.assertEqual(rows[0][14], "")  # 口コミ列は空
        self.assertEqual(rows[0][17], "")  # 写真列も空


class StatsTest(unittest.TestCase):
    def test_counts_and_avg(self):
        data = tl.stats_data(
            [make_rec(score=3.0), make_rec(bid="B2", score=4.0),
             make_rec(bid="B3", score=None, visit="")]
        )
        self.assertEqual(data["count"], 3)
        self.assertEqual(data["scored_count"], 2)
        self.assertEqual(data["avg_score"], 3.5)
        self.assertEqual(data["top_genres"][0], ("カレー", 3))
        self.assertIn("2026", data["years"])
        self.assertEqual(data["years"]["2026"]["count"], 2)


if __name__ == "__main__":
    unittest.main()
