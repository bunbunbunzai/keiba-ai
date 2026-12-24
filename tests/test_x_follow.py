"""X のフォローの案内と、G1の結果の振り返り（2026-12-24）。実行: python tests/test_x_follow.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scraper"), str(ROOT / "site")]
import build as B  # noqa: E402
import social as S  # noqa: E402


def test_follow_box_and_share():
    h = B.x_follow("race")
    assert "intent/follow?screen_name=zentou_log" in h and "data-ns-to='race'" in h
    assert "フォロー" not in B.share_links("https://www.ai-keiba-log.com/", "t")   # 案内は1か所だけ（二重に出さない）


def _race(fin, top3):
    hs = [{"number": n, "name": f"馬{n}", "score": s} for n, s in ((1, 40), (2, 35), (3, 35), (4, 20))]
    return {"race_name": "有馬記念", "marks": {"◎": 1}, "horses": hs, "_race": {"horses": hs}, "_score": {"top3": top3, "honmei_finish": fin}}


def test_review_shows_rank_even_when_missed():
    t = S.review_text(_race("4", [4, 3, 2]))
    assert "1着 4 馬4　評価4番手（20点）" in t
    assert "2着 3 馬3　評価2番手" in t and "3着 2 馬2　評価2番手" in t   # 同点は同じ順位
    assert "◎1馬1は4着" in t and S.x_len(t) <= 280


def test_review_empty_without_result():
    assert S.review_text(_race("", [])) == ""


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
