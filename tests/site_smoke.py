"""作ったサイト（_site）の点検。公開の直前に走らせて、表示の崩れや出力の欠けを見つける。

使い方: python tests/site_smoke.py [サイトのフォルダ]    # 既定は _site
- 標準ライブラリだけで動く（公開の手順では pillow と requests しか入れていない）。
- 見つけた問題を1行ずつ出し、1つでもあれば終了コード 1。公開は止めない（pages.yml では continue-on-error）。
- ブラウザを動かす点検（目次・「最終更新から時間がたっています」の表示）は tests/site_smoke_js.py（手元で実行）。
"""
from __future__ import annotations

import csv
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "site"))

import sitekit  # noqa: E402

BASE = "https://www.ai-keiba-log.com"
HELP_URL = "https://www.jra.go.jp/news/other/izon.html"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
GOOGLE_NOINDEX = '<meta name="googlebot" content="noindex">'
GENSEN_FROM = "20261111"  # 厳選レース（自信度A）を出し始めた日（site/build.py と同じ）


def read(site: Path, rel: str) -> str:
    f = site / rel
    return f.read_text(encoding="utf-8") if f.exists() else ""


def text_of(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", " ", fragment))


def repeated_word(text: str) -> str:
    """同じ語が続いていたら、その語を返す。"""
    toks = text.split()
    return next((a for a, b in zip(toks, toks[1:]) if a == b), "")


def race_pages(site: Path) -> list[Path]:
    return sorted(site.glob("20[0-9][0-9]/[0-9][0-9]/[0-9][0-9]/*/*r/index.html"))


def day_pages(site: Path) -> list[Path]:
    return sorted(site.glob("20[0-9][0-9]/[0-9][0-9]/[0-9][0-9]/index.html"))


def sitemap_locs(xml: str) -> list[str]:
    return [u.findtext(f"{NS}loc") or "" for u in ET.fromstring(xml)]


def page_file(site: Path, url: str) -> Path:
    path = url[len(BASE):] if url.startswith(BASE) else url
    return site / path.lstrip("/") / "index.html" if path.endswith("/") else site / path.lstrip("/")


# ---- 点検 ----
def check_footer_helpline(site: Path) -> list[str]:
    """どのページのフッターにも、のめり込みが不安なときの相談先がある。"""
    out = []
    races = race_pages(site)
    for rel in ["index.html", "results/index.html", "column/index.html"] + ([str(races[-1].relative_to(site))] if races else []):
        s = read(site, rel)
        foot = s[s.find("<footer"):]
        if HELP_URL not in foot:
            out.append(f"{rel}：フッターに相談先（{HELP_URL}）へのリンクが無い")
    return out


def check_no_webfont(site: Path) -> list[str]:
    """見出しの Web フォントを読み込んでいない（読み込みの遅れで文字の幅が変わり、画面がずれていた）。"""
    out = []
    for rel in ("index.html", "style.css"):
        s = read(site, rel)
        for w in ("fonts.googleapis.com", "fonts.gstatic.com", "Shippori"):
            if w in s:
                out.append(f"{rel}：Web フォントの読み込みが残っている（{w}）")
    return out


def check_race_names(site: Path) -> list[str]:
    """レース名に、同じ語の繰り返しや全角の英数字が残っていない（題名・見出し・一覧）。"""
    out = []
    for f in race_pages(site):
        s = f.read_text(encoding="utf-8")
        for tag in ("title", "h1"):
            m = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", s, re.S)
            t = text_of(m.group(1)) if m else ""
            if (w := repeated_word(t)) or re.search(r"[０-９Ａ-Ｚａ-ｚ]", t):
                out.append(f"{f.relative_to(site)}：<{tag}> のレース名が崩れている（{w or '全角の英数字'}）：{t.strip()[:60]}")
    for f in [site / "index.html"] + day_pages(site):
        s = f.read_text(encoding="utf-8") if f.exists() else ""
        for m in re.finditer(r"<span class='rname'>([^<]*)", s):
            if w := repeated_word(html.unescape(m.group(1))):
                out.append(f"{f.relative_to(site)}：一覧のレース名に同じ語が続いている（{w}）：{m.group(1)[:40]}")
                break
    return out[:20]


def check_gensen_zero_day(site: Path) -> list[str]:
    """厳選レースが無い日は、大きな枠を出さず1行だけにする。厳選を出し始めた日以降の一覧には、枠か1行のどちらかがある。"""
    out = []
    for f in [site / "index.html"] + day_pages(site):
        s = f.read_text(encoding="utf-8") if f.exists() else ""
        rel = f.relative_to(site)
        if "自信度A・0レース" in s:
            out.append(f"{rel}：厳選レースが0件なのに枠が出ている")
        if f.name == "index.html" and f.parent != site:
            day = "".join(f.parent.relative_to(site).parts)
            if day >= GENSEN_FROM and "class='races" in s and "gensen-box" not in s and "gensen-none" not in s:
                out.append(f"{rel}：厳選レースの枠も「この日は無い」の1行も無い")
    return out[:20]


def check_noindex_sitemap(site: Path) -> list[str]:
    """Google に載せない設定へ変わったページの一覧（Search Console から送る）がある。ふだんのサイトマップとは重ならない。"""
    xml = read(site, "sitemap-noindex.xml")
    if not xml:
        return ["sitemap-noindex.xml が無い"]
    out = []
    urls = [(u.findtext(f"{NS}loc") or "", u.findtext(f"{NS}lastmod") or "") for u in ET.fromstring(xml)]
    locs = [u for u, _ in urls]
    if not locs:
        out.append("sitemap-noindex.xml：1件も載っていない")
    if dup := set(locs) & set(sitemap_locs(read(site, "sitemap.xml"))):
        out.append(f"sitemap-noindex.xml：ふだんのサイトマップと重なっている（{len(dup)}件。例 {sorted(dup)[0]}）")
    now = datetime.now(timezone(timedelta(hours=9)))
    today = now.strftime("%Y-%m-%d")
    oldest = (now - timedelta(days=sitekit.NOINDEX_SITEMAP_DAYS + 1)).strftime("%Y-%m-%d")  # 日付をまたいで点検しても落ちないよう1日の余裕
    if off := [(u, d) for u, d in urls if not oldest <= d <= today]:
        out.append(f"sitemap-noindex.xml：更新日が範囲の外（今日より先、または{sitekit.NOINDEX_SITEMAP_DAYS}日より前）：{len(off)}件。例 {off[0]}")
    for u in locs[:30] + locs[::500]:
        s = page_file(site, u).read_text(encoding="utf-8")[:3000] if page_file(site, u).exists() else ""
        if GOOGLE_NOINDEX not in s:
            out.append(f"sitemap-noindex.xml：載っているのに、Google に載せない設定になっていない：{u}")
            break
    if "sitemap-noindex" in read(site, "robots.txt"):
        out.append("robots.txt：sitemap-noindex.xml が書かれている（Bing にも知らせてしまう）")
    return out


SITEMAP_MAX = 1200  # ふだんのサイトマップの上限（2026-12-11 に 2,090 → 623 に絞った。型のページが戻って増えたら気づくため）


def check_google_scope(site: Path) -> list[str]:
    """Google に見せるページ（ふだんのサイトマップ）が絞れたまま：件数が上限以下で、用語集の1語ページ・名馬・一般戦のレースページが無い（2026-12-11〜）。"""
    locs = [u[len(BASE):] for u in sitemap_locs(read(site, "sitemap.xml") or "<urlset/>")]
    out = []
    if len(locs) > SITEMAP_MAX:
        out.append(f"sitemap.xml：{len(locs)}件（上限 {SITEMAP_MAX}）。型で作ったページが Google に見える設定に戻っていないか")
    if bad := [u for u in locs if re.match(r"^/glossary/[^/]+/$", u) or u.startswith("/meiba/")]:
        out.append(f"sitemap.xml：用語集の1語ページ・名馬のページが載っている（{len(bad)}件。例 {bad[0]}）")
    races = [u for u in locs if re.match(r"^/\d{4}/\d\d/\d\d/[^/]+/\d+r/$", u)]
    for u in races[:40]:
        s = page_file(site, u).read_text(encoding="utf-8")[:3000] if page_file(site, u).exists() else ""
        title = re.search(r"<title>(.*?)</title>", s)
        if title and not re.search(r"G[1-3]|Jpn|J・G|重賞|S[1-3]|H[1-2]|M[1-2]|SP[1-2]|BG[1-3]|[（(][A-Z]", title.group(1)):
            out.append(f"sitemap.xml：一般戦のレースページが載っている：{u}")
            break
    return out


def check_removed_sitemap(site: Path) -> list[str]:
    """消したページの一覧（/sitemap-removed.xml。Search Console から送る）：載っているページはどれもサイトに無く、更新日が範囲内で、
    ふだんのサイトマップと重ならず、robots.txt に書いていない（2026-12-11〜）。"""
    xml = read(site, "sitemap-removed.xml")
    if not xml:
        return ["sitemap-removed.xml が無い"]
    out = []
    urls = [(u.findtext(f"{NS}loc") or "", u.findtext(f"{NS}lastmod") or "") for u in ET.fromstring(xml)]
    if back := [u for u, _ in urls if page_file(site, u).exists()]:
        out.append(f"sitemap-removed.xml：今あるページが載っている（{len(back)}件。例 {back[0]}）")
    if dup := {u for u, _ in urls} & set(sitemap_locs(read(site, "sitemap.xml"))):
        out.append(f"sitemap-removed.xml：ふだんのサイトマップと重なっている（{len(dup)}件）")
    now = datetime.now(timezone(timedelta(hours=9)))
    oldest = (now - timedelta(days=sitekit.NOINDEX_SITEMAP_DAYS + 1)).strftime("%Y-%m-%d")
    if off := [(u, d) for u, d in urls if not oldest <= d <= now.strftime("%Y-%m-%d")]:
        out.append(f"sitemap-removed.xml：更新日が範囲の外：{len(off)}件。例 {off[0]}")
    if "sitemap-removed" in read(site, "robots.txt"):
        out.append("robots.txt：sitemap-removed.xml が書かれている")
    return out


def check_own_numbers(site: Path) -> list[str]:
    """このサイトにしか無い数字が出ている（2026-12-11〜）：AI予想の実力と限界に1番人気との比較・レースの種類ごとの表、
    成績に重賞の成績、特集まとめ・過去の結果の「このサイトについて」にレース数と◎の3着内率。"""
    out = []
    s = read(site, "limits/index.html")
    if "◎と1番人気を比べる" not in s or "1番人気の3着内率" not in s:
        out.append("/limits/：◎と1番人気を比べる表が無い")
    if "レースの種類ごと" not in s or "中央・芝" not in s:
        out.append("/limits/：レースの種類ごとの表が無い")
    if "80%前後" in s:
        out.append("/limits/：手で書いた古い数字（80%前後）が残っている")
    s = read(site, "tokui/index.html")
    if any(x not in s for x in ("◎がよく走った条件", "◎があまり走らなかった条件", "地方の競馬場ごとの成績", "ダートの馬場状態ごとの成績", "約束するものではありません")):
        out.append("/tokui/：AIの得意・不得意のまとめか表が無い")
    if "/tokui/" not in read(site, "sitemap.xml"):
        out.append("sitemap.xml：/tokui/ が無い")
    if "id='graded'" not in read(site, "results/index.html"):
        out.append("/results/：重賞の成績（id='graded'）が無い")
    cols = sorted(site.glob("column/*-kako-kekka/index.html"))[:3] + sorted(site.glob("column/*20[0-9][0-9]-guide/index.html"))[:3]
    for f in cols:
        t = f.read_text(encoding="utf-8")
        if not re.search(r"このサイトについて</h2>.*?[0-9,]+レースを予想して、◎が3着以内に入った割合は[0-9.]+%", t, re.S):
            out.append(f"/{f.parent.relative_to(site).as_posix()}/：「このサイトについて」にこのサイトの成績の数字が無い")
            break
    return out


def check_rank_link(site: Path) -> list[str]:
    """フッターに、にほんブログ村（競馬予想）と人気ブログランキング（競馬）のリンクがある（2026-12-13〜。外すと順位のポイントが入らなくなる）。"""
    s = read(site, "index.html")
    out = [] if "horserace.blogmura.com/keiba_yosou/ranking/in?p_cid=11221381" in s else ["トップ：にほんブログ村のランキングのリンクが無い"]
    if "blog.with2.net/link/?id=2144070" not in s:
        out.append("トップ：人気ブログランキングのリンクが無い")
    return out


def check_chatgpt_column(site: Path) -> list[str]:
    """コラム「ChatGPTやClaudeで競馬予想はできる？」に、◎と1番人気を比べた表が数字入りで出ている（2026-12-13〜）。"""
    s = read(site, "column/chatgpt-keiba-yosou/index.html")
    if not s:
        return ["/column/chatgpt-keiba-yosou/：ページが無い"]
    out = []
    if "{{" in s:
        out.append("/column/chatgpt-keiba-yosou/：{{...}} が置き換わらずに残っている")
    m = re.search(r"AIの本命は、1番人気より当たるのか</h2>(.*?)<h2", s, re.S)
    if not m:
        out.append("/column/chatgpt-keiba-yosou/：「AIの本命は、1番人気より当たるのか」の節が無い")
    elif len(re.findall(r"<td(?: class='nw')?>[0-9.]+%</td>", m.group(1))) < 6:
        out.append("/column/chatgpt-keiba-yosou/：比べる表に数字が入っていない")
    return out


def check_sitemap_pages_are_indexable(site: Path) -> list[str]:
    """ふだんのサイトマップに載せたページは、検索に載せない設定になっていない（抜き取り）。"""
    locs = sitemap_locs(read(site, "sitemap.xml") or "<urlset/>")
    if not locs:
        return ["sitemap.xml：1件も載っていない"]
    for u in locs[:20] + locs[::40]:
        f = page_file(site, u)
        s = f.read_text(encoding="utf-8")[:3000] if f.exists() else ""
        if not s:
            return [f"sitemap.xml：載っているページのファイルが無い：{u}"]
        if GOOGLE_NOINDEX in s or '<meta name="robots" content="noindex">' in s:
            return [f"sitemap.xml：検索に載せない設定のページが載っている：{u}"]
    return []


def check_feed(site: Path) -> list[str]:
    """RSS が読める形で、コラムも載っている。"""
    xml = read(site, "feed.xml")
    try:
        items = ET.fromstring(xml).findall("./channel/item")
    except ET.ParseError as e:
        return [f"feed.xml：XML として読めない（{e}）"]
    out = []
    links = [i.findtext("link") or "" for i in items]
    if not any("/column/" in u for u in links):
        out.append("feed.xml：コラムが1本も載っていない")
    if len(set(links)) != len(links):
        out.append("feed.xml：同じページが2回載っている")
    for i in items:
        u = i.findtext("link") or ""
        if not u.startswith(BASE + "/") or not page_file(site, u).exists():
            out.append(f"feed.xml：リンク先のページが無い：{u}")
            break
        try:
            parsedate_to_datetime(i.findtext("pubDate") or "")
        except (TypeError, ValueError):
            out.append(f"feed.xml：日付の形がおかしい：{i.findtext('pubDate')}")
            break
    return out


def check_build_stats(site: Path) -> list[str]:
    """サイトの大きさの記録（毎日の見張りが読む）が、実際の大きさと合っている。"""
    try:
        st = json.loads(read(site, "build-stats.json"))
    except json.JSONDecodeError:
        return ["build-stats.json が無い、または読めない"]
    real = sitekit.dir_stats(site)
    out = []
    if abs(st.get("files", 0) - real["files"]) > 20:
        out.append(f"build-stats.json：ファイル数が実際と合わない（記録 {st.get('files')}・実際 {real['files']}）")
    if abs(st.get("bytes", 0) - real["bytes"]) > real["bytes"] * 0.02:
        out.append(f"build-stats.json：サイズが実際と合わない（記録 {st.get('bytes')}・実際 {real['bytes']}）")
    return out


def check_even_badge(site: Path) -> list[str]:
    """払戻が購入額と同じレースは「元返し」と出る（一覧とレースのページ）。"""
    f = site / "data" / "results_ledger.csv"
    if not f.exists():
        return ["data/results_ledger.csv が無い"]
    with f.open(encoding="utf-8") as fh:
        # 当たり券があって払戻が購入額と同じ行だけ（取消・除外の返還だけで同額が戻った行は不的中なので除く）
        rows = [r for r in csv.DictReader(fh) if r.get("stake") and r.get("stake") != "0" and r.get("stake") == r.get("return")
                and (int(r["hit_n"]) > 0 if str(r.get("hit_n") or "").strip() else True)]
    for r in reversed(rows):
        d = r["date"]
        s = read(site, f"{d[:4]}/{d[4:6]}/{d[6:8]}/index.html")
        if not s:
            continue  # 一覧のページを作っていない古い日
        out = []
        if not re.search(r"的中・元返し\s*±0円", text_of(s)):
            out.append(f"{d[:4]}/{d[4:6]}/{d[6:8]}/：払戻が購入額と同じレース（{r['race_id']}）があるのに、一覧に「元返し」が無い")
        hrefs = re.findall(r"<a href='(/\d{4}/\d{2}/\d{2}/[^']+/)'>(?:(?!</a>).)*?res hit even", s, re.S)
        if hrefs and "元返し：払戻が購入額と同じ" not in read(site, hrefs[0].lstrip("/") + "index.html"):
            out.append(f"{hrefs[0]}：レースのページの結果に「元返し」が無い")
        return out
    return []


def check_strategy_baseline(site: Path) -> list[str]:
    """買い方別のページに、「1番人気を買うだけ」との比較がある。"""
    s = read(site, "strategy/index.html")
    m = re.search(r"<section class='card' id='baseline'>(.*?)</section>", s, re.S)
    if not m:
        return ["strategy/：「1番人気を買うだけ」との比較の欄が無い"]
    t = text_of(m.group(1))
    return [f"strategy/：比較の欄に「{w}」が無い" for w in ("同じ券種を人気順に", "1・2番人気のワイド", "1番人気の複勝", "1番人気の単勝", "このサイトの買い目") if w not in t]


def check_buy_guide_link(site: Path) -> list[str]:
    """G1 の特集まとめの「次に見る」から、馬券の買い方のガイドへ進める。"""
    out = []
    pages = sorted(site.glob("column/*-guide/index.html"))
    seen = 0
    for f in pages:
        s = f.read_text(encoding="utf-8")
        m = re.search(r"<section class='card nstep'>(.*?)</section>", s, re.S)
        if not m or "data-ns='feature'" not in m.group(1):
            continue
        seen += 1
        hrefs = re.findall(r"href='(/column/guide-(?:jra|chiho)-baken-kaikata/)'", m.group(1))
        if not hrefs:
            out.append(f"{f.relative_to(site)}：「次に見る」に馬券の買い方ガイドへの案内が無い")
        elif not (site / hrefs[0].lstrip("/") / "index.html").exists():
            out.append(f"{f.relative_to(site)}：案内先のページが無い（{hrefs[0]}）")
    if not seen:
        out.append("column/*-guide/：「次に見る」の付いた特集まとめが1つも見つからない")
    return out[:10]


def check_win5(site: Path) -> list[str]:
    """WIN5の対象レースのデータがあるとき、/win5/ があり、次の開催日の5レースと締め切り時刻が載っている。"""
    try:
        days = json.loads((HERE.parent / "data" / "win5.json").read_text(encoding="utf-8")).get("days") or {}
    except (OSError, ValueError):
        return []  # データがまだ無いうちは、ページも作らない
    s = read(site, "win5/index.html")
    if not days:
        return ["data/win5.json に開催日が無いのに、win5/ がある"] if s else []
    if not s:
        return ["win5/index.html が無い（data/win5.json はある）"]
    out = []
    built = re.search(r'data-built="(\d{4})-(\d{2})-(\d{2})', s)
    today = "".join(built.groups()) if built else datetime.now(timezone(timedelta(hours=9))).strftime("%Y%m%d")
    nd = sitekit.win5_next(days, today)
    title = (re.search(r"<title>(.*?)</title>", s, re.S) or [None, ""])[1]
    if "WIN5予想" not in title:
        out.append(f"win5/：題名に「WIN5予想」が無い（{title}）")
    if nd:
        m = re.search(r"<section class='card' id='legs'>(.*?)</section>", s, re.S)
        body = text_of(m.group(1)) if m else ""
        for leg in days[nd]["legs"]:
            if f"{leg['venue']}{leg['race_no']}R" not in body:
                out.append(f"win5/：対象レースの表に {leg['venue']}{leg['race_no']}R が無い（{nd}）")
        if days[nd]["close"] not in title or sitekit.md_wd(nd) not in title:
            out.append(f"win5/：題名に開催日か締め切り時刻が無い（{title}）")
    if "/win5/</loc>" not in read(site, "sitemap.xml"):
        out.append("sitemap.xml に /win5/ が無い")
    return out[:10]


def check_kekka_pages(site: Path) -> list[str]:
    """past-results：重賞の「過去の結果」の記事は、表が前文・目次・見出し画像より前にあり、今年の結果の箱があれば一番上にある。"""
    out = []
    pages = sorted(site.glob("column/*-kako-kekka/index.html"))
    for f in pages:
        s = f.read_text(encoding="utf-8")
        art = s[s.find("<article"):]
        t = art.find("<table")
        if t < 0:
            out.append(f"{f.parent.name}: 表が無い")
            continue
        # 前文と「AI予想は〜」の1行も、最初の表のあと（スマホの最初の画面に表を出すため。2026-12-03）
        for what, mark in (("目次", "class='toc'"), ("見出し画像", "class='hero'"), ("前文", "class='answer'"), ("案内の1行", "class='notice nmini'")):
            i = art.find(mark)
            if 0 <= i < t:
                out.append(f"{f.parent.name}: {what}が最初の表より前にある")
        if r_ := re.search(r"<p class='answer'>[^<]*で行われる（", art):
            if "id='result'" in art:
                out.append(f"{f.parent.name}: 結果が出ているのに、前文が「〜で行われる」のまま")
        r, h = art.find("id='result'"), art.find("<h2 id='s1'>")
        if r >= 0 and h >= 0 and r > h:
            out.append(f"{f.parent.name}: 今年の結果の箱が、最初の見出しより後ろにある")
        if r >= 0 and "に向けて</h2>" in art:
            out.append(f"{f.parent.name}: 結果が出ているのに「〜に向けて」の見出しが残っている")
    tdt = site / "column" / "tokyo-daishoten-kako-kekka" / "index.html"  # 特集の中に手で書いた記事（地方のレース。2026-12-03〜）
    if not tdt.exists():
        out.append("東京大賞典の過去の結果の記事が無い")
    else:
        g = site / "column" / "tokyo-daishoten2026-guide" / "index.html"
        if g.exists() and "/column/tokyo-daishoten-kako-kekka/" not in g.read_text(encoding="utf-8"):
            out.append("東京大賞典の特集まとめから、過去の結果の記事に届かない")
        r = site / "graded" / "tokyo-daishoten" / "index.html"
        if r.exists() and "tokyo-daishoten-kako-kekka" in r.read_text(encoding="utf-8").split("過去20年のデータ")[-1][:3000] and "過去20年のデータ" in r.read_text(encoding="utf-8"):
            out.append("東京大賞典の記事が「過去20年のデータ」（JRA公式）の箱に入っている")
    return out if pages else ["「過去の結果」の記事が1本も無い"]


def check_hub_order(site: Path) -> list[str]:
    """hub-order：特集まとめは、冒頭の箱のすぐ下に前文があり、見出し画像とカレンダー登録などの案内はそのあとにある。"""
    out, n = [], 0
    for f in sorted(site.glob("column/*-guide/index.html")):
        s = f.read_text(encoding="utf-8")
        art = s[s.find("<article"):]
        top, ans = art.find("class='hubtop'"), art.find("class='answer'")
        if top < 0:
            continue
        n += 1
        end = art.find("</section>", top)
        if "hubremind" in art[top:end] or "今週末の競馬まとめ" in art[top:end]:
            out.append(f"{f.parent.name}: 冒頭の箱の中に、カレンダー登録・今週末のまとめの案内が残っている")
        if ans < 0:
            continue  # 結果が出たあとは前文を出さない
        for what, mark in (("見出し画像", "class='hero'"), ("カレンダー登録の案内", "class='hubremind'")):
            i = art.find(mark)
            if 0 <= i < ans:
                out.append(f"{f.parent.name}: {what}が前文より前にある")
        if "<!--hero-->" in s:
            out.append(f"{f.parent.name}: 画像の置き場所の印が残っている")
    return out if n else ["冒頭の箱のある特集まとめが1本も無い"]


def check_top_rollover(site: Path) -> list[str]:
    """top-rollover：トップには今日の一覧の日付があり、翌日に差し替える分があるときは、ちょうど翌日の一覧が入っている。"""
    s = read(site, "index.html")
    out = []
    cur = re.search(r"<section class='today' id='today' data-date='(\d{8})'", s)
    if not cur or "<h1 id='top-h1'>" not in s:
        return ["トップに、今日の一覧の日付（data-date）か見出し（top-h1）が無い"]
    m = re.search(r"<template id='today-next' data-date='(\d{8})' data-label='[^']+' data-n='(\d+)'>(.*?)</template>", s, re.S)
    if not m:
        return out  # 翌日の予想がまだ無い時間帯
    want = (datetime.strptime(cur.group(1), "%Y%m%d") + timedelta(days=1)).strftime("%Y%m%d")
    if m.group(1) != want:
        out.append(f"差し替える分の日付が翌日ではない：今日 {cur.group(1)}・差し替え {m.group(1)}")
    inner = m.group(3)
    if f"<section class='today' id='today' data-date='{m.group(1)}'>" not in inner:
        out.append("差し替える分に、その日の一覧の枠が無い")
    posts = re.findall(r"data-post='(\d{8})\d{4}'", inner)
    if not posts or set(posts) != {m.group(1)}:
        out.append(f"差し替える分のレースの日付がそろっていない：{sorted(set(posts))[:3]}")
    # 同じレースが「厳選レース」などと一覧の両方に出るので、リンク先の数で数える
    races = set(re.findall(r"<li[^>]*data-post='\d{12}'[^>]*><a href='([^']+)'", inner))
    if len(races) != int(m.group(2)):
        out.append(f"差し替える分のレース数が合わない：data-n {m.group(2)}・一覧 {len(races)}")
    if "<li id='past-prev' hidden>" not in s:
        out.append("「過去の予想」に、差し替えたあとに出す前の日の行が無い")
    return out


def check_no_bars(site: Path) -> list[str]:
    """bars：「はじめての方へ」の帯も、1問アンケートも無い（どちらも使われなかったので外した）。ページ下の案内のボタンは残す。"""
    js, css = read(site, "app.js"), read(site, "style.css")
    out = []
    if "サイトの見方を1分で案内します" in js or ".zkbar" in css:
        out.append("「はじめての方へ」の帯（.zkbar）が残っている")
    if "全頭くんのサイト案内" not in js or "welcome_reopen" not in js:
        out.append("ページ下の「全頭くんのサイト案内」のボタンが無くなっている")
    if "何を調べに来ましたか" in js or "zksurvey" in js or ".zksv" in css:
        out.append("アンケート（.zksv）が残っている")
    return out


_HREF = re.compile(r"""href=(?:'(/[^'#?]*)|"(/[^"#?]*))""")


def check_internal_links(site: Path) -> list[str]:
    """サイト内のリンク先が全部ある（リンク切れが無い）。"""
    exists: dict[str, bool] = {}
    missing: dict[str, list[str]] = {}
    for f in site.rglob("*.html"):
        rel = "/" + f.relative_to(site).as_posix()
        for a, b in _HREF.findall(f.read_text(encoding="utf-8", errors="ignore")):
            u = a or b
            if u.startswith("//"):
                continue
            if u not in exists:
                t = site / u.lstrip("/")
                exists[u] = (t / "index.html").exists() if u.endswith("/") else (t.exists() or (t / "index.html").exists())
            if not exists[u]:
                missing.setdefault(u, []).append(rel)
    return [f"リンク先が無い：{u}（{len(v)}ページから。例 {v[0]}）" for u, v in sorted(missing.items(), key=lambda kv: -len(kv[1]))][:15]


KEISAN_TOOLS = (("keisan/tensu/", "tensu-tool"), ("keisan/odds/", "odds-tool"), ("keisan/kitaichi/", "ev-tool"),
                ("keisan/sim/", "sim-tool"), ("keisan/shushi/", "shushi-tool"), ("keisan/zeikin/", "tax-tool"))


def check_keisan_tools(site: Path) -> list[str]:
    """馬券の計算ツールのページがあり、計算の部品と keisan.js を読み込み、入口のページ・サイトマップ・フッターから行ける。"""
    out = []
    if not (site / "keisan.js").exists():
        out.append("keisan.js が無い")
    hub = read(site, "keisan/index.html")
    sm = read(site, "sitemap.xml")
    if not hub:
        out.append("keisan/（計算ツールの入口）が無い")
    if "/keisan/</loc>" not in sm:
        out.append("sitemap.xml に /keisan/ が無い")
    _top = read(site, "index.html")
    if not re.search(r'''href=["']/keisan/["']''', _top[_top.find("<footer"):]):
        out.append("フッターに /keisan/ へのリンクが無い")
    for rel, tool in KEISAN_TOOLS:
        s = read(site, rel + "index.html")
        if not s:
            out.append(f"{rel} が無い")
            continue
        if f"id='{tool}'" not in s or "/keisan.js?v=" not in s:
            out.append(f"{rel}：計算の部品（{tool}）か keisan.js の読み込みが無い")
        if f"/{rel}</loc>" not in sm:
            out.append(f"sitemap.xml に /{rel} が無い")
        if hub and f"href='/{rel}'" not in hub:
            out.append(f"keisan/ から /{rel} へのリンクが無い")
    try:
        sim = json.loads(read(site, "keisan/sim.json") or "{}")
    except ValueError:
        sim = {}
    rows = sim.get("rows") or []
    if not rows or any(len(r) != 15 for r in rows[:50]) or not sim.get("venues"):
        out.append("keisan/sim.json（回収率シミュレーターのデータ）が無いか、形が違う")
    return out


def check_payout_table(site: Path) -> list[str]:
    """結果の出たレースのページに全券種の払戻金の表があり、「このサイトの的中」の印は的中したレースにだけ付く。"""
    out, with_res, with_pay = [], 0, 0
    for f in race_pages(site):
        s = f.read_text(encoding="utf-8")
        if "<h2>結果</h2>" not in s:
            continue
        with_res += 1
        m = re.search(r"<table class='pay'>(.*?)</table>", s, re.S)
        if not m:
            continue
        with_pay += 1
        won = m.group(1).count("class='won'")
        hit = re.search(r"<p class='big (hit|tg)'", s) is not None
        if won and not hit:
            out.append(f"的中していないのに払戻の表に的中の印がある：{f.relative_to(site).parent}")
        if hit and not won:
            out.append(f"的中したのに払戻の表に的中の印が無い：{f.relative_to(site).parent}")
    if with_res and with_pay < with_res * 0.95:
        out.append(f"結果の出たレース{with_res}件のうち、払戻金の表があるのは{with_pay}件だけ")
    return out[:10]


def check_cancelled_races(site: Path) -> list[str]:
    """cancel：取りやめのレース（2026-12-06 の高知4R）は「取りやめ」と出て「結果待ち」と書かれず、その日の成績の分母にも入らない。"""
    rp, dp = site / "2026/12/06/kochi/04r/index.html", site / "2026/12/06/index.html"
    if not rp.exists() or not dp.exists():  # 古いページを整理して無くなったら、この点検は役目を終える
        return []
    out = []
    s = rp.read_text(encoding="utf-8")
    if "このレースは取りやめになった" not in s:
        out.append("高知4R（12/6）のページに「このレースは取りやめになった」が無い")
    if "結果待ち、または返還" in s:
        out.append("高知4R（12/6）のページが「結果待ち、または返還」のまま")
    if "schema.org/EventCancelled" not in s:
        out.append("高知4R（12/6）の構造化データが EventCancelled になっていない")
    d = dp.read_text(encoding="utf-8")
    row = re.search(r"<li [^>]*><a href='/2026/12/06/kochi/04r/'>(?:(?!</li>).)*</li>", d, re.S)
    if not row or "<span class='res void'>取りやめ</span>" not in row.group(0):
        out.append("12/6 の一覧の高知4Rの行に「取りやめ」の印が無い")
    board = d[d.find("<section class='card live'>"):]
    board = board[:board.find("</section>")]
    if "48／65" in board:
        out.append("12/6 の成績の分母に、取りやめのレースが入っている（48／65）")
    if not re.search(r"このほかに\d+レースが取りやめ", board):
        out.append("12/6 の成績に「このほかに〜レースが取りやめ」の説明が無い")
    m = re.search(r"<b>(\d+)／(\d+)</b><span>結果が出たレース", board)
    if not m or m.group(1) != m.group(2):  # 取りやめを除けば、この日のレースは全部結果が出ている（取消の馬がいた高知9R・佐賀10Rも取りやめ）
        out.append(f"12/6 の成績に、結果待ちのレースが残っている：{m.group(0)[3:8] if m else '数字が読めない'}")
    return out


def check_legacy_html(site: Path) -> list[str]:
    """legacy：/results と /about（末尾の / なし）でも中身のあるページが返る（「移動しました」だけのページを置かない）。
    GitHub Pages は /results に results.html を返す。末尾の / を外して読みに来るAIの読み取りツールが、空のページしか受け取れなかった。"""
    out = []
    for old, new in (("results.html", "results/"), ("about.html", "about/")):
        a, b = read(site, old), read(site, new + "index.html")
        ta, tb = re.search(r"<title>(.*?)</title>", a), re.search(r"<title>(.*?)</title>", b)
        if not b:
            out.append(f"/{new} のページが無い")
        elif "移動しました" in (ta.group(1) if ta else "") or not ta or not tb or ta.group(1) != tb.group(1):
            out.append(f"{old} が /{new} と同じページになっていない（題名：{ta.group(1) if ta else '無し'}）")
        elif f'<link rel="canonical" href="{BASE}/{new}">' not in a:
            out.append(f"{old} の canonical が {BASE}/{new} になっていない")
    return out


def check_skip_rows(site: Path) -> list[str]:
    """skip-row：見送りのレースの行に「見送り」が2つ並んでいない（◎の欄は「買い目なし」、右の印が「見送り」）。"""
    out = []
    for f in [site / "index.html"] + day_pages(site)[-3:]:
        s = f.read_text(encoding="utf-8")
        bad = [r for r in re.findall(r"<li data-conf='見送り'(?:(?!</li>).)*</li>", s, re.S) if r.count(">見送り<") != 1]
        if bad:
            out.append(f"{f.relative_to(site)}：見送りの行 {len(bad)} 件で「見送り」の数が1つではない")
    return out


def check_headline_numbers(site: Path) -> list[str]:
    """headline：検索結果に出る説明文・題名の回収率が、ページの上の数字（今のルールの回収率）とそろっている。全期間の累計も添えてある。"""
    out = []
    top, res = read(site, "index.html"), read(site, "results/index.html")
    m = re.search(r"今のルール（[^）]*）の回収率は([\d.]+%)", top)  # トップの前文。今のルールのレース数が少ないうちは累計だけなので、出ていなければ見ない
    if not m:
        return out
    now = m.group(1)
    desc = re.search(r'<meta name="description" content="([^"]*)"', top).group(1)
    if now not in desc or "全期間の累計" not in desc:
        out.append(f"トップの説明文に、今のルールの回収率 {now} と全期間の累計がそろっていない：{desc[:70]}")
    title = re.search(r"<title>(.*?)</title>", res).group(1)
    if now not in title or "全期間" not in title:
        out.append(f"成績ページの題名に、今のルールの回収率 {now} と全期間の数字がそろっていない：{title}")
    line = next((x for x in read(site, "llms.txt").splitlines() if "/results/)" in x), "")  # AI向けの案内（llms.txt）の成績の行
    if now not in line or "全期間" not in line:
        out.append(f"llms.txt の成績の行に、今のルールの回収率 {now} と全期間の数字がそろっていない：{line[-60:]}")
    return out


def check_local_pr(site: Path) -> list[str]:
    """local-pr：東京大賞典のレースガイド・過去10年の結果、年末年始の競馬日程、地方競馬の馬券の買い方に、楽天競馬の案内（PRの印つき）がある。
    東京大賞典は格付けが「G1」なので中央のレース扱いになり、別の案内が出ていた（大井＝地方の競馬場。楽天競馬で買える）。"""
    out = []
    for rel in ("graded/tokyo-daishoten/", "column/tokyo-daishoten-kako-kekka/", "column/nenmatsu-nenshi-keiba2026/", "column/guide-chiho-baken-kaikata/"):
        s = read(site, rel + "index.html")
        if not s:  # 記事を下げた・名前を変えたときは、この点検の対象から外れるだけ（公開を止めない）
            continue
        main = s[s.find("<main"):s.find("</main>")]
        i = main.find("data-aff='rakuten-keiba'")
        if i < 0:
            out.append(f"/{rel}：楽天競馬の案内が無い")
        elif "<span class='pr'>PR</span>" not in main[max(0, i - 600):i]:
            out.append(f"/{rel}：楽天競馬の案内に PR の印が無い")
        if rel.startswith("graded/") and "data-aff='saikyo-web'" in main:
            out.append(f"/{rel}：地方のレースなのに、中央のレース向けの案内（競馬最強の法則WEB）が出ている")
    return out


def check_year_list_links(site: Path) -> list[str]:
    """年のG1一覧：このサイトが予想したレースの行に、答え合わせへのリンク（クリックを数える印つき）があり、リンク先のページがある。"""
    out = []
    for f in sorted([*(site / "column").glob("year*-g1-kekka/index.html"), *(site / "column").glob("year*-juusho-kekka/index.html")]):
        t = f.read_text(encoding="utf-8")
        links = re.findall(r"<a class='ailink' href='([^']+)' data-ns='yearlist' data-ns-to='(race|hub)'", t)
        if f.parent.name == "year2026-g1-kekka" and not links:
            out.append(f"year-list：{f.parent.name} に、AI予想の答え合わせ・特集へのリンクが1つも無い")
        out += [f"year-list：{f.parent.name} のリンク先 {h} のページが無い" for h, _ in links if not page_file(site, BASE + h).exists()]
    return out


def check_new_lists(site: Path) -> list[str]:
    """year-lists：いちばん新しい年の「G1 全レース結果一覧」（検索からの入口で1位のページ）は Google に載せたままで、
    同じ年の重賞の全結果の一覧へリンクしている。年の一覧（重賞の全結果・終わった年のG1）は、Google に載せない設定とサイトマップがそろっている
    （載せないならサイトマップに無い、載せるならある。どちらにするかは scraper/year_cols.py の GOOGLE_OFF）。2026-12-08〜。"""
    pages = sorted(site.glob("column/year[0-9][0-9][0-9][0-9]-g1-kekka/index.html"))
    if not pages:  # 記事を下げたときは、この点検の対象から外れるだけ（公開を止めない）
        return []
    out = []
    locs = set(sitemap_locs(read(site, "sitemap.xml") or "<urlset/>"))
    y = max(int(f.parent.name[4:8]) for f in pages)
    cur = site / "column" / f"year{y}-g1-kekka" / "index.html"
    s = cur.read_text(encoding="utf-8")
    if GOOGLE_NOINDEX in s[:3000] or f"{BASE}/column/year{y}-g1-kekka/" not in locs:
        out.append(f"/column/year{y}-g1-kekka/：検索からの入口のページが、Google に載せない設定になっているか、サイトマップに無い")
    if f"/column/year{y}-juusho-kekka/" not in s:
        out.append(f"/column/year{y}-g1-kekka/：同じ年の重賞の全結果の一覧へのリンクが無い")
    for f in pages + sorted(site.glob("column/year[0-9][0-9][0-9][0-9]-juusho-kekka/index.html")):
        if f == cur:
            continue
        rel = f"/column/{f.parent.name}/"
        hidden = GOOGLE_NOINDEX in f.read_text(encoding="utf-8")[:3000]
        if hidden == (BASE + rel in locs):
            out.append(f"{rel}：Google に載せない設定とサイトマップがそろっていない（{'載せない設定なのにサイトマップにある' if hidden else '載せる設定なのにサイトマップに無い'}）")
    return out


def check_kekka_same_race(site: Path) -> list[str]:
    """past-results-links：重賞の「過去の結果」の記事は、途中の1行と「次に見る」で同じレースへ案内する（今日のAI予想は勧めない）。今年の答え合わせがあれば「次に見る」の先頭。"""
    out = []
    for f in sorted(site.glob("column/*-kako-kekka/index.html")):
        s = f.read_text(encoding="utf-8")
        box = re.search(r"<section class='card nstep'>.*?</section>", s, re.S)
        mid = re.search(r"<p class='notice nmini nmid'>.*?</p>", s, re.S)
        for what, m in (("次に見る", box), ("途中の1行", mid)):
            if m and re.search(r"data-ns-to='(?:race|hub|hubnext|graded)'", m.group(0)) and "data-ns-to='today'" in m.group(0):
                out.append(f"{f.parent.name}: {what}に、同じレースの入口と「今日のAI予想」が並んでいる")
        rb = re.search(r"<a href='([^']+)' data-ns='resbox'", s)
        first = re.search(r"<a class='nbtn main' href='([^']+)'", box.group(0)) if box else None
        if rb and not (first and first.group(1) == rb.group(1)):
            out.append(f"{f.parent.name}: 今年の答え合わせ（{rb.group(1)}）が「次に見る」の先頭に無い")
    return out


OLD_RULE = ("買い目は◎の単勝か複勝", "◎の単勝か複勝の1点", "◎の単勝か複勝1点", "◎の単勝か複勝を1点")
HISTORY = ("11月11日", "12月11日", "11/11", "12/11")


def check_kaime_rule(site: Path) -> list[str]:
    """12/26から買い目は自信度A・Bが3連複 ◎→〇▲→〇▲△、Cがワイド◎-〇の1点。予想の方法と用語集にその説明があり、今の決まりとして「◎の単勝か複勝」と
    書いた文が主なページに残っていない（11/11〜12/11 の経緯として書いた文は除く）。"""
    out = []
    for rel in ("about/index.html", "glossary/index.html"):
        for w in ("ワイド◎-〇", "◎→〇▲→〇▲△"):
            if w not in text_of(read(site, rel)):
                out.append(f"{rel}：今の買い目（{w}）の説明が無い")
    g = re.search(r'<section class="card gensen-box" id="gensen">(.*?)</section>', read(site, "results/index.html"), re.S)
    if g and "数え直" not in text_of(g.group(1)):
        out.append("results/：厳選の成績を買い目の切り替えで数え直したことが書かれていない（厳選自体は11月11日から）")
    for rel in ("about/index.html", "results/index.html", "strategy/index.html", "index.html", "llms.txt"):
        t = re.sub(r"\s+", " ", text_of(read(site, rel)))
        for sent in re.split(r"[。\n]", t):
            if any(w in sent for w in OLD_RULE) and not any(h in sent for h in HISTORY):
                out.append(f"{rel}：今の決まりとして「◎の単勝か複勝」と書いた文が残っている：{sent.strip()[:60]}")
                break
    return out


def check_uiux_1213(site: Path) -> list[str]:
    """uiux：トップは全レースの一覧が当日の成績・案内より前にあり、右の欄に成績などの入口がある。どのページのフッターもリンクを4つに分けてある。"""
    out = []
    s = read(site, "index.html")
    day = s[s.find("<section class='today' id='today'"):]
    day = day[:day.find("</section><template")] if "</section><template" in day else day[:day.find("<section id='past'>")]
    i_all = day.find("id='all'")
    if i_all < 0:
        out.append("index.html：全レースの一覧（id='all'）が無い（ほかのページからの飛び先）")
    for mark, name in (("class='card live'", "当日の成績"), ("class='card picks hits'", "直近の的中"), ("class='notice'><a href='/weekend/'", "今週末の案内")):
        j = day.find(mark)
        if 0 <= j < i_all:
            out.append(f"index.html：{name}が全レースの一覧より前にある")
    if "<ul class='races rlist paged'>" not in day or day.find("class='card gensen-box'") >= 0 and day.find("class='card gensen-box'") < i_all:
        out.append("index.html：全レースの一覧（12件ずつ）が無いか、厳選より後ろにある")
    if s.count("data-ns='top-tile'") != 2 or "<span class='cnt'>" not in s:
        out.append("index.html：成績と「AIと◎で勝負する」への入口、またはレース数の表示が無い")
    races = race_pages(site)
    for rel in ["index.html", "results/index.html", "column/index.html", "404.html"] + ([str(races[-1].relative_to(site))] if races else []):
        foot = read(site, rel); foot = foot[foot.find("<footer"):]
        heads = re.findall(r"<h2>([^<]+)</h2>", foot[foot.find("<nav class='fnav'"):foot.find("</nav>")]) if "<nav class='fnav'" in foot else []
        if heads != ["予想", "成績", "読みもの", "このサイト"]:
            out.append(f"{rel}：フッターのリンクが4つのまとまり（予想・成績・読みもの・このサイト）になっていない：{heads}")
        for href in ("/operator/", "/privacy/", "/contact/", "/about/", "/glossary/", "/days/"):
            if f"href='{href}'" not in foot:
                out.append(f"{rel}：フッターに {href} へのリンクが無い")
    return out


def check_uiux_1218(site: Path) -> list[str]:
    """uiux-1218：トップの「過去の予想」に今日より先の日付が無い。G1のレースページの上に、その年の特集まとめへのリンクがある。"""
    s = read(site, "index.html")
    out = []
    cur = re.search(r"<section class='today' id='today' data-date='(\d{8})'", s)
    past = re.search(r"<section id='past'>(.*?)</section>", s, re.S)
    if cur and past:
        later = [d for d in re.findall(r"href='/(\d{4})/(\d{2})/(\d{2})/'", past.group(1)) if "".join(d) > cur.group(1)]
        if later:
            out.append(f"「過去の予想」に今日より先の日付がある：{later[:3]}")
    for f in race_pages(site):
        t = f.read_text(encoding="utf-8")
        if "data-ns-to='guide'" in t:
            m = re.search(r"<a href='(/column/[^']+-guide/)' data-ns='race' data-ns-to='guide'>", t)
            if not m or not page_file(site, m.group(1)).exists():
                out.append(f"{f.relative_to(site)}：特集まとめへのリンク先が無い")
    return out


def check_adsense_scope(site: Path) -> list[str]:
    """AdSense のコードは、トップにあり、Google の検索に載せないページには無い（2027-01-01。「有用性の低いコンテンツ」への対応）。"""
    code = "adsbygoogle.js"
    out = [] if code in read(site, "index.html") else ["index.html：AdSense のコードが無い（サイトの確認ができなくなる）"]
    for f in site.rglob("*.html"):
        s = f.read_text(encoding="utf-8")[:6000]
        if code in s and (GOOGLE_NOINDEX in s or '<meta name="robots" content="noindex">' in s):
            out.append(f"{f.relative_to(site)}：Google に載せないページに AdSense のコードがある")
    return out[:10]


CHECKS = [check_adsense_scope, check_uiux_1213, check_kaime_rule, check_footer_helpline, check_no_webfont, check_race_names, check_gensen_zero_day, check_noindex_sitemap,
          check_google_scope, check_removed_sitemap, check_own_numbers, check_chatgpt_column, check_rank_link, check_sitemap_pages_are_indexable, check_feed, check_build_stats, check_even_badge, check_strategy_baseline,
          check_buy_guide_link, check_win5, check_kekka_pages, check_hub_order, check_top_rollover, check_no_bars,
          check_internal_links, check_keisan_tools, check_payout_table, check_cancelled_races, check_legacy_html,
          check_skip_rows, check_headline_numbers, check_local_pr, check_year_list_links,
          check_new_lists, check_kekka_same_race, check_uiux_1218]


def main() -> int:
    site = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "_site"
    if not (site / "index.html").exists():
        print(f"サイトが見つからない：{site}")
        return 1
    bad = 0
    for chk in CHECKS:
        try:
            problems = chk(site)
        except Exception as e:  # noqa: BLE001  点検そのものの不具合も「問題」として出す
            problems = [f"点検が途中で止まった：{type(e).__name__}: {e}"]
        print(f"{'NG' if problems else 'ok'}  {chk.__name__[6:]}：{(chk.__doc__ or '').strip().splitlines()[0]}")
        for p in problems:
            print(f"      - {p}")
        bad += bool(problems)
    print(f"\n{len(CHECKS) - bad}/{len(CHECKS)} ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
