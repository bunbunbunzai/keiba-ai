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


def test_result_keeps_rider_trainer_and_race_header():
    # 重賞の成績（data/graded_hist）を JRA の代わりにここから埋めるのに使う（2026-12-13）
    res = y.parse_result(page("result_2606050311"))
    w = res["rows"][0]
    assert (w["sex_age"], w["jockey"], w["weight"], w["trainer"]) == ("牝3", "T.マーカンド", 55.0, "宮田 敬介")
    assert (res["race_name"], res["venue"], res["surface"], res["distance"]) == ("常総ステークス", "中山", "芝", 1800)
    assert (res["weather"], res["track"], res["grade"]) == ("晴", "良", None)


def test_scratched_horses_get_no_corner_positions():
    # スポーツナビの通過順は、取消・除外の馬の馬番も最後尾に並べる。走っていない馬に通過順を付けない
    cs = [{1: 7, 3: 1}, {1: 7, 3: 2}]
    assert y.corners_of("除外", 1, cs) == "" and y.corners_of("取消", 1, cs) == ""
    assert y.corners_of("中止", 1, cs) == "7-7" and y.corners_of("1", 3, cs) == "1-2"


def test_results_saved_before_the_rider_columns_are_fetched_again():
    # 12/13 の朝までに保存した結果には騎手・調教師が無い。重賞の成績を埋められないので、次の取得で取り直す
    assert y.lacks_riders([{"finish": "1", "number": 9}])
    assert not y.lacks_riders([{"finish": "1", "number": 9, "jockey": "T.マーカンド", "trainer": "宮田 敬介"}])
    assert not y.lacks_riders([])


def test_quick_result_has_no_popularity():
    """確定直後の速報（上位5頭だけ・通過順なし）では、5頭の中の順番を人気として付けない（2026-12-24）。"""
    from bs4 import BeautifulSoup
    s = BeautifulSoup(page("result_2606050311"), "html.parser")
    for t in s.find_all("table"):
        head = t.find("tr").get_text(" ", strip=True)
        if head.startswith("コーナー"):
            t.decompose()
        elif head.startswith("着順") and "馬番" in head:
            for tr in t.find_all("tr")[6:]:
                tr.decompose()
    rows = y.parse_result(str(s))["rows"]
    assert len(rows) == 5 and all(r["odds"] and r["popularity"] is None for r in rows)


# --- 途中のレースが一時的に開けないとき（監査 H2） ---
def _cards_with_failures(monkeypatch, tmp_path, fail: set[int], gone_from: int = 99):
    """12R ぶん同じ出馬表を返す。fail のレース番号は一時的な失敗、gone_from 以降はページが無い（どちらも例外）。"""
    import common

    monkeypatch.setattr(y, "DATA_DIR", tmp_path)
    monkeypatch.setattr(common, "DATA_DIR", tmp_path)
    monkeypatch.setattr(y, "meetings", lambda sess, t: ["26090504"])
    monkeypatch.setattr(y, "session", lambda: None)
    card = page("denma_2609050411")
    asked = []

    def fake(sess, path):
        rno = int(path.split("?")[0][-2:])
        if "?" not in path:  # 近走のページ（?detail=1）は数えない
            asked.append(rno)
        if rno in fail or rno >= gone_from:
            raise RuntimeError("503 Server Error")
        return card

    monkeypatch.setattr(y, "get", fake)
    return y.cards("20261213", past=0), asked


def test_one_transient_failure_does_not_drop_the_rest_of_the_meeting(monkeypatch, tmp_path):
    (written, published, empty), _ = _cards_with_failures(monkeypatch, tmp_path, {5})
    assert (written, published, empty) == (11, 1, [])
    assert y.LAST["failed"] == ["2609050405"]


def test_first_race_failure_does_not_hide_a_published_meeting(monkeypatch, tmp_path):
    (written, published, _), _ = _cards_with_failures(monkeypatch, tmp_path, {1})
    assert (written, published) == (11, 1)
    assert y.LAST["failed"] == ["2609050401"]


def test_meeting_whose_first_two_pages_are_missing_is_unpublished_not_failed(monkeypatch, tmp_path):
    (written, published, empty), asked = _cards_with_failures(monkeypatch, tmp_path, set(), gone_from=1)
    assert (written, published, empty) == (0, 0, [])
    assert y.LAST["failed"] == [] and asked == [1, 2]


def test_gives_up_a_meeting_after_three_failures_in_a_row(monkeypatch, tmp_path):
    (written, published, _), asked = _cards_with_failures(monkeypatch, tmp_path, set(), gone_from=5)
    assert (written, published) == (4, 1)
    assert asked == [1, 2, 3, 4, 5, 6, 7]
    assert y.LAST["failed"] == [f"26090504{r:02d}" for r in range(5, 13)]


# --- 発走前のレースの結果ページは取りに行かない（監査 M2） ---
def _result_pages_asked(monkeypatch, tmp_path, date, post_time):
    monkeypatch.setattr(y, "DATA_DIR", tmp_path)
    d = tmp_path / "races" / date
    d.mkdir(parents=True)
    for rno in (1, 2):
        (d / f"jra_{date}_阪神_{rno:02d}.json").write_text(
            __import__("json").dumps({"yahoo_id": f"26090504{rno:02d}", "post_time": post_time}), encoding="utf-8")
    asked = []
    monkeypatch.setattr(y, "session", lambda: None)
    monkeypatch.setattr(y, "try_get", lambda sess, path: asked.append(path) or page("denma_unpublished_2609050611"))
    assert y.results(date) == 0
    return asked


def test_result_pages_are_not_fetched_before_the_start(monkeypatch, tmp_path):
    assert _result_pages_asked(monkeypatch, tmp_path, "20991231", "15:40") == []
    assert y.LAST["result_failed"] == []


def test_result_pages_are_fetched_after_the_start(monkeypatch, tmp_path):
    assert len(_result_pages_asked(monkeypatch, tmp_path, "20200101", "15:40")) == 2


def test_result_pages_are_fetched_when_the_start_time_is_unknown(monkeypatch, tmp_path):
    assert len(_result_pages_asked(monkeypatch, tmp_path, "20991231", None)) == 2


def test_regist_page():
    """特別登録のページ（2027-01-01 に取った中山金杯の実物）。"""
    r = y.parse_regist(page("regist_2706010111"))
    assert (r["date"], r["venue"], r["race_no"], r["grade"]) == ("2027-01-04", "中山", 11, "G3")
    assert "中山金杯" in r["race_name"]
    assert r["horses"][0] == {"name": "アマイ", "sex_age": "牝7", "weight": 53.0, "trainer": "伊藤 大士", "base": "美浦", "sire": "ダノンバラード"}
    assert all(h["name"] and h["sex_age"] and h["weight"] and h["trainer"] and h["sire"] for h in r["horses"])


def test_graded_regist_uses_schedule_name(monkeypatch):
    monkeypatch.setattr(y, "session", lambda: None)
    monkeypatch.setattr(y, "meetings", lambda sess, d: ["27060101"] if d == "20270104" else [])
    monkeypatch.setattr(y, "try_get", lambda sess, p: page("regist_2706010111") if p == "/race/regist/2706010111" else None)
    out = y.graded_regist("20270101", 3)
    assert [(r["race"], r["date"], r["venue"], r["venue_code"]) for r in out] == [("中山金杯", "20270104", "中山", "06")]
