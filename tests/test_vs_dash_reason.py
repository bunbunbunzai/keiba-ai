import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "site"))
import versus


def _res(rows, win):
    return {"rows": rows, "payouts": {"単勝": [{"combo": str(n), "yen": y} for n, y in win]}}


def test_scratched_horse_with_dash_finish_settles_the_race():
    rows = [{"number": 1, "finish": "1", "margin": ""}, {"number": 2, "finish": "2", "margin": "1"},
            {"number": 3, "finish": "-", "margin": "取消"}]
    r = versus.race_result(_res(rows, [(1, 190)]), [1, 2, 3])
    assert r["state"] == "final" and r["fin"]["3"] == "取消"


def test_dash_with_stop_or_exclusion_reads_the_margin():
    rows = [{"number": 1, "finish": "1"}, {"number": 2, "finish": "-", "margin": "中止"}, {"number": 3, "finish": "-", "margin": "除外"}]
    r = versus.race_result(_res(rows, [(1, 300)]), [1, 2, 3])
    assert r["state"] == "final" and (r["fin"]["2"], r["fin"]["3"]) == ("中止", "除外")


def test_dash_without_reason_stays_pending():
    rows = [{"number": 1, "finish": "1"}, {"number": 2, "finish": "-", "margin": ""}]
    assert versus.race_result(_res(rows, [(1, 300)]), [1, 2])["state"] == "pending"


def test_called_off_race_is_still_void():
    rows = [{"number": 1, "finish": "-", "margin": "取止"}, {"number": 2, "finish": "-", "margin": "取止"}]
    assert versus.race_result(_res(rows, []), [1, 2])["state"] == "void"
