"""出馬表の取得が空・一部失敗のときに成功扱いにしないことの検査（点検 P2・P13）。"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import common  # noqa: E402
import jra_cards  # noqa: E402
import parse_rakuten  # noqa: E402
import rakuten  # noqa: E402


# --- 中央 ---
def test_jra_ok_on_a_normal_day():
    assert jra_cards.verdict(expected=36, pages=3, written=36, empty=0) is None


def test_jra_ok_on_a_day_without_racing():
    assert jra_cards.verdict(expected=0, pages=0, written=0, empty=0) is None


def test_jra_fails_when_meetings_found_but_nothing_written():
    assert jra_cards.verdict(expected=0, pages=2, written=0, empty=0)


def test_jra_fails_when_yesterdays_cards_exist_but_today_finds_nothing():
    assert jra_cards.verdict(expected=24, pages=0, written=0, empty=0)


def test_jra_fails_when_a_race_has_no_horses():
    assert jra_cards.verdict(expected=24, pages=2, written=23, empty=1)


# --- 地方 ---
def test_rakuten_failed_pages_lists_errors():
    log = {"venues": [{"venue_rid": "v", "races": ["a", "b"]}],
           "pages": [{"kind": "card", "rid": "a"}, {"kind": "card", "rid": "b", "error": "timeout"}]}
    assert rakuten.failed_pages(log) == ["card b: timeout"]


def test_rakuten_venue_without_races_is_a_failure():
    log = {"venues": [{"venue_rid": "v", "races": []}], "pages": []}
    assert rakuten.failed_pages(log) == ["venue v: レースIDが0件"]


def test_parse_keeps_previous_card_when_new_html_has_no_horses(monkeypatch, tmp_path):
    monkeypatch.setattr(common, "DATA_DIR", tmp_path)
    monkeypatch.setattr(parse_rakuten, "DATA_DIR", tmp_path)
    date, rid = "20991231", "202912310000000101"
    raw = tmp_path / "raw" / date / "rakuten_card"
    raw.mkdir(parents=True)
    (raw / f"{rid}.html").write_text("<html><body>メンテナンス中</body></html>", encoding="utf-8")
    cur = tmp_path / "races" / date / f"{rid}.json"
    cur.parent.mkdir(parents=True)
    cur.write_text(json.dumps({"race_id": rid, "horses": [{"number": 1}], "field": 1}), encoding="utf-8")
    n, empty = parse_rakuten.run(date)
    assert empty == [rid]
    assert json.loads(cur.read_text(encoding="utf-8"))["horses"] == [{"number": 1}]
