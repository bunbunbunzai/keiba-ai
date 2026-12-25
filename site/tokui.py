"""「AIの得意・不得意」（/tokui/、2026-12-25〜）の数字と表。

◎がどんな条件でよく走り、どんな条件で走らないかを、悪い数字も含めて全レースの記録から数える。組み立てのたびに計算し直す。
- 数えるのは、◎の決め方が今と同じ期間（site/build.py の HONMEI_FROM から）で、結果が出たレース。見送りと、◎が取消・除外のレースは除く。
  買い目を出さなかった（AIと人気の見立てが割れた）レースも、◎は付けているので数える。
- 「100円ずつ」は、◎を毎回100円買ったときの1レースあたりの平均の戻り。
- 100レース未満の条件は表に「（参考）」と付け、まとめの箇条書きには出さない。
載せないと決めたもの：「人気なのにAIが無印の馬」（予想の後に人気が落ちた馬が多い）、競馬場ごとの買い方（前半と後半で入れ替わる）。
テストは tests/test_tokui.py。もとの点検は claude/project-thread-ut2ork ブランチの analysis/soutenken-2026-12。
"""
from __future__ import annotations

import unicodedata
from collections import Counter, defaultdict
from html import escape
from typing import Callable, Iterable

import jitsuryoku as J
import strategy  # noqa: F401（scraper/ を読み込めるようにする）
import score as SC

MIN_N = 100      # これより少ない条件は「参考」
GAP = 0.05       # まとめに出すのは、全体の3着以内の割合と5ポイント以上違う条件だけ
TRACKS = ("良", "稍重", "重", "不良")
_TRACK = {"良": "良", "稍": "稍重", "稍重": "稍重", "重": "重", "不": "不良", "不良": "不良"}
CONFS = ("A", "B", "C")
KINDS = ("地方のダート", "地方の芝", "中央のダート", "中央の芝", "中央の障害", "ばんえい")
POPS = ("1番人気", "2番人気", "3番人気", "4〜5番人気", "6番人気以下")
DISTS = ("1000m以下", "1001〜1300m", "1301〜1400m", "1401〜1600m", "1601〜1800m", "1801m以上")
FIELDS = ("7頭以下", "8〜9頭", "10〜11頭", "12〜13頭", "14頭以上")


def _track(v) -> str:
    return _TRACK.get(str(v or "").strip(), "")


def _venue(v) -> str:
    return str(v or "").replace("帯広ば", "帯広")


def _band(v, tops: tuple, labels: tuple) -> str:
    if not v:
        return ""
    return next((lab for t, lab in zip(tops, labels) if v <= t), labels[-1])


def dist_band(r: dict) -> str:
    return _band(r["dist"], (1000, 1300, 1400, 1600, 1800), DISTS)


def field_band(r: dict) -> str:
    return _band(r["field"], (7, 9, 11, 13), FIELDS)


def pop_band(r: dict) -> str:
    return _band(r["pop"], (1, 2, 3, 5), POPS)


def track_index(preds: Iterable[dict]) -> dict:
    """{(日付, 競馬場, R): 馬場}。地方の結果には馬場が無いことがあるので、あとの出馬表に載った近走の記録から補う。"""
    c: dict = defaultdict(Counter)
    for p in preds:
        for h in (p.get("_race") or {}).get("horses") or []:
            for x in h.get("past") or []:
                rid, t = str(x.get("race_id") or ""), _track(x.get("track"))
                if t and rid[-2:].isdigit():
                    c[(str(x.get("date") or "").replace("-", ""), _venue(x.get("venue")), int(rid[-2:]))][t] += 1
    return {k: v.most_common(1)[0][0] for k, v in c.items()}


