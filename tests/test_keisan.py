"""払戻金の一覧と、点数計算の早見表（site/sitekit.py）のテスト。

JavaScript 側（site/keisan.js）は tests/keisan.test.js。同じ答えで確かめる。
実行: python -m pytest tests/test_keisan.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))

import sitekit  # noqa: E402

PAY = {"単勝": [{"combo": "11", "yen": 780}], "馬単": [{"combo": "11-4", "yen": 7370}],
       "複勝": [{"combo": "11", "yen": 180}, {"combo": "4", "yen": 220}, {"combo": "13", "yen": 200}],
       "ワイド": [{"combo": "4-11", "yen": 1170}, {"combo": "11-13", "yen": 610}, {"combo": "4-13", "yen": 870}],
       "枠連": [{"combo": "4-7", "yen": 1490}], "3連複": [{"combo": "4-11-13", "yen": 6450}],
       "3連単": [{"combo": "11-4-13", "yen": 41780}], "馬連": [{"combo": "4-11", "yen": 4270}]}


# ---- 払戻金の一覧 ----
def test_payout_rows_follow_the_usual_order_of_bet_types():
    rows = sitekit.payout_rows(PAY, [])
    assert [r["type"] for r in rows] == ["単勝", "複勝", "複勝", "複勝", "枠連", "馬連", "ワイド", "ワイド", "ワイド", "馬単", "3連複", "3連単"]


def test_payout_rows_mark_the_first_row_of_each_type_with_its_span():
    rows = sitekit.payout_rows(PAY, [])
    assert [r["span"] for r in rows if r["type"] == "複勝"] == [3, 0, 0]
    assert rows[0]["span"] == 1


def test_payout_rows_mark_combinations_this_site_hit():
    rows = sitekit.payout_rows(PAY, ["複勝 4 220円", "ワイド 4-11 1170円"])
    won = [(r["type"], r["combo"]) for r in rows if r["won"]]
    assert won == [("複勝", "4"), ("ワイド", "4-11")]


def test_payout_rows_keep_unknown_types_at_the_end_and_skip_empty_ones():
    rows = sitekit.payout_rows({"単勝": [{"combo": "1", "yen": 150}], "5重勝": [{"combo": "1-2-3-4-5", "yen": 99999}], "馬連": []}, [])
    assert [r["type"] for r in rows] == ["単勝", "5重勝"]


def test_payout_rows_ignore_broken_entries():
    rows = sitekit.payout_rows({"単勝": [{"combo": "1"}, "x", {"combo": "2", "yen": 300}]}, [])
    assert [(r["combo"], r["yen"]) for r in rows] == [("2", 300)]


def test_payout_rows_without_data_is_empty():
    assert sitekit.payout_rows(None, []) == [] and sitekit.payout_rows({}, None) == []


# ---- 点数の計算（早見表に使う） ----
def test_box_points():
    assert [sitekit.box_points("馬連", n) for n in (2, 3, 4, 5, 6)] == [1, 3, 6, 10, 15]
    assert [sitekit.box_points("ワイド", n) for n in (3, 5)] == [3, 10]
    assert [sitekit.box_points("馬単", n) for n in (2, 3, 4, 5)] == [2, 6, 12, 20]
    assert [sitekit.box_points("3連複", n) for n in (3, 4, 5, 6, 7)] == [1, 4, 10, 20, 35]
    assert [sitekit.box_points("3連単", n) for n in (3, 4, 5, 6)] == [6, 24, 60, 120]


def test_box_points_with_too_few_horses_is_zero():
    assert sitekit.box_points("3連単", 2) == 0 and sitekit.box_points("馬連", 1) == 0


def test_nagashi_points():
    assert sitekit.nagashi_points("馬連", axis=1, m=5) == 5
    assert sitekit.nagashi_points("馬単", axis=1, m=5) == 5
    assert sitekit.nagashi_points("馬単", axis=1, m=5, multi=True) == 10
    assert sitekit.nagashi_points("3連複", axis=1, m=5) == 10
    assert sitekit.nagashi_points("3連複", axis=2, m=5) == 5
    assert sitekit.nagashi_points("3連単", axis=1, m=5) == 20
    assert sitekit.nagashi_points("3連単", axis=1, m=5, multi=True) == 60
    assert sitekit.nagashi_points("3連単", axis=2, m=5) == 5
    assert sitekit.nagashi_points("3連単", axis=2, m=5, multi=True) == 30


def test_nagashi_points_for_combinations_that_do_not_exist_is_zero():
    assert sitekit.nagashi_points("馬連", axis=2, m=5) == 0
    assert sitekit.nagashi_points("3連複", axis=1, m=1) == 0


# ---- 合成オッズ ----
def test_synthetic_odds():
    assert sitekit.synthetic_odds([2.0, 2.0]) == 1.0
    assert sitekit.synthetic_odds([3.0, 6.0]) == 2.0
    assert sitekit.synthetic_odds([]) is None and sitekit.synthetic_odds([0, 5.0]) is None


def test_payout_rows_match_hits_written_in_another_order():
    # 採点の文字列は買い目の書き方のまま（馬連 11-4）。払戻の表は 4-11。順番の無い券種は並べ替えて比べる
    rows = sitekit.payout_rows(PAY, ["馬連 11-4 4270円", "3連複 13-11-4 6450円", "馬単 4-11 0円"])
    won = [(r["type"], r["combo"]) for r in rows if r["won"]]
    assert won == [("馬連", "4-11"), ("3連複", "4-11-13")]


def test_payout_rows_skip_internal_keys_such_as_refund_list():
    rows = sitekit.payout_rows({"単勝": [{"combo": "1", "yen": 150}], "_refund": ["7"]}, [])
    assert [r["type"] for r in rows] == ["単勝"]


# ---- 期待値・シミュレーター・税金（site/keisan.py） ----
import keisan  # noqa: E402


def _race(rid, venue, horses, rows, payouts, marks=None, conf="A", score=None, surface="ダ", jra=False):
    return {"race_id": ("jra_" if jra else "") + rid, "venue": venue, "marks": marks or {}, "confidence": conf,
            "_race": {"horses": horses, "surface": surface, "venue": venue},
            "_result": {"rows": rows, "payouts": payouts}, "_score": score}


ODDS_RACE = _race("r1", "園田",
                  [{"number": 1, "odds": 1.2}, {"number": 2, "odds": 5.0}, {"number": 3, "odds": 30.0},
                   {"number": 4, "odds": 120.0}, {"number": 5, "odds": None}, {"number": 6, "odds": 8.0}],
                  [{"number": 1, "finish": "1"}, {"number": 2, "finish": "2"}, {"number": 3, "finish": "3"},
                   {"number": 4, "finish": "4"}, {"number": 5, "finish": "5"}, {"number": 6, "finish": "取消"}],
                  {"単勝": [{"combo": "1", "yen": 120}]})


def test_odds_band_stats_count_runners_by_odds_and_skip_scratched_horses():
    old = _race("r0", "園田", [{"number": 1, "odds": 1.2}], [{"number": 1, "finish": "1"}], {"単勝": [{"combo": "1", "yen": 120}]})
    nopay = _race("r2", "園田", [{"number": 1, "odds": 1.2}], [{"number": 1, "finish": "1"}], {})
    st = {b["label"]: b for b in keisan.odds_band_stats({"20261020": [old], "20261111": [ODDS_RACE, nopay]}, "20261026")}
    assert (st["1.0〜1.4倍"]["n"], st["1.0〜1.4倍"]["win"], st["1.0〜1.4倍"]["top3"], st["1.0〜1.4倍"]["ret"]) == (1, 1, 1, 120)
    assert (st["4.0〜5.9倍"]["n"], st["4.0〜5.9倍"]["win"], st["4.0〜5.9倍"]["top3"]) == (1, 0, 1)
    assert (st["30〜49.9倍"]["n"], st["100倍以上"]["n"], st["100倍以上"]["top3"]) == (1, 1, 0)
    assert st["8.0〜9.9倍"]["n"] == 0
    assert sum(b["n"] for b in st.values()) == 4


def test_odds_bands_cover_all_odds_without_gaps():
    b = keisan.ODDS_BANDS
    assert b[0][0] == 1.0 and b[-1][1] == float("inf")
    assert all(x[1] == y[0] for x, y in zip(b, b[1:]))


def test_sim_data_rows_follow_the_layout_used_by_the_browser():
    a = _race("a", "東京", [{"number": 1, "odds": 2.0}, {"number": 2, "odds": 6.0}, {"number": 3, "odds": 3.5}],
              [{"number": 3, "finish": "1"}, {"number": 1, "finish": "2"}, {"number": 2, "finish": "3"}],
              {"単勝": [{"combo": "3", "yen": 350}], "複勝": [{"combo": "3", "yen": 150}, {"combo": "1", "yen": 200}, {"combo": "2", "yen": 300}]},
              marks={"◎": 3}, conf="A", score={"stake": 200, "return": 500, "hit_count": 1, "voided": False}, surface="芝", jra=True)
    b = _race("b", "園田", [{"number": 1, "odds": None}, {"number": 2, "odds": None}],
              [{"number": 1, "finish": "1"}, {"number": 2, "finish": "取消"}],
              {"単勝": [{"combo": "1", "yen": 110}], "_refund": ["2"]},
              marks={"◎": 2}, conf="見送り", score={"stake": 0, "return": 0, "hit_count": 0, "voided": False})
    no_hon = _race("c", "園田", [], [{"number": 1, "finish": "1"}], {"単勝": [{"combo": "1", "yen": 110}]}, marks={})
    early = _race("d", "園田", [], [{"number": 1, "finish": "1"}], {"単勝": [{"combo": "1", "yen": 110}]}, marks={"◎": 1})
    s = keisan.sim_data({"20261020": [early], "20261111": [a, no_hon], "20261112": [b]}, "20261026")
    assert s["venues"] == ["東京", "園田"]
    assert (s["from"], s["to"]) == ("20261111", "20261112")
    assert s["rows"] == [[20261111, 0, 1, "A", 35, 2, 1, 350, 150, 200, 500, 3, 0, 0, 1],
                         [20261112, 1, 0, "見送り", 0, 0, 0, 0, 0, 0, 0, 2, 1, 1, 0]]


def test_ichiji_matches_the_browser_calculation():
    assert keisan.ichiji(2000000, 500000) == {"gain": 1500000, "deduction": 500000, "amount": 1000000, "half": 500000}
    assert keisan.ichiji(600000, 200000)["amount"] == 0
    assert keisan.ichiji(900000, 0)["half"] == 200000


SIM_ROWS = [
    [20261111, 0, 1, "A", 35, 2, 1, 350, 150, 200, 500, 12, 0, 0, 1],
    [20261112, 1, 0, "B", 20, 1, 4, 0, 0, 100, 0, 10, 1, 0, 0],
    [20261201, 1, 0, "C", 80, 4, 3, 0, 240, 100, 240, 14, 1, 0, 1],
    [20261202, 0, 1, "見送り", 50, 3, 2, 0, 180, 0, 0, 16, 0, 0, 0],
    [20261203, 1, 0, "A", 0, 0, 0, 0, 0, 100, 100, 9, 1, 1, 0],
]


def test_sim_table_gives_the_win_and_place_return_of_the_ai_pick_by_group():
    t = {r["label"]: r for r in keisan.sim_table(SIM_ROWS, "20261101")}
    assert (t["すべて"]["n"], round(t["すべて"]["tan"], 2), round(t["すべて"]["fuku"], 2)) == (3, 116.67, 130.0)
    assert (t["中央（JRA）"]["n"], t["中央（JRA）"]["tan"], t["中央（JRA）"]["fuku"]) == (1, 350.0, 150.0)
    assert (t["地方"]["n"], t["地方"]["tan"], t["地方"]["fuku"]) == (2, 0.0, 120.0)
    assert [t[f"自信度{c}"]["n"] for c in "ABC"] == [1, 1, 1]
    assert keisan.sim_table(SIM_ROWS, "20261231")[0]["tan"] is None
