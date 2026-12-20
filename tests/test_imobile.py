"""i-mobile の広告枠（2026-12-20）。PC のプラットフォームで登録したので、PC 以外では読み込まない。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site"))
import build  # noqa: E402


def test_slot_has_pr_and_loads_only_on_pc():
    h = build.imobile_slot()
    assert "<span class=\"pr\">PR</span>" in h
    assert 'hidden aria-label="広告"' in h  # 既定は隠したまま
    assert build.IMOBILE_PC in h and "matchMedia" in h
    assert build.IMOBILE_JS in h and f'id="{build.IMOBILE["el"]}"' in h
    assert "pid:85801,mid:598783,asid:1958513" in h


def test_slot_only_on_ad_pages():
    on = build.page("t", "<p>x</p>", "/column/x/")
    off = build.page("t", "<p>x</p>", "/search/", noindex=True)
    assert build.IMOBILE["el"] in on
    assert build.IMOBILE["el"] not in off


def test_privacy_mentions_imobile():
    assert "i-mobile" in build.PRIVACY and "アイモバイル" in build.PRIVACY
