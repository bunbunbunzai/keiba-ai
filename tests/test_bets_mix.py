"""買い目の決まり（2026-12-26から）：自信度A・Bは3連複 ◎→〇▲→〇▲△、Cはワイド◎-〇の1点。割れたレースは買わない。"""
import json

import pytest

from test_bets_wide import D, FULL, _last_update, _setup, bets, pred, race, wide

MARKS = {"◎": 3, "〇": 7, "▲": 5, "△": [1, 8], "☆": [2]}
TRIO = [{"type": "3連複", "combo": c} for c in ("1-3-5", "1-3-7", "3-5-7", "3-5-8", "3-7-8")]


@pytest.mark.parametrize("conf", ["A", "B"])
def test_ab_buys_trio_without_hoshi(conf):
    assert bets.build(pred(MARKS, confidence=conf), race(FULL), rule="mix") == (TRIO, "")


def test_c_buys_wide():
    assert bets.build(pred(MARKS, confidence="C"), race(FULL), rule="mix") == (wide(3, 7), "")


def test_minasu_buys_nothing():
    assert bets.build(pred(MARKS, confidence="見送り"), race(FULL), rule="mix") == ([], "")


@pytest.mark.parametrize("conf", ["A", "B", "C"])
def test_split_skips(conf):
    p = pred(MARKS, ai_marks={"◎": 7, "〇": 3}, confidence=conf)
    assert bets.build(p, race(FULL), rule="mix") == ([], bets.SPLIT_NOTE)


def test_scratched_horses_are_left_out():
    got, _ = bets.build(pred(MARKS, confidence="A"), race({**FULL, 7: None}), rule="mix")
    assert [b["combo"] for b in got] == ["1-3-5", "3-5-8"]


def test_one_sankaku_is_three_points():  # ばんえいは△が1頭
    got, _ = bets.build(pred({"◎": 3, "〇": 7, "▲": 5, "△": [1]}, confidence="B"), race(FULL), rule="mix")
    assert [b["combo"] for b in got] == ["1-3-5", "1-3-7", "3-5-7"]


def test_no_trio_falls_back_to_wide():
    assert bets.build(pred({"◎": 3, "〇": 7}, confidence="A"), race(FULL), rule="mix") == (wide(3, 7), "")


def test_no_odds_still_builds_trio():  # 前日夜
    p = pred(MARKS, kind="評価点のみ", confidence="B")
    assert bets.build(p, race({n: None for n in FULL}), rule="mix") == (TRIO, "")


def test_old_type_still_has_hoshi():
    assert (2, 3, 5) in bets.formation(pred(MARKS), set())


def test_apply_from_old_rule_then_confidence_moves(monkeypatch, tmp_path):
    pf = _setup(monkeypatch, tmp_path, pred(MARKS, confidence="A", bets=wide(3, 7), bet_note=""), FULL)
    assert bets.apply(D, write=True) == ["r1"]
    assert json.loads(pf.read_text(encoding="utf-8"))["bets"] == TRIO
    assert _last_update(pf) == "買い目の決まりを12月26日から変えたため、3連複に組み直した"
    for conf, want in (("C", "買い目を3連複からワイドに替えた"), ("B", "買い目をワイドから3連複に替えた")):
        q = json.loads(pf.read_text(encoding="utf-8"))
        q["confidence"] = conf
        pf.write_text(json.dumps(q, ensure_ascii=False), encoding="utf-8")
        bets.apply(D, write=True)
        assert _last_update(pf) == "オッズの変化で自信度が変わったため、" + want
    n = len(json.loads(pf.read_text(encoding="utf-8"))["updates"])
    assert bets.apply(D, write=True) == []
    assert len(json.loads(pf.read_text(encoding="utf-8"))["updates"]) == n


def test_apply_agree_again_says_trio(monkeypatch, tmp_path):
    pf = _setup(monkeypatch, tmp_path, pred(MARKS, confidence="A", bets=[], bet_note=bets.SPLIT_NOTE), FULL)
    bets.apply(D, write=True)
    assert _last_update(pf) == "オッズの変化でAIと人気の見立てがそろったため、3連複を入れた"
