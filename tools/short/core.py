"""重賞ショートの中身を決める：対象のレース・台本・投稿文・投稿の前の点検。ネットにはつながない（tests/test_short_core.py）。

- 対象は中央の平地の重賞だけ（障害はレース再現が出ない。地方は本数が増えて似た動画が並ぶので外す）
- 撮るのは、◎が2着以内に入るまで走らせて、最初に入った回（choose.mjs）。画面と説明文にもそう書く。乱数はレースIDから決まり、手で選び直す口は無い
- 台本は、レースの予想（印・短評・展開）と、シミュレーションで実際に起きたことだけから作る
"""
from __future__ import annotations

import difflib
import json
import re
import sys
import unicodedata
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _d in ("scraper", "site"):
    if str(ROOT / _d) not in sys.path:
        sys.path.append(str(ROOT / _d))

JST = timezone(timedelta(hours=9))
STATE = ROOT / "social" / "short"
CONFIG = Path(__file__).with_name("config.json")
SITE = "https://www.ai-keiba-log.com"
JRA = ("札幌", "函館", "福島", "新潟", "東京", "中山", "中京", "京都", "阪神", "小倉")
MAIN = ("◎", "〇", "▲")
CPS = 7.5          # 読み上げの速さの見積もり（1秒あたりの読みの字数）。台本の長さを選ぶときに使う
MAX_TEMPO = 1.25   # 音声の早回しの上限。これで入らない文は短い言い方に替えるか、読まない
# 画面にも音声にも出さない言葉（データの取得元の名前・利益の約束）。見つかった文は使わない
NG = re.compile(r"楽天|yahoo|ヤフー|スポーツナビ|スポナビ|netkeiba|ネットケイバ|JRA-?VAN|儲か|稼げ|必勝|絶対|確実|保証", re.I)
# そのまま読ませると外しやすいレース名の読み（読み上げ用の文だけに使う）
YOMI = {
    "中山金杯": "なかやまきんぱい", "京都金杯": "きょうときんぱい", "京成杯": "けいせいはい", "日経新春杯": "にっけいしんしゅんはい",
    "小倉牝馬": "こくらひんば", "中山牝馬": "なかやまひんば", "阪神牝馬": "はんしんひんば", "福島牝馬": "ふくしまひんば", "府中牝馬": "ふちゅうひんば",
    "共同通信杯": "きょうどうつうしんはい", "阪急杯": "はんきゅうはい", "弥生賞": "やよいしょう", "金鯱賞": "きんこしょう",
    "阪神大賞典": "はんしんだいしょうてん", "小倉大賞典": "こくらだいしょうてん", "新潟大賞典": "にいがただいしょうてん", "京都大賞典": "きょうとだいしょうてん",
    "愛知杯": "あいちはい", "日経賞": "にっけいしょう", "毎日杯": "まいにちはい", "高松宮記念": "たかまつのみやきねん", "大阪杯": "おおさかはい",
    "桜花賞": "おうかしょう", "皐月賞": "さつきしょう", "青葉賞": "あおばしょう", "天皇賞(春)": "てんのうしょう、はる", "天皇賞(秋)": "てんのうしょう、あき",
    "京都新聞杯": "きょうとしんぶんはい", "目黒記念": "めぐろきねん", "安田記念": "やすだきねん", "宝塚記念": "たからづかきねん", "函館記念": "はこだてきねん",
    "北九州記念": "きたきゅうしゅうきねん", "七夕賞": "たなばたしょう", "関屋記念": "せきやきねん", "中京記念": "ちゅうきょうきねん", "葵ステークス": "あおいステークス",
    "紫苑ステークス": "しおんステークス", "毎日王冠": "まいにちおうかん", "神戸新聞杯": "こうべしんぶんはい", "秋華賞": "しゅうかしょう", "菊花賞": "きっかしょう",
    "武蔵野ステークス": "むさしのステークス", "鳴尾記念": "なるおきねん", "中日新聞杯": "ちゅうにちしんぶんはい", "京阪杯": "けいはんはい", "朝日杯": "あさひはい",
    "有馬記念": "ありまきねん", "東海ステークス": "とうかいステークス", "根岸ステークス": "ねぎしステークス", "平安ステークス": "へいあんステークス",
    "福島記念": "ふくしまきねん", "新潟記念": "にいがたきねん", "札幌記念": "さっぽろきねん", "小倉記念": "こくらきねん", "中山記念": "なかやまきねん",
    "京都記念": "きょうときねん", "東京新聞杯": "とうきょうしんぶんはい", "富士ステークス": "ふじステークス",
}


