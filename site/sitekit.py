"""サイトの組み立て（site/build.py）で使う、小さくて単体で確かめられる関数。

ほかのモジュールを読み込まない（テストから軽く呼べるように）。テストは tests/test_sitekit.py。
"""
from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, Iterable
from xml.sax.saxutils import escape


def tidy_race_name(name) -> str:
    """表示用のレース名。全角英数を半角にし、同じ語が続くところは1つにする（園田の「Ｃ２二 Ｃ２二 ３歳以上」など）。
    区分として付いているだけの「重賞」も外す（格付けは名前の中のかっこに入っている）。"""
    out: list[str] = []
    for t in unicodedata.normalize("NFKC", str(name or "")).split():
        if not out or out[-1] != t:
            out.append(t)
    if len(out) > 1:
        out = [t for t in out if t != "重賞"] or out
    # 格付けのあとに続く条件（「兵庫ゴールドトロフィー(Jpn3) 3歳以上登録馬」など）は、重賞の名前としては要らないので外す（2026-12-24）
    return re.sub(r"(\((?:Jpn|SP|S|G)\d\)).*$", r"\1", " ".join(out))


# ---- Google にだけ載せない設定（page() の noindex="google"）にしたページの一覧 ----
# Google は「載せない」設定を、そのページをもう一度見に来たときに初めて知る。見に来るのが遅いページが多いので
# （設定から3〜6日たった 2026-11-26 の時点で、反映されたのは約12,600ページのうち22ページ）、
# 設定が変わったページの一覧（/sitemap-noindex.xml）を作り、Search Console の「サイトマップ」から送って見直しを促す。
NOINDEX_SINCE = "2026-11-23"   # 馬・騎手・重賞データ記事を載せない設定にした日（騎手とデータ記事は 11-20 から。遅いほうにそろえる）
NOINDEX_SITEMAP_DAYS = 90      # 設定が変わってからこの日数だけ一覧に載せる（Google が見直すのに十分な時間がたったら外す）
# 型で量産したページ（馬・用語集・一般戦のレース・古い日付・薄い重賞ページ・名馬・G1の分割データ記事など）を
# Google にだけ載せない設定にした日（11月のコアアップデートへの対応。docs/superpowers/specs/2026-12-11-google-shibori-design.md）
GOOGLE_OFF_SINCE = "2026-12-11"


def hidden_since(race_date: str, days: int, policy_start: str) -> str:
    """レースのページが Google に載せない設定へ変わった日（YYYY-MM-DD）。
    レースの日（YYYYMMDD）から days 日たった日。決まりを入れた日（policy_start）より前に終わっていたレースは、その日。"""
    d = (datetime.strptime(race_date, "%Y%m%d") + timedelta(days=days)).strftime("%Y-%m-%d")
    return max(d, policy_start)


def noindex_sitemap(pages: dict[str, str], base_url: str, today_iso: str, days: int = NOINDEX_SITEMAP_DAYS) -> str:
    """Google にだけ載せない設定へ変わったページの一覧（サイトマップの形）。更新日は、設定が変わった日。
    pages：パス → 設定が変わった日（YYYY-MM-DD）。空（""）は、生まれたときから載せない設定のページ
    （Google に載っていないので、見直しを頼む意味が無い）で、一覧に入れない。変わってから days 日を過ぎたページも外す。"""
    oldest = (datetime.strptime(today_iso, "%Y-%m-%d") - timedelta(days=days)).strftime("%Y-%m-%d")
    rows = [f"<url><loc>{escape(base_url + p)}</loc><lastmod>{d}</lastmod></url>"
            for p, d in sorted(pages.items()) if d and d >= oldest]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(rows) + "</urlset>\n")


