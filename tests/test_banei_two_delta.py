"""ばんえい（帯広）の△は2頭（2026-12-26のレースから）。AIの△が2頭に足りなければ、印の無い馬のうち補正勝率の高い馬を足す。"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import blend  # noqa: E402
import validate  # noqa: E402

ODDS = {1: 5.0, 2: 2.5, 3: 6.0, 4: 40.0, 5: 9.0, 6: 12.0, 7: 30.0}


def race(venue="帯広ば", date="2026-12-26", odds=ODDS):
    return {"venue": venue, "date": date, "post_time": "15:00", "horses": [{"number": n, "odds": o} for n, o in odds.items()]}


def pred(marks=None):
    return {"race_id": "r", "results_key": "r", "confidence": "B", "marks": marks or {"◎": 2, "〇": 1, "▲": 3, "△": [7]}, "bets": [], "summary": "",
            "horses": [{"number": n, "score": 30} for n in ODDS]}


def test_adds_the_unmarked_horse_with_the_best_chance():
    assert blend.blend(pred(), race())["marks"] == {"◎": 2, "〇": 1, "▲": 3, "△": [7, 5]}


def test_running_again_does_not_add_more():
    q = blend.blend(pred(), race())
    assert blend.blend(q, race())["marks"] == q["marks"]
    assert q["blend"]["ai_marks"]["△"] == [7]


@pytest.mark.parametrize("r", [race(date="2026-12-25"), race(venue="佐賀"), {**race(), "date": None}])
def test_other_races_keep_the_marks(r):
    assert blend.blend(pred(), r)["marks"]["△"] == [7]


def test_two_or_more_are_left_as_they_are():
    m = {"◎": 2, "〇": 1, "▲": 3, "△": [7, 4]}
    assert blend.blend(pred(m), race())["marks"] == m


def test_no_delta_gets_two_and_scratched_horse_is_not_added():
    od = {**ODDS, 5: None}
    assert blend.blend(pred({"◎": 2, "〇": 1, "▲": 3}), race(odds=od))["marks"]["△"] == [6, 7]


@pytest.mark.parametrize("conf,ng", [("A", False), ("B", False), ("C", True)])
def test_validate_allows_trio_for_a_and_b(conf, ng):
    """12/26から自信度Bも3連複を買う。Bの3連複を誤りとしていた。"""
    p = {**pred(), "confidence": conf, "bets": [{"type": "3連複", "combo": "1-2-3"}]}
    assert any("3連複は" in e for e in validate.check(p, race())) is ng
