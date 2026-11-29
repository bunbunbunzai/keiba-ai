"""G1の事前評価（scraper/pre_eval.py）と、その見せ方の出し分け（site/sitekit.py）のテスト。

AIは呼ばない（返事は見本を渡す）。保存先は一時フォルダ。

実行: python -m pytest tests/test_pre_eval.py -q
"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
sys.path.insert(0, str(ROOT / "site"))

import pre_eval as P  # noqa: E402
import sitekit  # noqa: E402

RACE = {"slug": "champions-cup", "date": "20261206", "name": "チャンピオンズカップ", "grade": "G1", "venue": "中京", "course": "ダ1800m"}


def run_(date, race, finish, pop=1, field=16, dist=1800):
    return {"date": date, "venue": "東京", "race_name": race, "surface": "ダ", "distance": dist, "field": field,
            "popularity": pop, "finish": str(finish), "jockey": "坂井 瑠星"}


INFO = {
    "アルファ": {"profile": {"性別": "牡", "馬齢": "5歳", "調教師名": "矢作 芳人 （栗東）"}, "record": {"starts": 12, "wins": 6, "second": 2, "third": 1},
              "runs": [run_("2026年11月3日", "JBCクラシック", 1, pop=2, field=14, dist=2000), run_("2026年10月4日", "南部杯", 2), run_("2026年6月24日", "帝王賞", 1),
                       run_("2026年2月22日", "フェブラリーステークス", 3), run_("2025年12月29日", "東京大賞典", 2), run_("2025年12月7日", "チャンピオンズカップ", 4)]},
    "ベータ": {"profile": {"性別": "牝", "馬齢": "4歳", "調教師名": "高木 登 （美浦）"}, "record": {"starts": 9, "wins": 3, "second": 1, "third": 0},
             "runs": [run_("2026年11月7日", "武蔵野ステークス", 7, pop=5, dist=1600), run_("2026年8月9日", "レパードステークス", 1, pop=3, field=15)]},
}
HORSES = [{"name": "アルファ", "rating": "118M", "rating_race": "JBCクラシック1着"}, {"name": "ベータ"}, {"name": "ガンマ"}]  # ガンマは成績なし（外国馬など）


def mat():
    return P.material(HORSES, INFO)


def answer():
    return {"summary": "実績ではアルファが上。ベータは距離が延びてどうか。",
            "marks": {"◎": "アルファ", "〇": "ベータ", "▲": "ガンマ", "△": []},
            "horses": [{"name": "アルファ", "ability": 5, "human": 4, "aptitude": 4, "pace": 3, "condition": 3, "win_pct": 40, "comment": "前走のJBCクラシックを2番人気で勝った。"},
                       {"name": "ベータ", "ability": 3, "human": 3, "aptitude": 2, "pace": 3, "condition": 3, "win_pct": 10, "comment": "前走は1600mで7着。距離が延びる。"},
                       {"name": "ガンマ", "ability": 4, "human": 5, "aptitude": 4, "pace": 4, "condition": 4, "win_pct": 5, "comment": "海外の実績は上位。"}]}


# ---- 材料 ----
def test_material_keeps_only_the_five_latest_runs():
    m = mat()[0]
    assert len(m["runs"]) == 5 and m["runs"][0]["race_name"] == "JBCクラシック" and m["runs"][-1]["race_name"] == "東京大賞典"


def test_material_takes_sex_age_and_trainer_from_the_horse_page():
    m = mat()[0]
    assert m["sex_age"] == "牡5" and m["trainer"] == "矢作 芳人" and m["rating"] == "118M" and m["record"]["wins"] == 6


def test_material_marks_a_horse_without_runs_as_thin():
    assert [m["thin"] for m in mat()] == [False, False, True]


def test_material_treats_a_dash_rating_as_none():
    assert P.material([{"name": "ベータ", "rating": "−"}], INFO)[0]["rating"] == ""


def test_material_hash_ignores_the_order_of_horses():
    assert P.material_hash(RACE, mat()) == P.material_hash(RACE, list(reversed(mat())))


def test_material_hash_changes_with_rating_and_with_a_new_run():
    base = P.material_hash(RACE, mat())
    h2 = copy.deepcopy(HORSES); h2[1]["rating"] = "110M"
    assert P.material_hash(RACE, P.material(h2, INFO)) != base
    i2 = copy.deepcopy(INFO); i2["ベータ"]["runs"].insert(0, run_("2026年11月28日", "カノープスステークス", 1))
    assert P.material_hash(RACE, P.material(HORSES, i2)) != base


def test_material_hash_changes_when_a_horse_drops_out():
    assert P.material_hash(RACE, P.material(HORSES[:2], INFO)) != P.material_hash(RACE, mat())


# ---- このレースの過去の成績（直近5走より前でも、同じレースの結果は渡す） ----
HIST = {2026: {"date": "20261206", "rows": []},
        2025: {"date": "20251207", "rows": [{"name": "アルファ", "fin": 4, "pop": 6}, {"name": "ベータ", "fin": 1, "pop": 3}]},
        2024: {"date": "20241201", "rows": [{"name": "アルファ", "fin": 2, "pop": 12}]}}


def test_same_race_lists_past_runs_of_this_race_newest_first():
    got = P.same_race(HIST, "20261206")
    assert got["アルファ"] == [{"year": 2025, "finish": 4, "popularity": 6}, {"year": 2024, "finish": 2, "popularity": 12}]
    assert got["ベータ"] == [{"year": 2025, "finish": 1, "popularity": 3}] and "ガンマ" not in got


def test_same_race_ignores_this_year_and_later():
    assert P.same_race({2026: {"date": "20261206", "rows": [{"name": "アルファ", "fin": 1, "pop": 1}]}}, "20261206") == {}
    assert P.same_race({}, "20261206") == {}


def test_material_carries_same_race_history_and_prompt_shows_it():
    m = P.material(HORSES, INFO, P.same_race(HIST, "20261206"))
    assert m[0]["same_race"][0] == {"year": 2025, "finish": 4, "popularity": 6} and m[2]["same_race"] == []
    assert "このレースの過去の成績：2025年 4着（6番人気）、2024年 2着（12番人気）" in P.prompt(RACE, m)
    assert "このレースの過去の成績" not in P.prompt(RACE, mat())


def test_material_hash_changes_with_same_race_history():
    assert P.material_hash(RACE, P.material(HORSES, INFO, P.same_race(HIST, "20261206"))) != P.material_hash(RACE, mat())


def test_check_allows_numbers_from_same_race_history():
    m = P.material(HORSES[1:], INFO, P.same_race(HIST, "20261206"))
    j = answer(); j["horses"] = j["horses"][1:]; j["marks"] = {"◎": "ベータ", "△": []}
    j["horses"][0]["comment"] = "2025年のこのレースを勝っている。"
    assert P.check(RACE, m, j)[0]["horses"][0]["comment"] == "2025年のこのレースを勝っている。"
    assert P.check(RACE, P.material(HORSES[1:], INFO), j)[0]["horses"][0]["comment"] != "2025年のこのレースを勝っている。"  # 渡していなければ通さない


# ---- 作り直すかどうか ----
def test_needs_run_when_there_is_no_previous_version():
    assert P.needs_run(None, "h1", "2026-11-30")


def test_needs_run_is_false_for_the_same_material():
    assert not P.needs_run({"hash": "h1", "asof": "2026-11-29"}, "h1", "2026-11-30")


def test_needs_run_only_once_a_day_even_if_material_changed():
    assert not P.needs_run({"hash": "h1", "asof": "2026-11-30"}, "h2", "2026-11-30")
    assert P.needs_run({"hash": "h1", "asof": "2026-11-29"}, "h2", "2026-11-30")


# ---- 評価点 ----
def test_score_uses_the_published_weights():
    assert P.score({"ability": 5, "human": 5, "aptitude": 5, "pace": 5, "condition": 5}) == 45
    assert P.score({"ability": 5, "human": 3, "aptitude": 3, "pace": 3, "condition": 3}) == 35
    assert P.score({"ability": 1, "human": 1, "aptitude": 1, "pace": 1, "condition": 1}) == 9


# ---- 検算 ----
def test_check_accepts_a_good_answer_and_computes_scores():
    res, notes = P.check(RACE, mat(), answer())
    assert [h["name"] for h in res["horses"]] == ["アルファ", "ベータ", "ガンマ"]
    assert res["horses"][0]["score"] == 5 * 4 + 4 * 2 + 4 + 3 + 3 == 38
    assert res["horses"][0]["win_pct"] == 40 and res["marks"]["◎"] == "アルファ" and res["summary"].startswith("実績では")
    assert res["horses"][0]["comment"] == "前走のJBCクラシックを2番人気で勝った。"


def test_check_flattens_a_horse_without_material():
    res, _ = P.check(RACE, mat(), answer())
    g = res["horses"][2]
    assert set(g["axes"].values()) == {3} and g["score"] == 27 and g["comment"] == P.THIN_COMMENT


def test_check_rejects_a_missing_horse():
    j = answer(); j["horses"].pop()
    assert P.check(RACE, mat(), j)[0] is None


def test_check_rejects_an_unknown_or_repeated_horse():
    j = answer(); j["horses"][2]["name"] = "デルタ"
    assert P.check(RACE, mat(), j)[0] is None
    j = answer(); j["horses"][2]["name"] = "アルファ"
    assert P.check(RACE, mat(), j)[0] is None


def test_check_rejects_points_outside_one_to_five():
    for bad in (6, 0, 3.5, "5", None):
        j = answer(); j["horses"][0]["ability"] = bad
        assert P.check(RACE, mat(), j)[0] is None, bad


def test_check_rejects_win_rates_over_one_hundred_in_total():
    j = answer(); j["horses"][1]["win_pct"] = 56  # 40 + 56 + 5 = 101
    assert P.check(RACE, mat(), j)[0] is None
    j = answer(); j["horses"][1]["win_pct"] = 55  # ちょうど100は通す
    assert P.check(RACE, mat(), j)[0] is not None


def test_check_accepts_missing_win_rates():
    j = answer(); j["horses"][1]["win_pct"] = None; del j["horses"][2]["win_pct"]
    res, _ = P.check(RACE, mat(), j)
    assert [h["win_pct"] for h in res["horses"]] == [40, None, None]


def test_check_rejects_marks_on_horses_outside_the_list():
    j = answer(); j["marks"]["〇"] = "デルタ"
    assert P.check(RACE, mat(), j)[0] is None
    j = answer(); j["marks"]["△"] = ["デルタ"]
    assert P.check(RACE, mat(), j)[0] is None


def test_check_rejects_missing_or_doubled_marks():
    j = answer(); del j["marks"]["◎"]
    assert P.check(RACE, mat(), j)[0] is None
    j = answer(); j["marks"]["〇"] = "アルファ"
    assert P.check(RACE, mat(), j)[0] is None


def test_check_rejects_a_non_object_answer():
    assert P.check(RACE, mat(), ["x"])[0] is None and P.check(RACE, mat(), {"horses": "x"})[0] is None


def test_check_replaces_a_comment_that_has_a_number_not_in_the_material():
    j = answer(); j["horses"][0]["comment"] = "前走は上がり33.1秒で差し切った。"
    res, notes = P.check(RACE, mat(), j)
    assert res["horses"][0]["comment"] == "前走はJBCクラシックで1着（2番人気）。"  # 材料から機械的に作った文に置き換える
    assert any("アルファ" in n for n in notes)
    assert res["horses"][1]["comment"] == "前走は1600mで7着。距離が延びる。"  # ほかの馬の短評はそのまま


def test_check_keeps_numbers_that_are_in_the_race_conditions():
    j = answer(); j["horses"][1]["comment"] = "今回は1800m。前走は7着。"
    assert P.check(RACE, mat(), j)[0]["horses"][1]["comment"] == "今回は1800m。前走は7着。"


def test_check_drops_a_summary_with_a_made_up_number():
    j = answer(); j["summary"] = "アルファの勝率は73%と見る。"
    res, notes = P.check(RACE, mat(), j)
    assert res["summary"] == "" and any("見立て" in n for n in notes)


def test_fallback_comment_for_a_horse_without_popularity():
    m = mat()[1]; m["runs"][0]["popularity"] = None
    assert P.fallback_comment(m) == "前走は武蔵野ステークスで7着。"


# ---- AIに渡す文 ----
def test_prompt_lists_the_race_and_every_horse_with_runs():
    text = P.prompt(RACE, mat())
    assert "チャンピオンズカップ" in text and "中京" in text and "ダ1800m" in text and "12月6日" in text
    assert all(n in text for n in ("アルファ", "ベータ", "ガンマ")) and "JBCクラシック" in text and "118M" in text
    assert "12戦6勝" in text and "成績なし" in text


def test_system_prompt_keeps_claims_inside_the_five_runs_given():
    """渡すのは直近5走だけ。それより前の出走は渡していないので、「初めて」「未知数」と言い切らせない。内部の言葉（材料）も文に出させない。"""
    assert "6走より前" in P.SYSTEM and "言い切らない" in P.SYSTEM
    assert "「材料」" in P.SYSTEM and "使わない" in P.SYSTEM


def test_system_prompt_forbids_grades_for_past_races():
    """過去のレースの格付け（G1・Jpn1など）は渡していない。帝王賞を「G1の帝王賞」と書かせない（今回のレースの格だけは渡している）。"""
    assert "格付け" in P.SYSTEM and "渡していない" in P.SYSTEM


# ---- 実行（保存・作り直し） ----
class Ask:
    def __init__(self, reply):
        self.reply, self.calls = reply, 0

    def __call__(self, kind, system, user, max_tokens=0):
        self.calls += 1
        assert kind == "analysis"
        return self.reply


def job():
    return {"race": RACE, "kind": "nominations", "mat": mat()}


def test_run_jobs_writes_nothing_without_an_answer(tmp_path):
    ask = Ask(None)
    assert P.run_jobs([job()], "2026-11-30", ask, tmp_path) == 0
    assert ask.calls == 1 and list(tmp_path.iterdir()) == []


def test_run_jobs_writes_nothing_for_a_broken_answer(tmp_path):
    assert P.run_jobs([job()], "2026-11-30", Ask("すみません、書けません"), tmp_path) == 0
    j = answer(); j["horses"][0]["ability"] = 9
    assert P.run_jobs([job()], "2026-11-30", Ask(json.dumps(j, ensure_ascii=False)), tmp_path) == 0
    assert list(tmp_path.iterdir()) == []


def test_run_jobs_saves_the_checked_evaluation(tmp_path):
    assert P.run_jobs([job()], "2026-11-30", Ask("```json\n" + json.dumps(answer(), ensure_ascii=False) + "\n```"), tmp_path) == 1
    d = json.loads((tmp_path / "champions-cup-20261206.json").read_text(encoding="utf-8"))
    assert d["slug"] == "champions-cup" and d["date"] == "20261206" and d["name"] == "チャンピオンズカップ" and d["kind"] == "nominations"
    assert d["n"] == 3 and d["asof"] == "2026-11-30" and d["hash"] == P.material_hash(RACE, mat())
    assert d["marks"]["◎"] == "アルファ" and d["horses"][0]["score"] == 38


def test_run_jobs_does_not_ask_again_for_the_same_material(tmp_path):
    ask = Ask(json.dumps(answer(), ensure_ascii=False))
    assert P.run_jobs([job()], "2026-11-30", ask, tmp_path) == 1
    assert P.run_jobs([job()], "2026-12-01", ask, tmp_path) == 0
    assert ask.calls == 1


def test_run_jobs_keeps_the_previous_version_when_the_new_answer_fails(tmp_path):
    assert P.run_jobs([job()], "2026-11-30", Ask(json.dumps(answer(), ensure_ascii=False)), tmp_path) == 1
    j2 = job(); j2["mat"] = P.material(HORSES[:2], INFO)  # 1頭減った
    assert P.run_jobs([j2], "2026-12-01", Ask("{}"), tmp_path) == 0
    assert json.loads((tmp_path / "champions-cup-20261206.json").read_text(encoding="utf-8"))["n"] == 3


# ---- 見せ方の出し分け ----
def test_pre_eval_mode_is_a_table_until_the_prediction_is_out():
    assert sitekit.pre_eval_mode("20261206", "20261130", has_pred=False) == "table"
    assert sitekit.pre_eval_mode("20261206", "20261206", has_pred=False) == "table"


def test_pre_eval_mode_is_one_line_after_the_prediction_or_the_race():
    assert sitekit.pre_eval_mode("20261206", "20261204", has_pred=True) == "line"
    assert sitekit.pre_eval_mode("20261206", "20261207", has_pred=False) == "line"


def test_pre_eval_owns_title_only_before_runners_are_fixed():
    assert sitekit.pre_eval_owns_title("table", None) and sitekit.pre_eval_owns_title("table", "entries")
    assert not sitekit.pre_eval_owns_title("table", "runners") and not sitekit.pre_eval_owns_title("table", "waku")
    assert not sitekit.pre_eval_owns_title("line", None)


def test_pre_eval_rows_are_sorted_by_score_and_carry_marks():
    res, _ = P.check(RACE, mat(), answer())
    rows = sitekit.pre_eval_rows(res)
    assert [(r["mark"], r["name"], r["score"]) for r in rows] == [("◎", "アルファ", 38), ("▲", "ガンマ", 27), ("〇", "ベータ", 26)]
    assert rows[0]["win_pct"] == 40 and rows[0]["comment"].startswith("前走の")


def test_pre_eval_rows_break_ties_by_win_rate_then_name():
    pe = {"marks": {}, "horses": [{"name": "イ", "score": 30, "win_pct": None, "comment": ""}, {"name": "ア", "score": 30, "win_pct": None, "comment": ""},
                                  {"name": "ウ", "score": 30, "win_pct": 8, "comment": ""}]}
    assert [r["name"] for r in sitekit.pre_eval_rows(pe)] == ["ウ", "ア", "イ"]
    assert all(r["mark"] == "" for r in sitekit.pre_eval_rows(pe))
