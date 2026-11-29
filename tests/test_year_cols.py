"""年間G1結果一覧（scraper/year_cols.py）の配当の書き方。同着で払戻が複数あるときは全部載せる。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scraper"))

import year_cols as Y  # noqa: E402


def test_single_payout_is_plain_yen():
    assert Y.pay_txt({"pay": {"3連単": [["4-11-14", 84350, 509]]}}, "3連単") == "84,350円"


def test_dead_heat_lists_every_combination():
    r = {"pay": {"3連単": [["4-11-14", 84350, 509], ["4-14-11", 65720, 409]]}}
    assert Y.pay_txt(r, "3連単") == "4→11→14：84,350円／4→14→11：65,720円"


def test_missing_payout():
    assert Y.pay_txt({"pay": {}}, "3連単") == "―"
