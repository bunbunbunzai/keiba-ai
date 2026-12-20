"""G1ごとの専用の挿絵を選ぶこと（race_pic）。専用の絵が無いレースは今までどおりコース・季節の汎用の絵。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))

import build  # noqa: E402


def test_arima():
    assert build.race_pic("有馬記念(G1)", "中山", "芝", 2500, "15:40", "20261227") == "g-arima"


def test_japan_cup():
    assert build.race_pic("ジャパンカップ(G1)", "東京", "芝", 2400, "15:40", "20261129") == "g-japancup"


def test_tenno_sho_autumn_vs_spring():
    assert build.race_pic("天皇賞(秋)(G1)", "東京", "芝", 2000, "15:40", "20261101") == "g-tenno-autumn"
    assert build.race_pic("天皇賞（春）", "京都", "芝", 3200, "15:40", "20260503") == "g-tenno-spring"


def test_tokyo_daishoten():
    assert build.race_pic("東京大賞典(GI)", "大井", "ダ", 2000, "16:30", "20261229") == "g-tokyo-daishoten"


def test_mile_cs_nambu_is_not_mile_cs():
    assert build.race_pic("マイルチャンピオンシップ南部杯(Jpn1)", "盛岡", "ダ", 1600, "17:40", "20261012") == "g-nambu"
    assert build.race_pic("マイルチャンピオンシップ(G1)", "京都", "芝", 1600, "15:40", "20261122") == "g-milecs"


def test_ordinary_race_uses_generic_picture():
    assert build.race_pic("万葉ステークス(OP)", "京都", "芝", 3000, "15:25", "20270105") == "g-stayer"


def test_jusho_with_own_picture():
    assert build.race_pic("ステイヤーズステークス(G2)", "中山", "芝", 3600, "15:25", "20261205") == "g-stayers"
    assert build.race_pic("阪神カップ(G2)", "阪神", "芝", 1400, "15:35", "20261219") == "g-hanshin-cup"
    assert build.race_pic("京都金杯(G3)", "京都", "芝", 1600, "15:45", "20270105") == "g-kimpai"


def test_keisei_hai_autumn_handicap_is_not_keisei_hai():
    assert build.race_pic("京成杯オータムハンデキャップ(G3)", "中山", "芝", 1600, "15:45", "20260913") != "g-keisei"
    assert build.race_pic("京成杯(G3)", "中山", "芝", 2000, "15:45", "20270118") == "g-keisei"