def removed_sitemap(removed: dict[str, list[str]], exists: Callable[[str], bool], base_url: str, today_iso: str,
                    days: int = NOINDEX_SITEMAP_DAYS) -> str:
    """消したページの一覧（サイトマップの形。/sitemap-removed.xml。2026-12-11〜）。更新日は消した日。
    Google は消したページを読み直しに来るまで登録したままにする（12/4 に消した馬のページの多くが、12/11 でも登録済みだった）。
    この一覧を Search Console から送り、早く 404 を見てもらう。
    removed：消した日（YYYY-MM-DD）→ パスの一覧（data/removed_urls.json）。exists(path) が真のページ（またできたページ）は入れない。
    消した日から days 日を過ぎた分も外す（sitemap-noindex.xml と同じ）。"""
    oldest = (datetime.strptime(today_iso, "%Y-%m-%d") - timedelta(days=days)).strftime("%Y-%m-%d")
    out: dict[str, str] = {}
    for d, paths in removed.items():
        if not oldest <= d <= today_iso:
            continue
        for p in paths:
            if not exists(p):
                out[p] = max(out.get(p, ""), d)
    rows = [f"<url><loc>{escape(base_url + p)}</loc><lastmod>{d}</lastmod></url>" for p, d in sorted(out.items())]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join(rows) + "</urlset>\n")


def result_badge(stake: int, ret: int, roi: str, hit: bool | None = None) -> tuple[str, str]:
    """レースの結果の一言。（CSSのクラス名, 文言）を返す。
    払戻が購入額と同じときは「元返し」。当日の自動更新が .res.hit を結果の印に使うので、クラスには hit を残す。
    hit は当たり券があるか（None なら払戻の有無で見る）。取消・除外の返還だけで払戻があるレースは不的中にする
    （ワイドの相手が除外されて100円が戻っただけなのに「的中・元返し」と出ていた。2026-12-21）。"""
    if hit is None:
        hit = bool(ret)
    if not hit:
        if not ret:
            return "miss", f"不的中 −{stake:,}円"
        diff = ret - stake
        return "miss", f"不的中・返還あり {'±0' if diff == 0 else f'{diff:+,}'.replace('-', '−')}円"
    if ret < stake:
        return "tg", f"的中 {ret - stake:+,}円（トリガミ）"
    if ret == stake:
        return "hit even", "的中・元返し ±0円"
    return "hit", f"的中 {ret - stake:+,}円・{roi}"


def column_feed(cols: list[dict], limit: int = 15) -> list[tuple[str, str, str]]:
    """RSS に載せるコラム。（パス, 題名, 日付 YYYY-MM-DD）を新しい順に。下書きと日付の無いものは除く。"""
    out = [(f"/column/{c['slug']}/", c["title"], c.get("updated") or c.get("date") or "")
           for c in cols if not c.get("draft")]
    out = [x for x in out if x[2]]
    out.sort(key=lambda x: (x[2], x[0]), reverse=True)
    return out[:limit]


def dir_stats(root: Path) -> dict:
    """フォルダの中身の合計サイズ（バイト）とファイル数。"""
    files = [f for f in Path(root).rglob("*") if f.is_file()]
    return {"bytes": sum(f.stat().st_size for f in files), "files": len(files)}


