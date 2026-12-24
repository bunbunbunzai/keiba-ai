"""馬券の計算ツール（/keisan/ と、その下の6ページ）。

- 点数計算（/keisan/tensu/）・合成オッズ（/keisan/odds/）：2026-12-04 追加（競合との比較。docs/superpowers/specs/2026-12-04-competitor-gap-design.md）
- 期待値（/keisan/kitaichi/）・回収率シミュレーター（/keisan/sim/）・収支ノート（/keisan/shushi/）・税金（/keisan/zeikin/）と入口（/keisan/）：
  同じ日に追加（docs/superpowers/specs/2026-12-04-more-tools-design.md）
計算はブラウザの site/keisan.js がする（テストは tests/keisan.test.js）。ページに文字で置く早見表・表は、この中の関数と
site/sitekit.py の box_points・nagashi_points・synthetic_odds で作る（テストは tests/test_keisan.py）。両方とも同じ式。
"""
from __future__ import annotations

import hashlib
import json
from html import escape

import sitekit

UPDATED = "2026-12-04"  # ページの中身（説明・早見表）を変えたら更新する
HUB, TENSU, ODDS = "/keisan/", "/keisan/tensu/", "/keisan/odds/"
EV, SIM, SHUSHI, ZEIKIN = "/keisan/kitaichi/", "/keisan/sim/", "/keisan/shushi/", "/keisan/zeikin/"

# 用語のページから計算へ（#の後ろは、開いたときに選んでおく買い方。keisan.js の PRESET と同じ名前）
GLOSS_LINK = {
    "box": (TENSU + "#box", "ボックスの点数を計算する"),
    "nagashi": (TENSU + "#nagashi", "流しの点数を計算する"),
    "formation": (TENSU + "#formation", "フォーメーションの点数を計算する"),
    "multi": (TENSU + "#multi", "マルチの点数を計算する"),
    "odds": (ODDS, "合成オッズと、払戻をそろえる買い方を計算する"),
    "kitaichi": (EV, "オッズと勝つ確率から期待値を計算する"),
    "kaishuritsu-gen": (SHUSHI, "自分の回収率を記録して計算する（収支ノート）"),
    "haraimodoshi": (ZEIKIN, "払戻金にかかる税金（一時所得）の目安を計算する"),
}

CSS = (
    ".calc [hidden]{display:none!important}"  # 下の display の指定が hidden より強いため
    ".calc .calc-f{display:flex;flex-wrap:wrap;gap:10px 16px;margin:10px 0;align-items:flex-end}"
    ".calc label{display:grid;gap:4px;font-size:13px;font-weight:700}"
    ".calc label>span{display:flex;align-items:center;gap:4px;font-weight:400}.calc label small{font-weight:400;color:var(--mut)}"
    ".calc input,.calc select,.calc textarea{font:inherit;font-weight:400;font-size:16px;padding:6px 8px;border:1px solid var(--line);border-radius:8px;background:var(--panel);color:var(--fg)}"
    ".calc input[type=number]{width:5.5em}.calc input[type=text]{width:8.5em}.calc label.wide{flex:1 1 220px}.calc label.wide input{width:100%}"
    ".calc textarea{width:100%;resize:vertical}.calc input[name=c1],.calc input[name=c2],.calc input[name=c3]{width:11em}"
    ".calc label.chk{display:flex;align-items:center;gap:6px;padding-bottom:6px}.calc label.chk input,.calc .chks input{width:20px;height:20px}"
    ".calc fieldset.chks{border:0;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center}"
    ".calc fieldset.chks legend{font-size:13px;font-weight:700;padding:0;margin-bottom:4px}.calc .chks label{display:flex;align-items:center;gap:4px;font-weight:400;font-size:15px}"
    ".calc button{font:inherit;font-weight:700;padding:8px 14px;border:1px solid var(--acc);border-radius:8px;background:var(--panel);color:var(--acc);cursor:pointer;min-height:40px}"
    ".calc button.add{background:var(--acc);color:var(--on-acc)}.calc button.danger{border-color:var(--hit);color:var(--hit)}"
    ".calc button.del{padding:4px 10px;min-height:32px;font-weight:400}.calc details{margin:6px 0}.calc details>summary{cursor:pointer;color:var(--acc);padding:6px 0}"
    ".calc-out{margin:12px 0 0;padding:10px 12px;background:var(--acc-soft);border-left:4px solid var(--acc)}"
    ".calc-out b{font-size:22px;margin-right:8px}.calc-out small{display:block;color:var(--mut);font-size:12px;margin-top:2px}"
    ".calc-out p{margin:0 0 6px}.calc-out table{margin:6px 0}.calc-out tr.tg td{color:var(--hit);font-weight:700}"
    ".calc .tx-required,.calc .tx-resident{font-weight:700}.calc td.num{text-align:right}"
    ".hy td,.hy th{text-align:right}.hy th:first-child,.hy thead th{text-align:left}"
    ".tools{list-style:none;padding:0;margin:0;display:grid;gap:10px}"
    ".tools li{border:1px solid var(--line);background:var(--panel);padding:12px 14px;border-radius:8px}"
    ".tools a b{font-size:17px}.tools span{display:block;margin-top:4px}.tools small{display:block;color:var(--mut);margin-top:4px}"
)


# ---------------- 計算ツールに使うデータ（ビルドのときに、集めた予想と結果から作る） ----------------
ODDS_BANDS = [(1.0, 1.5, "1.0〜1.4倍"), (1.5, 2.0, "1.5〜1.9倍"), (2.0, 3.0, "2.0〜2.9倍"), (3.0, 4.0, "3.0〜3.9倍"),
              (4.0, 6.0, "4.0〜5.9倍"), (6.0, 8.0, "6.0〜7.9倍"), (8.0, 10.0, "8.0〜9.9倍"), (10.0, 15.0, "10〜14.9倍"),
              (15.0, 20.0, "15〜19.9倍"), (20.0, 30.0, "20〜29.9倍"), (30.0, 50.0, "30〜49.9倍"), (50.0, 100.0, "50〜99.9倍"),
              (100.0, float("inf"), "100倍以上")]
_SCRATCH = ("取消", "除外")


def _odds(h: dict) -> float | None:
    try:
        o = float(h.get("odds"))
    except (TypeError, ValueError):
        return None
    return o if o >= 1 else None


def odds_band_stats(by_date: dict, since: str) -> list[dict]:
    """予想に使った単勝オッズの帯ごとに、走った馬の数・勝った数・3着内の数・単勝の払戻の合計（100円ずつ買った場合）。
    取消・除外の馬と、着順の分からない馬は数えない。最終オッズではない（予想を出したときのオッズ）。"""
    out = [{"lo": lo, "hi": hi, "label": lb, "n": 0, "win": 0, "top3": 0, "ret": 0} for lo, hi, lb in ODDS_BANDS]
    for d, ps in by_date.items():
        if d < since:
            continue
        for p in ps:
            res = p.get("_result") or {}
            if not res.get("payouts"):
                continue
            win = {str(x.get("combo")): int(x.get("yen") or 0) for x in res["payouts"].get("単勝") or [] if isinstance(x, dict)}
            hs = {h.get("number"): h for h in (p.get("_race") or {}).get("horses") or []}
            for row in res.get("rows") or []:
                fin = str(row.get("finish") or "")
                if not (fin.isdigit() or fin in ("中止", "失格")) or any(w in fin for w in _SCRATCH):
                    continue
                o = _odds(hs.get(row.get("number")) or {})
                if o is None:
                    continue
                b = next(x for x in out if x["lo"] <= o < x["hi"])
                b["n"] += 1
                b["win"] += fin == "1"
                b["top3"] += fin in ("1", "2", "3")
                b["ret"] += win.get(str(row.get("number")), 0) if fin == "1" else 0
    return out


