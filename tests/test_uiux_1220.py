"""2026-12-20 の直し（読者目線）の回帰テスト：結果の馬名・前後のレースのリンク・払戻の表・成績の日別。

実行: python -m pytest tests/test_uiux_1220.py -q
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT / "scraper"))

import build  # noqa: E402


def pred():
    return {"race_id": "202612203129110011", "marks": {"◎": 3, "〇": 2, "△": [1, 4]},
            "_race": {"horses": [{"number": n, "name": f"馬{n}"} for n in (1, 2, 3, 4)]}}


def test_top_list_names_and_marks():
    html = build.top_list(pred(), {"placings": [[1, 4], [2, 3], [3, 1]]})
    assert "<b>1着</b> 4 馬4<span class='tm'>△</span>" in html
    assert "<b>2着</b> 3 馬3<span class='tm'>◎</span>" in html
    assert html.count("<li>") == 3


def test_top_list_dead_heat_and_fallback():
    html = build.top_list(pred(), {"placings": [[1, 2], [1, 3], [3, 4]]})
    assert html.count("<b>1着</b>") == 2
    html = build.top_list(pred(), {"top3": [2, 1, None]})  # placings の無い古い結果
    assert "<b>1着</b> 2 馬2" in html and "<b>2着</b> 1 馬1" in html
    assert build.top_list(pred(), {}) == ""


def test_css_nav_and_pay():
    css = build.CSS if hasattr(build, "CSS") else (ROOT / "site" / "build.py").read_text(encoding="utf-8")
    assert ".pn a{flex:1 1 0;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}" in css
    assert ".scroll.payw{max-width:520px}" in css
