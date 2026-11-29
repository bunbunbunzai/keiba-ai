"""サイト側の成績表示の回帰テスト（返還だけ・見送り・同着）。実行: python -m pytest tests/test_build_results.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scraper"))

import build  # noqa: E402


def sc(stake, ret, hit_count=None, **kw):
    d = {"stake": stake, "return": ret, "voided": False, "top3": [7, 3, 11], "placings": [[1, 7], [2, 3], [3, 11]], "hits": []}
    if hit_count is not None:
        d["hit_count"] = hit_count
    d.update(kw)
    return d


def test_refund_only_is_not_a_hit():
    assert build.is_hit(sc(200, 100, hit_count=0)) is False
    assert build.is_hit(sc(200, 450, hit_count=1)) is True


def test_old_scores_without_hit_count_fall_back_to_return():
    assert build.is_hit(sc(100, 450)) is True
    assert build.is_hit(sc(100, 0)) is False


def test_result_text_for_refund_only_race():
    t = build.result_text({"_score": sc(200, 100, hit_count=0)})
    assert "不的中" in t and "返還" in t, t


def test_result_text_for_race_without_bets_says_no_bet():
    t = build.result_text({"_score": sc(0, 0, hit_count=0)})
    assert "不的中" not in t and "買い目なし" in t, t


def test_result_text_shows_dead_heat():
    t = build.result_text({"_score": sc(100, 500, hit_count=1, top3=[6, 10, 5], placings=[[1, 6], [1, 10], [3, 5]])})
    assert "6・10（1着同着）" in t, t


def test_ledger_hit_rate_uses_winning_tickets():
    rows = [{"stake": "200", "return": "100", "honmei_finish": "5", "hit_n": "0"},
            {"stake": "100", "return": "450", "honmei_finish": "1", "hit_n": "1"},
            {"stake": "100", "return": "0", "honmei_finish": "4"}]
    assert build.totals(rows)["hit"] == "33.3%"


def test_mark_stats_count_dead_heat_by_official_position():
    p = {"_score": {"stake": 100, "return": 0, "voided": False, "top3": [6, 10, 5], "placings": [[1, 6], [1, 10], [3, 5]]},
         "marks": {"◎": 6, "〇": 10, "▲": 5}, "_race": {"horses": [{"number": n} for n in (2, 5, 6, 10)], "venue": "佐賀"}, "_result": {"rows": [], "payouts": {}}}
    a = build.build_mark_stats({"20261031": [p]})["全体"]
    assert a["races"] == 1
    assert (a["pos"][1]["◎"], a["pos"][1]["〇"], a["pos"][2]["〇"], a["pos"][3]["▲"]) == (1, 1, 0, 1), a["pos"]


def test_scoreboard_hit_rate_ignores_races_without_bets():
    def p(conf, bets, s):
        return {"confidence": conf, "bets": bets, "_score": s, "_race": {"venue": "佐賀"}, "race_id": str(id(s))}
    ps = [p("B", [{"type": "単勝", "combo": "1"}], sc(100, 450, hit_count=1)),
          p("B", [{"type": "単勝", "combo": "2"}], sc(100, 0, hit_count=0)),
          p("C", [], sc(0, 0, hit_count=0))]
    html = build.scoreboard("20261107", ps)
    assert "的中レース（50%）" in html, html
    assert "2／2" in html, html
