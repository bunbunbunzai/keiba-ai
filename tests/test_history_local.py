"""history.py（地方の過去成績）：取れなかったレースがある日を「取得済み」にしないこと（監査 M7）。"""
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import history  # noqa: E402

D = "20260105"
V = D + "22181304"


class Sess:
    """一覧は開ける。成績ページは fail に入っているレース番号だけ開けない。rows は成績ページから読めた着順の行。"""

    def __init__(self, fail=(), venues=1):
        self.fail, self.venues, self.asked = set(fail), venues, []

    def get(self, url):
        r = type("R", (), {})()
        if url.endswith(D + "0000000000"):
            r.text = f'<a href="/race_card/list/RACEID/{V}00">' * self.venues
        elif "/race_card/" in url:
            r.text = "".join(f'<a href="/race_card/list/RACEID/{V}{i:02d}">' for i in (1, 2, 3))
        else:
            rno = int(url.rstrip("/")[-2:])
            self.asked.append(rno)
            if rno in self.fail:
                raise ConnectionError("timeout")
            r.text = "<html><title>金沢競馬場</title></html>"
        return r


def run(monkeypatch, tmp_path, sess, rows=True):
    monkeypatch.setattr(history, "HIST", tmp_path)
    import results
    monkeypatch.setattr(results, "parse_rakuten_performance",
                        lambda html: [{"finish": "1", "number": 1}] if rows else [])
    monkeypatch.setattr(results, "parse_rakuten_payouts", lambda html: {})
    n = history.local_days(sess, [D], time.monotonic() + 10**6, night_only=False)
    return n, history.day_file("local", D)


def test_day_is_written_when_every_race_was_fetched(monkeypatch, tmp_path):
    n, f = run(monkeypatch, tmp_path, Sess())
    assert n == 1 and len(f.read_text(encoding="utf-8").splitlines()) == 3


def test_day_is_not_written_when_a_race_page_failed(monkeypatch, tmp_path):
    sess = Sess(fail={2})
    n, f = run(monkeypatch, tmp_path, sess)
    assert n == 0 and not f.exists()
    assert sess.asked == [1, 2]   # 書けない日の残りは取りに行かない（次の回でその日を取り直す）


def test_day_with_pages_but_no_results_is_marked_done(monkeypatch, tmp_path):
    """ページは開けたが成績が無い（全場の取り止めなど）日は、取得済みにする（毎晩取り直さない）。"""
    n, f = run(monkeypatch, tmp_path, Sess(), rows=False)
    assert n == 1 and f.exists()


def test_day_without_racing_is_still_marked_done(monkeypatch, tmp_path):
    n, f = run(monkeypatch, tmp_path, Sess(venues=0))
    assert n == 1 and f.exists() and f.read_text(encoding="utf-8") == ""
