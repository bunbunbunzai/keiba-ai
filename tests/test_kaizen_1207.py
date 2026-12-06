"""2026-12-07 の直しの回帰テスト（取りやめのレースの表示・見送りの行・記事の表・看板の数字・楽天競馬の案内）。

実行: python -m pytest tests/test_kaizen_1207.py -q
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT / "scraper"))

import build  # noqa: E402
import column  # noqa: E402
import extra  # noqa: E402
import versus  # noqa: E402

BET = [{"type": "単勝", "combo": "3"}]
DONE = {"rows": [{"finish": "1", "number": 3, "margin": ""}, {"finish": "2", "number": 2, "margin": "１"}],
        "payouts": {"単勝": [{"combo": "3", "yen": 160}]}}
# 取りやめのレースの採点（scraper/score.py）：払戻が無いので voided、着順は「-」
VOID_SC = {"stake": 100, "return": 0, "voided": True, "honmei_finish": "-", "top3": [], "placings": [], "hits": []}


def void_res() -> dict:
    """取りやめのレースの結果（楽天競馬の形。2026-12-06 高知4R など）。"""
    return {"payouts": {"_refund": []},
            "rows": [{"finish": "-", "number": n, "margin": "取止", "time": "-"} for n in (1, 2, 3)]}


def sc(stake, ret, hit_count=None, **kw):
    d = {"stake": stake, "return": ret, "voided": False, "top3": [3, 2, 1], "placings": [[1, 3], [2, 2], [3, 1]], "hits": [],
         "honmei_finish": "1" if ret else "4"}
    if hit_count is not None:
        d["hit_count"] = hit_count
    d.update(kw)
    return d


def pred(conf, bets, score, result, venue="高知", no=4):
    """一覧やレースページの部品に渡す予想（build.predictions が作る形の、使う分だけ）。"""
    return {"race_id": f"2026120631291104{no:02d}", "confidence": conf, "bets": bets, "marks": {"◎": 3, "〇": 2},
            "horses": [{"number": 3, "win_pct": 40}], "_score": score, "_result": result,
            "_race": {"venue": venue, "race_no": no, "post_time": "16:35", "race_name": "C3-16", "surface": "ダ", "distance": 1300,
                      "field": 3, "horses": [{"number": n, "name": f"馬{n}", "odds": 4.8, "popularity": n} for n in (1, 2, 3)]}}


# ---- Task 1：取りやめの見分け ----
def test_versus_treats_cancelled_race_as_void():
    assert versus.race_result(void_res(), [1, 2, 3])["state"] == "void"


# ---- Task 2：取りやめのレースの表示 ----
def test_cancelled_reads_the_result_file():
    assert build.cancelled(pred("C", BET, VOID_SC, void_res())) is True
    assert build.cancelled(pred("C", BET, VOID_SC, {"rows": [], "payouts": {}})) is False   # 結果待ち
    assert build.cancelled(pred("C", BET, sc(100, 450, hit_count=1), DONE)) is False


def test_result_text_says_cancelled():
    t = build.result_text(pred("C", BET, VOID_SC, void_res()))
    assert "取りやめ" in t and "返還" in t and "結果待ち" not in t


def test_result_text_pending_is_unchanged():
    assert build.result_text(pred("C", BET, VOID_SC, {"rows": [], "payouts": {}})) == "結果待ち、または返還"


def test_answer_sentence_for_cancelled_race_has_no_post_time():
    s = build.answer_sentence("20261206", pred("C", BET, VOID_SC, void_res()))
    assert s.endswith("レースは取りやめ（馬券は返還）。") and "発走" not in s


def test_race_item_shows_cancelled_badge():
    html = build.race_item("20261206", pred("C", BET, VOID_SC, void_res()))
    assert "<span class='res void'>取りやめ</span>" in html


def test_race_item_skip_and_cancelled():
    html = build.race_item("20261206", pred("見送り", [], dict(VOID_SC, stake=0), void_res()))
    assert "<span class='res void'>取りやめ</span>" in html


def test_race_item_pending_has_no_badge():
    html = build.race_item("20261206", pred("C", BET, VOID_SC, {"rows": [], "payouts": {}}))
    assert "class='res" not in html   # 結果待ちの印は、発走時刻を過ぎたら画面のスクリプトが足す


def test_picks_show_cancelled_instead_of_post_time():
    ps = [pred("A", BET, VOID_SC, void_res(), no=5), pred("B", BET, sc(100, 0, hit_count=0), DONE, no=6),
          pred("B", BET, sc(100, 450, hit_count=1), DONE, no=7)]
    html = build.picks_html("20261206", ps, today=False)
    assert "<span class='res void'>取りやめ</span>" in html and "16:35発走" not in html


def test_hero_shows_cancelled_instead_of_post_time(monkeypatch):
    monkeypatch.setattr(build, "race_og", lambda d, p: "/og/default.jpg")
    html, _ = build.hero("20261206", [pred("C", BET, VOID_SC, void_res())])
    assert "取りやめ（馬券は返還）" in html and "16:35発走" not in html


def test_scoreboard_leaves_cancelled_out_of_the_denominator():
    ps = [pred("B", BET, sc(100, 450, hit_count=1), DONE), pred("B", BET, sc(100, 0, hit_count=0), DONE, no=2),
          pred("C", BET, VOID_SC, void_res(), no=5), pred("見送り", [], dict(VOID_SC, stake=0), void_res(), no=6)]
    html = build.scoreboard("20261206", ps)
    assert "<b>2／2</b>" in html and "2／3" not in html
    assert "このほかに1レースが取りやめ" in html
    assert "<td>2／2<small>取りやめ1</small></td>" in html


def test_scoreboard_without_cancelled_is_unchanged():
    ps = [pred("B", BET, sc(100, 450, hit_count=1), DONE), pred("B", BET, VOID_SC, {"rows": [], "payouts": {}}, no=2)]
    html = build.scoreboard("20261206", ps)
    assert "<b>1／2</b>" in html and "取りやめ" not in html


def test_scoreboard_all_cancelled():
    html = build.scoreboard("20261206", [pred("C", BET, VOID_SC, void_res())])
    assert "取りやめ1レース" in html and "0／0" in html


def test_site_script_counts_cancelled_as_settled():
    assert ".res.hit,.res.miss,.res.tg'" not in build.JS and build.JS.count(".res.hit,.res.miss,.res.tg,.res.void") == 2
    assert ".res.void{" in build.CSS


def test_horse_page_finish_for_cancelled_race():
    import horses  # noqa: PLC0415
    assert horses._finish(pred("C", BET, VOID_SC, void_res()), 3) == "取りやめ"
    assert horses._finish(pred("C", BET, sc(100, 450, hit_count=1), DONE), 3) == "1"


# ---- Task 5：見送りの行・記事の表・看板の数字 ----
def test_skip_row_says_skip_once():
    html = build.race_item("20261206", pred("見送り", [], None, {}))
    assert html.count(">見送り<") == 1 and "<span class='hon'>買い目なし</span>" in html


def test_table_class():
    assert column.table_class(["年", "1着", "2着", "3着"]) == "yr fit"
    assert column.table_class(["年", "単勝", "馬連", "3連複", "3連単"]) == "yr"
    assert column.table_class(["券種", "的中率"]) == ""
    assert column.table_class([]) == ""


def test_render_puts_class_on_year_tables_only():
    md = "| 年 | 1着 | 2着 | 3着 |\n|---|---|---|---|\n| 2025 | A（1） | B（2） | C（3） |\n\n| 券種 | 的中率 |\n|---|---|\n| 単勝 | 30% |"
    html = column.render(md, {})
    assert "<table class='yr fit'>" in html and html.count("<table>") == 1


T, TN = {"n": 2043, "roi": "68.7%", "win": "34.1%"}, {"n": 1246, "roi": "85.9%"}


def test_headline_numbers_lead_with_current_rule_and_keep_total():
    assert build.roi_phrase(T, TN) == f"今のルール（{build.rule_label()}）の回収率85.9%・全期間の累計68.7%"
    assert build.results_title(T, TN) == "AI競馬予想の成績・回収率（今のルール85.9%・全期間68.7%）"
    d = build.results_desc(T, TN, "2026年12月6日")
    assert "1246レース・回収率85.9%" in d and "2043レース・累計回収率68.7%" in d


def test_headline_numbers_fall_back_to_total_while_current_rule_is_young():
    young = {"n": build.RULE_MIN - 1, "roi": "120.0%"}
    assert build.roi_phrase(T, young) == "累計回収率68.7%"
    assert build.results_title(T, young) == "AI競馬予想の成績・回収率（2043レース累計68.7%）"
    assert build.results_desc(T, young, "2026年12月6日") == "AI競馬予想の全成績。2026年12月6日時点で2043レース、累計回収率68.7%、◎勝率34.1%。自信度別・場別・日別の回収率。"


# ---- Task 6：楽天競馬の案内（地方の競馬場で行うレース） ----
def test_aff_kind():
    assert extra.aff_kind("G1", "大井") == "nar"          # 東京大賞典：格付けはG1でも地方の競馬場
    assert extra.aff_kind("G1", "大井競馬場") == "nar"
    assert extra.aff_kind("G1", "中山") == "jra"
    assert extra.aff_kind("J・G1", "中山") == "jra"
    assert extra.aff_kind("Jpn1", "") == "nar"
    assert extra.aff_kind("S1", "") == "nar"
    assert extra.aff_kind("G3", "") == "jra"
    assert extra.aff_kind("Jpn1", "京都") == "jra"        # 中央の競馬場で行う交流G1は、楽天競馬では買えない日がある


@pytest.mark.parametrize("slug", ["tokyo-daishoten-kako-kekka", "nenmatsu-nenshi-keiba2026", "guide-chiho-baken-kaikata"])
def test_local_articles_carry_the_rakuten_placeholder(slug):
    body = column.parse(ROOT / "columns" / f"{slug}.md")["body"]
    assert "\n{{aff_rakuten}}\n" in body