def config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def nfkc(s) -> str:
    return unicodedata.normalize("NFKC", str(s or ""))


def seed_of(race_id: str) -> int:
    """シミュレーションの乱数の種。レースIDだけで決まり、何度作り直しても同じ結果になる。"""
    return zlib.crc32(("short:" + race_id).encode())


# ---------------- 対象のレース ----------------
def _graded(date: str, p: dict) -> dict | None:
    """重賞の日程（data/graded_hist）から、この予想のレースを場・馬場・距離で引く。"""
    f = ROOT / "data" / "graded_hist" / f"{date[:4]}.json"
    if not f.exists():
        return None
    r = p["_race"]
    hit = [g for g in json.loads(f.read_text(encoding="utf-8"))["races"]
           if g["date"] == date and g["venue"] == (p.get("venue") or r.get("venue"))
           and g.get("distance") == r.get("distance") and g.get("surface") == r.get("surface")]
    return hit[0] if len(hit) == 1 else None


def load_race(date: str, race_id: str) -> dict:
    """予想・出馬表・表示用のレース名をまとめる。対象外のレースは ValueError。"""
    import graded_cols  # noqa: PLC0415
    import social  # noqa: PLC0415
    p = next((x for x in social.races_of(date) if x["race_id"] == race_id), None)
    if not p:
        raise ValueError("予想が無い")
    r, grade = p["_race"], p["_grade"]
    if not str(race_id).startswith("jra_") or social.venue(p) not in JRA:
        raise ValueError("中央のレースではない")
    if not grade or not re.match(r"G[1-3]$", nfkc(grade).replace("III", "3").replace("II", "2").replace("I", "1")):
        raise ValueError(f"平地の重賞ではない（{grade}）")
    g = _graded(date, p)
    p["_name"] = nfkc(graded_cols.expand(g["abbr"])) if g else social.rname(p)
    p["_date"] = date
    if not r.get("horses"):
        raise ValueError("出馬表が無い")
    if any(not isinstance(h.get("number"), int) for h in r["horses"]):
        raise ValueError("馬番が出ていない")
    return p


def targets(now: datetime, cfg: dict) -> list[tuple[str, str]]:
    """今日から days_ahead 日以内の、まだ動画の記録が無い対象レース（発走を過ぎたものは除く）。"""
    import social  # noqa: PLC0415
    out = []
    for i in range(cfg["days_ahead"] + 1):
        d = (now + timedelta(days=i)).strftime("%Y%m%d")
        if d < cfg["from_date"]:
            continue
        for f in sorted((ROOT / "predictions" / d).glob("jra_*.json")):
            try:
                p = load_race(d, f.stem)
            except ValueError:
                continue
            t = social.post_dt(d, p)
            if (t and t <= now) or state_path(f.stem).exists():
                continue
            out.append((d, f.stem))
    return out


# ---------------- 馬と印 ----------------
def marks_of(p: dict) -> dict[str, list[int]]:
    out = {}
    for k, v in (p.get("marks") or {}).items():
        out[k] = sorted(v) if isinstance(v, list) else [v] if v is not None else []
    return {k: v for k, v in out.items() if v}


def horse(p: dict, n: int) -> str:
    return next((h["name"] for h in p["_race"]["horses"] if h.get("number") == n), "") or \
        next((h.get("name") or "" for h in p["horses"] if h.get("number") == n), "")


def scratched(p: dict) -> set[int]:
    """取消・除外とみられる馬番。出馬表から消えた馬と、オッズがほぼ全頭そろっているのにオッズが無い馬（bets.py と同じ見方）。"""
    import bets  # noqa: PLC0415
    nums = {h["number"] for h in p["_race"]["horses"]}
    out = {h["number"] for h in p["horses"] if h.get("number") not in nums}
    od = bets.win_odds(p["_race"])
    if od and len(nums) - len(od) <= 2:
        out |= nums - set(od)
    return out


