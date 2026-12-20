"""SEO/AIO の手直し（2026-12-20）：構造化データのパンくずの自動作成・競馬場の所在地・記事の og:type。"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT / "scraper"))

import build  # noqa: E402


def _lds(html: str) -> list[dict]:
    return [json.loads(x) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]


def test_auto_breadcrumb_course():
    bc = build.auto_breadcrumb(f"東京芝2400mの傾向｜{build.SITE_NAME}", "/course/tokyo-turf-2400/")
    names = [x["name"] for x in bc["itemListElement"]]
    assert names == [build.SITE_NAME, "コース別のデータ", "東京芝2400mの傾向"]
    assert bc["itemListElement"][-1]["item"] == build.BASE_URL + "/course/tokyo-turf-2400/"


def test_auto_breadcrumb_day_and_hub():
    day = build.auto_breadcrumb(f"2026年12月20日の競馬AI予想 | {build.SITE_NAME}", "/2026/12/20/")
    assert [x["item"] for x in day["itemListElement"]][1] == build.BASE_URL + "/days/"
    hub = build.auto_breadcrumb(f"コース別 | {build.SITE_NAME}", "/course/")
    assert len(hub["itemListElement"]) == 2  # 一覧のページ自身は中間に重ねない


def test_page_adds_breadcrumb_once():
    html = build.page(f"テスト | {build.SITE_NAME}", "<h1>x</h1>", "/limits/")
    assert sum(1 for x in _lds(html) if x.get("@type") == "BreadcrumbList") == 1
    own = build.jsonld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": []})
    html = build.page(f"テスト | {build.SITE_NAME}", "<h1>x</h1>", "/limits/", head_extra=own)
    assert sum(1 for x in _lds(html) if x.get("@type") == "BreadcrumbList") == 1
    assert "BreadcrumbList" not in build.page("見つかりません", "", "/404.html", noindex=True)
    assert "BreadcrumbList" not in build.page(build.SITE_NAME, "", "/")


def test_og_type_article():
    art = build.jsonld({"@context": "https://schema.org", "@type": "Article", "headline": "x"})
    assert 'og:type" content="article"' in build.page("x", "", "/column/x/", head_extra=art)
    assert 'og:type" content="website"' in build.page("x", "", "/results/")


def test_every_venue_has_address():
    for v in build.VENUE_SLUG:
        addr = build.venue_place(v).get("address")
        assert addr and addr["addressCountry"] == "JP" and addr["addressRegion"], v
