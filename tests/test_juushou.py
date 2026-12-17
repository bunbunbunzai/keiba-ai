"""WIN5・トリプル馬単の買い目（site/juushou.py）のテスト。いちばん大事な決まり：合計は必ず1万円以内。

実行: python -m pytest tests/test_juushou.py -q
"""
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))

import juushou as J  # noqa: E402


def rnd_leg(r, n):
    w = [r.random() ** 2 + 0.01 for _ in range(n)]
    s = sum(w)
    return {i + 1: x / s for i, x in enumerate(w)}


def test_plans_are_two_and_never_above_10000_yen():
    assert J.MAX_YEN == 10000 and [b for b, _ in J.PLANS] == [1000, 10000]
    assert J.max_points(10000, J.WIN5_UNIT) == 100 and J.max_points(1000, J.WIN5_UNIT) == 10
    assert J.max_points(10000, J.TRIPLE_UNIT) == 200 and J.max_points(1000, J.TRIPLE_UNIT) == 20
    assert J.max_points(50000, J.WIN5_UNIT) == 100  # 1万円を超える予算を渡しても1万円まで


def test_win5_and_triple_stay_within_budget_for_random_days():
    r = random.Random(1217)
    for _ in range(200):
        w5 = [rnd_leg(r, r.randint(2, 18)) for _ in range(5)]
        t3 = [rnd_leg(r, r.randint(2, 16)) for _ in range(3)]
        for budget, _name in J.PLANS:
            a = J.win5_plan(w5, J.max_points(budget, J.WIN5_UNIT))
            b = J.triple_plan(t3, J.max_points(budget, J.TRIPLE_UNIT))
            assert 100 <= J.yen(a, J.WIN5_UNIT) <= budget <= 10000
            assert 50 <= J.yen(b, J.TRIPLE_UNIT) <= budget <= 10000
            assert all(len(set(x)) == len(x) >= 1 for x in a + b)
            assert all(p[0] != p[1] for leg in b for p in leg)


def test_win5_keeps_solid_race_single_and_widens_open_race():
    solid = {1: 0.80, 2: 0.10, 3: 0.10}
    open_ = {n: 0.125 for n in range(1, 9)}
    plan = J.win5_plan([solid, open_, solid, solid, solid], 10)
    assert plan[0] == [1] and len(plan[1]) >= 5 and J.points(plan) <= 10


def test_win5_picks_most_likely_horses_first():
    leg = {4: 0.5, 7: 0.3, 2: 0.2}
    assert J.win5_plan([leg] * 5, 1) == [[4]] * 5
    assert all(x[0] == 4 for x in J.win5_plan([leg] * 5, 100))


def test_missing_leg_gives_no_plan():
    leg = {1: 0.6, 2: 0.4}
    assert J.win5_plan([leg, {}, leg, leg, leg], 100) is None
    assert J.triple_plan([leg, leg, {}], 200) is None
    assert J.win5_plan([], 100) is None


def test_probs_uses_adj_pct_then_score():
    assert J.probs({"horses": [{"number": 1, "adj_pct": 60.0}, {"number": 2, "adj_pct": 20.0}]}) == {1: 0.75, 2: 0.25}
    p = J.probs({"horses": [{"number": 1, "score": 30, "adj_pct": 50}, {"number": 2, "score": 30}]})
    assert p == {1: 0.5, 2: 0.5}  # 1頭でも adj_pct が欠けていれば評価点から
    assert J.probs({"horses": [{"number": 1, "adj_pct": 100}]}) == {} and J.probs(None) == {}
    assert J.probs({"horses": [{"number": 1, "score": 0}, {"number": 2}]}) == {}


def test_pair_probs_order_and_sum():
    pp = J.pair_probs({1: 0.5, 2: 0.3, 3: 0.2})
    assert pp[0][0] == (1, 2) and abs(sum(p for _, p in pp) - 1) < 1e-9
    assert abs(dict(pp)[(1, 2)] - 0.5 * 0.3 / 0.5) < 1e-9