def _odds(p: dict, race: dict) -> dict[int, float]:
    """予想に使った単勝オッズ。記録が無ければ、出馬表のオッズ（ほぼ全頭そろっているときだけ）。"""
    od = (p.get("blend") or {}).get("odds")
    if od:
        return {int(k): float(v) for k, v in od.items()}
    hs = [h for h in race.get("horses") or [] if h.get("number") is not None]
    out = {}
    for h in hs:
        try:
            o = float(h.get("odds") or 0)
        except (TypeError, ValueError):
            continue
        if o > 0:
            out[int(h["number"])] = o
    return out if len(hs) >= 3 and len(out) >= max(3, len(hs) - 1) else {}


def _one(v):
    return v[0] if isinstance(v, list) and v else None if isinstance(v, list) else v


def make_row(d: str, p: dict, tracks: dict | None = None) -> dict | None:
    """1レース分の行。数えないレース（見送り・結果待ち・取りやめ・◎が取消や除外）は None。"""
    race, res, marks = p.get("_race") or {}, p.get("_result") or {}, p.get("marks") or {}
    pay = res.get("payouts") or {}
    hon = _one(marks.get("◎"))
    if p.get("confidence") not in CONFS or hon is None or not pay.get("単勝"):
        return None
    hon = int(hon)
    fin = {int(x["number"]): str(x.get("finish")).strip() for x in res.get("rows") or [] if x.get("number") is not None}
    if not fin:  # 着順の表が空のレースは、3連単の払戻（1着-2着-3着）から3着までを入れる
        for x in pay.get("3連単") or []:
            fin.update({int(n): str(i) for i, n in enumerate(str(x["combo"]).split("-"), 1)})
    # 地方の結果は、取消・除外も、中止・失格も着順が「-」で、着差の欄で見分ける。中止・失格は走った馬なので外れとして数える
    gone = {int(x) for x in pay.get("_refund") or []} | {int(x) for x in SC.scratched(res.get("rows") or [])}
    if hon in gone:
        return None
    fin = {n: f if f.isdigit() else "中止" for n, f in fin.items()}
    pl = J.place(fin, hon)
    if pl is None:
        return None
    field = len([h for h in race.get("horses") or [] if h.get("number") is not None and int(h["number"]) not in gone])
    venue = _venue(p.get("venue") or race.get("venue"))
    rno = int(p.get("race_no") or race.get("race_no") or 0)
    jra, banei = str(p.get("race_id", "")).startswith("jra"), venue.startswith("帯広")
    text = unicodedata.normalize("NFKC", " ".join(str(x or "") for x in (race.get("title_text"), p.get("race_name"), race.get("race_name"), race.get("conditions"))))
    surface = str(race.get("surface") or "")[:1]
    if banei:
        kind = "ばんえい"
    elif jra and (surface == "障" or "障害" in text):
        kind = "中央の障害"  # 障害戦の出馬表は「芝」「ダ」と入っていることがある
    else:
        kind = {"芝": "芝", "ダ": "ダート"}.get(surface, "")
        kind = f"{'中央' if jra else '地方'}の{kind}" if kind else ""
    od = _odds(p, race)
    marked = {int(n) for v in marks.values() for n in (v if isinstance(v, list) else [v]) if n is not None}
    winners = [n for n, f in fin.items() if f == "1"]

    def yen(k: str) -> int:
        return sum(int(x.get("yen") or 0) for x in pay.get(k) or [] if str(x.get("combo")).strip() == str(hon))

    return {"d": d, "venue": "帯広（ばんえい）" if banei else venue, "jra": jra, "kind": kind,
            "dist": None if banei else int(race.get("distance") or 0) or None, "field": field or None,
            "pop": sorted(od.values()).index(od[hon]) + 1 if hon in od else None,
            "track": "" if banei else _track(res.get("track")) or _track(race.get("track")) or (tracks or {}).get((d, venue, rno), ""),
            "conf": p["confidence"], "win": pl == 1, "top3": pl <= 3, "tan": yen("単勝"), "fuku": yen("複勝"),
            "unmarked": bool(winners) and winners[0] not in marked}


