"""2026-12-13 の直しの回帰テスト（トップの順番と量・用語の説明・フッター）。

実行: python -m pytest tests/test_uiux_1213.py -q
"""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT / "scraper"))

import build  # noqa: E402
import uiux  # noqa: E402

DAY = "20261213"


def pred(conf, no, post="16:35", score=None):
    return {"race_id": f"20261213312911{no:04d}", "confidence": conf, "bets": [{"type": "ワイド", "combo": "2-3"}], "marks": {"◎": 3, "〇": 2},
            "horses": [{"number": 3, "win_pct": 40}], "_score": score, "_result": None,
            "_race": {"venue": "高知", "race_no": no, "post_time": post, "race_name": f"C3-{no}", "surface": "ダ", "distance": 1300,
                      "field": 3, "horses": [{"number": n, "name": f"馬{n}", "odds": 4.8, "popularity": n} for n in (1, 2, 3)]}}


DONE = {"stake": 100, "return": 230, "voided": False, "top3": [3, 2, 1], "placings": [[1, 3], [2, 2], [3, 1]], "hits": ["ワイド 2-3 230円"],
        "honmei_finish": "1", "hit_count": 1}


@pytest.fixture
def past_day(monkeypatch):
    """当日ではない日として組み立てる（発走前かどうかで並びが変わらないように）。"""
    monkeypatch.setattr(build, "TODAY", "20261214")
    monkeypatch.setattr(build, "ALL_DATES", [DAY])


# ---- 厳選レースは3行まで見せて、残りは畳む ----
def test_gensen_caps_at_three(past_day):
    html = build.gensen_day(DAY, [pred("A", n) for n in range(1, 7)])
    assert "gensen-box" in html
    head, rest = html.split("<details class='more gmore'>")
    assert head.count("<li data-conf='A'") == 3 and rest.count("<li data-conf='A'") == 3
    assert "<summary>残りの3レースも表示</summary>" in rest


def test_gensen_shows_all_when_four_or_less(past_day):
    html = build.gensen_day(DAY, [pred("A", n) for n in range(1, 5)])
    assert "gmore" not in html and html.count("<li data-conf='A'") == 4


def test_gensen_none_keeps_one_line(past_day):
    assert "gensen-none" in build.gensen_day(DAY, [pred("B", 1), pred("C", 2)])


def test_gensen_today_puts_upcoming_first(monkeypatch):
    monkeypatch.setattr(build, "TODAY", DAY)
    monkeypatch.setattr(build, "before_post", lambda d, p: p["_race"]["race_no"] >= 4)
    html = build.gensen_day(DAY, [pred("A", n, post=f"{10 + n}:00") for n in range(1, 7)])
    order = re.findall(r"<span class='rb'>(\d+)R</span>", html)
    assert order == ["4", "5", "6", "1", "2", "3"]


# ---- 一覧を、当日の成績や案内より前に ----
def test_list_comes_before_scoreboard_and_mid(past_day):
    preds = [pred("A", 1, score=DONE)] + [pred("B", n) for n in range(2, 5)]
    html = build.day_list(DAY, preds, mid="<p id='MID'></p>", pre="<p id='PRE'></p>")
    i_pre, i_all = html.index("id='PRE'"), html.index("id='all'")
    i_live, i_mid = html.index("class='card live'"), html.index("id='MID'")
    # 2026-12-24〜：全レースの一覧 → 厳選 → PR → 当日の成績 → 案内
    assert i_all < html.index("<ul class='races rlist paged'>") < html.index("gensen-box") < i_pre < i_live < i_mid


def test_legend_explains_marks(past_day):
    html = build.day_list(DAY, [pred("B", 1), pred("C", 2)])
    assert "A・B・Cは自信度" in html and "厳選" in html.split("legend'>")[1].split("</p>")[0]


def test_picks_only_without_gensen(past_day):
    b = [pred("B", n) for n in range(1, 5)]
    assert "class='card picks'" in build.day_list(DAY, b)
    assert "class='card picks'" not in build.day_list(DAY, [pred("A", 9)] + b)   # 目玉レースの見出し（勝負レース）は残る


# ---- 用語：リンクは残し、その場の説明を持たせる ----
def test_term_keeps_link_and_tip():
    html = build.term("adjpct", "補正勝率")
    assert "href='/glossary/#adjpct'" in html and "class='term'" in html
    tip = re.search(r"data-tip='([^']+)'", html).group(1)
    assert 10 <= len(tip) <= 111 and tip.endswith(("。", "…"))   # 文の途中で切らない
    assert ".term[data-tip]" in uiux.JS and "用語集でくわしく" in uiux.JS


# ---- フッター：4つに分け、リンク先は減らさない ----
OLD_FOOT = ["/graded/", "/review/", "/monthly/", "/days/", "/furusato/", "/strategy/", "/venue/", "/about/", "/ippen/", "/course/", "/jockey/",
            "/horse/", "/column/", "/glossary/", "/keisan/", "/limits/", "/tokui/", "/changelog/", "/operator/", "/privacy/", "/contact/"]


def test_footer_has_four_groups_and_all_links():
    html = build.page("t", "<p>x</p>", "/x/")
    foot = html[html.index("<footer"):]
    nav = foot[foot.index("<nav class='fnav'"):foot.index("</nav>")]
    assert re.findall(r"<h2>([^<]+)</h2>", nav) == ["予想", "成績", "読みもの", "このサイト"]
    for href in OLD_FOOT:
        assert f"href='{href}'" in nav, href
    assert "sitemap-links" not in foot


def test_footer_links_skips_empty_items():
    html = uiux.footer_links([("予想", [("/a/", "あ"), None]), ("成績", [])])
    assert html.count("<li>") == 1 and "成績" not in html


# ---- 目玉に出した重賞は「重賞」の枠で繰り返さない ----
def test_graded_list_skips_the_hero_race(past_day, monkeypatch):
    monkeypatch.setattr(build.extra, "grade_of", lambda r, name="": "G3" if r["race_no"] in (10, 11) else "")
    html = build.day_list(DAY, [pred("C", 10, post="15:20"), pred("C", 11, post="15:40"), pred("B", 3)])
    box = html.split("の重賞</h2>")[1].split("</section>")[0]
    assert "この日のほかの重賞</h2>" in html and box.count("<li ") == 1 and "/11r/" in box   # 目玉は発走の早い10R


def test_tip_text_ends_at_a_sentence():
    assert uiux.tip_text("勝つ確率（%）。くわしい話が続く。") == "勝つ確率（%）。"
    assert uiux.tip_text("あ" * 200) == "あ" * 110 + "…"