# ---------------- 台本 ----------------
def first_sentence(text: str, limit: int) -> str:
    """予想の文の1文目。長すぎる・出さない言葉が入る・馬名のない馬番の並びがある文は使わない（空文字）。"""
    s = re.split(r"(?<=。)", nfkc(text).replace("\n", " ").strip())[0].strip()
    s = re.sub(r"\([^)]*\)", "", s)
    if not s.endswith("。") or len(s) > limit or NG.search(s):
        return ""
    s = re.sub(r"(?<![\d.])(\d{1,2})(?=[ァ-ヴ])", r"\1番", s)
    if re.search(r"\d+[・、,]\d+|\d-\d|(?<![\d.])\d{1,2}(?=[もがはと、])", s):
        return ""
    return s


def yomi(text: str) -> str:
    """読み上げ用の文：記号と略号を読みに直す。"""
    s = nfkc(text)
    for k in sorted(YOMI, key=len, reverse=True):
        s = s.replace(k, YOMI[k])
    s = s.replace("◎", "本命").replace("〇", "対抗").replace("▲", "単穴")
    s = s.replace("3〜4コーナー", "さんよんコーナー").replace("3~4コーナー", "さんよんコーナー")
    s = re.sub(r"(?<=[ァ-ヴー一-龥])S(?![A-Za-z])", "ステークス", s)
    s = re.sub(r"(?<=[ァ-ヴー一-龥])C(?![A-Za-z])", "カップ", s)
    s = re.sub(r"(\d)m\b", r"\1メートル", s)
    s = re.sub(r"([1-9])着", r"\1ちゃく", s)
    return s


def est_sec(text: str) -> float:
    """読み上げにかかる秒数の見積もり。漢字は2字、数字は2字、句読点は少しの間として数える。"""
    n = 0.0
    for c in yomi(text):
        n += 2 if "一" <= c <= "龥" else 2 if c.isdigit() else 0.8 if c in "。、！!" else 1
    return n / CPS


def intro(p: dict) -> list[dict]:
    """走り出す前の2文。2文目は、AIの短評の1文目（使えなければ馬名だけ）。"""
    n = marks_of(p)["◎"][0]
    ev = next((h for h in p["horses"] if h.get("number") == n), {})
    why = first_sentence(ev.get("comment") or "", 36)
    return [{"kind": "title", "text": [f"{p['_name']}を、AIに走らせてみた。"], "must": True},
            {"kind": "honmei", "text": [f"AIの本命は{n}番{horse(p, n)}。" + why, f"AIの本命は{n}番{horse(p, n)}。"], "must": True, "why": why}]


def script(p: dict, trace: dict) -> list[dict]:
    """走り出してからの文。trace は film.mjs --trace の出力（calls=[秒, 画面の実況]、order=3着までの馬番と◎の着順、end=映像の終わり）。

    返すのは [{kind, at, until, text:[長い順の言い方], must}]。画面の実況に出たことだけを言い、at は動画の時刻から取る。
    """
    nm = lambda n: f"{n}番{horse(p, n)}"  # noqa: E731
    calls, out = trace["calls"], []
    hon = marks_of(p)["◎"][0]
    for t, s in calls:
        nums = [int(x) for x in re.findall(r"(\d+)番(?!手)", s)]
        if "スタート" in s:
            out.append({"kind": "start", "at": t, "must": True, "text": [f"{len(p['horses'])}頭、いっせいにスタート！", "スタートしました！"]})
        elif "1着でゴール" in s:
            out.append({"kind": "win", "at": t, "must": True, "text": [f"{nm(nums[0])}、1着でゴール！", f"{horse(p, nums[0])}、ゴール！"]})
        elif s.startswith("2着は"):
            o, k = trace["order"]["top"], trace["order"]["honmei"]
            third = f"、3着は{nm(o[2])}。" if len(o) > 2 else "。"
            tail = "AIの本命が勝ちました。" if k == 1 else f"本命の{hon}番は{k}着でした。"
            full = f"2着は本命の{nm(hon)}{third}" if k == 2 else f"2着は{nm(o[1])}{third}{tail}"
            out.append({"kind": "tail", "at": t, "must": True, "text": [full, tail]})
        elif "先頭に立った" in s:
            out.append({"kind": "lead", "at": t, "must": False, "text": [f"{nm(nums[0])}が先頭に立った！", f"{nums[0]}番が先頭！"]})
        elif s.startswith(("最後の直線", "残り400m")):
            head = "最後の直線！" if s.startswith("最後") else "残り400メートル！"
            out.append({"kind": "home", "at": t, "must": False, "text": [
                f"{head}先頭は{nm(nums[0])}！" + (f"{nm(nums[1])}が追う！" if len(nums) > 1 else ""), f"{head}先頭は{nm(nums[0])}！", head]})
        elif s.startswith(("先頭は", "3〜4コーナー。先頭は")):
            if not any(x["kind"] == "form" for x in out):
                out.append({"kind": "form", "at": t, "must": False, "text": [
                    f"先頭は{nm(nums[0])}。" + (f"2番手に{nm(nums[1])}。" if len(nums) > 1 else ""), f"先頭は{nm(nums[0])}。"]})
            else:
                corner = "3〜4コーナー、" if s.startswith("3") else ""
                pos = re.search(r"番は(\d+)番手", s)
                me = f"本命の{hon}番は{pos.group(1)}番手。" if pos and int(pos.group(1)) > 1 else ""
                out.append({"kind": "mid", "at": t, "must": False, "text": [
                    f"{corner}先頭は{nm(nums[0])}。{me}", f"{corner}先頭は{nums[0]}番。{me}", *([f"{corner}{me}"] if me else []), f"{corner}先頭は{nums[0]}番。"]})
    for a, b in zip(out, out[1:] + [None]):
        a["until"] = b["at"] if b else trace["end"] + 6
    # 隊列の紹介から次の実況までが空いていれば、AIの展開予想の1文目を入れる（レースごとに違う中身になる）
    i = next((k for k, x in enumerate(out) if x["kind"] == "form"), None)
    pace = first_sentence(p.get("pace") or "", 70)
    if i is not None and pace:
        f = out[i]
        at = f["at"] + est_sec(f["text"][0]) + 0.4
        if f["until"] - at >= est_sec("AIの読みは。" + pace) / MAX_TEMPO:
            out.insert(i + 1, {"kind": "pace", "at": at, "until": f["until"], "must": False, "text": [f"AIの展開予想です。{pace}", pace]})
            f["until"] = at
    return out


