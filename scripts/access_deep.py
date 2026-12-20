"""一時的な読み取り専用の分析（GA4・Bing・サーチコンソール）。結果は out/deep.json。"""
import json, os, sys
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import access_report as ar

today = date.today()
end = today - timedelta(days=1)
s28 = end - timedelta(days=27)
p28e = s28 - timedelta(days=1); p28s = p28e - timedelta(days=27)
s7 = end - timedelta(days=6)
start_all = date(2026, 9, 1)
out = {"end": end.isoformat(), "errors": {}}

def raw(start, stop, metrics, dims=None, limit=10000, filt=None, order=None):
    body = {"dateRanges": [{"startDate": start.isoformat(), "endDate": stop.isoformat()}],
            "metrics": [{"name": m} for m in metrics], "limit": limit}
    if dims: body["dimensions"] = [{"name": d} for d in dims]
    if filt: body["dimensionFilter"] = filt
    if order: body["orderBys"] = order
    res = ar._post(f"https://analyticsdata.googleapis.com/v1beta/properties/{ar.GA4_PROPERTY}:runReport", body)
    rows = []
    for r in res.get("rows", []):
        rec = {d: v["value"] for d, v in zip(dims or [], r.get("dimensionValues", []))}
        for m, v in zip(metrics, r.get("metricValues", [])):
            x = float(v["value"] or 0); rec[m] = round(x, 4)
        rows.append(rec)
    return rows

def q(name, *a, **k):
    try:
        out[name] = raw(*a, **k)
    except Exception as e:
        out["errors"][name] = str(e)[:400]

M = ["sessions", "totalUsers", "engagedSessions", "averageSessionDuration", "screenPageViews", "bounceRate"]
byS = [{"metric": {"metricName": "sessions"}, "desc": True}]
q("daily", start_all, end, ["totalUsers", "sessions", "newUsers", "screenPageViews", "engagedSessions"], ["date"])
for tag, a, b in (("cur", s28, end), ("prev", p28s, p28e), ("w7", s7, end)):
    q(f"channel_{tag}", a, b, M, ["sessionDefaultChannelGroup"])
    q(f"source_{tag}", a, b, M, ["sessionSourceMedium"], limit=200, order=byS)
    q(f"landing_{tag}", a, b, M, ["landingPage"], limit=300, order=byS)
q("page_cur", s28, end, ["screenPageViews", "totalUsers", "userEngagementDuration", "sessions"], ["pagePath"], limit=400,
  order=[{"metric": {"metricName": "screenPageViews"}, "desc": True}])
q("device_cur", s28, end, M, ["deviceCategory"])
q("device_channel_cur", s28, end, M, ["deviceCategory", "sessionDefaultChannelGroup"])
q("newret_cur", s28, end, M, ["newVsReturning"])
q("events_cur", s28, end, ["eventCount", "totalUsers"], ["eventName"], limit=100)
q("dow_cur", s28, end, ["sessions", "totalUsers"], ["dayOfWeek"])
q("hour_cur", s28, end, ["sessions"], ["hour"])
q("landing_source_cur", s28, end, M, ["landingPage", "sessionSourceMedium"], limit=400, order=byS)
q("weekly_channel", start_all, end, ["sessions", "totalUsers"], ["isoYearIsoWeek", "sessionDefaultChannelGroup"], limit=500)
q("outbound_cur", s28, end, ["eventCount"], ["eventName", "linkDomain"], limit=200,
  filt={"filter": {"fieldName": "eventName", "stringFilter": {"value": "click", "matchType": "EXACT"}}})
q("pages_per_session_landing", s28, end, ["sessions", "screenPageViewsPerSession", "engagementRate"], ["landingPage"], limit=300, order=byS)
q("country_cur", s28, end, ["sessions"], ["country"], limit=10)

# Bing
b = ar.Bing()
for m in ("GetRankAndTrafficStats", "GetQueryStats", "GetPageStats", "GetCrawlStats"):
    try:
        rows = b.call(m)
        for r in rows: r["day"] = r["day"].isoformat()
        out["bing_" + m] = rows
    except Exception as e:
        out["errors"]["bing_" + m] = str(e)[:300]
# Search Console
g = ar.GSC()
for tag, dims in (("date", ["date"]), ("query", ["query"]), ("page", ["page"]), ("device", ["device"])):
    try:
        out["gsc_" + tag] = ar._post(g.url, {"startDate": (end - timedelta(days=90)).isoformat(), "endDate": end.isoformat(),
                                             "dimensions": dims, "rowLimit": 1000})
    except Exception as e:
        out["errors"]["gsc_" + tag] = str(e)[:300]
os.makedirs("out", exist_ok=True)
json.dump(out, open("out/deep.json", "w"), ensure_ascii=False)
print("ok", {k: len(v) for k, v in out.items() if isinstance(v, list)}, "errors:", list(out["errors"]))
