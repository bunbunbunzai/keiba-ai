"""レース結果と払戻の取得 → data/results/<date>/<race_id>.json

JRA   ：レース結果メニュー → 対象日の開催ごとの一覧（pw01srl…<日付>）→ 各レース（pw01sde…）
楽天競馬：対象日の各レースの競走成績（race_performance）と払戻金（race_dividend）

使い方: python scraper/results.py --date 20261025 [--source jra|rakuten|both] [--limit-races N]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

from bs4 import BeautifulSoup

from common import DATA_DIR, PoliteSession, save_json, save_raw
from jra import BASE as JRA_BASE, ENTRY, actions, open_action
from jra_cards import cached_result, num, parse_result, rows_as_dicts, table_by_headers, text

KINDS = ("単勝", "複勝", "枠連", "枠複", "ワイド", "馬連", "馬複", "馬単", "3連複", "三連複", "3連単", "三連単")
NORMAL = {"枠複": "枠連", "馬複": "馬連", "三連複": "3連複", "三連単": "3連単"}


def has_payouts(f) -> bool:
    if not f.exists():
        return False
    d = json.loads(f.read_text(encoding="utf-8"))
    return not d.get("error") and any(not k.startswith("_") for k in (d.get("payouts") or {}))


BANEI = "03"          # 楽天のレースIDの9〜10桁目が 03 なら帯広（ばんえい）。4コーナーがないので4角位置は出ない
POS4_TRIES = 3        # 平地でも4角位置が出ないレースがあるので、この回数取ったら着順と払戻だけで完了とする

# 取り直しの上限。その日の最初のレースなど、ほかに取るものが無いときは1分おきに取り直すので、LIVE_TRIES 回は発走の
# 約15分後に使い切る。成績の表が出るのがそれより遅いと「結果待ち」のまま残っていた（2026-12-18 笠松1R・園田1R ほか）
LIVE_TRIES = 8
LATE_MIN, LATE_TRIES = 60, 2
NIGHT_TRIES = LIVE_TRIES + LATE_TRIES + 2
# 上の回数（tries）に数えるのは「ページは開けたが成績がまだ出ていない」取得だけ。通信エラー（403・5xx・タイムアウト）は
# net_errors に別に数える。以前はエラーも tries に数えたので、楽天が15〜20分落ちると上限を使い切り、結果を取らないまま
# 「取り止め」と同じ扱い（払戻なし）で回収率から黙って外れていた（監査 H3）
NET_ERROR_TRIES = 30  # 日中、同じレースのページがこの回数開けなければ、その日の日中は取りに行かない（夜の回は必ず取りに行く）
ERROR_RUN = 2         # 1回の取得で通信エラーがこの回数続いたら、残りは次の回に回す（落ちている相手に当たり続けない）
STOPPED: list[str] = []  # 直前の rakuten() で、通信エラーが続いたために取りに行かなかったレース


def has_full_result(f) -> bool:
    """払戻に加えて着順（と4角位置）まで取れているか。楽天は確定直後だと払戻だけ出て
    全着順が「ページに反映されるまでしばらくお待ちください」のことがあるので、その場合は取り直す。
    4角位置は馬場分析用の補足なので、ばんえいでは求めず、平地でも POS4_TRIES 回取ったら求めない。"""
    if not has_payouts(f):
        return False
    d = json.loads(f.read_text(encoding="utf-8"))
    rows = d.get("rows") or []
    if not rows:
        return False
    if any(r.get("pos4") is not None for r in rows):
        return True
    rid = d.get("race_id") or Path(f).stem
    return rid[8:10] == BANEI or d.get("tries", 0) >= POS4_TRIES


def _jra_progress(rows: list) -> tuple[int, int]:
    """(着順の行数, 通過順のある行数)。速報 → 全着順 → 通過順つき、の順に増える。"""
    return len(rows), sum(1 for r in rows if r.get("corners"))


def _jra_rows_full(rows: list) -> bool:
    n, c = _jra_progress(rows)
    return n >= 6 and c > 0


def has_full_jra_result(f) -> bool:
    """JRAは確定直後の速報ページが上位5頭だけ（コーナー通過順なし）のことがある。払戻があっても
    全着順と通過順が無ければ未完成として取り直す（bias.py の通過順判定と◎の着順表示に使う）。"""
    if not has_payouts(f):
        return False
    return _jra_rows_full(json.loads(f.read_text(encoding="utf-8")).get("rows") or [])


def drop_cache(url: str) -> None:
    from jra_cards import CNAME_RE
    cm = CNAME_RE.search(url)
    if cm:
        (DATA_DIR / "cache" / "jra_result" / f"{re.sub(r'[^0-9A-Za-z]', '_', cm.group(1))}.html").unlink(missing_ok=True)


# ---------------- JRA ----------------
def jra(target: str) -> int:
    sess = PoliteSession(min_interval=3.0, encoding="shift_jis")
    path, cname = ENTRY["result"]
    try:
        top = open_action(sess, path, cname)
    except Exception as e:  # noqa: BLE001
        # JRAが 403 を返し続けることがある（2026-12-11夕方から）。そのときはスポーツナビ（Yahoo!）から同じ形で取る
        print(f"JRAの結果を開けず（{e}）。スポーツナビから取る", flush=True)
        import yahoo_jra
        return yahoo_jra.results(target)
    lists = [(p, c) for p, c, _ in actions(top) if c.startswith("pw01srl") and target in c]
    n = 0
    for p, c in lists:
        html = open_action(sess, p, c)
        s = BeautifulSoup(html, "html.parser")
        links = sorted({a["href"] for a in s.find_all("a", href=True) if "pw01sde" in a["href"] and target in a["href"]})
        for url in links:
            m = re.search(r"pw01sde\d{2}(\d{2})(\d{4})(\d{2})(\d{2})(\d{2})", url)
            venue_code, rno = (m.group(1), int(m.group(5))) if m else ("XX", 0)
            out_f = DATA_DIR / "results" / target / f"jra_{venue_code}_{rno:02d}.json"
            if has_full_jra_result(out_f):
                continue  # 確定済み（全着順あり）は取り直さない
            saved_quick = has_payouts(out_f)
            if saved_quick:
                drop_cache(url)  # 速報（上位5頭だけ）で保存済み → キャッシュを捨てて全着順を取り直す
            rh = cached_result(sess, url)
            res = parse_result(rh)
            full = _jra_rows_full(res.get("rows") or [])
            if not res.get("payouts") or not full:
                drop_cache(url)  # 未確定・速報だけのページはキャッシュしない（次回取り直す）
            if saved_quick and not full:
                prev = _jra_progress(json.loads(out_f.read_text(encoding="utf-8")).get("rows") or [])
                if _jra_progress(res.get("rows") or []) <= prev:
                    continue  # まだ速報のまま。保存済みより進んでいないので書き換えない
            title = BeautifulSoup(rh, "html.parser").title
            res.update(source="jra", date=target, venue_code=venue_code, race_no=rno, url=url,
                       title=text(title))
            save_json(f"results/{target}/jra_{venue_code}_{rno:02d}.json", res)
            n += 1
    return n


# ---------------- 楽天競馬 ----------------
def _finished(target: str, rid: str, minutes: int = 15) -> bool:
    """発走から minutes 分以上たったレースだけ True（日中の取得用）。"""
    from datetime import datetime, timedelta, timezone

    f = DATA_DIR / "races" / target / f"{rid}.json"
    if not f.exists():
        return False
    pt = json.loads(f.read_text(encoding="utf-8")).get("post_time") or ""
    if not re.fullmatch(r"\d{1,2}:\d{2}", pt):
        return False
    jst = timezone(timedelta(hours=9))
    h, m = map(int, pt.split(":"))
    post = datetime.strptime(target, "%Y%m%d").replace(hour=h, minute=m, tzinfo=jst)
    return datetime.now(jst) > post + timedelta(minutes=minutes)

def parse_rakuten_payouts(html: str) -> dict:
    """競走成績ページ内の払戻金表（summary="払戻金"）を読む。th の直後の number/money セルが組。"""
    from jra_cards import lines_of

    s = BeautifulSoup(html, "html.parser")
    t = s.find("table", attrs={"summary": "払戻金"})
    pay: dict = {}
    if not t:
        return pay
    for th in t.find_all("th"):
        k = text(th).replace(" ", "")
        if k not in KINDS:
            continue
        nc = th.find_next_sibling("td", class_="number")
        mc = th.find_next_sibling("td", class_="money")
        if not (nc and mc):
            continue
        combos, yens = lines_of(nc), lines_of(mc)
        for c, y in zip(combos, yens):
            yy = num(y, int)
            if yy and re.fullmatch(r"\d+(-\d+)*", c):
                pay.setdefault(NORMAL.get(k, k), []).append({"combo": c, "yen": yy})
    refund = t.find(string=re.compile("返還"))
    if refund:
        pay["_refund"] = re.findall(r"(\d+)番", str(refund.parent.get_text()))
    return pay


def corner_positions(order: str) -> dict:
    """「10,7,(1,5),6=4,3」のような通過順を {馬番: 位置} にする。括弧内は同じ位置。"""
    pos, cur, out = 1, [], {}
    i = 0
    toks = re.findall(r"\(|\)|\d+", order)
    group = None
    for t in toks:
        if t == "(":
            group = []
        elif t == ")":
            for n in group or []:
                out[n] = pos
            pos += len(group or [])
            group = None
        elif group is not None:
            group.append(int(t))
        else:
            out[int(t)] = pos
            pos += 1
    return out


def parse_rakuten_performance(html: str) -> list[dict]:
    s = BeautifulSoup(html, "html.parser")
    t = table_by_headers(s, ["着順", "馬名"])
    # コーナー通過順位表の最後の行（ふつうは4角）から各馬の位置を出す
    ct = s.find("table", attrs={"summary": "コーナー通過順位"})
    last_corner = {}
    if ct:
        tds = ct.find_all("td")
        if tds:
            last_corner = corner_positions(text(tds[-1]))
    rows = []
    for d in rows_as_dicts(t) if t else []:
        n = num(d.get("馬番"), int)
        rows.append({
            "finish": d.get("着順"),
            "frame": num(d.get("枠"), int),
            "number": n,
            "name": d.get("馬名"),
            "time": d.get("タイム"),
            "margin": d.get("着差"),
            "pos4": last_corner.get(n),
            "last3f": num(d.get("推定上がり") or d.get("上がり3F") or d.get("上がり")),
            "popularity": num(d.get("人気"), int),
        })
    return rows


def local_race_ids(target: str) -> list[list[str]]:
    """取得済みの出馬表から楽天のレースIDを発走順に（一覧ページを開かずに済む）。"""
    rs = []
    for f in (DATA_DIR / "races" / target).glob("*.json"):
        if f.stem.startswith("jra_"):
            continue
        pt = json.loads(f.read_text(encoding="utf-8")).get("post_time") or "99:99"
        rs.append((pt.zfill(5), f.stem))
    return [[rid for _, rid in sorted(rs)]]


def rakuten(target: str, limit_races: int | None = None, finished_only: bool = False,
            local: bool = False, after_min: int = 15, max_tries: int | None = None) -> int:
    from rakuten import BASE, PAGES, race_ids, venue_lists

    if max_tries is None:  # 夜の回は、日中に打ち切ったレースも取り直す
        max_tries = LIVE_TRIES if finished_only else NIGHT_TRIES
    sess = PoliteSession(min_interval=60.0)
    n = 0
    STOPPED.clear()
    errs: list[str] = []
    groups = local_race_ids(target) if local else [race_ids(sess, target, v) for v in venue_lists(sess, target, errs)]
    if not groups and errs:
        raise RuntimeError("楽天の一覧を開けない: " + "; ".join(errs))
    run = 0
    for ids in groups:
        for rid in ids[:limit_races]:
            done = DATA_DIR / "results" / target / f"{rid}.json"
            prev = json.loads(done.read_text(encoding="utf-8")) if done.exists() else {}
            if has_full_result(done):
                continue  # 確定済みはとばす（払戻か着順が出ていなければ取り直す）
            if prev.get("tries", 0) >= max_tries:
                continue  # 取消・中止などで払戻が出ないレースは打ち切る
            if finished_only and prev.get("net_errors", 0) >= NET_ERROR_TRIES:
                continue  # 日中ずっと開けないページ。夜の回（finished_only でない）は取りに行く
            if finished_only and not _finished(target, rid, after_min):
                continue
            if run >= ERROR_RUN:
                STOPPED.append(rid)
                continue
            out = fetch_one(sess, target, rid, prev) or {}
            run = run + 1 if (out.get("error") or out.get("last_error")) else 0
            n += 1
    if STOPPED:
        print(f"楽天の通信エラーが{ERROR_RUN}回続いたので、残り{len(STOPPED)}レースは次の回に回す", flush=True)
    return n


def fetch_one(sess, target: str, rid: str, prev: dict | None = None) -> dict:
    from rakuten import BASE, PAGES

    prev = prev or {}
    out = {"source": "rakuten", "date": target, "race_id": rid, "tries": prev.get("tries", 0) + 1}
    if prev.get("net_errors"):
        out["net_errors"] = prev["net_errors"]
    try:
        ph = sess.get(BASE + PAGES["performance"].format(rid=rid)).text
        save_raw("rakuten_performance", target, rid, ph)
        out["payouts"] = parse_rakuten_payouts(ph)
        out["rows"] = parse_rakuten_performance(ph)
    except Exception as e:  # noqa: BLE001
        out["error"] = str(e)
        out["tries"] = prev.get("tries", 0)  # 通信エラーは取り直しの回数に数えない
        out["net_errors"] = prev.get("net_errors", 0) + 1
    # 取り直しで通信に失敗したり、前より少ししか読めなかったりしたら、前に取れた払戻・着順を残す
    for k in ("payouts", "rows"):
        if prev.get(k) and not out.get(k):
            out[k] = prev[k]
    if out.get("error") and (out.get("payouts") or out.get("rows")):
        out["last_error"] = out.pop("error")
    save_json(f"results/{target}/{rid}.json", out)
    return out


def next_unconfirmed(target: str, after_min: int = 8, max_tries: int = LIVE_TRIES):
    """発走から after_min 分たって、まだ払戻が取れていない楽天のレースを1つ返す。
    日中の上限まで取っても出ていなければ、発走から LATE_MIN 分たったあとに LATE_TRIES 回だけ取り直す。
    通信エラーの少ないレースを先に返す（1つのレースのページだけ開けないときに、ほかのレースを待たせない）。"""
    cands = []
    for rid in local_race_ids(target)[0]:
        done = DATA_DIR / "results" / target / f"{rid}.json"
        if has_full_result(done) or not _finished(target, rid, after_min):
            continue
        prev = json.loads(done.read_text(encoding="utf-8")) if done.exists() else {}
        if prev.get("net_errors", 0) >= NET_ERROR_TRIES:
            continue
        if prev.get("tries", 0) < max_tries + (LATE_TRIES if _finished(target, rid, LATE_MIN) else 0):
            cands.append((rid, prev))
    return min(cands, key=lambda c: c[1].get("net_errors", 0)) if cands else None


def incomplete(target: str, source: str) -> list[str]:
    """直前の取得で、通信エラーのために結果を取れないまま残ったレース。夜の回はこれが1件でもあれば失敗で終える
    （完了印を付けず、予備の回で取り直す）。ページは開けたが払戻が無いレース（取り止めなど）は含めない。"""
    if source == "jra":
        import yahoo_jra
        return list(yahoo_jra.LAST.get("result_failed") or [])
    bad = []
    for f in sorted((DATA_DIR / "results" / target).glob("*.json")):
        if f.name == "score.json" or f.stem.startswith("jra_"):
            continue
        if json.loads(f.read_text(encoding="utf-8")).get("error"):
            bad.append(f.stem)
    return bad + [r for r in STOPPED if r not in bad]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--source", default="both")
    ap.add_argument("--limit-races", type=int, default=None)
    ap.add_argument("--finished-only", action="store_true", help="発走済みのレースだけ（日中のバイアス判定用）")
    ap.add_argument("--local", action="store_true", help="レース一覧を取得済みの出馬表から作る")
    ap.add_argument("--after-min", type=int, default=15)
    ap.add_argument("--require-complete", action="store_true",
                    help="通信エラーで結果を取れないレースが残ったら失敗で終える（夜の回用）")
    a = ap.parse_args()
    bad = []
    if a.source in ("jra", "both"):
        print("JRA results:", jra(a.date))
        bad += incomplete(a.date, "jra")
    if a.source in ("rakuten", "both"):
        print("rakuten results:", rakuten(a.date, a.limit_races, a.finished_only, a.local, a.after_min))
        bad += incomplete(a.date, "rakuten")
    if bad and a.require_complete:
        print(f"::error::通信エラーで結果を取れないレースが{len(bad)}件:", " ".join(bad[:20]))
        raise SystemExit(1)