def favorite_baseline(rows: Iterable[dict]) -> dict:
    """「直前の人気どおりに買った場合」と、サイトの買い目を同じレースで比べる（1番人気の複勝・単勝、1・2番人気のワイド、
    サイトの買い目と同じ形を人気順の印で買った mirror）。
    mirror：サイトが3連複を買ったレース（trio が真）は 1番人気→2・3番人気→2〜5番人気 の3連複、それ以外は1・2番人気のワイド。購入額あたりの回収率。
    rows の各要素：pop（馬番→人気）、payouts（結果の払戻）、stake・ret（サイトの買い目の購入額と払戻）、honmei（◎の馬番）、jra（中央か）。
    人気が無いレース、複勝の払戻がまだ無いレース、サイトが買わなかった（購入額0円）レースは数えない（12/12から、
    AIと人気の見立てが割れたレースは買わないので、基準も買ったレースだけで比べる）。
    戻り値：{"all" | "jra" | "nar": {"n", "fuku", "tan", "wide", "mirror", "site", "same"}}（回収率は%、0件の区分は入れない）。"""
    acc: dict[str, dict] = {}
    for r in rows:
        pop = {str(k): v for k, v in (r.get("pop") or {}).items()}
        fav = next((k for k, v in pop.items() if v == 1), None)
        sec = next((k for k, v in pop.items() if v == 2), None)
        pay = r.get("payouts") or {}
        if fav is None or not pay.get("複勝") or not int(r.get("stake") or 0):
            continue
        fuku = sum(x["yen"] for x in pay.get("複勝", []) if str(x["combo"]) == fav)
        tan = sum(x["yen"] for x in pay.get("単勝", []) if str(x["combo"]) == fav)
        pair = "-".join(sorted((fav, sec), key=int)) if sec is not None else None
        wide = sum(x["yen"] for x in pay.get("ワイド", []) if pair and "-".join(sorted(str(x["combo"]).split("-"), key=int)) == pair)
        m_st, m_rt = 100, wide
        if r.get("trio"):
            by = {v: k for k, v in sorted(pop.items(), key=lambda kv: int(kv[0]), reverse=True)}
            combos = {tuple(sorted((fav, by[a], by[b]), key=int)) for a in (2, 3) for b in (2, 3, 4, 5) if a != b and a in by and b in by}
            won = {tuple(sorted(str(x["combo"]).split("-"), key=int)): x["yen"] for x in pay.get("3連複", [])}
            m_st, m_rt = 100 * len(combos), sum(won.get(c, 0) for c in combos)
        for key in ("all", "jra" if r.get("jra") else "nar"):
            a = acc.setdefault(key, {"n": 0, "m_st": 0, "m_rt": 0, "fuku": 0, "tan": 0, "wide": 0, "stake": 0, "ret": 0, "same": 0})
            a["n"] += 1
            a["fuku"] += fuku
            a["tan"] += tan
            a["wide"] += wide
            a["m_st"] += m_st
            a["m_rt"] += m_rt
            a["stake"] += int(r.get("stake") or 0)
            a["ret"] += int(r.get("ret") or 0)
            a["same"] += str(r.get("honmei")) == fav
    return {k: {"n": a["n"], "fuku": round(a["fuku"] / a["n"], 1), "tan": round(a["tan"] / a["n"], 1),
                "wide": round(a["wide"] / a["n"], 1),
                "mirror": round(a["m_rt"] / a["m_st"] * 100, 1) if a["m_st"] else 0.0,
                "site": round(a["ret"] / a["stake"] * 100, 1) if a["stake"] else 0.0, "same": a["same"]}
            for k, a in acc.items()}


# ---------------- 競馬場ページ：次の開催日（テストは tests/test_venue_today.py） ----------------
_WD = "月火水木金土日"
NIGHT_BEFORE = "前日の21時ごろ"      # 前日夜の回（13時より前に発走するレースと、重賞・WIN5の対象レース）
NOON_OF_DAY = "当日の12時30分ごろ"   # 当日昼の回（それ以外のレース）


def md_wd(date: str) -> str:
    """20261130 → 11月30日（月）"""
    x = datetime.strptime(date, "%Y%m%d")
    return f"{x.month}月{x.day}日（{_WD[x.weekday()]}）"


def _hhmm(post_time) -> str:
    """発走時刻（9:05・13:50）→ 0905・1350。読めなければ空。"""
    s = str(post_time or "").strip()
    h, sep, m = s.partition(":")
    if not sep or not (h.isdigit() and m.isdigit() and len(h) in (1, 2) and len(m) == 2):
        return ""
    return h.zfill(2) + m


def post_key(date: str, post_time) -> str:
    """開催日と発走時刻 → YYYYMMDDHHMM（発走前かどうかを文字の大小で比べる）。時刻が読めなければ空。"""
    t = _hhmm(post_time)
    return date + t if t else ""


def _by_post(cards: list[dict]) -> list[dict]:
    return sorted(cards, key=lambda c: (_hhmm(c.get("post_time")) or "9999", int(c.get("race_no") or 0)))


def next_meeting(cards_by_date: dict[str, list[dict]], now_key: str) -> tuple[str, list[dict]] | None:
    """その競馬場の「次の開催日」と、その日の出馬表（発走の早い順）。
    now_key（YYYYMMDDHHMM）より後に発走するレースがある、いちばん近い日。無ければ今日（now_key の日）の開催。それも無ければ None。
    予想があるかどうかは見ない（出馬表だけで決める）。発走時刻が読めないレースは、開催日が明日以降なら「これから」に数える。"""
    today = now_key[:8]
    for d in sorted(cards_by_date):
        cards = cards_by_date[d] or []
        if d < today or not cards:
            continue
        for c in cards:
            k = post_key(d, c.get("post_time"))
            if (k > now_key) if k else d > today:
                return d, _by_post(cards)
    cards = cards_by_date.get(today) or []
    return (today, _by_post(cards)) if cards else None


