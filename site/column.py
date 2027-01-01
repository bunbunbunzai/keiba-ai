"""コラム：columns/*.md を /column/<slug>/ に書き出す。

記事ファイルの形式
---
title: 記事タイトル
description: 検索結果に出る説明（1〜2文）
lead: 冒頭の答え（AIや検索で引用されやすい1〜2文の結論）
date: 2026-10-30
draft: true            # true の間は一覧・サイトマップに出さず noindex（URLを知っていれば見られる）
order: 1
---
本文（Markdownの一部：## 見出し、段落、- 箇条書き、1. 番号、**太字**、[リンク](/path/)、| 表 |、> 補足）

{{変数}} はサイトの記録から作った数字に置き換わる（ビルドのたびに最新になる）。
{{table_bets}} {{table_popularity}} {{table_bias}} は表に置き換わる。
<!-- … --> は公開されない（体験談の書き込み欄など）。
"""
from __future__ import annotations

import csv
import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import hubfaq  # 特集まとめに入れる「よくある質問」
import sitekit

ROOT = Path(__file__).resolve().parent.parent
COLDIR = ROOT / "columns"
BET_KEYS = {"単勝": "tan", "複勝": "fuku", "枠連": "wakuren", "馬連": "umaren", "ワイド": "wide",
            "馬単": "umatan", "3連複": "sanrenpuku", "3連単": "sanrentan"}


def esc(x) -> str:
    return html.escape("" if x is None else str(x))


