"""読者向けの成績ページ「AIの得意・不得意」に載せる表の下書き。python analysis/soutenken-2026-12/reader_tables.py
対象は11/11〜12/24（◎の決め方が今と同じ期間）。見送りと、◎が取消・除外になったレースは数えない。100レース未満は「参考」と付ける。
"""
import pandas as pd

import analyze as A

ORDER = {"距離帯": ["〜1000m", "1001〜1300m", "1301〜1400m", "1401〜1600m", "1601〜1800m", "1801m〜"], "頭数帯": ["7頭以下", "8〜9頭", "10〜11頭", "12〜13頭", "14頭以上"],
         "◎の人気（予想時）": ["1番人気", "2番人気", "3番人気", "4〜5番人気", "6番人気以下"], "自信度": ["A", "B", "C"], "AIと人気": ["一致", "割れた"]}


def main():
    r, _, h = A.load()
    d = r[r["買う"] & r["今の決め方"] & (r["走った"] == True)]  # noqa: E712
    md = []

    def table(dim, title, g=None):
        rows = []
        for v, x in (g if g is not None else d).groupby(dim):
            s = A.hon(x)
            rows.append({"区分": v, "レース": s["レース"], "◎が1着": s["勝率"], "◎が3着以内": s["3着内率"], "単勝を100円ずつ": s["単勝回収率"], "複勝を100円ずつ": s["複勝回収率"], "無印の馬が勝った": 100 * (x["勝ち馬の印"] == "無印").mean()})
        t = pd.DataFrame(rows)
        t = t.set_index("区分").loc[[o for o in ORDER[dim] if o in set(t["区分"])]].reset_index() if dim in ORDER else t.sort_values("◎が3着以内", ascending=False)
        t.insert(0, "表", title)
        md.append(t)
        print(f"\n### {title}\n| {'区分'} | レース | ◎が1着 | ◎が3着以内 | 単勝を100円ずつ | 複勝を100円ずつ | 無印の馬が勝った |\n|---|---|---|---|---|---|---|")
        for z in t.itertuples(index=False):
            print(f"| {z[1]}{'（参考）' if z[2] < 100 else ''} | {z[2]:,} | {z[3]:.1f}% | {z[4]:.1f}% | {z[5]:.1f}円 | {z[6]:.1f}円 | {z[7]:.1f}% |")
    d = d.assign(全体="全体")
    table("全体", "全体")
    table("自信度", "自信度")
    table("競馬場", "競馬場（中央）", d[d["主催"] == "中央"])
    table("競馬場", "競馬場（地方）", d[d["主催"] == "地方"])
    table("芝ダート", "芝・ダート")
    table("距離帯", "距離")
    table("頭数帯", "出走頭数")
    table("◎の人気（予想時）", "◎の人気")
    table("AIと人気", "AIの1番手と◎が同じか")
    table("馬場（種類別）", "馬場状態")
    table("クラス", "クラス")
    pd.concat(md).to_csv(A.OUT / "B_dokusha_hyo.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
