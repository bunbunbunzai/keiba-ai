"""共通処理：礼儀正しいHTTP取得と、生HTMLの保存。"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import requests

USER_AGENT = (
    "keiba-ai-research/0.1 (+https://github.com/bunbunbunzai/keiba-ai; "
    "personal non-commercial research; contact via GitHub issues)"
)
DATA_DIR = Path(os.environ.get("KEIBA_DATA_DIR", Path(__file__).resolve().parent.parent / "data"))


class PoliteSession:
    """ホストごとに最小間隔を守ってアクセスするセッション。"""

    def __init__(self, min_interval: float, encoding: str | None = None):
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "ja"})
        self.min_interval = min_interval
        self.encoding = encoding
        self._last = 0.0

    def _wait(self):
        dt = time.monotonic() - self._last
        if dt < self.min_interval:
            time.sleep(self.min_interval - dt)
        self._last = time.monotonic()

    # 一時的な失敗（接続切れ・読み取りタイムアウト・502/503/504・429）は、間隔を空けて取り直す（監査 M1）。
    # 回数は控えめに（最初の1回を含めて3回まで）、待ち時間は1回ごとに長くする。待ちは min_interval より短くしないので、
    # 取り直しでもアクセス間隔（楽天は60秒に1ページ、JRAは3秒に1ページ）は詰まらない。
    # 403・404 は取り直さない（JRAが拒否しているときは、すぐスポーツナビに切り替える）。500 も取り直さない
    # （スポーツナビは、まだ無いページに 500 を返す。yahoo_jra.try_get）。
    ATTEMPTS = 3
    RETRY_STATUS = {429, 502, 503, 504}
    RETRY_AFTER_MAX = 300.0  # 相手が Retry-After で指定した秒数は、ここまで待つ

    def _backoff(self, attempt: int, r: requests.Response | None = None) -> None:
        wait = max(10.0, self.min_interval) * (attempt + 1)
        if r is not None:
            try:
                wait = max(wait, min(float(r.headers.get("Retry-After") or 0), self.RETRY_AFTER_MAX))
            except (TypeError, ValueError):  # 日時の形の Retry-After は使わない
                pass
        time.sleep(wait)

    def _request(self, send, url: str, **kw) -> requests.Response:
        for attempt in range(self.ATTEMPTS):
            last = attempt == self.ATTEMPTS - 1
            self._wait()
            try:
                r = send(url, timeout=30, **kw)
            except (requests.ConnectionError, requests.Timeout):
                if last:
                    raise
                self._backoff(attempt)
                continue
            if r.status_code in self.RETRY_STATUS and not last:
                self._backoff(attempt, r)
                continue
            break
        if self.encoding:
            r.encoding = self.encoding
        r.raise_for_status()
        return r

    def get(self, url: str, **kw) -> requests.Response:
        return self._request(self.s.get, url, **kw)

    def post(self, url: str, data: dict, **kw) -> requests.Response:
        # JRAの POST はページをたどるだけの読み取りなので、送り直してよい
        return self._request(self.s.post, url, data=data, **kw)


def save_raw(kind: str, date: str, name: str, html: str) -> Path:
    """data/raw/<date>/<kind>/<name>.html に保存（解析器づくりと検証用）。"""
    p = DATA_DIR / "raw" / date / kind / f"{name}.html"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(html, encoding="utf-8")
    return p


def save_json(rel: str, obj) -> Path:
    p = DATA_DIR / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def short_hash(s: str) -> str:
    return hashlib.sha1(s.encode()).hexdigest()[:8]
