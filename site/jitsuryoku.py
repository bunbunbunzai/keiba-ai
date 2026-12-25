"""AI予想の実力と限界（/limits/）・重賞の成績の数字（2026-12-11〜）。

このサイトにしか無い「全レースの予想と結果の記録」から、◎と1番人気の比較、AIの評価だけの1位と◎の比較、見送りにしたレース、
レースの種類ごと、重賞の成績を数える。ほかのモジュールを読み込まない（テストから軽く呼べるように）。テストは tests/test_jitsuryoku.py。
設計：docs/superpowers/specs/2026-12-11-dokuji-data-design.md

1レース分の形（site/build.py の jitsuryoku_rows が作る）：
  {"d": "YYYYMMDD", "jra": bool, "surface": "芝"|"ダ"|"", "grade": "G1"|"Jpn1"|"G3"|"重賞"|None, "skip": 見送りか,
   "honmei": ◎の馬番, "fin": {馬番: 着順の文字}, "pop": {馬番: 単勝の人気}|None, "scores": {馬番: AIの評価点},
   "stake": 購入額, "ret": 払戻}
"""
from __future__ import annotations

from typing import Iterable

G1_GRADES = ("G1", "Jpn1", "J・G1", "JpnI", "GI")  # 「G1」として数える格付け（中央・ダートグレード・障害）
DNF = ("中止", "競走中止", "失格")  # 走ったが着順の無いもの（3着以内ではない）


def pct(k: int, n: int) -> str:
    """割合の表記（成績ページと同じ、小数1けた）。0件は「―」。"""
    return f"{100 * k / n:.1f}%" if n else "―"


def roi(stake: int, ret: int) -> str:
    return f"{100 * ret / stake:.1f}%" if stake else "―"


def finish_of(row: dict):
    """結果の1行の着順。地方の結果は中止・失格の馬も着順が「-」なので、着差の欄を見て「中止」と読む（取消・除外は「-」のまま＝走っていない）。"""
    f = row.get("finish")
    if not str(f or "").strip().isdigit() and any(w in str(row.get("margin") or "") for w in DNF):
        return "中止"
    return f


def place(fin: dict, num) -> int | None:
    """その馬の着順。数字ならその数、中止・失格は 99（3着以内ではない）。取消・除外・取りやめなど走っていない・分からないときは None。
    結果の表に載っていない馬は、表に1〜3着があれば 99（JRA の初めのころの取り込みは5着までしか無い。成績の記録と同じく3着以内ではないと数える）。"""
    if num is None:
        return None
    d = fin or {}
    f = d.get(num)
    if f is None:
        f = d.get(str(num))
    if f is None and str(num).isdigit():
        f = d.get(int(num))
    if f is None:
        return 99 if {"1", "2", "3"} & {str(v).strip() for v in d.values()} else None
    f = str(f).strip()
    if f.isdigit():
        return int(f)
    return 99 if f in DNF else None


def fav_of(pop: dict | None):
    """1番人気の馬番（同じ人気が2頭なら馬番の小さいほう）。人気の記録が無ければ None。"""
    favs = sorted((int(k) for k, v in (pop or {}).items() if v == 1 and str(k).isdigit()))
    return favs[0] if favs else None


def ai_top(scores: dict) -> int | None:
    """AIの評価点が最も高い馬の馬番。1位が同点で2頭以上なら None（比べない）。"""
    vals = {int(k): v for k, v in (scores or {}).items() if v is not None and str(k).isdigit()}
    if not vals:
        return None
    best = max(vals.values())
    tops = [k for k, v in vals.items() if v == best]
    return tops[0] if len(tops) == 1 else None


def _box() -> dict:
    return {"n": 0, "hon_win": 0, "hon_top3": 0, "fav_win": 0, "fav_top3": 0, "same": 0,
            "diff": {"n": 0, "hon_win": 0, "hon_top3": 0, "fav_win": 0, "fav_top3": 0}}


def compare_favorite(rows: Iterable[dict]) -> dict:
    """◎と、同じレースの1番人気の着順を比べる（見送りは除く。◎と1番人気の着順がどちらも分かり、人気の記録があるレースだけ）。
    戻り値：{"all" | "jra" | "nar": {n, hon_win, hon_top3, fav_win, fav_top3, same（◎が1番人気）, diff（◎が1番人気でないレースだけの同じ数）}}"""
    out: dict[str, dict] = {}
    for r in rows:
        if r.get("skip"):
            continue
        fav = fav_of(r.get("pop"))
        hp, fp = place(r.get("fin"), r.get("honmei")), place(r.get("fin"), fav)
        if fav is None or hp is None or fp is None:
            continue
        same = str(r.get("honmei")) == str(fav)
        for key in ("all", "jra" if r.get("jra") else "nar"):
            b = out.setdefault(key, _box())
            for box in ((b,) if same else (b, b["diff"])):
                box["n"] += 1
                box["hon_win"] += hp == 1
                box["hon_top3"] += hp <= 3
                box["fav_win"] += fp == 1
                box["fav_top3"] += fp <= 3
            b["same"] += same
    return out


