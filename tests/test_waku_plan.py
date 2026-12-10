"""「出走馬・枠順はいつ出るか」「AI予想はいつ出すか」の案内（site/weekly.py）の検査。

JRAの発表の型（https://www.jra.go.jp/faq/pop02/2_2.html。2026-12-03に確認）に合わせる：
- 桜花賞・皐月賞・天皇賞（春）・オークス・日本ダービー・宝塚記念・菊花賞・天皇賞（秋）・ジャパンカップ・チャンピオンズカップは、木曜の14時すぎに馬番つき
- ほかのG1（前日発売あり）は木曜の14時すぎに馬番なし → 金曜の9時すぎ
- 有馬記念は木曜の公開抽選（2026年は18時30分ごろ）。2026年のホープフルSは木曜の14時すぎに馬番つき
案内に無いレースは言い切らない。

実行: python -m pytest tests/test_waku_plan.py -q
"""
import contextlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
sys.path.insert(0, str(ROOT / "site"))

import weekly as W  # noqa: E402

SCHED = {
    "champions-cup": [{"date": "20261206", "grade": "G1"}],
    "japan-cup": [{"date": "20271128", "grade": "G1"}],
    "hanshin-juvenile-fillies": [{"date": "20261213", "grade": "G1"}],
    "arima-kinen": [{"date": "20261227", "grade": "G1"}, {"date": "20271226", "grade": "G1"}],
    "hopeful-stakes": [{"date": "20261226", "grade": "G1"}, {"date": "20271228", "grade": "G1"}],
    "nakayama-daishogai": [{"date": "20261226", "grade": "J・G1"}],
    "naruo-kinen": [{"date": "20261205", "grade": "G3"}],
}


@contextlib.contextmanager
def at(today):
    saved = W.TODAY, W.SCHED_BY_SLUG
    W.TODAY, W.SCHED_BY_SLUG = today, SCHED
    try:
        yield
    finally:
        W.TODAY, W.SCHED_BY_SLUG = saved


def test_thursday_numbered_g1():
    with at("20261201"):
        assert W._waku_when("champions-cup", "20261206") == "12月3日（木）の14時すぎ"
        assert W._hub_days("champions-cup", "20261206", True) == {
            "出走馬": ("20261203", "14時すぎ"), "枠順": ("20261203", "14時すぎ"), "AI予想": ("20261203", "夕方から")}
        assert W.publish_when("20261206", "champions-cup") == "12月3日（木）の夕方〜12月5日（土）の夜に公開予定"
        assert W._waku_when("japan-cup", "20271128") == "11月25日（木）の14時すぎ"


def test_thursday_itself_still_says_evening():
    with at("20261203"):
        assert W.publish_when("20261206", "champions-cup") == "12月3日（木）の夕方〜12月5日（土）の夜に公開予定"
        assert W._hub_days("champions-cup", "20261206", True)["AI予想"] == ("20261203", "夕方から")


def test_friday_morning_g1_is_unchanged():
    with at("20261207"):
        assert W._waku_when("hanshin-juvenile-fillies", "20261213") == "12月11日（金）の朝"
        assert W._hub_days("hanshin-juvenile-fillies", "20261213", True) == {
            "出走馬": ("20261210", "午後"), "枠順": ("20261211", "朝"), "AI予想": ("20261211", "昼から")}
        assert W.publish_when("20261213", "hanshin-juvenile-fillies") == "12月11日（金）の昼〜12月12日（土）の夜に公開予定"


def test_arima_2026_draw_time_and_other_years():
    with at("20261220"):
        assert W._waku_when("arima-kinen", "20261227") == "12月24日（木）の18時30分ごろの公開抽選"  # JRAの書き方のまま（開始か終了かは書かれていない）
        assert W._hub_days("arima-kinen", "20261227", True) == {
            "出走馬": ("20261224", "午後"), "枠順": ("20261224", "夜の抽選"), "AI予想": ("20261224", "夜から")}  # 箱の中は短く（スマホで折り返さない）
        assert W.publish_when("20261227", "arima-kinen") == "12月24日（木）の夜〜12月26日（土）の夜に公開予定"
        # 抽選の時刻はJRAが年ごとに案内する。案内が無い年は時刻を書かない
        assert W._waku_when("arima-kinen", "20271226") == "12月23日（木）の公開抽選"
        assert W._hub_days("arima-kinen", "20271226", True)["枠順"] == ("20271223", "抽選")


