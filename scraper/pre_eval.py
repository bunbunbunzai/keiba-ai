"""G1の「事前評価」を作る（data/pre_eval/<レース>-<開催日>.json）。

枠順・騎手・オッズが出る前（特別登録・出走予定馬の段階）に、登録馬を PREDICT.md の5つの軸で評価して、重賞ページに出す。
確定版の予想（predictions/）とは別物で、成績（results_ledger.csv）には数えない。

- 対象：今日から --days 日以内のJRAのG1（J・G1を含む）で、馬の一覧があり、その日の予想がまだ無いレース
- 材料：data/entries（出走予定馬とレーティング）か data/nominations（特別登録馬）、data/horse_info（JRAの馬ページ：通算成績・近走）と、
  data/graded_hist（JRAの公式の結果）にある「このレースの過去の成績」だけ
- AIに頼むのは、軸ごとの点（1〜5）・想定勝率・短評・全体の見立て・暫定の印。評価点（45点満点）はここで計算する
- 返事は検算してから保存する。通らなければ保存しない（前の版があれば残る）。短評に材料に無い数字があれば、その短評だけ材料から作った文に置き換える
- 渡す材料が前と同じなら呼ばない。1レースにつき1日1回まで。ANTHROPIC_API_KEY が無ければ何もしない

使い方: python scraper/pre_eval.py [--days 14] [--date YYYYMMDD] [--slug champions-cup] [--dry]
テスト: tests/test_pre_eval.py
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

import ai
from common import DATA_DIR

ROOT = DATA_DIR.parent
sys.path.insert(0, str(ROOT / "site"))
import extra  # noqa: E402

JST = timezone(timedelta(hours=9))
OUT = DATA_DIR / "pre_eval"
WD = "月火水木金土日"
# 軸の名前と重み（PREDICT.md。2026-11-10〜：能力×4・人的×2・条件適性×1・展開利×1・状態×1 の45点満点）
AXES = (("ability", "能力", 4), ("human", "人的", 2), ("aptitude", "条件適性", 1), ("pace", "展開利", 1), ("condition", "状態", 1))
THIN_COMMENT = "国内での成績が無く材料が少ない"
MARKS = ("◎", "〇", "▲")
JRA_VENUE_CODE = {"01": "札幌", "02": "函館", "03": "福島", "04": "新潟", "05": "東京", "06": "中山", "07": "中京", "08": "京都", "09": "阪神", "10": "小倉"}
VENUE_SLUG = {"札幌": "sapporo", "函館": "hakodate", "福島": "fukushima", "新潟": "niigata", "東京": "tokyo",
              "中山": "nakayama", "中京": "chukyo", "京都": "kyoto", "阪神": "hanshin", "小倉": "kokura"}
RUN_KEYS = ("date", "venue", "race_name", "surface", "distance", "field", "popularity", "finish", "jockey")

SYSTEM = (
    "あなたは、AIが競馬の全レースを予想して外れも含めた成績を公開するサイト「競馬全頭ログ」の予想担当。"
    "枠順・騎手・オッズ・馬体重がまだ出ていない段階で、G1の登録馬を「事前評価」する。使ってよいのは、与えられた材料だけ。\n"
    "評価は5つの軸で、各1〜5点の整数（3が平均）：\n"
    "- ability（能力）：直近5走の着順（頭数に対する順位）・相手（レースの格）・人気。いちばん結果に効く軸\n"
    "- human（人的）：調教師。騎手はまだ決まっていないので、材料が無ければ3\n"
    "- aptitude（条件適性）：今回の距離・芝かダートか・競馬場と、近走の条件との合い方。「このレースの過去の成績」があれば、それも見る\n"
    "- pace（展開利）：枠順が出ていないので、原則3\n"
    "- condition（状態）：前走からの間隔。極端なもの（半年以上の休み明けなど）のほかは3\n"
    "材料の無い軸は3。成績が1走も無い馬は、全部の軸を3にする。\n"
    "あわせて、上位6頭ほどに win_pct（想定勝率。整数の％。全頭の合計は100以下）、全頭に comment（短評。40字前後、1〜2文）、"
    "summary（全体の見立て。2〜3文）、marks（暫定の印。◎〇▲は1頭ずつ、△は0〜3頭。馬名で書く）を付ける。"
    "印は、評価点（ability×4＋human×2＋aptitude＋pace＋condition）の高い順を基本にする。\n"
    "文は「だ・である」調。絵文字なし。「必ず」「鉄板」などの誇大な言い方はしない。競馬を始めたばかりの人にも分かる言葉で書く。"
    "馬名は与えられた表記のまま。数字（着順・人気・距離・頭数・レーティング・日付・戦績）は材料に書いてあるものだけを使い、"
    "自分で数えた回数や、材料に無いタイム・着差・オッズは書かない。\n"
    "渡しているのは直近5走と、このレースの過去の成績（走っていれば）だけで、ほかの6走より前の出走は渡していない。だから「この距離は初めて」「実績が無い」「未知数」のように、"
    "近5走に無いことを言い切らない。「近5走は1600m以下が中心」のように、近5走の範囲のこととして書く。"
    "過去のレースの格付け（G1・Jpn1・G2・重賞・オープンなど）も渡していないので、過去のレースに格付けを付けて書かない"
    "（「G1の帝王賞」ではなく「帝王賞」と書く。今回のレースの格は書いてよい）。"
    "レース名は途中で切れていることがある（「JBCスプリ」「チャンピオン」など）。そのまま書くか、正式な名前がはっきり分かるときだけ直す。"
    "読む人に見せる文（comment と summary）では、「材料」「データ上」「与えられた」という言葉は使わない。\n"
    "出力はJSONのみ（前置き・コードブロック不要）："
    '{"summary":"…","marks":{"◎":"馬名","〇":"馬名","▲":"馬名","△":["馬名"]},'
    '"horses":[{"name":"馬名","ability":3,"human":3,"aptitude":3,"pace":3,"condition":3,"win_pct":12,"comment":"…"}]}\n'
    "horses には、与えた全頭を与えた順で入れる。"
)


def _load(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None


def _nf(x) -> str:
    return unicodedata.normalize("NFKC", str(x or "")).replace(" ", "").replace("　", "")


def sid(name: str) -> str:
    """data/horse_info のファイル名（scraper/horse_info.py と同じ決め方）。"""
    return hashlib.md5(name.encode()).hexdigest()[:10]


def _day(d: str) -> str:
    x = datetime.strptime(d, "%Y%m%d")
    return f"{x.year}年{x.month}月{x.day}日（{WD[x.weekday()]}）"


# ---------------- 対象のレースと馬の一覧 ----------------
def _predicted(slug: str, date: str) -> bool:
    """そのレースの確定版の予想（predictions/<開催日>/）がもう出ているか。"""
    for f in (ROOT / "predictions" / date).glob("*.json"):
        p = _load(f) or {}
        if extra.graded_slug(p.get("race_name") or "", VENUE_SLUG.get(p.get("venue") or "", "venue")) == slug:
            return True
    return False


_K: dict = {}


def _keyed() -> dict:
    """JRAの重賞の日程と過去の結果（data/graded_hist）を、レースごと・年ごとに束ねたもの。1回だけ読む。"""
    if not _K:
        import graded_cols as G  # noqa: PLC0415
        with contextlib.redirect_stdout(io.StringIO()):
            _K.update(G.keyed(G.load_all()))
    return _K


def same_race(years: dict, date: str) -> dict[str, list[dict]]:
    """このレースの過去の年の成績（JRAの公式の結果）：馬名 → [{year, finish, popularity}]（新しい順）。
    直近5走より前でも、同じレースで走った結果は条件適性の大事な材料なので渡す（3年続けて2着の馬を「距離が課題」と書かせない）。"""
    out: dict[str, list[dict]] = {}
    for y in sorted(years or {}, reverse=True):
        r = years[y] or {}
        if (r.get("date") or "9") >= date:
            continue
        for x in r.get("rows") or []:
            if x.get("name") and x.get("fin") not in (None, ""):
                out.setdefault(_nf(x["name"]), []).append({"year": int(y), "finish": x["fin"], "popularity": x.get("pop")})
    return out


def targets(today: str, days: int = 14) -> list[dict]:
    """今日から days 日以内のJRAのG1（J・G1を含む）で、予想がまだ無いレース：[{slug, date, name, grade, venue, course}]。"""
    import graded_cols as G  # noqa: PLC0415
    keyed = _keyed()
    hi = (datetime.strptime(today, "%Y%m%d") + timedelta(days=days)).strftime("%Y%m%d")
    out = []
    for slug, years in keyed.items():
        if slug.startswith("abbr:"):
            continue
        for r in years.values():
            if r.get("grade") not in ("G1", "J・G1") or not today <= r.get("date", "") <= hi or _predicted(slug, r["date"]):
                continue
            guide = _load(DATA_DIR / "race_guides" / f"{slug}.json") or {}
            out.append({"slug": slug, "date": r["date"], "name": guide.get("name") or G.expand(r.get("abbr", "")), "grade": r["grade"],
                        "venue": r.get("venue", ""),
                        "course": (r.get("course") or "").replace(" ", "").replace(",", "").replace("メートル", "m")})
    return sorted(out, key=lambda x: (x["date"], x["slug"]))


def horse_list(slug: str, date: str) -> dict | None:
    """そのレースの馬の一覧。出走予定馬（data/entries。JRAのプレレーティング）があればそれ、無ければ特別登録馬（data/nominations）。"""
    e = _load(DATA_DIR / "entries" / f"{slug}-{date}.json") or {}
    if e.get("horses"):
        return {"kind": "entries", "horses": [{"name": h.get("name", ""), "sex_age": f"{h.get('sex', '')}{h.get('age', '')}", "trainer": h.get("trainer", ""),
                                               "rating": h.get("rating", ""), "rating_race": h.get("rating_race", "")} for h in e["horses"] if h.get("name")]}
    for f in sorted((DATA_DIR / "nominations").glob("*.json")):
        d = _load(f) or {}
        if d.get("date") != date or not d.get("grade") or not d.get("horses"):
            continue
        if d.get("fetched_from"):  # JRAの馬ページ（近走）が読めない間の一覧。近走の材料が古いままなので、評価には使わない
            continue
        venue = JRA_VENUE_CODE.get((d.get("cname") or "")[9:11], "")
        if extra.graded_slug(d.get("race") or "", VENUE_SLUG.get(venue, "venue")) == slug:
            return {"kind": "nominations", "horses": [{"name": h.get("name", ""), "sex_age": h.get("sex_age", "")} for h in d["horses"] if h.get("name")]}
    return None


def load_info(names: list[str]) -> dict[str, dict]:
    """馬名 → data/horse_info の中身（JRAの馬ページ）。無い馬は入らない。"""
    out = {}
    for nm in names:
        x = _load(DATA_DIR / "horse_info" / f"{sid(_nf(nm))}.json")
        if x:
            out[nm] = x
    return out


# ---------------- 材料 ----------------
def material(horses: list[dict], info: dict[str, dict], same: dict[str, list[dict]] | None = None) -> list[dict]:
    """AIに渡す馬ごとの材料：性齢・調教師・レーティング・通算成績・直近5走と、このレースの過去の成績（same）。
    成績が1走も無い馬は thin（材料が少ない）。"""
    out = []
    for h in horses:
        x = info.get(h["name"]) or {}
        prof = x.get("profile") or {}
        runs = [{k: r.get(k) for k in RUN_KEYS} for r in (x.get("runs") or [])[:5]]
        rating = _nf(h.get("rating"))
        out.append({
            "name": h["name"],
            "sex_age": h.get("sex_age") or (f"{prof.get('性別', '')}{re.sub(r'[^0-9]', '', prof.get('馬齢', ''))}" if prof.get("性別") else ""),
            "trainer": h.get("trainer") or re.sub(r"（.*?）", "", prof.get("調教師名", "")).strip(),
            "rating": rating if re.search(r"\d", rating) else "",
            "rating_race": h.get("rating_race") or "",
            "record": x.get("record") or None,
            "runs": runs,
            "same_race": list((same or {}).get(_nf(h["name"])) or [])[:5],
            "thin": not runs,
        })
    return out


def material_hash(race: dict, mat: list[dict]) -> str:
    """渡す材料の印。馬の一覧・レーティング・直近の出走が変わると変わる（並び順では変わらない）。"""
    key = {"race": [race.get("slug"), race.get("date")],
           "horses": sorted([m["name"], m["rating"], m["rating_race"], [[r.get("date"), r.get("race_name"), r.get("finish")] for r in m["runs"]],
                              [[x.get("year"), x.get("finish")] for x in m.get("same_race") or []]] for m in mat)}
    return hashlib.sha1(json.dumps(key, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def needs_run(prev: dict | None, h: str, today_iso: str) -> bool:
    """作り直すか：前の版が無い、または材料が変わっていて、きょうはまだ作っていないとき。"""
    if not prev:
        return True
    return prev.get("hash") != h and prev.get("asof") != today_iso


def _run_line(r: dict) -> str:
    fin = str(r.get("finish") or "")
    return (f"{r.get('date') or ''} {r.get('venue') or ''} {r.get('race_name') or ''} {r.get('surface') or ''}{r.get('distance') or ''}m "
            f"{r.get('field') or '?'}頭 {str(r.get('popularity')) + '番人気' if r.get('popularity') else '人気不明'} "
            f"{fin}{'着' if fin.isdigit() else ''} 騎手：{r.get('jockey') or '不明'}")


def prompt(race: dict, mat: list[dict]) -> str:
    """AIに渡す文（レースの条件と、馬ごとの材料）。"""
    lines = [f"【レース】{race['name']}（{race['grade']}） {_day(race['date'])} {race.get('venue', '')}競馬場 {race.get('course', '')}",
             f"【登録馬 {len(mat)}頭】（近走は新しい順。地方・海外のレースを含む）"]
    for m in mat:
        rec = m.get("record") or {}
        head = [m["name"], m["sex_age"] or "性齢不明", f"調教師：{m['trainer'] or '不明'}"]
        if m["rating"]:
            head.append(f"JRAのレーティング：{m['rating']}" + (f"（{m['rating_race']}）" if m["rating_race"] else ""))
        if rec:
            head.append(f"通算：{rec.get('starts', 0)}戦{rec.get('wins', 0)}勝（2着{rec.get('second', 0)}回・3着{rec.get('third', 0)}回）")
        lines.append("■ " + " / ".join(head))
        lines += ["  " + _run_line(r) for r in m["runs"]] or ["  成績なし（JRAの馬ページに出走の記録が無い）"]
        if m.get("same_race"):
            lines.append("  このレースの過去の成績：" + "、".join(
                f"{x['year']}年 {x['finish']}{'着' if str(x['finish']).isdigit() else ''}" + (f"（{x['popularity']}番人気）" if x.get("popularity") else "")
                for x in m["same_race"]))
    lines.append("上の材料だけをもとに、全頭の事前評価をJSONで。")
    return "\n".join(lines)


# ---------------- 検算 ----------------
_NUM = re.compile(r"\d+(?:\.\d+)?")


def _nums(x) -> set[str]:
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    return set(_NUM.findall(unicodedata.normalize("NFKC", s)))


def _race_nums(race: dict) -> set[str]:
    d = race.get("date") or ""
    day = f"{int(d[:4])}年{int(d[4:6])}月{int(d[6:8])}日" if len(d) == 8 else ""
    return _nums(f"{race.get('name', '')} {race.get('grade', '')} {race.get('venue', '')} {race.get('course', '')} {day}")


def score(axes: dict) -> int:
    """評価点（45点満点）：軸の点×重みの合計。"""
    return sum(int(axes[k]) * w for k, _, w in AXES)


def fallback_comment(m: dict) -> str:
    """AIの短評を使えないときに、材料から機械的に作る1文（前走のレース名・着順・人気）。"""
    if m["thin"]:
        return THIN_COMMENT
    r = m["runs"][0]
    fin = str(r.get("finish") or "")
    return (f"前走は{r.get('race_name') or ''}で{fin}{'着' if fin.isdigit() else ''}"
            + (f"（{r['popularity']}番人気）" if r.get("popularity") else "") + "。")


def _is_point(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and 1 <= v <= 5


def check(race: dict, mat: list[dict], j) -> tuple[dict | None, list[str]]:
    """AIの返事を検算して、保存する形に整える。(中身, 気づいた点)。使えない返事は (None, 理由)。"""
    notes: list[str] = []
    if not isinstance(j, dict) or not isinstance(j.get("horses"), list):
        return None, ["返事の形が違う"]
    names = [m["name"] for m in mat]
    got = [h.get("name") if isinstance(h, dict) else None for h in j["horses"]]
    if sorted(map(str, got)) != sorted(names) or len(set(got)) != len(got):
        return None, ["馬の一覧が渡したものと違う"]
    by = {h["name"]: h for h in j["horses"]}
    rnums = _race_nums(race)
    horses, total, allowed_all = [], 0, set(rnums)
    for m in mat:
        h = by[m["name"]]
        if not all(_is_point(h.get(k)) for k, _, _ in AXES):
            return None, [f"{m['name']}：軸の点が1〜5の整数でない"]
        wp = h.get("win_pct")
        if wp is not None:
            if isinstance(wp, bool) or not isinstance(wp, (int, float)) or not 0 <= wp <= 100:
                return None, [f"{m['name']}：想定勝率が0〜100でない"]
            wp = int(round(wp))
            total += wp
        allowed = _nums({k: v for k, v in m.items() if k != "thin"}) | rnums | {str(len(m["runs"]))} | ({str(wp)} if wp is not None else set())
        allowed_all |= allowed
        if m["thin"]:  # 材料が無い馬は、AIが何と書いても全部3点・決まった短評にする
            axes, comment = {k: 3 for k, _, _ in AXES}, THIN_COMMENT
        else:
            axes = {k: h[k] for k, _, _ in AXES}
            comment = " ".join(str(h.get("comment") or "").split())
            if not comment or len(comment) > 120 or not _nums(comment) <= allowed:
                if comment:
                    notes.append(f"{m['name']}：短評を材料から作った文に置き換えた（材料に無い数字か、長すぎ）")
                comment = fallback_comment(m)
        horses.append({"name": m["name"], "axes": axes, "score": score(axes), "win_pct": wp, "comment": comment})
    if total > 100:
        return None, [f"想定勝率の合計が100を超えた（{total}）"]
    mk = j.get("marks") if isinstance(j.get("marks"), dict) else {}
    marks: dict = {}
    for k in MARKS:
        if mk.get(k) is not None:
            marks[k] = mk[k]
    tri = mk.get("△") or []
    marks["△"] = [tri] if isinstance(tri, str) else list(tri) if isinstance(tri, list) else None
    used = [marks[k] for k in MARKS if k in marks] + (marks["△"] or [])
    if "◎" not in marks or marks["△"] is None or len(marks["△"]) > 5 or any(not isinstance(x, str) or x not in names for x in used) or len(set(used)) != len(used):
        return None, ["印が無い・一覧に無い馬に付いている・同じ馬に2つ付いている"]
    summary = " ".join(str(j.get("summary") or "").split())
    if summary and not _nums(summary) <= allowed_all:
        notes.append("全体の見立てに材料に無い数字があるので外した")
        summary = ""
    return {"summary": summary, "marks": marks, "horses": horses}, notes


# ---------------- 実行 ----------------
def plan_jobs(today: str, days: int = 14, only: str = "") -> list[dict]:
    """対象のレースごとに、馬の一覧と材料をそろえる：[{race, kind, mat}]。一覧がまだ無いレースは入らない。"""
    jobs = []
    for race in targets(today, days):
        if only and race["slug"] != only:
            continue
        hl = horse_list(race["slug"], race["date"])
        if not hl or not hl["horses"]:
            print("pre_eval: 馬の一覧がまだ無い", race["slug"], race["date"], flush=True)
            continue
        same = same_race(_keyed().get(race["slug"]) or {}, race["date"])
        jobs.append({"race": race, "kind": hl["kind"], "mat": material(hl["horses"], load_info([h["name"] for h in hl["horses"]]), same)})
    return jobs


def run_jobs(jobs: list[dict], today_iso: str, ask, out_dir: Path) -> int:
    """作り直しが要るレースだけAIに頼み、検算を通ったものを保存する。保存した数を返す。"""
    n = 0
    for job in jobs:
        race, mat = job["race"], job["mat"]
        path = Path(out_dir) / f"{race['slug']}-{race['date']}.json"
        h = material_hash(race, mat)
        if not needs_run(_load(path), h, today_iso):
            print("pre_eval: 材料が前と同じ（またはきょう作成済み）", path.name, flush=True)
            continue
        if ai.too_many_failures():
            print("pre_eval: APIの失敗が続いたので打ち切る", flush=True)
            break
        text = ask("analysis", SYSTEM, prompt(race, mat), max_tokens=16000)
        if not text:
            print("pre_eval: 返事が無い（鍵が無いか、呼び出しに失敗）", path.name, flush=True)
            continue
        try:
            j = ai.parse_json(text)
        except Exception as e:  # noqa: BLE001
            print("pre_eval: JSONが読めない", path.name, repr(e), flush=True)
            continue
        res, notes = check(race, mat, j)
        for x in notes:
            print("pre_eval:", x, flush=True)
        if not res:
            print("pre_eval: 検算を通らなかったので保存しない", path.name, flush=True)
            continue
        out = {**race, "kind": job["kind"], "n": len(mat), "asof": today_iso,
               "generated": datetime.now(JST).strftime("%Y-%m-%d %H:%M"), "hash": h, "model": ai.MODELS.get("analysis", ""), **res}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("pre_eval: 保存", path.name, f"{len(mat)}頭", flush=True)
        n += 1
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--date", default="", help="きょうの日付 YYYYMMDD（確認用）")
    ap.add_argument("--slug", default="", help="このレースだけ")
    ap.add_argument("--dry", action="store_true", help="AIを呼ばず、渡す文だけ出す")
    a = ap.parse_args()
    today = a.date or datetime.now(JST).strftime("%Y%m%d")
    jobs = plan_jobs(today, a.days, a.slug)
    if a.dry:
        for job in jobs:
            print(prompt(job["race"], job["mat"]), "\n")
    elif not ai.enabled():
        print("pre_eval: ANTHROPIC_API_KEY が無いので何もしない")
    else:
        print("pre_eval: 作った数", run_jobs(jobs, f"{today[:4]}-{today[4:6]}-{today[6:8]}", ai.ask, OUT))
