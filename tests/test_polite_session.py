"""PoliteSession の再試行（監査 M1）：読み取りタイムアウト・502/503/504・429 は、間隔を空けて控えめに取り直す。
アクセス間隔（楽天は60秒に1ページ、JRAは3秒に1ページ）は再試行でも詰めない。"""
import sys
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scraper"))

import common  # noqa: E402


class Clock:
    """time の代わり。sleep した分だけ時計が進む。"""

    def __init__(self):
        self.t = 1000.0

    def monotonic(self):
        return self.t

    def sleep(self, sec):
        assert sec >= 0
        self.t += sec


class Resp:
    def __init__(self, code, headers=None):
        self.status_code, self.headers, self.encoding, self.text = code, headers or {}, None, "ok"

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} Error")


def session(monkeypatch, plan, min_interval=3.0, method="get"):
    """plan：1回ごとの応答（例外か状態コードか Resp）。最後の要素をくり返す。戻り値：(呼び出す関数, リクエストした時刻の一覧)。"""
    clock = Clock()
    monkeypatch.setattr(common, "time", clock)
    s = common.PoliteSession(min_interval)
    at = []

    def fake(url, **kw):
        step = plan[min(len(at), len(plan) - 1)]
        at.append(clock.t)
        if isinstance(step, Exception):
            raise step
        return step if isinstance(step, Resp) else Resp(step)

    s.s.get = s.s.post = fake
    call = (lambda: s.get("http://x")) if method == "get" else (lambda: s.post("http://x", {}))
    return call, at


def gaps(at):
    return [round(b - a, 1) for a, b in zip(at, at[1:])]


def test_read_timeout_is_retried(monkeypatch):
    call, at = session(monkeypatch, [requests.ReadTimeout("read timed out"), 200])
    assert call().status_code == 200 and len(at) == 2


@pytest.mark.parametrize("code", [429, 502, 503, 504])
def test_temporary_status_is_retried(monkeypatch, code):
    call, at = session(monkeypatch, [code, code, 200])
    assert call().status_code == 200 and len(at) == 3


def test_gives_up_after_three_attempts(monkeypatch):
    call, at = session(monkeypatch, [503])
    with pytest.raises(requests.HTTPError):
        call()
    assert len(at) == common.PoliteSession.ATTEMPTS == 3


def test_timeout_gives_up_after_three_attempts(monkeypatch):
    call, at = session(monkeypatch, [requests.ReadTimeout("read timed out")])
    with pytest.raises(requests.ReadTimeout):
        call()
    assert len(at) == 3


@pytest.mark.parametrize("code", [403, 404, 500])
def test_other_errors_are_not_retried(monkeypatch, code):
    """403 は JRA が拒否しているとき（すぐスポーツナビに切り替える）。500 はスポーツナビが「まだ無いページ」に返す。"""
    call, at = session(monkeypatch, [code])
    with pytest.raises(requests.HTTPError):
        call()
    assert len(at) == 1


def test_retry_waits_get_longer_and_never_shorter_than_the_interval(monkeypatch):
    call, at = session(monkeypatch, [503], min_interval=60.0)
    with pytest.raises(requests.HTTPError):
        call()
    assert gaps(at) == [60.0, 120.0]


def test_retry_waits_at_a_short_interval(monkeypatch):
    call, at = session(monkeypatch, [requests.ConnectionError("reset")], min_interval=3.0)
    with pytest.raises(requests.ConnectionError):
        call()
    assert gaps(at) == [10.0, 20.0]


def test_retry_after_header_is_respected_up_to_a_cap(monkeypatch):
    call, at = session(monkeypatch, [Resp(429, {"Retry-After": "90"}), Resp(503, {"Retry-After": "99999"}), 200])
    call()
    assert gaps(at) == [90.0, common.PoliteSession.RETRY_AFTER_MAX]


def test_post_is_retried_the_same_way(monkeypatch):
    call, at = session(monkeypatch, [requests.ReadTimeout("read timed out"), 503, 200], method="post")
    assert call().status_code == 200 and gaps(at) == [10.0, 20.0]


def test_normal_requests_keep_the_interval(monkeypatch):
    call, at = session(monkeypatch, [200], min_interval=60.0)
    call()
    call()
    assert gaps(at) == [60.0]
