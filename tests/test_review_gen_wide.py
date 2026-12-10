"""レース回顧の材料：12/12から買い目がワイドなので、ワイドの払戻もAIに渡す（渡さないと的中の金額を書けない）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scraper"))

import review_gen  # noqa: E402


def test_prompt_includes_wide_payout():
    pred = {"marks": {"◎": 3, "〇": 7}, "confidence": "B", "summary": "s", "pace": "p",
            "bets": [{"type": "ワイド", "combo": "3-7"}]}
    race = {"venue": "大井", "race_no": 1, "race_name": "C3", "surface": "ダ", "distance": 1200, "field": 12, "horses": []}
    res = {"payouts": {"単勝": [{"combo": "3", "yen": 250}], "ワイド": [{"combo": "3-7", "yen": 430}]},
           "rows": [{"finish": "1", "number": 3}, {"finish": "2", "number": 7}]}
    sc = {"stake": 100, "return": 430, "hit_count": 1}
    text = review_gen.prompt_for(pred, race, res, sc)
    assert "ワイド 3-7 430円" in text