def _scored(p: dict) -> dict | None:
    sc = p.get("_score")
    return sc if sc and "stake" in sc and not sc.get("voided") else None


def _venue(p: dict) -> str:
    return p.get("venue") or (p.get("_race") or {}).get("venue") or ""


def _pay(res: dict, kind: str, no) -> int:
    return sum(int(x.get("yen") or 0) for x in (res.get("payouts") or {}).get(kind) or []
               if isinstance(x, dict) and str(x.get("combo")) == str(no))


def sim_data(by_date: dict, since: str, scored=_scored, venue_of=_venue) -> dict:
    """回収率シミュレーター（/keisan/sim/）のデータ。1レース1行で、site/keisan.js の simulate と同じ並び：
    [日付, 競馬場の番号, 中央か, 自信度, ◎の単勝オッズ×10, ◎の人気, ◎の着順, ◎の単勝払戻, ◎の複勝払戻,
     サイトの購入額, サイトの払戻, 頭数, 芝0・ダ1・障2, ◎が取消・除外, サイトの的中]。
    ◎があって払戻の出たレースだけ。人気は結果の人気、無ければ予想時点の単勝オッズの順位、どちらも無ければ0。"""
    venues: list[str] = []
    rows: list[list] = []
    days = []
    for d in sorted(by_date):
        if d < since:
            continue
        for p in by_date[d]:
            res = p.get("_result") or {}
            hon = (p.get("marks") or {}).get("◎")
            if not res.get("payouts") or hon is None:
                continue
            v = venue_of(p)
            if v not in venues:
                venues.append(v)
            hs = (p.get("_race") or {}).get("horses") or []
            rr = {r.get("number"): r for r in res.get("rows") or [] if r.get("number") is not None}
            me = rr.get(hon) or {}
            fin_s = str(me.get("finish") or "")
            refund = {str(x) for x in (res.get("payouts") or {}).get("_refund") or []}
            scratched = any(w in fin_s for w in _SCRATCH) or str(hon) in refund
            o = _odds(next((h for h in hs if h.get("number") == hon), {}) or {})
            pop = me.get("popularity") or 0
            if not pop and o is not None:
                pop = 1 + sum(1 for h in hs if (_odds(h) or 0) and _odds(h) < o)
            sc = scored(p) or {}
            stake = int(sc.get("stake") or 0)
            ret = int(sc.get("return") or 0) if stake else 0
            hc = sc.get("hit_count")
            site_hit = (int(hc) > 0 if hc is not None else ret > 0) if stake else False
            surf = {"芝": 0, "ダ": 1, "障": 2}.get((p.get("_race") or {}).get("surface"), 3)
            rows.append([int(d), venues.index(v), int(str(p.get("race_id", "")).startswith("jra_")), p.get("confidence") or "-",
                         int(round(o * 10)) if o is not None else 0, int(pop or 0), int(fin_s) if fin_s.isdigit() else 0,
                         _pay(res, "単勝", hon), _pay(res, "複勝", hon), stake, ret, len(rr), surf, int(scratched), int(site_hit)])
            days.append(d)
    return {"from": min(days) if days else "", "to": max(days) if days else "", "venues": venues, "rows": rows}


def sim_table(rows: list[list], since: str) -> list[dict]:
    """シミュレーターのページに文字で置く表：◎の単勝・複勝を100円ずつ買った場合の回収率（%）を、全体・中央・地方・自信度別に。
    自信度A〜Cのレース（見送りを除く）で、◎が取消・除外のレースは返還なので数えない。site/keisan.js の simulate と同じ数え方。"""
    groups = [("すべて", lambda r: True), ("中央（JRA）", lambda r: r[2] == 1), ("地方", lambda r: r[2] == 0),
              ("自信度A", lambda r: r[3] == "A"), ("自信度B", lambda r: r[3] == "B"), ("自信度C", lambda r: r[3] == "C")]
    use = [r for r in rows if r[0] >= int(since) and r[3] in ("A", "B", "C") and not r[13]]
    out = []
    for label, ok in groups:
        g = [r for r in use if ok(r)]
        n = len(g)
        out.append({"label": label, "n": n, "tan": sum(r[7] for r in g) / n if n else None, "fuku": sum(r[8] for r in g) / n if n else None})
    return out


def ichiji(income: int, cost: int, other_income: int = 0, other_cost: int = 0) -> dict:
    """一時所得（国税庁 No.1490）。site/keisan.js の ichiji と同じ計算。half は総所得金額に足す額。"""
    gain = income + other_income - cost - other_cost
    deduction = min(500000, max(0, gain))
    amount = max(0, gain - deduction)
    return {"gain": gain, "deduction": deduction, "amount": amount, "half": amount / 2 if amount % 2 else amount // 2}


def _pts(x: int) -> str:
    return f"{x:,}点" if x else "-"


def box_table() -> str:
    kinds = (("馬連・ワイド", "馬連"), ("馬単", "馬単"), ("3連複", "3連複"), ("3連単", "3連単"))
    head = "".join(f"<th>{t}</th>" for t, _ in kinds)
    trs = "".join(f"<tr><th scope='row'>{n}頭</th>" + "".join(f"<td>{_pts(sitekit.box_points(k, n))}</td>" for _, k in kinds) + "</tr>"
                  for n in range(2, 19))
    return f"<div class='scroll'><table class='hy'><thead><tr><th>選ぶ頭数</th>{head}</tr></thead><tbody>{trs}</tbody></table></div>"


def nagashi_tables() -> str:
    two = (("馬連・ワイド", "馬連", 1, False), ("馬単（1着固定）", "馬単", 1, False), ("馬単マルチ", "馬単", 1, True))
    three = (("3連複 軸1頭", "3連複", 1, False), ("3連複 軸2頭", "3連複", 2, False),
             ("3連単 軸1頭（1着固定）", "3連単", 1, False), ("3連単 軸1頭マルチ", "3連単", 1, True),
             ("3連単 軸2頭（1・2着固定）", "3連単", 2, False), ("3連単 軸2頭マルチ", "3連単", 2, True))

    def table(cols) -> str:
        head = "".join(f"<th>{t}</th>" for t, *_ in cols)
        trs = "".join(f"<tr><th scope='row'>{m}頭</th>" + "".join(f"<td>{_pts(sitekit.nagashi_points(k, a, m, mu))}</td>" for _, k, a, mu in cols) + "</tr>"
                      for m in range(1, 13))
        return f"<div class='scroll'><table class='hy'><thead><tr><th>相手</th>{head}</tr></thead><tbody>{trs}</tbody></table></div>"

    return "<h3>馬連・ワイド・馬単</h3>" + table(two) + "<h3>3連複・3連単</h3>" + table(three)


def tensu_faq() -> list[tuple[str, str]]:
    b, n = sitekit.box_points, sitekit.nagashi_points
    return [
        ("3連単のボックスは何点になる？",
         f"選んだ頭数をnとすると、n×(n−1)×(n−2)点。4頭で{b('3連単', 4)}点、5頭で{b('3連単', 5)}点、6頭で{b('3連単', 6)}点。"
         f"1点100円なら5頭で{b('3連単', 5) * 100:,}円。"),
        ("3連複のボックスは何点になる？",
         f"選んだ頭数から3頭を選ぶ組み合わせの数。4頭で{b('3連複', 4)}点、5頭で{b('3連複', 5)}点、6頭で{b('3連複', 6)}点、7頭で{b('3連複', 7)}点。"),
        ("3連単の1頭軸マルチは何点になる？",
         f"相手の頭数をmとすると、m×(m−1)×3点。相手5頭で{n('3連単', 1, 5, True)}点、6頭で{n('3連単', 1, 6, True)}点。"
         f"軸の馬を1着に固定する流し（相手5頭で{n('3連単', 1, 5)}点）の3倍になる。"),
        ("3連複の軸1頭流しと軸2頭流しは何点になる？",
         f"軸1頭は、相手から2頭を選ぶので m×(m−1)÷2点（相手5頭で{n('3連複', 1, 5)}点）。軸2頭は、相手の頭数と同じ点数（相手5頭で{n('3連複', 2, 5)}点）。"),
        ("フォーメーションの点数はどう数える？",
         "列ごとに選んだ馬から1頭ずつ選んでできる組み合わせを数える。同じ馬が2回入る組み合わせは買えないので数えない。"
         "3連複・馬連・ワイドは、並び順が違うだけの組み合わせを1点にまとめる。"),
        ("WIN5の点数は？", f"5レースそれぞれで選んだ頭数のかけ算。全部2頭ずつなら2×2×2×2×2＝{sitekit.win5_points(2)}点（{sitekit.win5_points(2) * 100:,}円）。"),
    ]


def odds_examples() -> str:
    ex = [(2.0, 2.0), (3.0, 6.0), (4.0, 6.0, 12.0), (5.0, 5.0, 10.0, 10.0), (3.5, 5.2, 8.0)]
    trs = "".join(f"<tr><td>{'・'.join(f'{o:.1f}倍' for o in x)}</td><td>{sitekit.synthetic_odds(list(x)):.2f}倍</td></tr>" for x in ex)
    return f"<div class='scroll'><table class='hy'><thead><tr><th>買う組み合わせのオッズ</th><th>合成オッズ</th></tr></thead><tbody>{trs}</tbody></table></div>"


ODDS_FAQ = [
    ("合成オッズとは？", "いくつかの組み合わせをまとめて買ったとき、全体で何倍の馬券と同じになるかを表す数字。"
                       "払戻がそろうように買えば、どれが当たっても、使ったお金のおよそ合成オッズ倍が戻る。"),
    ("合成オッズの計算方法は？", "1 ÷（1/オッズ ＋ 1/オッズ ＋ …）。たとえば3.0倍と6.0倍なら、1 ÷（1/3 ＋ 1/6）＝2.0倍になる。"),
    ("合成オッズが1倍を下回るとどうなる？", "どれが当たっても、払戻が使ったお金より少なくなる（トリガミ）。点数を増やすほど当たりやすくはなるが、合成オッズは下がっていく。"),
    ("払戻をそろえる買い方とは？", "オッズの低い組み合わせに多く、高い組み合わせに少なく買って、どれが当たっても払戻がほぼ同じになるようにする買い方。"
                              "金額はオッズの逆数の割合で分ける。馬券は100円単位なので、払戻は完全にはそろわない。"),
    ("オッズが変わったらどうする？", "オッズは発売の締め切りまで変わる。この計算は入れたオッズのままなので、買う直前のオッズで計算し直してほしい。"),
]


def _ld(B, path: str, name: str, faq: list[tuple[str, str]]) -> str:
    items = [{"@type": "ListItem", "position": 1, "name": B.SITE_NAME, "item": B.BASE_URL + "/"},
             {"@type": "ListItem", "position": 2, "name": "馬券の計算ツール", "item": B.BASE_URL + HUB}]
    if path != HUB:
        items.append({"@type": "ListItem", "position": 3, "name": name, "item": B.BASE_URL + path})
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}
    return B.jsonld(crumb) + (B.jsonld(sitekit.faq_ld(faq)) if faq else "")