def test_hopeful_2026_only():
    with at("20261220"):
        assert W._waku_when("hopeful-stakes", "20261226") == "12月24日（木）の14時すぎ"
        assert W.publish_when("20261226", "hopeful-stakes") == "12月24日（木）の夕方〜12月25日（金）の夜に公開予定"


def test_weekday_race_says_nothing():
    with at("20271220"):  # ホープフルS 2027 は 12/28（火）。案内に無い日どりは言い切らない
        assert W._waku_when("hopeful-stakes", "20271228") == ""
        assert W._hub_days("hopeful-stakes", "20271228", True) == {}


def test_other_weekend_graded():
    with at("20261201"):  # G3（土）：出走馬は木曜の夕方、枠順の日は書かない
        assert W._hub_days("naruo-kinen", "20261205", False) == {"出走馬": ("20261203", "夕方"), "AI予想": ("20261204", "昼から")}
        assert W._waku_when("naruo-kinen", "20261205") == ""
        assert W.publish_when("20261205", "naruo-kinen") == "12月4日（金）の昼〜夜に公開予定"


def test_jump_g1_keeps_friday_morning():
    with at("20261220"):
        days = W._hub_days("nakayama-daishogai", "20261226", True)
        assert days["出走馬"] == ("20261224", "夕方") and days["枠順"] == ("20261225", "朝")


def test_thursday_passed_falls_back_to_today():
    with at("20261204"):  # 金曜になっても予想がまだ
        assert W.publish_when("20261206", "champions-cup") == "12月4日（金）の昼〜12月5日（土）の夜に公開予定"
        assert W._hub_days("champions-cup", "20261206", True)["AI予想"] == ("20261204", "昼から")
    with at("20261205"):
        assert W.publish_when("20261206", "champions-cup") == "12月5日（土）の昼〜夜に公開予定"


def test_race_day_without_prediction_says_today():
    # レースの日になっても予想がまだのとき（前の晩の回が失敗したなど）：冒頭の箱は「今日の昼から」なのに、
    # 文は前の日の「昼〜夜に公開予定」のままだった（12/24〜29の日付で組み立てて見つけた。2026-12-11）
    with at("20261227"):
        assert W._hub_days("arima-kinen", "20261227", True)["AI予想"] == ("20261227", "昼から")
        assert W.publish_when("20261227", "arima-kinen") == "12月27日（日）の昼に公開予定"
    with at("20261226"):
        assert W.publish_when("20261226", "hopeful-stakes") == "12月26日（土）の昼に公開予定"
    with at("20261226"):  # 前の日（日曜のレース）はこれまでどおり
        assert W.publish_when("20261227", "arima-kinen") == "12月26日（土）の昼〜夜に公開予定"


def test_without_slug_is_as_before():
    with at("20261201"):
        assert W.publish_when("20261206") == "12月4日（金）の昼〜12月5日（土）の夜に公開予定"
        assert W.publish_when("20261205") == "12月4日（金）の昼〜夜に公開予定"
    with at("20261205"):
        assert W.publish_when("20261206") == "12月5日（土）の昼〜夜に公開予定"


def test_particles():
    with at("20261201"):
        assert W._waku_by("champions-cup", "20261206") == "12月3日（木）の14時すぎに"
        assert W._waku_by("hanshin-juvenile-fillies", "20261213") == "12月11日（金）の朝に"
        assert W._waku_by("arima-kinen", "20261227") == "12月24日（木）の18時30分ごろの公開抽選で"
        assert W._waku_by("naruo-kinen", "20261205") == "枠順の確定で"


def test_every_listed_race_is_a_known_page_name():
    """発表の型の一覧は、重賞の日程（data/graded_hist）にある名前だけ（書き間違いに気づくため）。"""
    import contextlib as c
    import io

    import graded_cols as G
    with c.redirect_stdout(io.StringIO()):
        K = G.keyed(G.load_all())
    names = set(W.WAKU_THU) | set(W.WAKU_FRI9) | {s for s, _ in W.WAKU_THU_ONCE} | {"arima-kinen"}
    assert names <= set(K), names - set(K)
    assert len(W.WAKU_THU) == 10 and len(W.WAKU_FRI9) == 12
    assert not (W.WAKU_THU & W.WAKU_FRI9)
    for s in names:  # どれも G1
        assert any(r.get("grade") == "G1" for r in K[s].values()), s


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
