"""競馬場へ観に行く人向けのPR（日本旅行・アクセストレード。2026-12-13）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site"))
import build  # noqa: E402
import column  # noqa: E402


def test_travel_box_has_pr_mark_and_untouched_code():
    h = build.aff_travel("中山")
    assert "<span class='pr'>PR</span>" in h and "中山競馬場へ" in h
    # アクセストレードのリンクコードは改変禁止：管理画面のコードがそのまま入っていること
    assert build.AFF_NTA_YADO in h and build.AFF_NTA_JR in h
    assert "data-aff='nta-yado'" in h and "data-aff='nta-jr'" in h
    assert build.AFF_TOKUP in h and "data-aff='tokup'" in h  # 特P（A8）


def test_travel_only_on_g1_hubs():
    g1 = {"slug": "arima2026-guide", "description": "第71回有馬記念（G1・中山芝2500m）", "lead": "中山競馬場の芝2500mで行われる。", "body": ""}
    assert "中山競馬場へ" in column._travel_for(g1)
    assert column._travel_for(dict(g1, slug="arima2026-data")) == ""
    assert column._travel_for(dict(g1, description="（G3・中山芝2000m）")) == ""
    assert column._travel_for(dict(g1, description="（GIII）")) == ""
    assert column._travel_for(dict(g1, body="{{aff_travel}}")) == ""
    assert column._travel_for(dict(g1, lead="")) == ""
    assert "大井競馬場へ" in column._travel_for({"slug": "tokyo-daishoten2026-guide", "race_grade": "G1", "race_venue": "大井", "body": ""})
