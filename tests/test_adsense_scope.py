"""AdSense の「有用性の低いコンテンツ」への対応（2027-01-01）。

広告コードは、Google の検索に載せていて、読む中身のあるページにだけ入れる。i-mobile と案内の小窓は今までどおり。
実行: python -m pytest tests/test_adsense_scope.py -q
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))

import build  # noqa: E402

LONG = "<h1>見出し</h1><p>" + "あ" * 1500 + "</p>"
CODE = "adsbygoogle.js"


def test_indexed_page_with_enough_text_has_the_code():
    assert CODE in build.page("t", LONG, "/column/x/")


@pytest.mark.parametrize("noindex", [True, "google"])
def test_page_hidden_from_google_has_no_code(noindex):
    assert CODE not in build.page("t", LONG, "/horse/x/", noindex=noindex)


def test_page_hidden_only_from_google_keeps_imobile():
    assert build.IMOBILE["el"] in build.page("t", LONG, "/horse/x/", noindex="google")


def test_short_page_has_no_code():
    assert CODE not in build.page("t", "<p>短い</p>", "/monthly/2027-01/")


def test_tags_and_scripts_do_not_count_as_text():
    body = "<script>" + "x" * 3000 + "</script><div class='" + "y" * 3000 + "'>短い</div>"
    assert CODE not in build.page("t", body, "/column/x/")


@pytest.mark.parametrize("path", ["/contact/", "/privacy/", "/operator/", "/venue/", "/horse/", "/days/", "/monthly/", "/review/"])
def test_navigation_and_notice_pages_have_no_code(path):
    assert CODE not in build.page("t", LONG, path)


def test_top_always_has_the_code():
    """トップは AdSense のサイトの確認に使われる。レースの無い日で短くても外さない。"""
    assert CODE in build.page("t", "<p>短い</p>", "/")


def test_operator_says_who_does_what_and_how_errors_are_fixed():
    h = build.OPERATOR
    for s in ("<h2>AIと運営者の分担</h2>", "<h2>数字の出し方</h2>", "<h2>誤りを見つけたとき</h2>", "/changelog/", "/contact/"):
        assert s in h


def test_privacy_names_every_affiliate_network_in_use():
    assert "accesstrade.net" in build.AFF_NTA_YADO and "アクセストレード" in build.PRIVACY


def test_top_about_links_to_original_records():
    h = build.top_about("<p>記録</p>")
    assert "<h2>このサイトについて</h2>" in h and "<p>記録</p>" in h
    for u in ("/limits/", "/tokui/", "/strategy/", "/operator/", "/about/"):
        assert f"href='{u}'" in h


def test_operator_says_it_is_independent_of_the_organizers():
    assert "主催者とは関係" in build.OPERATOR


def test_top_about_lists_only_data_columns_that_exist(monkeypatch):
    monkeypatch.setattr(build, "_col_ok", lambda u: u == "/column/wakujun-yuri/")
    h = build.top_about("")
    assert "href='/column/wakujun-yuri/'" in h and "/column/kyakushitsu-shoritsu/" not in h


def test_column_shows_who_made_it():
    import column
    assert "href='/operator/'" in column.byline() and "全頭ログの中の人" in column.about_maker()
