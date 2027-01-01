"""決めた時刻に X へ文字だけの投稿を出す（特集の連投用。2026-12-20、有馬記念の週から）。

予定表 social/schedule/<名前>.json：
  {"posts": [{"id": "arima-1221-0730", "at": "2026-12-21 07:30", "text": "…", "url": "/column/…/"}, ...]}
  at は日本時間。url は省略できる（付けるとサイトの絶対URLにして本文の最後に足す）。
  "card": "<名前>" を付けると、予定表の "cards" にある数字の表を画像にして付ける（site/social_img.py の table_jpeg。上の帯の絵は表の "art"、無ければ予定表の "art"）。
  表に "hook"（見出し）・"big"（大きな数字）があれば、発見を1つ大きく見せる形（poster_jpeg）で描く。
  このとき url は本文に入れず、自分への返信に付ける（2026-12-24から。12月の投稿の表示回数は、画像付きの真ん中の値が48回、
  本文にURLを入れてリンクのカードになったものは9回だった）。画像を作れない・送れないときは、これまでどおり本文に url を足して出す。

  "regist": {"race": "日経新春杯", "age": [7, 99], "text": "…{n}頭…{names}…"} を付けると、そのレースの特別登録馬
  （data/nominations/regist_<日付>_*.json。レースの7日前から毎日入る）のうち年齢が合う馬を入れた text を本文にする。
  登録がまだ無い・合う馬がいない・長すぎるときは、ふつうの text を出す（2027-01-01、反応の多い投稿は今年の馬の名前を出していたため）。

  "workflow": "social.yml" と書いた行は、投稿ではなく、その時刻に GitHub の workflow を起動する（G1当日の発走前の予想を、
  遅れがちな定時起動に頼らずに出すため。2026-12-24）。

出した記録 social/schedule/<名前>.status.json：
  {"<id>": {"x_id": "...", "x_at": "...", "image": 付いたか, "reply_id": "..."} | {"skipped": "late"}}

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
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "social" / "schedule"
NOMI = ROOT / "data" / "nominations"
JST = timezone(timedelta(hours=9))
BASE_URL = "https://www.ai-keiba-log.com"
MAX_PER_RUN = 1
LATE_HOURS = 3
REPLY_LEAD = "くわしいデータはこちら"
X_KEYS = ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")


def x_len(s: str) -> int:
    """X の文字数（全角は2、URLは23）。scraper/social.py と同じ数え方。"""
    s2 = re.sub(r"https?://\S+", "x" * 23, s)
    return sum(1 if (ord(c) <= 0x10FF or 0x2000 <= ord(c) <= 0x200D or 0x2010 <= ord(c) <= 0x201F or 0x2032 <= ord(c) <= 0x2037) else 2 for c in s2)


def parse_at(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=JST)


def full_text(p: dict) -> str:
    if p.get("workflow"):
        return f"（{p['workflow']} を起動）"
    t = p["text"].strip()
    if p.get("url"):
        t += "\n" + BASE_URL + p["url"]
    return t


def with_names(p: dict, today: str) -> dict:
    """regist の条件に合う今年の登録馬の名前を入れた投稿を返す。入れられなければ p のまま。"""
    g = p.get("regist")
    if not g:
        return p
    for f in sorted(NOMI.glob("regist_*.json")):
        if f.stem.split("_")[1] < today:
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("race") != g["race"]:
            continue
        lo, hi = g["age"]
        names = [h["name"] for h in d["horses"] if (m := re.search(r"\d+", h.get("sex_age") or "")) and lo <= int(m.group()) <= hi]
        if not names:
            return p
        for k in range(len(names), 0, -1):  # 長いときは名前を減らして「など」を付ける
            q = {**p, "text": g["text"].format(n=len(names), names="、".join(names[:k]) + ("など" if k < len(names) else ""))}
            if x_len(full_text(q)) <= 280:
                return q
    return p


def reply_text(p: dict) -> str:
    """画像付きの投稿の、自分への返信（url が無ければ空）。"""
    return f"{REPLY_LEAD}\n{BASE_URL}{p['url']}" if p.get("url") else ""


def check(posts: list[dict], cards: dict | None = None) -> list[str]:
    """予定表の誤りを返す（id の重複、時刻の書式、280字を超える本文、無い画像）。
    画像を作れないときは本文に url を足すので、画像付きの投稿も url 込みで280字に収める。"""
    errs, seen = [], set()
    for p in posts:
        if p["id"] in seen:
            errs.append(f"{p['id']}: id が重複")
        seen.add(p["id"])
        try:
            parse_at(p["at"])
        except ValueError:
            errs.append(f"{p['id']}: at の書式が違う（{p['at']}）")
        if p.get("workflow"):
            continue
        n = x_len(full_text(p))
        if n > 280:
            errs.append(f"{p['id']}: {n}字（280字まで）")
        if (g := p.get("regist")) and not (g.get("race") and len(g.get("age") or []) == 2 and "{names}" in g.get("text", "")):
            errs.append(f"{p['id']}: regist の書き方が違う")
        if p.get("card") and p["card"] not in (cards or {}):
            errs.append(f"{p['id']}: 画像 {p['card']} が cards に無い")
    for k, c in (cards or {}).items():
        if any(len(r) != len(c["cols"]) for r in c["rows"]) or any(i >= len(c["rows"]) for i in c.get("hot") or []):
            errs.append(f"cards {k}: 列の数か hot が合わない")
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


def _auth():
    from requests_oauthlib import OAuth1
    return OAuth1(*(os.environ[k] for k in X_KEYS))


def card_jpeg(card: dict, art: str) -> bytes:
    sys.path.insert(0, str(ROOT / "site"))
    import social_img
    draw = social_img.poster_jpeg if card.get("hook") else social_img.table_jpeg
    return draw(card, card.get("art") or art)


def upload_image(jpeg: bytes) -> str:
    import requests
    r = requests.post("https://api.x.com/2/media/upload", auth=_auth(), timeout=60,
                      files={"media": ("card.jpg", jpeg, "image/jpeg")}, data={"media_category": "tweet_image"})
    if not r.ok:
        raise RuntimeError(f"media {r.status_code}: {r.text[:200]}")
    return (r.json().get("data") or {}).get("id") or r.json()["media_id_string"]


def post_text(text: str, media_id: str = "", reply_to: str = "") -> str:
    import requests

    body: dict = {"text": text}
    if media_id:
        body["media"] = {"media_ids": [media_id]}
    if reply_to:
        body["reply"] = {"in_reply_to_tweet_id": reply_to}
    r = requests.post("https://api.x.com/2/tweets", auth=_auth(), timeout=60, json=body)
    if not r.ok:
        raise RuntimeError(f"x {r.status_code}: {r.text[:300]}")
    return r.json()["data"]["id"]


def start_workflow(name: str) -> None:
    import requests
    repo, tok = os.environ["GITHUB_REPOSITORY"], os.environ["GH_TOKEN"]
    r = requests.post(f"https://api.github.com/repos/{repo}/actions/workflows/{name}/dispatches", timeout=30,
                      headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}, json={"ref": "main"})
    if not r.ok:
        raise RuntimeError(f"workflow {r.status_code}: {r.text[:200]}")


def send_one(p: dict, plan: dict) -> dict:
    """1件出して、記録する中身を返す。本文が出たあとの返信の失敗は記録だけ残す（同じ本文を出し直さない）。"""
    if p.get("workflow"):
        start_workflow(p["workflow"])
        return {"started": datetime.now(JST).strftime("%Y-%m-%d %H:%M")}
    media, st = "", {}
    if p.get("card"):
        try:
            media = upload_image(card_jpeg(plan["cards"][p["card"]], plan.get("art", "")))
        except Exception as e:  # noqa: BLE001  画像が無くても投稿は出す
            st["image_error"] = str(e)[:200]
    st["x_id"] = post_text(p["text"].strip() if media else full_text(p), media)
    st["x_at"] = datetime.now(JST).strftime("%Y-%m-%d %H:%M")
    if media:
        st["image"] = True
        if reply_text(p):
            try:
                st["reply_id"] = post_text(reply_text(p), reply_to=st["x_id"])
            except Exception as e:  # noqa: BLE001
                st["reply_error"] = str(e)[:200]
    return st


def run(name: str, now: datetime, dry: bool) -> dict:
    plan = json.loads((DIR / f"{name}.json").read_text(encoding="utf-8"))
    posts = plan["posts"]
    errs = check(posts, plan.get("cards"))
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
        try:
            p = with_names(p, now.strftime("%Y%m%d"))
        except Exception as e:  # noqa: BLE001  名前が入らなくても、ふつうの text で出す
            out["regist_error"] = f"{p['id']}: {e}"
        if out["dry"]:
            print(f"[dry] {p['id']}\n{full_text(p)}\n", file=sys.stderr)
            continue
        try:
            res = send_one(p, plan)
        except Exception as e:  # noqa: BLE001  失敗は記録せず、次の回にやり直す（遅すぎになったら飛ばす）
            out.setdefault("errors", []).append(f"{p['id']}: {e}")
            continue
        status[p["id"]] = res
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
    plan = json.loads((DIR / f"{name}.json").read_text(encoding="utf-8"))
    posts = plan["posts"]
    for p in sorted(posts, key=lambda p: p["at"]):
        print(f"--- {p['at']} {p['id']} ({x_len(full_text(p))}字)\n{full_text(p)}")
    errs = check(posts, plan.get("cards"))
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
