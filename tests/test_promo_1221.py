"""特集への案内の小窓（2026-12-21）：見ているページと同じ特集は案内しない・トップなどには出さない。
実行: python -m pytest tests/test_promo_1221.py -q
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site"))
import uiux  # noqa: E402

ITEMS = [
    {"href": "/column/arima2026-guide/", "head": "有馬記念2026の特集まとめ", "skip": ["/column/arima2026-", "/graded/arima-kinen/"]},
    {"href": "/column/hopeful2026-guide/", "head": "ホープフルSの特集まとめ", "skip": ["/column/hopeful2026-"]},
    {"href": "/column/tokyo-daishoten2026-guide/", "head": "東京大賞典の特集まとめ", "skip": ["/column/tokyo-daishoten2026-"]},
    {"href": "/weekend/", "head": "今週末の競馬まとめ", "skip": ["/weekend/"]},
]


def test_other_pages_get_arima_first():
    pick = uiux.promo_pick("/2026/12/20/hanshin/11r/", ITEMS)
    assert [x["href"] for x in pick][:1] == ["/column/arima2026-guide/"] and len(pick) == 3


def test_arima_pages_lead_elsewhere():
    for path in ("/column/arima2026-guide/", "/column/arima2026-sign/", "/graded/arima-kinen/"):
        pick = uiux.promo_pick(path, ITEMS)
        assert pick and all("arima" not in x["href"] for x in pick)
        assert pick[0]["href"] == "/column/hopeful2026-guide/"


def test_skipped_pages_and_markup():
    assert uiux.promo_box("/", ITEMS) == "" and uiux.promo_box("/privacy/", ITEMS) == ""
    h = uiux.promo_box("/results/", ITEMS)
    assert "hidden" in h and "data-ns='popup'" in h and "data-key='/column/arima2026-guide/'" in h