def _crumb(name: str) -> str:
    return f"<p class='crumb'><a href='/'>トップ</a> › <a href='{HUB}'>計算ツール</a> › {name}</p>"


def _script(B) -> str:
    return f"<script src='/keisan.js?v={B.KEISAN_V}' defer></script>"


# 入口のページとツールどうしの「あわせて使う」に出す一覧（並び順のまま出す）
TOOLS = [
    (TENSU, "馬券の点数計算", "ボックス・流し（マルチ）・フォーメーション・WIN5の点数と金額。早見表つき。"),
    (ODDS, "合成オッズの計算", "まとめて買ったときの倍率と、どれが当たっても払戻がほぼ同じになる買い方。トリガミも分かる。"),
    (EV, "期待値の計算", "オッズと当たる確率から、100円あたりいくら戻る計算かを出す。このサイトの記録のオッズ別の勝率つき。"),
    (SIM, "AI予想の回収率シミュレーター", "このサイトのAIの◎を、条件をしぼって買い続けたらどうなったかを、実際の結果で計算する。"),
    (SHUSHI, "収支ノート", "買った金額と払戻を記録して、回収率と月ごとの収支を出す。記録はこのブラウザだけに保存。"),
    (ZEIKIN, "競馬の税金の計算", "1年分の払戻金と当たり馬券の購入額から、一時所得と確定申告の目安を出す。"),
]


def _others(path: str) -> str:
    return "".join(f"<li><a href='{u}'>{n}</a>：{d}</li>" for u, n, d in TOOLS if u != path)


