"""決めた時刻に X へ文字だけの投稿を出す（特集の連投用。2026-12-20、有馬記念の週から）。

予定表 social/schedule/<名前>.json：
  {"posts": [{"id": "arima-1221-0730", "at": "2026-12-21 07:30", "text": "…", "url": "/column/…/"}, ...]}
  at は日本時間。url は省略できる（付けるとサイトの絶対URLにして本文の最後に足す）。
  X API の従量課金は URL 付きが約0.20ドル、URL 無しが約0.015ドルなので、URL は1日1件ほどに絞っている。

出した記録 social/schedule/<名前>.status.json：{"<id>": {"x_id": "...", "x_at": "..."} | {"skipped": "late"}}

動き（.github/workflows/x_schedule.yml。1回の起動が最長5時間半ほど動き続け、次の投稿の時刻まで待っては出す。終わるときに次の回を自分で起動する）
- 時刻を過ぎて、まだ出していない投稿を古い順に出す。1回に出すのは MAX_PER_RUN 件まで（まとめて連投しない）
- 予定時刻から LATE_HOURS 時間を過ぎたものは出さずに「遅すぎ」と記録する（マージが遅れた・起動が止まっていたときに古い話題を出さない）
- 鍵（X_API_KEY ほか）が無ければ何も出さない（--dry-run と同じ）

使い方: python scraper/x_schedule.py [--name arima2026] [--dry-run] [--now "2026-12-21 07:31"]
  --name を省くと social/schedule/ の予定表すべてを順に見る（予定表ごとに1回1件まで）
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "social" / "schedule"
JST = timezone(timedelta(hours=9))
BASE_URL = "https://www.ai-keiba-log.com"
MAX_PER_RUN = 1
LATE_HOURS = 3
X_KEYS = ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")


def x_len(s: str) -> int:
    """X の文字数（全角は2、URLは23）。scraper/social.py と同じ数え方。"""
    import re
    s2 = re.sub(r"https?://\S+", "x" * 23, s)
    return sum(1 if (ord(c) <= 0x10FF or 0x2000 <= ord(c) <= 0x200D or 0x2010 <= ord(c) <= 0x201F or 0x2032 <= ord(c) <= 0x2037) else 2 for c in s2)


def parse_at(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=JST)


def full_text(p: dict) -> str:
    t = p["text"].strip()
    if p.get("url"):
        t += "\n" + BASE_URL + p["url"]
    return t


def check(posts: list[dict]) -> list[str]:
    """予定表の誤りを返す（id の重複、時刻の書式、280字を超える本文）。"""
    errs, seen = [], set()
    for p in posts:
        if p["id"] in seen:
            errs.append(f"{p['id']}: id が重複")
        seen.add(p["id"])
        try:
            parse_at(p["at"])
        except ValueError:
            errs.append(f"{p['id']}: at の書式が違う（{p['at']}）")
        n = x_len(full_text(p))
        if n > 280:
            errs.append(f"{p['id']}: {n}字（280字まで）")
    return errs


def due(posts: list[dict], status: dict, now: datetime) -> tuple[list[dict], list[dict]]:
    """(出すもの, 遅すぎて飛ばすもの)。出すものは古い順に MAX_PER_RUN 件まで。"""
    send, late = [], []
    for p in sorted(posts, key=lambda p: p["at"]):
        if p["id"] in status:
            continue
        at = parse_at(p["at"])
        if at > now:
            continue
        if now - at > timedelta(hours=LATE_HOURS):
            late.append(p)
        else:
            send.append(p)
    return send[:MAX_PER_RUN], late


def post_text(text: str) -> str:
    import requests
    from requests_oauthlib import OAuth1

    auth = OAuth1(*(os.environ[k] for k in X_KEYS))
    r = requests.post("https://api.x.com/2/tweets", auth=auth, timeout=60, json={"text": text})
    if not r.ok:
        raise RuntimeError(f"x {r.status_code}: {r.text[:300]}")
    return r.json()["data"]["id"]


def run(name: str, now: datetime, dry: bool) -> dict:
    plan = json.loads((DIR / f"{name}.json").read_text(encoding="utf-8"))
    posts = plan["posts"]
    errs = check(posts)
    if errs:
        raise SystemExit("予定表の誤り:\n" + "\n".join(errs))
    sp = DIR / f"{name}.status.json"
    status = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
    send, late = due(posts, status, now)
    keys = all(os.environ.get(k, "").strip() for k in X_KEYS)
    out = {"name": name, "now": now.strftime("%Y-%m-%d %H:%M"), "posted": [], "late": [], "dry": dry or not keys}
    for p in late:
        status[p["id"]] = {"skipped": "late"}
        out["late"].append(p["id"])
    for p in send:
        text = full_text(p)
        if out["dry"]:
            print(f"[dry] {p['id']}\n{text}\n", file=sys.stderr)
            continue
        try:
            xid = post_text(text)
        except Exception as e:  # noqa: BLE001  失敗は記録せず、次の回にやり直す（遅すぎになったら飛ばす）
            out.setdefault("errors", []).append(f"{p['id']}: {e}")
            continue
        status[p["id"]] = {"x_id": xid, "x_at": datetime.now(JST).strftime("%Y-%m-%d %H:%M")}
        out["posted"].append(p["id"])
    if not out["dry"]:
        sp.write_text(json.dumps(status, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    left = sum(1 for p in posts if p["id"] not in status)
    out["left"] = left
    return out


def plan_names() -> list[str]:
    return sorted(f.stem for f in DIR.glob("*.json") if not f.name.endswith(".status.json"))


def next_wait(names: list[str], now: datetime) -> int:
    """まだ出していない投稿のうち、いちばん早いものまでの秒数（時刻を過ぎていれば0）。残りが無ければ -1。
    3時間を過ぎて飛ばすものも、次の回に「遅すぎ」と記録するために0として数える。
    .github/workflows/x_schedule.yml が、次の投稿の時刻まで待つのに使う（GitHub の定時起動が数時間遅れるため。2026-12-22〜）。"""
    best = -1
    for n in names:
        plan = json.loads((DIR / f"{n}.json").read_text(encoding="utf-8"))["posts"]
        sp = DIR / f"{n}.status.json"
        status = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
        for q in plan:
            if q["id"] in status:
                continue
            w = max(0, int((parse_at(q["at"]) - now).total_seconds()))
            best = w if best < 0 else min(best, w)
    return best


def check_print(name: str) -> None:
    posts = json.loads((DIR / f"{name}.json").read_text(encoding="utf-8"))["posts"]
    for p in sorted(posts, key=lambda p: p["at"]):
        print(f"--- {p['at']} {p['id']} ({x_len(full_text(p))}字)\n{full_text(p)}")
    errs = check(posts)
    print("\n".join(errs) or f"OK {name} {len(posts)}件")
    if errs:
        raise SystemExit(1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="", help="予定表の名前。省くと全部")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--now", default="")
    ap.add_argument("--check", action="store_true", help="予定表を確かめて、全部の本文と字数を表示するだけ")
    ap.add_argument("--next-wait", action="store_true", help="次の投稿までの秒数を表示するだけ（残りが無ければ -1）")
    a = ap.parse_args()
    names = [a.name] if a.name else plan_names()
    if a.next_wait:
        print(next_wait(names, parse_at(a.now) if a.now else datetime.now(JST)))
        return
    if a.check:
        for n in names:
            check_print(n)
        return
    now = parse_at(a.now) if a.now else datetime.now(JST)
    errors = False
    for n in names:
        out = run(n, now, a.dry_run)
        print(json.dumps(out, ensure_ascii=False))
        errors = errors or bool(out.get("errors"))
    if errors:
        raise SystemExit(1)



if __name__ == "__main__":
    main()
