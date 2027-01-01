"""中央（JRA）の出馬表・近走・オッズ・結果を、スポーツナビ（Yahoo!）競馬から取る。

JRAのサイトが 2026-12-11 夕方から GitHub Actions に 403 を返し続けているための代わりの取得元。
jra_cards.run / results.jra が JRA から取れなかったときに呼ばれ、同じ形のファイルを書く：
  data/races/<日付>/jra_<日付>_<場名>_<R2桁>.json   （jra_cards と同じ）
  data/results/<日付>/jra_<場コード>_<R2桁>.json      （results.jra と同じ）

レースIDは10桁：年2桁・場コード2桁（JRAと同じ。05東京 06中山 09阪神…）・回2桁・日目2桁・R2桁。
  出馬表  /keiba/race/denma/<ID>          （枠・馬番・馬名・性齢・騎手・斤量・厩舎・馬体重・人気と単勝オッズ）
  近走    /keiba/race/denma/<ID>?detail=1 （前走〜5前走：日付・場・距離・馬場・着順・頭数・馬番・人気・体重・騎手・斤量・タイム・上がり・通過順・1着馬（2着馬）との差）
  結果    /keiba/race/result/<ID>         （着順・タイム・着差・上がり・単勝オッズ・払戻・コーナー通過順）
その日の開催（回・日目）はトップページの「<time datetime=日付>」の行から取る。

使い方（試し）：python yahoo_jra.py --date 20261213 [--past 0] [--results] [--races 2]
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timedelta

from bs4 import BeautifulSoup

from common import DATA_DIR, PoliteSession, save_json, save_raw

BASE = "https://sports.yahoo.co.jp/keiba"
VENUES = {"01": "札幌", "02": "函館", "03": "福島", "04": "新潟", "05": "東京",
          "06": "中山", "07": "中京", "08": "京都", "09": "阪神", "10": "小倉"}
GRADE = {"GI": "G1", "GII": "G2", "GIII": "G3", "J・GI": "J・G1", "J・GII": "J・G2", "J・GIII": "J・G3",
         "JGI": "J・G1", "JGII": "J・G2", "JGIII": "J・G3", "L": "L"}
SURF = {"芝": "芝", "ダート": "ダ", "ダ": "ダ", "障害": "障", "障": "障"}


def _t(el) -> str:
    return " ".join(el.get_text(" ", strip=True).split()) if el else ""


def _num(s, cast=float):
    m = re.search(r"-?\d+(?:\.\d+)?", (s or "").replace(",", ""))
    return cast(m.group()) if m else None


def _soup(html: str) -> BeautifulSoup:
    s = BeautifulSoup(html, "html.parser")
    for x in s(["script", "style", "noscript", "svg"]):
        x.decompose()
    return s


def session() -> PoliteSession:
    return PoliteSession(min_interval=3.0)


def get(sess: PoliteSession, path: str) -> str:
    r = sess.get(BASE + path)
    if not r.encoding or r.encoding.lower() == "iso-8859-1":
        r.encoding = "utf-8"
    return r.text


# ---------- その日の開催 ----------
CODES = {v: k for k, v in VENUES.items()}


def try_get(sess: PoliteSession, path: str) -> str | None:
    """まだ無いページはスポーツナビが 500（エラーページ）を返すことがあるので、そのときは None。"""
    try:
        return get(sess, path)
    except Exception as e:  # noqa: BLE001
        print(f"{path}: 開けず（{e}）", flush=True)
        return None


def parse_monthly(html: str, target: str) -> set[str]:
    """月ごとの日程（/schedule/monthly/）から、対象日の開催（8桁）。先の日はリンクが無く
    「19日（土） 5回中山5日」と文字だけなので、場名・回・日目からIDを組み立てる。"""
    ids = set()
    day = int(target[6:])
    for td in _soup(html).select("td.hr-tableSchedule__data--date"):
        t = _t(td)
        m = re.match(r"(\d{1,2})日", t)
        mm = re.search(r"(\d+)回(\D+?)(\d+)日", t)
        if not m or int(m.group(1)) != day or not mm or mm.group(2) not in CODES:
            continue
        ids.add(f"{target[2:4]}{CODES[mm.group(2)]}{int(mm.group(1)):02d}{int(mm.group(3)):02d}")
    return ids


def parse_top(html: str, target: str) -> set[str]:
    ids = set()
    iso = f"{target[:4]}-{target[4:6]}-{target[6:]}"
    for tb in _soup(html).find_all("table"):
        cur = None  # 日付のセルは rowspan で下の行にもかかる
        for tr in tb.find_all("tr"):
            t = tr.find("time", attrs={"datetime": True})
            if t:
                cur = t["datetime"]
            if cur != iso:
                continue
            for a in tr.select('a[href*="/race/list/"]'):
                m = re.search(r"/race/list/(\d{8})", a["href"])
                if m:
                    ids.add(m.group(1))
    return ids


def meetings(sess: PoliteSession, target: str) -> list[str]:
    """対象日の開催（8桁：年・場・回・日目）。取得済みの出馬表 → トップページ → 月ごとの日程 の順に探す。"""
    ids = set()
    for f in (DATA_DIR / "races" / target).glob("jra_*.json"):
        y = json.loads(f.read_text(encoding="utf-8")).get("yahoo_id") or ""
        if len(y) == 10:
            ids.add(y[:8])
    if ids:
        return sorted(ids)
    top = try_get(sess, "/")
    if top:
        ids |= parse_top(top, target)
    if not ids:
        mon = try_get(sess, f"/schedule/monthly/?year={int(target[:4])}&month={int(target[4:6])}")
        if mon:
            ids |= parse_monthly(mon, target)
    return sorted(ids)


# ---------- 出馬表 ----------
def parse_header(s: BeautifulSoup) -> dict | None:
    box = s.select_one(".hr-predictRaceInfo")
    if not box:
        return None
    r: dict = {"race_no": _num(_t(box.select_one(".hr-predictRaceInfo__raceNumber")), int)}
    dates = [_t(x) for x in box.select(".hr-predictRaceInfo__date .hr-predictRaceInfo__text")]
    for x in dates:
        if m := re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", x):
            r["date"] = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        elif m := re.fullmatch(r"\d+回(\D+?)\d+日", x):
            r["meeting"], r["venue"] = x, m.group(1)
        elif m := re.search(r"(\d{1,2}):(\d{2})発走", x):
            r["post_time"] = f"{int(m.group(1)):02d}:{m.group(2)}"
    title = box.select_one(".hr-predictRaceInfo__title")
    if title:
        lab = title.select_one(".hr-label")
        g = _t(lab)
        if lab:
            lab.extract()
        r["race_name"] = _t(title)
        r["grade"] = GRADE.get(g.replace(" ", ""), g or None)
    st = [_t(x) for x in box.select(".hr-predictRaceInfo__status .hr-predictRaceInfo__text")]
    cond = []
    for x in st:
        if m := re.match(r"(芝|ダート|障害)\S*\s*([\d,]+)m", x):
            r["surface"], r["distance"], r["course_text"] = SURF[m.group(1)], int(m.group(2).replace(",", "")), x
        elif x.startswith("天気"):
            r["weather"] = x.replace("天気：", "").strip()
        elif x.startswith("馬場"):
            r["track"] = x.replace("馬場：", "").strip()
        elif not x.startswith("本賞金"):
            cond.append(x)
    r["title_text"] = " ".join(cond)
    r["header_text"] = " ".join(dates + [r.get("race_name") or "", r.get("grade") or ""] + st)
    return r


def pedigree(td) -> dict:
    """「父：○ 母：○ (母父：○)」→ jra_cards の profile と同じキー。"""
    out = {}
    for p in td.find_all("p"):
        m = re.match(r"\(?(父|母|母父)：\s*(.*?)\)?$", _t(p))
        if m and m.group(2):
            out[{"母父": "母の父"}.get(m.group(1), m.group(1))] = m.group(2).strip()
    return out


def parse_card(html: str) -> dict | None:
    s = _soup(html)
    r = parse_header(s)
    if not r:
        return None
    horses = []
    t = next((t for t in s.find_all("table") if "人気" in _t(t.find("tr"))), None)
    for tr in t.find_all("tr")[1:] if t else []:
        tds = tr.find_all("td")
        if len(tds) < 8:
            continue
        a = tds[2].find("a")
        bw = _t(tds[-2])
        m = re.match(r"(\d+)\s*\(([^)]*)\)", bw)
        od = _t(tds[-1])
        mo = re.search(r"\(\s*([\d.]+)\s*\)", od)
        horses.append({
            "frame": _num(_t(tds[0]), int),
            "number": _num(_t(tds[1]), int),
            "name": _t(a) if a else _t(tds[2]).split(" ")[0],
            "yahoo_horse": (re.search(r"/horse/(\d+)", a["href"]).group(1) if a and re.search(r"/horse/(\d+)", a["href"]) else None),
            "body_weight": int(m.group(1)) if m else None,
            "body_weight_change": f"({m.group(2)})" if m else None,
            "sex_age": _t(tds[2].find("p")).split("/")[0],
            "weight": _num(_t(tds[3].find("p"))),
            "jockey": _t(tds[3].find("a")) or _t(tds[3]).split(" ")[0],
            "trainer": _t(tds[4].find("a")),
            "odds": float(mo.group(1)) if mo else None,
            "popularity": _num(od.split("(")[0], int) if mo else None,
            "profile": pedigree(tds[5]),
        })
    r["horses"] = horses
    r["field"] = len(horses)
    return r


def parse_past(html: str) -> dict[int, list[dict]]:
    """近走（?detail=1）。馬番 → 前走から順の近走。"""
    s = _soup(html)
    tabs = s.find_all("table")
    fix = next((t for t in tabs if "hr-tableScrollFix" in (t.get("class") or [])), None)
    scr = next((t for t in tabs if "hr-tableScroll" in (t.get("class") or [])), None)
    if not fix or not scr:
        return {}
    nums = [_num(_t(tr.select_one(".hr-denma__number")), int) for tr in fix.find_all("tr")[1:]]
    out = {}
    for n, tr in zip(nums, scr.find_all("tr")[1:]):
        runs = []
        for td in tr.select("td.hr-tableScroll__data--race"):
            ps = td.find_all("p", recursive=False)
            if not ps:
                continue
            d0 = [_t(x) for x in ps[0].find_all("span")]
            m = re.match(r"(\d{4})/(\d{1,2})/(\d{1,2})", d0[0] if d0 else "")
            if not m:
                continue
            course = _t(ps[1]) if len(ps) > 1 else ""
            mc = re.match(r"(芝|ダート|ダ|障害|障)\S*?(\d+)m\s*(\S*)", course)
            race = td.select_one(".hr-denma__race")
            fin = _t(race.select_one(".hr-denma__arrival")) if race else ""
            ra = race.find("a") if race else None
            grade = _t(race.select_one(".hr-label")) if race else ""
            info = next((p for p in ps if p.select_one(".hr-denma__horseWeight")), None)
            it = _t(info) if info else ""
            bw = _t(info.select_one(".hr-denma__horseWeight")) if info else ""
            jp = td.select_one(".hr-denma__jockey")
            tp = td.select_one(".hr-denma__data--time")
            tl = _t(tp.parent) if tp else ""
            wp = td.select_one(".hr-denma__wHorse")
            mm = re.search(r"\(\s*([-+]?[\d.]+)\s*\)", _t(wp)) if wp else None
            pas = _t(td.select_one(".hr-denma__passing"))
            l3 = re.search(r"\s(\d{2}\.\d)\b", tl)
            runs.append({
                "date": f"{m.group(1)}年{int(m.group(2))}月{int(m.group(3))}日",
                "venue": d0[1] if len(d0) > 1 else None,
                "race_name": " ".join(x for x in (_t(ra), grade) if x) or None,
                "surface": SURF.get(mc.group(1)) if mc else None,
                "distance": int(mc.group(2)) if mc else None,
                "track": (mc.group(3) or None) if mc else None,
                "field": _num(re.search(r"(\d+)頭", it).group(1), int) if re.search(r"(\d+)頭", it) else None,
                "number": _num(re.search(r"(\d+)番", it).group(1), int) if re.search(r"(\d+)番", it) else None,
                "popularity": _num(re.search(r"(\d+)人気", it).group(1), int) if re.search(r"(\d+)人気", it) else None,
                "finish": fin or None,
                "jockey": _t(jp.find("a")) if jp else None,
                "weight": _num(re.search(r"\(([\d.]+)\)", _t(jp)).group(1)) if jp and re.search(r"\(([\d.]+)\)", _t(jp)) else None,
                "body_weight": _num(bw.split("(")[0], int) if bw else None,
                "time": _t(tp) or None,
                "last3f": float(l3.group(1)) if l3 else None,
                "corners": "-".join(str(int(x)) for x in re.findall(r"\d+", pas)) or None,
                # 1着なら2着馬との差（マイナス）、それ以外は1着馬との差。JRAの「馬身」ではなく秒
                "margin": f"{mm.group(1).lstrip('+')}秒" if mm else None,
                "opponent": _t(wp.find("a")) if wp and wp.find("a") else None,
                "result_url": None,
            })
        out[n] = runs
    return out


# ---------- 地方・海外の近走を補う ----------
_LOCAL: dict | None = None


def _ymd(s) -> str:
    m = re.match(r"(\d{4})\D(\d{1,2})\D(\d{1,2})", str(s or ""))
    return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}" if m else ""


def local_index() -> dict:
    """取得済みの地方（楽天）の出馬表から、馬名 → 出走（日付順）。"""
    global _LOCAL
    if _LOCAL is None:
        _LOCAL = {}
        for f in (DATA_DIR / "races").glob("*/[0-9]*.json"):
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                continue
            for h in d.get("horses") or []:
                if h.get("name"):
                    _LOCAL.setdefault(h["name"], []).append((d.get("date") or "", f, d, h))
    return _LOCAL


def _sec(m, fin) -> str | None:
    """楽天の着差（秒）を、スポーツナビと同じ「1着ならマイナス」の秒差の書き方にする。"""
    if m in (None, ""):
        return None
    try:
        v = float(m)
    except (TypeError, ValueError):
        return str(m)
    return f"{-v if str(fin) == '1' and v > 0 else v}秒"


def _len(m) -> str | None:
    """楽天の結果の着差（「２」「1/2」「クビ」）。数字だけなら馬身を付ける。"""
    import unicodedata
    t = unicodedata.normalize("NFKC", str(m or "")).strip()
    if not t:
        return None
    return f"{t}馬身" if re.fullmatch(r"[\d./ ]+", t) else t


def local_runs(h: dict, target: str) -> list[dict]:
    """スポーツナビの近走はJRAのレースだけなので、地方から来た馬は、このリポジトリが取った地方の出馬表
    （その馬が最後に走った地方のレースと、そこに載っていた近走）と結果から、地方・海外の近走を補う。"""
    iso = f"{target[:4]}-{target[4:6]}-{target[6:]}"
    apps = sorted(x for x in local_index().get(h["name"], []) if x[0] and x[0] < iso)
    if not apps:
        return []
    date, f, race, lh = apps[-1]
    sire = (h.get("profile") or {}).get("父")
    if sire and lh.get("sire") and sire != lh["sire"]:
        return []  # 同名の別の馬
    runs = []
    rf = DATA_DIR / "results" / f.parent.name / f.name
    row = {}
    if rf.exists():
        row = next((r for r in json.loads(rf.read_text(encoding="utf-8")).get("rows") or []
                    if r.get("number") == lh.get("number")), {})
    if row.get("finish"):
        runs.append({"date": date, "venue": race.get("venue"), "race_name": race.get("race_name"),
                     "surface": race.get("surface"), "distance": race.get("distance"), "track": None,
                     "field": race.get("field"), "number": lh.get("number"),
                     "popularity": row.get("popularity") or lh.get("popularity"), "finish": row["finish"],
                     "jockey": lh.get("jockey"), "weight": lh.get("weight"), "body_weight": None,
                     "time": row.get("time"), "last3f": row.get("last3f"), "corners": None,
                     "margin": _len(row.get("margin")), "opponent": None, "result_url": None, "from": "rakuten"})
    for p in lh.get("past") or []:
        q = {k: p.get(k) for k in ("date", "venue", "race_name", "surface", "distance", "track", "field", "popularity",
                                   "finish", "jockey", "weight", "body_weight", "time", "last3f", "corners", "opponent")}
        q.update(date=_ymd(p.get("date")), margin=_sec(p.get("margin"), p.get("finish")), result_url=None, **{"from": "rakuten"})
        runs.append(q)
    return runs


def with_local(h: dict, runs: list[dict], target: str) -> list[dict]:
    """スポーツナビの近走に地方・海外の近走を足し、新しい順に並べる（同じ日はスポーツナビ側を使う）。"""
    extra = local_runs(h, target)
    if not extra:
        return runs
    seen = {_ymd(r.get("date")) for r in runs}
    out = runs + [r for r in extra if r.get("date") and r["date"] not in seen]
    return sorted(out, key=lambda r: _ymd(r.get("date")), reverse=True)


# 直前の cards で見つけた開催の数（出馬表がまだ出ていない開催も数える）と、出馬表が出ている開催で開けなかったレース（10桁のID）
# result_failed は直前の results で結果のページを開けなかったレース
LAST = {"scheduled": 0, "failed": [], "result_failed": []}
MISS_RUN = 3  # 同じ開催でこの回数続けて開けなければ、その開催の残りは取りに行かない（取得元が落ちているときに当たり続けない）


def cards(target: str, past: int = 5, max_races: int = 99) -> tuple[int, int, list[str]]:
    """出馬表を書く。戻り値：(書いたレース数, 出馬表が出ていた開催の数, 馬が0頭のレース)。
    past=0 なら近走は前回分を引き継ぐ（前回分が無いレースだけ近走のページも取る）。
    出馬表がまだ出ていない開催（見出しだけで馬が0頭・ページが無い）は数えない（異常ではない）。
    ページを開けなかったレースは、とばして次のレースへ進む。その開催でほかのレースが取れていれば LAST["failed"] に入れる
    （以前は1レースの一時的な失敗で開催の残りを全部あきらめ、成功扱いだった。監査 H2）。"""
    sess = session()
    meets = meetings(sess, target)
    LAST.update(scheduled=len(meets), failed=[])
    written, empty, published = 0, [], 0
    for mid in meets:
        venue = VENUES.get(mid[2:4], mid[2:4])
        got, blank, missed, miss_run = 0, [], [], 0
        rnos = range(1, 13)[:max_races]
        for rno in rnos:
            yid = f"{mid}{rno:02d}"
            html = try_get(sess, f"/race/denma/{yid}")
            if html is None:
                missed.append(yid)
                miss_run += 1
                if not got and len(missed) == rno == 2:
                    break  # 1R・2R とも開けない → 出馬表のページがまだ無い（スポーツナビは無いページに 500 を返す）
                if miss_run >= MISS_RUN:
                    missed += [f"{mid}{r:02d}" for r in rnos if r > rno]
                    break
                continue
            miss_run = 0
            race = parse_card(html) if html else None
            if not race:
                if html and rno == 1:
                    save_raw("yahoo_denma", target, yid, html)
                if got or rno == 1:
                    break
                continue
            if race.get("date") and race["date"].replace("-", "") != target:
                print(f"{yid}: 日付が違う（{race['date']}）")
                break
            rid = f"jra_{target}_{race.get('venue') or venue}_{rno:02d}"
            if not race["horses"]:
                blank.append((rid, yid, html))
                continue
            got += 1
            prev_f = DATA_DIR / "races" / target / f"{rid}.json"
            prev = {}
            if prev_f.exists():
                prev = {h["number"]: h for h in json.loads(prev_f.read_text(encoding="utf-8")).get("horses", [])}
            have_past = prev and all(prev.get(h["number"], {}).get("past") is not None for h in race["horses"])
            if past == 0 and have_past:
                for h in race["horses"]:
                    old = prev.get(h["number"], {})
                    h["profile"], h["past"] = h.get("profile") or old.get("profile"), old.get("past")
            else:
                ph = try_get(sess, f"/race/denma/{yid}?detail=1") or ""
                runs = parse_past(ph)
                if rno == 1 and ph:
                    save_raw("yahoo_denma_detail", target, yid, ph)
                for h in race["horses"]:
                    old = prev.get(h["number"], {})
                    h["profile"] = h.get("profile") or old.get("profile")
                    h["past"] = with_local(h, runs.get(h["number"], []), target)[: max(past, 5)]
            race.update(race_id=rid, source="jra", fetched_from="yahoo", yahoo_id=yid)
            save_json(f"races/{target}/{rid}.json", race)
            written += 1
        if got:
            published += 1
            for rid, yid, html in blank:  # ほかのレースは出ているのに馬が0頭 → 異常として数える
                save_raw("yahoo_denma", target, yid, html)
                empty.append(rid)
            LAST["failed"] += missed
        else:
            print(f"{mid}: 出馬表はまだ出ていない")
    return written, published, empty


# ---------- 重賞の枠順（jra_waku の代わり） ----------
GRADED = ("G1", "G2", "G3", "J・G1", "J・G2", "J・G3")


def graded_cards(target: str) -> list[dict]:
    """対象日の中央の重賞の出馬表（近走なし）。重賞の場と数は data/graded_hist の日程から。
    重賞はたいてい11Rなので、11R→10R→12R→9R…の順に見て、その場の重賞が見つかったら止める。
    馬が0頭（出馬表がまだ出ていない）のレースは返さない。"""
    need: dict[str, int] = {}
    f = DATA_DIR / "graded_hist" / f"{target[:4]}.json"
    for r in (json.loads(f.read_text(encoding="utf-8")).get("races") or []) if f.exists() else []:
        if r.get("date") == target and r.get("venue"):
            need[r["venue"]] = need.get(r["venue"], 0) + 1
    if not need:
        return []
    sess = session()
    out = []
    for mid in meetings(sess, target):
        venue = VENUES.get(mid[2:4])
        if venue not in need:
            continue
        found = 0
        for rno in (11, 10, 12, 9, 8, 7, 6, 5, 4, 3, 2, 1):
            html = try_get(sess, f"/race/denma/{mid}{rno:02d}")
            race = parse_card(html) if html else None
            if not race:
                if rno == 11:
                    break  # 開催のページが無い
                continue
            if race.get("grade") not in GRADED:
                continue
            found += 1
            race.update(yahoo_id=f"{mid}{rno:02d}", venue=race.get("venue") or venue)
            if race["horses"]:
                out.append(race)
            else:
                print(f"{venue}{rno}R {race.get('race_name')}: 出馬表はまだ出ていない")
            if found >= need[venue]:
                break
    return out


def parse_regist(html: str) -> dict | None:
    """特別登録のページ（/race/regist/<レースID>）→ 見出し（parse_header）と、馬名・性齢・斤量・調教師・所属・父。
    表が無い（登録の発表前）ときは horses が空。JRAの馬ページのリンクは無いので url は付けない。"""
    s = _soup(html)
    r = parse_header(s)
    if not r:
        return None
    r["horses"] = []
    for tr in s.select("table.hr-table tr.hr-table__row"):
        a = tr.select_one(".hr-table__data--horse a[href*='/directory/horse/']")
        if not a:
            continue
        m = re.search(r"(牡|牝|せん|セン|セ)\s*(\d+)", _t(tr.select_one(".hr-table__data--horse")).replace(_t(a), "", 1))
        td = tr.select_one(".hr-table__data--jockey")
        tra = td.select_one("a") if td else None
        par = tr.select_one(".hr-table__data--parent")  # 海外の種牡馬はリンクが無い
        r["horses"].append({"name": _t(a), "sex_age": f"{m.group(1)}{m.group(2)}" if m else "", "weight": _num(_t(tr.select_one(".hr-table__data--weight"))),
                            "trainer": _t(tra), "base": _t(td).replace(_t(tra), "", 1).strip() if tra else "", "sire": _t(par)})
    return r


def graded_regist(today: str, days: int = 7) -> list[dict]:
    """今日から days 日先までの中央の重賞の特別登録馬（jra_nominations の代わり）。日程は data/graded_hist から。
    レース名は、サイトの日程と合うように日程のほうの名前を使う（「日刊スポーツ賞中山金杯」→「中山金杯」）。"""
    hi = (datetime.strptime(today, "%Y%m%d") + timedelta(days=days)).strftime("%Y%m%d")
    need: dict[str, dict[str, list[dict]]] = {}
    for y in sorted({today[:4], hi[:4]}):
        f = DATA_DIR / "graded_hist" / f"{y}.json"
        for r in (json.loads(f.read_text(encoding="utf-8")).get("races") or []) if f.exists() else []:
            if today <= (r.get("date") or "") <= hi and r.get("venue"):
                need.setdefault(r["date"], {}).setdefault(r["venue"], []).append(r)
    out: list[dict] = []
    sess = session() if need else None
    for d in sorted(need):
        for mid in meetings(sess, d):
            sch = need[d].get(VENUES.get(mid[2:4]) or "") or []
            found = 0
            for rno in (11, 10, 12, 9, 8) if sch else ():
                html = try_get(sess, f"/race/regist/{mid}{rno:02d}")
                r = parse_regist(html) if html else None
                if not r or r.get("grade") not in GRADED or (r.get("date") or "").replace("-", "") != d:
                    continue
                found += 1
                hit = sch if len(sch) == 1 else [x for x in sch if x["name"] in (r.get("race_name") or "")]
                if r["horses"] and len(hit) == 1:
                    out.append({"race": hit[0]["name"], "title": r.get("race_name") or "", "grade": r["grade"], "date": d,
                                "venue": hit[0]["venue"], "venue_code": mid[2:4], "horses": r["horses"]})
                if found >= len(sch):
                    break
    return out


# ---------- 結果 ----------
def corner_positions(text: str) -> dict[int, int]:
    """'(*1,14)2,9(5,11)-6' → 馬番: 位置。かっこ内は同じ位置、位置は前にいる頭数＋1。"""
    pos, ahead = {}, 0
    for grp in re.findall(r"\([^)]*\)|\d+", text.replace("*", "")):
        ns = [int(x) for x in re.findall(r"\d+", grp)]
        for n in ns:
            pos[n] = ahead + 1
        ahead += len(ns)
    return pos


def corners_of(finish: str, number, corners: list[dict[int, int]]) -> str:
    """通過順（例 "4-4-4-3"）。スポーツナビは取消・除外の馬の馬番も最後尾に並べるので、走っていない馬には付けない。"""
    if finish in ("取消", "除外"):
        return ""
    return "-".join(str(c[number]) for c in corners if number in c)


def parse_result(html: str) -> dict:
    s = _soup(html)
    hdr = parse_header(s) or {}
    pay: dict = {}
    for t in s.find_all("table"):
        if "hr-tableLeftTop" not in (t.get("class") or []):
            continue
        kind = None
        for tr in t.find_all("tr"):
            th = tr.find("th")
            if th and th.get("rowspan"):
                kind = _t(th)
            tds = tr.find_all("td")
            if kind and len(tds) >= 3 and _num(_t(tds[1]), int):
                pay.setdefault(kind, []).append({"combo": _t(tds[0]).replace(" ", ""), "yen": _num(_t(tds[1]), int),
                                                 "pop": _num(_t(tds[2]), int)})
    corners: list[dict[int, int]] = []
    rows = []
    for t in s.find_all("table"):
        head = _t(t.find("tr"))
        if head.startswith("コーナー"):
            for tr in t.find_all("tr")[1:]:
                tds = tr.find_all("td")
                if len(tds) >= 2:
                    corners.append(corner_positions(tds[1].get_text("", strip=True)))
        elif head.startswith("着順") and "馬番" in head:
            for tr in t.find_all("tr")[1:]:
                tds = tr.find_all("td")
                if len(tds) < 8:
                    continue
                tm = tds[4]
                mp = tm.find("p")
                margin = _t(mp) if mp else ""
                if mp:
                    mp.extract()
                odp = tds[7].find("p")
                # 性齢・騎手・斤量・調教師（重賞の成績を埋めるのに使う。scraper/graded_own.py）
                sa = tds[3].get_text("|", strip=True).split("|")
                jk = tds[6].get_text("|", strip=True).split("|")
                rider = {"sex_age": sa[1].split("/")[0] if len(sa) > 1 else None,
                         "jockey": _t(tds[6].find("a")) or (jk[0] if jk else None),
                         "weight": _num(jk[-1]) if len(jk) > 1 else None,
                         "trainer": _t(tds[8]) if len(tds) > 8 else None}
                rows.append({
                    "finish": _t(tds[0]),
                    "frame": _num(_t(tds[1]), int),
                    "number": _num(_t(tds[2]), int),
                    "name": _t(tds[3].find("a")),
                    "time": _t(tm) or None,
                    "margin": "" if margin in ("-", "") else margin,
                    "last3f": _num(_t(tds[5])),
                    "odds": _num(_t(odp)) if odp else None,
                    **rider,
                })
    for r in rows:
        r["corners"] = corners_of(r["finish"], r["number"], corners)
    # 人気は結果ページに出ない（「-」）ので、単勝オッズの低い順で付ける（同じオッズは同じ人気）
    # 確定の直後は上位5頭だけの速報（通過順なし）のことがある。5頭の中での順番は人気ではないので付けない
    # （2026-12-13の阪神ジュベナイルFで、6番人気の2着馬が「4番人気」になっていた。2026-12-24）
    quick = len(rows) <= 5 and not any(r["corners"] for r in rows)
    ods = [] if quick else sorted(r["odds"] for r in rows if r.get("odds"))
    for r in rows:
        r["popularity"] = (ods.index(r["odds"]) + 1) if ods and r.get("odds") else None
    info = {k: hdr.get(k) for k in ("race_name", "grade", "venue", "surface", "distance", "weather", "track")}
    return {"rows": rows, "payouts": pay, **info}


def lacks_riders(rows: list) -> bool:
    """騎手・調教師の列が無い結果（2026-12-13 の朝までに保存したもの）。"""
    return bool(rows) and not all(r.get("jockey") and r.get("trainer") for r in rows)


RESULT_AFTER_MIN = 5  # 結果のページを取りに行くのは、発走からこの分数がたってから（確定はふつう発走の10分ほど後）


def before_start(target: str, post_time, minutes: int = RESULT_AFTER_MIN) -> bool:
    """発走から minutes 分たっていなければ True。発走時刻が読めないときは False（従来どおり取りに行く）。"""
    from datetime import datetime, timedelta, timezone

    if not re.fullmatch(r"\d{1,2}:\d{2}", str(post_time or "")):
        return False
    jst = timezone(timedelta(hours=9))
    h, m = map(int, post_time.split(":"))
    post = datetime.strptime(target, "%Y%m%d").replace(hour=h, minute=m, tzinfo=jst)
    return datetime.now(jst) < post + timedelta(minutes=minutes)


def results(target: str) -> int:
    from results import _jra_progress, _jra_rows_full, has_full_jra_result, has_payouts

    sess = session()
    n = 0
    LAST["result_failed"] = []
    files = {}
    for f in (DATA_DIR / "races" / target).glob("jra_*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("yahoo_id"):
            files[d["yahoo_id"]] = d
    ids = sorted(files) or [f"{m}{r:02d}" for m in meetings(sess, target) for r in range(1, 13)]
    for yid in ids:
        vc, rno = yid[2:4], int(yid[8:10])
        out_f = DATA_DIR / "results" / target / f"jra_{vc}_{rno:02d}.json"
        if has_full_jra_result(out_f) and not lacks_riders(json.loads(out_f.read_text(encoding="utf-8")).get("rows") or []):
            continue
        if before_start(target, files.get(yid, {}).get("post_time")):
            continue  # 発走前。結果はまだ無い（以前は5分おきの live が全レース分を毎回取りに行っていた。監査 M2）
        html = try_get(sess, f"/race/result/{yid}")
        if not html:
            LAST["result_failed"].append(yid)
            continue
        res = parse_result(html)
        if not res["payouts"]:
            continue  # まだ確定していない（結果ページの代わりに出馬表が出る）
        if has_payouts(out_f) and not _jra_rows_full(res["rows"]):
            prev = _jra_progress(json.loads(out_f.read_text(encoding="utf-8")).get("rows") or [])
            if _jra_progress(res["rows"]) <= prev:
                continue
        res.update(source="jra", fetched_from="yahoo", date=target, venue_code=vc, race_no=rno,
                   url=f"{BASE}/race/result/{yid}", title=f"{VENUES.get(vc, vc)}{rno}R 結果")
        save_json(f"results/{target}/jra_{vc}_{rno:02d}.json", res)
        n += 1
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--past", type=int, default=5)
    ap.add_argument("--races", type=int, default=99)
    ap.add_argument("--results", action="store_true")
    a = ap.parse_args()
    if a.results:
        print("yahoo results:", results(a.date))
    else:
        print("yahoo cards (written, meetings, empty):", cards(a.date, a.past, a.races))