def pick(line: dict, skip: int = 0) -> int:
    """枠に入る見込みの、いちばん長い言い方の番号。どれも入らなければ最後の（いちばん短い）もの。"""
    room = line["until"] - line["at"]
    for k in range(skip, len(line["text"])):
        if est_sec(line["text"][k]) / MAX_TEMPO <= room:
            return k
    return len(line["text"]) - 1


# ---------------- 投稿文（形は 2026-12-25 に了承済み。リンク先はレースのページにし、12/25 に走らせ方の説明を変えた） ----------------
def page_url(p: dict) -> str:
    from build import race_path  # noqa: PLC0415
    return SITE + race_path(p["_date"], p)


def title(p: dict) -> str:
    return f"{p['_name']}{p['_date'][:4]}をAIに走らせてみた【3Dシミュレーション】"


def how(tries: int) -> str:
    """どの回を見せているかの、画面の1行（29字まで。それより長いと折り返して表が切れる）。"""
    return f"◎が2着以内に入るまで走らせた、{tries}回目の映像です"


def description(p: dict, tries: int, note: str = "") -> str:
    r, d, mk = p["_race"], p["_date"], marks_of(p)
    course = f"{p.get('venue') or r['venue']}{'芝' if r['surface'] == '芝' else 'ダート'}{r['distance']}m"
    who = {m: horse(p, mk[m][0]) for m in MAIN if m in mk}
    parts = [f"{lab}{m}は{who[m]}" for m, lab in zip(MAIN, ("本命", "対抗", "単穴")) if m in who]
    tag = re.sub(r"[^\wー一-龥ぁ-んァ-ヴ]", "", p["_name"])
    return "\n".join([
        *([note, ""] if note else []),
        f"{p['_name']}{d[:4]}（{int(d[4:6])}月{int(d[6:])}日・{course}）を、競馬全頭ログのAIの勝率をもとに、◎が2着以内に入るまで走らせ、最初に入った回（{tries}回目）を3Dにしました。",
        f"AIの{'、'.join(parts)}です。", "",
        f"全{len(r['horses'])}頭の評価と、外れも含めた成績は「競馬全頭ログ」で公開しています。", page_url(p), "",
        "・映像はAIのシミュレーションで、実際のレース映像ではありません。", "・的中や利益を保証するものではありません。", "・馬券は20歳になってから。", "",
        f"#{tag} #競馬 #競馬予想 #AI予想 #Shorts"])


