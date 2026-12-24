"""X（@zentou_log）の自分の投稿の表示回数などを読み、形（画像・リンクのカード・文字だけ）ごとに比べる。

毎週月曜のアクセス週報（.github/workflows/access.yml）から呼ばれ、data/access/x/<先週の月曜>.json に残して、1〜2行の要約を表示する。
読むだけで、X には何も書かない。料金は自分の投稿の読み取りが1件約0.001ドル（1回100件まで＝約0.1ドル）。
鍵（X_API_KEY ほか）が無ければ何もしない。

使い方: python scripts/x_metrics.py [--out data/access/x]
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
JST = timezone(timedelta(hours=9))
KEYS = ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")
API = "https://api.x.com/2"
NAMES = {"image": "画像", "link": "本文にURL", "text": "文字だけ"}


def last_week(now: datetime) -> tuple[datetime, datetime]:
    """先週の月曜0:00と、今週の月曜0:00（日本時間）。"""
    mon = (now.astimezone(JST) - timedelta(days=now.astimezone(JST).weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    return mon - timedelta(days=7), mon


def shape(t: dict) -> str:
    if (t.get("attachments") or {}).get("media_keys"):
        return "image"
    return "link" if (t.get("entities") or {}).get("urls") else "text"


def summarize(tweets: list[dict]) -> dict:
    """返信（スレッドの続き・URLの返信）を除いて、形ごとの件数・表示回数の真ん中の値・いいねなどの合計。"""
    rows = []
    for t in tweets:
        if any(r.get("type") == "replied_to" for r in t.get("referenced_tweets") or []):
            continue
        m = t.get("public_metrics") or {}
        rows.append({"id": t["id"], "at": t.get("created_at"), "shape": shape(t), "views": m.get("impression_count", 0),
                     "likes": m.get("like_count", 0), "reposts": m.get("retweet_count", 0), "replies": m.get("reply_count", 0),
                     "text": (t.get("text") or "")[:40]})
    by = {}
    for k in NAMES:
        v = [r for r in rows if r["shape"] == k]
        if v:
            by[k] = {"n": len(v), "views_median": median(r["views"] for r in v), "views_max": max(r["views"] for r in v),
                     "likes": sum(r["likes"] for r in v), "reposts": sum(r["reposts"] for r in v), "replies": sum(r["replies"] for r in v)}
    return {"posts": sorted(rows, key=lambda r: -r["views"]), "by_shape": by}


def line(s: dict, followers) -> str:
    parts = [f"{NAMES[k]} {v['n']}件・表示の中央値{v['views_median']:g}回（最高{v['views_max']}回）" for k, v in s["by_shape"].items()]
    return f"X：フォロワー{followers}人。先週の投稿は" + ("、".join(parts) if parts else "なし")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "data" / "access" / "x"))
    a = ap.parse_args()
    if not all(os.environ.get(k, "").strip() for k in KEYS):
        return
    import requests
    from requests_oauthlib import OAuth1

    auth = OAuth1(*(os.environ[k] for k in KEYS))
    now = datetime.now(JST)
    start, end = last_week(now)
    r = requests.get(f"{API}/users/me", auth=auth, timeout=30, params={"user.fields": "public_metrics"})
    r.raise_for_status()
    me = r.json()["data"]
    iso = "%Y-%m-%dT%H:%M:%SZ"
    r = requests.get(f"{API}/users/{me['id']}/tweets", auth=auth, timeout=30,
                     params={"max_results": 100, "start_time": start.astimezone(timezone.utc).strftime(iso), "end_time": end.astimezone(timezone.utc).strftime(iso),
                             "tweet.fields": "created_at,public_metrics,attachments,entities,referenced_tweets"})
    r.raise_for_status()
    s = summarize(r.json().get("data") or [])
    followers = (me.get("public_metrics") or {}).get("followers_count")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{start:%Y-%m-%d}.json").write_text(json.dumps({"week": f"{start:%Y-%m-%d}", "followers": followers, **s}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(line(s, followers))


if __name__ == "__main__":
    main()
