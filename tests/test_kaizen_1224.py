"""2026-12-24 の直し：年の一覧・全頭診断の表の見切れ、重賞の一覧に予想がまだの重賞を出す。

実行: python -m pytest tests/test_kaizen_1224.py -q
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "site"), str(ROOT / "scraper")]

import column  # noqa: E402
import glossdata  # noqa: E402
import graded_cols  # noqa: E402
import weekly  # noqa: E402


def test_table_class_year_and_shindan():
    y = ["日付", "レース", "勝ち馬（人気）", "2着", "3着"]
    assert column.table_class(y + ["勝ち馬の騎手", "単勝", "3連単"]) == "yk"
    assert column.table_class(y + ["騎手"]) == "yk"
    assert column.table_class(["日付", "レース", "コース"]) == ""
    z = ["印", "馬番", "馬名", "枠", "斤量", "騎手", "評価点"]
    for w in ("想定勝率", "想定勝率（AI）"):
        assert column.table_class(z + [w, "単勝", "判定"]) == "zs"


@pytest.fixture
def week(monkeypatch):
    monkeypatch.setattr(weekly, "TODAY", "20261224")
    monkeypatch.setattr(weekly, "SCHED", [
        {"date": "20261220", "name": "終わったレース", "grade": "G1", "venue": "阪神", "slug": "past"},
        {"date": "20261226", "name": "ホープフルステークス", "grade": "G1", "venue": "中山", "slug": "hopeful-stakes"},
        {"date": "20261227", "name": "有馬記念", "grade": "G1", "venue": "中山", "slug": "arima-kinen"},
        {"date": "20270221", "name": "フェブラリーS", "grade": "G1", "venue": "東京", "slug": "february-stakes"}])
    monkeypatch.setattr(weekly, "PREDS", {})
    monkeypatch.setattr(weekly, "GDATA", {})
    monkeypatch.setattr(weekly, "FEAT", {"tokyo-daishoten": [
        {"slug": "tokyo-daishoten2026-guide", "series": "tdt2026", "race_date": "20261229", "race_venue": "大井", "race_grade": "G1", "title": "t"}]})
    monkeypatch.setattr(weekly, "publish_when", lambda d, slug="": "あとで公開予定")
    monkeypatch.setattr(weekly, "_guide_name", lambda slug: "東京大賞典")
    monkeypatch.setattr(weekly, "_has_graded", lambda slug: slug != "tokyo-daishoten")


def test_coming_lists_races_without_predictions(week):
    rows = weekly.coming()
    assert [r["name"] for r in rows] == ["ホープフルステークス", "有馬記念", "東京大賞典"]  # 日付順。過去と2週間より先は出さない
    assert rows[1]["href"] == "/graded/arima-kinen/"
    assert rows[2]["href"] == "/column/tokyo-daishoten2026-guide/" and rows[2]["when"] == "12月28日（月）の夜に公開予定"


def test_coming_skips_published(week, monkeypatch):
    monkeypatch.setattr(weekly, "PREDS", {"arima-kinen": [("20261227", {}, "有馬記念", "G1")]})
    assert "有馬記念" not in [r["name"] for r in weekly.coming()]


def test_two_corner_records_of_long_races_are_not_the_4th_corner():
    def race(dist, corners, surface="芝"):
        r = {"distance": dist, "surface": surface, "rows": [{"corners": corners}]}
        graded_cols.drop_half_corners(r)
        return graded_cols.pos4(r["rows"][0])
    assert race(2500, "13-13") is None  # 2013年の有馬記念：前半の2つだけ
    assert race(2500, "13-13-12-2") == 2
    assert race(1600, "5-4") == 4  # 1600mはもともと2つ
    assert race(4100, "3-2", "障害") == 2


def test_glossary_keeps_last_year_until_new_year_columns_exist(tmp_path):
    assert glossdata._year_of("20270105", tmp_path) == 2026  # 記事がまだ無い：前の年のまま（リンク切れで公開が止まらない）
    for k in ("g1-kekka", "chokyoshi", "hinba", "waku"):
        (tmp_path / f"year2027-{k}.md").write_text("x", encoding="utf-8")
    assert glossdata._year_of("20270310", tmp_path) == 2027


def test_table_class_date_tables_fit_the_phone():
    for h in (["日付", "レース", "1着", "2着", "3着"], ["日付", "レース", "コース", "2026年の勝ち馬"],
              ["日付", "レース", "競馬場・コース", "出られる馬", "2026年の勝ち馬"]):
        assert column.table_class(h) == "fit dt"


def _race(date, abbr, done=False, grade="G3"):
    r = {"date": date, "abbr": abbr, "name": abbr, "grade": grade, "venue": "中山", "surface": "芝", "distance": 2000, "cond": "4歳以上"}
    if done:
        r["rows"] = [{"fin": i, "name": f"馬{i}", "pop": i, "jockey": f"騎手{i}"} for i in (1, 2, 3)]
        r["pay"] = {}
    return r


def test_new_year_starts_with_schedule_page(monkeypatch, tmp_path):
    """年明け：新しい年は「日程と結果」の1本だけを書き、前の年の記事は「〇月〇日時点」を外して仕上げる。"""
    import json
    import sys
    import year_cols as Y
    hist, cols = tmp_path / "h", tmp_path / "c"
    hist.mkdir(), cols.mkdir()
    sched = [_race("20270104", "中山金杯"), _race("20270117", "日経新春杯", grade="G2"), _race("20271129", "LキャピタルS", grade="")]
    prev = [_race("20260104", "中山金杯", done=True)]
    monkeypatch.setattr(Y, "HIST", hist), monkeypatch.setattr(Y, "COLS", cols)
    monkeypatch.setattr(sys, "argv", ["year_cols.py", "--year", "2027"])

    def run():
        for y, rs in ((2026, prev), (2027, sched)):
            (hist / f"{y}.json").write_text(json.dumps({"year": y, "races": rs}), encoding="utf-8")
        Y.main()
        assert [f.name for f in cols.iterdir()] == ["year2027-juusho-kekka.md"]
        return (cols / "year2027-juusho-kekka.md").read_text(encoding="utf-8")
    t = run()
    assert "重賞は2レース" in t and "| 1月4日（月） | 中山金杯（G3） | 中山芝2000m | 馬1（1） |" in t
    assert "キャピタルS（L）" in t and "終わった重賞の結果" not in t and "時点" not in t
    sched[0] = _race("20270104", "中山金杯", done=True)
    t = run()
    assert "（1月4日時点）" in t and "| 1/4 | 中山金杯（G3） | 馬1（1） |" in t and "| 1月4日（月） |" not in t


def test_finish_drops_as_of_when_the_year_is_over():
    import year_cols as Y
    fm, body = Y.finish({"title": "2026年のG1一覧（12月27日時点）", "lead": "2026年のG1は、12月27日までに24レースが終わった。", "description": "一覧。"}, "本文\n" + Y.CAUTION)
    assert fm["title"] == "2026年のG1一覧" and fm["lead"] == "2026年のG1は全24レース。" and "残りのレース" not in body


def test_past_plans_turn_into_past_tense():
    import build
    f = lambda t, today: build.past_plans({"a": [t]}, today)["a"][0]
    t = "2026年は12月13日（日）に阪神競馬場の芝1600m（外回り）で第78回が行われる予定だ。次。"
    assert f(t, "20261213") == t
    assert f(t, "20261214") == "2026年は12月13日（日）に阪神競馬場の芝1600m（外回り）で第78回が行われた。次。"
    assert f("2026年は11月29日に第46回が行われる予定で、1着賞金は5億円である。", "20261224") == "2026年は11月29日に第46回が行われ、1着賞金は5億円である。"
    assert f("2026年の第149回は12月26日（土）に行われる予定", "20261227") == "2026年の第149回は12月26日（土）に行われた"
    j = "JRAが発表した2027年度の日程では、2027年1月17日（日）に京都で行われる予定"
    assert f(j, "20261224") == j


def test_year_list_has_a_pr_at_the_end():
    t = {"aff_saikyo": "S", "aff_rakuten": "R"}
    assert column._aff_for({"slug": "year2026-g1-kekka", "series": "year2026", "body": ""}, t) == "S"
    assert column._aff_for({"slug": "year2026-kishu", "series": "year2026", "body": ""}, t) == ""


def test_table_class_stat_tables_fit_the_phone():
    assert column.table_class(["人気", "成績", "勝率", "連対率", "3着内率", "頭数"]) == "fit st"
    assert column.table_class(["騎手", "成績", "騎乗数", "3着以内に入った馬"]) == ""
    assert column.table_class(["年", "勝ち馬", "人気", "騎手", "調教師", "単勝", "3連単"]) == "yr fit"


def test_other_article_tables_wrap_on_the_phone():
    """記事のふつうの表（8列まで）は、スマホで折り返して横幅に収める。数字だけのマスは途中で折り返さない。"""
    h = column.render("| 馬名 | 票数 | 調教師 | メモ |\n|---|---|---|---|\n| ダノンデサイル | 628,118票 | 安田翔伍 | 1位 |\n", {})
    assert "<div class='scroll wr'>" in h
    assert "<td class='hm'>ダノンデサイル</td><td class='nw'>628,118票</td><td class='hj'>安田翔伍</td>" in h
    wide = "|" + "|".join("abcdefghi") + "|\n|" + "---|" * 9 + "\n|" + "|".join("123456789") + "|\n"
    assert "<div class='scroll'>" in column.render(wide, {})


def test_hub_of_points_to_this_years_feature(week, monkeypatch):
    """データ記事・重賞ページの案内は、これから行われる年の特集まとめへ。去年の特集や、特集の無いレースには付けない。"""
    monkeypatch.setattr(weekly, "SCHED_BY_SLUG", {r["slug"]: [r] for r in weekly.SCHED})
    monkeypatch.setattr(weekly, "FEAT", {
        "arima-kinen": [{"slug": "arima2026-guide", "series": "arima2026"}, {"slug": "arima2026-time", "series": "arima2026"}],
        "february-stakes": [{"slug": "feb2026-guide", "series": "feb2026"}]})
    assert weekly.hub_of("arima-kinen") == "/column/arima2026-guide/"
    assert weekly.hub_of("february-stakes") is None and weekly.hub_of("hopeful-stakes") is None and weekly.hub_of(None) is None
    monkeypatch.setattr(weekly, "target", lambda slug: ("pred", "20261227", {}, "有馬記念"))
    assert weekly.hub_of("arima-kinen") is None  # 予想を公開したら、特集ではなく予想へ案内する


def test_runners_become_next_race_of_horse_pages(week, monkeypatch):
    """出走馬が決まった重賞の馬は、JRAの登録馬のデータが無くても「次走」が分かる。登録だけで出走しない馬は外す。"""
    monkeypatch.setattr(weekly, "SCHED_BY_SLUG", {r["slug"]: [r] for r in weekly.SCHED})
    old = {"date": "20261227", "slug": "arima-kinen", "name": "有馬記念", "kind": "nom"}
    other = {"date": "20270104", "slug": "nakayama-kimpai", "name": "中山金杯", "kind": "nom"}
    monkeypatch.setattr(weekly, "ENTRY_BY_HORSE", {})
    monkeypatch.setattr(weekly, "NOM_BY_HORSE", {"ダノンデサイル": old, "キングスコール": old, "ほかの馬": other})
    monkeypatch.setattr(weekly, "WAKU", {"arima-kinen": {"date": "20261227", "race_name": "有馬記念", "horses": [{"name": "ダノンデサイル"}, {"name": "ロブチェン"}]}})
    weekly._entries_from_waku()
    assert set(weekly.ENTRY_BY_HORSE) == {"ダノンデサイル", "ロブチェン"} and weekly.ENTRY_BY_HORSE["ロブチェン"]["kind"] == "run"
    assert set(weekly.NOM_BY_HORSE) == {"ダノンデサイル", "ほかの馬"}


def test_sim_entrance_only_when_the_page_has_it(week, monkeypatch):
    """シミュレーションへの入口は、発走日までで、予想ページにシミュレーションがあるレースだけに出す。"""
    from types import SimpleNamespace
    has = {"v": {"horses": []}}
    import racesim
    monkeypatch.setattr(racesim, "sim_data", lambda p, f: has["v"])
    monkeypatch.setattr(weekly, "_B", SimpleNamespace(race_path=lambda d, p: "/2026/12/27/nakayama/11r/", esc=lambda x: str(x)))
    p = {"race_id": "jra_20261227_中山_11"}
    assert "/2026/12/27/nakayama/11r/#rsim" in weekly._sim_btn("20261227", p, "有馬記念", "hub")
    assert weekly._sim_btn("20261223", p, "有馬記念", "hub") == ""
    monkeypatch.setattr(weekly, "PREDS", {"arima-kinen": [("20261227", p, "有馬記念", "G1")]})
    assert "有馬記念のレースシミュレーションを見る" in weekly.sim_line("jra_20261227_中山_11") and weekly.sim_line("ほか") == ""
    has["v"] = None
    assert weekly._sim_btn("20261227", p, "有馬記念", "hub") == "" and weekly.sim_line("jra_20261227_中山_11") == ""


def test_waku_table_fits_phone_and_shown_in_entry_article(monkeypatch):
    """出走馬・枠順の表はスマホで折り返す（wr・wk）。出走予定馬の記事（〜-shusso-yotei）にも差し込む。"""
    class B:
        esc = staticmethod(str)
        link_horse = staticmethod(str)
    monkeypatch.setattr(weekly, "_B", B)
    monkeypatch.setattr(weekly, "TODAY", "20261224")
    monkeypatch.setattr(weekly, "SCHED", [])
    monkeypatch.setattr(weekly, "WAKU", {"arima-kinen": {"date": "20261227", "race_name": "有馬記念", "numbered": True, "horses": [
        {"number": 1, "frame": 1, "name": "ダノンデサイル", "sex_age": "牡5", "weight": 58.0, "jockey": "騎手A", "trainer": "安田翔伍"}]}})
    out = weekly.waku_section("arima-kinen")
    assert "<div class='scroll wr'><table class='ent nfix wk'>" in out and "騎手A" in out
    src = (ROOT / "site" / "column.py").read_text(encoding="utf-8")
    assert 'endswith("-shusso-yotei")' in src