def load(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def pct(a, b, digits=1) -> str:
    return f"{100 * a / b:.{digits}f}%" if b else "―"


# ---------------- 記録から数字を作る ----------------
def stats(stats_from: str) -> tuple[dict, dict]:
    v: dict[str, str] = {}
    tables: dict[str, str] = {}
    dates = sorted(p.name for p in (ROOT / "predictions").glob("*") if p.is_dir() and p.name >= stats_from)
    # 券種別（このサイトの買い目）
    bt = defaultdict(lambda: [0, 0, 0])  # 点数, 払戻, 的中点数
    n_races = stake = ret = 0
    last = None
    for d in dates:
        sc = load(ROOT / "data" / "results" / d / "score.json") or {}
        by = {r.get("race_id"): r for r in sc.get("races", [])}
        for pf in (ROOT / "predictions" / d).glob("*.json"):
            p = load(pf) or {}
            s = by.get(p.get("race_id"))
            if not s or "stake" not in s or s.get("voided") or not s["stake"]:
                continue
            last = d
            n_races += 1
            stake += s["stake"]
            ret += s["return"]
            hit = {}
            for h in s.get("hits", []):
                parts = h.split()
                if len(parts) >= 3 and "返還" not in h:
                    hit[" ".join(parts[:2])] = int(parts[2].rstrip("円"))
            for b in p.get("bets", []):
                k = f"{b['type']} {b['combo']}"
                bt[b["type"]][0] += 1
                bt[b["type"]][1] += hit.get(k, 0)
                bt[b["type"]][2] += k in hit
    v.update(races=f"{n_races:,}", roi=pct(ret, stake), stake=f"{stake:,}円", ret=f"{ret:,}円",
             asof=f"{int(last[4:6])}月{int(last[6:8])}日" if last else "―",
             asof_iso=f"{last[:4]}-{last[4:6]}-{last[6:8]}" if last else "",
             since=f"{int(stats_from[4:6])}月{int(stats_from[6:8])}日")
    total_pts = sum(x[0] for x in bt.values())
    v["bet_points"] = f"{total_pts:,}"
    rows = []
    for t, key in BET_KEYS.items():
        pts, r, h = bt.get(t, [0, 0, 0])
        v[f"bet_{key}_points"] = f"{pts:,}"
        v[f"bet_{key}_hit"] = pct(h, pts)
        v[f"bet_{key}_roi"] = pct(r, pts * 100)
        if pts:
            rows.append(f"<tr><td>{t}</td><td>{pts:,}点</td><td>{h:,}点</td><td>{pct(h, pts)}</td><td>{pct(r, pts * 100)}</td></tr>")
    tables["table_bets"] = ("<div class='scroll wr'><table><thead><tr><th>券種</th><th>買った点数</th><th>的中</th><th>的中率</th><th>回収率</th></tr></thead>"
                            f"<tbody>{''.join(rows)}</tbody></table></div>"
                            f"<p class='meta'>このサイトのAI予想の買い目（{v['since']}〜{v['asof']}、各点100円）。点数が少ない券種は偶然の影響が大きい。</p>")
    # 人気別（全レースの確定結果。単勝回収率は「その人気の馬の単勝を毎レース100円」）
    pop = defaultdict(lambda: [0, 0, 0, 0])  # レース, 1着, 3着内, 単勝払戻
    n_pop_races = 0
    for d in dates:
        for f in (ROOT / "data" / "results" / d).glob("*.json"):
            if f.name == "score.json":
                continue
            r = load(f) or {}
            rows_ = r.get("rows") or []
            if not rows_ or not any(x.get("popularity") for x in rows_) or not r.get("payouts"):
                continue
            n_pop_races += 1
            win = {str(p["combo"]): p["yen"] for p in r["payouts"].get("単勝", [])}
            for x in rows_:
                try:
                    k = int(x.get("popularity"))
                except (TypeError, ValueError):
                    continue
                if k > 5:
                    continue
                fin = str(x.get("finish"))
                pop[k][0] += 1
                pop[k][1] += fin == "1"
                pop[k][2] += fin in ("1", "2", "3")
                pop[k][3] += win.get(str(x.get("number")), 0) if fin == "1" else 0
    v["pop_races"] = f"{n_pop_races:,}"
    rows = []
    for k in range(1, 6):
        n, w, t3, y = pop.get(k, [0, 0, 0, 0])
        v[f"pop{k}_n"], v[f"pop{k}_win"], v[f"pop{k}_top3"], v[f"pop{k}_roi"] = f"{n:,}", pct(w, n), pct(t3, n), pct(y, n * 100)
        v[f"pop{k}_wins"] = f"{w:,}"
        if n:
            rows.append(f"<tr><td>{k}番人気</td><td>{n:,}</td><td>{pct(w, n)}</td><td>{pct(t3, n)}</td><td>{pct(y, n * 100)}</td></tr>")
    tables["table_popularity"] = ("<div class='scroll wr'><table><thead><tr><th>人気</th><th>頭数</th><th>勝率</th><th>3着内率</th><th>単勝回収率</th></tr></thead>"
                                  f"<tbody>{''.join(rows)}</tbody></table></div>"
                                  f"<p class='meta'>{v['since']}〜{v['asof']}の確定結果{v['pop_races']}レース（人気の記録があるレース）。単勝回収率は、その人気の馬の単勝を毎レース100円ずつ買った場合。</p>")
    # バイアス判定
    bc = Counter()
    for f in (ROOT / "data" / "bias").glob("*.json"):
        if f.name[:8] < stats_from:
            continue
        for b in (load(f) or {}).get("bias", {}).values():
            bc[b["judgement"]] += 1
    nb = sum(bc.values())
    v["bias_n"] = f"{nb:,}"
    front = sum(c for j, c in bc.items() if "先行" in j)
    closer = sum(c for j, c in bc.items() if "差し" in j)
    v["bias_front"], v["bias_front_pct"] = f"{front:,}", pct(front, nb, 0)
    v["bias_closer"], v["bias_flat"] = f"{closer:,}", f"{bc.get('フラット', 0):,}"
    rows = "".join(f"<tr><td>{esc(j)}</td><td>{c}</td><td>{pct(c, nb, 0)}</td></tr>" for j, c in bc.most_common())
    tables["table_bias"] = ("<div class='scroll wr'><table><thead><tr><th>判定</th><th>件数</th><th>割合</th></tr></thead>"
                            f"<tbody>{rows}</tbody></table></div>"
                            f"<p class='meta'>{v['since']}〜{v['asof']}、場×芝ダートごとの当日判定{nb}件（判定の方法は本文）。</p>")
    # 全レースの確定結果から：単勝オッズ帯別・4角位置別・枠別・頭数別（1番人気）・馬体重増減別・間隔別
    def band_odds(o):
        return "1.9倍以下" if o < 2 else "2.0〜3.9倍" if o < 4 else "4.0〜9.9倍" if o < 10 else "10〜19.9倍" if o < 20 else "20〜49.9倍" if o < 50 else "50倍以上"
    ob = defaultdict(lambda: [0, 0, 0, 0]); p4 = defaultdict(lambda: [0, 0, 0]); fr = defaultdict(lambda: [0, 0, 0])
    fs = defaultdict(lambda: [0, 0, 0]); bw = defaultdict(lambda: [0, 0, 0]); gap = defaultdict(lambda: [0, 0, 0])
    n_all = 0
    from datetime import date as _date
    for d in dates:
        key2race = {}
        for pf in (ROOT / "predictions" / d).glob("*.json"):
            pp = load(pf) or {}
            if pp.get("race_id"):
                key2race[pp.get("results_key") or pp["race_id"]] = pp["race_id"]
        for f in (ROOT / "data" / "results" / d).glob("*.json"):
            if f.name == "score.json":
                continue
            r = load(f) or {}
            rows_ = r.get("rows") or []
            if not rows_ or not r.get("payouts"):
                continue
            race = load(ROOT / "data" / "races" / d / f"{key2race.get(f.stem, f.stem)}.json") or {}
            hs = {h.get("number"): h for h in race.get("horses", []) or []}
            if not hs:
                continue
            n_all += 1
            win = {str(p["combo"]): p["yen"] for p in r["payouts"].get("単勝", [])}
            nf = len(rows_)
            # 人気はオッズの順位から（JRAの出馬表は人気が無い）
            ranked = sorted((hh for hh in hs.values() if hh.get("odds") and float(hh["odds"]) > 0), key=lambda hh: float(hh["odds"]))
            fav_no = ranked[0].get("number") if ranked else None
            fb = "8頭以下" if nf <= 8 else "9〜12頭" if nf <= 12 else "13〜15頭" if nf <= 15 else "16頭以上"
            for x in rows_:
                fin = str(x.get("finish")); w = fin == "1"; t = fin in ("1", "2", "3")
                h = hs.get(x.get("number"), {})
                if x.get("number") == fav_no or (fav_no is None and (x.get("popularity") == 1 or h.get("popularity") == 1)):
                    fs[fb][0] += 1; fs[fb][1] += w; fs[fb][2] += t
                try:
                    o = float(h.get("odds"))
                    if o <= 0:
                        raise ValueError
                    b = band_odds(o)
                    ob[b][0] += 1; ob[b][1] += w; ob[b][2] += t; ob[b][3] += win.get(str(x.get("number")), 0) if w else 0
                except (TypeError, ValueError):
                    pass
                q = x.get("pos4")
                if q:
                    pb = "先頭（4角1番手）" if q == 1 else "2〜3番手" if q <= 3 else "4〜6番手" if q <= 6 else "7番手以降"
                    p4[pb][0] += 1; p4[pb][1] += w; p4[pb][2] += t
                fr_ = x.get("frame") or h.get("frame")
                if fr_ and nf >= 10:
                    frb = "1〜2枠" if fr_ <= 2 else "3〜4枠" if fr_ <= 4 else "5〜6枠" if fr_ <= 6 else "7〜8枠"
                    fr[frb][0] += 1; fr[frb][1] += w; fr[frb][2] += t
                m = re.fullmatch(r"\(?([+-]?\d+)\)?", str(h.get("body_weight_change") or "").replace(" ", ""))
                if m:
                    c = int(m.group(1))
                    cb = "−10kg以下" if c <= -10 else "−9〜−4kg" if c <= -4 else "−3〜+3kg" if c <= 3 else "+4〜+9kg" if c <= 9 else "+10kg以上"
                    bw[cb][0] += 1; bw[cb][1] += w; bw[cb][2] += t
                past = h.get("past") or []
                if past and past[0].get("date"):
                    try:
                        pd = str(past[0]["date"]).replace("/", "-")
                        y, mo, da = [int(z) for z in re.findall(r"\d+", pd)[:3]]
                        wk = (_date(int(d[:4]), int(d[4:6]), int(d[6:8])) - _date(y, mo, da)).days // 7
                        gb = "連闘〜2週" if wk <= 2 else "3〜4週" if wk <= 4 else "5〜8週" if wk <= 8 else "9〜16週" if wk <= 16 else "17週以上（4ヶ月超）"
                        gap[gb][0] += 1; gap[gb][1] += w; gap[gb][2] += t
                    except Exception:  # noqa: BLE001
                        pass
    v["all_races"] = f"{n_all:,}"

    def tbl(dic, order, label, note, roi=False):
        rows = []
        for k in order:
            x = dic.get(k)
            if not x or not x[0]:
                continue
            rows.append(f"<tr><td>{k}</td><td>{x[0]:,}</td><td>{pct(x[1], x[0])}</td><td>{pct(x[2], x[0])}</td>" + (f"<td>{pct(x[3], x[0] * 100)}</td>" if roi else "") + "</tr>")
        return (f"<div class='scroll wr'><table><thead><tr><th>{label}</th><th>頭数</th><th>勝率</th><th>3着内率</th>{'<th>単勝回収率</th>' if roi else ''}</tr></thead>"
                f"<tbody>{''.join(rows)}</tbody></table></div><p class='meta'>{v['since']}〜{v['asof']}の確定結果{n_all:,}レース。{note}</p>")
    tables["table_odds_band"] = tbl(ob, ["1.9倍以下", "2.0〜3.9倍", "4.0〜9.9倍", "10〜19.9倍", "20〜49.9倍", "50倍以上"], "単勝オッズ（予想時点）", "単勝回収率は、その帯の馬の単勝を毎回100円買った場合。オッズは予想時点のもので最終オッズとは異なる。", roi=True)
    tables["table_pos4"] = tbl(p4, ["先頭（4角1番手）", "2〜3番手", "4〜6番手", "7番手以降"], "4コーナーの位置", "通過順の記録があるレースのみ（ばんえいを除く）。")
    tables["table_frame"] = tbl(fr, ["1〜2枠", "3〜4枠", "5〜6枠", "7〜8枠"], "枠", "10頭以上のレースのみ。外枠ほど頭数が多いため、頭数の列も見ること。")
    tables["table_field_fav"] = tbl(fs, ["8頭以下", "9〜12頭", "13〜15頭", "16頭以上"], "頭数（1番人気の成績）", "各レースの1番人気の馬だけを集計。")
    tables["table_bodyweight"] = tbl(bw, ["−10kg以下", "−9〜−4kg", "−3〜+3kg", "+4〜+9kg", "+10kg以上"], "馬体重の増減", "前走からの増減が記録されている馬のみ（中央が中心）。")
    tables["table_gap"] = tbl(gap, ["連闘〜2週", "3〜4週", "5〜8週", "9〜16週", "17週以上（4ヶ月超）"], "前走からの間隔", "前走の日付が記録されている馬のみ。")
    for dic, name, order in ((ob, "odds", ["1.9倍以下", "2.0〜3.9倍", "4.0〜9.9倍", "10〜19.9倍", "20〜49.9倍", "50倍以上"]), (p4, "pos4", ["先頭（4角1番手）", "2〜3番手", "4〜6番手", "7番手以降"]),
                            (fr, "frame", ["1〜2枠", "3〜4枠", "5〜6枠", "7〜8枠"]), (fs, "fieldfav", ["8頭以下", "9〜12頭", "13〜15頭", "16頭以上"]),
                            (bw, "bw", ["−10kg以下", "−9〜−4kg", "−3〜+3kg", "+4〜+9kg", "+10kg以上"]), (gap, "gap", ["連闘〜2週", "3〜4週", "5〜8週", "9〜16週", "17週以上（4ヶ月超）"])):
        for i, k in enumerate(order, start=1):
            x = dic.get(k, [0, 0, 0, 0])
            v[f"{name}{i}_n"], v[f"{name}{i}_win"], v[f"{name}{i}_top3"] = f"{x[0]:,}", pct(x[1], x[0]), pct(x[2], x[0])
            if len(x) > 3:
                v[f"{name}{i}_roi"] = pct(x[3], x[0] * 100)
    # 買い方別（strategy.py と同じ集計）：{{st:グループ:区分:roi}} / :n / :hit / :diff で本文から参照できる
    try:
        import build as _b
        import strategy as _s
        by_date = {d: _b.predictions(d) for d in dates}
        g = _s.collect(by_date, stats_from)
        for grp, bs in g.items():
            rows = []
            for k in _s._order(grp, list(bs)):
                b = bs[k]
                v[f"st:{grp}:{k}:roi"] = pct(b.ret, b.stake)
                v[f"st:{grp}:{k}:n"] = f"{b.n:,}"
                v[f"st:{grp}:{k}:hit"] = pct(b.hit, b.n)
                v[f"st:{grp}:{k}:diff"] = f"{b.ret - b.stake:+,}円"
                rows.append(f"<tr><td>{esc(k)}</td><td>{b.n:,}</td><td>{pct(b.hit, b.n)}</td><td>{pct(b.ret, b.stake)}</td><td>{b.ret - b.stake:+,}円</td></tr>")
            tables[f"table_st_{grp}"] = ("<div class='scroll wr'><table><thead><tr><th>買い方・区分</th><th>レース</th><th>的中率</th><th>回収率</th><th>収支</th></tr></thead>"
                                        f"<tbody>{''.join(rows)}</tbody></table></div><p class='meta'>{v['since']}〜{v['asof']}。買い目を1点100円ずつ買った計算で、「見送り」のレースは除く。</p>")
        # 較正：◎の想定勝率の帯ごとに、実際に◎が勝った割合・3着内の割合
        cal = defaultdict(lambda: [0, 0, 0])
        conf_c = defaultdict(lambda: [0, 0, 0])
        for d, ps in by_date.items():
            for p in ps:
                sc = p.get("_score")
                if not sc or "stake" not in sc or sc.get("voided") or not sc["stake"]:
                    continue
                hon = p.get("marks", {}).get("◎")
                wp = next((h.get("win_pct") for h in p.get("horses", []) if h.get("number") == hon), None)
                fin = str(sc.get("honmei_finish"))
                c = p.get("confidence") or "-"
                conf_c[c][0] += 1; conf_c[c][1] += fin == "1"; conf_c[c][2] += fin in ("1", "2", "3")
                try:
                    wp = float(wp)
                except (TypeError, ValueError):
                    continue
                band = "40%以上" if wp >= 40 else "30〜39%" if wp >= 30 else "20〜29%" if wp >= 20 else "20%未満"
                cal[band][0] += 1; cal[band][1] += fin == "1"; cal[band][2] += fin in ("1", "2", "3")
        rows = []
        for band in ("40%以上", "30〜39%", "20〜29%", "20%未満"):
            n, w, t = cal.get(band, [0, 0, 0])
            key = band.replace("%", "").replace("〜", "_").replace("以上", "up").replace("未満", "dn")
            v[f"cal_{key}_n"], v[f"cal_{key}_win"], v[f"cal_{key}_top3"] = f"{n:,}", pct(w, n), pct(t, n)
            if n:
                rows.append(f"<tr><td>{band}</td><td>{n:,}</td><td>{pct(w, n)}</td><td>{pct(t, n)}</td></tr>")
        tables["table_calibration"] = ("<div class='scroll wr'><table><thead><tr><th>AIの想定勝率（◎）</th><th>レース</th><th>実際の◎勝率</th><th>◎3着内率</th></tr></thead>"
                                       f"<tbody>{''.join(rows)}</tbody></table></div><p class='meta'>{v['since']}〜{v['asof']}。想定勝率はAIが予想時に付けた数字、実際の勝率は確定結果。</p>")
        rows = []
        for c in ("A", "B", "C"):
            n, w, t = conf_c.get(c, [0, 0, 0])
            v[f"conf_{c}_n"], v[f"conf_{c}_win"], v[f"conf_{c}_top3"] = f"{n:,}", pct(w, n), pct(t, n)
            if n:
                rows.append(f"<tr><td>自信度{c}</td><td>{n:,}</td><td>{pct(w, n)}</td><td>{pct(t, n)}</td><td>{v.get(f'st:conf:自信度{c}のレースだけ:hit', '―')}</td><td>{v.get(f'st:conf:自信度{c}のレースだけ:roi', '―')}</td></tr>")
        tables["table_confidence"] = ("<div class='scroll wr'><table><thead><tr><th>自信度</th><th>レース</th><th>◎勝率</th><th>◎3着内率</th><th>的中率</th><th>回収率</th></tr></thead>"
                                      f"<tbody>{''.join(rows)}</tbody></table></div><p class='meta'>{v['since']}〜{v['asof']}、見送りは除く。</p>")
    except Exception as e:  # noqa: BLE001
        print("column stats (strategy) error:", e)
    return v, tables


# ---------------- Markdown（必要な分だけ） ----------------
def inline(s: str) -> str:
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r"<a href='\2'>\1</a>", s)
    return s


PODIUM_HEAD = ["年", "1着", "2着", "3着"]


YEAR_LIST_RE = re.compile(r"year(\d{4})-(g1|juusho)-kekka")  # 年の一覧（全レースの結果）
YEAR_HEAD = ["日付", "レース", "勝ち馬（人気）", "2着", "3着"]
DATE_FIT_HEADS = (["日付", "レース", "1着", "2着", "3着"], ["日付", "レース", "コース", "前年の勝ち馬"],
                  ["日付", "レース", "競馬場・コース", "出られる馬", "前年の勝ち馬"])
WINNERS_HEAD = ["年", "勝ち馬", "人気", "騎手", "調教師", "単勝", "3連単"]  # 特集まとめの「過去10年の勝ち馬」
SHINDAN_HEAD = ["印", "馬番", "馬名", "枠", "斤量", "騎手", "評価点"]