def publish_note(date: str, post_time, early: bool, now_key: str) -> str:
    """予想がまだ無いレースに出す文。13時より前に発走するレースと early（重賞・WIN5の対象）は前日の夜、ほかは当日の昼。
    その目安の時刻を過ぎていたら「準備中」とだけ書く（過ぎた時刻を「公開」と書かない）。"""
    t = _hhmm(post_time)
    if early or (t and t < "1300"):
        planned = (datetime.strptime(date, "%Y%m%d") - timedelta(days=1)).strftime("%Y%m%d") + "2100"
        when = NIGHT_BEFORE
    else:
        planned, when = date + "1230", NOON_OF_DAY
    return "予想は準備中" if now_key >= planned else f"予想は{when}公開"


def venue_heads(name: str, date: str, n: int, site: str, banei: bool = False) -> tuple[str, str]:
    """次の開催日がある競馬場ページの (題名, 見出し)。ばんえいは「ばんえい競馬」と「帯広」の両方で探されるので、両方を入れる。"""
    x = datetime.strptime(date, "%Y%m%d")
    label = "ばんえい競馬（帯広）" if banei else f"{name}競馬"
    sep = "" if banei else " "
    return (f"{label}{sep}予想｜{md_wd(date)}全{n}レースのAI予想【今日・次回開催】｜{site}",
            f"{label}のAI予想（{x.month}月{x.day}日・全{n}レース）")


def _first_last(cards: list[dict]) -> tuple[str, str]:
    ts = sorted(t for t in (_hhmm(c.get("post_time")) for c in cards) if t)
    fmt = lambda t: f"{t[:2]}:{t[2:]}"
    return (fmt(ts[0]), fmt(ts[-1])) if ts else ("", "")


def meeting_lead(name: str, date: str, cards: list[dict], n_pred: int) -> str:
    """次の開催日の冒頭の文。出馬表にあることだけを書く（日付で書き、「今日」「明日」は使わない）。"""
    first, last = _first_last(cards)
    out = f"{md_wd(date)}の{name}競馬は全{len(cards)}レース。"
    if first:
        out += f"第1レースは{first}、最終レースは{last}の発走。"
    return out + (f"AI予想は{n_pred}レースを公開している。" if n_pred else "AI予想はまだ公開していない。")


def venue_faq(name: str, date: str, cards: list[dict], t: dict, jra: bool) -> list[tuple[str, str]]:
    """競馬場ページの「よくある質問」：(質問, 答え) の並び。答えは出馬表・成績の集計と、確かめ済みの案内（site/hubfaq.py と同じ文）だけ。"""
    out: list[tuple[str, str]] = []
    first, last = _first_last(cards)
    if first:
        out.append((f"{name}競馬は{md_wd(date)}、何時から？",
                    f"第1レースの発走は{first}、最終レースは{last}。全{len(cards)}レース。発走時刻は変わることがある。"))
    early = "13時より前に発走するレースと、重賞・WIN5の対象レース" if jra else "13時より前に発走するレースと重賞"
    out.append((f"{name}競馬のAI予想はいつ出る？",
                f"{early}は、{NIGHT_BEFORE}に公開する。それ以外のレースは、{NOON_OF_DAY}に公開する（どちらも目安）。"
                "公開したあとも、当日のオッズや馬場の傾向で見直すことがある。全レースの印と買い目を無料で見られる。"))
    if t.get("n"):
        out.append((f"{name}競馬のAI予想の成績は？",
                    f"これまで{t['n']}レースを予想して、回収率は{t['roi']}、◎が3着以内に来た割合は{t['top3']}。"
                    "外れたレースも含めた数字で、買い目を1点100円ずつ買った計算。"))
    out.append((f"{name}競馬の馬券はどこで買える？",
                "JRAのネット投票「即PAT」で買える。JRAが指定する銀行の口座かPayPayがあれば、申し込んだその日から使える。締め切りは発走時刻の1分前。" if jra else
                "地方競馬の馬券は、楽天競馬やSPAT4などのネット投票で買える。会員登録と入金が済んでいれば、当日でも発走の直前まで買える。"))
    return out


