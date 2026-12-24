"""予想の総点検（2026-12-24）：直し案の追加の確かめ。python analysis/soutenken-2026-12/extra_checks.py
1) 今の型を条件ごとに分けた回収率（前半で悪い条件は後半も悪いか） 2) 3連複の点数を変えた型 3) 「◎が3番人気以下は買わない」を、案を見つけるのに使っていない 10/26〜11/10 で試す
4) 無印にした上位人気馬の成績（前半・後半） 5) ばんえい
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import analyze as A
import proposals as P
from build_table import BL, BT, ROOT, SC, fly, ints, load, pay_table, rank, settle

OUT = A.OUT


def main():
    pd.set_option("display.width", 250, "display.unicode.east_asian_width", True, "display.max_rows", 400)
    r, k, h = A.load()
    n = "型：今（12/26〜）"
    k["x"] = 100 * k[f"{n}|払戻"] / k[f"{n}|購入"]
    d = r[r["買う"] & r["今の決め方"]].merge(k[["race_id", "x"]], on="race_id")
    d = d[d.x.notna()]
    rows = []
    for dim in ["主催", "競馬場", "芝ダート", "距離帯", "頭数帯", "クラス", "馬場（種類別）", "◎の人気（予想時）", "◎のオッズ（予想時）", "自信度"]:
        for v, g in d.groupby(dim):
            if len(g) >= 50:
                lo, hi = A.boot(g.x)
                rows.append({"条件": dim, "区分": v, "レース": len(g), "的中率": 100 * (g.x > 0).mean(), "回収率": g.x.mean(), "下限": lo, "上限": hi, "前半": g.x[g["半分"] == "前半"].mean(), "後半": g.x[g["半分"] == "後半"].mean(), "判定": "" if len(g) >= 100 else "まだ言い切れない"})
    t = A.save("8_joken_ima_no_kata", rows)
    print(t.round(1).to_string(index=False))
    q = t[~t["条件"].isin(["自信度"]) & (t["レース"] >= 100)]
    print("前半と後半の順位の近さ", round(q["前半"].rank().corr(q["後半"].rank()), 2), len(q))

    X = P.read()
    F, S = [x for x in X if x["first"]], [x for x in X if not x["first"]]

    def forms(x, m):
        g = lambda kk: [a for a in ints(m.get(kk)) if a in x["od"]]  # noqa: E731
        hh = g("◎")[0]
        return hh, g("〇"), g("▲"), g("△")

    def trio(kind, confs="AB"):
        def f(x):
            m, c, sp, _ = P.make(x)
            if sp:
                return None
            hh, o, t_, dl = forms(x, m)
            cs = []
            if c in confs:
                cs = {"5点": fly(hh, o + t_, o + t_ + dl), "◎〇から▲△へ": fly(hh, o, t_ + dl), "1点": fly(hh, o, t_)}[kind]
            if cs:
                return settle("3連複", cs, x["pay"], x["gone"])
            y = (o + t_)[:1]
            return settle("ワイド", [tuple(sorted((hh, y[0])))], x["pay"], x["gone"]) if y else None
        return f
    rows = []
    V = {"今の型（A・Bは3連複5点）": trio("5点"), "3連複はAだけ": trio("5点", "A"), "3連複はBだけ": trio("5点", "B"), "A・Bは◎〇から▲△への3点": trio("◎〇から▲△へ"), "A・Bは◎〇▲の1点": trio("1点")}
    for lab, Y in (("11/11〜", X), ("前半", F), ("後半", S)):
        base = [V["今の型（A・Bは3連複5点）"](x) for x in Y]
        for nm, f in V.items():
            res = [f(x) for x in Y]
            dd = P.diff(base, res, 1000)
            rows.append({"期間": lab, "型": nm, **P.summ(res), "差": dd[0], "差の下限": dd[1], "差の上限": dd[2]})
    print(A.save("8_tensu", rows).round(1).to_string(index=False))

    # 直し案1〜3を並べる（報告に使う表）
    def plan(form, skip3=False, banei3=False):
        def f(x):
            m, c, sp, _ = P.make(x, banei3=banei3)
            hh, o, t_, dl = forms(x, m)
            if sp or (skip3 and rank(x["od"]).get(hh, 99) >= 3):
                return None
            cs = (fly(hh, o + t_, o + t_ + dl) if form == 5 else fly(hh, o, t_ + dl)) if c in "AB" else []
            if cs:
                return settle("3連複", cs, x["pay"], x["gone"])
            y = (o + t_)[:1]
            return settle("ワイド", [tuple(sorted((hh, y[0])))], x["pay"], x["gone"]) if y else None
        return f
    W = {"今の型": plan(5), "案1 ◎が3番人気以下は買わない": plan(5, True), "案2 3連複を◎〇→▲△の3点に": plan(3), "案3 ばんえいの△を2頭に": plan(5, False, True), "案1＋案2": plan(3, True)}
    rows = []
    for lab, Y in (("11/11〜", X), ("前半", F), ("後半", S)):
        base = [W["今の型"](x) for x in Y]
        for nm, f in W.items():
            res = [f(x) for x in Y]
            v = [a for a in res if a]
            dd = P.diff(base, res) if nm != "今の型" else (0, 0, 0)
            rows.append({"期間": lab, "型": nm, "対象レース": len(Y), **P.summ(res), "当たっても減った割合": 100 * sum(0 < b < a for a, b in v) / sum(b > 0 for _, b in v), "差": dd[0], "差の下限": dd[1], "差の上限": dd[2]})
    print(A.save("9_naoshi_an_matome", rows).round(1).to_string(index=False))

    # 印ごとの、同じくらいのオッズ（最終）の馬とくらべた3着内率
    u = h[h["走った"] & h["印"].notna() & h["オッズ"].notna()].merge(r[["race_id", "買う", "今の決め方", "半分"]], on="race_id")
    u = u[u["買う"] & u["今の決め方"]].copy()
    u["帯"] = pd.cut(u["オッズ"], [0, 1.5, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 50, 100, 1e4])
    u["t"] = 100.0 * (u.pos <= 3)
    u["差"] = u.t - u.groupby("帯", observed=True).t.transform("mean")
    rows = []
    for mk in "◎〇▲△☆":
        g = u[u["印"] == mk]
        lo, hi = A.boot(g["差"])
        rows.append({"印": mk, "頭数": len(g), "3着内率": g.t.mean(), "同じくらいのオッズの馬より": g["差"].mean(), "下限": lo, "上限": hi, "前半": g["差"][g["半分"] == "前半"].mean(), "後半": g["差"][g["半分"] == "後半"].mean()})
    print(A.save("8_shirushi_onaji_odds", rows).round(1).to_string(index=False))
    # 予想時は1〜3番人気だったのに無印にした馬は、締め切りまでに人気を落としていることが多い
    z = h[h["走った"] & (h["印"] == "無印") & (h["予想時人気"] <= 3)].merge(r[["race_id", "買う", "今の決め方"]], on="race_id")
    z = z[z["買う"] & z["今の決め方"]]
    print("予想時1〜3番人気の無印", len(z), "3着内率", round(100 * (z.pos <= 3).mean(), 1), "最終の人気の中央値", z["人気"].median(), "最終オッズ÷予想時の中央値", round((z["オッズ"] / z["予想時オッズ"]).median(), 2))

    # 3) 10/26〜11/10：印を今の決め方で付け直して試す（オッズは出馬表に残っていたもの。取った時刻は分からない）
    res0, res1, sk = [], [], []
    for z in r[r["買う"] & ~r["今の決め方"]].itertuples():
        p = load(ROOT / "predictions" / z.開催日 / f"{z.race_id}.json")
        race = load(ROOT / "data/races" / z.開催日 / f"{z.race_id}.json")
        qd = BL.blend(dict(p, blend=None), race)
        if not qd or qd["blend"]["kind"] != "オッズ込み":
            continue
        res = load(ROOT / "data/results" / z.開催日 / f"{p.get('results_key') or z.race_id}.json")
        gone = {int(a) for a in SC.scratched(res.get("rows") or [])}
        pay, od = pay_table(res), BT.win_odds(race)
        bs, _ = BT.build(qd, race, rule="mix")
        b = settle(bs[0]["type"], [tuple(ints(str(a["combo"]).split("-"))) for a in bs], pay, gone) if bs else None
        low = rank(od).get(int(qd["marks"]["◎"]), 99) >= 3
        res0.append(b)
        res1.append(None if low else b)
        if low:
            sk.append(b)
    print("10/26〜11/10 今の型", {a: round(float(b), 1) for a, b in P.summ(res0).items()})
    print("  3番人気以下は買わない", {a: round(float(b), 1) for a, b in P.summ(res1).items()}, "差", [round(float(a), 1) for a in P.diff(res0, res1)])
    print("  外したレース", {a: round(float(b), 1) for a, b in P.summ(sk).items()} if sk else "")
    sk2 = [P.buy(x, *P.make(x)[:3]) for x in X if rank(x["od"]).get(ints(P.make(x)[0]["◎"])[0], 99) >= 3]
    print("11/11〜 外れるレース", {a: round(float(b), 1) for a, b in P.summ(sk2).items()})
    pd.DataFrame([{"期間": "10/26〜11/10（案を見つけるのに使っていない期間）", "型": "今の型", **P.summ(res0)}, {"期間": "10/26〜11/10（案を見つけるのに使っていない期間）", "型": "◎が3番人気以下は買わない", **P.summ(res1)},
                  {"期間": "10/26〜11/10（案を見つけるのに使っていない期間）", "型": "外したレースだけ", **P.summ(sk)}, {"期間": "11/11〜12/24", "型": "外れるレースだけ", **P.summ(sk2)}]).to_csv(OUT / "8_an1_tashikame.csv", index=False, encoding="utf-8-sig")

    # 4) 上位人気なのに無印
    u = h[h["走った"] & h["印"].notna() & (h["予想時人気"] <= 3)].merge(r[["race_id", "買う", "今の決め方", "半分", "主催", "芝ダ"]], on="race_id")
    u = u[u["買う"] & u["今の決め方"]]
    u["組"] = np.where(u["印"] == "無印", "無印", "印あり")
    rows = [{"期間": lab, "予想時の人気": pn, "印": g, **A.horse_stat(y)} for lab, w in (("11/11〜", u), ("前半", u[u["半分"] == "前半"]), ("後半", u[u["半分"] == "後半"])) for (pn, g), y in w.groupby(["予想時人気", "組"])]
    print(A.save("8_joui_ninki_mujirushi", rows).round(1).to_string(index=False))
    # 5) ばんえい
    B = [x for x in X if x["banei"]]
    for nm, o in (("今", {}), ("△2頭", {"banei3": True})):
        for lab, Y in (("11/11〜", B), ("前半", [x for x in B if x["first"]]), ("後半", [x for x in B if not x["first"]])):
            ms = [P.make(x, **o) for x in Y]
            print("ばんえい", nm, lab, len(Y), "印の馬が勝つ率", round(100 * np.mean([bool({a for kk in m for a in ints(m[kk])} & x["win"]) for x, (m, *_) in zip(Y, ms)]), 1), {a: round(float(b), 1) for a, b in P.summ([P.buy(x, m, c, s) for x, (m, c, s, _) in zip(Y, ms)]).items()}, "印の数", round(np.mean([sum(len(ints(v)) for v in m.values()) for m, *_ in ms]), 2))


if __name__ == "__main__":
    main()