def tensu_page(B) -> str:
    win5 = "".join(f"<label>{i}レース目<span><input name='w{i}' type='number' min='1' max='18' value='2' inputmode='numeric'>頭</span></label>" for i in range(1, 6))
    tool = (
        "<section class='card calc' id='tensu-tool'><h2>点数と金額を計算する</h2>"
        "<div class='calc-f'>"
        "<label>券種<select name='kind'><option>馬連</option><option>ワイド</option><option>馬単</option><option>3連複</option>"
        "<option selected>3連単</option><option>WIN5</option></select></label>"
        "<label data-nowin5>買い方<select name='how'><option value='box' selected>ボックス</option><option value='nagashi'>流し</option>"
        "<option value='formation'>フォーメーション</option></select></label>"
        "<label>1点の金額<span><input name='unit' type='number' min='100' step='100' value='100' inputmode='numeric'>円</span></label></div>"
        "<div class='calc-f' data-how='box'><label>選ぶ頭数<span><input name='box_n' type='number' min='1' max='18' value='5' inputmode='numeric'>頭</span></label></div>"
        "<div class='calc-f' data-how='nagashi' hidden><label>軸<select name='axis'><option value='1'>1頭</option><option value='2' data-axis2>2頭</option></select></label>"
        "<label>相手<span><input name='m' type='number' min='1' max='17' value='5' inputmode='numeric'>頭</span></label>"
        "<label class='chk' data-multi><input name='multi' type='checkbox'>マルチ</label></div>"
        "<div class='calc-f' data-how='formation' hidden><label>1列目<input name='c1' value='1,2' inputmode='numeric'></label>"
        "<label>2列目<input name='c2' value='1,2,3,4' inputmode='numeric'></label>"
        "<label data-col3>3列目<input name='c3' value='1,2,3,4,5,6' inputmode='numeric'></label>"
        "<p class='meta'>馬番を「,」か空白で区切って入れる。馬単・3連単は、1列目が1着、2列目が2着、3列目が3着。</p></div>"
        f"<div class='calc-f' data-how='win5' hidden>{win5}</div>"
        "<div class='calc-out' aria-live='polite'><noscript>計算にはJavaScriptを使う。下の早見表は、そのまま読める。</noscript></div>"
        "<p class='meta'>入れた数字はこのブラウザの中だけで計算し、どこにも送らない。</p></section>")
    how = (
        "<section class='card'><h2>買い方の違いと点数の数え方</h2>"
        "<h3><a href='/glossary/box/'>ボックス</a></h3><p>選んだ馬の、すべての組み合わせを買う。3連単は n×(n−1)×(n−2)点、3連複は n×(n−1)×(n−2)÷6点（nは選んだ頭数）。"
        "頭数が増えると点数は一気に増える（3連単は5頭で60点、7頭で210点）。</p>"
        "<h3><a href='/glossary/nagashi/'>流し</a>と<a href='/glossary/multi/'>マルチ</a></h3><p>軸に決めた馬と、相手に選んだ馬を組み合わせる。3連単の軸1頭（1着固定）は m×(m−1)点（mは相手の頭数）。"
        "2着固定・3着固定も同じ点数。マルチは、軸の馬が何着に来ても当たるように着順を入れ替えた分も買う買い方で、軸1頭は3倍、軸2頭は6倍の点数になる。</p>"
        "<h3><a href='/glossary/formation/'>フォーメーション</a></h3><p>1着・2着・3着の候補を列ごとに選び、1頭ずつ組み合わせる。同じ馬が2回入る組み合わせは買えないので点数に入らない。"
        "ボックスより点数をしぼれる。</p>"
        "<h3><a href='/glossary/win5/'>WIN5</a></h3><p>指定された5レースの1着をすべて当てる馬券。点数は、5レースそれぞれで選んだ頭数のかけ算。</p></section>")
    body = (
        _crumb('点数計算') + "<h1>馬券の点数計算ツール（ボックス・流し・フォーメーション・WIN5）</h1>"
        f"<p class='answer'>券種と買い方を選んで頭数を入れると、点数と合計金額がすぐに出る。3連単のボックス5頭は{sitekit.box_points('3連単', 5)}点"
        f"（1点100円で{sitekit.box_points('3連単', 5) * 100:,}円）、3連複の軸1頭流しで相手5頭は{sitekit.nagashi_points('3連複', 1, 5)}点。よく使う組み合わせは下の早見表にもまとめた。</p>"
        + tool
        + f"<section class='card' id='hy-box'><h2>ボックスの点数 早見表</h2>{box_table()}</section>"
        + f"<section class='card' id='hy-nagashi'><h2>流しの点数 早見表</h2>{nagashi_tables()}"
        "<p class='meta'>「-」は、その頭数では組み合わせができないもの。</p></section>"
        + how + sitekit.faq_html(tensu_faq(), "点数計算のよくある質問")
        + "<section class='card'><h2>あわせて使う</h2><ul>" + _others(TENSU)
        + "<li><a href='/column/baken-tensu-keisan/'>点数の早見表と、点数を増やしすぎないための考え方</a>（コラム）</li>"
        "<li><a href='/column/sanrenpuku-formation/'>3連複フォーメーションの点数の数え方</a>（コラム）</li>"
        "<li><a href='/column/baken-shurui/'>馬券の種類と、券種ごとの回収率</a>（このサイトの全レースの記録から）</li>"
        "<li><a href='/strategy/'>買い方別の回収率</a>：同じAI予想でも、買い方で成績はどう変わるか</li></ul>"
        "<p class='meta'>ここで出すのは組み合わせの数だけで、買い方をすすめるものではない。取消・除外の馬を含む組み合わせは返還になる。馬券は20歳から。</p></section>"
        + _script(B))
    return B.page(f"馬券の点数計算ツール｜3連単・3連複のボックス・流し・マルチ・フォーメーション・WIN5 | {B.SITE_NAME}", body, TENSU,
                  desc=("馬券の点数と金額をすぐに計算できる道具。3連単・3連複・馬単・馬連・ワイドのボックス・流し（マルチ）・フォーメーションと、WIN5に対応。"
                        "3連単ボックス5頭は60点など、ボックスと流しの点数の早見表つき。"),
                  head_extra=_ld(B, TENSU, "馬券の点数計算ツール", tensu_faq()))


def odds_page(B) -> str:
    tool = (
        "<section class='card calc' id='odds-tool'><h2>合成オッズと買い方を計算する</h2><div class='calc-f'>"
        "<label class='wide'>買う組み合わせのオッズ（1行に1つ）<textarea name='odds' rows='4' inputmode='decimal'>3.5\n5.2\n8.0</textarea></label>"
        "<label>予算<span><input name='budget' type='number' min='100' max='1000000' step='100' value='3000' inputmode='numeric'>円</span></label></div>"
        "<div class='calc-out' aria-live='polite'><noscript>計算にはJavaScriptを使う。</noscript></div>"
        "<p class='meta'>入れた数字はこのブラウザの中だけで計算し、どこにも送らない。</p></section>")
    body = (
        _crumb('合成オッズの計算') + "<h1>合成オッズの計算と、払戻をそろえる買い方</h1>"
        "<p class='answer'>買う組み合わせのオッズを入れると、合成オッズ（まとめて1つの馬券と見たときの倍率）が出る。"
        "予算を入れると、どれが当たっても払戻がほぼ同じになる買い方を100円単位で出し、当たっても損になる組み合わせ（トリガミ）に印を付ける。</p>"
        + tool
        + "<section class='card'><h2>合成オッズの計算方法</h2>"
        "<p>合成オッズ ＝ 1 ÷（1/オッズ1 ＋ 1/オッズ2 ＋ …）。払戻がそろうように買えば、どれが当たっても、使ったお金のおよそ合成オッズ倍が戻る。</p>"
        + odds_examples()
        + "<p>合成オッズが1倍を下回ると、どれが当たっても損になる。点数を増やすほど当たりやすくはなるが、合成オッズは下がる。"
        "合成オッズは、当たる確率とは別のもの。当たったのに損をする仕組みは<a href='/column/torigami/'>トリガミのコラム</a>にくわしく書いた。</p></section>"
        "<section class='card'><h2>払戻をそろえる買い方（資金の分け方）</h2>"
        "<p>オッズの低い組み合わせに多く、高い組み合わせに少なく買う。金額はオッズの逆数の割合で分ける。"
        "たとえば2.0倍と4.0倍に1,200円なら、800円と400円に分けると、どちらが当たっても1,600円になる。</p>"
        "<p>上の計算では、まず全部に100円ずつ買い、残りの予算を「いま払戻がいちばん少ない組み合わせ」に100円ずつ足していく。"
        "どれが当たっても、いちばん少ない払戻ができるだけ多くなる分け方になる。</p>"
        "<p class='meta'>このサイトのAI予想の成績は、この買い方ではなく、どの組み合わせも100円ずつ買う「均等買い」で数えている。</p></section>"
        + sitekit.faq_html(ODDS_FAQ, "合成オッズのよくある質問")
        + "<section class='card'><h2>あわせて使う</h2><ul>" + _others(ODDS)
        + "<li><a href='/glossary/odds/'>用語集：オッズ</a></li>"
        "<li><a href='/results/'>このサイトのAI予想の成績</a>：外れも含めた全レースの回収率</li></ul>"
        "<p class='meta'>ここで出すのは入れたオッズでの計算だけで、買い方をすすめるものではない。馬券は20歳から。</p></section>"
        + _script(B))
    return B.page(f"合成オッズの計算｜払戻をそろえる買い方とトリガミの確認 | {B.SITE_NAME}", body, ODDS,
                  desc=("買う組み合わせのオッズを入れると、合成オッズと、どれが当たっても払戻がほぼ同じになる買い方（100円単位）を計算する道具。"
                        "トリガミになる組み合わせも分かる。合成オッズの計算方法と例つき。"),
                  head_extra=_ld(B, ODDS, "合成オッズの計算", ODDS_FAQ))