def faq_html(items: list[tuple[str, str]], heading: str = "よくある質問") -> str:
    """(質問, 答え) の並び → ページに出す節。無ければ空。"""
    if not items:
        return ""
    import html as _html  # noqa: PLC0415
    return (f"<section class='card' id='faq'><h2>{_html.escape(heading)}</h2>"
            + "".join(f"<h3>{_html.escape(q)}</h3><p>{_html.escape(a)}</p>" for q, a in items) + "</section>")


def faq_ld(items: list[tuple[str, str]]) -> dict:
    """検索エンジン向けの質問と答え（schema.org の FAQPage）。ページに見えている内容と同じものだけ。"""
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in items]}


def meeting_mark(date: str, n: int, n_pred: int) -> str:
    """検索エンジンへの更新の知らせ（IndexNow）用の印。開催日が替わったとき・最初の予想が出たとき・全レースがそろったときだけ変わる
    （予想が1レース増えるたびに知らせない。1開催日につき多くて3回）。"""
    return f"|{date}" + ("" if n_pred <= 0 else "b" if n_pred >= n else "a")


# ---------------- G1の事前評価の見せ方（テストは tests/test_pre_eval.py） ----------------
def pre_eval_mode(pe_date: str, today: str, has_pred: bool) -> str:
    """事前評価の出し方。"table"：これから行われるレースで、確定版の予想がまだ（表で出す）。
    "line"：確定版の予想が出た、またはレースの日を過ぎた（「事前評価では◎〇〇だった」の1行だけ残す）。"""
    return "table" if pe_date >= today and not has_pred else "line"


def pre_eval_owns_title(mode: str, phase: str | None) -> bool:
    """重賞ページの題名を「AI予想｜…の事前評価」にするか。表を出していて、出走馬・枠順の確定（runners・waku）より前だけ
    （確定したあとは「枠順確定」「出走馬確定」の題名を優先する）。"""
    return mode == "table" and phase not in ("runners", "waku")


def pre_eval_rows(pe: dict) -> list[dict]:
    """事前評価の表の行：評価点の高い順（同点は想定勝率の高い順、名前順）。{mark, name, score, win_pct, comment}"""
    mark = {}
    for k, v in (pe.get("marks") or {}).items():
        for nm in (v if isinstance(v, list) else [v]):
            mark.setdefault(nm, k)
    rows = [{"mark": mark.get(h["name"], ""), "name": h["name"], "score": h.get("score"), "win_pct": h.get("win_pct"), "comment": h.get("comment") or ""}
            for h in pe.get("horses") or []]
    return sorted(rows, key=lambda r: (-(r["score"] or 0), -(r["win_pct"] or 0), r["name"]))


# ---------------- WIN5（テストは tests/test_win5.py） ----------------
def win5_leg(days: dict, date: str, venue: str, race_no) -> int | None:
    """そのレースがWIN5の何レース目か（1〜5）。対象でなければ None。days は data/win5.json の "days"。"""
    try:
        no = int(race_no)
    except (TypeError, ValueError):
        return None
    for i, leg in enumerate(((days or {}).get(date) or {}).get("legs") or [], 1):
        if leg.get("venue") == venue and int(leg.get("race_no") or 0) == no:
            return i
    return None


def win5_next(days: dict, today: str) -> str | None:
    """今日を含めて、いちばん近いWIN5の開催日。まだ発表されていなければ None。"""
    return min((d for d in days or {} if d >= today), default=None)


def win5_points(k: int) -> int:
    """5レースとも k 頭ずつ選んだときの点数（k の5乗）。"""
    return k ** 5