def table_class(head: list[str]) -> str:
    """記事の表に付ける class。yr：最初の列が「年」の表（1列目は4文字なので、幅を詰める。ふつうの表は1列目を広く取っている）。
    fit：「年・1着・2着・3着」の表。スマホでは折り返して横幅に収める（横に流すと 2着・3着 が画面の外になり、
    いちばん読まれている「過去の結果」の記事の最初の画面で見えなかった。2026-12-07）。
    yk：年の一覧の結果の表（8列。障害は6列）。騎手・単勝を勝ち馬の下、3連単を3着の下に置いて、横に流さず全部見せる。
    fit dt：日付で始まる前哨戦の結果・重賞の日程の表。スマホでは折り返して横幅に収める（右の列＝勝ち馬・3着が画面の外になっていた。2026-12-24）。
    fit st：人気別・枠別などの成績の表（6列まで）。スマホで3着内率と頭数が画面の外だったので、文字を少し詰めて全部見せる（2026-12-24）。
    zs：全頭診断の表（10列）。スマホだけ、1頭を2段にして評価点・判定まで見せる（どちらもHTMLの列はそのままで、並べ方はCSS。2026-12-24）。"""
    if head[:5] == YEAR_HEAD:
        return "yk"
    if [re.sub(r"^20\d\d年の勝ち馬$", "前年の勝ち馬", h) for h in head] in DATE_FIT_HEADS:
        return "fit dt"
    if len(head) == 10 and head[:7] == SHINDAN_HEAD and head[9] == "判定":
        return "zs"
    if len(head) <= 6 and head[1:2] == ["成績"] and "3着内率" in head:
        return "fit st"
    if head == WINNERS_HEAD:
        return "yr fit"
    if not head or head[0] != "年":
        return ""
    return "yr fit" if head == PODIUM_HEAD else "yr"


NW = " class='nw'"
NUM_CELL = re.compile(r"[\d,.:%％\-−+〜~/万]+[円頭回勝票着位番年倍秒]?")  # 数字だけのマス（途中で折り返さない）
NAME_HEAD = re.compile(r"馬名|馬|勝ち馬.*|騎手|調教師")


def _wrap_td(head: str) -> str:
    """折り返す表で、縦に細長くならないよう幅を持たせる列（馬名・人の名前）。"""
    return "" if not NAME_HEAD.fullmatch(head) else " class='hj'" if head in ("騎手", "調教師") else " class='hm'"


def render(text: str, tables: dict) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    out, para, lst, ltype, tbl = [], [], [], None, []

    def flush():
        nonlocal para, lst, ltype, tbl
        if para:
            out.append("<p>" + "<br>".join(inline(x) for x in para) + "</p>")
        if lst:
            out.append(f"<{ltype}>" + "".join(f"<li>{inline(x)}</li>" for x in lst) + f"</{ltype}>")
        if tbl:
            cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in tbl if not re.fullmatch(r"\|?[\s:\-|]+\|?", r.strip())]
            head, body = cells[0], cells[1:]
            cls = table_class(head)
            wrap = cls in ("", "yr") and len(head) <= 8  # スマホで折り返して横幅に収める（CSSは build.py の .scroll.wr。2026-12-24）
            td = [_wrap_td(h) for h in head] if wrap else []
            out.append(f"<div class='scroll{' wr' if wrap else ''}'><table{f' class={chr(39)}{cls}{chr(39)}' if cls else ''}><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td{(NUM_CELL.fullmatch(c) and NW) or (td[i] if i < len(td) else '') if wrap else ''}>{inline(c)}</td>" for i, c in enumerate(r)) + "</tr>" for r in body) + "</tbody></table></div>")
        para, lst, ltype, tbl = [], [], None, []

    for line in text.splitlines():
        s = line.rstrip()
        m = re.fullmatch(r"\{\{(table_\w+|aff_\w+)\}\}", s.strip())
        if m:
            flush()
            out.append(tables.get(m.group(1), ""))
        elif not s.strip():
            flush()
        elif s.startswith("#"):
            flush()
            lv = len(s) - len(s.lstrip("#"))
            out.append(f"<h{lv}>{inline(s[lv:].strip())}</h{lv}>")
        elif s.startswith("> "):
            flush()
            out.append(f"<p class='note'>{inline(s[2:])}</p>")
        elif s.startswith("|"):
            if para or lst:
                flush()
            tbl.append(s)
        elif re.match(r"^(- |\d+\. )", s):
            t = "ol" if s[0].isdigit() else "ul"
            if para or tbl or (ltype and ltype != t):
                flush()
            ltype = t
            lst.append(re.sub(r"^(- |\d+\. )", "", s))
        else:
            if lst or tbl:
                flush()
            para.append(s.strip())
    flush()
    return "\n".join(out)


def parse(f: Path) -> dict:
    raw = f.read_text(encoding="utf-8")
    meta, body = {}, raw
    m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
    if m:
        body = m.group(2)
        for line in m.group(1).splitlines():
            if ":" in line:
                k, val = line.split(":", 1)
                meta[k.strip()] = val.split(" #")[0].strip()
    meta.setdefault("slug", f.stem)
    meta["draft"] = meta.get("draft", "false").lower() == "true"
    meta["order"] = int(meta.get("order", 99))
    meta["body"] = body
    return meta


ASSET = ROOT / "site" / "assets"


# 期間限定の特集（シリーズ名, 見出し, 説明）。コラム一覧ではこの順に並べ、ふつうの記事の一覧からは外す
FEATURE_SERIES = [
    ("aki2026", "特集：秋のG1 2026", "11〜12月のG1の日程と、5つのG1の過去10年を並べた比較。各レースの特集への入口。"),
    ("eliza2026", "特集：エリザベス女王杯2026", "11月15日（日）京都芝2200m。過去10年の全着順（JRA公式の成績）から、人気・枠・年齢・騎手の傾向と今年の出走馬をまとめている。"),
    ("mile2026", "特集：マイルチャンピオンシップ2026", "11月22日（日）京都芝1600m。過去10年の全着順から、人気・枠・年齢・騎手の傾向と、2026年のマイル路線をまとめている。"),
    ("jc2026", "特集：ジャパンカップ2026", "11月29日（日）東京芝2400mのジャパンカップに向けて、過去10年の全着順（JRA公式の成績）から人気・枠・年齢・前走・騎手の傾向と、今年の有力馬をまとめている。"),
    ("jcd2026", "特集：チャンピオンズカップ2026", "12月6日（日）中京ダート1800m。過去10年の全着順から、人気・枠・年齢・騎手の傾向と、JBC・みやこSなど前哨戦の結果をまとめている。"),
    ("hjf2026", "特集：阪神ジュベナイルフィリーズ2026", "12月13日（日）阪神芝1600m。2歳の牝馬のG1。今年の2歳重賞の結果と、過去10年の人気・枠・騎手の傾向と勝ち馬、登録馬をまとめている。"),
    ("afs2026", "特集：朝日杯フューチュリティステークス2026", "12月20日（日）阪神芝1600m。2歳王者を決めるG1。今年の2歳重賞の結果と、過去10年の人気・枠・騎手の傾向と勝ち馬、登録馬をまとめている。"),
    ("daishogai2026", "特集：中山大障害2026", "12月26日（土）中山の障害芝4100m。障害のG1。今年の障害重賞の結果と、過去10年の人気・騎手の傾向と勝ち馬、登録馬をまとめている。"),
    ("hopeful2026", "特集：ホープフルステークス2026", "12月26日（土）中山芝2000m。2歳の中距離のG1。今年の2歳重賞の結果と、過去10年の人気・枠・騎手の傾向と勝ち馬、登録馬をまとめている。"),
    ("arima2026", "特集：有馬記念2026", "12月27日（日）中山芝2500m。ファン投票の日程と過去の1位馬の成績、過去の全着順から見た人気・枠・年齢・騎手の傾向をまとめている。"),
    ("tdt2026", "特集：東京大賞典2026", "12月29日（火）大井ダート2000m。地方競馬のGI。過去10年の勝ち馬と人気、前哨戦の結果をまとめている。"),
    ("year2026", "特集：2026年の重賞を振り返る", "2026年のJRAの重賞の結果を、G1の全結果・高配当・騎手・調教師・人気の傾向などに分けてJRA公式の成績から集計している。レースが終わるたびに自動で更新する。"),
    ("year2027", "特集：2027年の重賞を振り返る", "2027年のJRAの重賞の結果を、G1の全結果・高配当・騎手・調教師・人気の傾向などに分けてJRA公式の成績から集計している。レースが終わるたびに自動で更新する。"),
    ("g1nen", "年ごとのG1 全レース結果", "終わった年のJRAのG1全レースの結果を、1年1本にまとめている。勝ち馬・2着・3着・人気・騎手・配当。"),
    ("g1kiroku", "G1の記録（2006年以降）", "JRAの平地のG1を、2006年以降の全着順（JRA公式の成績）から集計した記録集。荒れるG1・堅いG1、高配当、騎手・調教師のランキング、連覇、年齢、牝馬の記録。"),
    ("umadata", "競走馬のデータ（毛色・名前・セリ）", "JRAで走っている3歳以上の馬の競走馬情報を1頭ずつ調べて、毛色の割合、馬名の付け方と冠名、セリで取引された馬の成績を数えた。"),
    ("kochifinal", "特集：高知競馬のファイナルレース", "高知競馬の1日の最終レース「ファイナルレース」を、このサイトが記録した結果から集計した。1番人気の勝率・配当をほかのレースと比べ、全レースの結果とAI予想の成績も載せている。開催のたびに自動で更新する。"),
    ("jbc2026", "特集：JBC2026（金沢・門別）", "11月3日に行われたJBC4競走の結果と、このサイトのAI予想の振り返り。"),
    ("g12027", "特集：2027年のG1・重賞", "2027年のJRAのG1の日程と、各レースの特集まとめ（日程・前哨戦の結果・過去10年の傾向）。レースの約5か月前から順に公開している。"),
    ("jusho", "重賞の特集まとめ（G2・G3）", "G1以外のJRAの重賞を、レースの約5週間前から1レースずつまとめている。日程と去年の結果、過去10年の人気・枠・騎手の傾向と勝ち馬。"),
]
# 2027年の特集まとめ（1レース1シリーズ。scraper/g1_hub_cols.py の NEXT、site/weekly.py の FEATURE_RACE と同じ名前）。
# コラムの一覧では、1レースずつ見出しを立てると長くなるので、「特集：2027年のG1・重賞」（g12027）の下にレースの日付順でまとめる
FEATURE_2027 = ("nkimpai2027", "kkimpai2027", "feb2027", "takamatsu2027", "osaka2027", "oka2027", "ngj2027", "satsuki2027",
                "tenharu2027", "nhk2027", "vm2027", "oaks2027", "derby2027", "yasuda2027", "takara2027")
FEATURE_GROUP = {"g12027": FEATURE_2027, "jusho": ()}
_BASE_IDS = tuple(sid for sid, _, _ in FEATURE_SERIES) + FEATURE_2027
FEATURE_IDS = _BASE_IDS  # register_auto_hubs が、G1以外の重賞の特集まとめ（自動）の分を足す


