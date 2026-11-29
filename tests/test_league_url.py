"""月間ランキングのAPIアドレスの設定の読み方（点検 P16）：off・空・不正な値ならランキングを丸ごと出さない。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))

import versus  # noqa: E402


def test_off_disables():
    assert versus.resolve_url("off") == ""
    assert versus.resolve_url(" OFF ") == ""


def test_empty_disables():
    assert versus.resolve_url("") == ""
    assert versus.resolve_url(None) == ""


def test_relative_or_http_is_rejected():
    assert versus.resolve_url("keiba-league") == ""
    assert versus.resolve_url("http://example.com") == ""


def test_https_url_is_kept_without_trailing_slash():
    assert versus.resolve_url("https://keiba-league.example.workers.dev/") == "https://keiba-league.example.workers.dev"
