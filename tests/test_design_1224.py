"""2026-12-24 のデザインの作り直しの回帰テスト（注目レース・一覧の結果の欄・評価点の棒・レースの切り替え）。

実行: python -m pytest tests/test_design_1224.py -q
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT / "scraper"))

import build  # noqa: E402
import design  # noqa: E402

DAY = "20261213"


def pred(conf="C", bets=True, score=None, name="C3", no=1):
    return {"race_id": f"20261213312911{no:04d}", "confidence": conf, "bets": [{"type": "ワイド", "combo": "2-3"}] if bets else [],
            "marks": {"◎": 3, "〇": 2}, "horses": [], "_score": score, "_result": None,
            "_race": {"venue": "高知", "race_no": no, "post_time": "16:35", "race_name": name, "surface": "ダ", "distance": 1300, "field": 3,
                      "horses": [{"number": n, "name": f"馬{n}", "odds": 4.8, "popularity": n} for n in (1, 2, 3)]}}


def test_race_without_bets_is_not_left_waiting(monkeypatch):
    """印だけで買っていないレースは、結果が出たら「買い目なし」と◎の着順を出す（ずっと「結果待ち」に見えていた）。"""
    monkeypatch.setattr(build, "TODAY", "20261214")
    done = {"stake": 0, "return": 0, "voided": False, "honmei_finish": "1", "top3": [3, 2, 1]}
    html = build.race_item(DAY, pred(bets=False, score=done))
    assert "<span class='res void'>買い目なし <small>◎は1着</small></span>" in html
    assert "class='res nobet'" in build.race_item(DAY, pred(bets=False)), "結果が出るまでは、結果の印（void）を付けない"
    assert "class='res" not in build.race_item(DAY, pred()), "買い目のある発走前のレースには何も出さない（画面側が結果待ちを足す）"


def test_filters_count_races_by_venue():
    html = build.filters([pred(no=1), pred(no=2)])
    assert "すべて<small>2</small>" in html and "高知<small>2</small>" in html and "data-kind='conf'" in html


def test_score_bar():
    assert "width:100%" in build.score_bar(45) and "<b>18</b>" in build.score_bar(18) and "width:40%" in build.score_bar(18)
    assert build.score_bar(None) == "-"


def test_race_tabs():
    html = design.race_tabs([(1, "/a/01r/"), (2, "/a/02r/")], 2)
    assert "<a href='/a/02r/' class='on' aria-current='page'>2R</a>" in html and html.count("aria-current") == 1
    assert design.race_tabs([(1, "/a/01r/")], 1) == ""


def test_slides_and_chart_edges():
    assert design.feature_slides([]) == "" and design.daily_chart([("12/1", 50.0)]) == ""
    one = {"label": "注目レース", "name": "<有馬>", "meta": "m", "href": "/x/", "cta": "見る"}
    html = design.feature_slides([one])
    assert "&lt;有馬&gt;" in html and "fs-ctl" not in html, "1枚だけなら、めくるボタンは出さない"
    assert "100%" in design.daily_chart([("12/1", 50.0), ("12/2", 300.0)])


def test_feature_races_pinned_first(monkeypatch):
    monkeypatch.setattr(build, "TODAY", "20261224")
    monkeypatch.setattr(build, "webp_variants", lambda *a, **k: [])
    by = {d: build.predictions(d) for d in ("20261224", "20261227")}
    out = build.feature_races(by)
    assert out[0]["slide"]["name"] == "有馬記念" and out[0]["pinned"] and out[0]["slide"]["sub_href"] == "/column/arima2026-guide/"
    assert all(x["slide"]["href"] for x in out)