def register_auto_hubs(cols: list[dict] | None = None) -> tuple[str, ...]:
    """G1以外の重賞の特集まとめ（scraper/g1_hub_cols.py が作る。頭書きに hub: auto）を、特集として登録する：
    weekly.FEATURE_RACE（series → 重賞の slug）・FEATURE_IDS・FEATURE_GROUP["jusho"]（コラムの一覧の見出し）。
    登録した series をレースの日付順で返す。何度呼んでも、最後に渡した記事の分だけが登録された状態になる。
    手で設定した特集（weekly.FEATURE_RACE にもとからある名前）は上書きしない。"""
    global FEATURE_IDS
    import weekly  # noqa: PLC0415
    for sid in list(weekly.AUTO_HUBS):
        weekly.FEATURE_RACE.pop(sid, None)
    weekly.AUTO_HUBS.clear()
    cols = columns() if cols is None else cols
    hubs = sorted(((c.get("race_date") or "", c["series"], c["race"]) for c in cols
                   if not c.get("draft") and c.get("hub") == "auto" and c.get("race") and re.search(r"\d{4}$", str(c.get("series") or ""))
                   and c["series"] not in weekly.FEATURE_RACE))
    got = tuple(dict.fromkeys(sid for _, sid, _ in hubs))
    for _, sid, race in hubs:
        weekly.FEATURE_RACE[sid] = race
        weekly.AUTO_HUBS.add(sid)
    FEATURE_GROUP["jusho"] = got
    FEATURE_IDS = _BASE_IDS + got
    return got


# レースの名前と結びつかない特集の、行事の（最後の）日。コラムの一覧の並びに使う
FEATURE_DAY = {"aki2026": "20261227", "jbc2026": "20261103"}


def _pub_day(c: dict) -> str:
    return re.sub(r"\D", "", str(c.get("date") or ""))[:8]


def _inv(d: str) -> str:
    """日付（YYYYMMDD）を、新しいほど前に並ぶキーにする。"""
    return str(99999999 - int(d or 0))


def newest_first(cols) -> list[dict]:
    """公開日の新しい順（同じ日は、あとから足した記事＝order の大きいほうを先に）。"""
    return sorted(cols, key=lambda c: (_pub_day(c), int(c.get("order") or 0)), reverse=True)


def index_sections(pub: list[dict], tk: str) -> list[tuple[str, str, str, list[dict]]]:
    """コラムの一覧（/column/）の特集の見出しを、新しい順に並べる：[(series, 見出し, 説明, 記事)]。tk は今日（YYYYMMDD）。
    1. これから行われるレースの特集（日付の近い順）
    2. レースの日が無い特集（記録集・年のまとめなど）は、記事を出した日の新しい順
    3. 終わったレースの特集（新しい順）
    見出しの中：特集の記事は順番（order）どおり。まとめて出す特集まとめは、これからのレースを近い順、終わったレースは新しい順。"""
    import weekly  # noqa: PLC0415
    out = []
    for i, (sid, head, note) in enumerate(FEATURE_SERIES):
        feats = sorted((c for c in pub if c.get("series") == sid), key=lambda c: int(c.get("order") or 0))
        grp = sorted((c for c in pub if c.get("series") in FEATURE_GROUP.get(sid, ())),
                     key=lambda c: (0, c.get("race_date", "")) if c.get("race_date", "") >= tk else (1, _inv(c.get("race_date", ""))))
        d = "" if sid in FEATURE_GROUP else (FEATURE_DAY.get(sid) or weekly.hub_date(sid) or next((c.get("race_date") for c in feats if c.get("race_date")), ""))
        feats += grp
        if d:
            key = (0, d) if d >= tk else (2, _inv(d))
        else:
            key = (1, _inv(max((_pub_day(c) for c in feats), default="")))
        out.append((key, i, (sid, head, note, feats)))
    return [t for _, _, t in sorted(out, key=lambda x: (x[0], x[1]))]


def _hidden_hub(c: dict) -> bool:
    """Googleに載せない特集まとめ：G1以外の重賞の、自動で作った特集まとめ（2026-11-26〜）。
    Bingの検索とAIの回答の入口にするためのページで、Googleには量産と見られないよう、重賞のデータ記事と同じく noindex にしてサイトマップから外す。"""
    return c.get("hub") == "auto" and (c.get("race_grade") or "") not in ("G1", "J・G1")


def _feature_rel(c: dict, pub: list[dict], tk: str) -> list[tuple[str, list[dict]]]:
    """特集の記事の下に並べる関連リスト：[(見出し, 記事)]。tk は今日（YYYYMMDD）。
    G1などの特集：この特集のほかの記事・ほかの特集（6本。G2・G3の特集まとめは入れない）・近く行われるG2・G3の特集まとめ（4本）。
    G2・G3の特集まとめ（自動）：そのレースのデータ記事・近く行われるG1の特集まとめ（4本）・ほかのG2・G3の特集まとめ（4本）。"""
    import weekly  # noqa: PLC0415
    autos = set(FEATURE_GROUP.get("jusho", ()))
    day = lambda o: weekly.hub_date(o.get("series")) or o.get("race_date") or ""
    order = lambda o: int(o.get("order") or 0)

    def upcoming(pool: list[dict], n: int) -> list[dict]:
        return [o for _, o in sorted(((day(o), o) for o in pool if day(o) and day(o) >= tk), key=lambda t: (t[0], t[1]["slug"]))][:n]
    firsts = [o for o in pub if o is not c and str(o.get("order")) == "1" and o.get("series") in FEATURE_IDS and o.get("series") != c.get("series")]
    if c.get("series") in autos:
        data = sorted((o for o in pub if o.get("series") == "gdata" and o.get("race") == c.get("race")), key=order)
        g1 = [o for o in firsts if o["series"] not in autos and (o.get("race_grade") or "G1") in ("G1", "J・G1")]
        return [(f"{c.get('race_name') or 'このレース'}のデータ記事", data), ("近く行われるG1の特集まとめ", upcoming(g1, 4)),
                ("ほかの重賞（G2・G3）の特集まとめ", upcoming([o for o in firsts if o["series"] in autos], 4))]
    same = sorted((o for o in pub if o is not c and o.get("series") == c.get("series")), key=order)
    if str(c.get("order")) == "1" and same:
        body = c.get("body") or ""
        if sum(f"/column/{o['slug']}/" in body for o in same) * 2 >= len(same):
            same = []  # 特集まとめの本文に手で並べた記事の一覧がある：同じ記事の一覧を下にもう一度出さない（有馬記念で2回並んでいた。2026-12-21）
    # ほかの特集：これから行われるレースの特集（日付の近い順）を先に、6つまで
    others = [o for o in firsts if o["series"] not in autos]
    hd = {o["slug"]: day(o) for o in others}
    others = sorted(others, key=lambda o: (not hd[o["slug"]], hd[o["slug"]] < tk, hd[o["slug"]] if hd[o["slug"]] >= tk else str(99999999 - int(hd[o["slug"]] or 0))))[:6]
    return [("この特集のほかの記事", same), ("ほかの特集", others),
            ("近く行われる重賞（G2・G3）の特集まとめ", upcoming([o for o in firsts if o["series"] in autos], 4))]


def hero_of(c: dict) -> str:
    """記事の挿絵（assets/<stem>.jpg の stem）。専用の絵が無い重賞記事は、コース・季節に合う汎用の絵を使う。"""
    if (ASSET / f"col-{c['slug']}.jpg").exists():
        return f"col-{c['slug']}"
    if str(c.get("hero", "")).startswith("col-") and (ASSET / f"{c['hero']}.jpg").exists():  # 記事専用に描いた絵
        return c["hero"]
    own = __import__("build").g1_pic(c.get("title", ""))  # G1の特集は、そのG1の専用の絵（汎用の季節の絵より優先）
    if own:
        return own
    if c.get("hero") and (ASSET / f"{c['hero']}.jpg").exists():  # 特集記事などは、既存の汎用の絵を名前で指定できる
        return c["hero"]
    if c.get("auto") != "true":
        return ""
    d = c.get("race_date", "") or re.sub(r"\D", "", c.get("date", ""))[:8]
    r = load(ROOT / "data" / "races" / d / f"{c.get('race_id', '')}.json") or {}
    text = f"{c.get('title', '')} {c.get('description', '')}"
    m = re.search(r"(芝|ダ)(\d{3,4})m", text)
    t = re.search(r"(\d{1,2}:\d{2})発走", text)
    try:
        return __import__("build").race_pic(f"{r.get('race_name') or ''} {c.get('title', '')}", r.get("venue") or "",
                                            r.get("surface") or (m.group(1) if m else ""),
                                            r.get("distance") or (m.group(2) if m else 0),
                                            r.get("post_time") or (t.group(1).zfill(5) if t else ""), d)
    except Exception:  # noqa: BLE001
        return ""


# ---------- 本文の馬名を馬のページへ ----------
# 検索から来る人の入口は G1特集と馬のページが多い（2026-11-20、GA4）。記事に出てくる馬から、その馬の成績とAI評価へ進めるようにする。
# 馬のページがある馬（2回以上評価した馬）だけ、記事ごとに最初の1回だけリンクする。見出し・表の見出し・既存のリンクの中は触らない。
# 片仮名が前後に続く所は別の言葉の一部なので外す（例：「スター」という馬がいても「スターアニス」には付けない）。
_KANA = "ァ-ヶーｦ-ﾟA-Za-zＡ-Ｚａ-ｚ・"
HORSE_NAMES: set = set()  # build.py が馬のページを作る馬名を入れる（build を別名で import すると中身が空のため、直接渡す）
_HRX = None
_SKIP_TAGS = ("a", "h1", "h2", "h3", "h4", "th", "code", "pre", "script", "style", "summary")


def _horse_rx(names):
    global _HRX
    if _HRX is None or _HRX[0] != len(names):
        cand = sorted((n for n in names if len(n) >= 3), key=len, reverse=True)
        _HRX = (len(names), re.compile(r"(?<![%s])(%s)(?![%s])" % (_KANA, "|".join(map(re.escape, cand)), _KANA)) if cand else None)
    return _HRX[1]


def link_horses(body_html: str, names, href, limit: int = 40) -> str:
    """names：馬のページがある馬名の集合、href(name)：その馬のページのURL。"""
    rx = _horse_rx(names) if names else None
    if not rx:
        return body_html
    done = set(re.findall(r"href='/horse/([0-9a-f]+)/'", body_html))
    out, depth, n = [], 0, 0
    for part in re.split(r"(<[^>]+>)", body_html):
        if part.startswith("<"):
            m = re.match(r"<(/?)([a-zA-Z0-9]+)", part)
            if m and m.group(2).lower() in _SKIP_TAGS:
                depth += -1 if m.group(1) else (0 if part.endswith("/>") else 1)
                depth = max(depth, 0)
            out.append(part)
            continue
        if depth or n >= limit or not part.strip():
            out.append(part)
            continue

        def sub(m):
            nonlocal n
            name = m.group(1)
            h = href(name)
            hid = h.rstrip("/").split("/")[-1]
            if hid in done or n >= limit:
                return name
            done.add(hid)
            n += 1
            return f"<a class='hname' href='{h}'>{name}</a>"
        out.append(rx.sub(sub, part))
    return "".join(out)