# ---------------- 期待値（/keisan/kitaichi/） ----------------
EV_FAQ = [
    ("期待値とは？", "同じ条件の馬券を何度も買ったときに、100円あたり平均いくら戻るかを表す数字。オッズ × 当たる確率 で計算する。"
                   "100円を超えるなら、長く買い続けたときにプラスになる計算になる。"),
    ("期待値の計算方法は？", "期待値 ＝ オッズ × 当たる確率。単勝5.0倍の馬が勝つ確率を25%と見るなら、5.0 × 0.25 ＝ 1.25で、100円あたり125円が戻る計算になる。"),
    ("オッズから勝つ確率は分かる？", "オッズは売れ方で決まるので、払戻率をオッズで割ると、買った人たちが見ている確率の目安になる。"
                                "JRAの単勝は払戻率80%なので、5.0倍なら 80% ÷ 5.0 ＝ 16%。このページの表で、このサイトの記録の実際の勝率と比べられる。"),
    ("期待値が100円を超える馬を買えば勝てる？", "期待値は、当たる確率の見積もりが正しいときだけ意味がある。見積もりが高すぎると、期待値も高く出てしまう。"
                                       "このサイトのAIの「想定勝率」を使った買い方の成績は、買い方別の回収率のページで公開している。"),
    ("地方競馬の払戻率は？", "地方競馬の払戻率は主催者ごとに決まっていて、JRAと違うことがある。このツールの「オッズが示す確率」は、JRAの払戻率で計算している。"),
]


def _bands_attr(bands: list[dict]) -> str:
    rows = [[b["lo"], b["hi"] if b["hi"] != float("inf") else 1e9, b["label"], b["n"], b["win"], b["top3"], b["ret"]] for b in bands]
    return escape(json.dumps(rows, ensure_ascii=False, separators=(",", ":")), quote=True)


def _pct(a: int | float, b: int | float, d: int = 1) -> str:
    return f"{100 * a / b:.{d}f}%" if b else "-"


def ev_table(bands: list[dict]) -> str:
    trs = ""
    for b in bands:
        if not b["n"]:
            continue
        lo, hi = b["lo"], b["hi"]
        imp = f"{80 / hi:.1f}〜{80 / lo:.1f}%" if hi != float("inf") else f"{80 / lo:.1f}%以下"
        trs += (f"<tr><th scope='row'>{b['label']}</th><td>{b['n']:,}</td><td>{_pct(b['win'], b['n'])}</td><td>{_pct(b['top3'], b['n'])}</td>"
                f"<td>{_pct(b['ret'], b['n'] * 100)}</td><td>{imp}</td></tr>")
    return ("<div class='scroll'><table class='hy'><thead><tr><th>予想に使った単勝オッズ</th><th>頭数</th><th>勝率</th><th>3着内率</th>"
            f"<th>単勝回収率</th><th>オッズが示す勝率（目安）</th></tr></thead><tbody>{trs}</tbody></table></div>")


def ev_page(B, bands: list[dict], span: str) -> str:
    tool = (
        f"<section class='card calc' id='ev-tool' data-bands='{_bands_attr(bands)}'><h2>期待値を計算する</h2><div class='calc-f'>"
        "<label>券種<select name='kind'><option selected>単勝</option><option>複勝</option><option>枠連</option><option>馬連</option>"
        "<option>ワイド</option><option>馬単</option><option>3連複</option><option>3連単</option></select></label>"
        "<label>オッズ<span><input name='odds' type='number' min='1' step='0.1' value='5.0' inputmode='decimal'>倍</span></label>"
        "<label>当たる確率（あなたの見立て）<span><input name='prob' type='number' min='0' max='100' step='0.1' placeholder='例：25' inputmode='decimal'>%</span></label></div>"
        "<div class='calc-out' aria-live='polite'><noscript>計算にはJavaScriptを使う。下の表は、そのまま読める。</noscript></div>"
        "<p class='meta'>入れた数字はこのブラウザの中だけで計算し、どこにも送らない。</p></section>")
    n_all = sum(b["n"] for b in bands)
    body = (
        _crumb("期待値の計算") + "<h1>期待値の計算（オッズと勝つ確率から、100円あたりの戻りを出す）</h1>"
        "<p class='answer'>オッズと、当たると思う確率を入れると、期待値（100円買ったら平均いくら戻る計算か）が出る。"
        "単勝5.0倍の馬なら、勝つ確率を20%より高く見積もるときに期待値が100円を超える。オッズそのものが示す確率と、"
        "このサイトの記録で同じくらいのオッズの馬が実際に勝った割合も並べて出す。</p>"
        + tool
        + "<section class='card' id='hy-odds'><h2>単勝オッズ別の実際の勝率（このサイトの記録）</h2>" + ev_table(bands)
        + f"<p class='meta'>{span}の確定結果から、{n_all:,}頭。オッズは予想に使ったもので、最終オッズとは違う。取消・除外の馬は数えない。"
        "単勝回収率は、その帯の馬の単勝を100円ずつ買った場合。「オッズが示す勝率」は、JRAの単勝の払戻率80%を帯の両端のオッズで割った目安。</p></section>"
        "<section class='card'><h2>期待値の考え方</h2>"
        "<p>期待値 ＝ オッズ × 当たる確率。100円を超えれば、同じ条件で買い続けたときにプラスになる計算になる。"
        "反対に、1 ÷ オッズ が「損益分岐の確率」で、当たる確率をこれより高く見積もれるときだけ、期待値が100円を超える。</p>"
        "<p>オッズは買った人たちの見立ての合計なので、払戻率（JRAの単勝・複勝は80%、馬連・ワイドは77.5%、3連単は72.5%）を引いた分だけ、"
        "どの馬も平均すると期待値は100円を下回る。期待値が100円を超えるのは、オッズより自分の見立ての方が正しいときだけ。</p>"
        "<p>このサイトの各レースのページでは、AIの見立ての勝率（想定勝率）とオッズから<a href='/glossary/kitaichi/'>期待値</a>を出している（全頭評価の「妙味」の欄）。"
        "その見立てがどれくらい当たっているかは<a href='/column/kitaichi-kai/'>期待値のコラム</a>と<a href='/strategy/'>買い方別の回収率</a>に載せている。</p></section>"
        + sitekit.faq_html(EV_FAQ, "期待値のよくある質問")
        + "<section class='card'><h2>あわせて使う</h2><ul>" + _others(EV)
        + "<li><a href='/column/odds-shoritsu/'>単勝オッズと勝率の関係</a>（コラム）</li></ul>"
        "<p class='meta'>ここで出すのは入れた数字での計算だけで、買い方をすすめるものではない。馬券は20歳から。</p></section>"
        + _script(B))
    return B.page(f"期待値の計算｜オッズと勝率から競馬の期待値・損益分岐を出す（オッズ別の実際の勝率つき） | {B.SITE_NAME}", body, EV,
                  desc=("オッズと当たる確率を入れると、競馬の期待値（100円あたりの戻り）と損益分岐の確率が出る道具。"
                        "オッズが示す確率と、このサイトの記録の単勝オッズ別の実際の勝率・回収率も見られる。"),
                  head_extra=_ld(B, EV, "期待値の計算", EV_FAQ))


# ---------------- 回収率シミュレーター（/keisan/sim/） ----------------
def sim_faq(span: str, n: int, rule_md: str) -> list[tuple[str, str]]:
    return [
        ("どんなデータで計算している？", f"このサイトが公開してきたAI予想（{span}・{n:,}レース）と、確定した結果・払戻金。"
                                    "予想は発走の20分前までに決めたもので、結果を見てから書き換えたものは無い。"),
        ("「今のルール」とは？", f"◎を、AIの評価とオッズを合わせた「補正勝率」で決めるようにした{rule_md}からの期間。それより前は◎の決め方が違う。"
                              "サイトの買い目は12月12日からワイド◎-〇の1点、12月26日から自信度A・Bは3連複・Cはワイドに変えたが、このシミュレーターは◎の単勝・複勝で計算するので影響しない。"),
        ("オッズはいつのもの？", "予想に使った単勝オッズで、最終オッズとは違う。オッズでしぼる条件も、このオッズで判定している。"),
        ("過去の回収率が高い条件を買えば勝てる？", "そうとは限らない。条件を細かくしぼるほどレース数が減り、たまたまの大当たりで回収率が高く見えやすい。"
                                          "「払戻の大きい3件を除いた回収率」とレース数も、あわせて見てほしい。"),
    ]


