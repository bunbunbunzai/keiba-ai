"""東京大賞典「過去10年の結果と配当」の記事（columns/tokyo-daishoten-kako-kekka.md）の検査。

地方のレースは JRA の成績（data/graded_hist）に無いので、この記事は手で書いている（数字の出どころは記事の「出典」）。
手で書いた表と、その下の文（1番人気が4頭、3連単の最高は…）が食い違わないことを確かめる。
年を足したり数字を直したりしたときに、文のほうを直し忘れると落ちる。

実行: python -m pytest tests/test_tdt_kako.py -q
"""
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
sys.path.insert(0, str(ROOT / "site"))

import column  # noqa: E402
from graded_cols import man  # noqa: E402

ART = ROOT / "columns" / "tokyo-daishoten-kako-kekka.md"
YEARS = [str(y) for y in range(2025, 2015, -1)]


def art() -> dict:
    return column.parse(ART)


def table(body: str, head: str) -> list[list[str]]:
    """見出し head（前方一致）の節にある最初の表の、データの行（見出しの行と区切りの行は除く）。"""
    m = re.search(rf"(?m)^## {re.escape(head)}.*$", body)
    assert m, f"見出しが無い: {head}"
    rows = []
    for line in body[m.end():].split("\n## ")[0].splitlines():
        if line.startswith("|"):
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
        elif rows:
            break
    return rows[2:]


def yen(s: str) -> int:
    return int(re.sub(r"[^\d]", "", s))


def top3(body: str) -> dict[str, list[tuple[str, int]]]:
    out = {}
    for r in table(body, "勝ち馬と2着・3着"):
        out[r[0]] = [(re.match(r"(.+)（(\d+)）$", c).group(1), int(re.match(r"(.+)（(\d+)）$", c).group(2))) for c in r[1:4]]
    return out


def test_front_matter():
    c = art()
    assert (c["series"], c["kind"], c["race"], str(c["year"]), str(c["race_date"])) == ("tdt2026", "kako-kekka", "tokyo-daishoten", "2026", "20261229")
    assert c["draft"] is False and column.is_kekka(c)
    assert c["lead"].endswith("大井競馬場のダート2000mで行われる（3歳以上）。")  # レース後に「行われた」へ読み替える文


def test_three_tables_cover_the_same_ten_years():
    b = art()["body"]
    for head in ("勝ち馬と2着・3着", "配当", "勝ち馬の詳細"):
        assert [r[0] for r in table(b, head)] == YEARS, head


def test_winner_is_the_same_in_both_tables():
    b = art()["body"]
    t3 = top3(b)
    for r in table(b, "勝ち馬の詳細"):
        assert r[1] == t3[r[0]][0][0], r[0]


def test_popularity_sentences_match_the_table():
    c = art()
    b, t3 = c["body"], top3(c["body"])
    wins = Counter(v[0][1] for v in t3.values())
    want = "、".join(f"{p}番人気が{n}頭" for p, n in sorted(wins.items()))
    assert f"- **人気**：{want}\n" in b
    fav = Counter(next((i + 1 for i, (_, p) in enumerate(v) if p == 1), 0) for v in t3.values())
    assert f"1着{fav[1]}回・2着{fav[2]}回・3着{fav[3]}回・着外{fav[0]}回" in b
    assert f"1番人気が{wins[1]}頭、2番人気が{wins[2]}頭、3番人気が{wins[3]}頭" in c["lead"]
    assert f"1番人気は10回のうち{10 - fav[0]}回、3着以内に入った" in c["lead"]


def test_payout_sentences_match_the_table():
    c = art()
    b = c["body"]
    rows = {r[0]: [yen(x) for x in r[1:5]] for r in table(b, "配当")}  # 単勝・馬複・3連複・3連単
    tri = {y: v[3] for y, v in rows.items()}
    hi, lo = max(tri, key=tri.get), min(tri, key=tri.get)
    over = sum(1 for v in tri.values() if v > 10000)
    assert (f"3連単の最高は{hi}年の{man(tri[hi])}、最低は{lo}年の{man(tri[lo])}。"
            f"真ん中の値（中央値）は{man(int(median(tri.values())))}で、1万円を超えたのは10回中{over}回だった。") in b
    cheap = "・".join(y for y in sorted(rows) if rows[y][2] < rows[y][1])
    assert f"（{cheap}年）は、3連複の配当が馬複を下回った" in b
    assert f"{man(tri[lo])}（{lo}年）から{man(tri[hi])}（{hi}年）まで" in c["lead"]
    assert f"10回のうち{10 - over}回は1万円に届かなかった" in c["lead"]
    win = {y: v[0] for y, v in rows.items()}
    wh = max(win, key=win.get)
    assert f"単勝の最高は{wh}年の{man(win[wh])}" in b


def test_age_and_origin_sentences_match_the_table():
    b = art()["body"]
    det = table(b, "勝ち馬の詳細")  # 年・勝ち馬・性齢・所属・騎手・勝ち時計・馬場
    ages = Counter(int(re.search(r"\d+", r[2]).group()) for r in det)
    assert "- **年齢**：" + "、".join(f"{a}歳{n}頭" for a, n in sorted(ages.items())) + "\n" in b
    jra = sum(1 for r in det if r[3] == "JRA")
    assert f"JRAの馬が{jra}頭、地方競馬の馬が{10 - jra}頭" in b
    jk = Counter(r[4] for r in det).most_common(1)[0]
    assert f"{jk[0]}騎手が{jk[1]}勝" in b


def test_section_for_this_year_can_be_rewritten_after_the_race():
    b = art()["body"]
    out = column.kekka_after(b, "2026")
    assert "## 2026年のレース\n" in out and "で行われた（3歳以上）。結果と払戻は、このページの冒頭に載せている。" in out
    assert "## 出典\n" in b and "馬券は20歳から" in b
