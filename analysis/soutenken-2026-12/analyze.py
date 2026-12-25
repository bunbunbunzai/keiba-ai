"""予想の総点検（2026-12-24）段階2：build_table.py が作った表を集計する。

  python analysis/soutenken-2026-12/analyze.py
数え方：1レースに使うお金をどの買い方でも100円にそろえる（5点買いなら1点20円）。つまり 回収率＝レースごとの「払戻÷購入」の平均。
サイトの成績ページの数え方（1点100円）は「1点100円の回収率」の列に並べる。取消・除外を含む買い目は返還＝買わなかったことにする。
［下限・上限］はレースを引き直した2,000回の95%の範囲。「判定」が「まだ言い切れない」は100レース未満。
前半＝11/11〜12/3、後半＝12/4〜12/24（◎の決め方が今と同じ期間を日付で分けたもの）。
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE / "tables"
MIN_N = 100
NOW, MID = "20261111", "20261203"
rng = np.random.default_rng(20261224)


def boot(x: np.ndarray, B=2000):
    x = np.asarray(x, float)
    if len(x) < 2:
        return np.nan, np.nan
    n = len(x)
    m = [x[rng.integers(0, n, n)].mean() for _ in range(B)]
    return tuple(np.percentile(m, [2.5, 97.5]))


def save(name, rows):
    t = pd.DataFrame(rows)
    t.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
    return t


def load():
    r = pd.read_csv(HERE / "races.csv", dtype={"開催日": str}, low_memory=False)
    k = pd.read_csv(HERE / "kaikata.csv", low_memory=False)
    h = pd.read_csv(HERE / "horses.csv", dtype={"開催日": str}, low_memory=False)
    h["pos"] = pd.to_numeric(h["着順"], errors="coerce").fillna(99)
    h["走った"] = h["着順"].notna() & (h["着順"] != "取消")
    r = r.merge(h[["race_id", "馬番", "pos", "単勝払戻", "複勝払戻", "走った"]].rename(columns={"馬番": "◎馬番"}), on=["race_id", "◎馬番"], how="left")
    r["買う"] = r["自信度"] != "見送り"
    r["今の決め方"] = r["開催日"] >= NOW
    r["半分"] = np.where(~r["今の決め方"], "", np.where(r["開催日"] <= MID, "前半", "後半"))
    b = lambda v, bins, labels: pd.cut(pd.to_numeric(v, errors="coerce"), bins=bins, labels=labels).astype(object)  # noqa: E731
    r["距離帯"] = b(r["距離"], [0, 1000, 1300, 1400, 1600, 1800, 9999], ["〜1000m", "1001〜1300m", "1301〜1400m", "1401〜1600m", "1601〜1800m", "1801m〜"])
    r.loc[r["芝ダ"] == "ばんえい", "距離帯"] = "ばんえい200m"
    r["頭数帯"] = b(r["頭数"], [0, 7, 9, 11, 13, 18], ["7頭以下", "8〜9頭", "10〜11頭", "12〜13頭", "14頭以上"])
    pb = [0, 1, 2, 3, 5, 18]
    pl = ["1番人気", "2番人気", "3番人気", "4〜5番人気", "6番人気以下"]
    r["◎の人気（予想時）"], r["◎の人気（最終）"] = b(r["◎予想時人気"], pb, pl), b(r["◎人気"], pb, pl)
    r["◎のオッズ（予想時）"] = b(r["◎予想時オッズ"], [0, 1.45, 1.95, 2.95, 3.95, 5.95, 999], ["〜1.4倍", "1.5〜1.9倍", "2.0〜2.9倍", "3.0〜3.9倍", "4.0〜5.9倍", "6.0倍〜"])
    r["芝ダート"] = r["主催"] + " " + r["芝ダ"].replace({"ダ": "ダート"})
    r["馬場（種類別）"] = np.where(r["芝ダ"] == "ばんえい", None, r["芝ダ"].replace({"ダ": "ダート"}) + " " + r["馬場"].fillna("不明"))
    r["計算上の勝率"] = b(r["◎の計算上の勝率"], [0, 25, 30, 35, 40, 50, 60, 100], ["25%未満", "25〜30%", "30〜35%", "35〜40%", "40〜50%", "50〜60%", "60%以上"])
    return r, k, h


def hon(d: pd.DataFrame) -> dict:
    d = d[d["走った"] == True]  # noqa: E712
    n = len(d)
    if not n:
        return {"レース": 0}
    f = d["複勝払戻"].dropna()
    lo, hi = boot(f)
    return {"レース": n, "勝率": 100 * (d.pos == 1).mean(), "連対率": 100 * (d.pos <= 2).mean(), "3着内率": 100 * (d.pos <= 3).mean(),
            "単勝回収率": d["単勝払戻"].mean(), "複勝回収率": f.mean(), "複勝下限": lo, "複勝上限": hi, "判定": "" if n >= MIN_N else "まだ言い切れない"}


def buy(k: pd.DataFrame, name: str) -> dict:
    s, p = k[f"{name}|購入"], k[f"{name}|払戻"]
    ok = s.notna()
    s, p = s[ok].astype(float), p[ok].astype(float)
    n = len(s)
    if not n:
        return {"レース": 0}
    x = (100 * p / s).to_numpy()
    lo, hi = boot(x)
    top = np.sort(x)[::-1][3:]
    return {"レース": n, "平均点数": s.mean() / 100, "的中率": 100 * (p > 0).mean(), "当たっても減った割合": 100 * ((p > 0) & (p < s)).sum() / max((p > 0).sum(), 1),
            "回収率": x.mean(), "下限": lo, "上限": hi, "大当たり3件を除く": top.mean() if len(top) else np.nan, "1点100円の回収率": 100 * p.sum() / s.sum(),
            "判定": "" if n >= MIN_N else "まだ言い切れない"}


def show(t, title):
    print(f"\n## {title}")
    print(t.round(1).to_string(index=False))


def main():
    pd.set_option("display.width", 250, "display.unicode.east_asian_width", True, "display.max_rows", 500)
    r, k, h = load()
    # 0. 照合
    led = pd.read_csv(HERE.parent.parent / "results_ledger.csv", dtype={"date": str})
    led = led[(led.date >= "20261026") & (led.date <= "20261224")]
    print("照合：成績の記録", len(led), led.stake.sum(), led["return"].sum(), "／この表", len(r), r["購入額"].sum(), r["払戻"].sum())
    m = led.merge(r, on="race_id", how="outer", indicator=True)
    print("レースごとの食い違い", ((m.stake != m["購入額"]) | (m["return"] != m["払戻"]) | (m._merge != "both")).sum())
    run = h[h["走った"]]
    small = run.race_id.map(r.set_index("race_id")["頭数"]) <= 7
    bad = run[~small & ((run.pos <= 3) != (run["複勝払戻"] > 0)) & run["複勝払戻"].notna()]
    print("着順と複勝の払戻が合わない馬（8頭以上のレース）", len(bad), "／単勝", (((run.pos == 1) != (run["単勝払戻"] > 0))).sum())
    print(bad[["race_id", "馬番", "着順", "複勝払戻"]].head(10).to_string())

    use = r[r["買う"]]
    now = use[use["今の決め方"]]
    P = {"全期間": use, "11/11〜": now, "前半": now[now["半分"] == "前半"], "後半": now[now["半分"] == "後半"]}

    # 1. 印ごと
    hh = h.merge(r[["race_id", "買う", "半分", "主催"]], on="race_id")
    hh = hh[hh["買う"] & hh["走った"] & hh["印"].notna()]
    rows = []
    for lab, d in (("全期間", hh), ("11/11〜", hh[hh["半分"] != ""]), ("11/10まで（AIだけの印）", hh[hh["半分"] == ""]), ("前半", hh[hh["半分"] == "前半"]), ("後半", hh[hh["半分"] == "後半"]),
                   ("11/11〜 中央", hh[(hh["半分"] != "") & (hh["主催"] == "中央")]), ("11/11〜 地方", hh[(hh["半分"] != "") & (hh["主催"] == "地方")])):
        for mk in "◎〇▲△☆":
            rows.append({"期間": lab, "印": mk, **horse_stat(d[d["印"] == mk])})
        rows.append({"期間": lab, "印": "無印", **horse_stat(d[d["印"] == "無印"])})
    show(save("1_shirushi", rows), "1. 印ごと")

    # 2. 条件別の◎
    dims = ["主催", "競馬場", "芝ダート", "距離帯", "頭数帯", "クラス", "馬場（種類別）", "◎の人気（予想時）", "◎の人気（最終）", "◎のオッズ（予想時）"]
    rows = []
    for dim in dims:
        for lab, d in P.items():
            for v, g in d.groupby(dim):
                rows.append({"条件": dim, "区分": v, "期間": lab, **hon(g)})
    t = save("2_joken_honmei", rows)
    for dim in dims:
        x = t[t["条件"] == dim]
        a = x[x["期間"] == "11/11〜"].merge(x[x["期間"] == "前半"][["区分", "3着内率", "複勝回収率"]], on="区分", suffixes=("", "・前")).merge(x[x["期間"] == "後半"][["区分", "3着内率", "複勝回収率"]], on="区分", suffixes=("", "・後"))
        show(a.drop(columns=["条件", "期間"]), f"2. {dim}（11/11〜）")
    # 条件の良し悪しは続くか：前半と後半の順位の近さ
    rows = []
    for dim in dims:
        a, b = (t[(t["条件"] == dim) & (t["期間"] == p) & (t["レース"] >= 30)].set_index("区分") for p in ("前半", "後半"))
        i = a.index.intersection(b.index)
        if len(i) >= 4:
            rows.append({"条件": dim, "区分の数": len(i), "3着内率の順位の近さ": a.loc[i, "3着内率"].rank().corr(b.loc[i, "3着内率"].rank()), "複勝回収率の順位の近さ": a.loc[i, "複勝回収率"].rank().corr(b.loc[i, "複勝回収率"].rank())})
    show(save("2_tsuzukuka", rows).round(2), "2. 前半と後半で順位が似ているか（1に近いほど続く、0は無関係）")

    # 3. 買い方
    kk = k.merge(r[["race_id", "開催日", "買う", "半分", "型の時期", "主催", "自信度", "付け直し自信度", "AIと人気", "◎予想時人気"]], on="race_id")
    names = [c[:-3] for c in k.columns if c.endswith("|購入")]
    bk = kk[kk["買う"]]
    rows = [{"時期": a, **buy(g, "出した買い目")} for a, g in bk.groupby("型の時期")] + [{"時期": "全期間", **buy(bk, "出した買い目")}]
    show(save("3_jissai_jiki", rows), "3a. 実際に出した買い目（時期ごと）")
    rows = []
    for key in ("単勝", "複勝", "ワイド", "馬連", "馬単", "3連複", "3連単"):
        d = r[pd.to_numeric(r[f"{key}_購入"]).fillna(0) > 0]
        if len(d):
            s, p = d[f"{key}_購入"].astype(float), d[f"{key}_払戻"].astype(float)
            rows.append({"券種": key, "レース": len(d), "購入額": s.sum(), "払戻": p.sum(), "1点100円の回収率": 100 * p.sum() / s.sum(), "回収率": (100 * p / s).mean(), "的中率": 100 * (p > 0).mean()})
    show(save("3_jissai_kenshu", rows), "3b. 実際に出した買い目（券種ごと）")
    KP = {"全期間": bk, "11/11〜": bk[bk["半分"] != ""], "前半": bk[bk["半分"] == "前半"], "後半": bk[bk["半分"] == "後半"]}
    rows = [{"期間": lab, "買い方": n, **buy(d, n)} for lab, d in KP.items() for n in names]
    t3 = save("3_kaikata", rows)
    for lab in KP:
        show(t3[t3["期間"] == lab].drop(columns="期間"), f"3c. 買い方くらべ {lab}")
    rows = [{"期間": lab, "自信度": c, "買い方": n, **buy(d[d["自信度"] == c], n)} for lab, d in list(KP.items())[1:] for c in "ABC" for n in ("単勝◎", "複勝◎", "ワイド◎-〇", "馬連◎-〇", "3連複◎〇▲（1点）", "3連複◎→〇▲→〇▲△", "型：今（12/26〜）")]
    show(save("3_kaikata_jishindo", rows), "3d. 自信度×買い方")

    # 4. AIと人気
    rows = []
    for lab, d in P.items():
        for v, g in d.groupby("AIと人気"):
            kg = kk[kk.race_id.isin(g.race_id)]
            rows.append({"期間": lab, "AIと人気": v, **hon(g), "ワイド◎-〇": buy(kg, "ワイド◎-〇").get("回収率"), "3連複5点": buy(kg, "3連複◎→〇▲→〇▲△").get("回収率"),
                         "AIだけの◎の複勝": buy(kg, "AIだけの◎｜複勝").get("回収率"), "予想時1番人気の複勝": buy(kg, "人気順｜複勝◎").get("回収率")})
    show(save("4_ai_vs_ninki", rows), "4. AIと人気が割れた／一致")
    # AIの◎と1番人気（予想時）の直接くらべ
    ai = h[h["AIの印"] == "◎"][["race_id", "馬番", "pos", "予想時人気", "走った", "複勝払戻", "単勝払戻"]].merge(r[["race_id", "買う", "半分"]], on="race_id")
    ai = ai[ai["買う"] & ai["走った"] & ai["予想時人気"].notna()]
    fav = h.merge(r[["race_id", "予想時1番人気"]], on="race_id")
    fav = fav[fav["馬番"] == fav["予想時1番人気"]][["race_id", "pos", "複勝払戻", "単勝払戻"]]
    x = ai.merge(fav, on="race_id", suffixes=("", "人"))
    rows = []
    for lab, d in (("全期間", x), ("11/11〜", x[x["半分"] != ""]), ("前半", x[x["半分"] == "前半"]), ("後半", x[x["半分"] == "後半"])):
        for nm, g in (("AIの1番手＝1番人気", d[d["予想時人気"] == 1]), ("AIの1番手≠1番人気", d[d["予想時人気"] > 1])):
            rows.append({"期間": lab, "区分": nm, "レース": len(g), "AIの勝率": 100 * (g.pos == 1).mean(), "AIの3着内率": 100 * (g.pos <= 3).mean(), "AIの複勝回収率": g["複勝払戻"].mean(), "AIの単勝回収率": g["単勝払戻"].mean(),
                         "1番人気の勝率": 100 * (g["pos人"] == 1).mean(), "1番人気の3着内率": 100 * (g["pos人"] <= 3).mean(), "1番人気の複勝回収率": g["複勝払戻人"].mean(), "1番人気の単勝回収率": g["単勝払戻人"].mean()})
    show(save("4_ai_vs_1ban", rows), "4b. AIだけの1番手と予想時1番人気")

    # 5. 自信度
    rows = [{"期間": lab, "自信度": v, **hon(g)} for lab, d in (("11/10まで（AIの判断）", r[~r["今の決め方"]]), ("11/11〜", r[r["今の決め方"]]), ("前半", r[r["半分"] == "前半"]), ("後半", r[r["半分"] == "後半"])) for v, g in d.groupby("自信度")]
    show(save("5_jishindo", rows), "5. 自信度")
    rows = []
    for v, g in now[now["走った"] == True].groupby("計算上の勝率"):  # noqa: E712
        w = (g.pos == 1).astype(float)
        rows.append({"計算上の勝率": v, "レース": len(g), "計算上の平均": g["◎の計算上の勝率"].mean(), "実際の勝率": 100 * w.mean(), "下限": 100 * boot(w)[0], "上限": 100 * boot(w)[1]})
    show(save("5_keisan_vs_jissai", rows), "5b. 計算上の勝率と実際")

    # 6. 外れ方
    d = now[now["走った"] == True].copy()  # noqa: E712
    d["飛んだ"] = d.pos > 3
    d["無印が勝った"] = d["勝ち馬の印"] == "無印"
    d["単勝1倍台の馬がいる"] = d.race_id.map(h.groupby("race_id")["予想時オッズ"].min() < 2).map({True: "いる", False: "いない"})
    d["評価点の差"] = pd.cut(pd.to_numeric(d["評価点1位と2位の差"]), [-1, 0, 2, 4, 99], labels=["0", "1〜2", "3〜4", "5〜"]).astype(object)
    rows = []
    fdims = ["主催", "競馬場", "芝ダート", "距離帯", "頭数帯", "クラス", "馬場（種類別）", "◎の人気（予想時）", "自信度", "AIと人気", "評価点の差", "単勝1倍台の馬がいる"]
    for tgt in ("飛んだ", "無印が勝った"):
        for dim in fdims:
            for v, g in d.groupby(dim):
                if len(g) < 30:
                    continue
                a, b = g[g["半分"] == "前半"], g[g["半分"] == "後半"]
                base = {p: 100 * d[d["半分"] == p][tgt].mean() for p in ("前半", "後半")}
                da, db = 100 * a[tgt].mean() - base["前半"], 100 * b[tgt].mean() - base["後半"]
                lo, hi = boot(g[tgt].astype(float))
                rows.append({"外れ方": tgt, "条件": dim, "区分": v, "レース": len(g), "割合": 100 * g[tgt].mean(), "下限": 100 * lo, "上限": 100 * hi, "全体": 100 * d[tgt].mean(),
                             "前半の差": da, "後半の差": db, "両方で同じ向き": "はい" if da * db > 0 and min(abs(da), abs(db)) >= 2 else "", "判定": "" if len(g) >= MIN_N else "まだ言い切れない"})
    t6 = save("6_hazure", rows)
    for tgt in ("飛んだ", "無印が勝った"):
        x = t6[(t6["外れ方"] == tgt)].sort_values("割合", ascending=False)
        show(x[(x["両方で同じ向き"] == "はい") & (x["レース"] >= MIN_N)], f"6. {tgt}：前半・後半で同じ向き")
    # 人気の影響を除いても残るか（同じ予想時オッズ帯の中での3着内率）
    d["予想時"] = pd.cut(d["◎予想時オッズ"], [0, 1.45, 1.95, 2.95, 3.95, 5.95, 999])
    e = d[d["予想時"].notna()].copy()
    e["同じオッズ帯の平均"] = e.groupby("予想時", observed=True)["飛んだ"].transform("mean")
    rows = []
    for dim in fdims:
        for v, g in e.groupby(dim):
            if len(g) >= MIN_N:
                z = (g["飛んだ"].astype(float) - g["同じオッズ帯の平均"]).to_numpy()
                lo, hi = boot(z)
                rows.append({"条件": dim, "区分": v, "レース": len(g), "飛んだ割合": 100 * g["飛んだ"].mean(), "同じオッズ帯より": 100 * z.mean(), "下限": 100 * lo, "上限": 100 * hi,
                             "前半": 100 * z[(g["半分"] == "前半").to_numpy()].mean(), "後半": 100 * z[(g["半分"] == "後半").to_numpy()].mean()})
    x = save("6_hazure_ninki_nozoku", rows)
    show(x[(x["下限"] > 0) | (x["上限"] < 0)], "6b. オッズの割に飛びやすい・飛びにくい条件（範囲が0をまたがないもの）")
    # 無印で勝った馬の姿
    w = h[(h.pos == 1) & h["印"].notna()].merge(now[["race_id", "半分", "頭数"]], on="race_id")
    g = w[w["印"] == "無印"]
    c = pd.cut(g["予想時人気"], [0, 3, 5, 7, 9, 18], labels=["1〜3番人気", "4〜5番人気", "6〜7番人気", "8〜9番人気", "10番人気以下"])
    rows = [{"予想時の人気": a, "無印で勝った数": int((c == a).sum()), "割合": 100 * (c == a).sum() / c.notna().sum()} for a in c.cat.categories]
    print("無印の勝ち", len(g), "／", len(w))
    show(save("6_mujirushi_kachi", rows), "6c. 無印で勝った馬の予想時の人気")
    # 無印の人気馬
    u = h[(h["印"] == "無印") & h["走った"]].merge(now[["race_id", "半分"]], on="race_id")
    u["帯"] = pd.cut(u["予想時人気"], [0, 3, 4, 5, 6, 7, 18], labels=["1〜3番人気", "4番人気", "5番人気", "6番人気", "7番人気", "8番人気以下"])
    v = h[h["印"].isin(["△", "☆"]) & h["走った"]].merge(now[["race_id", "半分"]], on="race_id")
    v["帯"] = pd.cut(v["予想時人気"], [0, 3, 4, 5, 6, 7, 18], labels=u["帯"].cat.categories)
    rows = [{"予想時の人気": a, "印": lab, **horse_stat(x[x["帯"] == a])} for a in u["帯"].cat.categories for lab, x in (("無印", u), ("△☆", v))]
    show(save("6_mujirushi_ninki", rows), "6d. 同じ人気の「無印」と「△☆」")


def horse_stat(d):
    n = len(d)
    if not n:
        return {"頭数": 0, "レース": 0}
    lo, hi = boot(d["複勝払戻"].dropna(), 1000)
    return {"レース": d.race_id.nunique(), "頭数": n, "勝率": 100 * (d.pos == 1).mean(), "連対率": 100 * (d.pos <= 2).mean(), "3着内率": 100 * (d.pos <= 3).mean(),
            "単勝回収率": d["単勝払戻"].mean(), "複勝回収率": d["複勝払戻"].mean(), "複勝下限": lo, "複勝上限": hi, "平均人気（予想時）": d["予想時人気"].mean()}


if __name__ == "__main__":
    main()
