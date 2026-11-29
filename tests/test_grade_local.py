"""地方重賞の格の判定（点検 T1）：〔Ｈ１〕のような括弧と、格付けの記号が無い既知の重賞。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "site"))

import extra  # noqa: E402


def test_hokkaido_h1_in_tortoise_brackets():
    assert extra.grade_of({}, "北海道２歳スプリント〔Ｈ１〕（サンダース ２歳 オープン") == "H1"


def test_doei_sprint():
    assert extra.grade_of({}, "道営スプリント〔Ｈ１〕（ソウルラッシュ賞 一般 オープン") == "H1"


def test_kuroshio_mile_without_marker():
    assert extra.grade_of({}, "黒潮マイルチャンピオンシップ ３歳以上") == "重賞"


def test_existing_jpn_still_works():
    assert extra.grade_of({}, "ＪＢＣスプリント（Ｊｐｎ１） （中央・地方全国交流）") == "Jpn1"


def test_ordinary_sprint_is_not_graded():
    assert extra.grade_of({}, "クロッサンドラスプリント Ｂ２Ｂ３ 選抜馬") is None
