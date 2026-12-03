"""特集まとめ（〇〇<年>-guide）の冒頭の並びの検査（2026-12-03）。

冒頭の箱が長くなり、前文がスマホで2画面めの後半（約1340px）になっていた。
- 箱には、開催日・いまの段階・いちばん見たいページへの入口と「AI予想は〇〇に公開予定」だけを残す
- カレンダー登録・X・「今週末の競馬まとめ」「今日のAI予想」は、前文のあと（hub_after）へ
- 有馬記念は、ファン投票の最新の順位への入口を箱に入れる（記事の頭書き vote: で指した記事の、いちばん上の順位表から）

実行: python -m pytest tests/test_hub_top_order.py -q
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))
sys.path.insert(0, str(ROOT / "site"))
sys.path.insert(0, str(ROOT / "tests"))

import column  # noqa: E402
import weekly  # noqa: E402
from test_hub_faq import weekly_state  # noqa: E402

VOTE_MD = """## 2026年の日程

| できごと | 日付 |
|---|---|
| 投票の開始 | 11月19日（木） |

## 第2回中間発表（12月3日）

票数はJRAの発表。

| 順位 | 馬名 | 得票数 |
|---|---|---|
| 1 | ロブチェン | 401,220票 |
| 2 | [ダノンデサイル](/horse/abc/) | 398,765票 |
| 3 | **クロワデュノール** | 371,002票 |
| 4 | レガレイラ | 300,001票 |

## 第1回中間発表（11月26日）

| 順位 | 馬名 | 得票数 |
|---|---|---|
| 1 | ダノンデサイル | 277,171票 |
| 2 | ロブチェン | 258,912票 |
| 3 | クロワデュノール | 255,590票 |

## 昨年（2025年）の上位10頭は本番でどうだったか

| 順位 | 馬名 | 得票数 | 有馬記念の結果 |
|---|---|---|---|
| 1 | レガレイラ | 612,771票 | 4着（1番人気） |
"""


# ---------- ファン投票の最新の順位 ----------
def test_vote_top_reads_the_newest_table():
    assert column.vote_top(VOTE_MD) == {"label": "第2回中間発表（12月3日）", "top": ["ロブチェン", "ダノンデサイル", "クロワデュノール"]}


def test_vote_top_final_result():
    md = VOTE_MD.replace("## 第2回中間発表（12月3日）", "## 最終結果（12月10日発表）")
    assert column.vote_top(md)["label"] == "最終結果（12月10日発表）"


def test_vote_top_none():
    assert column.vote_top("## 2026年の日程\n\n投票は11月19日から。\n") is None  # 発表がまだ
    assert column.vote_top("## 第1回中間発表（11月26日）\n\n発表を待っている。\n\n## 昨年の上位\n\n| 順位 | 馬名 |\n|---|---|\n| 1 | ア |\n| 2 | イ |\n| 3 | ウ |\n") is None  # 表が別の節
    assert column.vote_top("## 第1回中間発表（11月26日）\n\n| 順位 | 馬名 |\n|---|---|\n| 1 | ア |\n| 2 | イ |\n") is None  # 3頭読めない


# ---------- 冒頭の箱と、前文のあとの案内 ----------
ARIMA = {"arima-kinen": {2026: {"date": "20261227", "name": "有馬記念", "grade": "G1", "venue": "中山", "course": "芝 2,500 メートル", "cond": "3歳以上"}}}
VOTE = {"label": "第1回中間発表（11月26日）", "top": ["ア", "イ", "ウ"], "href": "/column/arima2026-fan-vote/"}


def state(today="20261203", **kw):
    cm = weekly_state(today=today, K=kw.pop("K", ARIMA), guides={"arima-kinen": "有馬記念"}, **kw)

    class Wrap:
        def __enter__(self):
            cm.__enter__()
            B = weekly._B  # 箱が使う、サイト側の道具（テスト用の最小限）
            B.write, B.BASE_URL, B.SITE_NAME, B.X_URL = (lambda *a: None), "https://example.test", "競馬全頭ログ", "https://x.com/zentou_log"
            B.LEAGUE_URL = ""
            B.before_post, B.horse_name, B.link_horse, B.scored = (lambda d, p: True), (lambda p, n: f"馬{n}"), (lambda n: n), (lambda p: None)
            self.saved = weekly.PRE_EVAL, weekly.FEAT, weekly.AUTO_COL
            weekly.PRE_EVAL, weekly.FEAT, weekly.AUTO_COL = {}, {}, {}
            return self

        def __exit__(self, *a):
            weekly.PRE_EVAL, weekly.FEAT, weekly.AUTO_COL = self.saved
            return cm.__exit__(*a)
    return Wrap()


def pred(d="20261227"):
    return {"race_id": "jra_20261227_中山_11", "confidence": "B", "marks": {"◎": 3, "〇": 5, "▲": 7}, "updates": [{"at": "12/24 20:30"}],
            "_race": {"post_time": "15:40", "horses": [{"number": 3, "frame": 2, "name": "馬3"}]}}


def test_hub_top_keeps_publish_note_but_not_reminders():
    with state():
        top = weekly.hub_top("arima-kinen", "2026")
    assert "に公開予定" in top and "12月27日（日）" in top
    for moved in ("Googleカレンダーに登録", "Xで公開の知らせを受け取る", "今週末の競馬まとめ", "今日のAI予想"):
        assert moved not in top, moved


def test_hub_after_has_reminders_before_prediction_only():
    with state():
        after = weekly.hub_after("arima-kinen", "2026")
    for moved in ("Googleカレンダーに登録", "iPhone・Outlookのカレンダーに登録", "Xで公開の知らせを受け取る", "今週末の競馬まとめ", "今日のAI予想"):
        assert moved in after, moved
    assert after.startswith("<div class='hubafter'>")
    with state(today="20261225", preds={"arima-kinen": [("20261227", pred(), "有馬記念", "G1")]}):
        assert weekly.hub_after("arima-kinen", "2026") == ""  # 予想を公開したら、公開を待つための案内は要らない
    with state(today="20270105", K={"arima-kinen": {2027: dict(ARIMA["arima-kinen"][2026], date="20271226")}}):
        assert weekly.hub_after("arima-kinen", "2026") == ""  # その年の日程が無い


def test_vote_button_only_before_the_prediction():
    with state():
        top = weekly.hub_top("arima-kinen", "2026", meta={"vote": VOTE})
        plain = weekly.hub_top("arima-kinen", "2026")
    assert "ファン投票の最新の順位" in top and "第1回中間発表（11月26日）：1位ア、2位イ、3位ウ" in top
    assert "href='/column/arima2026-fan-vote/'" in top and "data-ns-to='vote'" in top
    assert "ファン投票" not in plain
    with state(today="20261225", preds={"arima-kinen": [("20261227", pred(), "有馬記念", "G1")]}):
        assert "ファン投票" not in weekly.hub_top("arima-kinen", "2026", meta={"vote": VOTE})  # レースの週は予想への入口を先に


def test_vote_button_needs_three_names_and_a_link():
    with state():
        assert "ファン投票" not in weekly.hub_top("arima-kinen", "2026", meta={"vote": {"label": "x", "top": ["ア"], "href": "/column/v/"}})
        assert "ファン投票" not in weekly.hub_top("arima-kinen", "2026", meta={"vote": {"label": "x", "top": ["ア", "イ", "ウ"]}})


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
