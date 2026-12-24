"""買い目の決まり（2026-12-12〜25、12-26からは自信度C）：ワイド◎-〇の1点。AIと人気の見立てが割れたレースは買わない。
設計：docs/superpowers/specs/2026-12-11-wide-kaime-design.md"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import bets  # noqa: E402

D = "20991231"  # 切り替えの日より後。発走前のまま（frozen にならない）にするため遠い日付


def race(odds: dict, post="15:00") -> dict:
    """odds：{馬番: 単勝オッズ}。None は取消（オッズ無し）。"""
    return {"post_time": post, "horses": [{"number": n, "odds": o} for n, o in odds.items()]}


FULL = {1: 12.0, 2: 30.0, 3: 2.5, 4: 50.0, 5: 6.0, 6: 80.0, 7: 4.0, 8: 20.0}


def pred(marks=None, ai_marks=None, kind="オッズ込み", blend=True, **kw) -> dict:
    marks = marks or {"◎": 3, "〇": 7, "▲": 5, "△": [1, 8]}
    p = {"race_id": "r1", "confidence": "B", "marks": marks, "bets": []}
    if blend:
        p["blend"] = {"kind": kind, "ai_marks": ai_marks or dict(marks)}
    p.update(kw)
    return p


def wide(a, b):
    return [{"type": "ワイド", "combo": f"{a}-{b}"}]


def test_agree_buys_wide_hon_tai():
    assert bets.build(pred(), race(FULL)) == (wide(3, 7), "")


def test_split_skips_with_note():
    p = pred(ai_marks={"◎": 7, "〇": 3, "▲": 5, "△": [1, 8]})
    assert bets.build(p, race(FULL)) == ([], bets.SPLIT_NOTE)
    assert bets.is_split(p, race(FULL)) is True


def test_ai_hon_scratched_is_not_split():
    od = {**FULL, 7: None}
    p = pred(ai_marks={"◎": 7, "〇": 3, "▲": 5, "△": [1, 8]})
    assert bets.is_split(p, race(od)) is False
    assert bets.build(p, race(od)) == (wide(3, 5), "")


def test_tai_scratched_uses_sanankaku():
    od = {**FULL, 7: None}
    assert bets.wide_partner(pred(), race(od)) == 5
    assert bets.build(pred(), race(od)) == (wide(3, 5), "")


def test_no_partner_no_bet():
    assert bets.build(pred(marks={"◎": 3}), race(FULL)) == ([], "")


def test_no_odds_no_split_check():
    p = pred(ai_marks={"◎": 7, "〇": 3, "▲": 5}, kind="評価点のみ")
    no_odds = race({n: None for n in FULL})
    assert bets.build(p, no_odds) == (wide(3, 7), "")


def test_partial_odds_no_split_check():
    p = pred(ai_marks={"◎": 7, "〇": 3, "▲": 5})
    partial = race({n: (FULL[n] if n in (3, 7) else None) for n in FULL})
    assert bets.is_split(p, partial) is False
    assert bets.build(p, partial) == (wide(3, 7), "")


def test_no_blend_is_not_split():
    assert bets.build(pred(blend=False), race(FULL)) == (wide(3, 7), "")


def test_partner_from_list_mark():
    p = pred(marks={"◎": 3, "〇": [7], "▲": [5]})
    assert bets.build(p, race(FULL)) == (wide(3, 7), "")


def test_long_odds_hon_still_buys():
    od = {**FULL, 3: 15.0}
    assert bets.build(pred(), race(od)) == (wide(3, 7), "")


def test_rule_for_boundary():
    assert bets.WIDE_FROM == "20261212"
    assert bets.rule_for("20261211") == "tanpuku"
    assert bets.rule_for("20261212") == "wide"
    assert bets.MIX_FROM == "20261226"
    assert bets.rule_for("20261225") == "wide"
    assert bets.rule_for("20261226") == "mix"


def test_tanpuku_rule_unchanged():
    assert bets.build(pred(), race(FULL), rule="tanpuku") == ([{"type": "複勝", "combo": "3"}], "")


def _setup(monkeypatch, tmp_path, p: dict, od: dict) -> Path:
    monkeypatch.setattr(bets, "ROOT", tmp_path)
    monkeypatch.setattr(bets, "DATA_DIR", tmp_path / "data")
    pf = tmp_path / "predictions" / D / "r1.json"
    pf.parent.mkdir(parents=True)
    pf.write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    rf = tmp_path / "data" / "races" / D / "r1.json"
    rf.parent.mkdir(parents=True)
    rf.write_text(json.dumps(race(od), ensure_ascii=False), encoding="utf-8")
    return pf


def _last_update(pf: Path) -> str:
    q = json.loads(pf.read_text(encoding="utf-8"))
    return (q.get("updates") or [{}])[-1].get("text", "")


def test_apply_rewrites_old_rule_with_note(monkeypatch, tmp_path):
    pf = _setup(monkeypatch, tmp_path, pred(confidence="C", bets=[{"type": "複勝", "combo": "3"}], bet_note=""), FULL)
    assert bets.apply(D, write=True) == ["r1"]
    assert json.loads(pf.read_text(encoding="utf-8"))["bets"] == wide(3, 7)
    assert _last_update(pf) == "買い目の決まりを12月26日から変えたため、ワイドに組み直した"


def test_apply_split_change_note(monkeypatch, tmp_path):
    p = pred(confidence="C", ai_marks={"◎": 7, "〇": 3, "▲": 5, "△": [1, 8]}, bets=wide(3, 7), bet_note="")
    pf = _setup(monkeypatch, tmp_path, p, FULL)
    bets.apply(D, write=True)
    q = json.loads(pf.read_text(encoding="utf-8"))
    assert q["bets"] == [] and q["bet_note"] == bets.SPLIT_NOTE
    assert _last_update(pf) == "オッズの変化でAIと人気の見立てが割れたため、買い目を外した"


def test_apply_agree_again_note(monkeypatch, tmp_path):
    pf = _setup(monkeypatch, tmp_path, pred(confidence="C", bets=[], bet_note=bets.SPLIT_NOTE), FULL)
    bets.apply(D, write=True)
    assert json.loads(pf.read_text(encoding="utf-8"))["bets"] == wide(3, 7)
    assert _last_update(pf) == "オッズの変化でAIと人気の見立てがそろったため、ワイドを入れた"