def change_note(old: dict, new: dict, p: dict, at: str) -> str:
    """投稿したあとに◎〇▲が変わったときに、説明文の先頭に足す文。変わっていなければ空文字。"""
    if all(old.get(m) == new.get(m) for m in MAIN):
        return ""
    now = "、".join(f"{m}{new[m][0]}番{horse(p, new[m][0])}" for m in MAIN if m in new)
    return f"※{at}の見直しで印が変わりました。いまの印は{now}です。動画は変更前の印で作っています。"


# ---------------- 投稿の前の点検 ----------------
def live_marks(html: str) -> dict[str, list[int]] | None:
    """公開中のレースページに埋め込まれたシミュレーションのデータから、印を読む。"""
    m = re.search(r'<script type="application/json" class="simdata">(.*?)</script>', html, re.S)
    if not m:
        return None
    out: dict[str, list[int]] = {}
    for h in json.loads(m.group(1).replace("<\\/", "</"))["horses"]:
        if h.get("m"):
            out.setdefault(h["m"], []).append(h["n"])
    return {k: sorted(v) for k, v in out.items()}


def state_path(race_id: str) -> Path:
    return STATE / f"{race_id}.json"


def heard_ok(p: dict, lines: list[dict], heard: str) -> list[str]:
    """音声を文字に戻したものと台本の照合。漢字の書き方は揺れるので、馬名（カタカナ）と全体の長さで見る。"""
    kata = lambda s: re.sub(r"[^ァ-ヴー]", "", nfkc(s))  # noqa: E731
    said = "".join(x["said"] for x in lines)
    bad = []
    h = kata(heard)
    for h0 in p["_race"]["horses"]:
        nm = kata(h0["name"])
        if len(nm) < 2 or h0["name"] not in said:
            continue
        best = max((difflib.SequenceMatcher(None, nm, h[i:i + len(nm)]).ratio() for i in range(max(1, len(h) - len(nm) + 1))), default=0)
        if best < 0.75:
            bad.append(f"音声に「{h0['name']}」が聞き取れない")
    ratio = len(re.sub(r"\W", "", nfkc(heard))) / max(1, len(re.sub(r"\W", "", nfkc(said))))
    if not 0.6 <= ratio <= 1.6:
        bad.append(f"音声の長さが台本と合わない（文字数の比 {ratio:.2f}）")
    return bad


def check(p: dict, *, used_marks: dict, live: dict | None, lines: list[dict], heard: str | None, video: dict, cfg: dict,
          state: dict | None, uploaded_titles: list[str], tries: int, top: list[int]) -> list[str]:
    """投稿してよいかの点検。空のリストなら投稿する。1つでもあれば投稿せずに知らせる。"""
    bad = []
    if used_marks != marks_of(p):
        bad.append("動画を作ったあとに、予想の印が変わった")
    if live is None:
        bad.append("公開中のレースページから印を読めない")
    elif live != used_marks:
        bad.append(f"印がサイトと違う（動画 {used_marks} / サイト {live}）")
    out = scratched(p)
    for m in MAIN:
        for n in used_marks.get(m, []):
            if n in out:
                bad.append(f"{m}{n}番{horse(p, n)}が取消・除外")
    if not used_marks.get("◎"):
        bad.append("◎が無い")
    elif used_marks["◎"][0] not in top[:2]:
        bad.append(f"映像の1・2着（{top[:2]}）に◎が入っていない")
    if not video.get("audio") or video.get("audio_mean_db", -99) < -40:
        bad.append("音声が入っていない")
    if not cfg["min_sec"] <= video.get("sec", 0) <= cfg["max_sec"]:
        bad.append(f"動画の長さが範囲の外（{video.get('sec')}秒）")
    miss = [x["kind"] for x in lines if x["must"] and not x.get("file")]
    if miss:
        bad.append(f"欠かせない文が枠に入らない（{'・'.join(miss)}）")
    if heard is None:
        bad.append("音声の聞き取りの確認ができていない")
    else:
        bad += heard_ok(p, lines, heard)
    if state:
        bad.append("このレースの投稿の記録がすでにある")
    if title(p) in uploaded_titles:
        bad.append("同じ題名の動画がチャンネルにすでにある")
    for t in [title(p), description(p, tries)] + [x["said"] for x in lines]:
        if NG.search(t.replace("的中や利益を保証するものではありません", "")):
            bad.append(f"出さない言葉が入っている：{t[:40]}")
    return bad
