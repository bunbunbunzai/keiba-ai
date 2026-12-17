"""WIN5・トリプル馬単（複数のレースをまとめて当てる馬券）の買い目を、予算の中で組む。副作用なし。

決まり（docs/superpowers/specs/2026-12-17-win5-triple-design.md）：
- **買い目の合計は必ず1万円以内**（MAX_YEN）。型は「約1,000円」「1万円まで」の2つ（PLANS）。
- WIN5 は1点100円。トリプル馬単は1点50円で計算する（発売は50円から10円単位）。
- 各レースの「勝つ見込み」（予想の adj_pct。無ければ評価点から作る）を使い、全レース1つから始めて、
  「1つ足したときに全部当たる見込みがいちばん伸びるレース」に1つずつ足す。点数の上限を超える手は打たない。

使うところ：site/build.py（/win5/・/triple/）。テスト：tests/test_juushou.py
"""
from __future__ import annotations

from datetime import datetime, timedelta

MAX_YEN = 10000
PLANS = ((1000, "約1,000円"), (MAX_YEN, "1万円まで"))  # (予算の上限, 呼び名)
WIN5_UNIT = 100
TRIPLE_UNIT = 50
TRIPLE_VENUES = ("大井", "川崎", "船橋", "浦和", "門別")  # 南関東4競馬場公式の案内による発売場
TRIPLE_LEGS = 3
SOLID, SPLIT = 0.40, 0.25  # ◎の勝つ見込み：これ以上「堅い」／これ未満「割れそう」


def max_points(budget: int, unit: int) -> int:
    """その予算で買える点数の上限（1万円を超える予算は1万円として扱う）。"""
    return max(0, min(int(budget), MAX_YEN) // unit)


def probs(pred: dict | None) -> dict[int, float]:
    """予想 → {馬番: 勝つ見込み（合計1）}。全頭に adj_pct があればそれを、無ければ評価点（score）の3乗の比を使う。
    組めない（馬が2頭未満・数字が無い）ときは空。"""
    hs = [h for h in (pred or {}).get("horses") or [] if h.get("number") is not None]
    if len(hs) < 2:
        return {}
    if all(isinstance(h.get("adj_pct"), (int, float)) for h in hs):
        w = {int(h["number"]): max(float(h["adj_pct"]), 0.0) for h in hs}
    else:
        w = {int(h["number"]): max(float(h.get("score") or 0), 0.0) ** 3 for h in hs}
    tot = sum(w.values())
    return {n: v / tot for n, v in w.items()} if tot > 0 else {}


def feel(p: float | None) -> str:
    """◎の勝つ見込み → 見立ての言葉。"""
    if p is None:
        return ""
    return "堅い" if p >= SOLID else "割れそう" if p < SPLIT else "ふつう"


def _grow(cands: list[list[tuple]], cap: int) -> list[int] | None:
    """cands：レースごとの候補 [(選ぶもの, 見込み)]（見込みの高い順）。各レースで上から何個取るかを返す。
    全レース1個から始め、全部当たる見込みがいちばん伸びるレースに1個ずつ足す。個数の積は cap を超えない。"""
    if not cands or any(not c for c in cands) or cap < 1:
        return None
    k = [1] * len(cands)
    got = [c[0][1] for c in cands]
    if any(g <= 0 for g in got):
        return None
    while True:
        total = 1
        for x in k:
            total *= x
        best, best_gain = None, 1.0
        for i, c in enumerate(cands):
            if k[i] >= len(c) or c[k[i]][1] <= 0 or total // k[i] * (k[i] + 1) > cap:
                continue
            gain = (got[i] + c[k[i]][1]) / got[i]
            if gain > best_gain:
                best, best_gain = i, gain
        if best is None:
            return k
        got[best] += cands[best][k[best]][1]
        k[best] += 1


def win5_plan(legs: list[dict[int, float]], cap: int) -> list[list[int]] | None:
    """各レースの {馬番: 見込み} → レースごとに選ぶ馬番（見込みの高い順）。どれかのレースが組めなければ None。"""
    cands = [sorted(pr.items(), key=lambda x: (-x[1], x[0])) for pr in legs]
    k = _grow(cands, cap)
    return None if k is None else [[n for n, _ in c[:x]] for c, x in zip(cands, k)]


def pair_probs(pr: dict[int, float]) -> list[tuple[tuple[int, int], float]]:
    """馬単の組み合わせ（1着→2着）と見込み。高い順。2着の見込みは「1着馬を除いた残りの中での比」。"""
    out = []
    for a, pa in pr.items():
        if pa <= 0 or pa >= 1:
            continue
        for b, pb in pr.items():
            if b != a and pb > 0:
                out.append(((a, b), pa * pb / (1 - pa)))
    out.sort(key=lambda x: (-x[1], x[0]))
    return out


def triple_plan(legs: list[dict[int, float]], cap: int) -> list[list[tuple[int, int]]] | None:
    """各レースの {馬番: 見込み} → レースごとに選ぶ馬単（1着, 2着）。どれかのレースが組めなければ None。"""
    cands = [pair_probs(pr) for pr in legs]
    k = _grow(cands, cap)
    return None if k is None else [[c for c, _ in cs[:x]] for cs, x in zip(cands, k)]


def points(plan: list[list]) -> int:
    n = 1
    for leg in plan:
        n *= len(leg)
    return n


def yen(plan: list[list], unit: int) -> int:
    return points(plan) * unit


def chance(plan: list[list], legs: list[dict[int, float]], pairs: bool = False) -> float:
    """AIの見立てどおりなら、この買い目が全部当たる見込み（0〜1）。"""
    out = 1.0
    for sel, pr in zip(plan, legs):
        if pairs:
            pp = dict(pair_probs(pr))
            out *= sum(pp.get(tuple(x), 0.0) for x in sel)
        else:
            out *= sum(pr.get(x, 0.0) for x in sel)
    return out


def triple_targets(cards: list[dict]) -> dict[str, dict]:
    """その日の出馬表 → {競馬場: {"legs": [対象の出馬表×3（発走順）], "close": "HH:MM"（無ければ ""）}}。
    対象は発売場（TRIPLE_VENUES）の、最終レースからさかのぼる3レース。締め切りは最初の対象レースの発走5分前。
    その日のレースが3つ未満の場は対象にしない。"""
    by: dict[str, dict[int, dict]] = {}
    for c in cards or []:
        v = c.get("venue")
        try:
            no = int(c.get("race_no"))
        except (TypeError, ValueError):
            continue
        if v in TRIPLE_VENUES:
            by.setdefault(v, {})[no] = c
    out = {}
    for v in TRIPLE_VENUES:
        races = by.get(v) or {}
        if len(races) < TRIPLE_LEGS:
            continue
        legs = [races[n] for n in sorted(races)[-TRIPLE_LEGS:]]
        close = ""
        try:
            close = (datetime.strptime(str(legs[0].get("post_time") or ""), "%H:%M") - timedelta(minutes=5)).strftime("%H:%M")
        except ValueError:
            pass
        out[v] = {"legs": legs, "close": close}
    return out
