"""X・Instagram・Threads への自動投稿。

投稿するもの（1レース・1日につき1回だけ）
- hit       ：大きな的中だけ（払戻が購入額の3倍以上かつ300円以上のプラス。1日3件まで。小さな的中は summary の一覧にまとめる。重賞は grade_res）
- grade_pre ：重賞の予想（発走の10〜120分前）
- grade_res ：重賞の結果（的中・不的中とも）
- summary   ：その日の全成績（全レース確定後、または21:40以降）。厳選レースがあった日は、その結果をスレッド（返信）に1件
- gensen    ：昼（9:30〜14:30）の「今日の厳選レース」（自信度A）。13:00を過ぎても無い日は picks（今日の勝負レース）

流れ（pages のデプロイ後に毎回呼ばれる）
1. publish：画像が公開URLで見られる「ready」の投稿を X・Instagram に出す（鍵が無ければ draft のまま）
2. prepare：新しく条件を満たした投稿の画像と文面を social/<日付>/ に作る（→ commit・push・サイト再公開 → 次の回で publish）

設定 social/config.json：{"x": true, "instagram": true, "x_url": "none" | "graded" | "key" | "all", "x_kinds": [...], "x_scope": "g1"}
  x_kinds: X に出す投稿の種類（無ければ全部）。2026-11-20から重賞（grade_pre・grade_res）と大きな的中（hit）だけ
  （Xの投稿238件でサイトへの流入が2回だったため、流入は期待せず費用を抑える。全成績・厳選・勝負レースはサイトで公開を続ける）
  x_scope: "g1" と書くと、X に出すのは G1（J・G1 と地方の Jpn1 を含む）の予想と結果だけになる（2026-11-23から。
  投稿388件でフォロワー0人だったため、いちばん見られる G1 だけに絞った）。この1行を消すと x_kinds どおり（重賞すべて＋大きな的中）に戻る
  URLを入れない X の投稿には、締めの1行 X_FOOT（プロフィールのリンクへの案内と20歳の注意）を付ける（2026-12-20）
  x_reply_url: レース名の一覧。その重賞の投稿には、サイトのURLを付けた返信を最後に足す（link_reply）
  x_url: X の本文にサイトのURLを入れる投稿の範囲。none=入れない、graded=重賞のみ、key=重賞・勝負レース・全成績、all=全部
  （X API の従量課金はURL付き投稿が約0.20ドル、URL無しが約0.015ドルと差が大きいため範囲を選べる）
  threads: Threads に出すか。threads_kinds: 出す投稿の種類（無ければ全部）。
  threads_scope: "jra" と書くと、重賞の予想・結果は中央の重賞と G1（Jpn1 を含む）だけ（地方の重賞は毎日あり、件数が増えすぎるため）
  threads_max_per_day: 1日に出す件数の上限（全成績は数えない。開設直後は少なく始めて、慣れたら増やす）
  threads_link_kinds: 本文にサイトのリンクを付ける投稿の種類（毎回リンクを付けるとスパム扱いされやすいので絞る）
  Threads は画像なしの文字だけで出す。文面は X の流用ではなく、返信をもらいやすい問いかけ型にする（2026-11-25）
鍵（GitHub Secrets → 環境変数）：X_API_KEY X_API_SECRET X_ACCESS_TOKEN X_ACCESS_SECRET / IG_USER_ID IG_ACCESS_TOKEN / THREADS_ACCESS_TOKEN

使い方: python scraper/social.py --date 20261101 [--prepare-only] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

from common import DATA_DIR
import bets as BT


def _is_hit(sc: dict) -> bool:
    """当たり券が1点以上あるか（返還だけのレースは的中ではない）。scraper/score.py の is_hit と同じ決まり。"""
    if sc.get("hit_count") is not None:
        return int(sc["hit_count"]) > 0
    return (sc.get("return") or 0) > 0

ROOT = DATA_DIR.parent
SOCIAL = ROOT / "social"
JST = timezone(timedelta(hours=9))
BASE_URL = "https://www.ai-keiba-log.com"
STATS_FROM = "20261026"
sys.path.insert(0, str(ROOT / "site"))


def now() -> datetime:
    return datetime.now(JST)


def load(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def nfkc(s) -> str:
    return unicodedata.normalize("NFKC", s or "")


# ---------------- 重賞の判定 ----------------
GRADE_RE = re.compile(r"\((G|Jpn|JPN|S|SP|M|H|BG|重賞)\s*([1-3ⅠⅡⅢ]|I{1,3})\)")
# 記号が無いレースを「重賞」と見なすのは、区分として「重賞」と書かれているときだけ（site/extra.py と同じ決まり）。
# 「準重賞」と、「重賞開催日は…」のようにレース名の文の中に出てくるだけのものは重賞ではない。
PLAIN_GRADED_RE = re.compile(r"(?<!準)重賞(?:競走)?(?![ぁ-んァ-ヶ一-龥])")


def grade_of(race: dict) -> str | None:
    g = race.get("grade")
    if g and g.upper().startswith(("G", "J・G")):
        return g
    text = nfkc(" ".join(str(race.get(k) or "") for k in ("race_name", "title_text", "conditions")))
    m = GRADE_RE.search(text)
    if m:
        lvl = {"Ⅰ": "1", "Ⅱ": "2", "Ⅲ": "3", "I": "1", "II": "2", "III": "3"}.get(m.group(2), m.group(2))
        return f"{m.group(1)}{lvl}"
    if PLAIN_GRADED_RE.search(text):
        return "重賞"
    return None


# ---------------- データ ----------------
def races_of(date: str) -> list[dict]:
    score = load(DATA_DIR / "results" / date / "score.json", {}) or {}
    sc_by = {r.get("race_id"): r for r in score.get("races", [])}
    out = []
    for f in sorted((ROOT / "predictions" / date).glob("*.json")):
        p = load(f)
        if not p:
            continue
        p["_race"] = load(DATA_DIR / "races" / date / f"{p['race_id']}.json", {}) or {}
        s = sc_by.get(p["race_id"])
        p["_score"] = s if s and "stake" in s and not s.get("voided") else None
        p["_grade"] = grade_of(p["_race"] | {"race_name": p.get("race_name") or p["_race"].get("race_name")})
        out.append(p)
    return out


def venue(p) -> str:
    return p.get("venue") or p["_race"].get("venue") or ""


def rno(p) -> int:
    return int(p.get("race_no") or p["_race"].get("race_no") or 0)


def rname(p) -> str:
    n = nfkc(p.get("race_name") or p["_race"].get("race_name") or p["_race"].get("title_text") or "")
    n = re.sub(r"\s*(\([A-Za-z]{1,3}\d\)|[ABC]\d.*|C\d.*|\d歳.*|オープン.*)$", "", n).strip()
    return n


def horse(p, num) -> str:
    for h in p["_race"].get("horses", []) or []:
        if h.get("number") == num:
            return h.get("name") or ""
    return next((e.get("name") for e in p.get("horses", []) if e.get("number") == num), "") or ""


def race_url(date: str, p) -> str:
    from build import race_path  # site/build.py の URL 規則に合わせる
    return BASE_URL + race_path(date, p)


def fmt_md(date: str) -> str:
    return f"{int(date[4:6])}/{int(date[6:8])}"


def post_dt(date: str, p) -> datetime | None:
    pt = p["_race"].get("post_time") or ""
    if not re.fullmatch(r"\d{1,2}:\d{2}", pt):
        return None
    h, m = map(int, pt.split(":"))
    return datetime.strptime(date, "%Y%m%d").replace(hour=h, minute=m, tzinfo=JST)


def ledger_roi() -> str:
    import csv
    f = ROOT / "results_ledger.csv"
    if not f.exists():
        return "―"
    rows = [r for r in csv.DictReader(f.open(encoding="utf-8")) if r["date"] >= STATS_FROM and int(r["stake"] or 0) > 0]
    st, rt = sum(int(r["stake"]) for r in rows), sum(int(r["return"]) for r in rows)
    return f"{100 * rt / st:.1f}%" if st else "―"


# ---------------- X に出す範囲 ----------------
def is_g1(g) -> bool:
    """G1（障害の J・G1、地方の Jpn1 を含む）か。"""
    return nfkc(g or "").upper().replace(" ", "") in ("G1", "J・G1", "JPN1")


def x_wanted(cfg: dict, kind: str, grade) -> bool:
    """この投稿を X に出すか（social/config.json の x・x_kinds・x_scope で決まる）。"""
    if not cfg.get("x", True):
        return False
    if cfg.get("x_kinds") and kind not in cfg["x_kinds"]:
        return False
    if cfg.get("x_scope") == "g1":
        return kind in ("grade_pre", "grade_res") and is_g1(grade)
    return True


def is_jra(p) -> bool:
    return str((p or {}).get("race_id", "")).startswith("jra_")


def threads_wanted(cfg: dict, c: dict, posts: dict | None = None) -> bool:
    """この投稿を Threads に出すか（social/config.json の threads・threads_kinds・threads_scope で決まる）。"""
    if not cfg.get("threads", False):
        return False
    kind = c["kind"]
    if cfg.get("threads_kinds") and kind not in cfg["threads_kinds"]:
        return False
    p = c.get("p")
    if kind in ("grade_pre", "grade_res") and cfg.get("threads_scope") == "jra":
        if not (is_jra(p) or is_g1(p.get("_grade"))):
            return False
    # 前日夜に同じレースの予想を出していれば、当日の発走前にもう一度は出さない（ほぼ同じ内容の連投を避ける）
    if kind == "grade_pre" and not c.get("eve") and posts is not None:
        if (posts.get(f"eve-{p['race_id']}") or {}).get("threads") in ("pending", "draft", "posted"):
            return False
    return True


THREADS_MAX = 480  # 上限は500字。少し余裕を見る
THREADS_Q = {
    "grade_pre": ["みなさんの本命はどの馬ですか？", "あなたの◎は決まりましたか？", "この予想に乗りますか？逆らいますか？"],
    "grade_res_hit": ["みなさんの馬券はどうでしたか？", "当たった方、いますか？"],
    "grade_res_miss": ["みなさんの結果はどうでしたか？", "的中した方、買い方を教えてください。"],
    "gensen": ["気になるレースはありますか？", "みなさんが今日狙っているレースはどこですか？"],
    "summary": ["今日の競馬、みなさんはどうでしたか？", "みなさんの今日の収支はどうでしたか？"],
    "hit": ["このレース、買っていた方はいますか？"],
}


def pick_q(key: str, seed: str) -> str:
    """問いかけの言い回しを投稿ごとに変える（毎回同じ型だと機械的に見えるため）。同じ投稿なら毎回同じものを選ぶ。"""
    qs = THREADS_Q[key]
    return qs[sum(seed.encode("utf-8")) % len(qs)]


def fit_threads(lines: list[str], tail: list[str]) -> str:
    """本文（lines）を下から削って上限に収める。tail（問いかけ・注記・タグ）は残す。"""
    body = [x for x in lines if x]
    while True:
        t = "\n".join(body + [""] + tail)
        if len(t) <= THREADS_MAX or len(body) <= 2:
            return t[:THREADS_MAX]
        body = body[:-1]


def threads_text(date: str, c: dict) -> str:
    kind, seed = c["kind"], c["id"]
    note = "※予想は情報提供です。馬券は20歳から。"
    if kind == "summary":
        rs = c["rs"]
        done = [p["_score"] for p in rs if p["_score"]]
        st, rt = sum(s["stake"] for s in done), sum(s["return"] for s in done)
        hit = sum(1 for s in done if _is_hit(s))
        venues = "・".join(sorted({venue(p) for p in rs}))
        lines = [f"{fmt_md(date)}のAI予想、全{len(done)}レースの成績です（{venues}）。",
                 f"的中{hit}レース、回収率{100 * rt / st:.1f}%、収支{rt - st:+,}円。" if st else "",
                 "外れたレースも含めて全部載せています（各点100円）。", f"累計の回収率は{ledger_roi()}。"]
        return fit_threads(lines, [pick_q("summary", seed), "#競馬予想"])
    if kind in ("gensen", "picks"):
        lines = ["今日、AIが「◎が勝つ確率50%以上」と見ているレースです。" if kind == "gensen" else "今日、AIの予想で的中しやすいと見ているレースです。"]
        for p in c["ps"]:
            hon = p["marks"]["◎"]
            lines.append(f"{p['_race'].get('post_time') or ''} {venue(p)}{rno(p)}R ◎{hon}{horse(p, hon)}")
        return fit_threads(lines, [pick_q("gensen", seed), note, "#競馬予想"])
    p, sc, g = c["p"], c["p"]["_score"], c["p"]["_grade"]
    name = rname(p) or f"{venue(p)}{rno(p)}R"
    head = name + (f"（{g}）" if g and g not in name else "")
    tag = "#" + (re.sub(r"[()（）・\s'’.&]", "", rname(p)) if g and rname(p) else "競馬予想")
    hon = (p.get("marks") or {}).get("◎")
    if kind == "grade_pre":
        pt = p["_race"].get("post_time") or ""
        when = f"明日{fmt_md(date)} {pt}発走" if c.get("eve") else f"今日{pt}発走"
        summ = nfkc(p.get("summary") or "")
        lines = [f"{head}、AIの本命は◎{hon}{horse(p, hon)}です。", f"{venue(p)}{rno(p)}R・{when}", marks_line(p), f"自信度{p.get('confidence')}",
                 summ[:120] + ("…" if len(summ) > 120 else "")]
        return fit_threads(lines, [pick_q("grade_pre", seed), note, tag])
    win = _is_hit(sc)
    if win:
        lines = [f"{head}、AI予想は的中でした。", marks_line(p)] + hits_line(sc) + [f"投資{sc['stake']:,}円→払戻{sc['return']:,}円（回収率{100 * sc['return'] / sc['stake']:.0f}%）"]
        q = pick_q("hit" if kind == "hit" else "grade_res_hit", seed)
    else:
        top = "-".join(str(x) for x in (sc.get("top3") or []) if x is not None)
        lines = [f"{head}、AI予想は外れました。", marks_line(p), f"結果は{top}。投資{sc['stake']:,}円が戻らず。", "外れも隠さず全部載せています。"]
        q = pick_q("grade_res_miss", seed)
    return fit_threads(lines, [q, tag])


# ---------------- 投稿の候補 ----------------
# フォロワーが少ないうちに小さな的中を大量に流すとスパム扱いされやすいので、個別の的中投稿は大きなものだけにする（2026-11-10）
HIT_MULT = 3            # 払戻が購入額の3倍以上
HIT_MIN_PROFIT = 300    # かつ300円以上のプラス
GENSEN_WINDOW = ("09:30", "14:30")  # 「今日の厳選レース」を出す時間帯（当日昼の回の予想が出そろう12:20過ぎを含める）
PICKS_FALLBACK_FROM = "13:00"       # 厳選レースが無い日に「今日の勝負レース」を出すのはこの時刻以降（昼の予想が出る前に出さない）
HIT_MAX_PER_DAY = 3     # 1日3件まで（払戻の大きい順）


def candidates(date: str) -> list[dict]:
    rs = races_of(date)
    t = now()
    out = []
    for p in rs:
        sc, g = p["_score"], p["_grade"]
        if p.get("confidence") == "見送り":
            continue
        if g:
            pd = post_dt(date, p)
            if pd and timedelta(minutes=10) <= pd - t <= timedelta(minutes=120) and not sc:
                out.append({"id": f"pre-{p['race_id']}", "kind": "grade_pre", "p": p})
            # 前日夜（19時以降）に、翌日の重賞の予想を1回だけ（検索・SNSの需要が前日から高まるため）
            if pd and pd.date() - t.date() == timedelta(days=1) and t.hour >= 19 and not sc:
                out.append({"id": f"eve-{p['race_id']}", "kind": "grade_pre", "p": p, "eve": True})
            if sc and sc["stake"]:
                out.append({"id": f"res-{p['race_id']}", "kind": "grade_res", "p": p})
        elif sc and sc["stake"] and sc["return"] >= HIT_MULT * sc["stake"] and sc["return"] - sc["stake"] >= HIT_MIN_PROFIT:
            out.append({"id": f"hit-{p['race_id']}", "kind": "hit", "p": p, "ret": sc["return"]})
    # 昼の投稿（1日1回）：9:30〜14:30に「今日の厳選レース」（自信度A＝◎の補正勝率50%以上。その時点のオッズで決まったもの）。
    # 厳選レースの大半は当日昼の回（12:11〜12:20）で予想されるので、窓を14:30まで広げた（2026-11-15。11:30までの窓では
    # 11/11〜15の5日間、厳選レースがまだ無く投稿できていなかった）。厳選が無ければ13:00以降に従来の「今日の勝負レース」。
    if t.strftime("%Y%m%d") == date and GENSEN_WINDOW[0] <= t.strftime("%H:%M") <= GENSEN_WINDOW[1]:
        gs = gensen_races(date, rs, t)
        if gs:
            out.append({"id": f"picks-{date}", "kind": "gensen", "ps": gs})
        elif t.strftime("%H:%M") >= PICKS_FALLBACK_FROM:
            from build import picks
            ps = [p for p in picks(rs) if not p["_score"]]
            if len(ps) >= 2:
                out.append({"id": f"picks-{date}", "kind": "picks", "ps": ps})
    # 見送りと買い目0点（印だけ）のレースは購入していないので、日計の的中率の分母に入れない
    bet = [p for p in rs if p.get("confidence") != "見送り" and p.get("bets")]
    done = [p for p in bet if p["_score"]]
    if bet and done and (len(done) == len(bet) or t.strftime("%Y%m%d") > date or t.strftime("%H:%M") >= "21:40"):
        out.append({"id": f"sum-{date}", "kind": "summary", "rs": bet})
    return out


def gensen_races(date: str, rs: list[dict], t: datetime) -> list[dict]:
    """これから発走する厳選レース（自信度A・オッズ込みの補正勝率で決まったもの）を発走順に。"""
    out = []
    for p in rs:
        pd = post_dt(date, p)
        b = p.get("blend") or {}
        if (p.get("confidence") == "A" and b.get("kind") == "オッズ込み" and not p["_score"]
                and pd and pd - t >= timedelta(minutes=20)):
            out.append(p)
    return sorted(out, key=lambda p: p["_race"].get("post_time") or "99")[:8]


def gensen_result_text(date: str, rs: list[dict]) -> str:
    """夜の全成績のスレッド（返信）用：その日の厳選レースの結果。"""
    a = [p for p in rs if p.get("confidence") == "A" and p["_score"] and p["_score"].get("stake")]
    if not a:
        return ""
    st, rt = sum(p["_score"]["stake"] for p in a), sum(p["_score"]["return"] for p in a)
    hit = sum(1 for p in a if _is_hit(p["_score"]))
    head = f"【{fmt_md(date)} 厳選レース（自信度A）の結果】{len(a)}レース 的中{hit}・回収率{100 * rt / st:.0f}%"
    lines = []
    for p in sorted(a, key=lambda q: q["_race"].get("post_time") or ""):
        hon = (p.get("marks") or {}).get("◎")
        fin = p["_score"].get("honmei_finish") or "-"
        lines.append(f"{venue(p)}{rno(p)}R ◎{hon}{horse(p, hon)} {fin}着" + (f" 払戻{p['_score']['return']:,}円" if p["_score"]["return"] else ""))
    body = head
    for ln in lines:
        if x_len(body + "\n" + ln + "\n※各100円・外れも含む") > 280:
            break
        body += "\n" + ln
    return body + "\n※各100円・外れも含む"


# ---------------- 文面 ----------------
def x_len(s: str) -> int:
    """X の文字数（全角は2、URLは23）。"""
    s2 = re.sub(r"https?://\S+", "x" * 23, s)
    return sum(1 if (ord(c) <= 0x10FF or 0x2000 <= ord(c) <= 0x200D or 0x2010 <= ord(c) <= 0x201F or 0x2032 <= ord(c) <= 0x2037) else 2 for c in s2)


# X の投稿の締めの1行（URLを入れない投稿に付ける。2026-12-20 運営者の判断「URLなしで1行足す」）
X_ASK = "みなさんの本命はどの馬ですか？"  # 発走前の重賞の予想だけ（返信は、Xがおすすめに出すかを決めるときに、いいねより重く見る。2027-01-01）
X_FOOT = "外れも含む全成績はプロフィールのリンクから。馬券は20歳から。"


def fit_x(lines: list[str], tags: list[str], url: str | None, foot: str | None = None) -> str:
    tail = (["", url] if url else [])
    body = list(lines)
    while True:
        t = "\n".join(body + ([foot] if foot else []) + ([" ".join(tags)] if tags else []) + tail)
        if x_len(t) <= 280:
            return t
        if len(body) > 3:  # まず本文の補足（短評など）を削り、ハッシュタグは残す
            body = body[:-1]
        elif tags:
            tags = tags[:-1]
        elif len(body) > 1:
            body = body[:-1]
        else:
            return t[:100]


def marks_line(p) -> str:
    m = p.get("marks", {})
    return "　".join(f"{k}{m[k]}{horse(p, m[k])}" for k in ("◎", "〇", "▲") if m.get(k) is not None)


def hits_line(sc) -> list[str]:
    out = []
    for h in sc.get("hits", [])[:3]:
        parts = h.split()
        if len(parts) >= 3:
            out.append(f"{parts[0]} {parts[1]}　{int(parts[2].rstrip('円')):,}円" if parts[2].rstrip("円").isdigit() else h)
    return out


def texts(date: str, c: dict, cfg: dict) -> dict:
    kind = c["kind"]
    if kind == "summary":
        rs = c["rs"]
        done = [p["_score"] for p in rs if p["_score"]]
        st, rt = sum(s["stake"] for s in done), sum(s["return"] for s in done)
        hit = sum(1 for s in done if _is_hit(s))
        plus = sum(1 for s in done if s["return"] > s["stake"])
        best = max((p for p in rs if p["_score"]), key=lambda p: p["_score"]["return"] - p["_score"]["stake"], default=None)
        venues = "・".join(sorted({venue(p) for p in rs}))
        lines = [f"【{fmt_md(date)} AI予想の全成績】", f"{venues}の{len(done)}レース",
                 f"的中{hit}（うちプラス{plus}）／当日回収率{100 * rt / st:.1f}%" if st else "",
                 f"収支{rt - st:+,}円（各点100円・外れも含む）"]
        if best and best["_score"]["return"] > best["_score"]["stake"]:
            lines.append(f"最高：{venue(best)}{rno(best)}R 払戻{best['_score']['return']:,}円")
        lines.append(f"累計回収率{ledger_roi()}")
        lines = [x for x in lines if x]
        jra = any(str(p["race_id"]).startswith("jra_") for p in rs)
        local = any(not str(p["race_id"]).startswith("jra_") for p in rs)
        tags = ["#競馬予想"] + (["#中央競馬"] if jra else []) + (["#地方競馬"] if local else []) + ["#AI予想", "#回収率"]
        url = BASE_URL + f"/{date[:4]}/{date[4:6]}/{date[6:8]}/"
    elif kind == "gensen":
        lines = [f"【{fmt_md(date)} 今日の厳選レース】"]
        for p in c["ps"]:
            hon = p["marks"]["◎"]
            b = p.get("blend") or {}
            od = next((h.get("odds") for h in p["_race"].get("horses", []) or [] if h.get("number") == hon), None)
            ex = f"（補正勝率{b.get('honmei_pct'):.0f}%" + (f"・単勝{float(od):.1f}倍" if od else "") + "）" if b.get("honmei_pct") is not None else ""
            lines.append(f"{p['_race'].get('post_time') or ''} {venue(p)}{rno(p)}R ◎{hon}{horse(p, hon)}{ex}")
        lines.append(f"AIの◎が勝つ確率50%以上のレース。{kaime_txt(date)}（発走前のオッズで変わることあり）")
        tags = ["#競馬予想", "#AI予想", "#厳選レース"]
        url = BASE_URL + f"/{date[:4]}/{date[4:6]}/{date[6:8]}/"
    elif kind == "picks":
        from build import honmei_value
        lines = [f"【{fmt_md(date)} 今日の勝負レース】"]
        for p in c["ps"]:
            hon = p["marks"]["◎"]
            wp, od, val = honmei_value(p)
            pt = p["_race"].get("post_time") or ""
            ex = f"（勝率{wp:.0f}%×単勝{od:.1f}倍）" if wp is not None and od else ""
            lines.append(f"{pt} {venue(p)}{rno(p)}R ◎{hon}{horse(p, hon)}{ex}")
        lines.append("的中しやすい順（自信度・◎の人気・中央を優先）。全レースの印・買い目はサイトで")
        tags = ["#競馬予想", "#AI予想", "#今日の勝負レース"]
        url = BASE_URL + f"/{date[:4]}/{date[4:6]}/{date[6:8]}/"
    else:
        p, sc = c["p"], c["p"]["_score"]
        g = c["p"]["_grade"]
        head = f"{venue(p)}{rno(p)}R {rname(p)}" + (f"（{g}）" if g and g not in rname(p) else "")
        if kind == "grade_pre" and c.get("eve"):
            pt = p["_race"].get("post_time") or ""
            lines = [f"【明日の重賞AI予想】{head}", marks_line(p).replace("　", "\n"), f"{fmt_md(date)} {pt}発走・自信度{p.get('confidence')}（前日版・当日オッズで最終更新）"]
            summ = nfkc(p.get("summary") or "")
            if summ:
                lines.append(summ[:60] + ("…" if len(summ) > 60 else ""))
        elif kind == "grade_pre":
            pt = p["_race"].get("post_time") or ""
            lines = [f"【重賞AI予想・当日版】{head}", marks_line(p).replace("　", "\n"), f"{fmt_md(date)} {pt}発走・自信度{p.get('confidence')}"]
            summ = nfkc(p.get("summary") or "")
            if summ:
                lines.append(summ[:60] + ("…" if len(summ) > 60 else ""))
        else:
            win = _is_hit(sc)
            lines = [(f"【的中】" if win else "【結果】") + head, marks_line(p)]
            if win:
                lines += hits_line(sc)
                lines.append(f"投資{sc['stake']:,}円→払戻{sc['return']:,}円（回収率{100 * sc['return'] / sc['stake']:.1f}%）")
            else:
                top = "-".join(str(x) for x in (sc.get("top3") or []) if x is not None)
                lines.append(f"結果{top}　不的中（投資{sc['stake']:,}円）")
        tags = ["#競馬予想", f"#{venue(p)}競馬", "#AI予想"] + (["#重賞"] if g else ["#的中"])
        if g:  # レース名のハッシュタグ（#天皇賞秋 など。検索から見られる）
            rt = re.sub(r"[()（）・\s'’]", "", rname(p))
            if rt:
                tags = [f"#{rt}"] + tags
        url = race_url(date, p)
    mode = cfg.get("x_url", "none")
    with_url = (mode == "all" or (mode == "graded" and kind.startswith("grade"))
                or (mode == "key" and (kind.startswith("grade") or kind in ("picks", "gensen", "summary"))))
    x_url = url if with_url else None
    # X のタグは2つまで（2026-12-24。5つ付けていた投稿は広がらず、X もタグの付けすぎを勧めていない）。Instagram は今までどおり
    foot = (X_ASK + "\n" if kind == "grade_pre" else "") + X_FOOT
    x = fit_x(lines, tags[:2], x_url, None if x_url else foot)
    if not x_url and foot != X_FOOT and "#" not in x:  # 長いレース名で問いかけがタグを押し出すときは、問いかけをやめる
        x = fit_x(lines, tags[:2], x_url, X_FOOT)
    ig_lbl = "この日の全レースの予想と成績" if kind in ("summary", "picks", "gensen") else "このレースの全頭評価と買い目"
    ig = ("\n".join(lines) + f"\n\n{ig_lbl} → {url.replace('https://', '')}\n外れも含めた全レースの予想と成績はプロフィールのリンクから。\n※予想は情報提供です。馬券は20歳から。\n\n"
          + " ".join(tags + ["#競馬", "#競馬全頭ログ"]))
    return {"x": x, "instagram": ig, "url": url}


# ---------------- 画像の中身 ----------------
def kaime_txt(date: str, short: bool = False) -> str:
    """その日の買い目の決まりの説明（12/26から自信度A・Bは3連複・Cはワイド、12/12〜12/25はワイド◎-〇の1点、それより前は◎の単勝か複勝1点）。short は画像のカード用。"""
    rule = BT.rule_for(date)
    if rule == "mix":
        return ("買い目は3連複◎→〇▲→〇▲△" if short  # 画像のカードは厳選（自信度A）だけに使う
                else "買い目は自信度A・Bが3連複◎→〇▲→〇▲△、Cがワイド◎-〇の1点。AIと人気の見立てが割れたレースは買わない")
    if rule == "tanpuku":
        return "買い目は◎の単勝か複勝1点"
    return "買い目はワイド◎-〇の1点" + ("" if short else "。AIと人気の見立てが割れたレースは買わない")


def card(date: str, c: dict) -> dict:
    kind = c["kind"]
    md = f"{int(date[:4])}.{int(date[4:6])}.{int(date[6:8])}"
    if kind == "summary":
        rs = c["rs"]
        done = [p["_score"] for p in rs if p["_score"]]
        st, rt = sum(s["stake"] for s in done), sum(s["return"] for s in done)
        hit = sum(1 for s in done if _is_hit(s))
        plus = sum(1 for s in done if s["return"] > s["stake"])
        by_v = {}
        for p in rs:
            if p["_score"]:
                v = by_v.setdefault(venue(p), [0, 0, 0])
                v[0] += 1; v[1] += p["_score"]["stake"]; v[2] += p["_score"]["return"]
        rows = [f"{v}　{n}R　回収率{100 * r / s:.1f}%" for v, (n, s, r) in sorted(by_v.items(), key=lambda kv: -kv[1][0]) if s]
        return {"kind": kind, "label": "本日の全成績", "date": md, "head": f"{len(done)}レース 的中{hit}（プラス{plus}）",
                "sub": "外れも含む全予想・各点100円で集計", "rows": rows, "big": f"{100 * rt / st:.1f}%" if st else "―",
                "big_label": "当日回収率", "foot": f"収支{rt - st:+,}円　累計回収率{ledger_roi()}"}
    if kind == "gensen":
        lines, rows = [], []
        for p in c["ps"]:
            hon = p["marks"]["◎"]
            b = p.get("blend") or {}
            od = next((h.get("odds") for h in p["_race"].get("horses", []) or [] if h.get("number") == hon), None)
            lines.append(("◎", f"{venue(p)}{rno(p)}R {hon} {horse(p, hon)}"))
            rows.append(f"{p['_race'].get('post_time') or ''}発走" + (f"　補正勝率{b['honmei_pct']:.0f}%" if b.get("honmei_pct") is not None else "")
                        + (f"・単勝{float(od):.1f}倍" if od else ""))
        return {"kind": "grade_pre", "label": "今日の厳選レース", "date": md, "head": f"AIの◎が勝つ確率50%以上の{len(lines)}レース",
                "sub": f"{kaime_txt(date, short=True)}（投稿時点のオッズ）", "lines": lines[:6], "rows": rows[:6]}
    if kind == "picks":
        from build import honmei_value
        lines, rows = [], []
        for p in c["ps"]:
            hon = p["marks"]["◎"]
            wp, od, val = honmei_value(p)
            lines.append(("◎", f"{venue(p)}{rno(p)}R {hon} {horse(p, hon)}"))
            rows.append(f"{p['_race'].get('post_time') or ''}発走　自信度{p.get('confidence')}" + (f"　{'補正勝率' if p.get('blend') else '想定勝率'}{wp:.0f}%・単勝{od:.1f}倍" if wp is not None and od else ""))
        return {"kind": "grade_pre", "label": "今日の勝負レース", "date": md, "head": f"AIの◎ 的中しやすい{len(lines)}レース",
                "sub": "自信度・◎の人気・中央を優先（投稿時点のオッズ）", "lines": lines, "rows": rows}
    p = c["p"]
    sc, g = p["_score"], p["_grade"]
    m = p.get("marks", {})
    lines = [(k, f"{m[k]} {horse(p, m[k])}") for k in ("◎", "〇", "▲") if m.get(k) is not None]
    head = f"{venue(p)}{rno(p)}R {rname(p)}" + (f"（{g}）" if g and g not in rname(p) else "")
    r = p["_race"]
    sub = "・".join(x for x in [f"{r['post_time']}発走" if r.get("post_time") else "",
                                f"{r.get('surface') or ''}{r.get('distance')}m" if r.get("distance") else "",
                                f"{r.get('field')}頭" if r.get("field") else "", f"自信度{p.get('confidence')}"] if x)
    if kind == "grade_pre":
        shown = {m[k] for k in ("◎", "〇", "▲") if m.get(k) is not None}
        rest = sorted([h for h in p.get("horses", []) if h.get("score") is not None and h.get("number") not in shown], key=lambda h: -h["score"])[:5]
        lst = ["続く馬（AIの評価点の順）"] + [f"{h['number']} {horse(p, h['number'])}　{h['score']}点" for h in rest] if rest else []
        return {"list": lst, "kind": kind, "label": "明日の重賞AI予想" if c.get("eve") else "重賞AI予想", "date": md, "head": head, "sub": sub, "lines": lines,
                "rows": [f"買い目 {len(p.get('bets', []))}点（各100円）"]}
    win = _is_hit(sc)
    top = "-".join(str(x) for x in (sc.get("top3") or []) if x is not None)
    return {"kind": "hit" if win else kind, "label": "的中" if win else "結果", "date": md, "head": head,
            "sub": f"1〜3着 {top}　◎は{sc.get('honmei_finish') or '-'}着", "lines": lines, "rows": hits_line(sc),
            "big": f"{100 * sc['return'] / sc['stake']:.1f}%", "big_label": "このレースの回収率",
            "foot": f"投資{sc['stake']:,}円 → 払戻{sc['return']:,}円"}


# ---------------- 状態 ----------------
def state_path(date: str) -> Path:
    return SOCIAL / date / "posts.json"


def load_state(date: str) -> dict:
    return load(state_path(date), {"date": date, "posts": {}}) or {"date": date, "posts": {}}


def save_state(date: str, st: dict) -> None:
    if not st.get("posts") and not state_path(date).exists():
        return  # 投稿が無い日はファイルを作らない
    state_path(date).parent.mkdir(parents=True, exist_ok=True)
    state_path(date).write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


def ascii_name(pid: str) -> str:
    """画像ファイル名は英数字だけにする（URLに日本語があるとInstagramが画像を取得できない）。"""
    from build import VENUE_SLUG
    for k, v in sorted(VENUE_SLUG.items(), key=lambda kv: -len(kv[0])):
        pid = pid.replace(k, v)
    return re.sub(r"[^0-9A-Za-z_-]", "_", pid)


def review_text(p: dict) -> str:
    """重賞の結果の振り返り（結果の投稿への返信に1件）：1〜3着の馬をAIが何番手に見ていたかと、◎の着順。外れてもそのまま出す（2026-12-24）。"""
    hs = sorted([h for h in p.get("horses", []) if h.get("score") is not None], key=lambda h: -h["score"])
    sc = p.get("_score") or {}
    top = [n for n in (sc.get("top3") or []) if n is not None]
    by = {h["number"]: h["score"] for h in hs}
    if not hs or len(top) < 3:
        return ""
    lines = [f"【振り返り】{rname(p)}　AIは上位3頭をどう見ていたか"]
    for pos, n in enumerate(top[:3], 1):
        # 同じ点の馬は同じ順位にする
        seen = f"評価{1 + sum(1 for v in by.values() if v > by[n])}番手（{by[n]}点）" if n in by else "評価なし"
        lines.append(f"{pos}着 {n} {horse(p, n)}　{seen}")
    hon, fin = (p.get("marks") or {}).get("◎"), str(sc.get("honmei_finish") or "")
    if hon is not None and fin:
        lines.append(f"◎{hon}{horse(p, hon)}は{fin}{'着' if fin.isdigit() else ''}")
    lines.append(f"{len(hs)}頭の評価は、レースのあとも書き換えずに残しています")
    while x_len("\n".join(lines)) > 280 and len(lines) > 4:
        lines.pop()
    return "\n".join(lines)


def thread_texts(date: str, c: dict) -> list[str]:
    """重賞予想のXスレッド（返信）用：評価点上位の要点を2〜3ツイートに。全成績には厳選レースの結果を1ツイート。"""
    if c["kind"] == "summary":
        t = gensen_result_text(date, c["rs"])
        return [t] if t else []
    if c["kind"] == "grade_res":
        t = review_text(c["p"])
        return [t] if t else []
    if c["kind"] != "grade_pre":
        return []
    p = c["p"]
    hs = sorted([h for h in p.get("horses", []) if h.get("score") is not None], key=lambda h: -h["score"])[:6]
    mm = {}
    for k, v in p.get("marks", {}).items():
        for n in (v if isinstance(v, list) else [v]):
            if n is not None:
                mm[n] = k
    out, cur = [], f"【全頭評価の要点】{venue(p)}{rno(p)}R {rname(p)}（1/N）"
    for h in hs:
        line = f"\n{mm.get(h.get('number'), '')}{h.get('number')} {horse(p, h.get('number'))}　{h['score']}点" + (f"・勝率{h['win_pct']}%" if h.get("win_pct") is not None else "")
        cm = nfkc(h.get("comment") or "")
        if cm:
            line += f"\n{cm[:70]}{'…' if len(cm) > 70 else ''}"
        if x_len(cur + line) > 270:
            out.append(cur)
            cur = line.lstrip("\n")
        else:
            cur += line
    if cur:
        out.append(cur)
    out = out[:2]
    pace = nfkc(p.get("pace") or "")
    if pace:
        # X の文字数（全角=2）で 280 以内に収める。文字数の pace[:130] だと全角で約300になり 403 で弾かれる
        head, foot = "【展開】", "\n※予想は情報提供です。馬券は20歳から。"
        budget = 280 - x_len(head + foot)
        body = pace
        if x_len(body) > budget:
            while body and x_len(body + "…") > budget:
                body = body[:-1]
            body += "…"
        out.append(f"{head}{body}{foot}")
    out = out[:3]
    return [t.replace("（1/N）", f"（{i + 1}/{len(out)}）") if i == 0 else t for i, t in enumerate(out)]


def link_reply(c: dict, cfg: dict, url: str) -> list[str]:
    """URL付きの返信（スレッドの最後に1件）。config の x_reply_url に名前があるレースだけ
    （URL付きは1件約0.20ドルかかるので、運営者が了承した有馬記念・東京大賞典だけ。2026-12-24）。"""
    if c["kind"] not in ("grade_pre", "grade_res"):
        return []
    if not any(n in rname(c["p"]) for n in cfg.get("x_reply_url") or []):
        return []
    lead = "全頭の評価と買い目はこちら" if c["kind"] == "grade_pre" else "予想と結果の全部はこちら"
    return [f"{lead}\n{url}"]


def extra_cards(date: str, c: dict) -> list[dict]:
    """カルーセル用の2枚目以降（全成績の投稿だけ）：的中レース一覧と、明日の重賞。"""
    if c["kind"] != "summary":
        return []
    md = f"{int(date[:4])}.{int(date[4:6])}.{int(date[6:8])}"
    out = []
    hits = [p for p in c["rs"] if p["_score"] and _is_hit(p["_score"])]
    hits.sort(key=lambda p: -(p["_score"]["return"] - p["_score"]["stake"]))
    if hits:
        rows = [f"{venue(p)}{rno(p)}R　払戻{p['_score']['return']:,}円（{100 * p['_score']['return'] / p['_score']['stake']:.0f}%）" for p in hits[:11]]
        out.append({"kind": "hit", "label": "的中レース", "date": md, "head": f"的中{len(hits)}レース（払戻額順）",
                    "sub": "各点100円・外れも含めた全成績はサイトで", "list": rows})
    nd = (datetime.strptime(date, "%Y%m%d") + timedelta(days=1)).strftime("%Y%m%d")
    try:
        nxt = [p for p in races_of(nd) if p["_grade"] and p.get("confidence") != "見送り"]
    except Exception:  # noqa: BLE001
        nxt = []
    if nxt:
        p = sorted(nxt, key=lambda q: q["_race"].get("post_time") or "99")[0]
        cd = card(nd, {"kind": "grade_pre", "p": p, "eve": True})
        out.append(cd)
    return out


def prepare(date: str, cfg: dict) -> int:
    import social_img

    st = load_state(date)
    n = 0
    hits_made = sum(1 for e in st["posts"].values() if e.get("kind") == "hit")
    cands = sorted(candidates(date), key=lambda c: -(c.get("ret") or 0))  # 的中は払戻の大きい順に
    for c in cands:
        if c["id"] in st["posts"]:
            continue
        if c["kind"] == "hit":
            if hits_made >= HIT_MAX_PER_DAY:
                continue
            hits_made += 1
        img = SOCIAL / date / f"{ascii_name(c['id'])}.jpg"
        social_img.render(img, card(date, c))
        images = [f"/social/{date}/{ascii_name(c['id'])}.jpg"]
        for i, cd in enumerate(extra_cards(date, c), start=2):
            f2 = SOCIAL / date / f"{ascii_name(c['id'])}-{i}.jpg"
            social_img.render(f2, cd)
            images.append(f"/social/{date}/{f2.name}")
        t = texts(date, c, cfg)
        grade = (c.get("p") or {}).get("_grade") or ""  # 1レースの投稿だけ（厳選・全成績には無い）
        st["posts"][c["id"]] = {"kind": c["kind"], "grade": grade, "image": images[0], "images": images, "x_text": t["x"], "x_thread": thread_texts(date, c) + link_reply(c, cfg, t["url"]),
                                "ig_caption": t["instagram"], "url": t["url"], "created": now().strftime("%Y-%m-%d %H:%M"),
                                "x": "pending" if x_wanted(cfg, c["kind"], grade) else "off",
                                "instagram": "pending" if cfg.get("instagram", True) else "off"}
        if cfg.get("threads", False):  # Threads を使っていない間は何も書かない（過去の記録と同じ形のまま）
            ok = threads_wanted(cfg, c, st["posts"])
            st["posts"][c["id"]]["threads"] = "pending" if ok else "off"
            if ok:
                st["posts"][c["id"]]["threads_text"] = threads_text(date, c)
                st["posts"][c["id"]]["threads_link"] = c["kind"] in (cfg.get("threads_link_kinds") or [])
        n += 1
    save_state(date, st)
    return n


# ---------------- 投稿 ----------------
def has_x() -> bool:
    return all(os.environ.get(k) for k in ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET"))


def has_ig() -> bool:
    return all(os.environ.get(k) for k in ("IG_USER_ID", "IG_ACCESS_TOKEN"))


def has_threads() -> bool:
    return bool(os.environ.get("THREADS_ACCESS_TOKEN", "").strip())


THREADS_API = "https://graph.threads.net/v1.0"


_SECRET_ENV = ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET", "IG_ACCESS_TOKEN", "THREADS_ACCESS_TOKEN")
_SECRET_PARAM = re.compile(r"(?i)\b(access_token|client_secret|fb_exchange_token|appsecret_proof|oauth_[a-z_]+)=[^&\s'\"<>()]+")
_BEARER = re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._~+/%=-]+")


def safe_err(ex, limit: int | None = None) -> str:
    """例外の文から鍵を伏せる。保存（posts.json・status.json はリポジトリと /social/ に出る）や出力の前に必ず通す。

    requests は接続の失敗やタイムアウトのとき、例外の文に URL 全体（クエリの access_token=... を含む）を入れる。
    伏せてから limit 字に切る（先に切ると、途中で切れた鍵が残る）。
    """
    from urllib.parse import quote, quote_plus
    s = str(ex)
    for k in _SECRET_ENV:
        v = os.environ.get(k, "").strip()
        if len(v) >= 8:
            for form in {v, quote(v, safe=""), quote_plus(v)}:
                s = s.replace(form, "***")
    s = _SECRET_PARAM.sub(lambda m: m.group(1) + "=***", s)
    s = _BEARER.sub(lambda m: m.group(1) + " ***", s)
    return s if limit is None else s[:limit]


def _threads_err(r) -> str:
    try:
        return str((r.json() or {}).get("error", r.text))[:300]  # Threads側の理由をそのまま残す（鍵は含まれない）
    except Exception:  # noqa: BLE001
        return r.text[:300]


def post_threads(text: str, link: str | None = None) -> str:
    """文字だけの投稿を1件出す（下書きを作る→公開する、の2段階）。link を渡すとリンクのカードが付く。"""
    import requests

    tok = os.environ["THREADS_ACCESS_TOKEN"].strip()
    data = {"media_type": "TEXT", "text": text, "access_token": tok}
    if link:
        data["link_attachment"] = link
    r = requests.post(f"{THREADS_API}/me/threads", timeout=60, data=data)
    if not r.ok:
        raise RuntimeError(f"threads create {r.status_code}: {_threads_err(r)}")
    cid = r.json()["id"]
    for i in range(3):  # 作った直後は公開できないことがあるので、少し待ってやり直す
        time.sleep(3 + 5 * i)
        r = requests.post(f"{THREADS_API}/me/threads_publish", timeout=60, data={"creation_id": cid, "access_token": tok})
        if r.ok:
            return r.json()["id"]
    raise RuntimeError(f"threads publish {r.status_code}: {_threads_err(r)}")


def threads_refresh(out: Path) -> dict:
    """鍵（60日で切れる）を延長し、新しい鍵を out に書く。中身は表示しない。戻り値は期限の日付だけ。"""
    import requests

    try:
        r = requests.get("https://graph.threads.net/refresh_access_token", timeout=30,
                         params={"grant_type": "th_refresh_token", "access_token": os.environ["THREADS_ACCESS_TOKEN"].strip()})
    except requests.RequestException as ex:  # 例外の文には URL（鍵つき）が入る。伏せた文だけを上へ渡す（失敗で終わるのは同じ）
        raise RuntimeError(safe_err(ex, 300)) from None
    if not r.ok:
        return {"error": f"{r.status_code}: {_threads_err(r)}"}
    j = r.json()
    out.write_text(j["access_token"], encoding="utf-8")
    return {"expires": (now() + timedelta(seconds=int(j.get("expires_in") or 0))).strftime("%Y%m%d")}


THREADS_STOP_AFTER = 3  # 続けてこの回数失敗したら送るのをやめる（止められているのに送り続けて印象を悪くしない）


def _x_auth():
    from requests_oauthlib import OAuth1
    return OAuth1(os.environ["X_API_KEY"], os.environ["X_API_SECRET"], os.environ["X_ACCESS_TOKEN"], os.environ["X_ACCESS_SECRET"])


def post_x(text: str, image: Path, more: list[Path] | None = None) -> str:
    import requests

    auth = _x_auth()
    mids = []
    for im in [image] + list(more or [])[:3]:
        with im.open("rb") as f:
            r = requests.post("https://api.x.com/2/media/upload", auth=auth, timeout=60,
                              files={"media": (im.name, f, "image/jpeg")}, data={"media_category": "tweet_image"})
        r.raise_for_status()
        mids.append((r.json().get("data") or {}).get("id") or r.json().get("media_id_string"))
    r = requests.post("https://api.x.com/2/tweets", auth=auth, timeout=60, json={"text": text, "media": {"media_ids": mids}})
    r.raise_for_status()
    return r.json()["data"]["id"]


def post_x_reply(text: str, reply_to: str) -> str:
    import requests

    r = requests.post("https://api.x.com/2/tweets", auth=_x_auth(), timeout=60, json={"text": text, "reply": {"in_reply_to_tweet_id": reply_to}})
    r.raise_for_status()
    return r.json()["data"]["id"]


def ig_accounts(tok: str) -> list[dict]:
    """トークンから投稿できるInstagramアカウント（id・ユーザー名）を調べる。IDは秘密情報ではない。"""
    import requests

    out = []
    if tok.startswith("IG"):
        r = requests.get("https://graph.instagram.com/v23.0/me", timeout=30, params={"fields": "user_id,username", "access_token": tok})
        if r.ok:
            j = r.json()
            out.append({"id": str(j.get("user_id") or j.get("id")), "username": j.get("username")})
        return out
    base = "https://graph.facebook.com/v23.0"
    r = requests.get(f"{base}/me/accounts", timeout=30, params={"fields": "instagram_business_account{id,username}", "access_token": tok})
    if r.ok:
        for pg in r.json().get("data", []):
            a = pg.get("instagram_business_account")
            if a:
                out.append({"id": str(a["id"]), "username": a.get("username")})
    if not out:  # システムユーザートークン：ビジネスポートフォリオ経由でIGアカウントをたどる
        PROBE.clear()
        bids = set(filter(None, [os.environ.get("META_BUSINESS_ID", "").strip()]))
        r = requests.get(f"{base}/me/businesses", timeout=30, params={"fields": "id,name", "access_token": tok})
        PROBE.append(f"me/businesses {r.status_code}")
        if r.ok:
            bids |= {b["id"] for b in r.json().get("data", [])}
        for b in sorted(bids):
            for ep in ("owned_instagram_accounts", "instagram_business_accounts", "instagram_accounts"):
                r = requests.get(f"{base}/{b}/{ep}", timeout=30, params={"fields": "id,username", "access_token": tok})
                PROBE.append(f"{ep} {r.status_code}" + ("" if r.ok else " " + str((r.json().get("error") or {}).get("message", ""))[:80]))
                if r.ok:
                    for x in r.json().get("data", []):
                        if x.get("id") and {"id": str(x["id"]), "username": x.get("username")} not in out:
                            out.append({"id": str(x["id"]), "username": x.get("username")})
            if out:
                break
    return out


PROBE: list[str] = []


def ig_user_id(tok: str) -> str:
    uid = str((load(SOCIAL / "config.json", {}) or {}).get("ig_user_id") or "").strip()  # IDは秘密ではないので設定ファイルを優先
    if not (uid.isdigit() and len(uid) >= 10):
        uid = os.environ.get("IG_USER_ID", "").strip()
    if uid.isdigit() and len(uid) >= 10:
        return uid
    accs = ig_accounts(tok)
    if accs:
        return accs[0]["id"]
    return uid


def _ig_wait(base: str, cid: str, tok: str) -> None:
    import requests
    for _ in range(10):  # 取り込み完了を待つ
        s = requests.get(f"{base}/{cid}", timeout=30, params={"fields": "status_code", "access_token": tok}).json()
        if s.get("status_code") in ("FINISHED", None):
            return
        if s.get("status_code") == "ERROR":
            raise RuntimeError(f"instagram container error: {s}")
        time.sleep(6)


def post_ig(caption: str, image_url: str, more: list[str] | None = None) -> str:
    import requests

    tok = os.environ["IG_ACCESS_TOKEN"].strip()
    uid = ig_user_id(tok)
    # Instagramログインのトークン（IGで始まる）は graph.instagram.com、
    # Facebook／統合ログインのトークン（EAAで始まる）は graph.facebook.com を使う
    base = "https://graph.instagram.com/v23.0" if tok.startswith("IG") else "https://graph.facebook.com/v23.0"
    urls = [image_url] + list(more or [])
    if len(urls) >= 2:  # カルーセル（複数枚）
        kids = []
        for u in urls[:10]:
            r = requests.post(f"{base}/{uid}/media", timeout=60, data={"image_url": u, "is_carousel_item": "true", "access_token": tok})
            if not r.ok:
                raise RuntimeError(f"item {r.status_code}: {str((r.json() if r.content else {}).get('error', r.text))[:400]}")
            kids.append(r.json()["id"])
        for k in kids:
            _ig_wait(base, k, tok)
        r = requests.post(f"{base}/{uid}/media", timeout=60, data={"media_type": "CAROUSEL", "children": ",".join(kids), "caption": caption, "access_token": tok})
        if not r.ok:
            raise RuntimeError(f"carousel {r.status_code}: {str((r.json() if r.content else {}).get('error', r.text))[:400]}")
        cid = r.json()["id"]
    else:
        r = requests.post(f"{base}/{uid}/media", timeout=60, data={"image_url": image_url, "caption": caption, "access_token": tok})
        if not r.ok:  # Instagram側の理由をそのまま残す（トークンは含まれない）
            raise RuntimeError(f"media {r.status_code}: {str((r.json() if r.content else {}).get('error', r.text))[:400]}")
        cid = r.json()["id"]
    _ig_wait(base, cid, tok)
    r = requests.post(f"{base}/{uid}/media_publish", timeout=60, data={"creation_id": cid, "access_token": tok})
    if not r.ok:
        raise RuntimeError(f"publish {r.status_code}: {str((r.json() if r.content else {}).get('error', r.text))[:400]}")
    return r.json()["id"]


def live(url: str) -> bool:
    import requests
    try:
        return requests.head(url, timeout=20, allow_redirects=True).status_code == 200
    except Exception:  # noqa: BLE001
        return False


TH: dict = {}  # Threads の連続失敗回数（publish が更新し、最後に status.json へ書く）


def publish(date: str, dry: bool = False, only: str = "") -> int:
    st = load_state(date)
    n = 0
    # Instagram側でAPIが止められている間は送らない（失敗を重ねない）。毎回の確認で解除されたら自動で再開する
    cfg_ = load(SOCIAL / "config.json", {}) or {}
    ig_on = cfg_.get("instagram", True)
    # 設定を変える前に作った下書きも、対象外のものは X に出さない（x_wanted で種類と範囲を確かめる）
    TH["fail_streak"] = int((load(SOCIAL / "status.json", {}) or {}).get("threads_fail_streak") or 0)
    th_paused = TH["fail_streak"] >= THREADS_STOP_AFTER
    ig_blocked = (not only) and "API access blocked" in " ".join((load(SOCIAL / "status.json", {}) or {}).get("ig_probe") or [])  # 投稿IDを指定した手動テストでは送る
    for pid, e in st["posts"].items():
        if only and pid != only:
            continue
        todo = [k for k in ("x", "instagram", "threads") if e.get(k) in ("pending", "draft")]
        if not todo:
            continue
        img_url = BASE_URL + e["image"]
        try:
            age = now() - datetime.strptime(e["created"], "%Y-%m-%d %H:%M").replace(tzinfo=JST)
        except Exception:  # noqa: BLE001
            age = timedelta(0)
        if age > timedelta(hours=6):
            continue  # 古い下書きは出さない（鍵を設定した直後に過去分がまとめて出ないように）
        imgs = e.get("images") or [e["image"]]
        imgs_live = dry or all(live(BASE_URL + u) for u in imgs)
        for k in todo:
            if k != "threads" and not imgs_live:
                continue  # 画像がまだサイトに出ていない（次の公開後に出す）。Threads は文字だけなので待たない
            if k == "threads":
                if not cfg_.get("threads", False) and not only:
                    e[k] = "off"
                    continue
                if th_paused and not only and not dry:
                    e["threads_wait"] = "続けて失敗したため停止中（social/status.json の threads_fail_streak を消すと再開）"
                    continue
                if e.get("kind") != "summary" and not only:  # 1日の上限（全成績は数えない）
                    cnt = sum(1 for e2 in st["posts"].values() if e2.get("threads") == "posted" and e2.get("kind") != "summary")
                    if cnt >= int(cfg_.get("threads_max_per_day") or 99):
                        e[k] = "off"
                        e["threads_skip"] = "1日の上限"
                        continue
            if k == "instagram" and not ig_on and not only:
                e[k] = "off"
                continue
            if k == "x" and not x_wanted(cfg_, e.get("kind"), e.get("grade")) and not only:
                e[k] = "off"
                continue
            if k == "instagram" and ig_blocked and not dry:
                e["instagram_wait"] = "Instagram側でAPIが止められているため待機"
                continue
            ok = has_x() if k == "x" else has_ig() if k == "instagram" else has_threads()
            if dry or not ok:
                e[k] = "draft"
                continue
            try:
                if k == "x":
                    e["x_id"] = post_x(e["x_text"], ROOT / imgs[0].lstrip("/"), [ROOT / u.lstrip("/") for u in imgs[1:]])
                elif k == "threads":
                    e["threads_id"] = post_threads(e["threads_text"], e["url"] if e.get("threads_link") else None)
                    TH["fail_streak"] = 0
                else:
                    e["instagram_id"] = post_ig(e["ig_caption"], BASE_URL + imgs[0], [BASE_URL + u for u in imgs[1:]])
                e[k] = "posted"
                e[f"{k}_at"] = now().strftime("%Y-%m-%d %H:%M")
                n += 1
                if k == "x" and e.get("x_thread") and not e.get("x_thread_ids"):
                    ids, prev = [], e["x_id"]
                    for t_ in e["x_thread"]:
                        try:
                            prev = post_x_reply(t_, prev)
                            ids.append(prev)
                        except Exception as ex2:  # noqa: BLE001
                            e["x_thread_error"] = safe_err(ex2, 200)
                            break
                    e["x_thread_ids"] = ids
            except Exception as ex:  # noqa: BLE001
                if k == "threads":
                    TH["fail_streak"] = TH.get("fail_streak", 0) + 1
                    th_paused = TH["fail_streak"] >= THREADS_STOP_AFTER
                e[f"{k}_error"] = safe_err(ex, 300)
                e[f"{k}_tries"] = e.get(f"{k}_tries", 0) + 1
                if e[f"{k}_tries"] >= 3:
                    e[k] = "failed"
                print(f"{pid} {k} error: {safe_err(ex)}")
    save_state(date, st)
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=now().strftime("%Y%m%d"))
    ap.add_argument("--prepare-only", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", default="", help="この投稿IDだけ出す（手動テスト用。準備はしない）")
    ap.add_argument("--threads-refresh", default="", help="Threadsの鍵を延長し、新しい鍵をこのファイルに書く（中身は表示しない）")
    a = ap.parse_args()
    cfg = load(SOCIAL / "config.json", {}) or {}
    if a.threads_refresh:
        res = threads_refresh(Path(a.threads_refresh)) if has_threads() else {"error": "no key"}
        sp = SOCIAL / "status.json"
        old = load(sp, {}) or {}
        if res.get("expires"):
            old["threads_expires"], old["threads_refreshed"] = res["expires"], now().strftime("%Y%m%d")
            old.pop("threads_refresh_error", None)
        else:
            old["threads_refresh_error"] = res.get("error", "")[:200]
        sp.write_text(json.dumps(old), encoding="utf-8")
        print(json.dumps({"refreshed": bool(res.get("expires"))}))
        sys.exit(0)
    posted = 0 if a.prepare_only else publish(a.date, a.dry_run, a.only)
    made = 0 if a.only else prepare(a.date, cfg)
    status = {"x_keys": has_x(), "ig_keys": has_ig()}  # 鍵の有無だけ（中身は書かない）
    if cfg.get("threads", False):
        old_t = load(SOCIAL / "status.json", {}) or {}
        status["threads_keys"] = has_threads()
        for k_ in ("threads_expires", "threads_refreshed", "threads_refresh_error"):
            if old_t.get(k_):
                status[k_] = old_t[k_]
        streak = TH.get("fail_streak", int(old_t.get("threads_fail_streak") or 0))
        if streak:
            status["threads_fail_streak"] = streak
    if not cfg.get("instagram", True):
        status["ig"] = "off"  # 設定で止めている間は確認も送らない（social/config.json の instagram を true に戻すと再開）
    elif has_ig():
        try:
            tok = os.environ["IG_ACCESS_TOKEN"].strip()
            status["ig_token_type"] = "instagram" if tok.startswith("IG") else "facebook"
            status["ig_id_ok"] = os.environ.get("IG_USER_ID", "").strip().isdigit() and len(os.environ.get("IG_USER_ID", "").strip()) >= 10
            status["ig_accounts"] = ig_accounts(tok)
            if PROBE:
                status["ig_probe"] = PROBE[:]
        except Exception as ex:  # noqa: BLE001
            status["ig_check_error"] = safe_err(ex, 200)
    if has_x():  # どのアカウントに投稿しているか（1日1回だけ確かめる。中身は公開情報だけ）
        old = load(SOCIAL / "status.json", {}) or {}
        today = now().strftime("%Y%m%d")
        if old.get("x_checked") == today and old.get("x_user"):
            status["x_user"], status["x_checked"] = old["x_user"], today
        else:
            try:
                import requests
                r = requests.get("https://api.x.com/2/users/me", auth=_x_auth(), timeout=30,
                                 params={"user.fields": "protected,public_metrics,created_at,verified"})
                if r.ok:
                    u = r.json().get("data", {})
                    status["x_user"] = {"username": u.get("username"), "name": u.get("name"), "protected": u.get("protected"),
                                        "followers": (u.get("public_metrics") or {}).get("followers_count"),
                                        "tweets": (u.get("public_metrics") or {}).get("tweet_count")}
                else:
                    status["x_user"] = {"error": f"{r.status_code} {r.text[:150]}"}
                status["x_checked"] = today
            except Exception as ex:  # noqa: BLE001
                status["x_user"] = {"error": safe_err(ex, 150)}
    sp = SOCIAL / "status.json"
    if load(sp, {}) != status:
        sp.write_text(json.dumps(status), encoding="utf-8")
    print(json.dumps({"posted": posted, "prepared": made, **status}))
