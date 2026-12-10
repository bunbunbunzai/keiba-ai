"""2026-12-11：Google に見せるページを絞る・消したページの一覧（11月のコアアップデートへの対応 1・2）のテスト。

設計：docs/superpowers/specs/2026-12-11-google-shibori-design.md
実行: python -m pytest tests/test_google_shibori.py -q
"""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT / "scraper"))

import build  # noqa: E402
import column  # noqa: E402
import extra  # noqa: E402
import horses  # noqa: E402
import sitekit  # noqa: E402
import weekly  # noqa: E402

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
BASE = "https://example.com"


def locs(xml: str) -> list[tuple[str, str]]:
    return [(u.findtext(f"{NS}loc"), u.findtext(f"{NS}lastmod")) for u in ET.fromstring(xml)]


# ---- 1. 消したページの一覧（/sitemap-removed.xml） ----
def test_removed_sitemap_lists_missing_pages_with_the_removal_date():
    xml = sitekit.removed_sitemap({"2026-12-04": ["/jockey/bbb/", "/horse/aaa/"]}, lambda p: False, BASE, "2026-12-11")
    assert locs(xml) == [(BASE + "/horse/aaa/", "2026-12-04"), (BASE + "/jockey/bbb/", "2026-12-04")]


def test_removed_sitemap_skips_pages_that_exist_again():
    xml = sitekit.removed_sitemap({"2026-12-04": ["/horse/aaa/", "/horse/back/"]}, lambda p: p == "/horse/back/", BASE, "2026-12-11")
    assert [u for u, _ in locs(xml)] == [BASE + "/horse/aaa/"]


def test_removed_sitemap_drops_old_removals():
    assert locs(sitekit.removed_sitemap({"2026-12-04": ["/horse/aaa/"]}, lambda p: False, BASE, "2027-03-10")) == []


def test_removed_list_in_the_repository_is_readable():
    d = build.load_json(ROOT / "data" / "removed_urls.json")
    paths = d["removed"]["2026-12-04"]
    assert len(paths) > 10000
    assert all(p.startswith(("/horse/", "/jockey/")) and p.endswith("/") for p in paths)
    assert len(paths) == len(set(paths))


# ---- 2. レースページ・日付ページ ----
def pred(name, venue="東京", race_id="jra202612100511", grade=None):
    r = {"race_name": name, "venue": venue}
    if grade:
        r["grade"] = grade
    return {"race_name": name, "race_id": race_id, "venue": venue, "_race": r}


ORDINARY_JRA = pred("3歳以上1勝クラス")
ORDINARY_LOCAL = pred("C2一", venue="園田", race_id="nar2026121027")
GRADED = pred("阪神ジュベナイルフィリーズ", venue="阪神", grade="G1")
LOCAL_GRADED = pred("兵庫ジュニアグランプリ(Jpn2)", venue="園田", race_id="nar2026112627")


@pytest.fixture()
def today(monkeypatch):
    monkeypatch.setattr(build, "TODAY", "20261211")


def test_ordinary_race_is_hidden_from_google_from_the_start(today):
    assert build.race_hidden("20261213", ORDINARY_JRA) and build.race_hidden("20261211", ORDINARY_LOCAL)


def test_graded_race_stays_visible(today):
    assert not build.race_hidden("20261213", GRADED)
    assert not build.race_hidden("20261126", LOCAL_GRADED)


def test_old_rule_still_decides_how_long_bing_is_told(today):
    assert not build.old_race_hidden("20261205", ORDINARY_JRA)  # 中央は7日
    assert build.old_race_hidden("20261204", ORDINARY_JRA)
    assert build.old_race_hidden("20261208", ORDINARY_LOCAL)  # 地方は3日


def test_race_hidden_since_keeps_the_old_date_for_races_hidden_before():
    assert build.race_hidden_since("20261120", ORDINARY_LOCAL) == "2026-11-23"
    assert build.race_hidden_since("20261101", ORDINARY_JRA) == "2026-11-23"


def test_race_hidden_since_is_the_policy_day_for_races_visible_until_now():
    assert build.race_hidden_since("20261210", ORDINARY_JRA) == sitekit.GOOGLE_OFF_SINCE == "2026-12-11"
    assert build.race_hidden_since("20261211", ORDINARY_LOCAL) == "2026-12-11"


def test_race_hidden_since_is_empty_for_new_races():
    assert build.race_hidden_since("20261213", ORDINARY_JRA) == ""


def test_day_page_is_visible_for_seven_days(today):
    assert not build.day_hidden("20261212") and not build.day_hidden("20261205")
    assert build.day_hidden("20261204")
    assert build.day_hidden_since("20261020") == "2026-12-11"
    assert build.day_hidden_since("20261206") == "2026-12-13"


# ---- 3. 馬・重賞ページ・コラム ----
def test_horse_is_visible_only_with_an_upcoming_graded_entry(monkeypatch):
    monkeypatch.setattr(weekly, "ENTRY_BY_HORSE", {"アリマノウマ": {"slug": "arima-kinen"}})
    monkeypatch.setattr(weekly, "NOM_BY_HORSE", {"トクベツトウロク": {"slug": "hopeful-stakes", "kind": "nom"}})
    assert horses.google_visible("アリマノウマ") and horses.google_visible("トクベツトウロク")
    assert not horses.google_visible("ジュウショデタウマ")


def test_graded_page_needs_a_race_guide(tmp_path):
    (tmp_path / "data" / "race_guides").mkdir(parents=True)
    (tmp_path / "data" / "race_guides" / "arima-kinen.json").write_text("{}", encoding="utf-8")
    assert extra.graded_google_visible(tmp_path, "arima-kinen")
    assert not extra.graded_google_visible(tmp_path, "jbc-classic")


def col(slug, series="gdata", kind=None):
    c = {"slug": slug, "series": series, "draft": False}
    if kind:
        c["kind"] = kind
    return c


def test_template_rule_hides_g1_split_data_articles():
    assert column._hidden_template(col("japan-cup-nenrei-kishu", kind="nenrei-kishu"))
    assert column._hidden_template(col("arima-kinen-ninki-waku", kind="ninki-waku"))
    assert column._hidden_template(col("champions-cup-zenso", kind="zenso"))
    assert column._hidden_template(col("mile-nenrei-kishu", series="mile2026"))  # 特集の中の同じ型の記事（11月前半）
    assert column._hidden_template(col("eliza-ninki-waku", series="eliza2026"))


def test_template_rule_keeps_past_results_jinx_and_feature_articles():
    assert not column._hidden_template(col("japan-cup-kako-kekka", kind="kako-kekka"))
    assert not column._hidden_template(col("japan-cup-jinx", kind="jinx"))
    assert not column._hidden_template(col("jc-zensou", series="jc2026"))  # 今年の出走馬への当てはめ
    assert not column._hidden_template(col("champions-cup2026-zensou", series="jcd2026"))  # 今年の前哨戦の結果


def test_template_rule_hides_fan_vote_articles_only():
    assert column._hidden_template(col("arima2026-oshi-pog", series="arima2026"))
    assert column._hidden_template(col("arima2026-vote-koba", series="arima2026"))
    assert not column._hidden_template(col("arima2026-guide", series="arima2026"))
    assert not column._hidden_template(col("arima2026-fan-vote", series="arima2026"))
