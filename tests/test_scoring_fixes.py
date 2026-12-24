"""採点の修正（返還・的中の数え方・同着）の回帰テスト。実行: python -m pytest tests/test_scoring_fixes.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import score  # noqa: E402


def pred(bets, hon=7):
    return {"race_id": "t", "confidence": "B", "marks": {"◎": hon}, "bets": bets}


PAY = {"単勝": [{"combo": "7", "yen": 450}], "複勝": [{"combo": "7", "yen": 180}, {"combo": "3", "yen": 140}, {"combo": "11", "yen": 520}],
       "ワイド": [{"combo": "3-7", "yen": 390}, {"combo": "7-11", "yen": 1840}, {"combo": "3-11", "yen": 1210}]}


def res(extra_rows, payouts=None):
    rows = [{"number": 7, "finish": "1"}, {"number": 3, "finish": "2"}, {"number": 11, "finish": "3"}] + extra_rows
    return {"rows": rows, "payouts": dict(payouts if payouts is not None else PAY)}


# S1：中央は着順欄に「取消」「除外」、地方は着差欄に「除外」「取消」とだけ書かれ、払戻表に返還の注記が無いことがある
def test_jra_scratch_in_finish_column_is_refunded():
    s = score.score_race(pred([{"type": "ワイド", "combo": "7-9"}, {"type": "単勝", "combo": "7"}]), res([{"number": 9, "finish": "取消"}]))
    assert (s["stake"], s["return"], s["refund"]) == (200, 100 + 450, 100), s


def test_local_exclusion_in_margin_column_is_refunded():
    s = score.score_race(pred([{"type": "複勝", "combo": "8"}]), res([{"number": 8, "finish": "-", "margin": "除外"}]))
    assert (s["return"], s["refund"]) == (100, 100), s


def test_horse_that_started_and_did_not_finish_is_not_refunded():
    for word in ("中止", "失格"):
        s = score.score_race(pred([{"type": "複勝", "combo": "8"}]), res([{"number": 8, "finish": word}]))
        assert (s["return"], s["refund"]) == (0, 0), (word, s)
        s = score.score_race(pred([{"type": "複勝", "combo": "8"}]), res([{"number": 8, "finish": "-", "margin": word}]))
        assert (s["return"], s["refund"]) == (0, 0), (word, s)


def test_frame_bets_are_not_refunded_by_horse_number():
    s = score.score_race(pred([{"type": "枠連", "combo": "1-9"}]), res([{"number": 9, "finish": "取消"}]))
    assert s["refund"] == 0, s


# S2：返還だけのレースは「的中」ではない
def test_refund_only_race_has_no_winning_ticket():
    s = score.score_race(pred([{"type": "複勝", "combo": "9"}, {"type": "単勝", "combo": "3"}]), res([{"number": 9, "finish": "取消"}]))
    assert (s["return"], s["refund"], s["hit_return"], s["hit_count"]) == (100, 100, 0, 0), s


def test_hit_count_counts_winning_tickets_only():
    s = score.score_race(pred([{"type": "単勝", "combo": "7"}, {"type": "複勝", "combo": "3"}, {"type": "複勝", "combo": "9"}]), res([{"number": 9, "finish": "取消"}]))
    assert (s["hit_count"], s["hit_return"], s["refund"], s["return"]) == (2, 450 + 140, 100, 690), s


# S3：同着は全頭を正式な順位のまま残す
def test_dead_heat_for_first_keeps_both_horses():
    r = {"rows": [{"number": 6, "finish": "1"}, {"number": 10, "finish": "1", "margin": "同着"}, {"number": 5, "finish": "3"}, {"number": 2, "finish": "4"}],
         "payouts": {"単勝": [{"combo": "6", "yen": 300}, {"combo": "10", "yen": 500}]}}
    s = score.score_race(pred([{"type": "単勝", "combo": "10"}], hon=10), r)
    assert s["placings"] == [[1, 6], [1, 10], [3, 5]], s
    assert s["top3"] == [6, 10, 5], s
    assert s["return"] == 500 and s["honmei_finish"] == "1", s


def test_dead_heat_for_third_keeps_both_horses():
    r = {"rows": [{"number": 1, "finish": "1"}, {"number": 2, "finish": "2"}, {"number": 3, "finish": "3"}, {"number": 4, "finish": "3"}],
         "payouts": {"単勝": [{"combo": "1", "yen": 200}]}}
    s = score.score_race(pred([]), r)
    assert s["placings"] == [[1, 1], [2, 2], [3, 3], [3, 4]], s


def test_summary_counts_hit_races_by_winning_tickets(tmp_path, monkeypatch):
    import json
    date = "20990101"
    (tmp_path / "predictions" / date).mkdir(parents=True)
    (tmp_path / "data" / "results" / date).mkdir(parents=True)
    p1 = {"race_id": "a", "confidence": "B", "marks": {"◎": 7}, "bets": [{"type": "複勝", "combo": "9"}]}
    p2 = {"race_id": "b", "confidence": "B", "marks": {"◎": 7}, "bets": [{"type": "単勝", "combo": "7"}]}
    for p in (p1, p2):
        (tmp_path / "predictions" / date / f"{p['race_id']}.json").write_text(json.dumps(p), encoding="utf-8")
        (tmp_path / "data" / "results" / date / f"{p['race_id']}.json").write_text(json.dumps(res([{"number": 9, "finish": "取消"}])), encoding="utf-8")
    monkeypatch.setattr(score, "ROOT", tmp_path)
    monkeypatch.setattr(score, "DATA_DIR", tmp_path / "data")
    s = score.run(date)
    assert (s["hit_races"], s["return"]) == (1, 100 + 450), s
    import csv
    rows = list(csv.DictReader((tmp_path / "results_ledger.csv").open(encoding="utf-8")))
    assert [(r["race_id"], r["hit_n"], r["refund"]) for r in rows] == [("a", "0", "100"), ("b", "1", "0")], rows


def test_is_hit_helper():
    assert score.is_hit({"return": 100, "hit_count": 0}) is False
    assert score.is_hit({"return": 450, "hit_count": 1}) is True
    assert score.is_hit({"return": 450}) is True  # hit_count の無い古い採点
    assert score.is_hit({"return": 0}) is False


# --- 払戻表に買った券種の行が無いとき（監査 M6）：金額の扱いは変えず、気づけるように記録する ---
def _wide_bet_without_wide_payouts():
    import score
    pred = {"race_id": "X", "marks": {"◎": 1}, "bets": [{"type": "ワイド", "combo": "1-2"}, {"type": "単勝", "combo": "1"}]}
    res = {"payouts": {"単勝": [{"combo": "1", "yen": 150}], "複勝": [{"combo": "1", "yen": 100}]},
           "rows": [{"finish": "1", "number": 1}, {"finish": "2", "number": 2}]}
    return score.score_race(pred, res)


def test_bet_type_missing_from_payout_table_is_recorded():
    sc = _wide_bet_without_wide_payouts()
    assert sc["missing_types"] == ["ワイド"]
    assert (sc["stake"], sc["return"], sc["hit_count"]) == (200, 150, 1)   # 金額はこれまでどおり（外れとして数える）


def test_no_missing_types_key_on_a_normal_race():
    import score
    pred = {"race_id": "X", "marks": {"◎": 1}, "bets": [{"type": "単勝", "combo": "2"}]}
    res = {"payouts": {"単勝": [{"combo": "1", "yen": 150}]}, "rows": []}
    assert "missing_types" not in score.score_race(pred, res)


def test_no_missing_types_for_a_race_without_any_payouts():
    import score
    pred = {"race_id": "X", "marks": {"◎": 1}, "bets": [{"type": "単勝", "combo": "2"}]}
    sc = score.score_race(pred, {"payouts": {}, "rows": []})
    assert sc["voided"] and "missing_types" not in sc