def sim_table_html(tbl: list[dict]) -> str:
    trs = "".join(f"<tr><th scope='row'>{r['label']}</th><td>{r['n']:,}</td>"
                  f"<td>{'-' if r['tan'] is None else f'{r['tan']:.1f}%'}</td><td>{'-' if r['fuku'] is None else f'{r['fuku']:.1f}%'}</td></tr>"
                  for r in tbl)
    return ("<div class='scroll'><table class='hy'><thead><tr><th>レース</th><th>レース数</th><th>◎の単勝の回収率</th><th>◎の複勝の回収率</th></tr></thead>"
            f"<tbody>{trs}</tbody></table></div>")


def sim_page(B, data: dict, src: str, span: str, rule: str) -> str:
    rule_md = f"{int(rule[4:6])}月{int(rule[6:8])}日"
    all_md = f"{int(data['from'][4:6])}/{int(data['from'][6:8])}" if data.get("from") else ""
    conf = "".join(f"<label><input type='checkbox' name='conf' value='{c}'{' checked' if c != '見送り' else ''}>{c}</label>" for c in ("A", "B", "C", "見送り"))
    tool = (
        f"<section class='card calc' id='sim-tool' data-src='{src}' data-rule='{rule}'><h2>条件を選んで計算する</h2><div class='calc-f'>"
        "<label>買い方<select name='mode'><option value='tan' selected>◎の単勝（100円）</option><option value='fuku'>◎の複勝（100円）</option>"
        "<option value='tanfuku'>◎の単勝と複勝（各100円）</option><option value='site'>このサイトの買い目</option></select></label>"
        f"<label>期間<select name='period'><option value='rule' selected>今のルール（{int(rule[4:6])}/{int(rule[6:8])}〜）</option>"
        f"<option value='all'>全期間（{all_md}〜）</option></select></label>"
        "<label>中央・地方<select name='area'><option value='all'>すべて</option><option value='jra'>中央（JRA）</option><option value='nar'>地方</option></select></label>"
        "<label>競馬場<select name='venue'><option value='-1'>すべて</option></select></label>"
        "<label>芝・ダート<select name='surf'><option value='-1'>すべて</option><option value='0'>芝</option><option value='1'>ダート</option></select></label></div>"
        f"<div class='calc-f'><fieldset class='chks'><legend>自信度</legend>{conf}</fieldset>"
        "<label>◎の単勝オッズ<span><input name='omin' type='number' min='1' step='0.1' placeholder='下限' inputmode='decimal'>〜"
        "<input name='omax' type='number' min='1' step='0.1' placeholder='上限' inputmode='decimal'>倍</span></label></div>"
        "<div class='calc-out' aria-live='polite'><noscript>計算にはJavaScriptを使う。下の表は、そのまま読める。</noscript></div><div class='months'></div>"
        "<p class='meta'>オッズは予想に使った単勝オッズ（最終オッズとは違う）。◎が取消・除外になったレースは、単勝・複勝が返還になるので数えない。"
        "「このサイトの買い目」は、そのときのルールで出した買い目をそのまま数える。</p></section>")
    tbl = sim_table(data.get("rows") or [], rule)
    body = (
        _crumb("回収率シミュレーター") + "<h1>AI予想の回収率シミュレーター（◎を買い続けたら？）</h1>"
        "<p class='answer'>このサイトのAIが◎を付けた馬を、条件をしぼって買い続けたら、実際にいくら戻ったかを計算する。"
        f"期間・中央か地方か・競馬場・芝ダート・自信度・オッズを選べる。使うのは、このサイトが公開してきた予想と確定した結果だけ（{span}・{len(data.get('rows') or []):,}レース）。</p>"
        + tool
        + f"<section class='card'><h2>主な条件の回収率（今のルール・◎を100円ずつ）</h2>{sim_table_html(tbl)}"
        f"<p class='meta'>{rule_md}から、自信度A〜Cのレース（見送りを除く）。◎が取消・除外のレースは数えない。</p></section>"
        "<section class='card'><h2>見るときの注意</h2>"
        "<p>過去の回収率は、これからの回収率を約束しない。条件を細かくしぼるほどレース数が減り、数回の大当たりで回収率が大きく変わる。"
        "計算結果の「払戻の大きい3件を除いた回収率」と「いちばん長い連敗」も見て、偶然に左右されていないかを確かめてほしい。</p>"
        "<p>外れも含めたこのサイトの全体の成績は<a href='/results/'>成績ページ</a>、買い方ごとの比較は<a href='/strategy/'>買い方別の回収率</a>にある。</p></section>"
        + sitekit.faq_html(sim_faq(span, len(data.get("rows") or []), rule_md), "シミュレーターのよくある質問")
        + "<section class='card'><h2>あわせて使う</h2><ul>" + _others(SIM) + "</ul>"
        "<p class='meta'>予想は情報提供で、的中や利益を約束するものではない。馬券は20歳から。</p></section>"
        + _script(B))
    best = tbl[0] if tbl and tbl[0]["n"] else None
    return B.page(f"AI予想の回収率シミュレーター｜◎の単勝・複勝を条件別に買い続けたら | {B.SITE_NAME}", body, SIM,
                  desc=("このサイトのAIの◎を、競馬場・自信度・オッズなどの条件で買い続けたら回収率はどうだったかを、実際の結果で計算する道具。"
                        + (f"今のルールの◎の単勝回収率は{best['tan']:.1f}%（{best['n']:,}レース）。" if best else "")),
                  head_extra=_ld(B, SIM, "回収率シミュレーター", sim_faq(span, len(data.get("rows") or []), rule_md)))


# ---------------- 収支ノート（/keisan/shushi/） ----------------
SHUSHI_FAQ = [
    ("回収率とは？", "使ったお金に対して、どれだけ戻ってきたかの割合。回収率 ＝ 払戻の合計 ÷ 買った金額の合計 × 100。100%を超えればプラス。"),
    ("的中率とは？", "記録した回数のうち、払戻があった回数の割合。的中率が高くても、払戻が小さければ回収率は100%を下回る。"),
    ("記録はどこに保存される？", "このブラウザの中だけに保存し、サイトのサーバーには送らない。ブラウザのデータを消すと記録も消えるので、ときどき「CSVで保存」で手元に残しておくと安心。"),
    ("スマホとパソコンで記録を共有できる？", "できない。記録はブラウザごとに別々になる。"),
]


