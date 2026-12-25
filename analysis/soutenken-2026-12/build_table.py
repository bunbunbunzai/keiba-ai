"""予想の総点検（2026-12-24）段階1：予想と結果を1レース1行の表にまとめる。

リポジトリの中にあるデータだけを使う（外から取りに行かない）。読めない値は空のままにし、件数を tables/data_gaps.csv に書く。
  python analysis/soutenken-2026-12/build_table.py
出力：races.csv（1レース1行）・horses.csv（1頭1行）・kaikata.csv（1レース1行×買い方ごとの購入額と払戻）
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(ROOT / "scraper"), str(ROOT / "site")]
import bets as BT  # noqa: E402
import blend as BL  # noqa: E402
import extra  # noqa: E402
import score as SC  # noqa: E402

FROM, TO = "20261026", "20261224"  # 毎日の自動予想を始めた日〜点検した日。10/25の1レースは試運転（保存が発走後）なので入れない
MARKS = ("◎", "〇", "▲", "△", "☆")
TRACK = {"良": "良", "稍": "稍重", "稍重": "稍重", "重": "重", "不": "不良", "不良": "不良"}
KINDS = ("単勝", "複勝", "ワイド", "馬連", "馬単", "3連複", "3連単")


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def ints(v) -> list[int]:
    return [int(x) for x in (v if isinstance(v, list) else [v]) if x is not None]


def norm_track(t):
    return TRACK.get(str(t or "").strip())


# ---------- 補い：あとの出馬表に載った「過去の走り」（地方の公式の人気・馬場）と、保存済みの中央の結果ページ ----------
def past_index():
    track, horse = defaultdict(Counter), {}
    for f in (ROOT / "data" / "races").glob("*/2*.json"):
        for h in load(f)["horses"]:
            for p in h.get("past") or []:
                d = str(p.get("date") or "").replace("-", "")
                rid = str(p.get("race_id") or "")
                if d < FROM or not rid[-2:].isdigit():
                    continue
                key = (d, str(p.get("venue")).replace("帯広ば", "帯広"), int(rid[-2:]))
                if norm_track(p.get("track")):
                    track[key][norm_track(p["track"])] += 1
                horse[key + (h.get("name"),)] = p
    return track, horse


def jra_pages():
    out = {}
    for f in (ROOT / "data" / "cache" / "jra_result").glob("pw01sde01*.html"):
        m = re.match(r"pw01sde01(\d\d)\d{4}\d{4}(\d\d)(\d{8})_", f.name)
        if m and m.group(3) >= FROM:
            out[(m.group(3), f"jra_{m.group(1)}_{m.group(2)}")] = f
    return out


def read_jra_page(f: Path):
    h = f.read_text(encoding="utf-8", errors="replace")
    tr = {k: norm_track(v) for k, v in re.findall(r'<span class="cap">(芝|ダート)</span><span class="txt">([^<]+)</span>', h)}
    rows = {}
    for block in re.findall(r"<tr>(.*?)</tr>", h, re.S):
        g = {c: re.sub(r"<[^>]+>|\s", "", m) for c, m in re.findall(r'<td class="(place|num|pop)">(.*?)</td>', block, re.S)}
        if str(g.get("num", "")).isdigit() and g.get("place"):
            rows[int(g["num"])] = (g["place"], int(g["pop"]) if g.get("pop", "").isdigit() else None)
    return tr, rows


# ---------- 区分 ----------
def race_class(jra: bool, race: dict, name: str) -> str:
    t = unicodedata.normalize("NFKC", " ".join(str(x or "") for x in (race.get("title_text"), name, race.get("race_name"), race.get("conditions"))))
    if jra:
        if str(race.get("surface")) == "障" or "障害" in t:
            return "中央 障害"
        if extra.grade_of(race, name):
            return "中央 重賞"
        for k, v in (("新馬", "中央 新馬"), ("メイクデビュー", "中央 新馬"), ("未勝利", "中央 未勝利"), ("1勝クラス", "中央 1勝クラス"),
                     ("2勝クラス", "中央 2勝クラス"), ("3勝クラス", "中央 3勝クラス"), ("オープン", "中央 オープン")):
            if k in t:
                return v
        return ""
    if str(race.get("venue")).startswith("帯広"):
        return "ばんえい"
    if extra.grade_of(race, name):
        return "地方 重賞"
    n = unicodedata.normalize("NFKC", f"{name} {race.get('race_name') or ''}")
    if re.search(r"2歳", n + t):
        return "地方 2歳"
    if re.search(r"3歳(?!以上|上)", n):
        return "地方 3歳"
    m = re.search(r"(?<![A-Za-z])([ABC])(?![A-Za-z])", n)
    if m:
        return f"地方 {m.group(1)}級"
    return "地方 オープン" if "オープン" in n else "地方 その他"


# ---------- 買い方 ----------
def fly(h, second, third):
    return sorted({tuple(sorted((h, a, b))) for a in second for b in third if a != b and h not in (a, b)})


def plans(m: dict, gone: set[int]) -> dict:
    g = {k: [x for x in ints(m.get(k)) if x not in gone] for k in MARKS}
    if not g["◎"]:
        return {}
    h, o, t, d, s = g["◎"][0], g["〇"][:1], g["▲"][:1], g["△"], g["☆"]
    pair = lambda P: [tuple(sorted((h, x))) for x in P]  # noqa: E731
    L = {"単勝◎": ("単勝", [(h,)]), "複勝◎": ("複勝", [(h,)]),
         "ワイド◎-〇": ("ワイド", pair(o)), "ワイド◎-〇▲": ("ワイド", pair(o + t)), "ワイド◎-〇▲△": ("ワイド", pair(o + t + d)),
         "ワイド◎〇▲BOX": ("ワイド", [tuple(sorted(c)) for c in combinations([h] + o + t, 2)]),
         "馬連◎-〇": ("馬連", pair(o)), "馬連◎-〇▲": ("馬連", pair(o + t)), "馬連◎-〇▲△": ("馬連", pair(o + t + d)),
         "馬単◎→〇": ("馬単", [(h, x) for x in o]), "馬単◎→〇▲": ("馬単", [(h, x) for x in o + t]),
         "3連複◎〇▲（1点）": ("3連複", [tuple(sorted((h, a, b))) for a in o for b in t]),
         "3連複◎→〇▲→〇▲△": ("3連複", fly(h, o + t, o + t + d)), "3連複◎→〇▲→〇▲△☆": ("3連複", fly(h, o + t, o + t + d + s)),
         "3連複◎→〇▲△→〇▲△": ("3連複", fly(h, o + t + d, o + t + d)),
         "3連単◎→〇▲→〇▲△": ("3連単", [(h, a, b) for a in o + t for b in o + t + d if a != b])}
    return {k: v for k, v in L.items() if v[1]}


def pay_table(res: dict) -> dict:
    out = defaultdict(dict)
    for k, v in (res.get("payouts") or {}).items():
        if k in KINDS:
            for x in v:
                if x.get("yen"):
                    out[k][SC.norm(k, x["combo"])] = int(x["yen"])
    return out


def settle(kind, combos, pay, gone):
    """(購入額, 払戻)。取消の馬を含む買い目は返還＝買わなかったことにする。その券種の払戻が無ければ None。"""
    combos = [c for c in combos if not set(c) & gone]
    if not combos or not pay.get(kind):
        return None
    return 100 * len(combos), sum(pay[kind].get(SC.norm(kind, "-".join(map(str, c))), 0) for c in combos)


def rule_result(pred, race, rule, pay, gone):
    bs, _ = BT.build(pred, race, rule=rule)
    if not bs:
        return None
    return settle(bs[0]["type"], [tuple(ints(str(b["combo"]).split("-"))) for b in bs], pay, gone)


def rank(od: dict[int, float]) -> dict[int, int]:
    s = sorted(od.values())
    return {n: s.index(o) + 1 for n, o in od.items()}


def period(d: str) -> str:
    return ("1) 10/26〜11/7 複数の券種" if d <= "20261107" else "2) 11/8〜11/10 自信度Aだけ3連複＋◎の単複" if d <= "20261110"
            else "3) 11/11〜12/11 ◎の単複1点" if d < BT.WIDE_FROM else "4) 12/12〜 ワイド◎-〇 1点")


def main():
    gaps, races, horses, kai = Counter(), [], [], []
    ptrack, phorse = past_index()
    pages = jra_pages()
    pop_check = Counter()
    for f in sorted((ROOT / "predictions").glob("*/*.json")):
        d = f.parent.name
        if not FROM <= d <= TO:
            gaps["対象外：試運転（10/25）" if d < FROM else "対象外：まだ走っていないレース（12/25〜）"] += 1
            continue
        pred = load(f)
        rid = pred["race_id"]
        jra = rid.startswith("jra_")
        race = load(ROOT / "data/races" / d / f"{rid}.json") or {}
        res = load(ROOT / "data/results" / d / f"{pred.get('results_key') or rid}.json")
        gaps["予想したレース"] += 1
        pay = pay_table(res or {})
        if not pay:
            gaps["結果が無い（取りやめ：12/6 高知・佐賀）" if d == "20261206" else "結果が無い（理由不明）"] += 1
            continue
        venue = str(race.get("venue") or pred.get("venue"))
        rno = int(race.get("race_no") or pred.get("race_no"))
        rows = {int(x["number"]): x for x in res.get("rows") or [] if x.get("number") is not None}
        fin = {n: str(x.get("finish")) for n, x in rows.items()}
        pop = {n: (int(x["popularity"]), "結果") for n, x in rows.items() if x.get("popularity")}
        gone = {int(x) for x in SC.scratched(res.get("rows") or [])} | {int(x) for x in (res.get("payouts") or {}).get("_refund", [])}
        track = norm_track(res.get("track")) or norm_track(race.get("track"))
        surface = {"障": "障害"}.get(str(race.get("surface")), str(race.get("surface") or ""))
        if not fin and pay.get("3連単"):  # 着順の表が空のレース：3連単の払戻（1着→2着→3着）から3着までを入れる
            for c in pay["3連単"]:
                for i, n in enumerate(ints(c.split("-"))):
                    fin[n] = str(i + 1)
            gaps["着順の表が空で、3連単の払戻から1〜3着だけ入れた"] += 1
        elif fin and {"1", "2", "3"} - set(fin.values()):
            gaps["1〜3着のどれかが着順の表に無い（同着を含む）"] += 1
        page = pages.get((d, pred.get("results_key"))) if jra else None
        if page:
            tr, prow = read_jra_page(page)
            if not track:
                track = tr.get("芝" if surface in ("芝", "障害") else "ダート")
            for n, (p, pp) in prow.items():
                if n not in fin:
                    fin[n] = p
                    gaps["馬：中央の結果が5着までだったので、保存済みの結果ページから着順を補った"] += 1
                    if p in SC.SCRATCH:
                        gone.add(n)
                if pp and n not in pop:
                    pop[n] = (pp, "結果")
        names = {int(h["number"]): h.get("name") for h in race.get("horses") or [] if h.get("number") is not None}
        key = (d, venue.replace("帯広ば", "帯広"), rno)
        fo = load(ROOT / "data/final_odds" / d / f"{rid}.json") or {}
        fpop = {int(k): int(v) for k, v in (fo.get("popularity") or {}).items() if v}
        if not jra:
            if not track and ptrack.get(key):
                track = ptrack[key].most_common(1)[0][0]
                gaps["馬場状態をあとの出馬表の記録で補った"] += 1
            for n, nm in names.items():
                p = phorse.get(key + (nm,))
                if p and p.get("popularity"):
                    if str(p.get("finish")) != fin.get(n) and str(p.get("finish")).isdigit() and str(fin.get(n)).isdigit():
                        pop_check["着順が食い違う（使わない）"] += 1
                        continue
                    pop[n] = (int(p["popularity"]), "のちの出馬表")
                    if n in fpop:
                        pop_check["直前の人気と同じ" if fpop[n] == pop[n][0] else "直前の人気と1つ違い" if abs(fpop[n] - pop[n][0]) == 1 else "直前の人気と2つ以上違い"] += 1
            for n, v in fpop.items():
                pop.setdefault(n, (v, "発走直前"))
        bl = pred.get("blend") or {}
        pod = {int(k): float(v) for k, v in (bl.get("odds") or {}).items()}
        rod = BT.win_odds(race)
        podsrc = "予想時" if pod else ""
        if not pod and BT.odds_ready(race, rod):
            pod, podsrc = rod, "出馬表（時刻不明）"
        prank = rank(pod)
        lod = {n: float(x["odds"]) for n, x in rows.items() if x.get("odds")} or {int(k): float(v) for k, v in (fo.get("odds") or {}).items() if v}

        marks = pred.get("marks") or {}
        conf = pred.get("confidence")
        skip = conf == "見送り"
        mk = {n: k for k in MARKS for n in ints(marks.get(k))}
        hon = ints(marks.get("◎"))[0] if ints(marks.get("◎")) else None
        field = len([n for n in names if n not in gone]) or None
        sc = SC.score_race(pred, res)
        runs = {n for n in names if n not in gone}
        if fin:
            for n in runs:  # 1〜3着はそろっていて、下位の行だけが無い馬
                if not fin.get(n):
                    fin[n] = "4着以下"
                    gaps["馬：着順の表に下位の行が無い（3着以内でないことだけ分かる）"] += 1
        # 印を今の決め方（オッズ＋評価点）で付け直したもの。11/11からは出した印そのまま
        q = pred if d >= "20261111" else (BL.blend(dict(pred, blend=None), race) or pred)
        qhon = ints((q.get("marks") or {}).get("◎"))
        ai_marks = (pred.get("blend") or {}).get("ai_marks") or marks
        aih = ints(ai_marks.get("◎"))
        aih = aih[0] if aih else None
        fav = min((n for n in prank if n in runs), key=lambda n: (pod[n], n), default=None)
        lastfav = next((n for n, (p, _) in sorted(pop.items()) if p == 1 and n in runs), None)
        try:
            split = "割れた" if BT.is_split(q, race) else "一致"
        except Exception:  # noqa: BLE001
            split = ""
        if (q.get("blend") or {}).get("kind") != "オッズ込み":
            split = ""  # オッズが無い・見送りは判定できない
        scores = sorted((float(h["score"]) for h in pred.get("horses") or [] if h.get("score") is not None), reverse=True)
        winners = [n for n, x in fin.items() if x == "1"]
        cls = race_class(jra, race, pred.get("race_name") or "")
        if cls == "中央 障害":
            surface = "障害"  # 障害戦の出馬表は「芝」「ダ」と入っていることがある
        r = {"開催日": d, "race_id": rid, "主催": "中央" if jra else "地方", "競馬場": venue.replace("帯広ば", "帯広"), "R": rno, "レース名": pred.get("race_name") or race.get("race_name") or "",
             "芝ダ": "ばんえい" if venue.startswith("帯広") else surface, "距離": race.get("distance"), "頭数": field, "クラス": cls, "馬場": track or "",
             "型の時期": period(d), "自信度": conf or "", "付け直し自信度": q.get("confidence") or "", "◎の計算上の勝率": bl.get("honmei_pct", ""),
             "評価点1位と2位の差": scores[0] - scores[1] if len(scores) > 1 else "", "AIと人気": split,
             "買い目": " ".join(f"{b['type']}{b['combo']}" for b in pred.get("bets") or []), "購入額": sc["stake"], "払戻": sc["return"], "うち返還": sc["refund"], "当たり券数": sc["hit_count"]}
        for k in KINDS:
            bs = [b for b in pred.get("bets") or [] if b["type"] == k]
            s = SC.score_race(dict(pred, bets=bs), res) if bs else None
            r[f"{k}_購入"], r[f"{k}_払戻"] = (s["stake"], s["return"]) if s else ("", "")

        def hcols(tag, n):
            r[f"{tag}馬番"] = n if n is not None else ""
            r[f"{tag}予想時人気"] = prank.get(n, "")
            r[f"{tag}予想時オッズ"] = pod.get(n, "")
            r[f"{tag}人気"] = pop.get(n, ("",))[0]
            r[f"{tag}オッズ"] = lod.get(n, "")
            r[f"{tag}着順"] = "取消" if n in gone else fin.get(n, "")
        for k in ("◎", "〇", "▲"):
            v = ints(marks.get(k))
            hcols(k, v[0] if v else None)
        for i in range(3):
            v = ints(marks.get("△"))
            hcols(f"△{i + 1}", v[i] if i < len(v) else None)
        v = ints(marks.get("☆"))
        hcols("☆", v[0] if v else None)
        hcols("勝ち馬", winners[0] if winners else None)
        r["勝ち馬の印"] = (mk.get(winners[0], "無印") if winners else "")
        r["予想時オッズの出どころ"] = podsrc
        r["◎人気の出どころ"] = pop.get(hon, ("", ""))[1] if hon else ""
        r["予想時1番人気"], r["最終1番人気"] = fav or "", lastfav or ""
        races.append(r)

        # 欠け
        if not mk:
            gaps["◎が無い（見送り）"] += 1
        elif hon in gone:
            gaps["◎が取消・除外"] += 1
        elif not fin.get(hon):
            gaps["◎の着順が分からない（中止・記録なし）"] += 1
        if not track and r["芝ダ"] != "ばんえい":
            gaps[f"馬場状態が分からない（{r['主催']}）"] += 1
        if not winners:
            gaps["1着の馬が着順の表に無い"] += 1
        if hon and hon not in pop:
            gaps["◎の最終の人気が分からない（予想時の人気は別に数える）"] += 1
        if hon and hon not in prank:
            gaps["◎の予想時の人気が分からない"] += 1
        if hon and hon not in lod:
            gaps["◎の最終の単勝オッズが分からない"] += 1
        if podsrc.startswith("出馬表"):
            gaps["予想時のオッズの記録が無く、出馬表のオッズで代用（時刻が分からない）"] += 1
        if not cls or cls == "地方 その他":
            gaps["クラスを読み取れない"] += 1
        if skip:
            gaps["見送り"] += 1

        w = pay.get("単勝", {})
        fk = pay.get("複勝", {})
        ai_mk = {n: k for k in MARKS for n in ints(ai_marks.get(k))}
        for n in sorted(names):
            horses.append({"race_id": rid, "開催日": d, "馬番": n, "印": mk.get(n, "無印") if mk else "", "AIの印": ai_mk.get(n, "無印") if ai_mk else "",
                           "評価点": next((h.get("score") for h in pred.get("horses") or [] if h.get("number") == n), ""),
                           "予想時人気": prank.get(n, ""), "予想時オッズ": pod.get(n, ""), "人気": pop.get(n, ("",))[0], "人気の出どころ": pop.get(n, ("", ""))[1],
                           "オッズ": lod.get(n, ""), "着順": "取消" if n in gone else fin.get(n, ""),
                           "単勝払戻": "" if n in gone else w.get(str(n), 0), "複勝払戻": "" if n in gone or not fk else fk.get(str(n), 0)})
            if n not in gone and not fin.get(n):
                gaps["馬：着順が分からない"] += 1

        # 買い方ごと（見送りも計算はするが、集計で外す）
        k = {"race_id": rid}
        S = {a: settle(kd, c, pay, gone) for a, (kd, c) in plans(marks, gone).items()}
        S["出した買い目"] = (sc["stake"] - sc["refund"], sc["return"] - sc["refund"]) if sc["stake"] - sc["refund"] > 0 else None
        for nm, rule in (("型：◎の単複1点", "tanpuku"), ("型：ワイド◎-〇（割れたら買わない）", "wide"), ("型：今（12/26〜）", "mix")):
            S[nm] = None if skip else rule_result(pred, race, rule, pay, gone)
        allbuy = dict(pred, blend=dict(bl, kind=""))  # 割れたの判定を外したもの
        S["型：今（割れても買う）"] = None if skip else rule_result(allbuy, race, "mix", pay, gone)
        S["付け直し｜型：ワイド◎-〇（割れたら買わない）"] = None if skip else rule_result(q, race, "wide", pay, gone)
        S["付け直し｜型：今（12/26〜）"] = None if skip else rule_result(q, race, "mix", pay, gone)
        for a in ("単勝◎", "複勝◎", "ワイド◎-〇", "3連複◎→〇▲→〇▲△"):
            S[f"付け直し｜{a}"] = settle(*plans(q.get("marks") or {}, gone)[a], pay, gone) if qhon and qhon[0] not in gone and a in plans(q.get("marks") or {}, gone) else None
        order = sorted((n for n in pod if n in runs), key=lambda n: (pod[n], n))
        if len(order) >= 5:  # 人気の順をそのまま印に見立てたもの（予想した時点の人気）
            fm = {"◎": order[0], "〇": order[1], "▲": order[2], "△": order[3:5]}
            P = plans(fm, gone)
            for a in ("単勝◎", "複勝◎", "ワイド◎-〇", "馬連◎-〇", "3連複◎→〇▲→〇▲△"):
                S[f"人気順｜{a}"] = settle(*P[a], pay, gone)
        S["AIだけの◎｜単勝"] = settle("単勝", [(aih,)], pay, gone) if aih else None
        S["AIだけの◎｜複勝"] = settle("複勝", [(aih,)], pay, gone) if aih else None
        k.update(S)
        kai.append(k)

    HERE.joinpath("tables").mkdir(exist_ok=True)

    def dump(name, rows, cols=None):
        cols = cols or list(rows[0])
        with (HERE / name).open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
    dump("races.csv", races)
    dump("horses.csv", horses)
    names_ = list(dict.fromkeys(a for k in kai for a in k if a != "race_id"))
    dump("kaikata.csv", [{"race_id": k["race_id"], **{f"{a}|{t}": (k[a][i] if k.get(a) else "") for a in names_ for i, t in enumerate(("購入", "払戻"))}} for k in kai])
    # 中央で予想そのものが無い開催日
    jd = {r["開催日"] for r in races if r["主催"] == "中央"}
    for dd in sorted((ROOT / "data/results").iterdir()):
        if FROM <= dd.name <= TO and dd.name not in jd:
            n = len(list(dd.glob("jra_*.json")))
            if n:
                gaps[f"中央の結果はあるが、予想を出していない（{dd.name}）"] += n
    for a, b in pop_check.items():
        gaps[f"確かめ：地方の人気（のちの出馬表の記録）が{a}"] += b
    with (HERE / "tables/data_gaps.csv").open("w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows([["項目", "件数"], ["表に入れたレース", len(races)], ["表に入れた馬", len(horses)], *gaps.items()])
    print(len(races), len(horses))
    for a, b in gaps.items():
        print(a, b)


if __name__ == "__main__":
    main()
