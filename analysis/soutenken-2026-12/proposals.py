"""予想の総点検（2026-12-24）：予想の型の直し案を、11/11〜12/24 の実際のレースに当てはめて比べる。

  python analysis/soutenken-2026-12/proposals.py
予想したときに残したオッズ（blend.odds）とAIの評価点だけを使う（発走後に分かることは使わない）。係数は前半（11/11〜12/3）だけで決め、後半（12/4〜12/24）で確かめる。
くらべる相手は「今の型」：12/26からの決まり（自信度A・Bは3連複◎→〇▲→〇▲△、Cはワイド◎-〇、割れたら買わない）。
"""
from __future__ import annotations

import math
import sys

import numpy as np
import pandas as pd

from build_table import BL, BT, ROOT, SC, fly, ints, load, pay_table, rank, settle

OUT = ROOT / "analysis/soutenken-2026-12/tables"
MID = "20261203"
rng = np.random.default_rng(1224)


def read():
    R = pd.read_csv(OUT.parent / "races.csv", dtype={"開催日": str}, low_memory=False)
    out = []
    for r in R[(R["開催日"] >= "20261111") & (R["自信度"] != "見送り")].itertuples():
        p = load(ROOT / "predictions" / r.開催日 / f"{r.race_id}.json")
        b = p.get("blend") or {}
        od = {int(k): float(v) for k, v in (b.get("odds") or {}).items()}
        res = load(ROOT / "data/results" / r.開催日 / f"{p.get('results_key') or r.race_id}.json")
        gone = {int(x) for x in SC.scratched(res.get("rows") or [])} | {int(x) for x in (res.get("payouts") or {}).get("_refund", [])}
        sc = {int(h["number"]): h.get("score") for h in p["horses"] if h.get("number") is not None}
        if not od or b.get("kind") != "オッズ込み":
            continue
        top = [n for f, n in SC.placings(res.get("rows") or [])][:3]
        pay = pay_table(res)
        if not top and pay.get("3連単"):  # 着順の表が空のレースは3連単の払戻から
            top = ints(next(iter(pay["3連単"])).split("-"))
        out.append({"id": r.race_id, "d": r.開催日, "first": r.開催日 <= MID, "banei": r.競馬場 == "帯広", "jra": r.主催 == "中央", "od": od, "sc": sc, "ai": b["ai_marks"], "marks": p["marks"], "conf": p["confidence"],
                    "pay": pay, "gone": gone, "top": top, "win": {int(x) for x in pay.get("単勝", {})}})
    return out


def probs(x, a, b):
    nums = [n for n in x["od"] if n in x["sc"]]
    s = [float(x["sc"][n]) for n in nums if x["sc"][n] is not None]
    mean = sum(s) / len(s)
    tot = sum(1 / x["od"][n] for n in nums)
    u = {n: a * math.log(1 / x["od"][n] / tot) + b * ((x["sc"][n] if x["sc"][n] is not None else mean) - mean) for n in nums}
    m = max(u.values())
    e = {n: math.exp(v - m) for n, v in u.items()}
    z = sum(e.values())
    return {n: v / z for n, v in e.items()}


def loglik(X, a, b, k=1):
    """1〜k着の順番のあてはまり（1レースあたり）。"""
    t = n = 0
    for x in X:
        p = probs(x, a, b)
        rest = 1.0
        for h in x["top"][:k]:
            if h not in p or rest <= 1e-9:
                break
            t += math.log(p[h] / rest)
            rest -= p[h]
        n += 1
    return t / n