def shushi_page(B) -> str:
    tool = (
        "<section class='card calc' id='shushi-tool'><h2>記録する</h2><div class='calc-f'>"
        "<label>日付<input name='d' type='date'></label>"
        "<label class='wide'>メモ（競馬場・レース・券種など）<input name='m' type='text' maxlength='60' placeholder='例：中山11R 3連複'></label>"
        "<label>買った金額<span><input name='b' type='text' inputmode='numeric' placeholder='1000'>円</span></label>"
        "<label>払戻<span><input name='r' type='text' inputmode='numeric' placeholder='0'>円</span></label>"
        "<button type='button' class='add'>記録する</button></div>"
        "<div class='calc-out' aria-live='polite'><noscript>記録と計算にはJavaScriptを使う。</noscript></div><div class='months'></div>"
        "<h3>記録</h3><div class='scroll'><table class='slog'><thead><tr><th>日付</th><th>メモ</th><th>購入</th><th>払戻</th><th>収支</th><th></th></tr></thead>"
        "<tbody class='log'></tbody></table></div>"
        "<p><button type='button' class='csv'>CSVで保存</button> <button type='button' class='clear danger'>全部消す</button></p>"
        "<p class='meta'>記録はこのブラウザの中だけに保存し、どこにも送らない。ブラウザのデータを消すと記録も消える。</p></section>")
    body = (
        _crumb("収支ノート") + "<h1>競馬の収支ノート（回収率と月ごとの収支を記録）</h1>"
        "<p class='answer'>レースや日ごとに、買った金額と払戻を記録すると、合計の収支・回収率・的中率と、月ごとの成績が出る。"
        "記録はこのブラウザの中だけに保存され、どこにも送らない。会員登録もいらない。</p>"
        + tool
        + "<section class='card'><h2>回収率の計算方法と、記録のコツ</h2>"
        "<p>回収率 ＝ 払戻の合計 ÷ 買った金額の合計 × 100。1,000円買って2,500円戻れば250%、1,000円買って外れれば0%。"
        "1回ごとの数字は大きくぶれるので、月や年でまとめて見る。</p>"
        "<p>外れた日もかならず記録する。当たった日だけを覚えていると、実際より勝っているように感じやすい。"
        "メモに競馬場や券種を書いておくと、どこで勝ち、どこで負けているかを見直せる。</p>"
        "<p>このサイトのAI予想も、外れも含めた全レースの成績を<a href='/results/'>成績ページ</a>で公開している。"
        "1年分の払戻金と、当たった馬券の購入額は、<a href='" + ZEIKIN + "'>税金の計算</a>にも使える。</p></section>"
        + sitekit.faq_html(SHUSHI_FAQ, "収支ノートのよくある質問")
        + "<section class='card'><h2>あわせて使う</h2><ul>" + _others(SHUSHI)
        + "<li><a href='/column/kaishuritsu/'>回収率とは？100%を超える難しさ</a>（コラム）</li></ul>"
        "<p class='meta'>のめり込みが心配なときは、ページ下の相談窓口も使える。馬券は20歳から。</p></section>"
        + _script(B))
    return B.page(f"競馬の収支ノート｜回収率・的中率・月ごとの収支を記録して計算（登録なし） | {B.SITE_NAME}", body, SHUSHI,
                  desc=("買った金額と払戻を入れるだけで、競馬の収支・回収率・的中率と月ごとの成績が出る収支ノート。"
                        "記録はブラウザの中だけに保存し、会員登録もいらない。CSVで保存もできる。"),
                  head_extra=_ld(B, SHUSHI, "収支ノート", SHUSHI_FAQ))


# ---------------- 税金（/keisan/zeikin/） ----------------
TAX_SOURCES = [
    ("https://www.nta.go.jp/taxes/shiraberu/taxanswer/shotoku/1490.htm", "国税庁 No.1490 一時所得"),
    ("https://www.nta.go.jp/taxes/shiraberu/taxanswer/shotoku/1490qa.htm", "国税庁 No.1490 一時所得 Q&A"),
    ("https://www.nta.go.jp/taxes/shiraberu/taxanswer/shotoku/1900.htm", "国税庁 No.1900 給与所得者で確定申告が必要な人"),
    ("https://www.nta.go.jp/taxes/shiraberu/taxanswer/shotoku/2260.htm", "国税庁 No.2260 所得税の税率"),
    ("https://www.nta.go.jp/information/other/data/h30/keiba/index.htm", "国税庁 競馬の馬券の払戻金に係る課税について"),
    ("https://www.city.nagoya.jp/kurashi/zeikin/1035069/1012012/1012022/1033974/1012026.html", "名古屋市 市民税・県民税の申告に関するQ&A"),
]


def tax_faq() -> list[tuple[str, str]]:
    ex = ichiji(1000000, 100000)
    return [
        ("競馬の払戻金に税金はかかる？", "かかる。競馬の払戻金は原則として一時所得になり、1年間の払戻金から、当たった馬券の購入額と特別控除（最高50万円）を引いた額が一時所得の金額になる。"
                                   "その2分の1が、給与などほかの所得に足されて税金が計算される。"),
        ("いくらから税金がかかる？", "ほかに一時所得が無ければ、1年間の「払戻金 − 当たった馬券の購入額」が50万円を超えたときから。"
                                f"たとえば払戻金100万円・当たり馬券の購入額10万円なら、一時所得は{ex['amount']:,}円で、ほかの所得に足されるのは{int(ex['half']):,}円。"),
        ("会社員でも確定申告は必要？", "給与を1か所から受けて年末調整を受けている人（給与収入2,000万円以下）は、給与以外の所得の合計が20万円以下なら、所得税の確定申告は原則いらない。"
                                  "競馬だけなら、「払戻金 − 当たった馬券の購入額」が90万円までが目安（（90万円 − 50万円）÷ 2 ＝ 20万円）。ただし、住民税の申告は必要。"),
        ("外れた馬券の購入額は引ける？", "一般の競馬ファンは引けない。引けるのは、当たった馬券の購入額だけ。"
                                    "ソフトなどで網羅的に大量の馬券を買い続け、年間を通じた収支で多額の利益を上げてきたことが記録で明らかな場合などは雑所得になり、外れ馬券も経費になると国税庁は説明している。"),
        ("WIN5で高額の払戻を受けたら？", "WIN5の払戻金も、同じく一時所得として計算する。払戻金が大きいと、ほかの所得に足される額も大きくなり、税率の高い区分に入ることがある。"),
    ]


def tax_examples() -> str:
    trs = ""
    for inc, cost in ((500000, 50000), (1000000, 100000), (2000000, 500000), (10000000, 100000)):
        x = ichiji(inc, cost)
        trs += (f"<tr><td>{inc:,}円</td><td>{cost:,}円</td><td>{x['amount']:,}円</td><td>{int(x['half']):,}円</td></tr>")
    return ("<div class='scroll'><table class='hy'><thead><tr><th>1年間の払戻金</th><th>当たり馬券の購入額</th><th>一時所得の金額</th>"
            f"<th>ほかの所得に足される額</th></tr></thead><tbody>{trs}</tbody></table></div>")


