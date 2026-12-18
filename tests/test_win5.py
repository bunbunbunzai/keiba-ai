"""WIN5（対象レースの読み取り・一覧の印・ページの部品）のテスト。

見本のHTMLは tests/fixtures/win5_racelist.html（JRA「WIN5対象レース」のページと同じ形）。JRAのサイトには行かない。

実行: python -m pytest tests/test_win5.py -q
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
sys.path.insert(0, str(ROOT / "site"))

import jra_win5 as W  # noqa: E402
import sitekit  # noqa: E402

HTML = (ROOT / "tests" / "fixtures" / "win5_racelist.html").read_text(encoding="utf-8")


def legs(day):
    return [(x["venue"], x["race_no"]) for x in day["legs"]]


# ---- JRAのページの読み取り ----
def test_parse_reads_every_day_in_the_table():
    days = W.parse(HTML, "20261129")
    assert len(days) == 18 and min(days) == "20261107" and max(days) == "20261227"


def test_parse_reads_close_time_and_five_legs():
    d = W.parse(HTML, "20261129")["20261206"]
    assert d["close"] == "14:40"
    assert legs(d) == [("中山", 10), ("中京", 10), ("阪神", 11), ("中山", 11), ("中京", 11)]


def test_parse_reads_holiday_monday_and_weekday_rows():
    days = W.parse(HTML, "20261129")
    assert days["20261123"]["close"] == "14:15" and legs(days["20261123"])[0] == ("東京", 9)
    assert days["20261130"]["close"] == "13:10" and legs(days["20261130"]) == [("東京", n) for n in (7, 8, 9, 10, 11)]


def test_parse_skips_a_row_without_five_legs():
    broken = HTML.replace('<td><span class="detail"><span class="inner"><span class="race">中京11R</span></span></span></td>\n</tr>', "</tr>", 1)
    assert broken != HTML
    days = W.parse(broken, "20261129")
    assert len(days) == 17 and "20261205" in days  # 欠けた1行（12/6）だけ捨てる


def test_parse_skips_a_row_without_close_time():
    broken = HTML.replace("<strong>14時40分</strong>", "<strong>未定</strong>", 1)
    assert len(W.parse(broken, "20261129")) == 17


def test_parse_puts_january_rows_in_the_next_year():
    html = (HTML.replace("2026年12月27日（日曜）までの", "2027年1月11日（祝日・月曜）までの")
            .replace("<td>11月7日<", "<td>1月5日<"))
    days = W.parse(html, "20261228")
    assert "20270105" in days and "20261227" in days and "20261107" not in days


def test_parse_without_the_heading_uses_the_nearest_year():
    html = HTML.replace("<h2>2026年12月27日（日曜）までのWIN5対象レース</h2>", "").replace("<td>11月7日<", "<td>1月5日<")
    days = W.parse(html, "20261228")
    assert "20270105" in days and "20261227" in days


def test_parse_returns_nothing_for_another_page():
    assert W.parse("<html><body><h1>お探しのページは見つかりません</h1></body></html>", "20261129") == {}


def test_merge_keeps_old_days_and_takes_new_values():
    old = {"20261101": {"close": "14:50", "legs": []}, "20261206": {"close": "14:35", "legs": []}}
    new = {"20261206": {"close": "14:40", "legs": []}, "20261212": {"close": "14:45", "legs": []}}
    m = W.merge(old, new)
    assert sorted(m) == ["20261101", "20261206", "20261212"] and m["20261206"]["close"] == "14:40"


# ---- どのレースが何レース目か ----
DAYS = W.parse(HTML, "20261129")


def test_win5_leg_finds_the_leg_number():
    assert sitekit.win5_leg(DAYS, "20261206", "阪神", 11) == 3
    assert sitekit.win5_leg(DAYS, "20261206", "中京", "11") == 5
    assert sitekit.win5_leg(DAYS, "20261206", "阪神", 10) is None
    assert sitekit.win5_leg(DAYS, "20261201", "阪神", 11) is None
    assert sitekit.win5_leg({}, "20261206", "阪神", 11) is None


def test_win5_next_is_the_nearest_day_from_today():
    assert sitekit.win5_next(DAYS, "20261129") == "20261129"
    assert sitekit.win5_next(DAYS, "20261201") == "20261205"
    assert sitekit.win5_next(DAYS, "20261228") is None


def test_win5_points_for_one_two_three_horses_per_leg():
    assert [sitekit.win5_points(k) for k in (1, 2, 3)] == [1, 32, 243]


def test_win5_hits_counts_legs_won_by_honmei():
    ls = [{"honmei": 3, "winner": 3}, {"honmei": 1, "winner": 5}, {"honmei": 7, "winner": 7}, None, {"honmei": None, "winner": 2}]
    assert sitekit.win5_hits(ls) == (2, 4)  # ◎が1着だったのは2レース。結果が出ているのは4レース（見送りの1レースを含む）


def test_win5_hits_without_results():
    assert sitekit.win5_hits([None] * 5) == (0, 0)
    assert sitekit.win5_hits([{"honmei": 3, "winner": None}] * 5) == (0, 0)


def test_win5_title_has_date_and_close_time():
    assert sitekit.win5_title("20261206", "14:40", "競馬全頭ログ") == "WIN5予想｜12月6日（日）のAIの買い目（1万円以内）と対象5レース【締め切り14:40】｜競馬全頭ログ"


# ---- 予想の手順の一覧（scraper/digest.py）の印 ----
def test_digest_win5_tag(tmp_path, monkeypatch):
    import json
    import digest
    f = tmp_path / "win5.json"
    f.write_text(json.dumps({"days": DAYS}, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(digest, "WIN5_FILE", f)
    digest._WIN5.clear()
    assert digest.win5_tag("20261206", "阪神", 11) == "【WIN5:3】"
    assert digest.win5_tag("20261206", "阪神", 10) == ""
    assert digest.win5_tag("20261201", "阪神", 11) == ""


def test_digest_win5_tag_without_the_file(tmp_path, monkeypatch):
    import digest
    monkeypatch.setattr(digest, "WIN5_FILE", tmp_path / "none.json")
    digest._WIN5.clear()
    assert digest.win5_tag("20261206", "阪神", 11) == ""