def make(x, a=BL.COEF_MKT, b=BL.COEF_SCORE, order=False, banei3=False):
    """印・自信度・割れたかを付け直す。order=True は〇以下も計算上の勝率の順にする（印の数は変えない）。"""
    p = probs(x, a, b)
    ai = ints(x["ai"].get("◎"))[0]
    new = max(p, key=lambda n: (p[n], n == ai))
    m = BL.rotate(x["ai"], new)
    if order:
        cnt = {k: len(ints(m.get(k))) for k in ("〇", "▲", "△", "☆")}
        q = [n for n in sorted(p, key=lambda n: -p[n]) if n != new]
        m = {"◎": new}
        for k, c in cnt.items():
            m[k], q = q[:c], q[c:]
    if banei3 and x["banei"]:
        used = {n for k in m for n in ints(m[k])}
        d = ints(m.get("△"))
        d += [n for n in sorted(p, key=lambda n: -p[n]) if n not in used][:max(0, 2 - len(d))]
        m = dict(m, **{"△": d})
    return m, BL.conf_of(p[new]), ai != new and ai in x["od"], p


def buy(x, m, conf, split, skip3=False, kind="mix", nosplit=False):
    if split and not nosplit:
        return None
    h = ints(m["◎"])[0]
    if skip3 and rank(x["od"]).get(h, 99) >= 3:
        return None
    g = lambda k: [n for n in ints(m.get(k)) if n in x["od"] and n != h]  # noqa: E731
    o, t, d = g("〇"), g("▲"), g("△")
    if kind == "mix" and conf in "AB":
        c = fly(h, o + t, o + t + d)
        if c:
            return settle("3連複", c, x["pay"], x["gone"])
    q = (o + t)[:1]
    return settle("ワイド", [tuple(sorted((h, q[0])))], x["pay"], x["gone"]) if q else None


def summ(v):
    v = [a for a in v if a]
    s, p = np.array([a[0] for a in v], float), np.array([a[1] for a in v], float)
    return {"買うレース": len(v), "的中率": 100 * (p > 0).mean(), "回収率": (100 * p / s).mean(), "大当たり3件を除く": np.sort(100 * p / s)[:-3].mean(), "1点100円の回収率": 100 * p.sum() / s.sum(), "1レースの購入額": s.mean()}


def diff(A, B, B_=2000):
    """回収率の差（B−A）と95%の範囲。同じレースをまとめて引き直す。"""
    a = np.array([x[1] / x[0] if x else np.nan for x in A]) * 100
    b = np.array([x[1] / x[0] if x else np.nan for x in B]) * 100
    n = len(a)
    z = []
    for _ in range(B_):
        i = rng.integers(0, n, n)
        z.append(np.nanmean(b[i]) - np.nanmean(a[i]))
    return np.nanmean(b) - np.nanmean(a), *np.percentile(z, [2.5, 97.5])


