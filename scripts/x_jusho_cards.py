"""重賞の過去データの記事（columns/<レース>-kako-kekka.md）から、Xの予約投稿に付ける表（予定表の "cards"）を作る。

数字は記事の表をそのまま数える。文章は予定表に人が書く。
使い方: python scripts/x_jusho_cards.py nakayama-kimpai [...]   → JSON を出す
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

COLS = Path(__file__).resolve().parent.parent / "columns"


def tables(slug: str) -> dict:
    """記事の表を {見出し: [[セル,...],...]} にする（列名と区切りの行は除く）。"""
    out, head = {}, ""
    for ln in (COLS / f"{slug}-kako-kekka.md").read_text(encoding="utf-8").splitlines():
        if ln.startswith("## "):
            head = ln[3:]
        elif ln.startswith("|") and not ln.startswith("|---") and not ln.startswith("| 年 "):
            out.setdefault(head, []).append([c.strip() for c in ln.strip("|").split("|")])
    return out


def races(slug: str) -> list[dict]:
    """新しい年から順に、1年1件。"""
    t = tables(slug)
    top = next(v for k, v in t.items() if k.startswith("勝ち馬と2着"))
    det = {r[0]: r for r in t["勝ち馬の詳細"]}
    pay = {r[0]: r for r in t["配当"]}
    out = []
    for r in top:
        names = [re.match(r"(.+)（(\d+)）", c).groups() for c in r[1:4]]
        d, p = det[r[0]], pay[r[0]]
        out.append({"year": r[0], "top3": names, "horse": names[0][0], "pop": int(names[0][1]),
                    "sex": d[2][:-1], "age": int(re.search(r"\d+", d[2]).group()), "waku": int(d[3][0]),
                    "jockey": d[4], "course": d[6], "win": p[1], "tri": p[4]})
    return out


def _count(vals, labels) -> tuple[list, list]:
    c = Counter(vals)
    rows = [[lb, f"{c[lb]}勝"] for lb in labels]
    m = max(c.values())
    return rows, [i for i, lb in enumerate(labels) if c[lb] == m]


def pop_band(p: int) -> str:
    return "1番人気" if p == 1 else "2〜3番人気" if p <= 3 else "4〜5番人気" if p <= 5 else "6〜9番人気" if p <= 9 else "10番人気以下"


def cards(slug: str, name: str, art: str) -> dict:
    rs = races(slug)
    ten = rs[:10]
    span = f"{ten[-1]['year']}〜{ten[0]['year']}年"
    span20 = f"{rs[-1]['year']}〜{rs[0]['year']}年の{len(rs)}回"
    yen = lambda s: int(s.replace(",", "").rstrip("円"))
    out = {"kachi": {"title": f"{name} 過去10年の勝ち馬", "sub": span, "cols": ["年", "馬", "人気", "単勝"],
                     "rows": [[r["year"], r["horse"], f"{r['pop']}番人気", r["win"]] for r in ten],
                     "hot": [i for i, r in enumerate(ten) if r["pop"] == 1]},
           "tri": {"title": f"{name} 3連単の配当", "sub": span, "cols": ["年", "勝ち馬", "人気", "3連単"],
                   "rows": [[r["year"], r["horse"], f"{r['pop']}番人気", r["tri"]] for r in ten],
                   "hot": [i for i, r in enumerate(ten) if yen(r["tri"]) >= 100000]}}
    rows, hot = _count([pop_band(r["pop"]) for r in rs], ["1番人気", "2〜3番人気", "4〜5番人気", "6〜9番人気", "10番人気以下"])
    out["ninki"] = {"title": f"{name} 勝ち馬の人気", "sub": span20, "cols": ["単勝の人気", "勝ち数"], "rows": rows, "hot": hot}
    rows, hot = _count([f"{r['waku']}枠" for r in rs], [f"{i}枠" for i in range(1, 9)])
    out["waku"] = {"title": f"{name} 勝ち馬の枠", "sub": span20, "cols": ["枠", "勝ち数"], "rows": rows, "hot": hot}
    rows, hot = _count([f"{min(r['age'], 8)}歳" + ("以上" if r["age"] >= 8 else "") for r in rs], ["4歳", "5歳", "6歳", "7歳", "8歳以上"])
    out["nenrei"] = {"title": f"{name} 勝ち馬の年齢", "sub": span20, "cols": ["年齢", "勝ち数"], "rows": rows, "hot": hot}
    for c in out.values():
        c.update(note="", art=art)
    return out


if __name__ == "__main__":
    print(json.dumps({s: cards(s, s, "") for s in sys.argv[1:]}, ensure_ascii=False, indent=1))
