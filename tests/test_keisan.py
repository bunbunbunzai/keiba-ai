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
