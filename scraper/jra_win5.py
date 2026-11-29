"""JRA「WIN5対象レース」のページを読み、開催日ごとの対象5レースと発売の締め切り時刻を data/win5.json に保存する。

  https://www.jra.go.jp/kouza/win5/info/racelist.html
  （先の開催日の分まで1ページに載っている。土曜・祝日の開催も対象。robots.txt は 2026-11-29 に確かめた：読んでよい）

- 読むのは1ページだけ（毎日1回。entries.yml）。JRAへのアクセスの間隔はほかの取得と同じ
- 読めなかった・表の形が変わって1日も読めなかったときは、前のデータをそのまま残す
- 5レースそろわない行・締め切り時刻が読めない行は捨てる（間違った対象レースを載せない）
- 中身が変わったときだけ書き直す

保存の形：{"source": URL, "updated": "YYYY-MM-DD HH:MM", "days": {"20261206": {"close": "14:40", "legs": [{"venue": "中山", "race_no": 10}, …5つ]}}}
使うところ：scraper/digest.py（予想の一覧の【WIN5:n】）、site/build.py（/win5/・レースページの札・競馬場ページ）

使い方: python scraper/jra_win5.py
テスト: tests/test_win5.py
"""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone

from bs4 import BeautifulSoup

from common import DATA_DIR, PoliteSession

URL = "https://www.jra.go.jp/kouza/win5/info/racelist.html"
OUT = DATA_DIR / "win5.json"
JST = timezone(timedelta(hours=9))
VENUES = "札幌|函館|福島|新潟|東京|中山|中京|京都|阪神|小倉"
_DAY = re.compile(r"(\d{1,2})月(\d{1,2})日")
_CLOSE = re.compile(r"(\d{1,2})時(\d{1,2})分")
_LEG = re.compile(rf"({VENUES})\s*(\d{{1,2}})R")
_UNTIL = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日[^。\n]{0,12}までのWIN5対象レース")


def _text(node) -> str:
    return unicodedata.normalize("NFKC", node.get_text(" ", strip=True))


def _nearest_year(m: int, d: int, today: str) -> int:
    """年が書かれていない「M月D日」を、今日にいちばん近い年に当てはめる（見出しから年を取れなかったとき）。"""
    t = datetime.strptime(today, "%Y%m%d")
    best = None
    for y in (t.year - 1, t.year, t.year + 1):
        try:
            gap = abs((datetime(y, m, d) - t).days)
        except ValueError:
            continue
        if best is None or gap < best[0]:
            best = (gap, y)
    return best[1] if best else t.year


def parse(html: str, today: str) -> dict[str, dict]:
    """ページのHTML → {開催日(YYYYMMDD): {"close": "HH:MM", "legs": [{"venue", "race_no"}×5]}}。読めなければ空。
    表の行には年が無いので、見出し「YYYY年M月D日（曜）までのWIN5対象レース」の日付から決める（見出しより後ろの月日は前の年）。"""
    soup = BeautifulSoup(html, "html.parser")
    until = _UNTIL.search(unicodedata.normalize("NFKC", soup.get_text(" ")))
    end = tuple(int(x) for x in until.groups()) if until else None
    out: dict[str, dict] = {}
    for tr in soup.find_all("tr"):
        tds = tr.find_all("td")
        if len(tds) < 3:
            continue
        day, close = _DAY.search(_text(tds[0])), _CLOSE.search(_text(tds[1]))
        legs = [m for td in tds[2:] for m in _LEG.findall(_text(td))]
        if not day or not close or len(legs) != 5:
            continue
        mo, dd = int(day.group(1)), int(day.group(2))
        year = (end[0] if (mo, dd) <= (end[1], end[2]) else end[0] - 1) if end else _nearest_year(mo, dd, today)
        try:
            key = datetime(year, mo, dd).strftime("%Y%m%d")
        except ValueError:
            continue
        hh, mm = int(close.group(1)), int(close.group(2))
        if not (0 <= hh <= 23 and 0 <= mm <= 59):
            continue
        out[key] = {"close": f"{hh:02d}:{mm:02d}", "legs": [{"venue": v, "race_no": int(n)} for v, n in legs]}
    return out


def merge(old: dict, new: dict) -> dict:
    """前に読んだ分（ページから消えた過去の開催日）を残し、今回読んだ分で上書きする。"""
    return dict(sorted({**(old or {}), **(new or {})}.items()))


def run() -> int:
    now = datetime.now(JST)
    try:
        prev = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        prev = {}
    try:
        html = PoliteSession(min_interval=5.0, encoding="shift_jis").get(URL).text
    except Exception as e:  # noqa: BLE001
        print("win5: ページを読めなかった（前のデータのまま）", repr(e), flush=True)
        return 0
    got = parse(html, now.strftime("%Y%m%d"))
    if not got:
        print("win5: 表を読み取れなかった（前のデータのまま）。ページの作りが変わった可能性がある", flush=True)
        return 0
    days = merge(prev.get("days") or {}, got)
    if days == (prev.get("days") or {}):
        print(f"win5: 変わりなし（{len(days)}日分）", flush=True)
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"source": URL, "updated": now.strftime("%Y-%m-%d %H:%M"), "days": days}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"win5: 保存（今回読んだ {len(got)}日分・合わせて {len(days)}日分）", flush=True)
    return len(got)


if __name__ == "__main__":
    run()
