"""公開する対戦データと月別AI単勝成績を確認する。"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
import versus

def test_tokyo_race_stopped_runner():
    res = json.loads((ROOT / "data/results/20261128/jra_05_01.json").read_text(encoding="utf8"))
    p = {"marks": {"◎": 8}, "_result": res}
    days, ai = versus.game_data({"20261128":[p]}, lambda *a: "/r", lambda p:"東京1R",
                                lambda *a: "202611281000", lambda p: [8])
    assert days["20261128"]["/r"]["fin"]["8"] in ("中止", "競走中止")
    assert ai["202611"] == {"n":1, "hits":0, "ret":0, "roi":0}

if __name__ == "__main__":
    test_tokyo_race_stopped_runner()


def test_complete_positions_and_win_payments_before_final():
    def publish(fin, wins):
        result = {"rows": [{"number": n, "finish": f} for n, f in fin.items()],
                  "payouts": {"単勝": [{"combo": n, "yen": y} for n, y in wins]}}
        p = {"marks": {"◎": 1}, "_result": result}
        days, ai = versus.game_data({"20261128": [p]}, lambda *a: "/r", lambda p: "東京1R",
                                    lambda *a: "202611281000", lambda p: [1, 2, 3])
        return days["20261128"]["/r"], ai

    for fin, wins in [
        ({1: "1", 2: "2"}, [(1, 120)]),
        ({1: "1", 2: "-", 3: "3"}, [(1, 120)]),
        ({1: "1", 2: "2", 3: "3"}, [(2, 150)]),
        ({1: "1", 2: "1", 3: "中止"}, [(1, 120)]),
        ({1: "1", 2: "2", 3: "除外"}, [(1, 0)]),
    ]:
        rc, ai = publish(fin, wins)
        assert rc["state"] == "pending"
        assert not ai or ai["202611"]["n"] == 0
    rc, ai = publish({1: "1", 2: "1", 3: "中止"}, [(1, 120), (2, 150)])
    assert rc["state"] == "final"
    assert ai["202611"]["ret"] == 120
