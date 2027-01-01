"""終わったレースの特集・データ記事の先頭に出す短い結果（weekly.done_box・column.done_race）の検査（2027-01-01）。

実行: python -m pytest tests/test_done_box.py -q
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
sys.path.insert(0, str(ROOT / "site"))

import column  # noqa: E402
import weekly  # noqa: E402

RES = {"date": "20261227", "name": "有馬記念", "rows": []}


def _col(**kw):
    return {"slug": "arima2026-hinba", "title": "題名", "body": "", "series": "arima2026", "year": "2026", **kw}


def test_done_race_only_for_the_same_race(monkeypatch):
    monkeypatch.setattr(weekly, "_result_of", lambda slug, year: RES if (slug, year) == ("arima-kinen", "2026") else None)
    assert column.done_race(_col()) is RES
    assert column.done_race(_col(slug="arima2026-guide")) is None  # 特集まとめは自分の結果の箱がある
    assert column.done_race(_col(series="feb2027")) is None  # これからのレース
    assert column.done_race(_col(series="")) is None
    g = {"series": "gdata", "race": "arima-kinen", "kind": "jinx", "slug": "arima-kinen-jinx"}
    assert column.done_race(_col(**g, race_date="20261227")) is RES
    assert column.done_race(_col(**g, race_date="20261226")) is None  # 記事のレースの日と結果の日が違う


def test_jinx_title_after_race():
    t = "【2026】有馬記念のジンクス9選｜馬番9番が7回…今年も続くか"
    assert column.done_title(_col(title=t)) == "【2026】有馬記念のジンクス9選｜馬番9番が7回"
    assert column.done_title(_col(title=t, body="## 2026年の答え合わせ\n")).endswith("7回｜2026年の答え合わせ")


def test_no_box_without_result():
    assert weekly.done_box("arima-kinen", None, "feature") == ""