def win5_hits(legs: list[dict | None]) -> tuple[int, int]:
    """(◎が1着だったレースの数, 結果が出ているレースの数)。各要素は {"honmei": 馬番, "winner": 1着の馬番} か None（予想が無い）。
    見送りなどで◎が無いレースは、結果が出ていれば分母に数える（当たりには数えない）。"""
    done = [x for x in legs if x and x.get("winner") is not None]
    return sum(1 for x in done if x.get("honmei") is not None and x["honmei"] == x["winner"]), len(done)


def win5_title(date: str, close: str, site: str) -> str:
    return f"WIN5予想｜{md_wd(date)}の対象5レースをAIが予想【締め切り{close}】｜{site}"


# ---------------- 払戻金の一覧・点数計算（テストは tests/test_keisan.py。JavaScript 側は site/keisan.js） ----------------
PAYOUT_ORDER = ("単勝", "複勝", "枠連", "馬連", "ワイド", "馬単", "3連複", "3連単")


def payout_rows(payouts: dict | None, hits: list[str] | None) -> list[dict]:
    """結果の払戻金（data/results の payouts）→ 表の行。並びは単勝・複勝・枠連・馬連・ワイド・馬単・3連複・3連単（ほかは後ろ）。
    span は同じ券種の1行目だけ行数（表の券種の欄をまとめる）、ほかは0。won はこのサイトの買い目で当たった組み合わせ
    （hits は採点の「券種 組み合わせ 金額」の文字列）。"""
    won = set()
    for h in hits or []:
        w = str(h).split()
        if len(w) >= 3 and "返還" not in w[2]:
            won.add((w[0], _norm_combo(w[0], w[1])))
    kinds = [k for k in PAYOUT_ORDER if k in (payouts or {})] + [k for k in (payouts or {}) if k not in PAYOUT_ORDER and not str(k).startswith("_")]
    out: list[dict] = []
    for k in kinds:
        items = [x for x in (payouts or {}).get(k) or [] if isinstance(x, dict) and x.get("combo") is not None and isinstance(x.get("yen"), int)]
        for i, x in enumerate(items):
            out.append({"type": k, "combo": str(x["combo"]), "yen": x["yen"], "span": len(items) if i == 0 else 0,
                        "won": (k, _norm_combo(k, x["combo"])) in won})
    return out


_UNORDERED = {"複勝", "枠連", "ワイド", "馬連", "3連複"}  # scraper/score.py の UNORDERED と同じ


def _norm_combo(kind: str, combo) -> str:
    """組み合わせの書き方をそろえる（scraper/score.py の norm と同じ）。順番の無い券種は小さい番号から並べる。"""
    try:
        parts = [str(int(x)) for x in str(combo).replace("－", "-").split("-") if x.strip()]
    except ValueError:
        return str(combo)
    return "-".join(sorted(parts, key=int) if kind in _UNORDERED else parts)


def _comb(n: int, r: int) -> int:
    from math import comb  # noqa: PLC0415
    return comb(n, r) if 0 <= r <= n else 0


def _perm(n: int, r: int) -> int:
    from math import perm  # noqa: PLC0415
    return perm(n, r) if 0 <= r <= n else 0


def box_points(kind: str, n: int) -> int:
    """ボックスの点数。馬連・ワイド：nC2、馬単：nP2、3連複：nC3、3連単：nP3。"""
    return {"馬連": _comb(n, 2), "ワイド": _comb(n, 2), "馬単": _perm(n, 2), "3連複": _comb(n, 3), "3連単": _perm(n, 3)}.get(kind, 0)


def nagashi_points(kind: str, axis: int, m: int, multi: bool = False) -> int:
    """流しの点数（軸 axis 頭、相手 m 頭）。馬単・3連単の multi はマルチ（軸の着順を入れ替えた分も買う）。
    馬連・ワイド：軸1頭で m。馬単：軸1頭で m（マルチは2m）。3連複：軸1頭で mC2、軸2頭で m。
    3連単：軸1頭（1着固定）で mP2（マルチは3倍）、軸2頭（1・2着固定）で m（マルチは6倍）。"""
    table = {("馬連", 1): m, ("ワイド", 1): m, ("馬単", 1): m * (2 if multi else 1),
             ("3連複", 1): _comb(m, 2), ("3連複", 2): m,
             ("3連単", 1): _perm(m, 2) * (3 if multi else 1), ("3連単", 2): m * (6 if multi else 1)}
    return table.get((kind, axis), 0)


