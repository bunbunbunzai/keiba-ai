"""アクセスの数字を GA4・サーチコンソール・Bing Webmaster の API から読み、週報と確認の回の数字を作る。

読むだけで、どのサービスの設定も変えない（GA4 は Data API の runReport・metadata、サーチコンソールは searchAnalytics.query、
Bing は GetRankAndTrafficStats・GetQueryStats・GetPageStats だけを使う）。読めなかった数字は「読めなかった」と書く。

  # 毎週月曜の週報（先週の月〜日）。data/access/weekly/<先週の月曜>.json と .md を書く
  python scripts/access_report.py weekly
  python scripts/access_report.py weekly --today 20261214      # 日付を決めて動かす（確認用）

  # 日付の決まった確認の回（12/14・12/22・1/12）。data/access/checks/<名前>.json と .md を書く
  python scripts/access_report.py check 1214
  python scripts/access_report.py check 1222
  python scripts/access_report.py check 0112

鍵（どれか1つでも動く。無いものは「読めなかった（鍵が未設定）」になる）：
  GA_SA_KEY        Google のサービスアカウントの鍵（JSON の中身そのもの）。GA4 とサーチコンソールの両方に使う
  BING_API_KEY     Bing Webmaster Tools の API キー
設定（空なら下の既定）：GA4_PROPERTY=561810302 / GSC_SITE=sc-domain:ai-keiba-log.com / BING_SITE=https://www.ai-keiba-log.com/
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

JST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "access"

GA4_PROPERTY = os.environ.get("GA4_PROPERTY") or "561810302"
GSC_SITE = os.environ.get("GSC_SITE") or "sc-domain:ai-keiba-log.com"
BING_SITE = os.environ.get("BING_SITE") or "https://www.ai-keiba-log.com/"

CUM_START = date(2026, 10, 1)      # 累計の数え始め
GOAL_USERS = 10000                 # 2027年3月末までの累計の目標
GOAL_END = date(2027, 3, 31)
DROP_BEFORE = (date(2026, 11, 1), date(2026, 11, 14))  # Googleの表示回数が落ちる前（11/15ごろから大きく落ちた）

NA = "読めなかった"

# 参照元の分け方（上から順に当てる。AI は gemini.google.com・copilot.microsoft.com を含むので Google・Bing より先）
AI_WORDS = ("chatgpt", "openai", "perplexity", "gemini", "copilot", "claude", "anthropic", "bard", "you.com",
            "phind", "deepseek", "grok", "poe.com", "felo", "genspark")
GROUPS = ("Google", "Yahoo", "Bing", "AI", "直接", "その他")


class SourceError(Exception):
    """API が読めなかった（鍵が無い・権限が無い・通信の失敗など）。"""


# ---------------------------------------------------------------- 日付

def d2s(d: date) -> str:
    return d.isoformat()


def md(d: date) -> str:
    return f"{d.month}/{d.day}"


def span(a: date, b: date) -> str:
    return f"{md(a)}〜{md(b)}"


def last_week(today: date) -> tuple[date, date]:
    """today の前の週の月曜〜日曜（today が月曜なら、前日までの7日）。"""
    mon = today - timedelta(days=today.weekday() + 7)
    return mon, mon + timedelta(days=6)


def parse_day(s: str) -> date:
    return datetime.strptime(s.replace("-", ""), "%Y%m%d").date()


# ---------------------------------------------------------------- 集計の決まり（テストあり）

def classify(source_medium: str) -> str:
    """GA4 の「セッションの参照元 / メディア」を Google・Yahoo・Bing・AI・直接・その他に分ける。"""
    s = (source_medium or "").lower()
    src = s.split(" / ")[0].strip()
    if src == "(direct)":
        return "直接"
    if any(w in s for w in AI_WORDS):
        return "AI"
    if "google" in src:
        return "Google"
    if "yahoo" in src:
        return "Yahoo"
    if "bing" in src or src in ("msn", "msn.com"):
        return "Bing"
    return "その他"


def group_sessions(rows: list[tuple[str, int]]) -> dict[str, int]:
    out = {g: 0 for g in GROUPS}
    for sm, n in rows:
        out[classify(sm)] += n
    return out


def goal_math(cum: int, today: date) -> dict:
    remaining = max(GOAL_USERS - cum, 0)
    days_left = (GOAL_END - today).days + 1  # 今日から3/31まで（両端を含む）
    per_day = math.ceil(remaining / days_left) if days_left > 0 else None
    return {"goal": GOAL_USERS, "goal_end": d2s(GOAL_END), "remaining": remaining, "days_left": days_left, "per_day": per_day}


def first_dir(path: str) -> str:
    """ランディングページを1階層目でまとめる（/column/xxx/ → /column/）。"""
    p = (path or "").split("?")[0]
    if p in ("", "/", "(not set)"):
        return p or "(not set)"
    seg = p.strip("/").split("/")[0]
    return f"/{seg}/"


def pick_change(cands: list[dict], min_base: int = 10, min_diff: int = 5) -> dict | None:
    """前の週から一番大きく動いたものを1つ選ぶ。少ない数字では言い切らない（どちらかが min_base 以上、差が min_diff 以上）。"""
    ok = [c for c in cands if c["cur"] is not None and c["prev"] is not None
          and max(c["cur"], c["prev"]) >= min_base and abs(c["cur"] - c["prev"]) >= min_diff]
    if not ok:
        return None
    return max(ok, key=lambda c: (abs(c["cur"] - c["prev"]), max(c["cur"], c["prev"])))


def signed(n: int | None, unit: str = "") -> str:
    if n is None:
        return NA
    if n == 0:
        return "増減なし"
    return f"{n:+,}{unit}"


def change_word(n: int | None, unit: str) -> str:
    """5人増・3回減・増減なし。"""
    if n is None:
        return NA
    return "増減なし" if n == 0 else f"{abs(n):,}{unit}{'増' if n > 0 else '減'}"


def num(n) -> str:
    return NA if n is None else f"{n:,}"


# ---------------------------------------------------------------- Google（GA4・サーチコンソール）

_session = None


def google_session():
    global _session
    if _session is not None:
        return _session
    raw = os.environ.get("GA_SA_KEY", "").strip()
    if not raw:
        raise SourceError("鍵が未設定（GA_SA_KEY）")
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
    except ImportError as e:  # pragma: no cover
        raise SourceError(f"google-auth が入っていない（{e}）")
    try:
        info = json.loads(raw)
    except json.JSONDecodeError:
        raise SourceError("GA_SA_KEY が JSON として読めない（鍵ファイルの中身をそのまま入れる）")
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/analytics.readonly",
                      "https://www.googleapis.com/auth/webmasters.readonly"])
    _session = AuthorizedSession(creds)
    return _session


def _post(url: str, body: dict) -> dict:
    s = google_session()
    try:
        r = s.post(url, json=body, timeout=60)
    except Exception as e:  # 通信の失敗
        raise SourceError(f"通信に失敗（{type(e).__name__}）")
    if r.status_code != 200:
        raise SourceError(f"HTTP {r.status_code}: {r.text[:300]}")
    return r.json()


class GA4:
    def __init__(self, prop: str = GA4_PROPERTY):
        self.base = f"https://analyticsdata.googleapis.com/v1beta/properties/{prop}"
        self._meta = None

    def report(self, start: date, end: date, metrics: list[str], dims: list[str] | None = None,
               filt: dict | None = None, limit: int = 10000) -> list[dict]:
        body = {"dateRanges": [{"startDate": d2s(start), "endDate": d2s(end)}],
                "metrics": [{"name": m} for m in metrics], "limit": limit, "keepEmptyRows": False}
        if dims:
            body["dimensions"] = [{"name": d} for d in dims]
        if filt:
            body["dimensionFilter"] = filt
        res = _post(f"{self.base}:runReport", body)
        out = []
        for row in res.get("rows", []):
            rec = {d: v["value"] for d, v in zip(dims or [], row.get("dimensionValues", []))}
            for m, v in zip(metrics, row.get("metricValues", [])):
                rec[m] = int(float(v["value"] or 0))
            out.append(rec)
        return out

    def total(self, start: date, end: date, metric: str = "totalUsers", filt: dict | None = None) -> int:
        rows = self.report(start, end, [metric], filt=filt)
        return rows[0][metric] if rows else 0

    def metadata(self) -> dict:
        if self._meta is None:
            s = google_session()
            r = s.get(f"{self.base}/metadata", timeout=60)
            if r.status_code != 200:
                raise SourceError(f"HTTP {r.status_code}: {r.text[:300]}")
            self._meta = r.json()
        return self._meta

    def custom_dim(self, *names: str) -> str:
        """カスタム ディメンションの API 名を探す（表示名か、イベントのパラメータ名で）。"""
        dims = self.metadata().get("dimensions", [])
        for n in names:
            for d in dims:
                if d.get("customDefinition") and (d.get("uiName") == n or d.get("apiName") == f"customEvent:{n}"):
                    return d["apiName"]
        raise SourceError(f"カスタム ディメンション {'/'.join(names)} が見つからない")


def f_eq(field: str, value: str) -> dict:
    return {"filter": {"fieldName": field, "stringFilter": {"value": value, "matchType": "EXACT"}}}


def f_begins(field: str, value: str) -> dict:
    return {"filter": {"fieldName": field, "stringFilter": {"value": value, "matchType": "BEGINS_WITH"}}}


class GSC:
    def __init__(self, site: str = GSC_SITE):
        self.url = f"https://searchconsole.googleapis.com/webmasters/v3/sites/{quote(site, safe='')}/searchAnalytics/query"

    def query(self, start: date, end: date, dims: list[str], limit: int = 25000) -> list[dict]:
        res = _post(self.url, {"startDate": d2s(start), "endDate": d2s(end), "dimensions": dims, "rowLimit": limit})
        return [{**{d: k for d, k in zip(dims, r.get("keys", []))},
                 "clicks": int(r.get("clicks", 0)), "impressions": int(r.get("impressions", 0))}
                for r in res.get("rows", [])]

    def daily(self, start: date, end: date) -> dict[date, dict]:
        return {parse_day(r["date"]): r for r in self.query(start, end, ["date"])}


# ---------------------------------------------------------------- Bing

_DATE_RE = re.compile(r"/Date\((-?\d+)([+-]\d{4})?\)/")


def bing_date(s: str) -> date:
    m = _DATE_RE.match(s or "")
    if not m:
        raise ValueError(s)
    # ミリ秒（UTC）。後ろに時差（-0800 など）があればその土地の日付にする。無ければ太平洋時間の0時（UTCの7〜8時）とみなす
    t = datetime.fromtimestamp(int(m.group(1)) / 1000, tz=timezone.utc)
    if m.group(2):
        o = m.group(2)
        return (t + (1 if o[0] == "+" else -1) * timedelta(hours=int(o[1:3]), minutes=int(o[3:]))).date()
    return (t - timedelta(hours=7)).date()


class Bing:
    BASE = "https://ssl.bing.com/webmaster/api.svc/json/"

    def __init__(self, site: str = BING_SITE):
        self.key = os.environ.get("BING_API_KEY", "").strip()
        self.site = site

    def call(self, method: str, **params) -> list[dict]:
        if not self.key:
            raise SourceError("鍵が未設定（BING_API_KEY）")
        import requests
        try:
            r = requests.get(self.BASE + method, params={"siteUrl": self.site, "apikey": self.key, **params}, timeout=60)
        except Exception as e:
            raise SourceError(f"通信に失敗（{type(e).__name__}）")
        if r.status_code != 200:
            raise SourceError(f"HTTP {r.status_code}: {r.text[:200]}")
        d = r.json().get("d") or []
        for x in d:
            x["day"] = bing_date(x.get("Date", ""))
        return d

    def daily(self) -> dict[date, dict]:
        """日ごとの表示・クリック（サイト全体）。"""
        return {x["day"]: {"impressions": int(x.get("Impressions", 0)), "clicks": int(x.get("Clicks", 0))}
                for x in self.call("GetRankAndTrafficStats")}

    def weekly(self, method: str, key: str, n_weeks: int) -> tuple[list[dict], list[date]]:
        """言葉・ページの数字は週ごとのまとまりで返る。新しい方から n_weeks 週ぶんを足し合わせる。"""
        rows = self.call(method)
        weeks = sorted({x["day"] for x in rows}, reverse=True)[:n_weeks]
        agg: dict[str, dict] = {}
        for x in rows:
            if x["day"] not in weeks:
                continue
            a = agg.setdefault(x.get(key, ""), {key: x.get(key, ""), "impressions": 0, "clicks": 0})
            a["impressions"] += int(x.get("Impressions", 0))
            a["clicks"] += int(x.get("Clicks", 0))
            if (x.get("AvgImpressionPosition") or 0) > 0:  # 平均の掲載順位（表示回数で重みづけ。取れない行は入れない）
                a["_pos"] = a.get("_pos", 0) + x["AvgImpressionPosition"] * int(x.get("Impressions", 0))
                a["_n"] = a.get("_n", 0) + int(x.get("Impressions", 0))
        for a in agg.values():
            t, n = a.pop("_pos", 0), a.pop("_n", 0)
            if n:
                a["position"] = round(t / n, 1)
        return sorted(agg.values(), key=lambda a: (-a["impressions"], -a["clicks"])), sorted(weeks)


def bing_weeks_note(weeks: list[date]) -> str:
    if not weeks:
        return "Bingに週の数字が無かった"
    return f"Bingの言葉・ページの数字は週ごとのまとまり（{md(weeks[0])}〜{md(weeks[-1] + timedelta(days=6))}の{len(weeks)}週分）"


# ---------------------------------------------------------------- 共通の小さな読み方

def safe(errors: dict, name: str, fn, *a, **k):
    """読めなければ None を返し、理由を errors に残す。"""
    try:
        return fn(*a, **k)
    except SourceError as e:
        errors[name] = str(e)
        return None


def sum_window(daily: dict[date, dict], end: date, days: int, key: str) -> int | None:
    vals = [daily[end - timedelta(days=i)][key] for i in range(days) if end - timedelta(days=i) in daily]
    return sum(vals) if vals else None


def landing_sessions(ga: GA4, start: date, end: date) -> list[dict]:
    return ga.report(start, end, ["sessions"], ["landingPage"])


def sessions_matching(rows: list[dict] | None, pred) -> int | None:
    if rows is None:
        return None
    return sum(r["sessions"] for r in rows if pred(r.get("landingPage", "")))


# ---------------------------------------------------------------- 週報

EVENTS = ("next_step", "affiliate_click", "promo_show", "promo_close")  # サイトの中で押された数（週報に残すもの）


def detail(ga: GA4, err: dict, ws: date, we: date, lp_w: list[dict] | None, lp_p: list[dict] | None) -> dict:
    """週報に残す内訳（2026-12-24〜）：入口のページ・端末・サイトの中のクリック。施策の前後をあとから比べるため。
    読めなかったものだけ None にして、ほかの数字は残す。"""
    prev = {r["landingPage"]: r["sessions"] for r in lp_p or []}
    landing = None if lp_w is None else [
        {"page": r["landingPage"], "sessions": r["sessions"], "prev": prev.get(r["landingPage"], 0) if lp_p is not None else None}
        for r in sorted(lp_w, key=lambda r: (-r["sessions"], r["landingPage"]))[:40]]
    dev = safe(err, "ga4_device", ga.report, ws, we, ["sessions", "totalUsers"], ["deviceCategory"])
    ev = safe(err, "ga4_events", ga.report, ws, we, ["eventCount", "totalUsers"], ["eventName"])
    dim = safe(err, "ga4_next_step", ga.custom_dim, "next_step_from", "from")
    ns = safe(err, "ga4_next_step", ga.report, ws, we, ["eventCount"], [dim], f_eq("eventName", "next_step")) if dim else None
    by = {r["eventName"]: r for r in ev or []}
    # ChatGPT などのAIから来た人の入口。Bing の次に多い参照元なのに、どのページが紹介されているかが分からなかった
    ai = safe(err, "ga4_ai_landing", ga.report, ws, we, ["sessions"], ["landingPage", "sessionSourceMedium"])
    ai_lp: dict[str, int] = {}
    for r in ai or []:
        if classify(r["sessionSourceMedium"]) == "AI":
            ai_lp[r["landingPage"]] = ai_lp.get(r["landingPage"], 0) + r["sessions"]
    return {"landing": landing,
            "landing_ai": None if ai is None else dict(sorted(ai_lp.items(), key=lambda kv: (-kv[1], kv[0]))[:20]),
            "device": None if dev is None else {r["deviceCategory"]: {"sessions": r["sessions"], "users": r["totalUsers"]} for r in dev},
            "events": None if ev is None else {k: {"count": by.get(k, {}).get("eventCount", 0), "users": by.get(k, {}).get("totalUsers", 0)} for k in EVENTS},
            "next_step_from": None if ns is None else {r[dim]: r["eventCount"] for r in sorted(ns, key=lambda r: -r["eventCount"])}}


def weekly(today: date) -> dict:
    ws, we = last_week(today)
    ps, pe = ws - timedelta(days=7), we - timedelta(days=7)
    yday = today - timedelta(days=1)
    err: dict[str, str] = {}
    ga, gsc, bing = GA4(), GSC(), Bing()

    # GA4
    users_w = safe(err, "ga4", ga.total, ws, we)
    users_p = safe(err, "ga4", ga.total, ps, pe) if users_w is not None else None
    users_28 = safe(err, "ga4", ga.total, yday - timedelta(days=27), yday) if users_w is not None else None
    users_cum = safe(err, "ga4", ga.total, CUM_START, yday) if users_w is not None else None
    sm_w = safe(err, "ga4", ga.report, ws, we, ["sessions"], ["sessionSourceMedium"]) if users_w is not None else None
    sm_p = safe(err, "ga4", ga.report, ps, pe, ["sessions"], ["sessionSourceMedium"]) if users_w is not None else None
    lp_w = safe(err, "ga4", landing_sessions, ga, ws, we) if users_w is not None else None
    lp_p = safe(err, "ga4", landing_sessions, ga, ps, pe) if users_w is not None else None
    grp_w = group_sessions([(r["sessionSourceMedium"], r["sessions"]) for r in sm_w]) if sm_w is not None else None
    grp_p = group_sessions([(r["sessionSourceMedium"], r["sessions"]) for r in sm_p]) if sm_p is not None else None

    # サーチコンソール（データは2〜3日遅れて出るので、出ている最後の日までの7日を「直近7日」にする）
    gd = safe(err, "gsc", gsc.daily, DROP_BEFORE[0], yday)
    gsc_out = None
    if gd:
        last = max(gd)
        c7 = {"start": d2s(last - timedelta(days=6)), "end": d2s(last),
              "impressions": sum_window(gd, last, 7, "impressions"), "clicks": sum_window(gd, last, 7, "clicks")}
        p_end = last - timedelta(days=7)
        p7 = {"start": d2s(p_end - timedelta(days=6)), "end": d2s(p_end),
              "impressions": sum_window(gd, p_end, 7, "impressions"), "clicks": sum_window(gd, p_end, 7, "clicks")}
        base = [gd[d]["impressions"] for d in gd if DROP_BEFORE[0] <= d <= DROP_BEFORE[1]]
        base_avg = round(sum(base) / len(base)) if base else None
        now_avg = round(c7["impressions"] / 7) if c7["impressions"] is not None else None
        top = safe(err, "gsc", gsc.query, last - timedelta(days=6), last, ["query"], 5)
        gsc_out = {"last7": c7, "prev7": p7, "before_drop_avg": base_avg, "before_drop": [d2s(x) for x in DROP_BEFORE],
                   "last7_avg": now_avg, "top_queries": top,
                   "daily": [{"date": d2s(d), **{k: gd[d][k] for k in ("impressions", "clicks")}} for d in sorted(gd)]}
    elif gd is not None:
        err["gsc"] = "サーチコンソールに数字が無かった"

    # Bing
    bd = safe(err, "bing", bing.daily)
    bing_out = None
    if bd:
        last = max(bd)
        bq = safe(err, "bing", bing.weekly, "GetQueryStats", "Query", 1)
        bp = safe(err, "bing", bing.weekly, "GetPageStats", "Query", 1)  # ページのURLも Query という名前で返る
        bing_out = {"last7": {"start": d2s(last - timedelta(days=6)), "end": d2s(last),
                              "impressions": sum_window(bd, last, 7, "impressions"), "clicks": sum_window(bd, last, 7, "clicks")},
                    "prev7": {"impressions": sum_window(bd, last - timedelta(days=7), 7, "impressions"),
                              "clicks": sum_window(bd, last - timedelta(days=7), 7, "clicks")},
                    "top_queries": bq[0][:30] if bq else None,
                    "top_pages": bp[0][:30] if bp else None,
                    "queries_week": [d2s(w) for w in bq[1]] if bq else None}

    goal = goal_math(users_cum, today) if users_cum is not None else None

    # 目立った変化（前の週と比べて一番大きく動いたもの）
    cands = []
    if grp_w and grp_p:
        cands += [{"label": f"{g}から来た回数", "cur": grp_w[g], "prev": grp_p[g]} for g in GROUPS]
    if lp_w is not None and lp_p is not None:
        cw, cp = {}, {}
        for r in lp_w:
            cw[first_dir(r["landingPage"])] = cw.get(first_dir(r["landingPage"]), 0) + r["sessions"]
        for r in lp_p:
            cp[first_dir(r["landingPage"])] = cp.get(first_dir(r["landingPage"]), 0) + r["sessions"]
        cands += [{"label": f"{k} のページから入った回数", "cur": cw.get(k, 0), "prev": cp.get(k, 0)}
                  for k in set(cw) | set(cp) if k not in ("(not set)",)]
    if gsc_out:
        cands.append({"label": "Googleの検索からのクリック（直近7日）", "cur": gsc_out["last7"]["clicks"], "prev": gsc_out["prev7"]["clicks"]})
    change = pick_change(cands)

    data = {"week": {"start": d2s(ws), "end": d2s(we)}, "prev_week": {"start": d2s(ps), "end": d2s(pe)},
            "generated_at": datetime.now(JST).isoformat(timespec="minutes"), "today": d2s(today),
            "ga4": {"users_week": users_w, "users_prev_week": users_p, "users_28d": users_28,
                    "users_28d_range": [d2s(yday - timedelta(days=27)), d2s(yday)],
                    "users_cum": users_cum, "users_cum_range": [d2s(CUM_START), d2s(yday)],
                    "groups_week": grp_w, "groups_prev_week": grp_p,
                    "source_medium_week": sorted(sm_w or [], key=lambda r: -r["sessions"])[:30] if sm_w is not None else None},
            "detail": detail(ga, err, ws, we, lp_w, lp_p) if users_w is not None else None,
            "goal": goal, "gsc": gsc_out, "bing": bing_out, "change": change, "errors": err}
    data["report"] = render_weekly(data)
    return data


def render_weekly(d: dict) -> list[str]:
    ws, we = parse_day(d["week"]["start"]), parse_day(d["week"]["end"])
    g = d["ga4"]
    lines = []
    if g["users_week"] is not None:
        diff = g["users_week"] - g["users_prev_week"] if g["users_prev_week"] is not None else None
        lines.append(f"先週（{span(ws, we)}）の人数は{num(g['users_week'])}人で、前の週（{num(g['users_prev_week'])}人）から{change_word(diff, '人')}。"
                     f"直近28日は{num(g['users_28d'])}人です。")
    else:
        lines.append(f"先週（{span(ws, we)}）の人数はGA4から{NA}（{d['errors'].get('ga4', '')}）。")
    if d["goal"]:
        go = d["goal"]
        lines.append(f"10/1からの累計は{num(g['users_cum'])}人で、目標の1万人まで残り{num(go['remaining'])}人。"
                     f"3/31まで{go['days_left']}日あるので、1日あたり{num(go['per_day'])}人が必要です。")
    if g["groups_week"] and g["groups_prev_week"]:
        gw, gp = g["groups_week"], g["groups_prev_week"]
        parts = [f"{k}{gw[k]:,}回（{signed(gw[k] - gp[k])}）" for k in ("Google", "Bing", "AI")]
        lines.append(f"先週の訪問は{'、'.join(parts)}でした（Yahoo{gw['Yahoo']:,}回・直接{gw['直接']:,}回・その他{gw['その他']:,}回）。")
    s = d["gsc"]
    if s and s["last7"]["impressions"] is not None:
        l7, p7 = s["last7"], s["prev7"]
        a, b = s["last7_avg"], s["before_drop_avg"]
        if a is not None and b:
            ratio = a / b
            state = ("落ちる前の水準まで戻っています" if ratio >= 0.9 else "戻りつつあります" if ratio >= 0.6
                     else "まだ戻っていません")
            rec = f"11/1〜11/14の1日平均{b:,}回に対して今は1日{a:,}回（{ratio:.0%}）で、{state}"
        else:
            rec = "落ちる前との比べは" + NA
        lines.append(f"Googleの表示回数は直近7日（{span(parse_day(l7['start']), parse_day(l7['end']))}）で{num(l7['impressions'])}回"
                     f"（前の7日は{num(p7['impressions'])}回）、クリックは{num(l7['clicks'])}回（前は{num(p7['clicks'])}回）。{rec}。")
    else:
        lines.append(f"Googleの表示回数はサーチコンソールから{NA}（{d['errors'].get('gsc', '')}）。")
    c = d["change"]
    if c:
        lines.append(f"目立った変化：{c['label']}が{c['cur']:,}回で、前の週の{c['prev']:,}回から{change_word(c['cur'] - c['prev'], '回')}。")
    else:
        lines.append("目立った変化：前の週から大きく動いたものはありませんでした（少ない数字では言い切らないため、差が5回未満は数えていません）。")
    if d["bing"] is None and "bing" in d["errors"]:
        lines.append(f"Bingは{NA}（{d['errors']['bing']}）。")
    return lines


def render_weekly_md(d: dict) -> str:
    out = [f"# アクセス週報 {d['week']['start']}〜{d['week']['end']}", "", *d["report"], ""]
    s = d["gsc"]
    if s and s.get("top_queries"):
        out += ["## Google 直近7日のクリックの多い言葉", "", "| 言葉 | クリック | 表示 |", "|---|---:|---:|"]
        out += [f"| {q['query']} | {q['clicks']:,} | {q['impressions']:,} |" for q in s["top_queries"]]
        out.append("")
    b = d["bing"]
    if b:
        out += ["## Bing 直近7日", "", f"表示 {num(b['last7']['impressions'])}回・クリック {num(b['last7']['clicks'])}回"
                f"（前の7日は表示 {num(b['prev7']['impressions'])}回・クリック {num(b['prev7']['clicks'])}回）", ""]
        if b.get("top_queries"):
            out += [f"言葉の上位7つ（{bing_weeks_note([parse_day(w) for w in b['queries_week']])}）", "",
                    "| 言葉 | 表示 | クリック | 平均の順位 |", "|---|---:|---:|---:|"]
            out += [f"| {q['Query']} | {q['impressions']:,} | {q['clicks']:,} | {q.get('position', '―')} |" for q in b["top_queries"][:7]]
            out.append("")
        if b.get("top_pages"):
            out += ["表示の多いページの上位10", "", "| ページ | 表示 | クリック | 平均の順位 |", "|---|---:|---:|---:|"]
            out += [f"| {re.sub(r'^https?://[^/]+', '', q['Query'])} | {q['impressions']:,} | {q['clicks']:,} | {q.get('position', '―')} |" for q in b["top_pages"][:10]]
            out.append("")
    g = d["ga4"]
    if g["groups_week"]:
        out += ["## 参照元ごとのセッション数", "", "| | 先週 | 前の週 |", "|---|---:|---:|"]
        out += [f"| {k} | {g['groups_week'][k]:,} | {num((g['groups_prev_week'] or {}).get(k))} |" for k in GROUPS]
        out.append("")
    x = d.get("detail") or {}
    if x.get("landing"):
        out += ["## 入口のページ（上位15）", "", "| ページ | 先週 | 前の週 |", "|---|---:|---:|"]
        out += [f"| {r['page']} | {r['sessions']:,} | {num(r['prev'])} |" for r in x["landing"][:15]] + [""]
    if x.get("landing_ai"):
        out += ["## AI（ChatGPTなど）から来た人の入口（上位10）", "", "| ページ | 先週 |", "|---|---:|"]
        out += [f"| {k} | {v:,} |" for k, v in list(x["landing_ai"].items())[:10]] + [""]
    if x.get("device"):
        out += ["## 端末ごとのセッション数", "", "| 端末 | 先週 |", "|---|---:|"]
        out += [f"| {k} | {v['sessions']:,} |" for k, v in sorted(x["device"].items(), key=lambda kv: -kv[1]["sessions"])] + [""]
    if x.get("events"):
        label = {"next_step": "次のページへの案内", "affiliate_click": "広告（アフィリエイト）", "promo_show": "左下の小窓が出た", "promo_close": "左下の小窓を閉じた"}
        out += ["## サイトの中で押された数", "", "| | 回数 | 人数 |", "|---|---:|---:|"]
        out += [f"| {label[k]} | {v['count']:,} | {v['users']:,} |" for k, v in x["events"].items()] + [""]
    if x.get("next_step_from"):
        out += ["「次のページへの案内」が押された場所：" + "、".join(f"{k} {v:,}" for k, v in list(x["next_step_from"].items())[:15]), ""]
    if d["errors"]:
        out += ["## 読めなかったもの", ""] + [f"- {k}: {v}" for k, v in d["errors"].items()] + [""]
    return "\n".join(out)


# ---------------------------------------------------------------- 確認の回（12/14・12/22・1/12）

# レースの週（レースの6日前〜当日）ごとの「過去の結果」（/column/<race>-kako-kekka/）
RACES = [("中日新聞杯", "chunichi-shimbun-hai", date(2026, 12, 12)), ("カペラS", "capella-stakes", date(2026, 12, 13)),
         ("ターコイズS", "turquoise-stakes", date(2026, 12, 19)), ("阪神C", "hanshin-cup", date(2026, 12, 26)),
         ("中山金杯", "nakayama-kimpai", date(2027, 1, 4)), ("京都金杯", "kyoto-kimpai", date(2027, 1, 4)),
         ("フェアリーS", "fairy-stakes", date(2027, 1, 10)), ("シンザン記念", "shinzan-kinen", date(2027, 1, 11))]
NEXT_FROM = ("yearlist", "gdata", "gdata-mid", "resbox")


def is_entry(p: str) -> bool:
    """年末〜3月の入口：URLに kako-kekka か year20 を含むページ。"""
    return "kako-kekka" in p or "year20" in p


def is_entry_before(p: str) -> bool:
    """比べる相手（変更前）：/column/year2026-g1-kekka/ と kako-kekka のページ。"""
    return p.split("?")[0].rstrip("/") == "/column/year2026-g1-kekka" or "kako-kekka" in p


def check_1214(today: date) -> dict:
    ga, bing, err = GA4(), Bing(), {}
    A, B = (date(2026, 11, 30), date(2026, 12, 13)), (date(2026, 11, 16), date(2026, 11, 29))
    out: dict = {"periods": {"after": [d2s(x) for x in A], "before": [d2s(x) for x in B]}}
    lp = {k: safe(err, "ga4", landing_sessions, ga, *p) for k, p in (("after", A), ("before", B))}
    out["landing_sessions"] = {pre: {k: sessions_matching(lp[k], lambda p, pre=pre: p.startswith(pre)) for k in lp}
                               for pre in ("/venue/", "/win5/", "/graded/")}
    out["users"] = {k: safe(err, "ga4", ga.total, *p) for k, p in (("after", A), ("before", B))}
    out["users_per_day"] = {k: (round(v / 14, 1) if v is not None else None) for k, v in out["users"].items()}
    K = (date(2026, 12, 4), date(2026, 12, 13))
    ev = safe(err, "ga4", ga.report, *K, ["eventCount", "totalUsers"], None, f_eq("eventName", "keisan_use"))
    out["keisan"] = {"period": [d2s(x) for x in K],
                     "keisan_use": None if ev is None else {"count": ev[0]["eventCount"] if ev else 0, "users": ev[0]["totalUsers"] if ev else 0}}
    pv = safe(err, "ga4", ga.report, *K, ["screenPageViews"], ["pagePath"], f_begins("pagePath", "/keisan/"))
    out["keisan"]["top_pages"] = sorted(pv, key=lambda r: -r["screenPageViews"])[:3] if pv is not None else None
    klp = safe(err, "ga4", landing_sessions, ga, *K)
    out["keisan"]["landing_sessions"] = sessions_matching(klp, lambda p: p.startswith("/keisan/"))
    pages = safe(err, "bing", bing.weekly, "GetPageStats", "Query", 2)
    queries = safe(err, "bing", bing.weekly, "GetQueryStats", "Query", 2)
    out["bing"] = None
    if pages or queries:
        out["bing"] = {"note": bing_weeks_note(pages[1] if pages else queries[1]),
                       "pages": {pre: _bing_pages(pages[0], lambda u, pre=pre: pre in u) if pages else None
                                 for pre in ("/venue/", "/win5/", "/keisan/")},
                       "queries": [q for q in queries[0] if "予想" in q["Query"] or "計算" in q["Query"]][:30] if queries else None}
    out["errors"] = err
    out["lines"] = render_1214(out)
    return out


def _bing_pages(rows: list[dict], pred) -> dict:
    hit = [r for r in rows if pred(r["Query"])]
    return {"pages": len(hit), "impressions": sum(r["impressions"] for r in hit), "clicks": sum(r["clicks"] for r in hit),
            "top": hit[:5]}


def render_1214(o: dict) -> list[str]:
    L = []
    ls = o["landing_sessions"]
    L.append("入口のセッション数（11/30〜12/13 ／ 11/16〜11/29）：" + "、".join(
        f"{k} {num(v['after'])}回 ／ {num(v['before'])}回" for k, v in ls.items()))
    u, upd = o["users"], o["users_per_day"]
    L.append(f"総ユーザー数：11/30〜12/13 {num(u['after'])}人（1日{upd['after'] if upd['after'] is not None else NA}人） ／ "
             f"11/16〜11/29 {num(u['before'])}人（1日{upd['before'] if upd['before'] is not None else NA}人）")
    k = o["keisan"]
    ku = k["keisan_use"]
    L.append(f"計算ツール（12/4〜12/13）：keisan_use {num(ku['count']) if ku else NA}回・{num(ku['users']) if ku else NA}人、"
             f"/keisan/ が入口になった回数 {num(k['landing_sessions'])}回")
    if k["top_pages"] is not None:
        L.append("/keisan/ の表示回数の上位3つ：" + ("、".join(f"{r['pagePath']} {r['screenPageViews']:,}回" for r in k["top_pages"]) or "なし"))
    b = o["bing"]
    if b:
        L.append(f"Bing（{b['note']}）：" + "、".join(
            f"{pre} 表示{num(v['impressions'])}・クリック{num(v['clicks'])}" if v else f"{pre} {NA}" for pre, v in b["pages"].items()))
        if b["queries"] is not None:
            L.append("Bingの「予想」「計算」を含む言葉：" + ("、".join(f"{q['Query']}（表示{q['impressions']}・クリック{q['clicks']}）" for q in b["queries"][:10]) or "なし"))
    else:
        L.append(f"Bing：{NA}（{o['errors'].get('bing', '')}）")
    return L


def kako_week(ga: GA4, err: dict, slug: str, race_day: date, today: date) -> int | None:
    start, end = race_day - timedelta(days=6), min(race_day, today - timedelta(days=1))
    if end < start:
        return None
    rows = safe(err, "ga4", landing_sessions, ga, start, end)
    return sessions_matching(rows, lambda p: f"/{slug}-kako-kekka" in p)


def next_step_counts(ga: GA4, err: dict, start: date, end: date) -> dict | None:
    dim = safe(err, "ga4_next_step", ga.custom_dim, "next_step_from", "from")
    if dim is None:
        return None
    rows = safe(err, "ga4_next_step", ga.report, start, end, ["eventCount"], [dim], f_eq("eventName", "next_step"))
    if rows is None:
        return None
    c = {r[dim]: r["eventCount"] for r in rows}
    return {f: c.get(f, 0) for f in NEXT_FROM}


def page_users(ga: GA4, err: dict, start: date, end: date) -> dict | None:
    rows = safe(err, "ga4", ga.report, start, end, ["totalUsers"], ["pagePath"])
    if rows is None:
        return None
    return {"year20": sum(r["totalUsers"] for r in rows if "year20" in r["pagePath"]),
            "kako-kekka": sum(r["totalUsers"] for r in rows if "kako-kekka" in r["pagePath"])}


def check_entry(today: date, cur: tuple[date, date], before: tuple[date, date], races: list, decide: bool) -> dict:
    ga, bing, err = GA4(), Bing(), {}
    out: dict = {"periods": {"current": [d2s(x) for x in cur], "before": [d2s(x) for x in before]}}
    lc = safe(err, "ga4", landing_sessions, ga, *cur)
    lb = safe(err, "ga4", landing_sessions, ga, *before)
    out["entry_sessions"] = {"current": sessions_matching(lc, is_entry), "before": sessions_matching(lb, is_entry_before),
                             "current_kako_kekka": sessions_matching(lc, lambda p: "kako-kekka" in p),
                             "current_year20": sessions_matching(lc, lambda p: "year20" in p)}
    out["race_weeks"] = [{"race": n, "slug": s, "race_day": d2s(d), "week": [d2s(d - timedelta(days=6)), d2s(d)],
                          "sessions": kako_week(ga, err, s, d, today), "finished": d < today}
                         for n, s, d in races]
    out["next_step"] = next_step_counts(ga, err, *cur)
    out["page_users"] = page_users(ga, err, *cur)
    n_weeks = max(1, math.ceil(((cur[1] - cur[0]).days + 1) / 7))
    pages = safe(err, "bing", bing.weekly, "GetPageStats", "Query", n_weeks)
    out["bing"] = None if pages is None else {"note": bing_weeks_note(pages[1]),
                                              "kako-kekka": _bing_pages(pages[0], lambda u: "kako-kekka" in u),
                                              "year20": _bing_pages(pages[0], lambda u: "year20" in u)}
    if decide:
        done = [r for r in out["race_weeks"] if r["finished"] and r["sessions"] is not None]
        recent = sorted(done, key=lambda r: r["race_day"], reverse=True)[:6]
        if len(recent) < 6:
            out["decision"] = {"verdict": "判断できない", "reason": f"読めたレースが{len(recent)}つで、6つに足りない"}
        else:
            avg = sum(r["sessions"] for r in recent) / 6
            out["decision"] = {"average": round(avg, 2), "races": [r["race"] for r in recent],
                               "verdict": "やめる基準に当たる" if avg < 3 else "続ける"}
    out["errors"] = err
    out["lines"] = render_entry(out)
    return out


def render_entry(o: dict) -> list[str]:
    c, b = o["periods"]["current"], o["periods"]["before"]
    sp = lambda p: span(date.fromisoformat(p[0]), date.fromisoformat(p[1]))  # noqa: E731
    e = o["entry_sessions"]
    L = [f"入口のセッション数（kako-kekka・year20）：{sp(c)} {num(e['current'])}回"
         f"（うち kako-kekka {num(e['current_kako_kekka'])}・year20 {num(e['current_year20'])}） ／ "
         f"比べる期間 {sp(b)}（year2026-g1-kekka と kako-kekka）{num(e['before'])}回"]
    L.append("レースの週ごとの「過去の結果」：" + "、".join(
        f"{r['race']}（{md(date.fromisoformat(r['race_day']))}）{num(r['sessions']) if r['sessions'] is not None else 'まだ'}"
        + ("回" if r["sessions"] is not None else "") for r in o["race_weeks"]))
    ns = o["next_step"]
    L.append("入口からのクリック（next_step）：" + ("、".join(f"{k} {v}回" for k, v in ns.items()) if ns
                                                  else f"{NA}（{o['errors'].get('ga4_next_step', '')}）"))
    pu = o["page_users"]
    if pu:
        L.append(f"同じ期間にページを見た人数：year20のページ {pu['year20']:,}人、kako-kekkaのページ {pu['kako-kekka']:,}人")
    bg = o["bing"]
    L.append(f"Bing（{bg['note']}）：kako-kekka 表示{bg['kako-kekka']['impressions']:,}・クリック{bg['kako-kekka']['clicks']:,}、"
             f"year20 表示{bg['year20']['impressions']:,}・クリック{bg['year20']['clicks']:,}" if bg
             else f"Bing：{NA}（{o['errors'].get('bing', '')}）")
    dz = o.get("decision")
    if dz:
        if "average" in dz:
            L.append(f"新しい方から6レース（{'・'.join(dz['races'])}）の平均は{dz['average']}回で、「{dz['verdict']}」。")
            if dz["verdict"] == "やめる基準に当たる":
                L.append("提案：G2・G3の「過去の結果」を新しく作るのを止める（scraper/graded_cols.py の ONLY を空にする）。"
                         "このスクリプトは提案だけで、ファイルは変えていません。")
        else:
            L.append(f"判断：{dz['verdict']}（{dz['reason']}）。")
    return L


def check(name: str, today: date) -> dict:
    if name == "1214":
        o = check_1214(today)
    elif name == "1222":
        o = check_entry(today, (date(2026, 12, 11), date(2026, 12, 21)), (date(2026, 11, 30), date(2026, 12, 10)), RACES[:3], False)
    elif name == "0112":
        o = check_entry(today, (date(2026, 12, 11), date(2027, 1, 11)), (date(2026, 11, 9), date(2026, 12, 10)), RACES, True)
    else:
        raise SystemExit(f"check の名前は 1214・1222・0112 のどれか（{name}）")
    o.update({"name": name, "generated_at": datetime.now(JST).isoformat(timespec="minutes"), "today": d2s(today)})
    return o


# ---------------------------------------------------------------- 書き出し

def write(path: Path, data: dict, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(text + "\n", encoding="utf-8")


def has_any_key() -> bool:
    return bool(os.environ.get("GA_SA_KEY", "").strip() or os.environ.get("BING_API_KEY", "").strip())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["weekly", "check"])
    ap.add_argument("name", nargs="?", help="check の回：1214・1222・0112")
    ap.add_argument("--today", help="今日の日付 YYYYMMDD（空なら日本時間の今日）")
    ap.add_argument("--out", help="書き出す場所（空なら data/access）")
    a = ap.parse_args(argv)
    today = parse_day(a.today) if a.today else datetime.now(JST).date()
    out = Path(a.out) if a.out else OUT
    if not has_any_key():
        print("鍵（GA_SA_KEY・BING_API_KEY）がどれも未設定なので、何も読まずに終わる。")
        return 0
    if a.mode == "weekly":
        d = weekly(today)
        write(out / "weekly" / d["week"]["start"], d, render_weekly_md(d))
        print("\n".join(d["report"]))
        all_failed = d["ga4"]["users_week"] is None and d["gsc"] is None and d["bing"] is None
    else:
        if not a.name:
            ap.error("check には回の名前（1214・1222・0112）が要る")
        d = check(a.name, today)
        text = "\n".join([f"# 確認の回 {a.name}（{d['generated_at']}）", "", *[f"- {x}" for x in d["lines"]]]
                         + (["", "## 読めなかったもの", ""] + [f"- {k}: {v}" for k, v in d["errors"].items()] if d["errors"] else []))
        write(out / "checks" / a.name, d, text)
        print(text)
        all_failed = {"ga4", "bing"} <= set(d["errors"])
    if d["errors"]:
        print("\n読めなかったもの：" + " / ".join(f"{k}: {v}" for k, v in d["errors"].items()), file=sys.stderr)
    return 1 if all_failed else 0


if __name__ == "__main__":
    sys.exit(main())
