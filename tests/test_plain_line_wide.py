"""初めての人向けの一言要約（レースページ）：12/12からの買い目（ワイド）と、AIと人気の見立てが割れて買わなかったレース。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scraper"))

import build  # noqa: E402
import bets  # noqa: E402


def _p(**kw):
    p = {"race_id": "r1", "confidence": "B", "marks": {"◎": 3, "〇": 7}, "bets": [], "_race": {"horses": []}}
    p.update(kw)
    return p


def test_plain_line_wide_bet():
    s = build.plain_line(_p(bets=[{"type": "ワイド", "combo": "3-7"}]))
    assert "買い目はワイドで1点（各100円）" in s


def test_plain_line_split_says_why():
    s = build.plain_line(_p(bets=[], bet_note=bets.SPLIT_NOTE))
    assert "買い目は出していない（AIと人気の見立てが割れたため）" in s
    assert "買い目なし（各100円）" not in s