def synthetic_odds(odds: list[float]) -> float | None:
    """合成オッズ：1 ÷（1/オッズ の合計）。どれか1つが当たれば、全体の購入額の何倍が戻るか（払戻をそろえて買ったとき）。"""
    if not odds or any(not isinstance(o, (int, float)) or o <= 0 for o in odds):
        return None
    return round(1 / sum(1 / o for o in odds), 2)


# ---- レースの取りやめ ----
# 主催者が競走を取りやめたとき、楽天競馬の結果は「全頭の着順が『-』・着差の欄が『取止』・払戻なし」で出る
# （2026-12-06 の高知4〜12R・佐賀4〜11R。悪天候）。採点（scraper/score.py）は払戻が無いので voided にして成績から外すが、
# voided は「まだ結果が出ていない」ときも同じ値なので、取りやめかどうかは結果のファイルから見分ける。
VOID_MARKS = frozenset({"取止", "取り止め", "取りやめ", "取止め", "競走取止", "競走取止め", "競走取りやめ"})
SCRATCH_MARKS = frozenset({"取消", "出走取消", "除外", "競走除外"})  # 発走前に取り消し・除外された馬


def race_cancelled(res: dict | None) -> bool:
    """レースそのものが取りやめになったか。res は結果のファイル（data/results/<日付>/<レース>.json）の中身。
    「取止」の馬が1頭以上いて、残りの馬も「取止」か、その前に取消・除外になっていた馬だけ（着順の付いた馬がいない）とき。
    取りやめの前に出走取消になっていた馬は「取消」のまま残る（12/6 の高知9R・佐賀10R）。
    1頭だけの取消・除外や、結果がまだ無い（行が空）のレースは取りやめではない。
    JRA のように結果のページ自体が無い取りやめは、ここでは見分けられない（結果待ちのまま）。"""
    if not res:
        return False
    if res.get("cancelled") is True or res.get("canceled") is True or res.get("status") in VOID_MARKS | {"中止", "不成立"}:
        return True
    marks = [{str(r.get("finish") or "").strip(), str(r.get("margin") or "").strip()}
             for r in res.get("rows") or [] if r.get("number") is not None]
    return (any(m & VOID_MARKS for m in marks)
            and all(m & (VOID_MARKS | SCRATCH_MARKS) for m in marks))


# ---- 古いURL（〇〇.html）に、いまのページと同じ中身を置く ----
def copy_page(out: Path, src: str, dst: str) -> bool:
    """out/<src>/index.html の中身を out/<dst> に書く。元のページがまだ無ければ何も書かず False。
    GitHub Pages は /results に results.html を返す（results/ のページより先）。そこが転送だけのページだと、
    末尾の / を外して読みに来る相手（AIの読み取りツールなど）は空のページしか受け取れない（2026-12-06 に確認）。
    同じ中身を置けば、どちらのURLでも読める。canonical は元のページのもの（末尾 / のURL）がそのまま入る。"""
    f = out / src.strip("/") / "index.html"
    if not f.exists():
        return False
    (out / dst.lstrip("/")).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")
    return True


# ---- 中央の予想を出せなかった日（2026-12-13）----
def no_forecast_days(root: Path) -> list[tuple[str, int]]:
    """中央の結果はあるのに、中央の予想が1つも無い日：[(日付, レース数)]。
    2026-12-12 は、JRAに出馬表の自動取得を断られて中央の予想を出せなかった（結果は後から別の取得元で入れた）。"""
    out = []
    for dd in sorted((root / "data" / "results").glob("2*")):
        n = len(list(dd.glob("jra_*.json")))
        if n and not any((root / "predictions" / dd.name).glob("jra_*.json")):
            out.append((dd.name, n))
    return out


def no_forecast_note(days: list[tuple[str, int]]) -> str:
    """成績ページに出す1行。予想を出せなかった日を隠さない。"""
    if not days:
        return ""
    ds = "、".join(f"{md_wd(d)}の中央競馬{n}レース" for d, n in days)
    return f"{ds}は、出馬表を取得できず予想を出せなかった。この中央のレースは成績には入っていない。"
