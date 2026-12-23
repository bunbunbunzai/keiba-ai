"""2026-12-24 の直し：年の一覧・全頭診断の表の見切れ、重賞の一覧に予想がまだの重賞を出す。

実行: python -m pytest tests/test_kaizen_1224.py -q
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "site"), str(ROOT / "scraper")]

import column  # noqa: E402
import glossdata  # noqa: E402
import graded_cols  # noqa: E402
import weekly  # noqa: E402


def test_table_class_year_and_shindan():
    y = ["日付", "レース", "勝ち馬（人気）", "2着", "3着"]
    assert column.table_class(y + ["勝ち馬の騎手", "単勝", "3連単"]) == "yk"
    assert column.table_class(y + ["騎手"]) == "yk"
    assert column.table_class(["日付", "レース", "コース"]) == ""
    z = ["印", "馬番", "馬名", "枠", "斤量", "騎手", "評価点"]
    for w in ("想定勝率", "想定勝率（AI）"):
        assert column.table_class(z + [w, "単勝", "判定"]) == "zs"


@pytest.fixture
def week(monkeypatch):
    monkeypatch.setattr(weekly, "TODAY", "20261224")
    monkeypatch.setattr(weekly, "SCHED", [
        {"date": "20261220", "name": "終わったレース", "grade": "G1", "venue": "阪神", "slug": "past"},
        {"date": "20261226", "name": "ホープフルステークス", "grade": "G1", "venue": "中山", "slug": "hopeful-stakes"},
        {"date": "20261227", "name": "有馬記念", "grade": "G1", "venue": "中山", "slug": "arima-kinen"},
        {"date": "20270221", "name": "フェブラリーS", "grade": "G1", "venue": "東京", "slug": "february-stakes"}])
    monkeypatch.setattr(weekly, "PREDS", {})
    monkeypatch.setattr(weekly, "GDATA", {})
    monkeypatch.setattr(weekly, "FEAT", {"tokyo-daishoten": [
        {"slug": "tokyo-daishoten2026-guide", "series": "tdt2026", "race_date": "20261229", "race_venue": "大井", "race_grade": "G1", "title": "t"}]})
    monkeypatch.setattr(weekly, "publish_when", lambda d, slug="": "あとで公開予定")
    monkeypatch.setattr(weekly, "_guide_name", lambda slug: "東京大賞典")
    monkeypatch.setattr(weekly, "_has_graded", lambda slug: slug != "tokyo-daishoten")


def test_coming_lists_races_without_predictions(week):
    rows = weekly.coming()
    assert [r["name"] for r in rows] == ["ホープフルステークス", "有馬記念", "東京大賞典"]  # 日付順。過去と2週間より先は出さない
    assert rows[1]["href"] == "/graded/arima-kinen/"
    assert rows[2]["href"] == "/column/tokyo-daishoten2026-guide/" and rows[2]["when"] == "12月28日（月）の夜に公開予定"


def test_coming_skips_published(week, monkeypatch):
    monkeypatch.setattr(weekly, "PREDS", {"arima-kinen": [("20261227", {}, "有馬記念", "G1")]})
    assert "有馬記念" not in [r["name"] for r in weekly.coming()]


def test_two_corner_records_of_long_races_are_not_the_4th_corner():
    def race(dist, corners, surface="芝"):
        r = {"distance": dist, "surface": surface, "rows": [{"corners": corners}]}
        graded_cols.drop_half_corners(r)
        return graded_cols.pos4(r["rows"][0])
    assert race(2500, "13-13") is None  # 2013年の有馬記念：前半の2つだけ
    assert race(2500, "13-13-12-2") == 2
    assert race(1600, "5-4") == 4  # 1600mはもともと2つ
    assert race(4100, "3-2", "障害") == 2


def test_glossary_keeps_last_year_until_new_year_columns_exist(tmp_path):
    assert glossdata._year_of("20270105", tmp_path) == 2026  # 記事がまだ無い：前の年のまま（リンク切れで公開が止まらない）
    for k in ("g1-kekka", "chokyoshi", "hinba", "waku"):
        (tmp_path / f"year2027-{k}.md").write_text("x", encoding="utf-8")
    assert glossdata._year_of("20270310", tmp_path) == 2027
