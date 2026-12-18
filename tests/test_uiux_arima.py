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
