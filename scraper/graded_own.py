"""JRAの重賞の成績を読めない間、終わった重賞の成績を、取得済みの結果（data/results）から埋める（2026-12-13）。

JRAは2026-12-09ごろから自動の取得に403を返している。重賞の成績（data/graded_hist）はJRAの一覧からしか作っておらず、
読めない日は何も足さずに「成功」で終わっていた（12/12の中日新聞杯が、今年の重賞の一覧に入らなかった）。
レースの結果そのものは毎日の回がスポーツナビから取って data/results に置いているので、同じ形に直して入れる。
- 新しくページを取りに行くことはしない（置いてある結果を読むだけ）
- 埋めたレースには src: "yahoo" を付ける。JRAの成績を読めるようになったら、公式のものに置き換える（keep_old）
- 確定の直後の結果は上位5頭だけ（通過順なし）のことがある。それでは埋めず、前に埋めてしまった分は全頭の結果で入れ直す（2026-12-24。
  12/13の阪神ジュベナイルFが5頭立てとして集計に入ったままだった）
- 競馬場・芝ダート・距離が合い、重賞の表示がある結果だけを使う。候補が2つあって格付けでも決まらなければ埋めない
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from common import DATA_DIR

SEX = {"セ": "せん", "せん": "せん", "牡": "牡", "牝": "牝"}


def _name(s) -> str:
    return re.sub(r"\s+", "", str(s or ""))


def _row(x: dict) -> dict | None:
    m = re.fullmatch(r"(牡|牝|セ|せん)(\d+)", _name(x.get("sex_age")))
    if not m or not x.get("jockey") or not x.get("trainer") or x.get("weight") is None:
        return None
    fin = str(x.get("finish") or "")
    return {"fin": int(fin) if fin.isdigit() else fin, "frame": x.get("frame"), "num": x.get("number"), "name": x.get("name"),
            "sex": SEX[m.group(1)], "age": int(m.group(2)), "kg": f"{float(x['weight']):.1f}", "jockey": _name(x["jockey"]),
            "time": x.get("time") or "", "margin": x.get("margin") or "", "corners": x.get("corners") or "",
            "last3f": "" if x.get("last3f") is None else f"{float(x['last3f']):.1f}", "pop": x.get("popularity"),
            "trainer": _name(x["trainer"])}


def _find(r: dict, data_dir: Path) -> dict | None:
    cands = []
    for f in sorted((data_dir / "results" / r["date"]).glob("jra_*.json")):
        try:
            j = json.loads(f.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if (j.get("grade") and j.get("venue") == r.get("venue") and j.get("distance") == r.get("distance")
                and str(j.get("surface") or "")[:1] == str(r.get("surface") or "")[:1] and j.get("payouts")):
            cands.append(j)
    if len(cands) > 1:
        cands = [j for j in cands if j.get("grade") == r.get("grade")]
    return cands[0] if len(cands) == 1 else None


def keep_old(old: dict | None, url) -> bool:
    """前に集めた成績をそのまま使うか。自分で埋めたもの（src: yahoo）は、JRAの成績ページが出たら取り直す。"""
    if not (old and old.get("rows") and old.get("pay")):
        return False
    return old.get("src") != "yahoo" or not url


def fill(races: list[dict], prev: list[dict], today: str, data_dir: Path = DATA_DIR, slug_for=None) -> int:
    """races（その年の重賞の予定と成績）のうち、today までに終わって成績が無いものを埋める。埋めた数を返す。
    prev は前の年の成績（第○回とページの名前を引き継ぐ）。"""
    last = {r["abbr"]: r for r in prev}
    n = 0
    for r in races:
        have = bool(r.get("rows") and r.get("pay"))
        if r["date"] > today or (have and r.get("src") != "yahoo"):
            continue
        j = _find(r, data_dir)
        if not j or (have and len(j.get("rows") or []) <= len(r["rows"])):
            continue
        rows = [_row(x) for x in j.get("rows") or []]
        if not rows or any(x is None for x in rows) or not any(isinstance(x["fin"], int) for x in rows):
            continue
        if len(rows) <= 5 and not any(x["corners"] for x in rows):
            continue  # 上位5頭だけの速報。人気も頭数も分からないので、全頭の結果がそろうまで待つ
        p = last.get(r["abbr"]) or {}
        m = re.match(r"第(\d+)回", p.get("title") or "")
        if m and p.get("name") and p.get("slug"):
            r.update(title=f"第{int(m.group(1)) + 1}回 {p['name']}", name=p["name"], slug=p["slug"])
        else:
            r["title"] = j.get("race_name") or r["abbr"]
            if slug_for:
                r["name"], r["slug"] = slug_for(r["title"], r["abbr"], r.get("venue"))
        r.update(rows=rows, pay={k: [[v["combo"], v["yen"], v.get("pop")] for v in vs] for k, vs in j["payouts"].items()},
                 track=j.get("track"), weather=j.get("weather"), src="yahoo")
        n += 1
    return n
