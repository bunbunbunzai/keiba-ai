"""試運転：スポーツナビ（Yahoo!）競馬のページが GitHub Actions から取れるかを確かめる。

JRAのサイトが 2026-12-11 夕方から 403 を返し続けているため、代わりの取得元の候補として。
数ページだけ取り、ステータスと大きさを表示し、生HTMLを data/raw/<今日>/yahoo/ に保存する（解析器づくり用）。

使い方：python yahoo_probe.py --race 2609050411 [--race ...]
"""
from __future__ import annotations

import argparse
import re
from datetime import datetime, timedelta, timezone

from common import PoliteSession, save_raw

BASE = "https://sports.yahoo.co.jp/keiba"
JST = timezone(timedelta(hours=9))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--race", action="append", default=[], help="10桁のレースID（年・場・回・日目・R）")
    ap.add_argument("--path", action="append", default=[], help="/keiba/ より後ろのパス（例 /schedule/monthly/?year=2026&month=12）")
    a = ap.parse_args()
    today = datetime.now(JST).strftime("%Y%m%d")
    sess = PoliteSession(min_interval=5.0)
    urls = [("top", f"{BASE}/")]
    for pth in a.path:
        urls.append(("path_" + pth, BASE + pth))
    for rid in a.race:
        urls += [
            (f"denma_{rid}", f"{BASE}/race/denma/{rid}"),
            (f"denma_detail_{rid}", f"{BASE}/race/denma/{rid}?detail=1"),
            (f"odds_tfw_{rid}", f"{BASE}/race/odds/tfw/{rid}"),
            (f"result_{rid}", f"{BASE}/race/result/{rid}"),
        ]
    ok = 0
    for name, url in urls:
        try:
            r = sess.get(url)
        except Exception as e:  # noqa: BLE001
            print(f"NG {url}: {e}")
            continue
        r.encoding = r.apparent_encoding if not r.encoding or r.encoding.lower() == "iso-8859-1" else r.encoding
        html = r.text
        p = save_raw("yahoo", today, re.sub(r"[^0-9A-Za-z_]", "_", name), html)
        print(f"OK {r.status_code} {len(html):>8} {url} -> {p.name}")
        ok += 1
    print(f"取得 {ok}/{len(urls)}")
    return 0 if ok == len(urls) else 1


if __name__ == "__main__":
    raise SystemExit(main())
