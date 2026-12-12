"""スポーツナビ（Yahoo!）競馬の読み取り（scraper/yahoo_jra.py）。JRAが403のときの代わりの取得元。
fixtures/yahoo/ は 2026-12-13 未明に GitHub Actions から取った実物のページ（gzip）。"""
import gzip
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import yahoo_jra as y  # noqa: E402

FX = ROOT / "tests" / "fixtures" / "yahoo"


def page(name: str) -> str:
    return gzip.decompress((FX / f"{name}.html.gz").read_bytes()).decode("utf-8")


def test_card_header_and_horses():
    r = y.parse_card(page("denma_2609050411"))
    assert (r["race_no"], r["date"], r["venue"], r["post_time"]) == (11, "2026-12-13", "阪神", "15:40")
    assert (r["race_name"], r["grade"], r["surface"], r["distance"]) == ("阪神ジュベナイルフィリーズ", "G1", "芝", 1600)
    assert r["field"] == 18
    h = r["horses"][0]
    assert (h["frame"], h["number"], h["name"], h["sex_age"], h["weight"], h["jockey"]) == (1, 1, "ジーティーマイカ", "牝2", 55.0, "松山 弘平")
    assert h["odds"] and h["popularity"] == 1
    assert r["horses"][1]["profile"] == {"父": "エフフォーリア", "母": "ヒルダ", "母の父": "ダイワメジャー"}


def test_unpublished_card_has_header_but_no_horses():
    r = y.parse_card(page("denma_unpublished_2609050611"))
    assert r["grade"] == "G1" and r["horses"] == []


def test_past_runs():
    runs = y.parse_past(page("denma_detail_2606050311"))
    assert len(runs) == 16
    p = runs[min(runs)][0]
    assert p["date"] == "2026年10月18日" and p["venue"] == "新潟" and p["surface"] == "芝" and p["distance"] == 2200
    assert p["finish"] == "8" and p["field"] == 10 and p["popularity"] == 8
    assert p["corners"] == "3-3-3-4" and p["last3f"] == 35.8 and p["margin"] == "1.3秒"
    assert all(r["margin"] for v in runs.values() for r in v)


def test_result_rows_payouts_corners():
    res = y.parse_result(page("result_2606050311"))
    assert res["payouts"]["単勝"] == [{"combo": "9", "yen": 190, "pop": 1}]
    assert len(res["payouts"]["複勝"]) == 3 and res["payouts"]["3連単"][0]["combo"] == "9-5-8"
    w = res["rows"][0]
    assert (w["finish"], w["number"], w["corners"], w["popularity"]) == ("1", 9, "4-4-4-3", 1)
    assert all(r["corners"] for r in res["rows"])


def test_corner_positions():
    assert y.corner_positions("(*1,14)2,9(5,11)-6") == {1: 1, 14: 1, 2: 3, 9: 4, 5: 5, 11: 5, 6: 7}


def test_meetings_from_top_and_monthly():
    assert y.parse_top(page("top"), "20261213") == {"26060504", "26070404", "26090504"}
    assert y.parse_top(page("top"), "20261212") == {"26060503", "26070403", "26090503"}
    # 先の日はリンクが無く文字だけ
    assert y.parse_monthly(page("monthly_202612"), "20261220") == {"26060506", "26070406", "26090506"}
    assert y.parse_monthly(page("monthly_202612"), "20261222") == set()


def test_unpublished_day_is_not_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(y, "DATA_DIR", tmp_path)
    unpub = page("denma_unpublished_2609050611")

    def fake(sess, path):
        if path == "/":
            return page("top")
        if path.startswith("/schedule/monthly/"):
            return page("monthly_202612")
        if path.startswith("/race/denma/26090506"):
            return unpub
        raise RuntimeError("500")

    monkeypatch.setattr(y, "get", fake)
    assert y.cards("20261220", 5) == (0, 0, [])
    assert y.LAST["scheduled"] == 3