def test_feel_words():
    assert [J.feel(x) for x in (0.40, 0.399, 0.25, 0.249, None)] == ["堅い", "ふつう", "ふつう", "割れそう", ""]


def card(v, no, pt):
    return {"venue": v, "race_no": no, "post_time": pt}


def test_triple_targets_last_three_races_and_close_time():
    cards = [card("川崎", n, f"{14 + n // 4}:{(n % 4) * 15:02d}") for n in range(1, 13)] + [card("園田", n, "12:00") for n in range(1, 13)]
    t = J.triple_targets(cards)
    assert list(t) == ["川崎"] and [c["race_no"] for c in t["川崎"]["legs"]] == [10, 11, 12]
    assert t["川崎"]["legs"][0]["post_time"] == "16:30" and t["川崎"]["close"] == "16:25"


def test_triple_targets_edge_cases():
    assert J.triple_targets([card("大井", 1, "15:00"), card("大井", 2, "15:30")]) == {}
    t = J.triple_targets([card("大井", 10, "20:00"), card("大井", 11, ""), card("大井", 12, "20:50"), card("大井", "x", "1")])
    assert t["大井"]["close"] == "19:55"
    assert J.triple_targets([card("門別", n, "") for n in (10, 11, 12)])["門別"]["close"] == ""
    assert J.triple_targets([card("船橋", n, "00:02") for n in (1, 2, 3)])["船橋"]["close"] == "23:57"


def test_chance_matches_selection():
    leg = {1: 0.5, 2: 0.3, 3: 0.2}
    assert abs(J.chance([[1], [1, 2]], [leg, leg]) - 0.4) < 1e-9
    assert abs(J.chance([[(1, 2)]], [leg], pairs=True) - 0.3) < 1e-9


# ---- 答え合わせ（site/build.py の kaime_result）----
def _pred(pcts, finish):
    """pcts：{馬番: 勝つ見込み%}、finish：{着順: [馬番]}"""
    rows = [{"finish": k, "number": n} for k, ns in finish.items() for n in ns]
    return {"horses": [{"number": n, "adj_pct": v} for n, v in pcts.items()], "_result": {"rows": rows}}


def test_kaime_result_counts_hit_legs_and_handles_missing():
    import build as B
    leg = {1: 60.0, 2: 30.0, 3: 10.0}
    won, lost = _pred(leg, {"1": [1], "2": [2]}), _pred(leg, {"1": [3], "2": [1]})
    assert B.kaime_result([won, won, lost, won, won], "win5", 1000) == (4, 5)
    assert B.kaime_result([won] * 5, "win5", 1000) == (5, 5)
    assert B.kaime_result([won, lost, won], "triple", 1000) == (2, 3)
    assert B.kaime_result([won, None, won], "triple", 1000) is None           # 予想が無いレース
    assert B.kaime_result([won, _pred(leg, {}), won], "triple", 10000) is None  # 結果がまだ
    dead = _pred(leg, {"1": [1, 2]})  # 1着同着
    assert B.kaime_result([dead, won, won], "triple", 1000) == (3, 3)


def test_kaime_html_totals_never_exceed_10000_yen():
    import re
    import build as B
    r = random.Random(7)
    for kind, n in (("win5", 5), ("triple", 3)):
        for _ in range(30):
            preds = [{"_race": {}, "horses": [{"number": i + 1, "name": f"馬{i + 1}", "adj_pct": r.random() * 30 + 1} for i in range(r.randint(2, 16))]} for _ in range(n)]
            ys = [int(y) for y in re.findall(r"data-yen='(\d+)'", B.kaime_html(preds, ["x"] * n, kind))]
            assert ys and all(0 < y <= 10000 for y in ys)
    assert "そろってから" in B.kaime_html([None] * 5, ["x"] * 5, "win5")
