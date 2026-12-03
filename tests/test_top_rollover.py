"""トップの「今日の予想」を、日付が変わったら作り直しを待たずに切り替える仕組み（site/build.py）の検査（2026-12-03）。

0時を過ぎても、サイトの作り直し（GitHubの時刻指定は2〜6時になる）までトップが前の日を「今日」と出していた。
翌日の予想は前の晩に公開済みなので、その一覧を <template> でトップに入れておき、開いた端末の日付が翌日なら差し替える。
ブラウザでの動きは tests/site_smoke_js.py（check_rollover）で確かめる。

実行: python -m pytest tests/test_top_rollover.py -q
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT / "scraper"))

import build  # noqa: E402

JST = timezone(timedelta(hours=9))


def test_now_jst_uses_keiba_now(monkeypatch):
    monkeypatch.setenv("KEIBA_NOW", "2026-12-02T23:30:00+09:00")
    assert build.now_jst() == datetime(2026, 12, 2, 23, 30, tzinfo=JST)
    assert build.now_jst().strftime("%Y%m%d") == "20261202"


def test_now_jst_defaults_to_the_clock(monkeypatch):
    monkeypatch.delenv("KEIBA_NOW", raising=False)
    assert abs((build.now_jst() - datetime.now(JST)).total_seconds()) < 60
    monkeypatch.setenv("KEIBA_NOW", "")
    assert abs((build.now_jst() - datetime.now(JST)).total_seconds()) < 60


def test_now_jst_without_offset_is_read_as_japan_time(monkeypatch):
    monkeypatch.setenv("KEIBA_NOW", "2026-12-02T23:30:00")
    assert build.now_jst() == datetime(2026, 12, 2, 23, 30, tzinfo=JST)


def test_as_today_restores():
    before = build.TODAY
    with build.as_today("20261203"):
        assert build.TODAY == "20261203"
    assert build.TODAY == before
    with pytest.raises(RuntimeError):
        with build.as_today("20261203"):
            raise RuntimeError("x")
    assert build.TODAY == before


def test_rollover_template_shape():
    t = build.rollover_template("20261203", 34, "<ul class='races'><li>x</li></ul>")
    # 日付の書き方は、トップの見出しの小さい字（fmt_date）と同じ
    assert t.startswith("<template id='today-next' data-date='20261203' data-label='2026年12月3日' data-n='34'>")
    assert "<section class='today' id='today' data-date='20261203'><ul class='races'><li>x</li></ul></section>" in t
    assert t.endswith("</template>")


def test_roll_js_is_first_in_the_page_script():
    # 一覧を差し替えてから、発走済みの印・「次の発走へ」などの初期化が走るように、スクリプトの先頭に置く
    assert build.JS.startswith(build.ROLL_JS)
    assert "today-next" in build.ROLL_JS and "replaceWith" in build.ROLL_JS


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