def compare_ai_top(rows: Iterable[dict]) -> dict:
    """AIの評価だけで選んだ1位（評価点1位）と、オッズを合わせて決めた◎の着順を、2頭が違ったレースで比べる（見送りは除く）。
    戻り値：{races（評価点1位が決まり、2頭の着順が分かるレース）, n（そのうち2頭が違ったレース）, ai_win, ai_top3, hon_win, hon_top3}"""
    c = {"races": 0, "n": 0, "ai_win": 0, "ai_top3": 0, "hon_win": 0, "hon_top3": 0}
    for r in rows:
        if r.get("skip"):
            continue
        top = ai_top(r.get("scores") or {})
        hp, ap = place(r.get("fin"), r.get("honmei")), place(r.get("fin"), top)
        if top is None or hp is None or ap is None:
            continue
        c["races"] += 1
        if str(top) == str(r.get("honmei")):
            continue
        c["n"] += 1
        c["ai_win"] += ap == 1
        c["ai_top3"] += ap <= 3
        c["hon_win"] += hp == 1
        c["hon_top3"] += hp <= 3
    return c


def skip_stats(rows: Iterable[dict]) -> dict:
    """見送りにしたレース（買い目なし）と、買い目を出したレースの◎の3着内。{"skip": {n, top3}, "bought": {n, top3}}"""
    out = {"skip": {"n": 0, "top3": 0}, "bought": {"n": 0, "top3": 0}}
    for r in rows:
        hp = place(r.get("fin"), r.get("honmei"))
        if hp is None:
            continue
        b = out["skip" if r.get("skip") else "bought"]
        b["n"] += 1
        b["top3"] += hp <= 3
    return out


SEGMENTS = (("中央・芝", lambda r: r.get("jra") and r.get("surface") == "芝"),
            ("中央・ダート", lambda r: r.get("jra") and r.get("surface") == "ダ"),
            ("地方", lambda r: not r.get("jra")),
            ("重賞", lambda r: bool(r.get("grade"))),
            ("重賞以外", lambda r: not r.get("grade")))


def _sum(rows: list[dict]) -> dict:
    n = top3 = win = st = rt = 0
    for r in rows:
        hp = place(r.get("fin"), r.get("honmei"))
        if hp is None:
            continue
        n += 1
        win += hp == 1
        top3 += hp <= 3
        st += int(r.get("stake") or 0)
        rt += int(r.get("ret") or 0)
    return {"n": n, "win": win, "top3": top3, "roi": roi(st, rt)}


def segments(rows: Iterable[dict]) -> list[tuple[str, dict]]:
    """レースの種類ごとの◎の成績と回収率（見送りは除く）。[(区分, {n, win, top3, roi})]。0件の区分も並べる。"""
    rs = [r for r in rows if not r.get("skip")]
    return [(lab, _sum([r for r in rs if f(r)])) for lab, f in SEGMENTS]


def graded_summary(rows: Iterable[dict]) -> dict:
    """重賞（見送りを除く）の◎の成績と回収率、G1（Jpn1・J・G1 を含む）のレース数と◎の3着内の回数。"""
    gr = [r for r in rows if r.get("grade") and not r.get("skip")]
    s = _sum(gr)
    g1 = _sum([r for r in gr if str(r.get("grade")) in G1_GRADES])
    return {**s, "g1_n": g1["n"], "g1_top3": g1["top3"]}


def column_vars(now_rows: Iterable[dict], all_rows: Iterable[dict], since: str) -> dict[str, str]:
    """コラムの本文に差し込む数字（{{jt:...}}。2026-12-13〜）。/limits/ と同じ数え方・同じ期間。
    now_rows：◎の決め方が今と同じ期間（since〈YYYYMMDD〉から）のレース。all_rows：全期間（見送りの数字に使う）。
    データが無くてもキーは必ず全部返す（本文に {{...}} がそのまま出ないように）。"""
    now_rows, all_rows = list(now_rows), list(all_rows)
    a = compare_favorite(now_rows).get("all") or _box()
    d = a["diff"]
    ai = compare_ai_top(now_rows)
    sk = skip_stats(all_rows)
    return {
        "jt:since": f"{int(since[4:6])}月{int(since[6:8])}日",
        "jt:fav_n": f"{a['n']:,}", "jt:hon_top3": pct(a["hon_top3"], a["n"]), "jt:fav_top3": pct(a["fav_top3"], a["n"]),
        "jt:same": pct(a["same"], a["n"]),
        "jt:diff_n": f"{d['n']:,}", "jt:diff_hon_top3": pct(d["hon_top3"], d["n"]), "jt:diff_fav_top3": pct(d["fav_top3"], d["n"]),
        "jt:ai_n": f"{ai['n']:,}", "jt:ai_top3": pct(ai["ai_top3"], ai["n"]), "jt:ai_hon_top3": pct(ai["hon_top3"], ai["n"]),
        "jt:skip_n": f"{sk['skip']['n']:,}", "jt:skip_top3": pct(sk["skip"]["top3"], sk["skip"]["n"]),
        "jt:bought_top3": pct(sk["bought"]["top3"], sk["bought"]["n"]),
    }
