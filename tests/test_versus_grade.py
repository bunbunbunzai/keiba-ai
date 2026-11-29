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
