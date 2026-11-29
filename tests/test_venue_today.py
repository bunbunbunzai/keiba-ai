"""競馬場ページの「次の開催日」まわり（site/sitekit.py）のテスト。

次の開催日の決め方・予想がまだ無いレースの文・題名・冒頭の文・よくある質問・検索エンジンへの知らせの印。

実行: python -m pytest tests/test_venue_today.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))

import sitekit  # noqa: E402

SITE = "競馬全頭ログ"


def card(no, post):
    return {"race_id": f"r{no}", "race_no": no, "post_time": post}


SUN = [card(2, "20:30"), card(1, "13:00")]   # 11/29（日）：わざと発走の遅い順に置く
MON = [card(1, "13:50")]                     # 11/30（月）
CARDS = {"20261129": SUN, "20261130": MON}


# ---- 日付と時刻 ----
def test_md_wd_writes_month_day_and_weekday():
    assert sitekit.md_wd("20261130") == "11月30日（月）"
    assert sitekit.md_wd("20261206") == "12月6日（日）"


def test_post_key_joins_date_and_time():
    assert sitekit.post_key("20261130", "13:50") == "202611301350"
    assert sitekit.post_key("20261130", "9:05") == "202611300905"


def test_post_key_is_empty_when_time_is_unreadable():
    assert sitekit.post_key("20261130", "") == ""
    assert sitekit.post_key("20261130", None) == ""
    assert sitekit.post_key("20261130", "未定") == ""


# ---- 次の開催日 ----
def test_next_meeting_stays_on_today_while_a_race_is_still_to_run():
    d, cards = sitekit.next_meeting(CARDS, "202611291500")
    assert d == "20261129"
    assert [c["race_no"] for c in cards] == [1, 2]  # 発走の早い順


def test_next_meeting_moves_to_the_next_day_after_the_last_post_time():
    d, cards = sitekit.next_meeting(CARDS, "202611292100")
    assert d == "20261130" and [c["race_no"] for c in cards] == [1]


def test_next_meeting_at_exact_post_time_counts_as_started():
    assert sitekit.next_meeting({"20261129": SUN}, "202611292030")[0] == "20261129"  # 残りは無いが、今日の開催として出す
    assert sitekit.next_meeting(CARDS, "202611292030")[0] == "20261130"


def test_next_meeting_shows_todays_finished_meeting_when_nothing_is_ahead():
    d, cards = sitekit.next_meeting(CARDS, "202611302300")
    assert d == "20261130" and len(cards) == 1


def test_next_meeting_is_none_when_the_venue_has_no_meeting_today_or_later():
    assert sitekit.next_meeting(CARDS, "202612011000") is None
    assert sitekit.next_meeting({}, "202611291500") is None
    assert sitekit.next_meeting({"20261130": []}, "202611291500") is None


def test_next_meeting_without_any_prediction():
    """出馬表だけで決まる（予想があるかどうかは見ない）。開幕前の競馬場でも、出馬表が出れば対象になる。"""
    d, cards = sitekit.next_meeting({"20261205": [card(1, "09:50"), card(11, "15:25")]}, "202612031700")
    assert d == "20261205" and len(cards) == 2


def test_next_meeting_counts_a_future_race_without_post_time_as_ahead():
    assert sitekit.next_meeting({"20261130": [card(1, "")]}, "202611291500")[0] == "20261130"


def test_next_meeting_does_not_count_todays_race_without_post_time_as_ahead():
    cards = {"20261129": [card(1, "")], "20261130": [card(1, "13:50")]}
    assert sitekit.next_meeting(cards, "202611291500")[0] == "20261130"


# ---- 予想がまだ無いレースの文 ----
def test_publish_note_morning_race_is_published_the_night_before():
    assert sitekit.publish_note("20261130", "10:05", False, "202611291500") == "予想は前日の21時ごろ公開"


def test_publish_note_afternoon_race_is_published_at_noon_of_the_day():
    assert sitekit.publish_note("20261130", "15:10", False, "202611291500") == "予想は当日の12時30分ごろ公開"
    assert sitekit.publish_note("20261130", "13:00", False, "202611291500") == "予想は当日の12時30分ごろ公開"


def test_publish_note_graded_or_win5_race_is_published_the_night_before():
    assert sitekit.publish_note("20261130", "15:10", True, "202611291500") == "予想は前日の21時ごろ公開"


def test_publish_note_after_the_planned_time_says_in_preparation():
    assert sitekit.publish_note("20261130", "10:05", False, "202611292100") == "予想は準備中"
    assert sitekit.publish_note("20261130", "15:10", False, "202611301230") == "予想は準備中"
    assert sitekit.publish_note("20261130", "15:10", False, "202611301229") == "予想は当日の12時30分ごろ公開"


def test_publish_note_without_post_time_uses_the_noon_rule():
    assert sitekit.publish_note("20261130", "", False, "202611291500") == "予想は当日の12時30分ごろ公開"


# ---- 題名と見出し ----
def test_venue_heads_put_the_search_words_and_the_date_in_the_title():
    title, h1 = sitekit.venue_heads("高知", "20261129", 12, SITE)
    assert title == "高知競馬 予想｜11月29日（日）全12レースのAI予想【今日・次回開催】｜競馬全頭ログ"
    assert h1 == "高知競馬のAI予想（11月29日・全12レース）"


def test_venue_heads_for_banei_carry_both_names():
    title, h1 = sitekit.venue_heads("帯広（ばんえい）", "20261130", 12, SITE, banei=True)
    assert title == "ばんえい競馬（帯広）予想｜11月30日（月）全12レースのAI予想【今日・次回開催】｜競馬全頭ログ"
    assert h1 == "ばんえい競馬（帯広）のAI予想（11月30日・全12レース）"


# ---- 冒頭の文 ----
def test_meeting_lead_states_date_count_first_and_last_post_time():
    lead = sitekit.meeting_lead("高知", "20261129", [card(1, "14:45"), card(12, "20:50"), card(5, "17:00")], 3)
    assert lead == "11月29日（日）の高知競馬は全3レース。第1レースは14:45、最終レースは20:50の発走。AI予想は3レースを公開している。"


def test_meeting_lead_says_when_no_prediction_is_out_yet():
    lead = sitekit.meeting_lead("大井", "20261130", [card(1, "14:15"), card(12, "20:50")], 0)
    assert lead.endswith("AI予想はまだ公開していない。")


def test_meeting_lead_has_no_relative_day_words():
    lead = sitekit.meeting_lead("高知", "20261129", [card(1, "14:45")], 1)
    assert "今日" not in lead and "明日" not in lead and "本日" not in lead


def test_meeting_lead_skips_post_times_it_cannot_read():
    lead = sitekit.meeting_lead("高知", "20261129", [card(1, ""), card(2, "")], 0)
    assert lead == "11月29日（日）の高知競馬は全2レース。AI予想はまだ公開していない。"


# ---- よくある質問 ----
T = {"n": 118, "roi": "81.2%", "top3": "64.4%"}


def test_venue_faq_for_a_local_venue_has_four_questions():
    items = sitekit.venue_faq("高知", "20261129", [card(1, "14:45"), card(12, "20:50")], T, jra=False)
    assert [q for q, _ in items] == ["高知競馬は11月29日（日）、何時から？", "高知競馬のAI予想はいつ出る？",
                                     "高知競馬のAI予想の成績は？", "高知競馬の馬券はどこで買える？"]
    assert "14:45" in items[0][1] and "20:50" in items[0][1]
    assert "前日の21時ごろ" in items[1][1] and "当日の12時30分ごろ" in items[1][1]
    assert "118レース" in items[2][1] and "81.2%" in items[2][1] and "64.4%" in items[2][1]
    assert "楽天競馬" in items[3][1]


def test_venue_faq_for_a_jra_venue_points_to_sokupat():
    items = sitekit.venue_faq("東京", "20261129", [card(1, "09:50"), card(12, "16:25")], T, jra=True)
    assert "即PAT" in items[3][1] and "楽天競馬" not in items[3][1]


def test_venue_faq_drops_the_record_question_before_any_result():
    items = sitekit.venue_faq("中山", "20261205", [card(1, "09:50")], {"n": 0, "roi": "―", "top3": "―"}, jra=True)
    assert len(items) == 3 and all("成績は？" not in q for q, _ in items)


def test_faq_ld_and_html_carry_the_same_questions():
    items = sitekit.venue_faq("高知", "20261129", [card(1, "14:45"), card(12, "20:50")], T, jra=False)
    ld = sitekit.faq_ld(items)
    assert ld["@type"] == "FAQPage" and len(ld["mainEntity"]) == len(items)
    assert ld["mainEntity"][0]["name"] == items[0][0] and ld["mainEntity"][0]["acceptedAnswer"]["text"] == items[0][1]
    html = sitekit.faq_html(items)
    assert html.count("<h3>") == len(items) and "<h2>よくある質問</h2>" in html


def test_faq_html_escapes_text():
    assert "&lt;b&gt;" in sitekit.faq_html([("<b>?", "a & b")]) and "a &amp; b" in sitekit.faq_html([("<b>?", "a & b")])


def test_faq_html_is_empty_without_items():
    assert sitekit.faq_html([]) == ""


# ---- 検索エンジンへの知らせの印 ----
def test_meeting_mark_changes_only_three_times_per_meeting():
    marks = [sitekit.meeting_mark("20261130", 12, k) for k in (0, 1, 5, 11, 12)]
    assert marks == ["|20261130", "|20261130a", "|20261130a", "|20261130a", "|20261130b"]


def test_meeting_mark_changes_with_the_meeting_date():
    assert sitekit.meeting_mark("20261129", 12, 12) != sitekit.meeting_mark("20261130", 12, 12)
