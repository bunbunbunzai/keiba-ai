"""X の締めの1行（URLなしの投稿に付ける。2026-12-20）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scraper"))
import social as S  # noqa: E402

TAGS = ["#朝日杯フューチュリティステークス", "#競馬予想", "#阪神競馬", "#AI予想", "#重賞"]
PRE = ["【明日の重賞AI予想】阪神11R 朝日杯フューチュリティステークス（G1）",
       "12/20 15:40発走（前日版・当日オッズで最終更新）",
       "◎11ブラッドバローズ　〇2ブルージェイ　▲4サトノハクマイ", "自信度C",
       "3戦3勝で、すべて逃げ切り。デイリー杯2歳Sを勝ち、阪神の芝1600mでも2勝している。評価点はこのレースでいちばん高い。"]
RES = ["【結果】阪神11R 朝日杯フューチュリティステークス（G1）",
       "◎11ブラッドバローズ　〇2ブルージェイ　▲4サトノハクマイ", "結果13-18-9　不的中（投資100円）"]


def test_foot_kept_and_fits():
    for lines in (PRE, RES):
        t = S.fit_x(lines, TAGS, None, S.X_FOOT)
        assert S.X_FOOT in t
        assert S.x_len(t) <= 280
        assert lines[0] in t and "◎11" in t  # 見出しと印は残る


def test_foot_before_tags():
    t = S.fit_x(RES, TAGS, None, S.X_FOOT)
    assert t.index(S.X_FOOT) < t.index("#")


def test_no_foot_with_url_or_by_default():
    assert S.X_FOOT not in S.fit_x(RES, TAGS, "https://www.ai-keiba-log.com/")
    assert S.X_FOOT not in S.fit_x(RES, TAGS, None)


def test_foot_has_no_url():
    assert "http" not in S.X_FOOT and "20歳" in S.X_FOOT