def _iso(x) -> str:
    d = re.sub(r"\D", "", str(x or ""))[:8]
    return f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 else ""


_DYN = re.compile(r"\{\{(?!aff_)[^{}\n]+?\}\}")


def modified(c: dict, v: dict, today_iso: str) -> tuple[str, bool]:
    """記事の更新日と、数字が自動で変わる記事か。
    サイトマップの更新日を毎日「今日」にしていたのを、中身が変わった日にする（変わらない記事まで毎日更新と申告すると、
    検索エンジンがサイトマップの日付を信用しなくなり、新しいページを見つけるのが遅れる）。
    - 数字を差し込む記事（{{...}}）：データの最終日
    - それ以外：公開日・updated・レースの日のうち新しいもの"""
    dyn = bool(_DYN.search(" ".join(str(c.get(k, "")) for k in ("body", "title", "lead", "description"))))
    cands = [_iso(c.get("date")), _iso(c.get("updated")), _iso(c.get("race_date")) if c.get("auto") == "true" else ""]
    if dyn:
        cands.append(v.get("asof_iso", ""))
    d = max((x for x in cands if x), default="")
    return (min(d, today_iso) if d else today_iso), dyn


def subst(s: str, v: dict) -> str:
    return re.sub(r"\{\{([^{}\n]+?)\}\}", lambda m: v.get(m.group(1).strip(), m.group(0)), s)


# コラムの下の「このサイトについて」に入れる、このサイトの成績の数字（HTML。build.py の site_record_html が入れる。2026-12-11〜）
SITE_RECORD = ""
# 本文に差し込む、AI予想の実力と限界（/limits/）と同じ数字（{{jt:...}}。build.py が jitsuryoku.column_vars で入れる。2026-12-13〜）
EXTRA_VARS: dict[str, str] = {}
BING_EXTRA: dict[str, str] = {}  # Googleにだけ載せない記事（G2・G3の重賞データ記事）のパス → 更新日。build.py が IndexNow 用の一覧に足す


def byline() -> str:
    """記事の日付の横に出す作り手（2027-01-01〜。構造化データの author と同じ）。"""
    return "・作成 <a href='/operator/'>競馬全頭ログ</a>"


def about_maker() -> str:
    """記事の下の「このサイトについて」に足す、作っている人とAIの使い方（2027-01-01〜）。"""
    return ("<p>運営は、個人の「全頭ログの中の人」。記事の文章はAIを使って作っている。AIとの分担と、誤りを見つけたときの連絡先は"
            "<a href='/operator/'>運営者情報</a>へ。</p>")


def _hidden_gdata(c: dict) -> bool:
    """Googleに載せない重賞データ記事（2026-11-20〜）：自動で作った重賞のデータ記事（series: gdata）のうち、G1（J・G1を含む）以外のレースの分。
    G2・G3まで1レース4〜5本ずつ自動で書いた記事が5日で86本に増え、Googleにサイト全体を量産と見られやすいため。
    ページとサイト内のリンクは残し、noindex にしてサイトマップから外す。レースの格は data/graded_hist（weekly._K）から引く。"""
    if c.get("series") != "gdata" or not c.get("race"):
        return False
    import weekly  # noqa: PLC0415
    ys = weekly._K.get(c["race"]) or {}
    if not ys:  # 重賞の一覧が読めないときは、隠さない（間違って全部を外さないように）
        return False
    y = int(re.sub(r"\D", "", str(c.get("year") or c.get("race_date") or ""))[:4] or 0)
    g = (ys.get(y) or {}).get("grade") or next((r.get("grade") for _, r in sorted(ys.items(), reverse=True) if r.get("grade")), "")
    return g not in ("G1", "J・G1")


def _hidden_flag(c: dict) -> bool:
    """頭書きに google: off と書いた記事も Google にだけ載せない（2026-12-08〜。年の一覧など、Google に載せるかを12月下旬に決める記事。
    書くのは scraper/year_cols.py の GOOGLE_OFF）。"""
    return str(c.get("google") or "").strip().lower() == "off"


TEMPLATE_KINDS = ("nenrei-kishu", "ninki-waku", "zenso")  # G1 の自動データ記事のうち Google にだけ載せない種類（2026-12-11〜）


def _hidden_template(c: dict) -> bool:
    """Google にだけ載せない、型で作った記事（2026-12-11〜。11月のコアアップデートへの対応）。Bing などには今までどおり知らせる。
    - 重賞の自動データ記事のうち 年齢・騎手／人気・枠／前走（kind。G1 の分。G2・G3 は _hidden_gdata で 11/20 から外している）と、
      11月前半の特集の中で同じ型で書いた記事（mile-nenrei-kishu など）。1レースに5〜6本の同じ型が並ぶ形で、要点（人気・年齢・枠・騎手）は
      「過去の結果」の「勝ち馬の共通点」にある。ジンクスと過去の結果は、Google で今もクリックがあるので載せたまま。
    - 有馬記念2026のファン投票の記事（推し・投票の案内。最終結果が出た 12/10 で役目を終えた。結果の記事 arima2026-fan-vote は載せる）"""
    slug = c.get("slug") or ""
    if c.get("kind") in TEMPLATE_KINDS or re.search(r"-(nenrei-kishu|ninki-waku)$", slug):
        return True
    return bool(re.match(r"arima2026-(oshi|vote)-", slug))


def columns() -> list[dict]:
    return sorted((parse(f) for f in COLDIR.glob("*.md")), key=lambda c: (c["order"], c["slug"]))


def _with_faq(c: dict, tables: dict) -> tuple[str, dict | None]:
    """（「よくある質問」を差し込んだ本文の Markdown, 検索エンジン向けの FAQPage）。
    差し込むのは、レースの特集まとめ（〇〇<年>-guide）の、レースの前だけ（文面は site/hubfaq.py、日程は weekly.hub_info）。
    ほかの記事・日程が分からない・レースが終わった・作れなかったときは、本文をそのまま返す（記事は必ず出す）。
    質問の中にPR（そのレースを買えるサイト）を出したら c["_faq_pr"] を立て、記事の末尾には同じPRを出さない（_aff_for）。"""
    import weekly  # noqa: PLC0415
    c["_faq_pr"] = False
    rslug = weekly.FEATURE_RACE.get(c.get("series") or "")
    if not rslug or not c.get("slug", "").endswith("-guide"):
        return c["body"], None
    try:
        info = weekly.hub_info(rslug, str(c["series"])[-4:], {"date": c.get("race_date"), "venue": c.get("race_venue"),
                                                              "course": c.get("race_course"), "grade": c.get("race_grade")},
                               hubfaq.post_hint(c["body"]))
        md, ld = hubfaq.faq_md(info), hubfaq.faq_ld(info)
    except Exception as e:  # noqa: BLE001
        print(f"[column] よくある質問を作れなかった（{c.get('slug')}）: {e}")
        return c["body"], None
    c["_faq_pr"] = "{{aff_nar}}" in md and bool(tables.get("aff_nar"))
    return hubfaq.insert_md(c["body"], md), ld


TOC_MIN = 4  # 見出し（##）がこの数以上ある記事には目次を付ける
_TOC_H2 = re.compile(r"^<h2>(.*?)</h2>$", re.M)


def add_toc(body_html: str, after: int = 0) -> str:
    """本文の ## 見出しに番号のidを振り、目次を差し込む。ふつうは最初の見出しの前。
    after を渡すと、その数の節のあと（after+1 番めの見出しの前）に置く（最初の節の表を、スマホの最初の画面に出したい記事用）。"""
    heads = _TOC_H2.findall(body_html)
    if len(heads) < TOC_MIN:
        return body_html
    n = iter(range(1, len(heads) + 1))
    body_html = _TOC_H2.sub(lambda m: f"<h2 id='s{next(n)}'>{m.group(1)}</h2>", body_html)
    toc = ("<nav class='toc' aria-label='目次'><p>目次</p><ol>"
           + "".join(f"<li><a href='#s{i}'>{re.sub(r'<[^>]+>', '', h)}</a></li>" for i, h in enumerate(heads, 1)) + "</ol></nav>")
    k = after + 1 if 0 < after < len(heads) else 1
    return body_html.replace(f"<h2 id='s{k}'>", toc + f"<h2 id='s{k}'>", 1)


# ---------- ファン投票の記事から、最新の順位（特集まとめの冒頭の箱に出す） ----------
_VOTE_HEAD = re.compile(r"(?m)^## (.*(?:中間発表|最終結果).*)$")


def vote_top(body_md: str) -> dict | None:
    """ファン投票の記事の本文から、いちばん上にある発表（新しい回を上に足していく決まり）の {label: 見出し, top: 上位3頭の馬名}。
    見出し（「中間発表」か「最終結果」を含む ## ）の節の中の、「| 順位 | 馬名 |…」の表を読む。3頭読めなければ None（箱に入口を出さない）。"""
    m = _VOTE_HEAD.search(body_md or "")
    if not m:
        return None
    rest = body_md[m.end():]
    j = rest.find("\n## ")
    names, on = {}, False
    for line in (rest if j < 0 else rest[:j]).splitlines():
        cells = [x.strip() for x in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
        if len(cells) >= 2 and cells[0] == "順位" and cells[1] == "馬名":
            on = True
        elif on and len(cells) >= 2 and cells[0].isdigit():
            nm = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cells[1]).replace("*", "").strip()
            names.setdefault(int(cells[0]), nm)
        elif on and not cells:
            break
    top = [names.get(i) for i in (1, 2, 3)]
    return {"label": m.group(1).strip(), "top": top} if all(top) else None


# ---------- 重賞の「過去の結果」の記事（kind: kako-kekka）：表を先に出す並べ方と、レースが終わったあとの言い方 ----------
def is_kekka(c: dict) -> bool:
    """重賞の「過去の結果」の記事か。JRAの重賞データ記事（series: gdata）と、特集の中に手で書いた記事（その特集のレースの分だけ。
    地方のレースは data/graded_hist に無いので、手で書いて特集に入れる。例：東京大賞典）。どちらも頭書きに kind: kako-kekka と race: を書く。
    特集のレースと race: が違う記事（書きまちがい）は、ふつうの記事として扱う（別のレースの結果を出さないため）。"""
    if c.get("kind") != "kako-kekka" or not c.get("race"):
        return False
    if c.get("series") == "gdata":
        return True
    import weekly  # noqa: PLC0415
    return weekly.FEATURE_RACE.get(c.get("series") or "") == c["race"]


def done_race(c: dict) -> dict | None:
    """この記事のレースが終わっていれば、その年の結果（weekly._result_of の形）。特集まとめと「過去の結果」の記事は、自分の結果の箱があるので除く。
    データ記事（gdata）は、記事に書いたレースの日（race_date）の結果だけを使う（前の年・次の年の記事に別の年の結果を出さない）。"""
    import weekly  # noqa: PLC0415
    if c["slug"].endswith("-guide") or c.get("auto") == "true" or is_kekka(c):
        return None
    s = str(c.get("series") or "")
    if s == "gdata":
        res = weekly._result_of(c["race"], str(c["year"])) if c.get("race") and str(c.get("year") or "").isdigit() else None
        return res if res and res["date"] == str(c.get("race_date") or "") else None
    return weekly._result_of(weekly.FEATURE_RACE[s], s[-4:]) if s in weekly.FEATURE_RACE else None


