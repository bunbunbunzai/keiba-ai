"""検索の入口を増やすページ群（build.py から呼ぶ）。

- /graded/              今週・最近の重賞一覧（中央・地方）
- /graded/<slug>/       重賞ごとの固定ページ（年をまたいで同じURL。「天皇賞秋 AI予想」の受け皿）
- /course/<slug>/       競馬場×芝ダ×距離ごとの、AI予想の成績と当日バイアスの傾向
- /jockey/               騎手ごとの、AIの◎に乗ったときの成績の一覧（騎手ごとのページは 2026-12-04 にやめた）
データが少ないページ（薄いページ）は作らない。
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import defaultdict
from pathlib import Path


def _is_hit(sc: dict) -> bool:
    """当たり券が1点以上あるか（返還だけのレースは的中ではない）。scraper/score.py の is_hit と同じ決まり。"""
    if sc.get("hit_count") is not None:
        return int(sc["hit_count"]) > 0
    return (sc.get("return") or 0) > 0

GRADE_RE = re.compile(r"[\(〔【\[]\s*(G|Jpn|JPN|S|SP|M|H|BG|重賞)\s*([1-3ⅠⅡⅢ]|I{1,3})\s*[\)〕】\]]")
# 出馬表に格付けの記号が出ない地方重賞（主催者の番組で重賞と確認したもの）。名前の前方一致で見る
KNOWN_GRADED = ("黒潮マイルチャンピオンシップ",)
GRADE_NUM = {"Ⅰ": "1", "Ⅱ": "2", "Ⅲ": "3", "I": "1", "II": "2", "III": "3"}

# 主な重賞の英語スラッグ（年をまたいで同じURLにするため）。無いものは名前から作る
GRADED_SLUG = {
    "フェブラリーステークス": "february-stakes", "高松宮記念": "takamatsunomiya-kinen", "大阪杯": "osaka-hai",
    # 中央の重賞名を含む地方の重賞（中央のページと混ざらないよう、先に専用の名前を決めておく）
    "東海菊花賞": "tokai-kikka-sho", "ばんえい菊花賞": "banei-kikka-sho", "黒潮菊花賞": "kuroshio-kikka-sho", "姫山菊花賞": "himeyama-kikka-sho",
    "兵庫クイーンカップ": "hyogo-queen-cup", "ノースクイーンカップ": "north-queen-cup", "兵庫サマークイーン賞": "hyogo-summer-queen-sho",
    "ばんえいオークス": "banei-oaks", "関東オークス": "kanto-oaks", "東海桜花賞": "tokai-oka-sho", "浦和桜花賞": "urawa-oka-sho",
    "西日本ダービー": "nishinihon-derby", "ばんえいダービー": "banei-derby", "黒潮マイルチャンピオンシップ": "kuroshio-mile-championship",
    "桜花賞": "oka-sho", "皐月賞": "satsuki-sho", "天皇賞(春)": "tenno-sho-spring", "NHKマイルカップ": "nhk-mile-cup",
    "ヴィクトリアマイル": "victoria-mile", "優駿牝馬": "oaks", "オークス": "oaks", "東京優駿": "derby", "日本ダービー": "derby",
    "安田記念": "yasuda-kinen", "宝塚記念": "takarazuka-kinen", "スプリンターズステークス": "sprinters-stakes",
    "秋華賞": "shuka-sho", "菊花賞": "kikka-sho", "天皇賞(秋)": "tenno-sho-autumn", "エリザベス女王杯": "queen-elizabeth-cup",
    "マイルチャンピオンシップ": "mile-championship", "ジャパンカップ": "japan-cup", "チャンピオンズカップ": "champions-cup",
    "阪神ジュベナイルフィリーズ": "hanshin-juvenile-fillies", "朝日杯フューチュリティステークス": "asahi-hai-fs",
    "有馬記念": "arima-kinen", "ホープフルステークス": "hopeful-stakes", "中山大障害": "nakayama-daishogai",
    "中山グランドジャンプ": "nakayama-grand-jump", "東京大賞典": "tokyo-daishoten", "帝王賞": "teio-sho",
    "JBCクラシック": "jbc-classic", "JBCスプリント": "jbc-sprint", "JBCレディスクラシック": "jbc-ladies-classic",
    "JBC2歳優駿": "jbc-2yo-yushun", "かしわ記念": "kashiwa-kinen", "川崎記念": "kawasaki-kinen",
    "全日本2歳優駿": "zen-nihon-2yo-yushun", "東京ダービー": "tokyo-derby", "ジャパンダートクラシック": "japan-dirt-classic",
    "南部杯": "nambu-hai", "マイルチャンピオンシップ南部杯": "nambu-hai",
    # JRAのG2・G3・障害重賞（レースガイドの一覧に無いもの）
    "CBC賞": "cbc-sho", "しらさぎステークス": "shirasagi-stakes", "アイルランドトロフィー": "ireland-trophy",
    "アンタレスステークス": "antares-stakes", "エルムステークス": "elm-stakes", "キーンランドカップ": "keeneland-cup",
    "クイーンステークス": "queen-stakes", "チャーチルダウンズカップ": "churchill-downs-cup", "マイラーズカップ": "milers-cup",
    "マーメイドステークス": "mermaid-stakes", "ラジオNIKKEI賞": "radio-nikkei-sho", "レパードステークス": "leopard-stakes",
    "中京2歳ステークス": "chukyo-2yo-stakes", "中京記念": "chukyo-kinen", "中山牝馬ステークス": "nakayama-himba-stakes",
    "京都ジャンプステークス": "kyoto-jump-stakes", "京都ハイジャンプ": "kyoto-high-jump", "京都新聞杯": "kyoto-shimbun-hai",
    "京都牝馬ステークス": "kyoto-himba-stakes", "京阪杯": "keihan-hai", "函館2歳ステークス": "hakodate-2yo-stakes",
    "小倉サマージャンプ": "kokura-summer-jump", "小倉ジャンプステークス": "kokura-jump-stakes", "小倉牝馬ステークス": "kokura-himba-stakes",
    "小倉記念": "kokura-kinen", "平安ステークス": "heian-stakes", "愛知杯": "aichi-hai", "新潟2歳ステークス": "niigata-2yo-stakes",
    "新潟ジャンプステークス": "niigata-jump-stakes", "新潟大賞典": "niigata-daishoten", "東京ジャンプステークス": "tokyo-jump-stakes",
    "東京ハイジャンプ": "tokyo-high-jump", "毎日杯": "mainichi-hai", "葵ステークス": "aoi-stakes", "阪急杯": "hankyu-hai",
    "阪神ジャンプステークス": "hanshin-jump-stakes", "鳴尾記念": "naruo-kinen",
}
try:  # レースガイドの一覧の名前も、同じページに合流させる
    import sys as _sys
    _sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scraper"))
    from race_guides import RACES as _RG
    for _slug, _name, *_ in _RG:
        GRADED_SLUG.setdefault(_name, _slug)
except Exception:  # noqa: BLE001
    _RG = []


_COURSE_INPUTS: tuple = ({}, {}, set())
_COURSE_PAGES: set | None = None  # build_pages の最初に、作るコースページの slug を入れる（無いページへのリンクを出さないため）


def _course_inputs(B, by_date: dict):
    """コースページの材料：サイトの予想（場×芝ダ×距離）と、過去の公式結果の集計（30レース以上）。"""
    import course_stats as CS
    courses = defaultdict(list)
    for d, ps in by_date.items():
        if d < B.STATS_FROM:
            continue
        for p in ps:
            r = p["_race"]
            if not r.get("distance"):
                continue
            surf = "芝" if r.get("surface") == "芝" else "障害" if r.get("surface") == "障" else "ダート"
            courses[(B.venue_of(p), surf, int(r["distance"]))].append((d, p))
    hist = {}
    for (hv, hs, hm), st in CS.collect(30).items():
        hist[CS.course_slug(B.VENUE_SLUG.get(hv, "venue"), hs, hm)] = ((hv, CS.SURF_NAME.get(hs, hs), hm), st)
    site_c = {}
    for (v, surf, dist), items in courses.items():
        vs = B.VENUE_SLUG.get(v, "venue")
        site_c[f"{vs}-{'turf' if surf == '芝' else 'jump' if surf == '障害' else 'dirt'}-{dist}"] = ((v, surf, dist), items)
    ok = set(hist) | {k for k, (_, items) in site_c.items() if sum(1 for _, p in items if B.scored(p) and B.scored(p)["stake"]) >= 5}
    return site_c, hist, ok


def race_guide_html(B, slug: str, show_lead: bool = True) -> str:
    """重賞のレースガイド（data/race_guides、AIがWeb検索で調べて書いたもの）。
    show_lead=False：ページの冒頭ですでにガイドの導入文を出しているとき（同じ文を2回並べない）。"""
    g = B.load_guide(B.ROOT / "data" / "race_guides" / f"{slug}.json")
    if not g:
        return ""
    esc = B.esc
    facts = "".join(f"<tr><th>{esc(x.get('k'))}</th><td>{esc(x.get('v'))}</td></tr>" for x in g.get("facts") or [])
    secs = "".join(f"<h3>{esc(x.get('h'))}</h3><p>{esc(x.get('text'))}</p>" for x in g.get("sections") or [])
    src = "".join(f"<li><a href='{esc(x['url'])}' rel='nofollow noopener' target='_blank'>{esc(x['title'])}</a></li>"
                  for x in g.get("sources") or [] if str(x.get("url", "")).startswith("http"))
    course = (f"<p>このコースの過去のレース結果の傾向：<a href='/course/{g['course_slug']}/'>{esc(g['venue'])}{'芝' if g['surface'] == '芝' else 'ダート' if g['surface'] == 'ダ' else '障害'}{g['distance']}mの傾向</a></p>"
              if g.get("course_slug") and (_COURSE_PAGES is None or g["course_slug"] in _COURSE_PAGES) else "")
    return (f"<section class='card'><h2>{esc(g['name'])}のレースガイド</h2>" + (f"<p>{esc(g['lead'])}</p>" if show_lead else "")
            + (f"<div class='scroll'><table class='facts'><tbody>{facts}</tbody></table></div>" if facts else "") + secs + course
            + (f"<p class='meta'>出典：</p><ul class='meta'>{src}</ul>" if src else "")
            + f"<p class='meta'>公開情報と過去のレース結果をもとにAIが{esc(g['updated'])}にまとめたガイド。施行条件は年によって変わることがあるので、正式な情報は主催者の発表を確認してほしい。</p></section>")



def feature_links() -> dict[str, tuple[str, str]]:
    """重賞の名前（例：有馬記念）→ (特集の入口記事の slug, 特集名)。重賞ページから特集へ案内するため。"""
    try:
        import column
    except Exception:  # noqa: BLE001
        return {}
    hubs = {c.get("series"): c["slug"] for c in column.columns()
            if not c["draft"] and c.get("series") in column.FEATURE_IDS and str(c.get("order")) == "1"}
    out = {}
    for sid, head, _ in column.FEATURE_SERIES:
        name = re.sub(r"\d{4}.*$", "", head.replace("特集：", "")).strip()
        if sid in hubs and name:
            out[name] = (hubs[sid], head.replace("特集：", ""))
    # 1レース1シリーズの特集まとめ（2027年〜。頭書きに race_name がある）：これから行われるレースの分だけ、重賞ページから案内する
    import weekly  # noqa: PLC0415
    for c in column.columns():
        if (not c["draft"] and c["slug"].endswith("-guide") and c.get("race_name") and c.get("series") in weekly.FEATURE_RACE
                and (c.get("race_date") or "") >= (weekly.TODAY or "")):
            out[c["race_name"]] = (c["slug"], f"{c['race_name']}{str(c['series'])[-4:]}")
    return out


_GDATA = None


def graded_google_visible(root, slug: str) -> bool:
    """Google に見せる重賞ページ（/graded/<slug>/。2026-12-11〜）：レースガイド（data/race_guides/<slug>.json）があるレースだけ。
    ガイドの無い重賞のページは、年ごとのAI予想の一覧（いまは1年分）とデータ記事へのリンクだけで、本文が数百字しかない。"""
    return (Path(root) / "data" / "race_guides" / f"{slug}.json").exists()


def gdata_notice(esc, slug: str) -> str:
    """重賞ページに出す、そのレースの「過去10年データ記事」（columns の series: gdata）へのリンク。"""
    global _GDATA
    if _GDATA is None:
        _GDATA = {}
        try:
            import column
            for c in column.columns():
                if not c["draft"] and c.get("series") == "gdata" and c.get("race"):
                    _GDATA.setdefault(c["race"], []).append(c)
        except Exception:  # noqa: BLE001
            pass
    arts = sorted(_GDATA.get(slug) or [], key=lambda c: int(c.get("order") or 0))
    if not arts:
        return ""
    label = {"kako-kekka": "過去の結果一覧", "ninki-waku": "人気・枠順・脚質の傾向", "nenrei-kishu": "年齢・性別・騎手・厩舎の傾向", "jinx": "ジンクス（今年も続くか）", "zenso": "前走別の成績（ローテーション）"}
    return ("<section class='card'><h2>過去20年のデータ</h2><ul>"
            + "".join(f"<li><a href='/column/{c['slug']}/'>{esc(label.get(c.get('kind'), c.get('title', '')))}</a></li>" for c in arts)
            + "</ul><p class='meta'>JRA公式の全着順から集計した記事。</p></section>")


def _next(slug: str) -> str:
    """重賞ページの冒頭：今年のこのレースのAI予想と「AI vs あなた」へ（予想がまだなら公開予定と今週末のまとめへ）。"""
    import weekly  # noqa: PLC0415
    return weekly.next_card("graded", slug=slug, here_graded=True, hub=weekly.hub_of(slug))


def feature_notice(esc, name: str, links: dict) -> str:
    hit = links.get(name)
    if not hit:
        return ""
    return f"<p class='notice'><a href='/column/{hit[0]}/'>特集「{esc(hit[1])}」を読む →</a></p>"


def _pic_banner(B, p: dict, d: str) -> str:
    """重賞ページの見出しの絵（ban-<slug>.jpg の slug）。コース・季節・時間帯で選ぶ。"""
    r = p.get("_race") or {}
    pic = B.race_pic(f"{r.get('race_name') or ''} {p.get('race_name') or ''}", B.venue_of(p), r.get("surface") or "",
                     r.get("distance"), r.get("post_time") or "", d)
    return "banei" if pic.startswith("col-banei") else pic

def nfkc(s) -> str:
    return unicodedata.normalize("NFKC", s or "")


# 格付けの記号が無いレースを「重賞」と見なすのは、名前に区分として「重賞」と書かれているときだけ。
# 「準重賞」と、「重賞開催日は…」のようにレース名の文の中に出てくるだけのものは重賞ではない。
PLAIN_GRADED_RE = re.compile(r"(?<!準)重賞(?:競走)?(?![ぁ-んァ-ヶ一-龥])")


def grade_of(race: dict, name: str = "") -> str | None:
    g = race.get("grade")
    if g and str(g).upper().startswith(("G", "J・G")):
        return str(g)
    text = nfkc(" ".join(str(x or "") for x in (name, race.get("race_name"), race.get("title_text"))))
    m = GRADE_RE.search(text)
    if m:
        return f"{m.group(1)}{GRADE_NUM.get(m.group(2), m.group(2))}"
    if PLAIN_GRADED_RE.search(text) or text.lstrip().startswith(KNOWN_GRADED):
        return "重賞"
    return None


_JOCKEYS: dict | None = None
_MARKS_RE = re.compile(r"^[\s☆★▲△◇◆]+")


def jockey_name(name, jockey_id=None) -> str:
    """騎手名の表示用：見習いの印（▲☆など）を外し、地方の3文字の略称は正式な氏名に直す（data/jockeys.json に入っている分だけ）。

    略称が同じ騎手が2人以上いるときは、騎手の番号（jockey_id）が分かる場合だけ直す。
    """
    global _JOCKEYS
    n = _MARKS_RE.sub("", str(name or "")).strip()
    if not n:
        return n
    if _JOCKEYS is None:
        import json
        f = Path(__file__).resolve().parent.parent / "data" / "jockeys.json"
        by_id = (json.loads(f.read_text(encoding="utf-8")).get("by_id") or {}) if f.exists() else {}
        by_abbr: dict = defaultdict(set)
        for v in by_id.values():
            if v.get("name") and v.get("abbr"):
                by_abbr[v["abbr"]].add(v["name"])
        _JOCKEYS = {"id": by_id, "abbr": {k: next(iter(v)) for k, v in by_abbr.items() if len(v) == 1}}
    hit = _JOCKEYS["id"].get(str(jockey_id)) if jockey_id else None
    if hit and hit.get("name"):
        return hit["name"]
    return _JOCKEYS["abbr"].get(n, n)


def clean_name(name: str) -> str:
    """「第174回 天皇賞(秋) 3歳以上…」→「天皇賞(秋)」。地方の（Ｓ２）等や条件も外す。"""
    n = nfkc(name)
    n = re.sub(r"^第\d+回\s*", "", n)
    n = GRADE_RE.sub("", n)
    n = re.split(r"\s+(?:\d歳|[23]上|オープン|サラ|混合|一般|選抜)", n)[0]
    n = re.sub(r"競走$", "", n).strip()
    n = re.sub(r"\s*重賞\s*\d*$", "", n).strip()  # 地方の「楠賞 重賞1」のような表記
    return n


JRA_VENUE_SLUGS = {"sapporo", "hakodate", "fukushima", "niigata", "tokyo", "nakayama", "chukyo", "kyoto", "hanshin", "kokura"}


def graded_slug(name: str, venue_slug: str) -> str:
    """重賞ページの名前（URL）。venue_slug が "x" のときは中央の成績ページの名前として扱う。

    名前の一部が一致するだけで同じレースと見なすのは中央の競馬場だけ（「サウジアラビアロイヤルカップ富士ステークス」の
    ような冠名つきの正式名のため）。地方には「東海菊花賞」「兵庫クイーンカップ」「関東オークス」のように中央の重賞名を
    含む別のレースが多いので、区切りのあとに重賞名がそのまま続いて終わるとき（「○○賞典 川崎記念」）だけ同じレースと見なす。
    """
    n = clean_name(name)
    if n in GRADED_SLUG:
        return GRADED_SLUG[n]
    central = venue_slug in JRA_VENUE_SLUGS or venue_slug == "x"
    for k, v in GRADED_SLUG.items():
        if (k in n) if central else bool(re.search(r"(?:^|[\s)])" + re.escape(k) + "$", n)):
            return v
    return f"{venue_slug}-{hashlib.md5(n.encode()).hexdigest()[:8]}"


def short_id(s: str) -> str:
    return hashlib.md5(s.encode()).hexdigest()[:10]


def pct(a, b) -> str:
    return f"{100 * a / b:.1f}%" if b else "―"


PRE_DAYS = 35     # レースのこの日数前から、題名に年と「AI予想」を入れる（過去データの記事を出し始めるのと同じ）
PRE_DAYS_G1 = 45  # G1は早くから「レース名＋年」で調べられる（有馬記念はファン投票のころから）
RESULT_DAYS = 14  # レースのあとこの日数は、題名を「結果とAI予想の答え合わせ」にする（日程の取り込みも14日前まで）


def _winner(B, p: dict) -> tuple[str, str]:
    """予想したレースの1着馬の名前と人気（結果が出ていなければ空）。"""
    rows = (p.get("_result") or {}).get("rows") or []
    num = next((x.get("number") for x in rows if str(x.get("finish")) == "1"), None)
    if num is None:
        return "", ""
    h = next((x for x in p["_race"].get("horses") or [] if x.get("number") == num), {})
    return B.horse_name(p, num) or h.get("name") or "", str(h.get("popularity") or "")


def graded_phase(B, slug: str, name: str, g: str, et, has_gdata: bool) -> dict | None:
    """_graded_phase の結果に、その題名になった日（サイトマップの更新日に使う）を足す。"""
    from datetime import datetime, timedelta  # noqa: PLC0415
    ph = _graded_phase(B, slug, name, g, et, has_gdata)
    if ph:
        back = {"pre": PRE_DAYS_G1 if g == "G1" else PRE_DAYS, "pred": 2, "result": 0}[ph["phase"]]
        x = min(datetime.strptime(ph["date"], "%Y%m%d") - timedelta(days=back), datetime.strptime(B.TODAY, "%Y%m%d"))
        ph["since"] = x.strftime("%Y-%m-%d")
    return ph


def _phase_day(ph: dict | None) -> str:
    return (ph or {}).get("since", "")


def _graded_phase(B, slug: str, name: str, g: str, et, has_gdata: bool) -> dict | None:
    """重賞ページの題名・見出し・説明文を、レースまでの日数と結果の有無で切り替える。
    検索は「レース名＋年」「＋予想」「＋結果」で調べる人が多い。時期の外れたとき（次の年の日程がまだ）は None（いつもの題名）。
    pre：PRE_DAYS日前から（出走予定馬が出ていればその頭数も）、pred：AI予想を公開済みで発走前、result：結果が出てからRESULT_DAYS日。"""
    import weekly  # noqa: PLC0415
    from datetime import datetime  # noqa: PLC0415
    today = B.TODAY
    span = "過去20年" if has_gdata else "過去"
    days_to = lambda d: (datetime.strptime(d, "%Y%m%d") - datetime.strptime(today, "%Y%m%d")).days
    sch = sorted(weekly.SCHED_BY_SLUG.get(slug) or [], key=lambda r: r["date"])
    preds = {d: p for d, p, *_ in weekly.PREDS.get(slug) or []}
    up = [r for r in sch if r["date"] >= today and days_to(r["date"]) <= (PRE_DAYS_G1 if g == "G1" else PRE_DAYS)]
    done = [r for r in sch if r["date"] <= today and -days_to(r["date"]) <= RESULT_DAYS]
    r = up[0] if up else (done[-1] if done else None)
    if not r:
        return None
    d, y = r["date"], r["date"][:4]
    p = preds.get(d)
    win, pop = _winner(B, p) if p else ("", "")
    where = f"{r.get('venue', '')}{r.get('course', '')}"
    if p and win:  # 結果が出た
        hon = p.get("marks", {}).get("◎")
        sc = B.scored(p)
        res = ("的中（回収率" + B.roi_txt(sc["stake"], sc["return"]) + "）") if sc and sc.get("stake") and sc.get("return") else "不的中" if sc and sc.get("stake") else "見送り"
        return {"phase": "result", "date": d,
                "title": f"{name}{y}の結果とAI予想の答え合わせ・{span}の傾向", "h1": f"{name}{y}の結果とAI予想（{g}）",
                "desc": f"{y}年の{name}は{win}が1着" + (f"（{pop}番人気）" if pop else "") + f"。このサイトのAI予想は◎{hon}{B.horse_name(p, hon)}で{res}。"
                        f"全頭の評価点・買い目と、{span}の傾向をまとめている。"}
    if not up:  # 予想していないレースが終わったあと
        return {"phase": "result", "date": d, "title": f"{name}{y}の結果と{span}の傾向", "h1": f"{name}{y}の結果と傾向（{g}）",
                "desc": f"{name}{y}（{weekly.day_jp(d)}・{where}）の結果と、{span}の人気・枠・前走のデータ。"}
    if p:  # 予想を公開済み（発走前、または結果の反映待ち）
        hon = p.get("marks", {}).get("◎")
        return {"phase": "pred", "date": d,
                "title": f"【AI予想】{name}{y} 全頭診断と買い目・{span}の傾向", "h1": f"{name}{y} AI予想と傾向（{g}）",
                "desc": f"{name}{y}（{weekly.day_jp(d)}・{where}）のAI予想は◎{hon}{B.horse_name(p, hon)}。全頭の評価点・印・買い目と、{span}の傾向をまとめている。"}
    pe = weekly.pre_eval_head(slug)
    if pe and pe["date"] == d:  # 枠順が出る前の「AIの事前評価」を出している（出走馬・枠順の確定後は、下の題名に譲る）
        return {"phase": "pre", "date": d,
                "title": f"{name}{y} AI予想｜{pe['kind']}{pe['n']}頭の事前評価と{span}の傾向", "h1": f"{name}{y} AI予想・事前評価と傾向（{g}）",
                "desc": f"{name}{y}（{weekly.day_jp(d)}・{where}）のAIの事前評価。暫定の上位は{'、'.join(pe['top'])}。"
                        f"{pe['kind']}{pe['n']}頭を枠順が出る前に採点した。確定版のAI予想は{weekly.publish_when(d, slug)}。"}
    if et:  # 出走予定馬（JRA発表）が出ていて、予想はまだ
        return {"phase": "pre", "date": d, "title": f"{et[0]}とAI予想・{span}の傾向", "h1": f"{et[0]}とAI予想（{g}）", "desc": et[1]}
    md = f"{int(d[4:6])}月{int(d[6:8])}日"
    return {"phase": "pre", "date": d,
            "title": f"{name}{y}のAI予想と{span}の傾向（{md}）", "h1": f"{name}{y}のAI予想と傾向（{g}・{md}）",
            "desc": f"{name}{y}は{weekly.day_jp(d)}に{where}で行われる。このサイトのAI予想は{weekly.publish_when(d, slug)}。"
                    f"{span}の人気・枠・前走のデータとレースの特徴をまとめている。"}


_JRA_VENUE_NAMES = ("札幌", "函館", "福島", "新潟", "東京", "中山", "中京", "京都", "阪神", "小倉")


def aff_kind(grade, venue: str = "") -> str:
    """重賞ページに置くPRの種類。nar：地方の競馬場で行うレース（楽天競馬で買える）、jra：中央のレース（競馬最強の法則WEB）。
    競馬場が分かるときは競馬場で決める。格付けだけで決めると、東京大賞典（格付けは「G1」・大井）が中央のレース扱いになり、
    買えるサイトの案内が出ていなかった（2026-12-07 まで）。競馬場が分からないときは、今までどおり格付けで決める。"""
    v = str(venue or "").replace("競馬場", "").strip()
    if v:
        return "jra" if v in _JRA_VENUE_NAMES else "nar"
    g = str(grade)
    return "nar" if g.startswith("Jpn") or not g.startswith(("G", "J")) else "jra"


def build_pages(B, by_date: dict, today: str) -> dict[str, str]:
    """B は build モジュール（page・write・esc などを使う）。{path: lastmod} を返す。"""
    global _COURSE_PAGES, _COURSE_INPUTS
    _COURSE_INPUTS = _course_inputs(B, by_date)
    _COURSE_PAGES = _COURSE_INPUTS[2]
    esc, write, page, jsonld = B.esc, B.write, B.page, B.jsonld
    lastmod: dict[str, str] = {}
    iso = lambda d: f"{d[:4]}-{d[4:6]}-{d[6:8]}"

    # ---------- 重賞 ----------
    feats = feature_links()
    graded = defaultdict(list)  # slug -> [(date, p, name, grade)]
    for d, ps in by_date.items():
        for p in ps:
            name = p.get("race_name") or p["_race"].get("race_name") or p["_race"].get("title_text") or ""
            g = grade_of(p["_race"], name)
            if not g:
                continue
            v = B.venue_of(p)
            slug = graded_slug(name, B.VENUE_SLUG.get(v, "venue"))
            p["_graded"] = (slug, clean_name(name), g)
            graded[slug].append((d, p, clean_name(name), g))
    rows_all = []
    for slug, items in graded.items():
        items.sort(key=lambda x: x[0], reverse=True)
        d0, p0, name, g = items[0]
        v = B.VENUE_NAME.get(B.venue_of(p0), B.venue_of(p0))
        lis = []
        for d, p, _, _ in items:
            sc = B.scored(p)
            res = ""
            if sc and sc["stake"]:
                res = (f"的中・回収率{B.roi_txt(sc['stake'], sc['return'])}" if _is_hit(sc) else "不的中")
            hon = p.get("marks", {}).get("◎")
            lis.append(f"<li><a href='{B.race_path(d, p)}'><span>{int(d[:4])}年 {esc(B.fmt_date(d))}</span>"
                       f"<span>◎{esc(hon)} {esc(B.horse_name(p, hon))}　{esc(res)}</span></a></li>")
        path = f"/graded/{slug}/"
        latest = items[0]
        hon = latest[1].get("marks", {}).get("◎")
        lead = (f"{name}（{g}・{v}）のAI予想。{int(latest[0][:4])}年は◎{hon}{B.horse_name(latest[1], hon)}"
                f"（{B.fmt_date(latest[0])}）。全頭の評価点・印・買い目と、確定後の的中・回収率を年ごとに記録している。")
        import weekly  # noqa: PLC0415
        et = weekly.entries_title(slug)  # 出走予定馬が出ていて、今年の予想がまだのとき
        ph = graded_phase(B, slug, name, g, et, bool(weekly.GDATA.get(slug)))
        h1 = ph["h1"] if ph else (et[0] + "とAI予想（" + g + "）" if et else name + " AI予想と傾向（" + g + "）")
        body = (f"<p class='crumb'><a href='/'>トップ</a> › <a href='/graded/'>重賞</a> › {esc(name)}</p>"
                f"<h1>{esc(h1)}</h1>{B.banner(_pic_banner(B, p0, d0), name)}<p class='answer'>{esc(lead)}</p>"
                + _next(slug) + weekly.pre_eval_section(slug) + weekly.live_section(slug) + feature_notice(esc, name, feats) + gdata_notice(esc, slug) + race_guide_html(B, slug) +
                f"<section class='card'><h2>年ごとのAI予想と結果</h2><ul class='days'>{''.join(lis)}</ul></section>"
                f"<p class='meta'>毎年このページに追加される。最新の予想はレース当日の昼（重賞は前日夜にも）公開。</p>"
                + B.aff_line(aff_kind(g, B.venue_of(p0)))
                + B.x_follow("graded") + B.share_links(B.BASE_URL + path, f"{name}のAI予想と傾向（{g}）", f"競馬全頭ログ,{name.replace('(', '').replace(')', '')}"))
        ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": B.SITE_NAME, "item": B.BASE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "重賞", "item": B.BASE_URL + "/graded/"},
            {"@type": "ListItem", "position": 3, "name": name, "item": B.BASE_URL + path}]}
        title = (ph["title"] if ph else f"{et[0]}とAI予想・過去の結果" if et else f"{name}の傾向・過去の結果とAI予想の記録")
        # Google に見せるのは、レースガイドがある重賞だけ（2026-12-11〜）。ガイドの無い重賞は「年ごとの予想の一覧」だけの薄いページなので
        # Google にだけ載せない（ガイドができれば自動で戻る）。Bing などへの知らせは今までどおり（B.BING_ONLY）
        vis = graded_google_visible(B.ROOT, slug)
        hid = None if vis else (B.sitekit.GOOGLE_OFF_SINCE if items[-1][0] <= B.sitekit.GOOGLE_OFF_SINCE.replace("-", "") else "")
        write(path, page(f"{title}｜{B.SITE_NAME}", body, path, desc=(ph["desc"] if ph else et[1] if et else lead)[:120], head_extra=jsonld(ld),
                         noindex=False if vis else "google", hidden=hid, ads=vis))  # ガイドの無い薄いページには広告コードを入れない
        (lastmod if vis else B.BING_ONLY)[path] = max(iso(items[0][0]), weekly.entries_date(slug), weekly.pre_eval_date(slug), _phase_day(ph))
        rows_all.append((latest[0], latest[1], name, g, slug))
    # 予想がまだ無い重賞も、ガイドがあればページを作る（レース前から検索の受け皿にする）
    guide_only = []
    for slug, name, g, venue, *_ in _RG:
        if slug in graded or not (B.ROOT / "data" / "race_guides" / f"{slug}.json").exists():
            continue
        gd = B.load_guide(B.ROOT / "data" / "race_guides" / f"{slug}.json") or {}
        path = f"/graded/{slug}/"
        import weekly  # noqa: PLC0415
        et = weekly.entries_title(slug)
        ph = graded_phase(B, slug, name, g, et, bool(weekly.GDATA.get(slug)))
        h1 = ph["h1"] if ph else (et[0] + "と傾向（" + g + "）" if et else name + "の傾向とレースガイド（" + g + "）")
        nx = _next(slug)
        # 冒頭の箱が公開予定の日を出しているときは、末尾の一般的な案内（前日夜または当日昼）を出さない（2つの言い方が食い違うため。2026-12-13）
        tail = "" if "公開予定" in nx else "<p class='meta'>このレースのAI予想（全頭の評価点・印・買い目）は、レースの前日夜または当日昼にこのページに追加される。</p>"
        body = (f"<p class='crumb'><a href='/'>トップ</a> › <a href='/graded/'>重賞</a> › {esc(name)}</p>"
                f"<h1>{esc(h1)}</h1><p class='answer'>{esc(gd.get('lead', ''))}</p>"
                + nx + weekly.pre_eval_section(slug) + weekly.live_section(slug) + feature_notice(esc, name, feats) + gdata_notice(esc, slug) + race_guide_html(B, slug, show_lead=not gd.get("lead"))
                + tail)
        body += B.aff_line(aff_kind(g, venue))
        body += B.x_follow("graded") + B.share_links(B.BASE_URL + path, f"{name}の傾向とレースガイド（{g}）", f"競馬全頭ログ,{name.replace('(', '').replace(')', '')}")
        ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": B.SITE_NAME, "item": B.BASE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "重賞", "item": B.BASE_URL + "/graded/"},
            {"@type": "ListItem", "position": 3, "name": name, "item": B.BASE_URL + path}]}
        title = ph["title"] if ph else (f"{et[0]}と傾向・過去の結果" if et else f"{name}の傾向・過去の結果とレースガイド")
        write(path, page(f"{title}｜{B.SITE_NAME}", body, path, desc=(ph["desc"] if ph else et[1] if et else gd.get("lead", ""))[:120], head_extra=jsonld(ld)))
        lastmod[path] = max(gd.get("updated") or "", weekly.entries_date(slug), weekly.pre_eval_date(slug), _phase_day(ph)) or None
        guide_only.append((slug, name, g, venue))
    rows_all.sort(key=lambda x: (x[0], x[1]["_race"].get("post_time") or ""), reverse=True)
    upcoming = [r for r in rows_all if r[0] >= today]
    past = [r for r in rows_all if r[0] < today][:40]

    def glist(rows):
        return "<ul class='races'>" + "".join(
            f"<li><a href='/graded/{r[4]}/'><span class='rt'>{esc(B.md(r[0]))}</span>"
            f"<span class='rno'>{esc(B.venue_of(r[1]))}{B.race_no(r[1])}R</span><span class='hon'>{esc(r[2])}（{esc(r[3])}）"
            f"　◎{esc(r[1].get('marks', {}).get('◎'))} {esc(B.horse_name(r[1], r[1].get('marks', {}).get('◎')))}</span></a></li>"
            for r in rows) + "</ul>"

    def soon(r):  # 予想がまだの重賞：いつ公開するか
        return (f"<li><a href='{esc(r['href'])}' data-ns='graded-index' data-ns-to='coming'><span class='rt'>{esc(B.md(r['date']))}</span>"
                f"<span class='rno'>{esc(r['venue'])}</span><span class='hon'>{esc(r['name'])}（{esc(r['grade'])}）"
                f"<small class='soonp'>AI予想は{esc(r['when'])}</small></span></a></li>")

    import weekly  # noqa: PLC0415
    # 予想を出したレースと、これから出すレースを日付順に1つの一覧にする
    ahead = sorted([(r[0], 0, glist([r])[len("<ul class='races'>"):-len("</ul>")]) for r in reversed(upcoming)]
                   + [(r["date"], 1, soon(r)) for r in weekly.coming()], key=lambda x: x[:2])
    body = ("<p class='crumb'><a href='/'>トップ</a> › 重賞</p><h1>今週の重賞 AI予想一覧</h1>" + B.banner("graded") +
            "<p class='answer'>中央（GⅠ〜GⅢ）と地方（Jpn・S格付け）の重賞のAI予想をまとめている。レース名をクリックすると、そのレースの毎年の予想と結果をまとめたページが開く。</p>"
            "<p class='notice'><a href='/weekend/' data-ns='graded-index' data-ns-to='weekend'><b>今週末の競馬まとめ</b></a>　今週の重賞のAI予想の公開予定・特集・先週の結果を1ページで（毎週更新）。</p>"
            + (f"<section class='card'><h2>これからの重賞</h2><ul class='races'>{''.join(x[2] for x in ahead)}</ul></section>" if ahead else "")
            + (f"<section class='card'><h2>最近の重賞</h2>{glist(past)}</section>" if past else "<p>まだありません。</p>")
            + (("<section class='card'><h2>重賞のレースガイド（傾向・前哨戦・予想のポイント）</h2><ul class='days'>"
                + "".join(f"<li><a href='/graded/{sl}/'><span>{esc(nm)}</span><span>{esc(gr)}・{esc(vn)}</span></a></li>" for sl, nm, gr, vn in guide_only)
                + "</ul></section>") if guide_only else ""))
    write("/graded/", page(f"今週の重賞 AI予想一覧（中央・地方）｜{B.SITE_NAME}", body, "/graded/",
                           desc="今週の重賞（GⅠ・GⅡ・GⅢ、地方のJpn・S格付け）のAI予想一覧。全頭診断・印・買い目と過去の結果。"))
    lastmod["/graded/"] = iso(today)

    # ---------- コース別（場×芝ダ×距離） ----------
    import course_stats as CS
    site_c, hist = _COURSE_INPUTS[0], _COURSE_INPUTS[1]
    notes_dir = B.ROOT / "data" / "course_notes"
    clist = []
    for slug in sorted(set(site_c) | set(hist)):
        (v, surf, dist), items = site_c[slug] if slug in site_c else (hist[slug][0], [])
        done = [B.scored(p) for _, p in items if B.scored(p) and B.scored(p)["stake"]]
        h = hist.get(slug)
        if len(done) < 5 and not h:  # どちらのデータも少ないコースは作らない
            continue
        path = f"/course/{slug}/"
        vn = B.VENUE_NAME.get(v, v)
        name = f"{vn}{surf}{dist}m"
        note = B.load_json(notes_dir / f"{slug}.json") if (notes_dir / f"{slug}.json").exists() else None
        parts, lead_bits = [], []
        if h:
            st = h[1]
            if note:
                lead_bits.append(note["lead"])
                parts.append("<section class='card'><h2>このコースの傾向（AIの解説）</h2><ul>" + "".join(f"<li>{esc(x)}</li>" for x in note["points"]) + "</ul>"
                             + (f"<p>{esc(note['howto'])}</p>" if note.get("howto") else "")
                             + f"<p class='meta'>過去の公式レース結果{note['races']}レースの集計をもとに、AIが{esc(note['updated'])}に書いた解説。</p></section>")
            lay = B.load_json(B.ROOT / "data" / "course_layout" / f"{slug}.json")
            if lay:
                lf = "".join(f"<tr><th>{esc(x.get('k'))}</th><td>{esc(x.get('v'))}</td></tr>" for x in lay.get("facts") or [])
                ls_ = "".join(f"<li><a href='{esc(x['url'])}' rel='nofollow noopener' target='_blank'>{esc(x['title'])}</a></li>"
                              for x in lay.get("sources") or [] if str(x.get("url", "")).startswith("http"))
                parts.append("<section class='card'><h2>コースの形</h2>" + (f"<div class='scroll'><table class='facts'><tbody>{lf}</tbody></table></div>" if lf else "")
                             + f"<p>{esc(lay['text'])}</p>" + (f"<p class='meta'>出典：</p><ul class='meta'>{ls_}</ul>" if ls_ else "")
                             + f"<p class='meta'>公開情報をもとにAIが{esc(lay['updated'])}にまとめたもの。コースは改修で変わることがある。</p></section>")
            parts.append(f"<section class='card'><h2>過去のレース結果の集計（{esc(CS.fd(st['first']))}〜{esc(CS.fd(st['last']))}・{st['races']}レース）</h2>"
                         + CS.tables_html(st, esc)
                         + "<p class='meta'>主催者が公開したレース結果から集計（AIの予想とは無関係）。人気は確定オッズの順位。馬番の位置はその年の頭数で3つに分けた。</p></section>")
        if len(done) >= 5:
            st_, rt = sum(x["stake"] for x in done), sum(x["return"] for x in done)
            win = sum(1 for x in done if str(x.get("honmei_finish")) == "1")
            top3 = sum(1 for x in done if str(x.get("honmei_finish")) in ("1", "2", "3"))
            lead_bits.append(f"このサイトのAI予想は{len(done)}レースで回収率{B.roi_txt(st_, rt)}、◎の勝率{pct(win, len(done))}・3着内率{pct(top3, len(done))}。")
            recent = sorted(items, key=lambda x: x[0], reverse=True)[:20]
            parts.append(f"<section class='card'><h2>このサイトのAI予想の成績</h2><div class='kpis'><div><b>{len(done)}</b><span>予想したレース</span></div>"
                         f"<div><b>{B.roi_txt(st_, rt)}</b><span>回収率</span></div><div><b>{pct(win, len(done))}</b><span>◎の勝率</span></div>"
                         f"<div><b>{pct(top3, len(done))}</b><span>◎の3着内率</span></div></div>"
                         f"<ul class='races rlist'>{''.join(B.race_item(d, p) for d, p in recent)}</ul>"
                         f"<p class='meta'>{esc(B.fmt_date(B.STATS_FROM))}以降のレース（「見送り」は除く）。買い目を1点100円ずつ買ったとして計算。</p></section>")
        lead = "".join(lead_bits) or f"{name}の過去のレース結果の集計。"
        body = (f"<p class='crumb'><a href='/'>トップ</a> › <a href='/course/'>コース別</a> › {esc(name)}</p>"
                f"<h1>{esc(name)}の傾向（人気・枠・脚質・配当）</h1>" + B.banner(B.venue_pic(v, surf, dist, today), name) + f"<p class='answer'>{esc(lead)}</p>" + "".join(parts)
                + f"<p class='meta'><a href='{B.venue_path(v)}'>{esc(vn)}競馬の予想一覧</a>・<a href='/course/'>ほかのコース</a></p>")
        # Google に見せるのは、公式の過去成績の集計があるコースだけ（2026-12-11〜）。このサイトの予想数だけのコース（地方など）は
        # 数レース分の表だけの薄いページなので、Google にだけ載せない（Bing などへの知らせは今までどおり：B.BING_ONLY）
        write(path, page(f"{name}の傾向｜人気・枠・脚質・配当のデータ｜{B.SITE_NAME}", body, path, desc=lead[:120],
                         noindex=False if h else "google", hidden=None if h else B.sitekit.GOOGLE_OFF_SINCE))
        (lastmod if h else B.BING_ONLY)[path] = iso(max([d for d, _ in items] + ([h[1]["last"]] if h else [])))
        clist.append((vn, surf, dist, path, (h[1]["races"] if h else 0), B.roi_txt(sum(x["stake"] for x in done), sum(x["return"] for x in done)) if len(done) >= 5 else ""))
    clist.sort()
    write("/course/", page(f"コース別 AI予想の成績と傾向｜{B.SITE_NAME}",
                           "<p class='crumb'><a href='/'>トップ</a> › コース別</p><h1>コース別のAI予想成績と傾向</h1>" + B.banner("course") +
                           "<p class='answer'>競馬場・芝ダート・距離ごとに、過去のレース結果から人気・枠・脚質・配当の傾向をまとめ、AIの解説と、このサイトのAI予想の成績を載せている。</p>"
                           "<ul class='days'>" + "".join(f"<li><a href='{c[3]}'><span>{esc(c[0])} {esc(c[1])}{c[2]}m</span><span>{'過去' + str(c[4]) + 'レース' if c[4] else ''}{'・AI予想の回収率' + c[5] if c[5] else ''}</span></a></li>" for c in clist) + "</ul>",
                           "/course/", desc="競馬場・芝ダート・距離ごとのコース別データ。過去のレース結果から見た人気・枠・脚質・配当の傾向と、このサイトのAI予想の回収率をコースごとにまとめている。", noindex=not clist))
    if clist:
        lastmod["/course/"] = iso(today)

    # ---------- 騎手別（AIの◎に乗ったとき） ----------
    jk = defaultdict(list)
    for d, ps in by_date.items():
        if d < B.STATS_FROM:
            continue
        for p in ps:
            sc = B.scored(p)
            hon = p.get("marks", {}).get("◎")
            if not sc or hon is None:
                continue
            h = next((x for x in p["_race"].get("horses", []) if x.get("number") == hon), None)
            if h and h.get("jockey"):
                jk[nfkc(h["jockey"]).replace(" ", "")].append((d, p, sc))
    # 騎手ごとのページ（/jockey/<id>/）は作らない（2026-12-04〜）。中身が少なく（本文の中央値は約600字）、30日間に入口になった回数も0だった。
    # 成績は、この一覧の1ページにまとめる
    jlist = []
    for name, items in jk.items():
        if len(items) < 5:
            continue
        win = sum(1 for *_, s in items if str(s.get("honmei_finish")) == "1")
        top3 = sum(1 for *_, s in items if str(s.get("honmei_finish")) in ("1", "2", "3"))
        venues = sorted({B.VENUE_NAME.get(B.venue_of(p), B.venue_of(p)) for _, p, _ in items})
        jlist.append((name, "・".join(venues[:3]), len(items), pct(win, len(items)), pct(top3, len(items))))
    jlist.sort(key=lambda x: -x[2])
    write("/jockey/", page(f"騎手別 AI予想◎の成績｜{B.SITE_NAME}",
                           "<p class='crumb'><a href='/'>トップ</a> › 騎手別</p><h1>騎手別：AI予想の◎に乗ったときの成績</h1>" + B.banner("jockey") +
                           "<p class='answer'>AIが◎（本命）にした馬の騎手ごとに、勝率・3着内率をまとめている（5回以上の騎手のみ）。</p>"
                           "<div class='scroll wr'><table><thead><tr><th>騎手</th><th>主な騎乗場</th><th>◎騎乗</th><th>勝率</th><th>3着内率</th></tr></thead><tbody>"
                           + "".join(f"<tr><td>{esc(j[0])}</td><td>{esc(j[1])}</td><td>{j[2]}</td><td>{j[3]}</td><td>{j[4]}</td></tr>" for j in jlist)
                           + "</tbody></table></div>", "/jockey/", desc="騎手別のデータ。AI予想で◎（本命）になった馬に乗った騎手ごとの勝率・3着内率と主な騎乗場を、中央・地方の全レースの予想記録から集計している（5回以上の騎手）。", noindex=not jlist))
    if jlist:
        lastmod["/jockey/"] = iso(today)
    return lastmod