def zeikin_page(B) -> str:
    tool = (
        "<section class='card calc' id='tax-tool'><h2>一時所得と税金の目安を計算する</h2><div class='calc-f'>"
        "<label class='wide'>1年間の払戻金の合計<span><input name='income' type='text' inputmode='numeric' value='2000000'>円</span></label>"
        "<label class='wide'>当たった馬券を買った金額の合計<span><input name='cost' type='text' inputmode='numeric' value='500000'>円</span>"
        "<small>外れた馬券の分は入れない</small></label></div>"
        "<details><summary>ほかの一時所得がある場合（生命保険の一時金・懸賞の賞金など）</summary><div class='calc-f'>"
        "<label>その収入<span><input name='oi' type='text' inputmode='numeric' value='0'>円</span></label>"
        "<label>そのために払った金額<span><input name='oc' type='text' inputmode='numeric' value='0'>円</span></label></div></details>"
        "<div class='calc-f'><label class='chk'><input name='salaried' type='checkbox' checked>会社員など（給与は1か所・年末調整を受けている・給与収入2,000万円以下）</label></div>"
        "<div class='calc-f'><label>給与と一時所得のほかの所得<span><input name='other' type='text' inputmode='numeric' value='0'>円</span><small>副業などの所得の金額</small></label>"
        "<label class='wide'>競馬の分を足す前の「課税される所得金額」<span><input name='base' type='text' inputmode='numeric' value='3000000'>円</span>"
        "<small>源泉徴収票の「給与所得控除後の金額」から「所得控除の額の合計額」を引いた額。税金の目安に使う</small></label></div>"
        "<div class='calc-out' aria-live='polite'><noscript>計算にはJavaScriptを使う。下の表と説明は、そのまま読める。</noscript></div>"
        "<p class='meta'>入れた数字はこのブラウザの中だけで計算し、どこにも送らない。運営者は税理士ではないので、正確な税額は税務署か税理士に確かめてほしい。</p></section>")
    src = "".join(f"<li><a href='{u}' target='_blank' rel='noopener'>{n}</a></li>" for u, n in TAX_SOURCES)
    body = (
        _crumb("競馬の税金の計算") + "<h1>競馬の税金の計算（払戻金の一時所得と確定申告の目安）</h1>"
        "<p class='answer'>1年間の払戻金の合計と、当たった馬券を買った金額を入れると、一時所得の金額と、ほかの所得に足される額、"
        "確定申告が必要かの目安が出る。競馬の払戻金は原則として一時所得で、ほかに一時所得が無ければ、「払戻金 − 当たった馬券の購入額」が50万円までなら税金はかからない。</p>"
        + tool
        + "<section class='card'><h2>競馬の払戻金にかかる税金の仕組み</h2>"
        "<p>一時所得の金額 ＝ 1年間の払戻金 − 当たった馬券の購入額 − 特別控除（最高50万円）。"
        "その2分の1を、給与などほかの所得と合わせて税金を計算する。外れた馬券の購入額は、一般の競馬ファンは引けない。</p>"
        + tax_examples()
        + "<p>特別控除の50万円は、競馬だけでなく、生命保険の一時金や懸賞の賞金など、その年の一時所得をすべて合わせて1回だけ使える。</p></section>"
        "<section class='card'><h2>確定申告が必要になる目安</h2>"
        "<p>給与を1か所から受けて年末調整を受けている会社員など（給与収入2,000万円以下）は、給与以外の所得の合計が20万円以下なら、所得税の確定申告は原則いらない。"
        "一時所得はその2分の1で数えるので、競馬だけなら「払戻金 − 当たった馬券の購入額」が90万円までが目安になる。</p>"
        "<p>ただし、住民税には20万円以下で申告がいらないという決まりが無く、住民税の申告が必要になる（確定申告をした場合は不要）。"
        "会社員など以外の人は、ほかの所得と合わせて確定申告が必要かを確かめる。</p>"
        "<p>上の計算は令和8年（2026年）分の所得税の税率で、復興特別所得税（所得税の2.1%）を含めた目安。住民税は所得割10%として計算している。"
        "令和9年分からは、復興特別所得税の税率が1.1%に下がり、防衛特別所得税が加わる。</p></section>"
        + sitekit.faq_html(tax_faq(), "競馬の税金のよくある質問")
        + f"<section class='card'><h2>この計算のもとにした資料</h2><ul>{src}</ul>"
        f"<p class='meta'>{UPDATED}時点の内容。税金の決まりは変わることがあるので、申告の前に国税庁やお住まいの市区町村の案内を確かめてほしい。</p></section>"
        + "<section class='card'><h2>あわせて使う</h2><ul>" + _others(ZEIKIN) + "</ul>"
        "<p class='meta'>馬券は20歳から。</p></section>"
        + _script(B))
    return B.page(f"競馬の税金の計算｜払戻金の一時所得・いくらから課税か・確定申告の目安 | {B.SITE_NAME}", body, ZEIKIN,
                  desc=("1年間の払戻金と当たり馬券の購入額を入れると、一時所得の金額・ほかの所得に足される額・確定申告が必要かの目安と、税金の目安が出る道具。"
                        "会社員は「払戻金−当たり馬券の購入額」が90万円までなら所得税の確定申告は原則不要（住民税の申告は必要）。"),
                  head_extra=_ld(B, ZEIKIN, "競馬の税金の計算", tax_faq()))


# ---------------- 入口（/keisan/） ----------------
def hub_page(B, examples: dict[str, str]) -> str:
    lis = "".join(f"<li><a href='{u}'><b>{n}</b></a><span>{d}</span>" + (f"<small>{examples[u]}</small>" if examples.get(u) else "") + "</li>"
                  for u, n, d in TOOLS)
    body = (
        f"<p class='crumb'><a href='/'>トップ</a> › 計算ツール</p><h1>馬券の計算ツール</h1>"
        "<p class='answer'>馬券を買う前と買ったあとの計算を、このサイトだけでできるようにした。点数・合成オッズ・期待値の計算、"
        "このサイトのAIの◎を買い続けたらどうなったかのシミュレーター、収支ノート、税金の目安の6つ。入れた数字は、ブラウザの中だけで計算する。</p>"
        f"<section class='card'><h2>ツールの一覧</h2><ul class='tools'>{lis}</ul></section>"
        "<section class='card'><h2>このサイトについて</h2><p>このサイトでは、AIが中央競馬・地方競馬のレースを毎日予想し、外れも含めた全予想の回収率を公開している。"
        "<a href='/'>今日のAI予想</a>・<a href='/results/'>成績</a>・<a href='/glossary/'>用語集</a>もあわせて使ってほしい。</p>"
        "<p class='meta'>計算の道具は、買い方をすすめるものではない。馬券は20歳から。</p></section>")
    return B.page(f"馬券の計算ツール（点数・合成オッズ・期待値・回収率・収支・税金） | {B.SITE_NAME}", body, HUB,
                  desc="馬券の点数計算、合成オッズ、期待値、AI予想の回収率シミュレーター、収支ノート、競馬の税金（一時所得）の目安を計算できる無料の道具をまとめたページ。",
                  head_extra=_ld(B, HUB, "馬券の計算ツール", []))


def _md(d: str) -> str:
    return f"{int(d[4:6])}月{int(d[6:8])}日" if d else ""


def build_pages(B, by_date: dict) -> dict[str, str]:
    since = B.STATS_FROM
    data = sim_data(by_date, since, scored=B.scored, venue_of=B.venue_of)
    js = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (B.OUT / "keisan").mkdir(parents=True, exist_ok=True)
    (B.OUT / "keisan" / "sim.json").write_text(js, encoding="utf-8")
    src = f"/keisan/sim.json?v={hashlib.md5(js.encode('utf-8')).hexdigest()[:8]}"
    span = f"{data['from'][:4]}年{_md(data['from'])}〜{_md(data['to'])}" if data.get("from") else ""
    bands = odds_band_stats(by_date, since)
    tbl = sim_table(data.get("rows") or [], B.HONMEI_FROM)
    ex = ichiji(2000000, 500000)
    examples = {
        TENSU: f"例：3連単ボックス5頭＝{sitekit.box_points('3連単', 5)}点",
        ODDS: f"例：3.0倍と6.0倍の合成オッズ＝{sitekit.synthetic_odds([3.0, 6.0]):.1f}倍",
        EV: "例：単勝5.0倍で勝つ確率25%なら、100円あたり125円",
        SIM: (f"例：今のルールで◎の単勝を買い続けた回収率は{tbl[0]['tan']:.1f}%（{tbl[0]['n']:,}レース）" if tbl and tbl[0]["n"] else ""),
        SHUSHI: "例：1,000円買って2,500円戻れば回収率250%",
        ZEIKIN: f"例：払戻金200万円・当たり馬券50万円なら、一時所得は{ex['amount']:,}円",
    }
    B.write(HUB, hub_page(B, examples))
    B.write(TENSU, tensu_page(B))
    B.write(ODDS, odds_page(B))
    B.write(EV, ev_page(B, bands, span))
    B.write(SIM, sim_page(B, data, src, span, B.HONMEI_FROM))
    B.write(SHUSHI, shushi_page(B))
    B.write(ZEIKIN, zeikin_page(B))
    data_day = f"{data['to'][:4]}-{data['to'][4:6]}-{data['to'][6:8]}" if data.get("to") else UPDATED
    return {HUB: UPDATED, TENSU: UPDATED, ODDS: UPDATED, EV: data_day, SIM: data_day, SHUSHI: UPDATED, ZEIKIN: UPDATED}