# ---------- 集計 ----------
def total(rows: list[dict]) -> dict:
    n = len(rows)
    return {"n": n, **{k: sum(r[k] for r in rows) for k in ("win", "top3", "tan", "fuku", "unmarked")}}


def group(rows: Iterable[dict], key: str | Callable[[dict], str], order: tuple = ()) -> list[tuple[str, dict]]:
    """条件ごとの集計。order があればその順、無ければ3着以内の割合の高い順。分からない（空の）レースは入れない。"""
    g = defaultdict(list)
    for r in rows:
        k = key(r) if callable(key) else r[key]
        if k:
            g[k].append(r)
    out = {k: total(v) for k, v in g.items()}
    if order:
        return [(k, out[k]) for k in order if k in out]
    return sorted(out.items(), key=lambda kv: -kv[1]["top3"] / kv[1]["n"])


def yen100(s: int, n: int) -> str:
    return f"{s / n:.1f}円" if n else "―"


def table(rows: list[dict], key, label: str, order: tuple = (), unmarked: bool = False) -> str:
    trs = "".join(
        f"<tr><td>{escape(k)}{'（参考）' if v['n'] < MIN_N else ''}</td><td>{v['n']:,}</td><td>{J.pct(v['win'], v['n'])}</td><td><b>{J.pct(v['top3'], v['n'])}</b></td>"
        f"<td>{yen100(v['tan'], v['n'])}</td><td>{yen100(v['fuku'], v['n'])}</td>" + (f"<td>{J.pct(v['unmarked'], v['n'])}</td>" if unmarked else "") + "</tr>"
        for k, v in group(rows, key, order))
    if not trs:
        return ""
    return (f"<div class='scroll wr tk'><table><thead><tr><th>{label}</th><th>レース</th><th>◎が1着</th><th>◎が3着以内</th><th>単勝を100円ずつ</th><th>複勝を100円ずつ</th>"
            + ("<th>無印の馬が勝った</th>" if unmarked else "") + f"</tr></thead><tbody>{trs}</tbody></table></div>")


def highlights(rows: list[dict]) -> tuple[list[str], list[str]]:
    """まとめの箇条書き（◎がよく走った条件・あまり走らなかった条件）。100レース以上の条件だけから、3つずつまで。"""
    t = total(rows)
    if not t["n"]:
        return [], []
    base = t["top3"] / t["n"]
    c = [(k, v) for key, fmt in (("venue", "{}"), (lambda r: "" if r["kind"] == "ばんえい" else r["kind"], "{}"), (dist_band, "{}のレース"),
                                 (field_band, "{}のレース"), (pop_band, "◎が{}のレース"))
         for k, v in ((fmt.format(k), v) for k, v in group(rows, key)) if v["n"] >= MIN_N]
    rate = {k: v["top3"] / v["n"] for k, v in c}
    line = lambda k, v: f"{k}：3着以内{J.pct(v['top3'], v['n'])}（{v['n']:,}レース）"  # noqa: E731
    c.sort(key=lambda kv: -rate[kv[0]])
    good = [line(k, v) for k, v in c if rate[k] >= base + GAP][:3]
    bad = [line(k, v) for k, v in reversed(c) if rate[k] <= base - GAP][:3]
    # 印を付けなかった馬が勝つことが、全体の1.5倍より多い競馬場
    um = [(k, v) for k, v in group(rows, "venue") if v["n"] >= MIN_N and v["unmarked"] / v["n"] > 1.5 * t["unmarked"] / t["n"]]
    if um:
        k, v = max(um, key=lambda kv: kv[1]["unmarked"] / kv[1]["n"])
        bad.append(f"{k}：印を付けなかった馬が{J.pct(v['unmarked'], v['n'])}のレースで勝った（{v['n']:,}レース）")
    return good, bad


def _md(d: str) -> str:
    return f"{int(d[4:6])}月{int(d[6:8])}日"


