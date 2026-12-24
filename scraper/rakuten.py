"""楽天競馬（keiba.rakuten.co.jp）の取得。地方競馬用。

robots.txt の Crawl-delay: 60 を守る（1ページ/60秒）。
禁止パス（/app/、/pcs/prediction/detail/）には触れない。

RACEID（18桁）の例：202609303601130210 → 先頭8桁が日付、末尾2桁がレース番号
（00 は開催場のレース一覧）。
第1段階（discover）：対象日の各場のレース一覧→各レースの出馬表・単複オッズ・
競走成績・払戻を生HTMLで保存する。
"""
from __future__ import annotations

import argparse
import re
from datetime import date as Date

from common import PoliteSession, save_json, save_raw

BASE = "https://keiba.rakuten.co.jp"
RACEID_RE = re.compile(r"/race_card/list/RACEID/(\d{18})")
PAGES = {
    "card": "/race_card/list/RACEID/{rid}",
    "odds": "/odds/tanfuku/RACEID/{rid}",
    "performance": "/race_performance/list/RACEID/{rid}",
    "dividend": "/race_dividend/list/RACEID/{rid}",
}


MISS_RUN = 3  # ページの取得がこの回数続けて失敗したら、残りは取りに行かない（1ページの失敗は再試行つきで約3分かかる。common.PoliteSession）


def venue_lists(sess: PoliteSession, target: str, errors: list[str] | None = None) -> list[str]:
    """対象日の開催場ごとのレース一覧RACEID（末尾00）を集める。
    errors を渡すと、開けなかった一覧ページの理由を足す（0件が「開催なし」か「開けない」かを呼ぶ側で分けるため）。"""
    ids: set[str] = set()
    # トップ（本日分）→ 日付指定の一覧、の順に試す
    for name, url in (("top", f"{BASE}/"), ("index", f"{BASE}/race_card/list/RACEID/{target}0000000000")):
        try:
            html = sess.get(url).text
        except Exception as e:  # noqa: BLE001
            if errors is not None:
                errors.append(f"{name}: {e}")
            continue
        save_raw("rakuten_index", target, name, html)
        ids |= {m for m in RACEID_RE.findall(html) if m.startswith(target)}
        if ids:
            break
    # 日付指定の一覧そのもの（<日付>0000000000）へのリンクは開催場ではないので除く（2026-11-30、トップに載り「レースIDが0件」で失敗扱いになった）
    return sorted({i[:16] + "00" for i in ids if i[8:16] != "00000000"})


def race_ids(sess: PoliteSession, target: str, venue_rid: str) -> list[str]:
    html = sess.get(BASE + PAGES["card"].format(rid=venue_rid)).text
    save_raw("rakuten_venue", target, venue_rid, html)
    return sorted({m for m in RACEID_RE.findall(html) if m[:16] == venue_rid[:16] and not m.endswith("00")})


def _started(target: str, rid: str) -> bool:
    """前日に保存した出馬表の発走時刻を見て、発走10分前を過ぎていれば True。"""
    import json
    from datetime import datetime, timedelta, timezone

    from common import DATA_DIR

    f = DATA_DIR / "races" / target / f"{rid}.json"
    if not f.exists():
        return False
    pt = json.loads(f.read_text(encoding="utf-8")).get("post_time") or ""
    if not re.fullmatch(r"\d{1,2}:\d{2}", pt):
        return False
    jst = timezone(timedelta(hours=9))
    now = datetime.now(jst)
    h, m = map(int, pt.split(":"))
    post = datetime.strptime(target, "%Y%m%d").replace(hour=h, minute=m, tzinfo=jst)
    return now > post - timedelta(minutes=10)


def discover(target: str, kinds: list[str], limit_races: int | None = None, after_now: bool = False,
             side=None) -> dict:
    """side: 各ページを取る前に呼ぶ関数（同じセッションで当日の確定結果を取り込む。live.Interleaver）"""
    sess = PoliteSession(min_interval=60.0)
    log = {"date": target, "venues": [], "pages": [], "index_errors": []}
    miss_run = 0  # 続けて開けなかったページの数
    for v in venue_lists(sess, target, log["index_errors"]):
        rids = race_ids(sess, target, v)
        log["venues"].append({"venue_rid": v, "races": rids})
        for rid in rids[:limit_races]:
            if after_now and _started(target, rid):
                continue
            for kind in kinds:
                url = BASE + PAGES[kind].format(rid=rid)
                if miss_run >= MISS_RUN:  # 楽天が落ちている。残りは取りに行かず失敗に数える（予備の回で取り直す）
                    log["pages"].append({"kind": kind, "rid": rid, "error": f"通信エラーが{MISS_RUN}回続いたので取りに行かなかった"})
                    continue
                if side:
                    try:
                        side(sess)
                    except Exception as e:  # noqa: BLE001
                        print("interleave error:", e)
                try:
                    html = sess.get(url).text
                    save_raw(f"rakuten_{kind}", target, rid, html)
                    log["pages"].append({"kind": kind, "rid": rid})
                    miss_run = 0
                except Exception as e:  # noqa: BLE001
                    log["pages"].append({"kind": kind, "rid": rid, "error": str(e)})
                    miss_run += 1
    save_json(f"raw/{target}/rakuten_discover_log.json", log)
    return log


def failed_pages(log: dict) -> list[str]:
    """取得ログのうち失敗したもの（ページの取得エラーと、レースIDが0件の開催場、開催場そのものが0件）。
    開催場が0件なのは、楽天が開けない（403・接続不可）か、一覧のリンクの形が変わったとき。以前はどちらも成功扱いで
    完了印が付き、翌日の地方の出馬表が1件も無いまま終わっていた（監査 H1）。地方競馬が1場も無い日もここで失敗になる。"""
    bad = []
    if not log.get("venues"):
        errs = log.get("index_errors") or []
        bad.append("開催場が0件" + (f"（一覧を開けない: {'; '.join(errs)}）" if errs else "（一覧は開けたが、開催場へのリンクが無い）"))
    bad += [f"venue {v['venue_rid']}: レースIDが0件" for v in log.get("venues", []) if not v.get("races")]
    bad += [f"{p['kind']} {p['rid']}: {p['error']}" for p in log.get("pages", []) if p.get("error")]
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=Date.today().strftime("%Y%m%d"))
    ap.add_argument("--kinds", default="card")
    ap.add_argument("--limit-races", type=int, default=None, help="各場の先頭Nレースだけ（試運転用）")
    ap.add_argument("--after-now", action="store_true", help="まだ発走していないレースだけ取る（当日昼用）")
    ap.add_argument("--interleave-results", action="store_true", help="合間に当日の確定結果を取り込み、5分ごとに集計・push")
    a = ap.parse_args()
    side = None
    if a.interleave_results:
        from live import Interleaver
        side = Interleaver()
    lg = discover(a.date, a.kinds.split(","), a.limit_races, a.after_now, side)
    if side:
        side.done()
    print(f"rakuten {a.date}: venues {len(lg['venues'])}, pages {len(lg['pages'])}")
    bad = failed_pages(lg)
    if bad:
        print(f"::error::地方の取得に失敗したページが{len(bad)}件:", "; ".join(bad[:10]))
        raise SystemExit(1)
