"""2026-12-07 の直しの回帰テスト（取りやめのレースの表示・見送りの行・記事の表・看板の数字・楽天競馬の案内）。

実行: python -m pytest tests/test_kaizen_1207.py -q
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT / "scraper"))

import build  # noqa: E402
import column  # noqa: E402
import extra  # noqa: E402
import versus  # noqa: E402

BET = [{"type": "単勝", "combo": "3"}]
DONE = {"rows": [{"finish": "1", "number": 3, "margin": ""}, {"finish": "2", "number": 2, "margin": "１"}],
        "payouts": {"単勝": [{"combo": "3", "yen": 160}]}}
# 取りやめのレースの採点（scraper/score.py）：払戻が無いので voided、着順は「-」
VOID_SC = {"stake": 100, "return": 0, "voided": True, "honmei_finish": "-", "top3": [], "placings": [], "hits": []}


def void_res() -> dict:
    """取りやめのレースの結果（楽天競馬の形。2026-12-06 高知4R など）。"""
    return {"payouts": {"_refund": []},
            "rows": [{"finish": "-", "number": n, "margin": "取止", "time": "-"} for n in (1, 2, 3)]}


def sc(stake, ret, hit_count=None, **kw):
    d = {"stake": stake, "return": ret, "voided": False, "top3": [3, 2, 1], "placings": [[1, 3], [2, 2], [3, 1]], "hits": [],
         "honmei_finish": "1" if ret else "4"}
    if hit_count is not None:
        d["hit_count"] = hit_count
    d.update(kw)
    return d


def pred(conf, bets, score, result, venue="高知", no=4):
    """一覧やレースページの部品に渡す予想（build.predictions が作る形の、使う分だけ）。"""
    return {"race_id": f"2026120631291104{no:02d}", "confidence": conf, "bets": bets, "marks": {"◎": 3, "〇": 2},
            "horses": [{"number": 3, "win_pct": 40}], "_score": score, "_result": result,
            "_race": {"venue": venue, "race_no": no, "post_time": "16:35", "race_name": "C3-16", "surface": "ダ", "distance": 1300,
                      "field": 3, "horses": [{"number": n, "name": f"馬{n}", "odds": 4.8, "popularity": n} for n in (1, 2, 3)]}}


# ---- Task 1：取りやめの見分け ----
def test_versus_treats_cancelled_race_as_void():
    assert versus.race_result(void_res(), [1, 2, 3])["state"] == "void"