def lead(rows: list[dict]) -> str:
    t, ds = total(rows), [r["d"] for r in rows]
    n = t["n"]
    tan, fuku = t["tan"] / n, t["fuku"] / n
    s = (f"{_md(min(ds))}から{_md(max(ds))}までの{n:,}レースで、AIの◎は{J.pct(t['win'], n)}が1着、{J.pct(t['top3'], n)}が3着以内でした。"
         f"◎を毎回100円ずつ買うと、戻ったのは単勝で平均{tan:.1f}円、複勝で平均{fuku:.1f}円です。")
    if tan < 100 and fuku < 100:
        s += "どちらも100円に届かず、買い続けるとお金は減っています。"
    return s


def sections(rows: list[dict]) -> str:
    """ページの中身（見出しの下から）。rows が空なら空文字。"""
    if not rows:
        return ""
    good, bad = highlights(rows)
    ul = lambda xs: "<ul>" + "".join(f"<li>{escape(x)}</li>" for x in xs) + "</ul>"  # noqa: E731
    out = f"<p class='answer'>{escape(lead(rows))}</p>"
    if good or bad:
        out += ("<section class='card'>" + (f"<h2>◎がよく走った条件</h2>{ul(good)}" if good else "") + (f"<h2>◎があまり走らなかった条件</h2>{ul(bad)}" if bad else "")
                + f"<p class='meta'>{MIN_N}レース以上ある条件だけから選んでいます。</p></section>")

    def sec(title: str, tb: str, note: str = "") -> str:
        return f"<section class='card'><h2>{title}</h2>{f'<p>{note}</p>' if note else ''}{tb}</section>" if tb else ""
    nar, jra = [r for r in rows if not r["jra"]], [r for r in rows if r["jra"]]
    few = jra and all(v["n"] < MIN_N for _, v in group(jra, "venue"))
    dirt = [r for r in rows if r["kind"].endswith("ダート")]
    unknown = sum(not r["track"] for r in dirt)
    out += (sec("自信度ごとの成績", table(rows, "conf", "自信度", CONFS))
            + sec("地方の競馬場ごとの成績", table(nar, "venue", "競馬場", unmarked=True), "「無印の馬が勝った」は、AIが印を付けなかった馬が1着になったレースの割合です。")
            + sec("中央の競馬場ごとの成績", table(jra, "venue", "競馬場", unmarked=True),
                  f"どの競馬場もまだ{MIN_N}レースに届いていないので、すべて参考の数字です。" if few else "")
            + sec("芝・ダートごとの成績", table(rows, "kind", "コース", KINDS))
            + sec("距離ごとの成績（ばんえいを除く）", table(rows, dist_band, "距離", DISTS))
            + sec("出走頭数ごとの成績", table(rows, field_band, "頭数", FIELDS))
            + sec("◎の人気ごとの成績", table(rows, pop_band, "予想したときの◎の人気", POPS))
            + sec("ダートの馬場状態ごとの成績", table(dirt, "track", "馬場", TRACKS),
                  f"馬場の記録が無い{unknown:,}レースは入れていません。" if unknown else ""))
    out += ("<section class='card'><h2>この数字の見方</h2><ul>"
            "<li>「100円ずつ」は、その条件の◎を毎回100円買ったとき、1レースあたり平均でいくら戻ったかです。100円より少なければ、買い続けるとお金が減ったことになります。</li>"
            "<li>予想は発走の前に公開したものだけを数え、外れたレースも除いていません。</li>"
            "<li>材料が足りずに「見送り」としたレースと、◎が出走を取り消したレースは入れていません。AIと人気の見立てが割れて買い目を出さなかったレースは、◎を付けているので入れています。</li>"
            f"<li>{MIN_N}レース未満の条件には「参考」と付けています。レース数が少ない条件は、1回の高配当で数字が大きく動きます。</li>"
            "<li>これまでの記録で、この先の的中や利益を約束するものではありません。</li></ul></section>")
    return out
