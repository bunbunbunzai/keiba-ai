"""日中のライブ集計：数分おきに発走済みレースの結果を取り込み、的中判定・回収率・バイアスを更新して push する。

使い方: python scraper/live.py --date 20261030 --until 21:25 [--interval 300]
- JRA は結果一覧から未取得のレースだけ開く（3秒間隔）
- 楽天競馬は取得済み出馬表のレースIDを使い、発走8分後から払戻が出るまで取り直す（60秒間隔）
- daily（出馬表などの取得）が動いている間は、楽天への同時アクセスを避けるため楽天を休む
- 新しい結果が入ったときだけ score.py・bias.py を回して commit/push する（push でサイトが更新される）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from datetime import datetime, timedelta, timezone

from common import DATA_DIR

ROOT = DATA_DIR.parent
JST = timezone(timedelta(hours=9))


def now() -> datetime:
    return datetime.now(JST)


def sh(*cmd, check=False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=check)


def daily_running() -> bool:
    if not os.environ.get("GH_TOKEN"):
        return False
    r = sh("gh", "run", "list", "--workflow", "daily.yml", "--json", "status", "-L", "5")
    try:
        return any(x["status"] in ("in_progress", "queued") for x in json.loads(r.stdout or "[]"))
    except Exception:  # noqa: BLE001
        return False


def confirmed(date: str) -> int:
    d = DATA_DIR / "results" / date
    n = 0
    for f in d.glob("*.json"):
        if f.name == "score.json":
            continue
        p = json.loads(f.read_text(encoding="utf-8")).get("payouts") or {}
        n += any(not k.startswith("_") for k in p)
    return n


def state(date: str) -> tuple[int, str]:
    """(払戻のあるレース数, 着順・払戻の内容のハッシュ)。速報→全着順のような、件数の変わらない訂正も拾う。"""
    d = DATA_DIR / "results" / date
    h = hashlib.sha256()
    for f in sorted(d.glob("*.json")):
        if f.name == "score.json":
            continue
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        h.update(f.name.encode())
        h.update(json.dumps([r.get("rows"), r.get("payouts")], ensure_ascii=False, sort_keys=True).encode())
    return confirmed(date), h.hexdigest()


def deploy() -> None:
    """GitHub Actions 内からの push では pages が起動しないため、明示的に起動する。"""
    if not os.environ.get("GH_TOKEN"):
        return
    repo = os.environ.get("GITHUB_REPOSITORY", "bunbunbunzai/keiba-ai")
    r = sh("gh", "workflow", "run", "pages.yml", "-R", repo)
    print("pages dispatch:", "ok" if r.returncode == 0 else r.stderr.strip()[:200])


SOCIAL_WINDOW = ("12:25", "14:30")  # social.py の「今日の厳選レース」を出す時間帯（GENSEN_WINDOW と勝負レースの13:00に合わせる）
SOCIAL_EVERY = timedelta(minutes=25)
_SOCIAL_KICKED: dict[str, datetime] = {}


def kick_social(date: str, t: datetime | None = None) -> bool:
    """昼の窓で「今日の厳選レース」（無ければ勝負レース）がまだ作られていなければ、social を起動する（25分に1回まで）。
    日中の公開はほとんどが live の起動で、その完了では social の workflow_run が発火しない。定時の起動（JST 12:40・13:40）も
    GitHub の混雑で数時間遅れることがあり、12/6 は 12:36 を最後に 14:30 まで social が一度も動かず、昼の投稿が出なかった
    （厳選レースは15時台のオッズで初めて自信度Aになり、13:00以降の勝負レースを出す回が無かった）。2026-12-07。"""
    t = t or now()
    if not os.environ.get("GH_TOKEN") or t.strftime("%Y%m%d") != date:
        return False
    if not (SOCIAL_WINDOW[0] <= t.strftime("%H:%M") <= SOCIAL_WINDOW[1]):
        return False
    try:
        posts = json.loads((ROOT / "social" / date / "posts.json").read_text(encoding="utf-8")).get("posts") or {}
    except Exception:  # noqa: BLE001
        posts = {}
    if f"picks-{date}" in posts:
        return False
    last = _SOCIAL_KICKED.get(date)
    if last and t - last < SOCIAL_EVERY:
        return False
    _SOCIAL_KICKED[date] = t
    repo = os.environ.get("GITHUB_REPOSITORY", "bunbunbunzai/keiba-ai")
    r = sh("gh", "workflow", "run", "social.yml", "-R", repo, "-f", f"date={date}")
    print("social dispatch:", "ok" if r.returncode == 0 else r.stderr.strip()[:200])
    return r.returncode == 0


PUSH_FAILED = False   # 最後の保存に失敗したままなら、終了時に失敗で終える
SCORE_PROBLEM = ""    # 最後の採点が失敗した・採点できない予想ファイルがあった理由。残ったままなら、終了時に失敗で終える（監査 H4）
SCORE_BAD_PREDICTION = 2  # score.py の終了コード（score.EXIT_BAD_PREDICTION）：採点と保存は済んだが、読めない予想ファイルがあった


def push(date: str, n: int) -> bool:
    """保存（push）できたら True。commit する変更がなければ True（保存すべきものはない）。"""
    global PUSH_FAILED
    sh("git", "add", "-A", "data", "results_ledger.csv", "predictions")
    if sh("git", "diff", "--cached", "--quiet").returncode != 0:
        r = sh("git", "commit", "-m", f"live {date} {now():%H:%M} 確定{n}R")
        if r.returncode != 0:
            print("commit failed:", (r.stderr or r.stdout).strip()[-200:])
            PUSH_FAILED = True
            return False
    elif sh("git", "status", "-sb").stdout.find("ahead") < 0:
        PUSH_FAILED = False
        return True
    r = sh("bash", "scripts/push_retry.sh", "-n", "4", "-s", "10", "-X", "theirs")
    if r.returncode == 0:
        print("pushed", n)
        PUSH_FAILED = False
        deploy()
        return True
    print("push failed:", (r.stdout + r.stderr).strip()[-200:])
    PUSH_FAILED = True
    return False


def flush(date: str, before: tuple[int, str]) -> tuple[int, str]:
    """結果の内容が変わっていれば採点・保存する。採点か保存に失敗したら基準を進めず、次の周回でやり直す。
    読めない予想ファイルがあるだけなら（score.py が 2 で終わる）、ほかのレースの結果は保存して公開する。"""
    global SCORE_PROBLEM
    after = state(date)
    print(f"{now():%H:%M} 確定 {before[0]}→{after[0]}{'（内容の訂正あり）' if after[0] == before[0] and after != before else ''}")
    if after == before:
        return before
    r = sh("python", "scraper/score.py", "--date", date)
    if r.returncode == SCORE_BAD_PREDICTION:
        SCORE_PROBLEM = "採点できない予想ファイルがある: " + (r.stdout or "").strip()[-300:]
        print("::warning::" + SCORE_PROBLEM.replace("\n", " "))
    elif r.returncode != 0:
        SCORE_PROBLEM = "採点（score.py）が失敗した: " + (r.stderr or "").strip()[-300:]
        print("score failed:", (r.stderr or "").strip()[-300:])
        return before
    else:
        SCORE_PROBLEM = ""
    for src in ("jra", "rakuten"):
        sh("python", "scraper/bias.py", "--date", date, "--source", src)
    if os.environ.get("ANTHROPIC_API_KEY"):
        r = sh("python", "scraper/review_gen.py", "--date", date)
        print((r.stdout or "").strip()[-80:], (r.stderr or "").strip()[-200:])
    if not push(date, after[0]):
        return before
    return after


class Interleaver:
    """出馬表などを取る長い処理の合間に、同じセッション（同じ60秒間隔）で確定結果を1件ずつ取る。
    rakuten.discover の各リクエストの前に呼ばれる。5分ごとに集計して push する。"""

    def __init__(self, every: int = 300):
        self.date = now().strftime("%Y%m%d")
        self.base = state(self.date)
        self.last = time.monotonic()
        self.every = every

    def __call__(self, sess) -> None:
        import results

        nx = results.next_unconfirmed(self.date)
        if nx:
            results.fetch_one(sess, self.date, *nx)
        if time.monotonic() - self.last >= self.every:
            self.done()

    def done(self) -> None:
        self.base = flush(self.date, self.base)
        self.last = time.monotonic()


BET_WINDOW = (22, 90)   # 発走の90〜22分前のレースは、オッズを見て◎・自信度・買い目（12/26からは3連複かワイドか・買うか・相手）を決め直す
ODDS_MAX_AGE = 20       # 地方の単勝オッズは20分たったら取り直す
LAST_WINDOW = (2, 12)   # 地方は発走の12〜2分前にもう一度出馬表を取り、直前のオッズを final_odds に残す
_card_fetched: dict[str, float] = {}
_last_done: set[str] = set()


def refresh_bets(date: str) -> bool:
    """発走が近いレースについて、地方は単勝オッズを取り直し（中央は日中の取得で足りる）、
    blend.py で◎と自信度を、bets.py で買い目を組み直す。書き換えたら True。
    （3連複の発表オッズの取得は、11/11に3連複をやめたので行わない）"""
    import bets as BT

    t = now()
    local_ids, all_ids, last_ids = [], [], []
    for f in sorted((ROOT / "predictions" / date).glob("*.json")):
        try:
            p = json.loads(f.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        rid = p.get("race_id")
        rf = DATA_DIR / "races" / date / f"{rid}.json"
        if not rf.exists():
            continue
        post = BT._post_dt(date, json.loads(rf.read_text(encoding="utf-8")))
        if post is None:
            continue
        mins = (post - t).total_seconds() / 60
        if (not rid.startswith("jra_") and LAST_WINDOW[0] < mins <= LAST_WINDOW[1] and rid not in _last_done
                and not (DATA_DIR / "final_odds" / date / f"{rid}.json").exists()):
            last_ids.append(rid)
        if not (BET_WINDOW[0] < mins <= BET_WINDOW[1]):
            continue
        all_ids.append(rid)
        if not rid.startswith("jra_") and time.monotonic() - _card_fetched.get(rid, -1e9) > ODDS_MAX_AGE * 60:
            local_ids.append(rid)  # 地方は全レース：◎と自信度が単勝オッズで決まるので、発走前のオッズで決め直す
    if last_ids and not daily_running():
        try:  # 発走直前の出馬表（オッズ）を取り、final_odds に残す（確定オッズとの差を測るため。最大2レース）
            import final_odds
            import rakuten
            from common import PoliteSession, save_raw

            sess = PoliteSession(min_interval=61.0)
            time.sleep(61)
            for rid in last_ids[:2]:
                html = sess.get(rakuten.BASE + rakuten.PAGES["card"].format(rid=rid)).text
                save_raw("rakuten_card_last", date, rid, html)
                _last_done.add(rid)
                import parse_rakuten

                race = parse_rakuten.parse_card(html, rid)
                cur = DATA_DIR / "races" / date / f"{rid}.json"
                if race.get("horses") and cur.exists():
                    base = json.loads(cur.read_text(encoding="utf-8"))  # 出馬表のファイルは書き換えず、オッズだけ取り出す
                    by = {h.get("number"): h for h in race["horses"]}
                    tmp = dict(base, horses=[dict(h, odds=(by.get(h.get("number")) or {}).get("odds"),
                                                  popularity=(by.get(h.get("number")) or {}).get("popularity")) for h in base.get("horses") or []])
                    final_odds.snapshot_race(date, rid, tmp, "直前")
        except Exception as e:  # noqa: BLE001
            print("last odds error:", e)
    if not all_ids:
        return False
    if local_ids and not daily_running():
        try:  # 地方は出馬表を取り直して単勝オッズを新しくする（楽天の60秒間隔を守る）
            import rakuten
            from common import PoliteSession, save_raw

            sess = PoliteSession(min_interval=61.0)
            time.sleep(61)
            for rid in local_ids[:4]:  # 1回の周回で取り直すのは4レースまで（楽天の60秒間隔を守りつつ周回を止めない）
                html = sess.get(rakuten.BASE + rakuten.PAGES["card"].format(rid=rid)).text
                save_raw("rakuten_card", date, rid, html)
                _card_fetched[rid] = time.monotonic()
            sh("python", "scraper/parse_rakuten.py", "--date", date)
        except Exception as e:  # noqa: BLE001
            print("rakuten card error:", e)
    import blend as BL

    moved = BL.apply(date, all_ids, write=True)  # オッズが動いて補正勝率の1位が変われば◎も変わる
    changed = BT.apply(date, all_ids, write=True)
    print(f"{now():%H:%M} 買い目の組み直し {len(all_ids)}R（◎変更 {len(moved)}R・買い目変更 {len(changed)}R）")
    return True


def cycle(date: str) -> None:
    import results

    before = state(date)
    try:
        results.jra(date)
    except Exception as e:  # noqa: BLE001
        print("jra error:", e)
    if daily_running():
        print("daily 実行中のため楽天は休み")
    else:
        try:
            results.rakuten(date, finished_only=True, local=True, after_min=8)
        except Exception as e:  # noqa: BLE001
            print("rakuten error:", e)
    touched = False
    try:
        touched = refresh_bets(date)
    except Exception as e:  # noqa: BLE001
        print("refresh_bets error:", e)
    try:  # 一変候補（実験）の記録：オッズが動くと「人気薄」の判定が変わるので、発走前のレースだけ更新する
        import ippen

        ippen.record(date)
    except Exception as e:  # noqa: BLE001
        print("ippen error:", e)
    after = flush(date, before)
    if touched and after == before:  # 結果が増えていなくても、買い目を変えたら push する
        push(date, after[0])


def successor_needed(t: datetime, target: datetime) -> bool:
    """実行時間の上限（345分）で終わるのに、終了予定まで10分以上残っているか（点検 P10）。"""
    return target - t > timedelta(minutes=10)


def relay(date: str, until: str) -> None:
    """続きのライブ集計を起動する（同じ live の後継。concurrency で古いほう＝この実行は止まるが、最後の周回は済んでいる）。"""
    if not os.environ.get("GH_TOKEN"):
        return
    repo = os.environ.get("GITHUB_REPOSITORY", "bunbunbunzai/keiba-ai")
    r = sh("gh", "workflow", "run", "live.yml", "-R", repo, "-f", f"date={date}", "-f", f"until={until}")
    print("live relay:", "ok" if r.returncode == 0 else r.stderr.strip()[:200])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--until", default="21:25")
    ap.add_argument("--interval", type=int, default=300)
    ap.add_argument("--max-minutes", type=int, default=345)
    a = ap.parse_args()
    h, m = map(int, a.until.split(":"))
    target = datetime.strptime(a.date, "%Y%m%d").replace(hour=h, minute=m, tzinfo=JST)
    end = min(target, now() + timedelta(minutes=a.max_minutes))
    print("live until", end)
    while now() < end:
        t0 = time.monotonic()
        cycle(a.date)
        kick_social(a.date)
        rest = a.interval - (time.monotonic() - t0)
        if rest > 0 and now() + timedelta(seconds=rest) < end:
            time.sleep(rest)
        elif rest > 0:
            break
    cycle(a.date)
    if successor_needed(now(), target):
        relay(a.date, a.until)
    if SCORE_PROBLEM:
        print("::error::ライブ集計の最後の採点に問題が残った：" + SCORE_PROBLEM.replace("\n", " "))
    if PUSH_FAILED:
        print("::error::ライブ集計の最後の保存（push）に失敗した")
    if PUSH_FAILED or SCORE_PROBLEM:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
