"""アクセス週報（scripts/access_report.py）：参照元の分け方・日付・目標の計算と、API を偽物にした週報・確認の回。"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import access_report as ar  # noqa: E402


def test_classify():
    assert ar.classify("google / organic") == "Google"
    assert ar.classify("gemini.google.com / referral") == "AI"
    assert ar.classify("copilot.microsoft.com / referral") == "AI"
    assert ar.classify("chatgpt.com / referral") == "AI"
    assert ar.classify("perplexity / (not set)") == "AI"
    assert ar.classify("bing / organic") == "Bing"
    assert ar.classify("yahoo / organic") == "Yahoo"
    assert ar.classify("search.yahoo.co.jp / referral") == "Yahoo"
    assert ar.classify("(direct) / (none)") == "直接"
    assert ar.classify("t.co / referral") == "その他"


def test_last_week_is_mon_to_sun():
    assert ar.last_week(date(2026, 12, 14)) == (date(2026, 12, 7), date(2026, 12, 13))
    assert ar.last_week(date(2026, 12, 16)) == (date(2026, 12, 7), date(2026, 12, 13))


def test_goal_math():
    g = ar.goal_math(4000, date(2026, 12, 14))
    assert g["remaining"] == 6000
    assert g["days_left"] == (date(2027, 3, 31) - date(2026, 12, 14)).days + 1
    assert g["per_day"] == -(-6000 // g["days_left"])
    assert ar.goal_math(12000, date(2026, 12, 14))["remaining"] == 0


def test_pick_change_ignores_small_numbers():
    assert ar.pick_change([{"label": "a", "cur": 4, "prev": 1}]) is None
    c = ar.pick_change([{"label": "a", "cur": 30, "prev": 20}, {"label": "b", "cur": 5, "prev": 40}])
    assert c["label"] == "b"


def test_bing_date():
    assert ar.bing_date("/Date(1765526400000)/") == date(2025, 12, 12)
    assert ar.bing_date("/Date(1765555200000-0800)/") == date(2025, 12, 12)
    assert ar.bing_date("/Date(1765522800000)/") == date(2025, 12, 12)  # 太平洋時間の0時（UTCの7時）


def test_entry_paths():
    assert ar.is_entry("/column/capella-stakes-kako-kekka/")
    assert ar.is_entry("/column/year2025-g1-kekka/")
    assert not ar.is_entry("/column/japan-cup-jinx/")
    assert ar.is_entry_before("/column/year2026-g1-kekka/")
    assert not ar.is_entry_before("/column/year2025-g1-kekka/")


# ---- API を偽物にして、週報が最後まで作れるか

class FakeGA4:
    def __init__(self, *a):
        pass

    def total(self, start, end, metric="totalUsers", filt=None):
        return (end - start).days * 10 + 10

    def report(self, start, end, metrics, dims=None, filt=None, limit=10000):
        if dims == ["sessionSourceMedium"]:
            k = 2 if start >= date(2026, 12, 7) else 1
            return [{"sessionSourceMedium": "google / organic", "sessions": 50 * k},
                    {"sessionSourceMedium": "bing / organic", "sessions": 10},
                    {"sessionSourceMedium": "chatgpt.com / referral", "sessions": 3 * k},
                    {"sessionSourceMedium": "(direct) / (none)", "sessions": 20}]
        if dims == ["landingPage"]:
            return [{"landingPage": "/column/capella-stakes-kako-kekka/", "sessions": 4},
                    {"landingPage": "/venue/oi/", "sessions": 7}, {"landingPage": "/", "sessions": 30}]
        if dims == ["landingPage", "sessionSourceMedium"]:
            return [{"landingPage": "/a/", "sessionSourceMedium": "chatgpt.com / ai-assistant", "sessions": 5},
                    {"landingPage": "/a/", "sessionSourceMedium": "openai / organic", "sessions": 2},
                    {"landingPage": "/b/", "sessionSourceMedium": "bing / organic", "sessions": 9}]
        if dims == ["deviceCategory"]:
            return [{"deviceCategory": "mobile", "sessions": 30, "totalUsers": 20}, {"deviceCategory": "desktop", "sessions": 11, "totalUsers": 9}]
        if dims == ["eventName"]:
            return [{"eventName": "page_view", "eventCount": 90, "totalUsers": 29}, {"eventName": "affiliate_click", "eventCount": 5, "totalUsers": 4}]
        if dims == ["pagePath"]:
            return [{"pagePath": "/keisan/kitaichi/", "screenPageViews": 9, "totalUsers": 5},
                    {"pagePath": "/column/year2025-g1-kekka/", "screenPageViews": 3, "totalUsers": 3}]
        if dims and dims[0].startswith("customEvent:"):
            return [{dims[0]: "yearlist", "eventCount": 2}, {dims[0]: "resbox", "eventCount": 1}]
        return [{"eventCount": 12, "totalUsers": 4}]

    def custom_dim(self, *names):
        return "customEvent:from"


class FakeGSC:
    def __init__(self, *a):
        pass

    def daily(self, start, end):
        out, d = {}, start
        while d <= end - timedelta(days=2):
            imp = 1000 if d <= date(2026, 11, 14) else 400
            out[d] = {"date": d.isoformat(), "impressions": imp, "clicks": imp // 50}
            d += timedelta(days=1)
        return out

    def query(self, start, end, dims, limit=25000):
        return [{"query": "カペラステークス 過去", "clicks": 5, "impressions": 80}]


class FakeBing:
    def __init__(self, *a):
        pass

    def daily(self):
        return {date(2026, 12, 13) - timedelta(days=i): {"impressions": 100, "clicks": 3} for i in range(20)}

    def weekly(self, method, key, n):
        return ([{"Query": "https://www.ai-keiba-log.com/venue/oi/", "impressions": 40, "clicks": 2},
                 {"Query": "大井競馬 予想", "impressions": 30, "clicks": 1}], [date(2026, 12, 6)])


def fake(monkeypatch, ga=FakeGA4):
    monkeypatch.setattr(ar, "GA4", ga)
    monkeypatch.setattr(ar, "GSC", FakeGSC)
    monkeypatch.setattr(ar, "Bing", FakeBing)


def test_weekly_with_fakes(monkeypatch, tmp_path):
    fake(monkeypatch)
    d = ar.weekly(date(2026, 12, 14))
    assert d["week"] == {"start": "2026-12-07", "end": "2026-12-13"}
    assert d["ga4"]["groups_week"]["Google"] == 100 and d["ga4"]["groups_week"]["AI"] == 6
    assert d["gsc"]["before_drop_avg"] == 1000 and d["gsc"]["last7_avg"] == 400
    assert 4 <= len(d["report"]) <= 6
    assert "まだ戻っていません" in d["report"][3]
    assert "Google50回増" not in "".join(d["report"])
    assert "Google100回（+50）" in d["report"][2]
    md = ar.render_weekly_md(d)
    assert "カペラステークス 過去" in md
    x = d["detail"]
    assert x["landing"][0] == {"page": "/", "sessions": 30, "prev": 30}
    assert x["device"]["mobile"]["sessions"] == 30
    assert x["events"]["affiliate_click"]["count"] == 5 and x["events"]["promo_show"]["count"] == 0
    assert x["next_step_from"] == {"yearlist": 2, "resbox": 1}
    assert x["landing_ai"] == {"/a/": 7} and "| /a/ | 7 |" in md
    assert "## 入口のページ" in md and "| 広告（アフィリエイト） | 5 | 4 |" in md


def test_weekly_keeps_the_rest_when_a_detail_fails(monkeypatch):
    class NoDim(FakeGA4):
        def custom_dim(self, *names):
            raise ar.SourceError("カスタム ディメンションが見つからない")
    fake(monkeypatch, NoDim)
    d = ar.weekly(date(2026, 12, 14))
    assert d["detail"]["next_step_from"] is None and d["detail"]["device"] and d["ga4"]["users_week"] is not None
    assert "## 端末ごとのセッション数" in ar.render_weekly_md(d)


def test_weekly_when_ga4_fails(monkeypatch):
    class Broken(FakeGA4):
        def total(self, *a, **k):
            raise ar.SourceError("鍵が未設定（GA_SA_KEY）")
    fake(monkeypatch, Broken)
    d = ar.weekly(date(2026, 12, 14))
    assert "読めなかった" in d["report"][0]
    assert d["ga4"]["users_week"] is None and d["goal"] is None


def test_checks_with_fakes(monkeypatch):
    fake(monkeypatch)
    o = ar.check("1214", date(2026, 12, 14))
    assert o["landing_sessions"]["/venue/"]["after"] == 7
    assert o["keisan"]["keisan_use"] == {"count": 12, "users": 4}
    o = ar.check("1222", date(2026, 12, 22))
    assert o["next_step"] == {"yearlist": 2, "gdata": 0, "gdata-mid": 0, "resbox": 1}
    assert [r["race"] for r in o["race_weeks"]] == ["中日新聞杯", "カペラS", "ターコイズS"]
    o = ar.check("0112", date(2027, 1, 12))
    # 偽物では、どのレースの週もカペラSの「過去の結果」しか無い（4回）。新しい方から6レースの平均は0回 → やめる基準
    assert o["decision"]["verdict"] == "やめる基準に当たる"


def test_no_keys_does_nothing(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("GA_SA_KEY", raising=False)
    monkeypatch.delenv("BING_API_KEY", raising=False)
    assert ar.main(["weekly", "--out", str(tmp_path)]) == 0
    assert not any(tmp_path.iterdir())
