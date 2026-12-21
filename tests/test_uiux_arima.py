"""有馬記念の前に直した見やすさ・使いやすさ（2026-12-18。docs/superpowers/specs/2026-12-18-uiux-arima-design.md）。"""
import sys
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site"))
import build  # noqa: E402


@contextmanager
def today(d: str, vs: bool = True):
    old, old_vs = build.TODAY, build.VS_FOOT
    build.TODAY, build.VS_FOOT = d, vs
    try:
        yield
    finally:
        build.TODAY, build.VS_FOOT = old, old_vs


def test_menu_shows_arima_until_race_day_then_vs_comes_back():
    with today("20261218"):
        assert build.nav_slot() == '<a class="feat" href="/column/arima2026-guide/">有馬記念</a>'
    with today("20261227"):
        assert "arima2026-guide" in build.nav_slot()
    with today("20261228"):
        assert build.nav_slot() == '<a href="/vs/">AI vs あなた</a>'
    with today("20261228", vs=False):
        assert build.nav_slot() == ""


def test_pinned_feature_moves_to_the_first_screen_and_is_not_repeated_below():
    with today("20261218"):
        top = build.pinned_top()
        below = build.feature_banner()
    assert "href='/column/arima2026-guide/'" in top and "data-ns-to='pinned'" in top
    assert "arima2026-guide" not in below  # 一覧の下の案内には、同じ特集をもう一度出さない
    assert "asahi-hai-fs2026-guide" in below  # いちばん近いG1の特集は今までどおり
    with today("20261228"):
        assert build.pinned_top() == ""


def test_graded_race_finds_its_guide():
    assert build.guide_of("arima-kinen", "2026") == "arima2026-guide"
    assert build.guide_of("asahi-hai-fs", "2026") == "asahi-hai-fs2026-guide"
    assert build.guide_of("capella-stakes", "2026") == "capella-stakes2026-guide"  # G1以外の重賞（自動の特集まとめ）も
    assert build.guide_of("arima-kinen", "2019") == ""
    assert build.guide_of("no-such-race", "2026") == ""


def test_small_banner_only_where_asked():
    if not (build.ASSETS / "ban-results.jpg").exists():
        return
    assert "class='banner slim'" in build.banner("results", slim=True)
    assert "class='banner'" in build.banner("results")


def _asahi_as(d: str):
    """朝日杯FS（12/20）の予想を、日付だけ置き換えて使う（有馬記念の予想の代わり）。"""
    p = next(x for x in build.predictions("20261220") if "朝日杯" in (x.get("race_name") or x["_race"].get("race_name") or ""))
    return {d: [p]}


def test_pinned_feature_switches_to_the_prediction_once_published():
    """有馬記念のAI予想を公開したら、トップの特集枠の見出しが予想へのリンクになる（「AI予想は24日の夜から」が残らない。2026-12-21）。"""
    by = _asahi_as("20261220")
    saved = list(build.FEATURES_PINNED)
    build.FEATURES_PINNED[:] = [("20261201", "20261220", "/column/arima2026-guide/", "特集：有馬記念2026（12月27日）", build.ARIMA_TEXT,
                                 "asahi-hai-fs")]
    try:
        with today("20261219"):
            top = build.pinned_top(by)
            before = build.pinned_top({})
    finally:
        build.FEATURES_PINNED[:] = saved
    p = by["20261220"][0]
    assert f"href='{build.race_path('20261220', p)}'" in top
    assert ("のAI予想を公開中" if build.before_post("20261220", p) else "の結果とAIの予想") in top, "発走のあとは結果の案内に"
    assert "href='/column/arima2026-guide/'" in top, "特集まとめへのリンクも残す"
    assert "夜から" not in top
    assert "AI予想は12月24日" in before, "予想が無いうちは今までどおり"