DONE_HEAD = "年の答え合わせ"  # ジンクスの記事に、レースのあとで書き足す見出し（## 2026年の答え合わせ）


def done_title(c: dict) -> str:
    """ジンクスの記事の題名の「…今年も続くか」を、レースのあとの言い方に直す。答え合わせの見出しがある記事は、それを題名にも書く。"""
    t = c.get("title", "")
    head = f"{c.get('year')}{DONE_HEAD}"
    return t.replace("…今年も続くか", f"｜{head}" if f"## {head}" in c.get("body", "") else "")


def kekka_after(body_md: str, year: str) -> str:
    """レースの前に書いた「〇年に向けて」の節（「〜で行われる」）を、レースのあとの言い方に直す。節が無い・形が違えば元のまま。
    記事は scraper/graded_cols.py がレースの前にだけ作るので、終わったあとは組み立てのときに読み替える。"""
    m = re.search(rf"(?m)^## {re.escape(year)}年に向けて$", body_md)
    if not m:
        return body_md
    j = body_md.find("\n## ", m.end())
    j = len(body_md) if j < 0 else j
    sec = f"## {year}年のレース" + body_md[m.end():j]
    i = sec.find("で行われる（")
    if i >= 0:  # 「〜で行われる（3歳以上）。」の文を過去の言い方にし、そのすぐあとに、結果の場所の案内を1文足す
        sec = sec[:i] + "で行われた（" + sec[i + len("で行われる（"):]
        k = sec.find("。", i)
        if k >= 0:
            sec = sec[:k + 1] + "結果と払戻は、このページの冒頭に載せている。" + sec[k + 1:]
    return body_md[:m.start()] + sec + body_md[j:]


def kekka_head(title: str, desc: str, res: dict | None, year: str) -> tuple[str, str]:
    """レースが終わったあとの (題名, 説明文)。検索で探されるのは「結果・払戻」なので、今年の結果を先に書く。
    res は weekly._result_of の形（上位3頭が無ければ元のまま）。説明文の後ろには、元の説明文の最初の1文（何の一覧か）を残す。"""
    rows = (res or {}).get("rows") or []
    if len(rows) < 3:
        return title, desc
    import weekly  # noqa: PLC0415
    who = lambda x: x["name"] + (f"（{x['pop']}番人気）" if x.get("pop") else "")
    pay = "、".join(f"{k}{weekly._yen(res.get('pay') or {}, k)}" for k in ("単勝", "3連単") if weekly._yen(res.get("pay") or {}, k))
    first = desc.split("。")[0] + "。" if "。" in desc else desc
    d = (f"{res['name']}{year}は{who(rows[0])}が勝った。{rows[1]['fin']}着{who(rows[1])}、{rows[2]['fin']}着{who(rows[2])}。"
         + (pay + "。" if pay else "") + first)
    return f"{res['name']}{year}の結果と払戻｜{title.split('｜')[0]}", d


_GRAM_DROP = re.compile(r"[\s　、。・,，.．:：「」『』（）()【】［］\[\]｜|!?！？〜~\-－—%％0-9０-９]")


