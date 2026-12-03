"""重賞の「過去の結果」の記事（columns の series: gdata・kind: kako-kekka）のページの検査。

ジャパンカップの週、検索で見られていたのは「結果・配当」だった（Bingで727回表示・61クリック）のに、
このページには今年の結果が載らず、表は画像と目次の下（スマホで1.5画面め）にあった（2026-12-03）。
- レースが終わったら、今年の着順と払戻の箱を冒頭に出し、題名・説明文もそれに合わせる
- 表を最初の画面に出す（目次と見出し画像は、最初の節のあと）

実行: python -m pytest tests/test_kekka_page.py -q
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT / "tests"))

import column  # noqa: E402
import weekly  # noqa: E402
from test_hub_faq import weekly_state  # noqa: E402

RES = {"date": "20261129", "name": "ジャパンカップ", "venue": "東京", "course": "芝2400m", "p": None,
       "rows": [{"fin": 1, "num": 5, "frame": 3, "name": "アオ", "pop": 2, "jockey": "甲"},
                {"fin": 2, "num": 1, "frame": 1, "name": "アカ", "pop": 1, "jockey": "乙"},
                {"fin": 3, "num": 9, "frame": 5, "name": "キ", "pop": 7, "jockey": "丙"}],
       "pay": {"単勝": [("5", 450, 2)], "複勝": [("5", 160, 2), ("1", 120, 1), ("9", 380, 7)], "馬連": [("1-5", 620, 1)],
               "3連単": [("5-1-9", 23450, 61)]}}
TITLE = "ジャパンカップ過去20年の結果一覧（2006〜2025年）｜勝ち馬・人気・枠・配当"
DESC = "ジャパンカップ（G1）2006〜2025年の勝ち馬・2着・3着と人気、枠、騎手、勝ち時計、配当をJRA公式の成績から一覧にした。勝ち馬は1番人気が9頭。今年は2026年11月29日（日）に行われる。"
HEADS = "".join(f"<h2>見出し{i}</h2>\n<p>本文{i}</p>\n" for i in range(1, 6))


# ---------- 目次の位置 ----------
def test_toc_after_first_section():
    out = column.add_toc(HEADS, after=1)
    assert out.index("<h2 id='s1'>") < out.index("class='toc'") < out.index("<h2 id='s2'>")
    assert out.count("class='toc'") == 1 and out.count("<li><a href='#s") == 5


def test_toc_default_is_unchanged():
    out = column.add_toc(HEADS)
    assert out.index("class='toc'") < out.index("<h2 id='s1'>")
    assert out == column.add_toc(HEADS, after=0)


def test_toc_after_falls_back_when_short():
    few = "".join(f"<h2>見出し{i}</h2>\n" for i in range(1, 4))  # 見出しが少ない記事には目次を付けない（今までどおり）
    assert column.add_toc(few, after=1) == few
    out = column.add_toc(HEADS, after=9)  # 見出しの数より後ろを指したら、最初の見出しの前
    assert out.index("class='toc'") < out.index("<h2 id='s1'>")


# ---------- レースのあとの言い方 ----------
MD = ("## 配当\n\n2025年は波乱だった。\n\n## 2026年に向けて\n\n"
      "2026年のジャパンカップ（G1）は11月29日（日）、東京競馬場の芝2400mで行われる（3歳以上）。人気や枠、年齢ごとの成績は次の記事にまとめている。\n\n"
      "- [人気・枠順](/column/japan-cup-ninki-waku/)\n\n## 出典\n\n- JRA\n")


def test_kekka_after_rewrites_the_pre_race_section():
    out = column.kekka_after(MD, "2026")
    assert "## 2026年のレース\n" in out and "に向けて" not in out
    assert ("芝2400mで行われた（3歳以上）。結果と払戻は、このページの冒頭に載せている。"
            "人気や枠、年齢ごとの成績は次の記事にまとめている。") in out
    assert "## 配当\n\n2025年は波乱だった。" in out and out.endswith("## 出典\n\n- JRA\n")


def test_kekka_after_leaves_other_text():
    assert column.kekka_after(MD, "2027") == MD  # 年が違う
    plain = "## 配当\n\n来年も東京で行われる（予定）。\n\n## 出典\n"
    assert column.kekka_after(plain, "2026") == plain  # 節が無い
    other = "## 前書き\n\n毎年11月に行われる（東京）。\n\n" + MD
    assert "毎年11月に行われる（東京）。" in column.kekka_after(other, "2026")  # ほかの節の「行われる」は変えない


# ---------- 題名と説明文 ----------
def test_kekka_head():
    t, d = column.kekka_head(TITLE, DESC, RES, "2026")
    assert t == "ジャパンカップ2026の結果と払戻｜ジャパンカップ過去20年の結果一覧（2006〜2025年）"
    assert d.startswith("ジャパンカップ2026はアオ（2番人気）が勝った。2着アカ（1番人気）、3着キ（7番人気）。単勝450円、3連単23,450円。")
    assert d.endswith("配当をJRA公式の成績から一覧にした。") and "行われる" not in d


def test_kekka_head_without_payouts_or_popularity():
    res = dict(RES, pay={}, rows=[dict(r, pop=None) for r in RES["rows"]])
    t, d = column.kekka_head(TITLE, DESC, res, "2026")
    assert d.startswith("ジャパンカップ2026はアオが勝った。2着アカ、3着キ。ジャパンカップ（G1）")


def test_kekka_head_needs_this_years_result():
    assert column.kekka_head(TITLE, DESC, None, "2026") == (TITLE, DESC)


# ---------- 結果の箱の払戻 ----------
K = {"japan-cup": {2026: {"date": "20261129", "name": "ジャパンカップ", "grade": "G1", "venue": "東京", "course": "芝 2,400 メートル",
                          "rows": [{"fin": r["fin"], "num": r["num"], "frame": r["frame"], "name": r["name"], "pop": r["pop"], "jockey": r["jockey"]}
                                   for r in RES["rows"]],
                          "pay": {k: [list(v) for v in vs] for k, vs in RES["pay"].items()}}}}


def test_result_box_full_lists_every_bet_type():
    with weekly_state(today="20261130", K=K, guides={"japan-cup": "ジャパンカップ"}):
        weekly._B.link_horse = lambda n: n
        full = weekly.result_box("japan-cup", "2026", full=True)
        short = weekly.result_box("japan-cup", "2026")
    assert "単勝 450円、複勝 160円・120円・380円、馬連 620円、3連単 23,450円（61番人気）" in full
    assert "複勝" not in short and "単勝 450円、馬連 620円、3連単 23,450円（61番人気）" in short
    assert "id='result'" in full and "アオ（2番人気）が勝った" in full


def test_result_box_empty_before_the_race():
    with weekly_state(today="20261126", K={"japan-cup": {2026: dict(K["japan-cup"][2026], rows=[], pay={})}}, guides={"japan-cup": "ジャパンカップ"}):
        assert weekly.result_box("japan-cup", "2026", full=True) == ""


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))


# ---------- 特集の中に手で書いた「過去の結果」の記事（地方のレースなど。2026-12-03〜） ----------
TDT = {"series": "tdt2026", "kind": "kako-kekka", "race": "tokyo-daishoten", "year": "2026", "race_date": "20261229"}
MD_HAND = ("## 配当\n\n表。\n\n## 2026年に向けて\n\n"
           "2026年の東京大賞典（GI）は12月29日（火）、大井競馬場のダート2000mで行われる（3歳以上）。出走馬の発表とAI予想は次のページにまとめている。\n\n"
           "- [特集まとめ](/column/tokyo-daishoten2026-guide/)\n\n## 出典\n\n- 主催者\n")


def test_is_kekka_feature_article():
    with weekly_state():
        assert weekly.FEATURE_RACE.get("tdt2026") == "tokyo-daishoten"
        assert column.is_kekka(TDT)  # 特集の中の記事でも、その特集のレースの「過去の結果」なら同じ並べ方にする
        assert column.is_kekka({"series": "gdata", "kind": "kako-kekka", "race": "japan-cup"})
        assert not column.is_kekka(dict(TDT, race="arima-kinen"))  # 特集のレースと違う（書きまちがい）
        assert not column.is_kekka(dict(TDT, race=""))
        assert not column.is_kekka(dict(TDT, kind=""))  # 特集のふつうの記事
        assert not column.is_kekka({"series": "", "kind": "kako-kekka", "race": "tokyo-daishoten"})  # 特集にもデータ記事にも入っていない


def test_kekka_after_handwritten_section():
    out = column.kekka_after(MD_HAND, "2026")
    assert "## 2026年のレース\n" in out and "## 2026年に向けて" not in out
    assert ("大井競馬場のダート2000mで行われた（3歳以上）。結果と払戻は、このページの冒頭に載せている。"
            "出走馬の発表とAI予想は次のページにまとめている。") in out
    assert out.count("このページの冒頭に載せている") == 1
    assert out.startswith("## 配当\n\n表。\n\n") and out.endswith("## 出典\n\n- 主催者\n")


def test_kekka_after_same_output_for_gdata():
    out = column.kekka_after(MD, "2026")  # JRAの重賞データ記事の出力は、今までと1文字も変えない
    assert out == ("## 配当\n\n2025年は波乱だった。\n\n## 2026年のレース\n\n"
                   "2026年のジャパンカップ（G1）は11月29日（日）、東京競馬場の芝2400mで行われた（3歳以上）。"
                   "結果と払戻は、このページの冒頭に載せている。人気や枠、年齢ごとの成績は次の記事にまとめている。\n\n"
                   "- [人気・枠順](/column/japan-cup-ninki-waku/)\n\n## 出典\n\n- JRA\n")


def test_kekka_after_without_the_usual_sentence():
    md = "## 2026年に向けて\n\n今年は12月29日。\n\n## 出典\n"  # 「で行われる（」の文が無い節：見出しだけ直し、文は足さない
    out = column.kekka_after(md, "2026")
    assert out == "## 2026年のレース\n\n今年は12月29日。\n\n## 出典\n"
