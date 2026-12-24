"""JRAの重賞一覧（成績）を読めない間、終わった重賞の成績を自分の取得済みの結果から埋める（scraper/graded_own.py。2026-12-13）。

JRAは12/9ごろから自動の取得を断っていて、12/12の中日新聞杯が「今年の重賞の一覧」に入らないままだった。
結果そのものは毎日の回がスポーツナビから取って data/results に置いているので、それを重賞の成績の形に直して使う。
JRAの成績を読めるようになったら、公式のものに置き換える（src: "yahoo" が目印）。

実行: python -m pytest tests/test_graded_own.py -q
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import graded_own as G  # noqa: E402

PREV = [{"date": "20251213", "abbr": "中日新聞杯", "title": "第61回 中日新聞杯 3歳以上 オープン", "name": "中日新聞杯", "slug": "chunichi-shimbun-hai"}]


def sched(**kw):
    return {"date": "20261212", "abbr": "中日新聞杯", "grade": "G3", "venue": "中京", "surface": "芝", "distance": 2000,
            "url": None, "name": "中日新聞杯", "slug": "chunichi-shimbun-hai", **kw}


def row(fin, num, **kw):
    return {"finish": fin, "frame": (num + 1) // 2, "number": num, "name": f"馬{num}", "time": "1:58.1", "margin": "", "last3f": 35.0,
            "odds": 4.2, "corners": "7-8-4-3", "popularity": num, "sex_age": "牡4", "jockey": "戸崎 圭太", "weight": 57.0,
            "trainer": "田中 博康", **kw}


def result(tmp, name="jra_07_11.json", **kw):
    d = tmp / "results" / "20261212"
    d.mkdir(parents=True, exist_ok=True)
    j = {"rows": [row("1", 12), row("2", 10, sex_age="セ6"), row("取消", 3, time=None, last3f=None, popularity=None, corners="")],
         "payouts": {"単勝": [{"combo": "12", "yen": 420, "pop": 2}], "3連複": [{"combo": "1-10-12", "yen": 234860, "pop": 356}]},
         "fetched_from": "yahoo", "url": "https://sports.yahoo.co.jp/keiba/race/result/2607040311",
         "race_name": "中日新聞杯", "grade": "G3", "venue": "中京", "surface": "芝", "distance": 2000, "weather": "曇", "track": "稍重", **kw}
    (d / name).write_text(json.dumps(j, ensure_ascii=False), encoding="utf-8")


def test_fills_a_finished_graded_race_in_the_official_shape(tmp_path):
    result(tmp_path)
    rs = [sched()]
    assert G.fill(rs, PREV, "20261213", tmp_path) == 1
    r = rs[0]
    assert (r["src"], r["title"], r["name"], r["slug"]) == ("yahoo", "第62回 中日新聞杯", "中日新聞杯", "chunichi-shimbun-hai")
    assert (r["track"], r["weather"], r["url"]) == ("稍重", "曇", None)
    assert r["rows"][0] == {"fin": 1, "frame": 6, "num": 12, "name": "馬12", "sex": "牡", "age": 4, "kg": "57.0", "jockey": "戸崎圭太",
                            "time": "1:58.1", "margin": "", "corners": "7-8-4-3", "last3f": "35.0", "pop": 12, "trainer": "田中博康"}
    assert (r["rows"][1]["sex"], r["rows"][1]["age"]) == ("せん", 6)
    assert (r["rows"][2]["fin"], r["rows"][2]["time"], r["rows"][2]["last3f"], r["rows"][2]["pop"]) == ("取消", "", "", None)
    assert r["pay"] == {"単勝": [["12", 420, 2]], "3連複": [["1-10-12", 234860, 356]]}


def test_leaves_races_it_cannot_be_sure_about(tmp_path):
    result(tmp_path)
    future, official = sched(date="20261220"), sched(rows=[{"fin": 1}], pay={"単勝": []})
    other_course = sched(distance=1600)
    assert G.fill([future, official, other_course], PREV, "20261213", tmp_path) == 0
    assert "rows" not in future and official["rows"] == [{"fin": 1}] and "rows" not in other_course


def test_needs_the_rider_columns(tmp_path):
    # 12/13 より前に保存した結果には騎手・調教師が無い。欠けた形では埋めない（取り直してから埋める）
    result(tmp_path, rows=[{k: v for k, v in row("1", 12).items() if k not in ("jockey", "trainer", "sex_age", "weight")}])
    rs = [sched()]
    assert G.fill(rs, PREV, "20261213", tmp_path) == 0 and "rows" not in rs[0]


def test_two_graded_races_on_one_course_are_told_apart_by_grade(tmp_path):
    result(tmp_path, "jra_07_10.json", race_name="別の重賞", grade="G2")
    result(tmp_path)
    rs = [sched()]
    assert G.fill(rs, PREV, "20261213", tmp_path) == 1 and rs[0]["rows"][0]["name"] == "馬12"


def test_first_running_uses_the_race_name(tmp_path):
    result(tmp_path)
    rs = [sched()]
    G.fill(rs, [], "20261213", tmp_path, slug_for=lambda title, abbr, venue: (title, "s-" + abbr))
    assert (rs[0]["title"], rs[0]["name"], rs[0]["slug"]) == ("中日新聞杯", "中日新聞杯", "s-中日新聞杯")


def test_official_result_replaces_ours():
    assert G.keep_old({"rows": [1], "pay": {"a": 1}}, "http://x") and G.keep_old({"rows": [1], "pay": {"a": 1}, "src": "yahoo"}, None)
    assert not G.keep_old({"rows": [1], "pay": {"a": 1}, "src": "yahoo"}, "http://x") and not G.keep_old({"rows": []}, None) and not G.keep_old(None, None)


def test_year_lists_say_which_results_are_not_from_jra(monkeypatch):
    sys.path.insert(0, str(ROOT / "site"))
    import year_cols as Y
    monkeypatch.setattr(Y, "load", lambda y: [{"abbr": "中日新聞杯", "src": "yahoo", "rows": [{"fin": 1}]}, {"abbr": "有馬記念", "rows": [{"fin": 1}]}])
    s = Y.SRC.format(y=2026)
    assert s.startswith("- JRA公式「2026年 重賞競走一覧」") and "中日新聞杯" in s and "スポーツナビ" in s and "有馬記念" not in s
    monkeypatch.setattr(Y, "load", lambda y: [{"abbr": "有馬記念", "rows": [{"fin": 1}]}])
    assert "スポーツナビ" not in Y.SRC.format(y=2026)


def test_top5_result_is_replaced_when_the_full_result_arrives(tmp_path):
    """確定の直後は上位の馬だけの結果で埋まる。全頭の結果がそろったら入れ直し、同じ中身なら何もしない（2026-12-24）。"""
    full = [row(str(i), i) for i in range(1, 17)]
    quick = [{**x, "corners": ""} for x in full[:5]]
    result(tmp_path, rows=quick)
    rs = [sched()]
    assert G.fill(rs, PREV, "20261212", tmp_path) == 0 and not rs[0].get("rows")
    rs = [sched(src="yahoo", rows=[{"fin": i} for i in range(1, 6)], pay={"単勝": []})]  # 直す前に5頭で埋めていた分
    result(tmp_path, rows=full)
    assert G.fill(rs, PREV, "20261213", tmp_path) == 1 and len(rs[0]["rows"]) == 16
    assert G.fill(rs, PREV, "20261214", tmp_path) == 0