def main():
    pd.set_option("display.width", 250, "display.unicode.east_asian_width", True)
    X = read()
    F, S = [x for x in X if x["first"]], [x for x in X if not x["first"]]
    print("レース", len(X), len(F), len(S))
    same = sum(make(x)[0]["◎"] == ints(x["marks"]["◎"])[0] for x in X)
    print("今の係数で◎を付け直して、出した◎と同じ", same, "／", len(X))
    # 前半だけで係数を決める
    grid = [(a, b) for a in (0, .4, .5, .58, .7, .8, .9, 1.0, 1.1, 1.2) for b in (0, .03, .05, .07, .09, .12, .15, .17)]
    rows = [{"オッズの重み": a, "評価点の重み": b, "前半1着": loglik(F, a, b), "後半1着": loglik(S, a, b), "前半1〜3着": loglik(F, a, b, 3), "後半1〜3着": loglik(S, a, b, 3)} for a, b in grid]
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "7_omomi.csv", index=False, encoding="utf-8-sig")
    print(t.sort_values("前半1着", ascending=False).head(5).round(4).to_string(index=False))
    print(t.sort_values("前半1〜3着", ascending=False).head(5).round(4).to_string(index=False))
    print(t[(t["オッズの重み"] == .58) & (t["評価点の重み"] == .09)].round(4).to_string(index=False))
    b1 = t.sort_values("前半1着", ascending=False).iloc[0]
    ba, bb = float(b1.iloc[0]), float(b1.iloc[1])

    V = {"今の型": {}, "◎が予想時3番人気以下は買わない": {"skip3": True}, "オッズの重み0.8": {"a": .8}, "オッズの重み1.0": {"a": 1.0}, f"前半で決めた重み（{ba}・{bb}）": {"a": ba, "b": bb},
         "〇以下も計算上の勝率の順": {"order": True}, "〇以下も計算順＋3番人気以下は買わない": {"order": True, "skip3": True}, "重み0.8＋〇以下も計算順": {"a": .8, "order": True},
         "ばんえいは△を2頭に": {"banei3": True}, "ワイドだけ（12/12〜12/25の型）": {"kind": "wide"}, "ワイドだけ＋3番人気以下は買わない": {"kind": "wide", "skip3": True}, "ワイドだけ＋〇以下も計算順": {"kind": "wide", "order": True}, "ワイドだけ＋計算順＋3番人気以下は買わない": {"kind": "wide", "order": True, "skip3": True},
         "割れても買う": {"nosplit": True}}
    rows, base = [], {}
    for nm, o in V.items():
        mo = {k: v for k, v in o.items() if k in ("a", "b", "order", "banei3")}
        bo = {k: v for k, v in o.items() if k in ("skip3", "kind", "nosplit")}
        for lab, Y in (("11/11〜", X), ("前半", F), ("後半", S)):
            ms = [make(x, **mo) for x in Y]
            res = [buy(x, m, c, sp, **bo) for x, (m, c, sp, _) in zip(Y, ms)]
            base.setdefault(lab, res)
            hn = [ints(m["◎"])[0] for m, *_ in ms]
            ok = [(x, h, m) for x, h, (m, *_) in zip(Y, hn, ms) if h not in x["gone"]]
            dd = diff(base[lab], res) if nm != "今の型" else (0, 0, 0)
            rows.append({"直し方": nm, "期間": lab, **summ(res), "今の型との差": dd[0], "差の下限": dd[1], "差の上限": dd[2],
                         "◎の勝率": 100 * np.mean([h in x["win"] for x, h, _ in ok]), "◎の3着内率": 100 * np.mean([h in x["top"] for x, h, _ in ok]),
                         "◎の複勝回収率": np.mean([x["pay"].get("複勝", {}).get(str(h), 0) for x, h, _ in ok]),
                         "印のどれかが勝つ率": 100 * np.mean([bool({n for k in m for n in ints(m[k])} & x["win"]) for x, _, m in ok]),
                         "3着以内の馬に印がある数": np.mean([len({n for k in m for n in ints(m[k])} & set(x["top"])) for x, _, m in ok]),
                         "自信度Aの割合": 100 * np.mean([c == "A" for _, c, *_ in ms]), "自信度Bの割合": 100 * np.mean([c == "B" for _, c, *_ in ms])})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "7_naoshi_an.csv", index=False, encoding="utf-8-sig")
    for lab in ("11/11〜", "前半", "後半"):
        print(f"\n## {lab}")
        print(t[t["期間"] == lab].drop(columns="期間").round(1).to_string(index=False))
    # 印ごとの3着内率（〇以下の並べ方のちがい）
    rows = []
    for nm, o in (("今の付け方", {}), ("〇以下も計算上の勝率の順", {"order": True})):
        for lab, Y in (("11/11〜", X), ("前半", F), ("後半", S)):
            for k in "◎〇▲△☆":
                z = [(x, n) for x in Y for n in ints(make(x, **o)[0].get(k)) if n not in x["gone"]]
                rows.append({"付け方": nm, "期間": lab, "印": k, "頭数": len(z), "勝率": 100 * np.mean([n in x["win"] for x, n in z]), "3着内率": 100 * np.mean([n in x["top"] for x, n in z]), "複勝回収率": np.mean([x["pay"].get("複勝", {}).get(str(n), 0) for x, n in z])})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "7_shirushi_junban.csv", index=False, encoding="utf-8-sig")
    print(t.round(1).to_string(index=False))


if __name__ == "__main__":
    main()
