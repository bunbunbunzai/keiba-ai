"""site/tokui.py（AIの得意・不得意）のテスト。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "site"), str(ROOT / "scraper")]

import tokui as T  # noqa: E402


def p(**kw):
    q = {"race_id": "x01", "venue": "佐賀", "race_no": 1, "confidence": "B", "marks": {"◎": 1, "〇": 2, "△": [3]},
         "blend": {"odds": {"1": 3.0, "2": 2.0, "3": 9.0, "4": 20.0}},
         "_race": {"venue": "佐賀", "race_no": 1, "surface": "ダ", "distance": 1400, "track": "稍重", "horses": [{"number": n} for n in (1, 2, 3, 4)]},
         "_result": {"rows": [{"number": 1, "finish": "2"}, {"number": 2, "finish": "3"}, {"number": 3, "finish": "4"}, {"number": 4, "finish": "1"}],
                     "payouts": {"単勝": [{"combo": "4", "yen": 2000}], "複勝": [{"combo": "4", "yen": 500}, {"combo": "1", "yen": 130}, {"combo": "2", "yen": 110}]}}}
    q.update(kw)
    return q


def test_row_reads_result_and_conditions():
    r = T.make_row("20261201", p())
    assert (r["win"], r["top3"], r["tan"], r["fuku"], r["unmarked"]) == (False, True, 0, 130, True)
    assert (r["venue"], r["jra"], r["kind"], r["dist"], r["field"], r["pop"], r["track"], r["conf"]) == ("佐賀", False, "地方のダート", 1400, 4, 2, "稍重", "B")


def test_skipped_scratched_and_unfinished_races_are_not_counted():
    assert T.make_row("20261201", p(confidence="見送り")) is None
    assert T.make_row("20261201", p(_result={})) is None
    q = p()
    q["_result"] = {**q["_result"], "rows": [{"number": 1, "finish": "取消"}, {"number": 4, "finish": "1"}, {"number": 2, "finish": "2"}, {"number": 3, "finish": "3"}]}
    assert T.make_row("20261201", q) is None


def test_horse_that_stopped_is_counted_as_out_of_the_money():
    """地方の結果は、中止・失格の馬の着順が「-」で、着差の欄に「中止」と入る。外れとして数える（除くと成績が良く見えてしまう）。"""
    rows = [{"number": 1, "finish": "-", "margin": "中止"}, {"number": 4, "finish": "1"}, {"number": 2, "finish": "2"}, {"number": 3, "finish": "3"}]
    pay = {"単勝": [{"combo": "4", "yen": 200}]}
    r = T.make_row("20261201", p(_result={"rows": rows, "payouts": pay}))
    assert r["top3"] is False and r["field"] == 4
    rows[0]["margin"] = "除外"
    assert T.make_row("20261201", p(_result={"rows": rows, "payouts": pay})) is None


def test_race_without_bets_is_counted():
    assert T.make_row("20261201", p(bets=[])) is not None


def test_steeplechase_and_banei_kinds():
    r = p(race_id="jra_1", venue="中山")
    r["_race"] = {**r["_race"], "venue": "中山", "surface": "芝", "title_text": "障害3歳以上未勝利"}
    assert T.make_row("20261201", r)["kind"] == "中央の障害"
    b = p(venue="帯広")
    b["_race"] = {**b["_race"], "venue": "帯広ば", "distance": 200, "track": "2.1%"}
    x = T.make_row("20261201", b)
    assert (x["venue"], x["kind"], x["dist"], x["track"]) == ("帯広（ばんえい）", "ばんえい", None, "")


def test_missing_track_is_filled_from_later_race_cards():
    q = p()
    q["_race"] = {**q["_race"], "track": ""}
    later = {"_race": {"horses": [{"past": [{"date": "2026-12-01", "venue": "佐賀", "race_id": "202612010000000001", "track": "不"}]}]}}
    idx = T.track_index([later])
    assert T.make_row("20261201", q, idx)["track"] == "不良"


def rows(n, top3, **kw):
    base = {"win": False, "tan": 0, "fuku": 80, "unmarked": False, "venue": "佐賀", "jra": False, "kind": "地方のダート", "dist": 1400, "field": 10, "pop": 1, "track": "良", "conf": "B", "d": "20261201"}
    return [{**base, "top3": i < top3, **kw} for i in range(n)]


def test_summary_uses_only_conditions_with_100_races():
    rs = rows(200, 140) + rows(100, 90, venue="金沢") + rows(99, 99, venue="川崎") + rows(120, 50, venue="中山", jra=True, kind="中央の芝")
    good, bad = T.highlights(rs)
    assert good[0].startswith("金沢：3着以内90.0%（100レース）") and not any("川崎" in x for x in good + bad)
    assert any(x.startswith("中央の芝：") for x in bad)


def test_small_groups_are_marked_as_reference_and_missing_values_are_left_out():
    html = T.table(rows(99, 50, track="良") + rows(100, 50, track="重") + rows(5, 1, track=""), "track", "馬場", T.TRACKS)
    assert "良（参考）" in html and "<td>重</td>" in html and html.count("<tr>") == 3


def test_sections_state_period_loss_and_notes():
    rs = rows(300, 210)
    html = T.sections(rs)
    assert "300レース" in html and "80.0円" in html and "お金は減っています" in html and "約束するものではありません" in html
    assert T.sections([]) == ""
