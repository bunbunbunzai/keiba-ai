"""東京大賞典2026の特集に足した記事（2026-12-20）：頭書き・Googleにだけ載せない設定・特集まとめからの案内。"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "site"))
import column  # noqa: E402

NEW = ["tokyo-daishoten2026-shusso-yotei", "tokyo-daishoten2026-zensen", "tokyo-daishoten2026-forever-young",
       "tokyo-daishoten2026-chiho-uma", "tokyo-daishoten2026-baken-kaikata", "tokyo-daishoten-rekishi-jinx"]


def _col(slug):
    return column.parse(ROOT / "columns" / f"{slug}.md")


def test_new_articles_are_feature_and_hidden_from_google():
    for s in NEW:
        c = _col(s)
        assert c["series"] == "tdt2026", s
        assert not c["draft"], s
        assert column._hidden_flag(c), s  # google: off（Bing・AI・サイト内には出す）
        assert "20歳" in c["body"], s
        assert "## 出典" in c["body"], s


def test_guide_links_every_new_article():
    body = (ROOT / "columns" / "tokyo-daishoten2026-guide.md").read_text(encoding="utf-8")
    for s in NEW:
        assert f"/column/{s}/" in body, s


def test_shusso_yotei_has_16_selected_horses():
    body = _col("tokyo-daishoten2026-shusso-yotei")["body"]
    sec = body.split("## 出走予定の16頭と前走")[1].split("\n## ")[0]
    rows = [l for l in sec.splitlines() if l.startswith("| ") and not l.startswith("| 馬名") and not l.startswith("|---")]
    assert len(rows) == 16
    assert sum("JRA" in r.split("|")[2] for r in rows) == 7


def test_rekishi_table_27_years_and_counts_match_text():
    body = _col("tokyo-daishoten-rekishi-jinx")["body"]
    rows = re.findall(r"^\| (\d{4}) \| (\S+) \| (\D+)(\d) \| (\S+) \|", body, re.M)
    assert [int(r[0]) for r in rows] == list(range(2025, 1998, -1))
    ages = [int(r[3]) for r in rows]
    assert (ages.count(3), ages.count(4), ages.count(5), ages.count(6), ages.count(7)) == (4, 8, 7, 6, 2)
    assert sum(r[2] == "牝" for r in rows) == 1
    assert sum(r[4] != "JRA" for r in rows) == 4
    repeat = [rows[i][0] for i in range(len(rows) - 1) if rows[i][1] == rows[i + 1][1]]
    assert sorted(repeat) == ["2005", "2011", "2014", "2019", "2020", "2021", "2023"]