def _grams(text: str) -> set[str]:
    """関連記事を選ぶための文字の2文字組（日本語は単語で区切れないので2文字ずつ見る）。"""
    t = _GRAM_DROP.sub("", text)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def build(write, page, jsonld, base_url: str, site_name: str, stats_from: str, today_iso: str) -> dict[str, str]:
    """コラムを書き出し、サイトマップ用の {path: lastmod} を返す（下書きは含めない）。"""
    cols = columns()
    if not cols:
        return {}
    _B = __import__("build")
    v, tables = stats(stats_from)
    v.update(EXTRA_VARS)
    try:
        tables["aff_rakuten"] = __import__("build").aff_rakuten("column")
        tables["aff_saikyo"] = __import__("build").aff_saikyo()
        tables["aff_travel"] = __import__("build").aff_travel()  # 競馬場へ観に行く人向け（日本旅行）。場を名指ししない文
        tables["aff_nar"] = __import__("build").aff_line("nar")  # 特集まとめの「よくある質問」（地方のレース）の中に置くPR
    except Exception:  # noqa: BLE001
        tables["aff_rakuten"] = tables["aff_saikyo"] = tables["aff_nar"] = tables["aff_travel"] = ""
    # 特集まとめ（〇〇2026-guide）の題名・説明文は、レースの進み具合（出走予定馬→出走馬→枠順→AI予想→結果）で変える。
    # 一覧や関連記事の題名もそろうように、ここで書き換えておく
    import weekly  # noqa: PLC0415
    for c in cols:
        if c["slug"].endswith("-guide") and c.get("series") in weekly.FEATURE_RACE and re.search(r"\d{4}$", c["series"]):
            ph = weekly.hub_phase(weekly.FEATURE_RACE[c["series"]], c["series"][-4:])
            if ph:
                c.update(title=ph["title"], description=ph["desc"], _since=ph["since"], _phase=ph["phase"])
    # 重賞の「過去の結果」の記事：レースが終わったら、題名・説明文に今年の結果を書く（本文の冒頭にも結果の箱を出す。下の _kekka）。
    # 結果は、その記事のレースの日（race_date）のものだけを使う（別の年の結果を出さない）
    for c in cols:
        if is_kekka(c) and str(c.get("year") or "").isdigit():
            res = weekly._result_of(c["race"], str(c["year"]))
            if res and res["date"] == str(c.get("race_date") or ""):
                t, d = kekka_head(c.get("title", ""), c.get("description", ""), res, str(c["year"]))
                c.update(title=t, description=d, _since=weekly._iso(res["date"]), _kekka=True)
    # 特集の中の記事と、重賞のデータ記事（ジンクス・人気と枠など）：レースが終わったら、題名の下に短い結果を出す（2027-01-01〜）。
    # レース前の文のまま残り、検索で来た人に結果も次の行き先も出ていなかった（有馬記念は22本のうち21本）
    for c in cols:
        if (dn := done_race(c)):
            c.update(_done=dn, title=done_title(c), _since=weekly._iso(dn["date"]))
    pub = [c for c in cols if not c["draft"]]
    lastmod = {}
    autos_new =sorted((o for o in pub if o.get("auto") == "true"), key=lambda o: o.get("date", ""), reverse=True)
    _tk = today_iso.replace("-", "")
    # 重賞のデータ記事：これから行われるレースを日付の近い順に、終わったレースは新しい順に続ける
    gdata_new = sorted((o for o in pub if o.get("series") == "gdata"),
                       key=lambda o: ((0, o.get("race_date", "")) if o.get("race_date", "") >= _tk else (1, str(99999999 - int(o.get("race_date") or 0))), int(o.get("order") or 0)))

    def hero_c(c):
        if "_hero" not in c:
            c["_hero"] = hero_of(c)
        return c["_hero"]

    def grams_c(c):
        if "_grams" not in c:
            c["_grams"] = _grams(subst(c.get("title", ""), v) + subst(c.get("description", ""), v))
        return c["_grams"]

    def similar(c, n):
        """タイトル・説明の似ている順（同じシリーズは少し優先）。特集と重賞の自動記事は除く。"""
        me = grams_c(c)
        cands = [o for o in pub if o is not c and o.get("auto") != "true" and o.get("series") not in FEATURE_IDS + ("weekly", "gdata")]

        def score(o):
            g = grams_c(o)
            return len(me & g) / (len(me | g) or 1) + (0.25 if c.get("series") and o.get("series") == c.get("series") else 0)
        return sorted(cands, key=score, reverse=True)[:n]

    def _li(c):
        h = hero_c(c) or ""
        th = (f"<img class='th' src='/assets/{h}-s.jpg' alt='' width='120' height='80' loading='lazy'>"
              if h and (ASSET / f"{h}-s.jpg").exists() else "")
        return (f"<li{' class=\'wth\'' if th else ''}><a href='/column/{c['slug']}/'>{th}<span class='tx'><b>{esc(subst(c.get('title', ''), v))}</b>"
                f"<span>{esc(subst(c.get('description', ''), v))}</span></span></a></li>")

    def rel_block(head, items, thumbs):
        if not items:
            return ""
        if thumbs:
            return f"<section class='card'><h2>{esc(head)}</h2><ul class='cols rel'>{''.join(_li(o) for o in items)}</ul></section>"
        return (f"<section class='card'><h2>{esc(head)}</h2><ul>"
                + "".join(f"<li><a href='/column/{o['slug']}/'>{esc(subst(o.get('title', ''), v))}</a></li>" for o in items) + "</ul></section>")

    for c in cols:
        path = f"/column/{c['slug']}/"
        title, lead = subst(c.get("title", ""), v), subst(c.get("lead", ""), v)
        desc = subst(c.get("description", ""), v)
        body_md, faq_ld = _with_faq(c, tables)  # 特集まとめには、レースの前だけ「よくある質問」を差し込む
        # 「過去の結果」の記事は、最初の節（勝ち馬の表）をスマホの最初の画面に出す：目次と見出し画像は、その節のあとに置く
        kekka = is_kekka(c)
        first = kekka or bool(YEAR_LIST_RE.fullmatch(c["slug"]))  # 結果の表が目当ての記事（年の一覧も。2026-12-24〜）
        if c.get("_kekka") or (c.get("_done") and c.get("year")):
            body_md = kekka_after(body_md, str(c["year"]))
        body_html = add_toc(render(subst(body_md, v), tables), after=1 if first else 0)
        body_html = link_horses(body_html, HORSE_NAMES, lambda nm: f"/horse/{_B.extra.short_id(nm)}/")
        if (ym := YEAR_LIST_RE.fullmatch(c["slug"])):  # 年の一覧：レースごとに、AI予想の答え合わせ・特集への入口
            body_html = weekly.year_ai_links(body_html, ym.group(1), g1_only=ym.group(2) == "g1")
        if c.get("_kekka"):  # レースが終わったら、今年の着順と払戻を冒頭に（検索で探されるのは「結果・配当」）
            body_html = weekly.result_box(c["race"], str(c["year"]), full=True) + body_html
        auto_c = c.get("auto") == "true"
        # 記事の下の関連リスト：以前は全記事の題名を並べていた（80本近く）。読む人が選びやすいように絞る
        if auto_c:
            related = (rel_block("ほかの重賞の全頭診断", [o for o in autos_new if o is not c][:5], False)
                       + rel_block("競馬の基本を知る", similar(c, 4), True))
        elif c.get("series") == "gdata":  # 重賞のデータ記事：同じレースの記事を先に、近く行われるほかの重賞を続ける
            same = sorted((o for o in pub if o is not c and o.get("series") == "gdata" and o.get("race") == c.get("race")), key=lambda o: int(o.get("order") or 0))
            near = [o for o in gdata_new if o.get("race") != c.get("race") and str(o.get("order")) == "1"][:6]
            related = (rel_block(f"{c.get('race_name', 'このレース')}のデータ記事", same, False) + rel_block("ほかの重賞のデータ記事", near, False)
                       + rel_block("最近の重賞の全頭診断", autos_new[:3], False))
        elif c.get("series") in FEATURE_IDS:  # 特集の記事は、同じ特集の記事を先に並べ、ほかの特集の入口（order 1）を続ける
            related = ("".join(rel_block(h, items, False) for h, items in _feature_rel(c, pub, _tk))
                       + rel_block("最近の重賞の全頭診断", autos_new[:3], False))
        else:
            related = rel_block("関連するコラム", similar(c, 6), True) + rel_block("最近の重賞の全頭診断", autos_new[:3], False)
        if related:
            related += "<p class='morelink'><a href='/column/'>コラムの一覧へ →</a></p>"
        mod_iso, dyn = modified(c, v, today_iso)
        if c.get("_since"):  # 題名が変わった日（JRAの発表・予想の公開・結果）を更新日にする
            mod_iso = min(max(mod_iso, c["_since"]), today_iso)
        ld = {"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc,
              "datePublished": _iso(c.get("date")) or c.get("date"), "dateModified": mod_iso, "inLanguage": "ja",
              "author": {"@type": "Organization", "name": site_name, "url": base_url + "/operator/"},
              "publisher": {"@type": "Organization", "name": site_name, "url": base_url + "/",
                            "logo": {"@type": "ImageObject", "url": base_url + "/assets/logo-mark.png"}},
              "mainEntityOfPage": base_url + path}
        crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": site_name, "item": base_url + "/"},
            {"@type": "ListItem", "position": 2, "name": "コラム", "item": base_url + "/column/"},
            {"@type": "ListItem", "position": 3, "name": title, "item": base_url + path}]}
        # 次の1クリック：特集・データ記事はそのレースのAI予想へ（冒頭に1行、記事の下に箱）。ほかの記事は今日の予想・今週末のまとめへ
        import weekly  # noqa: PLC0415
        rslug = weekly.FEATURE_RACE.get(c.get("series")) or (c.get("race") if c.get("series") == "gdata" else None)
        ns_where = "feature" if c.get("series") in FEATURE_IDS else "gdata" if c.get("series") == "gdata" else "column"
        # 特集の中の記事（まとめ以外）から特集まとめへ戻る入口。検索やAIの回答から来る人は、まとめではなく個々の記事に着くことが多い（2026-12-21）
        hub = None
        if c.get("series") in weekly.FEATURE_RACE and not c["slug"].endswith("-guide"):
            hs = f"{c['series']}-guide"
            hc = next((o for o in pub if o["slug"] == hs), None)
            if hc:
                hub = f"/column/{hs}/"
        if not hub and ns_where == "gdata":
            hub = weekly.hub_of(rslug)
        ns_top = weekly.next_mini(ns_where, rslug, hub=hub) if rslug else ("" if auto_c or c["draft"] else weekly.today_mini(ns_where))
        hub_top = hub_after = ""
        # 「過去の結果」の記事は、レースが遠い時期も同じレース（その年の答え合わせ・特集・重賞ページ）へ。今日のAI予想は勧めない（2026-12-11）
        ky = next((x for x in (str(c.get("year") or ""), str(c.get("race_date") or "")[:4], str(c.get("series") or "")[-4:])
                   if len(x) == 4 and x.isdigit()), "") if kekka else ""
        ns_box = "" if auto_c else weekly.next_card(ns_where, slug=rslug, kekka_year=ky, kekka_name=c.get("race_name") or "", hub=hub)
        # 特集まとめ（〇〇2026-guide）には、JRA発表の馬の表（枠順・出走馬・出走予定馬・特別登録馬のうち新しいもの）を自動で差し込む。
        # 位置は「レースの基本情報」のすぐ後（2つ目の見出しの前）。登録の発表前は何も出さない。
        # レースが終わったら、表の代わりに結果の箱（上位5頭・払戻・AIの◎の着順）を記事の冒頭に出す
        if rslug and c["slug"].endswith("-guide") and c.get("series") in weekly.FEATURE_RACE:
            yr = c["series"][-4:]
            # 題名のすぐ下に、開催日・コース・いまの段階と、予想などへの入口の箱を置く（スマホの最初の画面で分かるように）
            am = re.search(r"<h2 id='(s\d+)'>([^<]*過去\d+年[^<]*)</h2>", body_html)
            pm = re.search(r"(\d{1,2}:\d{2})発走", c["body"])
            anc = {"trend": f"#{am.group(1)}" if am else ""}
            if am and "傾向" not in am.group(2) and "データ" not in am.group(2):  # 「過去10年の勝ち馬」など、見出しどおりの名前で案内する
                anc.update(trend_head=am.group(2).strip(), trend_sub="このページの下にあります")
            hmeta = {"date": c.get("race_date"), "venue": c.get("race_venue"), "course": c.get("race_course"), "grade": c.get("race_grade")}
            vcol = next((o for o in pub if o["slug"] == c.get("vote")), None) if c.get("vote") else None
            vt = vote_top(vcol["body"]) if vcol else None
            if vt:  # 頭書きの vote: で指したファン投票の記事の、いちばん新しい順位（箱に入口を出す）
                hmeta["vote"] = dict(vt, href=f"/column/{vcol['slug']}/")
            hub_top = weekly.hub_top(rslug, yr, anc, pm.group(1) if pm else "", hmeta)
            if hub_top:
                ns_top = ""  # 箱に同じ案内が入るので、1行の案内は出さない
                hub_after = weekly.hub_after(rslug, yr, hmeta)
                if c.get("_phase") == "result":
                    lead = ""  # レース前に書いた前文（「〜で行われる」）は、結果が出たら出さない（すぐ下に結果の箱がある）
            box = "" if re.search(rf"{yr}年の結果</h2>", body_html) else weekly.result_box(rslug, yr)
            live = "" if box else weekly.live_section(rslug)
            if box:
                body_html = box + body_html
            elif live:
                i = [m.start() for m in re.finditer(r"<h2[ >]", body_html)]
                body_html = (body_html[:i[1]] + live + body_html[i[1]:]) if len(i) >= 2 else body_html + live
        elif rslug and c["slug"].endswith("-shusso-yotei") and c.get("series") in weekly.FEATURE_RACE:
            # 出走予定馬の記事（登録の時点の表）は、出走馬が決まったら、騎手つきの確定した表（枠順が出たら枠順）を先に出す（2026-12-24）
            body_html = weekly.waku_section(rslug) + body_html
        if c.get("_done"):
            before = str(c.get("date", "")).replace("-", "")[:8] < c["_done"]["date"]
            hub_top = weekly.done_box(rslug, c["_done"], ns_where, "" if not before else
                                      f"下の記事は、レースの前に書いたものに「{c['year']}{DONE_HEAD}」を足しました。" if f"## {c.get('year')}{DONE_HEAD}" in c["body"] else
                                      "下の記事は、レースの前に書いたものです。")
            ns_top = ""  # 箱に同じ案内が入るので、1行の案内は出さない
        # 導線（2026-11-25）：入口の多いコラムは1ページで帰る人がほとんどだった（特集まとめで1人あたり1.0〜1.25ページ）。
        # 記事の途中に1行、「次に見る」の箱は出典の一覧より上に置く（出典は長く、箱が画面7つ分ほど下になっていた）
        if not auto_c:
            h2s = [m.start() for m in re.finditer(r"<h2[ >]", body_html)]
            if len(h2s) >= 4:
                k = h2s[(len(h2s) + 1) // 2]
                body_html = body_html[:k] + weekly.mid_line(ns_where, rslug, kekka_year=ky, kekka_name=c.get("race_name") or "") + body_html[k:]
        sm = re.search(r"<h2[^>]*>(?:出典|参考|参考にした資料)[^<]*</h2>", body_html)
        if ns_box and sm:
            body_html = body_html[:sm.start()] + ns_box + body_html[sm.start():]
            ns_box = ""
        # X のフォローの案内も、長い出典の一覧より上に置く（出典の無い記事は本文のすぐあと）
        follow = _B.x_follow("column")
        sm = re.search(r"<h2[^>]*>(?:出典|参考|参考にした資料)[^<]*</h2>", body_html)
        if sm:
            body_html, follow = body_html[:sm.start()] + follow + body_html[sm.start():], ""
        if c.get("_kekka"):  # レースの前に書いた前文の最後の文（「〜で行われる」）を、終わったあとの言い方に
            lead = lead.replace("で行われる（", "で行われた（", 1)
        lead_html = (f"<p class='answer'>{inline(lead)}</p>" if lead else "") + ns_top
        if hub_top and lead and not c.get("_done"):
            # 特集まとめ：冒頭の箱のすぐ下に前文を出し、見出し画像と、公開を待つ人への案内（カレンダー登録など）はそのあとに置く
            lead_html += "<!--hero-->" + hub_after
        elif hub_after:
            lead_html += hub_after
        # 「過去の結果」の記事は、最初の節（今年の結果の箱と、勝ち馬の表）を前文より先に出す。探されているのは表そのものなので
        if auto_c and c.get("race_id"):
            lead_html += weekly.sim_line(c["race_id"])
        cut = next((body_html.find(x) for x in ("<nav class='toc'", "<h2 id='s2'>") if first and x in body_html), -1)
        main_html = body_html[:cut] + lead_html + body_html[cut:] if cut > 0 else lead_html + body_html
        html_ = (("<p class='draft'>下書き（検索エンジンには出ず、一覧にも載らない）</p>" if c["draft"] else "")
                 + f"<p class='crumb'><a href='/'>トップ</a> › <a href='/column/'>コラム</a></p><article class='col'>"
                 f"<h1>{esc(title)}</h1>{hub_top}<p class='meta'>公開 {esc(c.get('date'))}"
                 + (f"・データは{esc(v['asof'])}までの記録で自動更新" if dyn else (f"・更新 {esc(mod_iso)}" if mod_iso > (_iso(c.get('date')) or mod_iso) else "")) + byline() + "</p>"
                 + main_html + "</article>" + follow + ns_box
                 + "<section class='card'><h2>このサイトについて</h2>"
                 + ("<div class='zkfoot'><img class='zk' src='/assets/zk-normal.png' alt='全頭くん' width='64' height='64' loading='lazy'><p>" if (ROOT / "site" / "assets" / "zk-normal.png").exists() else "<p>")
                 + "AIが中央・地方の全レースを毎日予想し、外れも含めた全成績を公開している。" + SITE_RECORD + "案内役は公式キャラの全頭くん。"
                 "<a href='/'>今日の予想</a>・<a href='/results/'>成績</a>・<a href='/limits/'>AI予想の実力と限界</a>・<a href='/about/'>予想の方法</a></p>"
                 + ("</div>" if (ROOT / "site" / "assets" / "zk-normal.png").exists() else "")
                 + about_maker()
                 + "<p class='meta'>馬券の購入は20歳から。予想は的中や利益を保証するものではない。</p></section>"
                 + (_league_link(c) if auto_c else "")
                 + _aff_for(c, tables)
                 + _travel_for(c)
                 + _B.share_links(base_url + path, title)
                 + related)
        hero = hero_c(c)
        og_img = f"/assets/{hero}.jpg" if hero else "/og/default.jpg"
        if hero:
            from imgutil import webp_variants  # 見出しの画像は WebP の縮小版を先に読む（記事の最初に見える画像）
            vs = webp_variants(ROOT / "site" / "assets" / f"{hero}.jpg", _B.OUT / "assets", widths=(720, 1200))
            src = (f"<source type='image/webp' srcset='{', '.join(f'/assets/{n} {w}w' for w, n in vs)}' sizes='(max-width: 760px) 100vw, 720px'>"
                   if vs else "")
            late = next((x for x in ("<nav class='toc'", "<h2 id='s2'>") if first and x in html_), "")
            if late:  # 「過去の結果」の記事：画像は最初の節（表）のあと。最初の画面には入らないので、急いで読み込まない
                html_ = html_.replace(late, f"<picture>{src}<img class='hero' src='/assets/{hero}.jpg' alt='' width='1200' height='800' loading='lazy'></picture>{late}", 1)
            elif "<!--hero-->" in html_:  # 特集まとめ：画像は前文のあと
                html_ = html_.replace("<!--hero-->", f"<picture>{src}<img class='hero' src='/assets/{hero}.jpg' alt='' width='1200' height='800'></picture>", 1)
            else:
                html_ = html_.replace(
                    "<p class='meta'>公開", f"<picture>{src}<img class='hero' src='/assets/{hero}.jpg' alt='' width='1200' height='800' fetchpriority='high'></picture><p class='meta'>公開", 1)
            ld["image"] = base_url + og_img
        html_ = html_.replace("<!--hero-->", "")  # 見出し画像が無い記事
        older = _hidden_gdata(c) or _hidden_hub(c) or _hidden_flag(c)  # 11/20〜12/10 の決まりで外していた記事
        tmpl = not older and _hidden_template(c)  # 12/11 から外す記事（それまで Google に見せていた）
        hide = c["draft"] or older or tmpl
        if hide and not c["draft"]:
            BING_EXTRA[path] = mod_iso  # Googleにだけ載せないが、Bingなどには更新を知らせる
        _pub = _iso(c.get("date")) or ""
        hidden_kw = ({"hidden": "2026-11-20" if _pub < "2026-11-20" else ""} if older else
                     {"hidden": sitekit.GOOGLE_OFF_SINCE if _pub <= sitekit.GOOGLE_OFF_SINCE else ""} if tmpl else {})
        write(path, page(f"{title} | {site_name}", html_, path, desc=desc, noindex=True if c["draft"] else ("google" if hide else False),
                         head_extra=jsonld(ld) + jsonld(crumb) + (jsonld(faq_ld) if faq_ld else ""), og_image=og_img,
                         **({} if c["draft"] else hidden_kw)))
        if not hide:
            lastmod[path] = mod_iso
    def clip(lis: list, n: int = 6) -> str:
        """一覧が長くなりすぎないよう、最初の n 本だけ見せて残りは畳む（スマホで1ページが長すぎたため）。"""
        if len(lis) <= n + 2:
            return f"<ul class='cols'>{''.join(lis)}</ul>"
        return (f"<ul class='cols'>{''.join(lis[:n])}</ul><details class='more'><summary>残りの{len(lis) - n}本を見る</summary>"
                f"<ul class='cols'>{''.join(lis[n:])}</ul></details>")
    items = clip([_li(c) for c in newest_first(c for c in pub if c.get("auto") != "true" and c.get("series") not in ("weekly", "guide", "gdata") + FEATURE_IDS)], 10)
    items = items if "<li" in items else ""
    feat_items = ""
    jumps = []  # 一覧の上に並べる、各見出しへのジャンプ
    for sid, head, note, feats in index_sections(pub, _tk):
        if feats:
            feat_items += (f"<h2 id='{sid}'>{esc(head)}</h2><p class='meta'>{esc(note)}</p>"
                           + clip([_li(c) for c in feats], 5))
            jumps.append((sid, head.replace("特集：", "")))
    guides = sorted((c for c in pub if c.get("series") == "guide"), key=lambda c: int(c.get("order") or 0))
    guide_items = ("<h2 id='guide'>はじめての競馬ガイド</h2><p class='meta'>競馬の始め方、馬券の買い方、出馬表やパドックの見方など、最初に知っておきたいことを順番にまとめている。</p>"
                   f"<ul class='cols'>{''.join(_li(c) for c in guides)}</ul>") if guides else ""
    if guides:
        jumps.append(("guide", "はじめての競馬ガイド"))
    weeklies = sorted((c for c in pub if c.get("series") == "weekly"), key=lambda c: c.get("date", ""), reverse=True)
    weekly_items = ("<h2 id='weekly'>AI予想の週間振り返り</h2><p class='meta'>毎週、1週間分の全予想と結果をAIが分析し、当たった条件・外れた条件をまとめている。</p>"
                    + clip([_li(c) for c in weeklies[:12]], 3)) if weeklies else ""
    if weeklies:
        jumps.append(("weekly", "週間振り返り"))
    if items:
        jumps.append(("data", "初心者向け・データ分析"))
    auto_items = clip([_li(c) for c in autos_new[:40]], 6) if autos_new else ""
    if auto_items:
        auto_items = ("<h2 id='zensou'>重賞の全頭診断（レースごと）</h2><p class='meta'>重賞ごとに、AIの印・評価点・想定勝率・買い目と、確定後の結果・回顧を1本の記事にしている。レース当日の昼までに公開。</p>"
                      + auto_items + ("<p class='meta'>直近40本を表示。</p>" if len(autos_new) > 40 else ""))
        jumps.append(("zensou", "重賞の全頭診断"))
    gdata_items = ""
    if gdata_new:
        races, seen = [], set()
        for o in gdata_new:
            if o.get("race") not in seen:
                seen.add(o.get("race"))
                races.append(o.get("race"))
        blocks = ""
        for rslug in races[:20]:
            arts = [o for o in gdata_new if o.get("race") == rslug]
            d = arts[0].get("race_date", "")
            when = f"{int(d[4:6])}月{int(d[6:8])}日" if len(d) == 8 else ""
            blocks += (f"<li><b>{esc(arts[0].get('race_name', ''))}</b>" + (f"（{when}）" if when else "") + "："
                       + "・".join(f"<a href='/column/{o['slug']}/'>{esc({'kako-kekka': '過去の結果', 'ninki-waku': '人気・枠順・脚質', 'nenrei-kishu': '年齢・騎手・厩舎', 'jinx': 'ジンクス', 'zenso': '前走別'}.get(o.get('kind'), o.get('title', '')))}</a>" for o in arts) + "</li>")
        gdata_items = ("<h2 id='gdata'>重賞の過去20年データ（レースごと）</h2><p class='meta'>JRAの重賞ごとに、過去20年の全着順（JRA公式の成績）から人気・枠順・脚質・年齢・騎手の傾向と、数字の偏り（ジンクス）を集計している。レースの約2週間前に自動で公開する。</p>"
                       f"<ul>{blocks}</ul>" + (f"<p class='meta'>日付の近い{min(20, len(races))}レースを表示。</p>" if len(races) > 20 else ""))
        jumps.append(("gdata", "重賞の過去20年データ"))
    jump_html = ("<p class='jumpnav'>" + "".join(f"<a class='jn' href='#{k}'>{esc(t)}</a>" for k, t in jumps) + "</p>") if len(jumps) > 1 else ""
    write("/column/", page(f"競馬初心者向けコラム | {site_name}",
                           "<p class='crumb'><a href='/'>トップ</a> › コラム</p><h1>競馬初心者向けコラム</h1>" + __import__("build").banner("column") +
                           "<p class='answer'>馬券の種類や回収率の考え方などを、このサイトの全レースの記録（実データ）を使って解説する。数字は記録が増えるたびに自動で更新される。</p>"
                           + jump_html + feat_items + gdata_items + guide_items + weekly_items + (f"<h2 id='data'>初心者向け・データ分析</h2>{items}" if items else "<p>準備中。</p>") + auto_items,
                           "/column/", desc="競馬初心者向けに、馬券の種類・回収率・人気と勝率・トラックバイアスを、AI予想の全レースの実データで解説するコラム。",
                           noindex=not pub))
    if pub:
        lastmod["/column/"] = today_iso
    return lastmod


def _league_link(c: dict) -> str:
    """全頭診断（重賞の自動記事）からオーナーズリーグの出走画面へ。LEAGUE_URL があるときだけ。"""
    import os
    if not __import__("versus").resolve_url(os.environ.get("LEAGUE_URL")) or os.environ.get("LEAGUE_OWNERS") != "1" or not c.get("race_id"):
        return ""
    import league
    return league.article_link(str(c["race_id"]))


_JRA_VENUES = ("札幌", "函館", "福島", "新潟", "東京", "中山", "中京", "京都", "阪神", "小倉")


def _travel_for(c: dict) -> str:
    """G1 の特集まとめの末尾に置く、競馬場へ観に行く人向けのPR（日本旅行。2026-12-13）。本文に {{aff_travel}} がある記事には足さない。
    場は front matter の race_venue、無ければリードの「〇〇競馬場」から取る。取れなければ出さない。"""
    if not re.search(r"\d{4}-guide$", c.get("slug", "")) or "{aff_travel" in c.get("body", ""):
        return ""
    if not re.search(r"G1|GI(?!I)", (c.get("race_grade") or "") + (c.get("description") or "")):
        return ""
    v = c.get("race_venue") or ""
    if not v:
        m = re.search(r"([一-龥]{2,3})競馬場", c.get("lead") or "")
        v = m.group(1) if m else ""
    if not v:
        return ""
    try:
        return __import__("build").aff_travel(v)
    except Exception:  # noqa: BLE001
        return ""


def _aff_for(c: dict, tables: dict) -> str:
    """重賞のデータ記事・全頭診断の末尾に置くPR。本文にすでに入っている記事と、重賞以外の記事には足さない。

    中央の重賞：競馬最強の法則WEB（人間の予想家の見解と比べたい人向け）。地方の重賞：楽天競馬（そのレースを買える）。
    """
    if "{aff_" in c.get("body", "") or c.get("_faq_pr"):  # _faq_pr：「よくある質問」の中に、そのレースを買えるサイトのPRを出した
        return ""
    if c.get("series") == "gdata" or YEAR_LIST_RE.fullmatch(c.get("slug", "")):  # 年の一覧は入口で2番目に人が来るのに、PRが1つも無かった（2026-12-24〜）
        return tables.get("aff_saikyo", "")
    if c.get("slug", "").endswith("-guide"):  # 特集まとめ：地方のレース（front matter に race_venue がある）は楽天競馬、中央は競馬最強の法則WEB
        v = c.get("race_venue") or ""
        return tables.get("aff_rakuten" if v and not v.endswith(_JRA_VENUES) else "aff_saikyo", "")
    if c.get("auto") == "true":
        head = c.get("body", "")[:400]
        m = re.search(r"レース：.*?([^\s（）()]+)競馬場", head)
        jra = bool(m and m.group(1).endswith(_JRA_VENUES))
        return tables.get("aff_saikyo" if jra else "aff_rakuten", "")
    return ""
