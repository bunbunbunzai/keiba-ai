"""site/jitsuryoku.py（AI予想の実力と限界・重賞の成績の数字）のテスト。

設計：docs/superpowers/specs/2026-12-11-dokuji-data-design.md
実行: python -m pytest tests/test_jitsuryoku.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))

import jitsuryoku as J  # noqa: E402


def row(honmei, fin, pop=None, scores=None, *, jra=True, surface="芝", grade=None, skip=False, stake=100, ret=0, d="20261120"):
    """1レース分。fin：馬番 → 着順（文字）。pop：馬番 → 人気。scores：馬番 → AIの評価点。"""
    return {"d": d, "jra": jra, "surface": surface, "grade": grade, "skip": skip, "honmei": honmei, "fin": fin,
            "pop": pop, "scores": scores or {}, "stake": 0 if skip else stake, "ret": 0 if skip else ret}


# ---- 着順の読み方 ----
def test_place_reads_digits_and_counts_dnf_as_out_of_the_money():
    assert J.place({3: "1"}, 3) == 1
    assert J.place({3: "中止"}, 3) == 99
    assert J.place({3: "取消"}, 3) is None and J.place({}, 3) is None and J.place({3: "-"}, 3) is None


def test_place_counts_a_horse_missing_from_a_top_only_table_as_out_of_the_money():
    # 2026-11-01 天皇賞（秋）：結果の表は5着まで。◎7番は載っていない（成績の記録でも3着以内ではない）
    assert J.place({17: "1", 10: "2", 3: "3", 14: "4", 1: "5"}, 7) == 99


def test_favorite_and_ai_top():
    assert J.fav_of({"5": 2, "7": 1}) == 7
    assert J.fav_of(None) is None
    assert J.ai_top({1: 30, 2: 34, 3: 31}) == 2
    assert J.ai_top({1: 34, 2: 34}) is None  # 同点の1位は比べない


# ---- ◎と1番人気 ----
ROWS = [
    row(1, {1: "1", 2: "2", 3: "5"}, {"1": 1, "2": 2, "3": 3}),           # ◎＝1番人気で1着
    row(2, {1: "1", 2: "4", 3: "2"}, {"1": 1, "2": 3, "3": 2}),           # ◎は3番人気で4着、1番人気は1着
    row(3, {1: "6", 2: "2", 3: "3"}, {"1": 1, "2": 2, "3": 4}, jra=False),  # ◎は4番人気で3着、1番人気は6着（地方）
    row(1, {1: "取消", 2: "1"}, {"1": 1, "2": 2}),                         # ◎が取消：数えない
    row(2, {1: "1", 2: "3"}, None),                                       # 人気の記録が無い：比べない
    row(2, {1: "8", 2: "3"}, {"1": 1, "2": 5}, skip=True),               # 見送り：比べない（◎は3着）
]


def test_compare_favorite_counts_only_races_with_both_places_and_a_popularity_record():
    c = J.compare_favorite(ROWS)
    a = c["all"]
    assert a["n"] == 3 and a["hon_win"] == 1 and a["hon_top3"] == 2 and a["fav_win"] == 2 and a["fav_top3"] == 2 and a["same"] == 1
    assert a["diff"] == {"n": 2, "hon_win": 0, "hon_top3": 1, "fav_win": 1, "fav_top3": 1}
    assert c["jra"]["n"] == 2 and c["nar"]["n"] == 1


# ---- AIの評価だけの1位と◎ ----
def test_compare_ai_top_uses_races_where_the_two_differ():
    rows = [row(1, {1: "1", 2: "2"}, scores={1: 30, 2: 33}),   # AI1位は2番（2着）、◎は1着
            row(2, {1: "1", 2: "5"}, scores={1: 35, 2: 31}),   # AI1位は1番（1着）、◎は5着
            row(1, {1: "2", 2: "1"}, scores={1: 35, 2: 30}),   # 同じ馬：比べない
            row(1, {1: "2", 2: "1"}, scores={1: 33, 2: 33})]   # 1位が同点：比べない
    c = J.compare_ai_top(rows)
    assert c == {"races": 3, "n": 2, "ai_win": 1, "ai_top3": 2, "hon_win": 1, "hon_top3": 1}


# ---- 見送り ----
def test_skip_stats_compares_skipped_and_bought_races():
    s = J.skip_stats(ROWS)
    assert s["skip"] == {"n": 1, "top3": 1} and s["bought"]["n"] == 4 and s["bought"]["top3"] == 3


# ---- レースの種類ごと・重賞 ----
def test_segments_split_by_track_and_grade_with_roi_of_bought_races():
    rows = [row(1, {1: "1"}, surface="芝", ret=300), row(1, {1: "4"}, surface="ダ"),
            row(1, {1: "2"}, jra=False, surface="ダ", ret=150), row(1, {1: "3"}, grade="G1", ret=120),
            row(1, {1: "1"}, skip=True)]
    seg = dict(J.segments(rows))
    assert seg["中央・芝"]["n"] == 2 and seg["中央・芝"]["top3"] == 2 and seg["中央・芝"]["roi"] == "210.0%"
    assert seg["中央・ダート"]["n"] == 1 and seg["中央・ダート"]["roi"] == "0.0%"
    assert seg["地方"]["n"] == 1 and seg["地方"]["roi"] == "150.0%"
    assert seg["重賞"]["n"] == 1 and seg["重賞以外"]["n"] == 3


def test_graded_summary_counts_g1_including_jpn1_and_jg1():
    rows = [row(1, {1: "1"}, grade="G1", ret=200), row(1, {1: "5"}, grade="Jpn1"), row(1, {1: "2"}, grade="J・G1", ret=100),
            row(1, {1: "3"}, grade="G3", ret=130), row(1, {1: "1"}), row(1, {1: "4"}, grade="G2", skip=True)]
    g = J.graded_summary(rows)
    assert g["n"] == 4 and g["win"] == 1 and g["top3"] == 3 and g["roi"] == "107.5%"
    assert g["g1_n"] == 3 and g["g1_top3"] == 2


def test_pct_format_matches_the_site():
    assert J.pct(1, 3) == "33.3%" and J.pct(0, 0) == "―"


# ---- コラムの本文に差し込む数字（{{jt:...}}。2026-12-13）----
def test_column_vars_gives_the_favorite_comparison_as_text():
    v = J.column_vars(ROWS, ROWS, "20261111")
    a = J.compare_favorite(ROWS)["all"]
    assert v["jt:since"] == "11月11日"
    assert v["jt:fav_n"] == f"{a['n']:,}"
    assert v["jt:hon_top3"] == J.pct(a["hon_top3"], a["n"])
    assert v["jt:fav_top3"] == J.pct(a["fav_top3"], a["n"])
    assert v["jt:same"] == J.pct(a["same"], a["n"])
    d = a["diff"]
    assert v["jt:diff_n"] == f"{d['n']:,}"
    assert v["jt:diff_hon_top3"] == J.pct(d["hon_top3"], d["n"])
    assert v["jt:diff_fav_top3"] == J.pct(d["fav_top3"], d["n"])


def test_column_vars_gives_ai_top_and_skip_numbers():
    rows = [row(1, {1: "1", 2: "5"}, {"1": 1, "2": 2}, {1: 30, 2: 34}),   # AIの評価点1位は2番（5着）、◎は1番（1着）
            row(2, {1: "2", 2: "1"}, {"1": 1, "2": 2}, {1: 30, 2: 34}),   # 2頭が同じ：比べない
            row(1, {1: "4"}, {"1": 1}, skip=True)]                         # 見送り：◎は4着
    v = J.column_vars(rows, rows, "20261111")
    assert v["jt:ai_n"] == "1" and v["jt:ai_top3"] == "0.0%" and v["jt:ai_hon_top3"] == "100.0%"
    assert v["jt:skip_n"] == "1" and v["jt:skip_top3"] == "0.0%" and v["jt:bought_top3"] == "100.0%"


def test_column_vars_never_leaves_a_key_out_when_there_is_no_data():
    v = J.column_vars([], [], "20261111")
    for k in ("fav_n", "hon_top3", "fav_top3", "same", "diff_n", "diff_hon_top3", "diff_fav_top3",
              "ai_n", "ai_top3", "ai_hon_top3", "skip_n", "skip_top3", "bought_top3", "since"):
        assert f"jt:{k}" in v
    assert v["jt:fav_n"] == "0" and v["jt:hon_top3"] == "―"


# ---- 地方の結果の「-」（着差の欄で見分ける） ----
def test_finish_of_reads_stopped_horses_from_the_margin_column():
    """地方の結果は、中止・失格も取消・除外も着順が「-」。中止・失格は走った馬なので外れとして数える（2026-12-25）。"""
    f = lambda finish, margin="": J.place({3: J.finish_of({"finish": finish, "margin": margin})}, 3)  # noqa: E731
    assert f("-", "中止") == 99 and f("-", "競走中止") == 99 and f("-", "失格") == 99
    assert f("-", "取消") is None and f("-", "除外") is None and f("-") is None and f("取消") is None
    assert f("2", "クビ") == 2 and f("中止") == 99
