"""特集：高知競馬のファイナルレース（1日の最終レース）を、このサイトが持つ結果から集計した記事を作る。AIは呼ばない。

材料（どれも data/ と results_ledger.csv にあるもの。新しく取得はしない）：
  - data/history/local/<年>/<日付>.jsonl：楽天競馬の過去の成績（history.py。2026-09〜。レース名は無いので、その日の最終レースをファイナルとみなす）
  - data/races・data/results：毎日の出馬表と結果（2026-10-31〜。レース名に「ファイナル」があるものを使う）
  - data/final_odds：発走の約8分前の人気（結果の表に人気が無いときに使う）
  - predictions・results_ledger.csv：このサイトのAI予想と、その成績

毎日の graded ワークフローで作り直し、本文が変わったときだけ updated を今日にする（records_cols.py と同じ）。
"""
from __future__ import annotations

import csv
import json
import re
import statistics as st
import unicodedata
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLS = ROOT / "columns"
JST = timezone(timedelta(hours=9))
SLUG = "kochi-final-race"
SERIES = "kochifinal"
FIRST_DATE = "2026-12-20"
VENUE = "高知"
MIN_RACES = 10  # これより少ないと記事にしない


def _load(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def _int(x):
    try:
        return int(str(x).strip())
    except (TypeError, ValueError):
        return None


def _pay(pay: dict, kind: str) -> int | None:
    v = (pay or {}).get(kind) or []
    if not v:
        return None
    x = v[0]
    return int(x["yen"]) if isinstance(x, dict) else int(x[1])


def collect() -> dict[str, dict[int, dict]]:
    """{日付: {レース番号: レース}}。レース：m（距離）・n（頭数）・rows（fin, num, pop）・pay・name・rid・cls。"""
    days: dict[str, dict[int, dict]] = {}
    for f in sorted((ROOT / "data" / "history" / "local").glob("*/*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("v") != VENUE:
                continue
            rows = [{"fin": r[0], "num": r[1], "pop": r[4]} for r in d.get("rows") or []]
            pay = {k: [[c, y] for c, y in v] for k, v in (d.get("pay") or {}).items()}
            days.setdefault(d["d"], {})[int(d["r"])] = {"m": d.get("m"), "n": d.get("n") or len(rows), "rows": rows, "pay": pay, "name": "", "rid": ""}
    for f in sorted((ROOT / "data" / "races").glob("*/*.json")):
        r = _load(f)
        if not r or r.get("venue") != VENUE:
            continue
        res = _load(ROOT / "data" / "results" / f.parent.name / f.name)
        if not res or not res.get("rows"):
            continue
        day = str(r.get("date", "")).replace("-", "")
        fo = (_load(ROOT / "data" / "final_odds" / f.parent.name / f.name) or {}).get("popularity") or {}
        entry_pop = {h.get("number"): h.get("popularity") for h in r.get("horses") or []}
        rows = []
        for x in res["rows"]:
            num = x.get("number")
            pop = x.get("popularity") or _int(fo.get(str(num))) or entry_pop.get(num)
            rows.append({"fin": x.get("finish"), "num": num, "pop": pop})
        pay = {k: v for k, v in (res.get("payouts") or {}).items() if isinstance(v, list)}
        name = r.get("race_name") or ""
        cm = re.search(r"ファイナルレース\s*(\S+)", name)
        days.setdefault(day, {})[int(r["race_no"])] = {"m": r.get("distance"), "n": len(r.get("horses") or []), "rows": rows, "pay": pay,
                                                       "name": name, "rid": r.get("race_id", ""), "cls": cm.group(1) if cm else ""}
    return days


def split(days: dict) -> tuple[list[dict], list[dict]]:
    """(ファイナル, そのほかの高知のレース)。払戻の無いレース（取りやめ）は外す。"""
    fin, oth = [], []
    for day, rs in sorted(days.items()):
        named = [k for k, v in rs.items() if "ファイナル" in v["name"]]
        last = named[0] if named else max(rs)
        for k, v in rs.items():
            if not _pay(v["pay"], "単勝"):
                continue
            v = dict(v, day=day, r=k)
            (fin if k == last else oth).append(v)
    return fin, oth


def winner(v: dict) -> dict | None:
    return next((x for x in v["rows"] if _int(x["fin"]) == 1), None)


def fav(v: dict) -> int | None:
    """1番人気の着順（分からなければ None）。"""
    x = next((x for x in v["rows"] if _int(x["pop"]) == 1), None)
    return _int(x["fin"]) if x else None


def summary(rs: list[dict]) -> dict:
    favs = [f for f in (fav(v) for v in rs) if f]
    tan = [_pay(v["pay"], "単勝") for v in rs]
    san = [s for s in (_pay(v["pay"], "3連単") for v in rs) if s]
    wp = [_int(w["pop"]) for w in (winner(v) for v in rs) if w and _int(w["pop"])]
    return {"n": len(rs), "field": st.mean(v["n"] for v in rs), "fav_n": len(favs), "fav_win": sum(f == 1 for f in favs),
            "fav_top3": sum(f <= 3 for f in favs), "tan_med": st.median(tan), "san_med": st.median(san) if san else 0,
            "san_n": len(san), "san_10man": sum(s >= 100000 for s in san), "san_max": max(san) if san else 0,
            "low_win": sum(p >= 5 for p in wp), "wp_n": len(wp)}


def pct(a: int, b: int) -> str:
    return f"{a / b * 100:.0f}%" if b else "―"


def yen(x) -> str:
    return f"{int(x):,}円"


def jdate(d: str) -> str:
    return f"{int(d[4:6])}月{int(d[6:8])}日"


def wd(d: str) -> str:
    return "月火水木金土日"[datetime.strptime(d, "%Y%m%d").weekday()]


def ai_marks(fin: list[dict]) -> tuple[list[tuple[dict, dict, dict | None]], dict]:
    """ファイナルのうち、このサイトがAI予想を出したもの：[(レース, 予想, ◎の結果の行)] と、成績の記録（results_ledger.csv）の集計。"""
    led = {}
    p = ROOT / "results_ledger.csv"
    if p.exists():
        with p.open(encoding="utf-8") as fh:
            led = {r["race_id"]: r for r in csv.DictReader(fh)}
    out, stake, ret, hit, nled = [], 0, 0, 0, 0
    for v in fin:
        if not v.get("rid"):
            continue
        pr = _load(ROOT / "predictions" / v["day"] / f"{v['rid']}.json")
        if not pr:
            continue
        hon = (pr.get("marks") or {}).get("◎")
        row = next((x for x in v["rows"] if x["num"] == hon), None)
        out.append((v, pr, row))
        lr = led.get(v["rid"])
        if lr and int(lr.get("stake") or 0) > 0:
            nled += 1
            stake += int(lr["stake"])
            ret += int(lr.get("return") or 0)
            hit += int(lr.get("return") or 0) > 0
    return out, {"n": nled, "stake": stake, "ret": ret, "hit": hit}


def ai_other(oth: list[dict]) -> tuple[int, int, int]:
    """そのほかの高知のレースの◎：(レース数, 1着, 3着内)。"""
    n = w = t = 0
    for v in oth:
        if not v.get("rid"):
            continue
        pr = _load(ROOT / "predictions" / v["day"] / f"{v['rid']}.json")
        if not pr:
            continue
        hon = (pr.get("marks") or {}).get("◎")
        f = next((_int(x["fin"]) for x in v["rows"] if x["num"] == hon), None)
        if not f:
            continue
        n += 1
        w += f == 1
        t += f <= 3
    return n, w, t


def cls_of(v: dict) -> str:
    """レース名から取ったクラス（「Ｃ３ －２０記者選抜」→「C3」）。"""
    return re.sub(r"\s*-.*", "", unicodedata.normalize("NFKC", v.get("cls") or "")).strip()


def race_url(v: dict) -> str:
    d = v["day"]
    return f"/{d[:4]}/{d[4:6]}/{d[6:8]}/kochi/{v['r']:02d}r/"


def build(today: str) -> tuple[str, str, str, str] | None:
    fin, oth = split(collect())
    if len(fin) < MIN_RACES:
        return None
    F, O = summary(fin), summary(oth)
    first, last = fin[0]["day"], fin[-1]["day"]
    span = f"{int(first[:4])}年{jdate(first)}〜{int(last[:4]) if last[:4] != first[:4] else ''}{'年' if last[:4] != first[:4] else ''}{jdate(last)}"
    ai, led = ai_marks(fin)
    on, ow, ot = ai_other(oth)
    aw = sum(1 for _, _, r in ai if r and _int(r["fin"]) == 1)
    at = sum(1 for _, _, r in ai if r and (_int(r["fin"]) or 99) <= 3)
    an = sum(1 for _, _, r in ai if r and _int(r["fin"]))

    title = (f"高知競馬のファイナルレースは荒れる？1番人気の勝率{pct(F['fav_win'], F['fav_n'])}・3連単の中央値{yen(F['san_med'])}【特集】")
    desc = (f"高知競馬の1日の最終レース「ファイナルレース」{F['n']}レース（{span}）を、ほかの高知のレースと比べた。"
            f"1番人気の勝率は{pct(F['fav_win'], F['fav_n'])}（ほかのレースは{pct(O['fav_win'], O['fav_n'])}）、"
            f"3連単の中央値は{yen(F['san_med'])}（同{yen(O['san_med'])}）。距離別の傾向と全レースの結果、このサイトのAI予想の成績も載せた。")
    lead = (f"高知競馬では、毎開催日の最後のレースが「ファイナルレース」という名前で行われる。{span}の{F['n']}レースを数えると、"
            f"1番人気が勝ったのは{F['fav_win']}回（勝率{pct(F['fav_win'], F['fav_n'])}）で、同じ高知のほかのレース（{pct(O['fav_win'], O['fav_n'])}）の半分ほど。"
            f"3連単の配当の真ん中の値（中央値）は{yen(F['san_med'])}で、ほかのレースの{F['san_med'] / O['san_med']:.0f}倍だった。")

    cls_cnt = Counter(cls_of(v) for v in fin if v.get("cls"))
    named = [v for v in fin if v.get("name")]
    unnamed = [v for v in fin if not v.get("name")]
    posts = Counter()
    for v in named:
        r = _load(ROOT / "data" / "races" / v["day"] / f"{v['rid']}.json") or {}
        if r.get("post_time"):
            posts[r["post_time"]] += 1
    post = posts.most_common(1)[0][0] if posts else ""

    b = []
    b.append("## ファイナルレースとは\n")
    b.append("- 高知競馬（高知県競馬組合）の、その日のいちばん最後のレース。出馬表のレース名に「ファイナルレース」と付く")
    if post:
        b.append(f"- 発走：{post}ごろ（" + ("レース名が分かる全レース" if posts[post] == len(named) else f"{len(named)}レース中{posts[post]}レース") + "。ナイター開催の最後）")
    if cls_cnt:
        b.append("- クラス：" + "・".join(f"{k}が{n}回" for k, n in cls_cnt.most_common()) + f"（レース名が分かる{len(named)}レース）。下のクラスの馬が多く、12頭前後のフルゲートになりやすい")
    dist = Counter(v["m"] for v in fin)
    b.append("- 距離：" + "・".join(f"{m}m（{n}回）" for m, n in sorted(dist.items(), key=lambda t: -t[1])))
    b.append(f"- 平均の出走頭数：{F['field']:.1f}頭（ほかの高知のレースは{O['field']:.1f}頭）")
    b.append("\n> 数字は、このサイトが毎日記録している高知競馬の結果（楽天競馬の成績のページ）から集計した。"
             + (f"{jdate(unnamed[0]['day'])}〜{jdate(unnamed[-1]['day'])}はレース名の記録が無いため、その日の最終レースをファイナルレースとして数えている。" if unnamed else "")
             + "取りやめになったレースは除く。\n")
    b.append("## ほかのレースと比べると\n")
    b.append("| | ファイナル | ほかのレース |\n|---|---|---|")
    b.append(f"| レース数 | {F['n']} | {O['n']} |")
    b.append(f"| 1番人気の勝率 | {pct(F['fav_win'], F['fav_n'])}（{F['fav_win']}勝） | {pct(O['fav_win'], O['fav_n'])}（{O['fav_win']}勝） |")
    b.append(f"| 1番人気の3着内率 | {pct(F['fav_top3'], F['fav_n'])} | {pct(O['fav_top3'], O['fav_n'])} |")
    b.append(f"| 5番人気以下が勝った割合 | {pct(F['low_win'], F['wp_n'])} | {pct(O['low_win'], O['wp_n'])} |")
    b.append(f"| 単勝の配当の中央値 | {yen(F['tan_med'])} | {yen(O['tan_med'])} |")
    b.append(f"| 3連単の配当の中央値 | {yen(F['san_med'])} | {yen(O['san_med'])} |")
    b.append(f"| 3連単が10万円を超えた割合 | {pct(F['san_10man'], F['san_n'])}（{F['san_10man']}回） | {pct(O['san_10man'], O['san_n'])}（{O['san_10man']}回） |")
    b.append("")
    b.append(f"ファイナルレースは、1番人気が勝つのはおよそ{round(F['fav_n'] / max(F['fav_win'], 1))}回に1回。"
             f"ほかのレースでは2回に1回近く勝っているのと比べると、はっきり荒れやすい。3連単の中央値が{yen(F['san_med'])}ということは、"
             "半分のレースで3連単が数万円以上ついたということになる。中央値（真ん中の値）は、まれな大荒れに引っぱられにくい。\n")

    b.append("## 勝った馬の人気\n")
    bands = [("1番人気", 1, 1), ("2〜3番人気", 2, 3), ("4〜6番人気", 4, 6), ("7〜9番人気", 7, 9), ("10番人気以下", 10, 99)]
    wpf = [_int(w["pop"]) for w in (winner(v) for v in fin) if w and _int(w["pop"])]
    wpo = [_int(w["pop"]) for w in (winner(v) for v in oth) if w and _int(w["pop"])]
    b.append("| 勝ち馬の人気 | ファイナル | ほかのレース |\n|---|---|---|")
    for lab, lo, hi in bands:
        a = sum(lo <= p <= hi for p in wpf)
        c = sum(lo <= p <= hi for p in wpo)
        b.append(f"| {lab} | {a}回（{pct(a, len(wpf))}） | {c}回（{pct(c, len(wpo))}） |")
    b.append("")

    b.append("## 距離別\n")
    b.append("| 距離 | レース数 | 1番人気の勝率 | 3連単の中央値 |\n|---|---|---|---|")
    for m, _ in sorted(dist.items()):
        s = summary([v for v in fin if v["m"] == m])
        b.append(f"| {m}m | {s['n']} | {pct(s['fav_win'], s['fav_n'])} | {yen(s['san_med'])} |")
    b.append("\nレース数が少ない距離は、1〜2レースの結果で数字が大きく動く。\n")

    b.append("## このサイトのAI予想の成績\n")
    if an:
        b.append(f"このサイトでは高知競馬の全レースをAIが予想している。ファイナルレースの◎（本命）は、{an}レースで1着{aw}回・3着以内{at}回"
                 f"（3着内率{pct(at, an)}）。同じ期間のほかの高知のレースでは、◎は{on}レースで1着{ow}回（勝率{pct(ow, on)}）・3着内率{pct(ot, on)}だった。")
        if led["n"]:
            b.append(f"買い目を出したファイナルレースは{led['n']}レースで、的中{led['hit']}回・回収率{pct(led['ret'], led['stake'])}"
                     f"（1点100円の計算。{yen(led['stake'])}使って{yen(led['ret'])}の払戻）。")
        b.append("ファイナルレースは、このAIにとっても当てにくいレースということになる。外れも含めて、すべての結果を下の表と各レースのページに残している。\n")
        b.append("| 日付 | ◎の人気 | ◎の着順 | 自信度 |\n|---|---|---|---|")
        for v, pr, row in reversed(ai):
            b.append(f"| [{jdate(v['day'])}（{wd(v['day'])}）]({race_url(v)}) | {row['pop'] if row and row.get('pop') else '―'}番人気 | "
                     f"{(row['fin'] + '着') if row and _int(row['fin']) else (row['fin'] if row else '―')} | {pr.get('confidence') or '―'} |")
        b.append("")
    else:
        b.append("このサイトのAI予想が出たファイナルレースは、まだ結果が出ていない。\n")

    b.append("## 全レースの結果\n")
    b.append("| 日付 | 距離 | クラス | 頭数 | 勝ち馬の人気 | 単勝 | 3連単 |\n|---|---|---|---|---|---|---|")
    for v in reversed(fin):
        w = winner(v)
        s = _pay(v["pay"], "3連単")
        dlab = f"{int(v['day'][:4])}年{jdate(v['day'])}（{wd(v['day'])}）"
        dcell = f"[{dlab}]({race_url(v)})" if v.get("rid") else dlab
        c = cls_of(v) or "―"
        b.append(f"| {dcell} | {v['m']}m | {c} | {v['n']}頭 | {(str(w['pop']) + '番人気') if w and w.get('pop') else '―'} | "
                 f"{yen(_pay(v['pay'], '単勝'))} | {yen(s) if s else '―'} |")
    b.append("")

    b.append("## 予想するときのポイント\n")
    b.append(f"- **人気だけで決めない**：1番人気の3着内率は{pct(F['fav_top3'], F['fav_n'])}。軸にしても、{pct(F['fav_n'] - F['fav_top3'], F['fav_n'])}は3着にも入っていない")
    b.append(f"- **点数が増えやすい**：勝ち馬の{pct(F['low_win'], F['wp_n'])}が5番人気以下。人気の馬だけの組み合わせでは取りこぼしやすく、その分、買う点数と金額がふくらみやすい")
    b.append("- **下のクラスの多頭数**：力の差が小さい馬が12頭前後そろうので、展開や枠の内外で着順が入れかわりやすい")
    b.append("- **最終レースの「取り返し」に注意**：その日の負けを最後のレースで取り返そうとして金額を上げるのは、荒れやすいレースほど危ない。金額は先に決めておく")
    b.append("\n> 馬券は20歳から購入できる。このページは集計の結果を紹介するもので、馬券の購入を勧めるものではない。\n")
    b.append("## あわせて読みたい\n")
    b.append("- [高知競馬のAI予想と競馬場ガイド](/venue/kochi/)：次の開催日の全レースの予想と、高知での成績")
    b.append("- [地方競馬の馬券の買い方](/column/guide-chiho-baken-kaikata/)")
    b.append("- [成績・回収率](/results/)：このサイトのAI予想の全成績（外れも含む）")
    return title, desc, lead, "\n".join(b) + "\n"


def write(title: str, desc: str, lead: str, body: str, today: str) -> bool:
    p = COLS / f"{SLUG}.md"
    date, updated = FIRST_DATE, ""
    if p.exists():
        t = p.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", t, re.S)
        if m:
            if m.group(2).strip() == body.strip():
                return False
            d = re.search(r"^date:\s*(\S+)", m.group(1), re.M)
            date = d.group(1) if d else date
        updated = today
    meta = {"title": title, "description": desc, "lead": lead, "date": date}
    if updated and updated > date:
        meta["updated"] = updated
    meta.update({"draft": "false", "order": 1, "series": SERIES, "hero": "g-dirt-seaside"})
    head = "\n".join(f"{k}: {str(v).replace(chr(10), ' ')}" for k, v in meta.items())
    p.write_text(f"---\n{head}\n---\n{body}", encoding="utf-8")
    return True


def main() -> None:
    today = datetime.now(JST).strftime("%Y-%m-%d")
    got = build(today)
    if not got:
        print("ファイナルレースの結果が少ないので作らない")
        return
    print("wrote" if write(*got, today) else "変更なし", SLUG)


if __name__ == "__main__":
    main()
