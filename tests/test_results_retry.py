"""結果の取り直し：通信エラーを取り直しの回数に数えないこと、取れないまま夜の回を成功扱いにしないこと（監査 H3）。"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import common  # noqa: E402
import results  # noqa: E402
import yahoo_jra  # noqa: E402

DATE = "20200101"   # 過去の日付（どのレースも発走済みとして扱われる）
RID = "202001012218130404"
RID2 = "202001012218130405"
PAGE_WITHOUT_RESULT = "<html><body>ページに反映されるまでしばらくお待ちください</body></html>"


class Boom:
    """楽天が落ちているときのセッション。"""

    def __init__(self):
        self.calls = 0

    def get(self, url, **kw):
        self.calls += 1
        raise ConnectionError("503 Service Unavailable")


class Ok:
    """ページは開けるが、成績はまだ出ていない（取り止めのレースもこの形）。"""

    def __init__(self):
        self.calls = 0

    def get(self, url, **kw):
        self.calls += 1
        return type("R", (), {"text": PAGE_WITHOUT_RESULT})()


@pytest.fixture
def data(monkeypatch, tmp_path):
    for m in (common, results, yahoo_jra):
        monkeypatch.setattr(m, "DATA_DIR", tmp_path)
    return tmp_path


def card(data, rid, post_time="00:01"):
    f = data / "races" / DATE / f"{rid}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"post_time": post_time}), encoding="utf-8")


def saved(data, rid, **d):
    f = data / "results" / DATE / f"{rid}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"race_id": rid, **d}), encoding="utf-8")


def load(data, rid):
    return json.loads((data / "results" / DATE / f"{rid}.json").read_text(encoding="utf-8"))


def test_network_error_does_not_use_up_a_try(data):
    out = results.fetch_one(Boom(), DATE, RID, {"tries": 3})
    assert out["tries"] == 3 and out["net_errors"] == 1 and "503" in out["error"]


def test_page_without_result_still_counts_as_a_try(data):
    out = results.fetch_one(Ok(), DATE, RID, {"tries": 3, "net_errors": 2})
    assert out["tries"] == 4 and out["net_errors"] == 2 and "error" not in out


def test_night_run_still_fetches_after_a_long_outage(data, monkeypatch):
    card(data, RID)
    prev = {}
    for _ in range(results.NIGHT_TRIES + 5):
        prev = results.fetch_one(Boom(), DATE, RID, prev)
    ok = Ok()
    monkeypatch.setattr(results, "PoliteSession", lambda **kw: ok)
    assert results.rakuten(DATE, local=True) == 1 and ok.calls == 1


def test_daytime_gives_up_a_race_whose_page_keeps_failing(data, monkeypatch):
    card(data, RID)
    saved(data, RID, tries=0, net_errors=results.NET_ERROR_TRIES, error="404")
    ok = Ok()
    monkeypatch.setattr(results, "PoliteSession", lambda **kw: ok)
    assert results.rakuten(DATE, finished_only=True, local=True, after_min=8) == 0
    assert results.next_unconfirmed(DATE) is None
    saved(data, RID, tries=0, net_errors=results.NET_ERROR_TRIES - 1, error="404")
    assert results.next_unconfirmed(DATE)[0] == RID
    assert results.rakuten(DATE, finished_only=True, local=True, after_min=8) == 1


def test_daytime_cycle_stops_after_two_errors_in_a_row(data, monkeypatch):
    for i in range(1, 6):
        card(data, f"2020010122181304{i:02d}", post_time=f"00:0{i}")
    boom = Boom()
    monkeypatch.setattr(results, "PoliteSession", lambda **kw: boom)
    results.rakuten(DATE, finished_only=True, local=True, after_min=8)
    assert boom.calls == results.ERROR_RUN == 2


def test_next_unconfirmed_moves_on_from_a_race_that_keeps_failing(data):
    card(data, RID, post_time="00:01")
    card(data, RID2, post_time="00:02")
    saved(data, RID, tries=0, net_errors=3, error="404")
    assert results.next_unconfirmed(DATE)[0] == RID2


def test_listing_outage_is_an_error_not_zero_races(data, monkeypatch):
    monkeypatch.setattr(results, "PoliteSession", lambda **kw: Boom())
    with pytest.raises(RuntimeError, match="一覧"):
        results.rakuten(DATE)


def test_incomplete_lists_races_left_with_a_fetch_error(data):
    saved(data, RID, tries=2, net_errors=4, error="503")                       # 開けないまま
    saved(data, RID2, tries=12, rows=[{"number": 1, "margin": "取止"}])        # 開けたが払戻なし（取り止め）
    saved(data, "202001012218130406", tries=1, net_errors=1, last_error="503",
          payouts={"単勝": [{"combo": "1", "yen": 150}]})                       # 前に取れた払戻がある
    assert results.incomplete(DATE, "rakuten") == [RID]
    assert results.incomplete(DATE, "jra") == []


def test_incomplete_lists_yahoo_result_pages_that_could_not_be_opened(data, monkeypatch):
    f = data / "races" / DATE / "jra_x.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"yahoo_id": "2609050411", "post_time": "00:01"}), encoding="utf-8")
    monkeypatch.setattr(yahoo_jra, "session", lambda: None)
    monkeypatch.setattr(yahoo_jra, "try_get", lambda sess, path: None)
    assert yahoo_jra.results(DATE) == 0
    assert results.incomplete(DATE, "jra") == ["2609050411"]


def test_night_phases_require_complete_results():
    wf = (ROOT / ".github" / "workflows" / "daily.yml").read_text(encoding="utf-8")
    night = [ln for ln in wf.splitlines() if ln.strip().startswith("night-")]
    assert len(night) == 2 and all("results.py" in ln and "--require-complete" in ln for ln in night)
