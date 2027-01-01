"""検索から1ページだけ読んで帰る人に「次の1クリック」と「毎週来る場所」を用意する部品（build.py から呼ぶ）。

GA4（2026-11-19時点の28日分）では、検索から来た人の入口は G1特集・馬のページ・重賞ページが9割で、
見るのは平均1.4ページ、2回以上来た人は約5%だった。そこで：

- next_card / next_mini：馬・重賞・特集・データ記事のページに、そのレースのAI予想と「AI vs あなた」への入口を置く
  （予想がまだなら公開予定の日と、毎週更新のまとめページへ案内する）
- /weekend/：今週末の重賞（予想の公開状況・特集・過去データ）と先週の結果を毎回のビルドで入れ替える固定ページ

重賞の日程は data/graded_hist/<年>.json（JRA公式の一覧から集めたもの。まだ行われていないレースも入っている）。
URL名は scraper/graded_cols.py と同じ決め方にする（略称と正式名のずれをそろえるため）。
"""
from __future__ import annotations

import contextlib
import io
import re
import sys
from datetime import datetime, timedelta, timezone


def _is_hit(sc: dict) -> bool:
    """当たり券が1点以上あるか（返還だけのレースは的中ではない）。scraper/score.py の is_hit と同じ決まり。"""
    if sc.get("hit_count") is not None:
        return int(sc["hit_count"]) > 0
    return (sc.get("return") or 0) > 0

WD = "月火水木金土日"
JRA = ("札幌", "函館", "福島", "新潟", "東京", "中山", "中京", "京都", "阪神", "小倉")
# 手で書いた特集（columns の series）と重賞ページの対応
FEATURE_RACE = {"eliza2026": "queen-elizabeth-cup", "mile2026": "mile-championship", "jc2026": "japan-cup",
                "jcd2026": "champions-cup", "arima2026": "arima-kinen", "hjf2026": "hanshin-juvenile-fillies", "afs2026": "asahi-hai-fs",
                "daishogai2026": "nakayama-daishogai", "hopeful2026": "hopeful-stakes", "tdt2026": "tokyo-daishoten",
                # 2027年（scraper/g1_hub_cols.py の NEXT が、レースの約5か月前から特集まとめを作る）
                "nkimpai2027": "nakayama-kimpai", "kkimpai2027": "kyoto-kimpai", "feb2027": "february-stakes", "takamatsu2027": "takamatsunomiya-kinen",
                "osaka2027": "osaka-hai", "oka2027": "oka-sho", "ngj2027": "nakayama-grand-jump", "satsuki2027": "satsuki-sho",
                "tenharu2027": "tenno-sho-spring", "nhk2027": "nhk-mile-cup", "vm2027": "victoria-mile", "oaks2027": "oaks", "derby2027": "derby",
                "yasuda2027": "yasuda-kinen", "takara2027": "takarazuka-kinen"}

_B = None
TODAY = ""
SCHED: list[dict] = []           # これから（と直近）のJRA重賞：{date, name, grade, venue, course, slug}
SCHED_BY_SLUG: dict[str, list[dict]] = {}
PREDS: dict[str, list[tuple]] = {}  # 重賞の slug → [(日付, 予想)]（古い順）
FEAT: dict[str, list[dict]] = {}   # 重賞の slug → 特集の記事（order 順）
GDATA: dict[str, list[dict]] = {}  # 重賞の slug → 過去20年データ記事
ENTRIES: dict[str, dict] = {}       # 重賞の slug → 出走予定馬（JRA発表のプレレーティング。これから行われるレースだけ）
ENTRY_BY_HORSE: dict[str, dict] = {}  # 馬名 → {date, slug, name}（出走予定馬に載っている、これからのG1）
LAST_RUN: dict[str, dict] = {}      # 馬名 → このサイトで予想したレースでの直近の結果（出走予定馬の分だけ）
GRADED_YEAR: dict[str, list] = {}   # 馬名 → 今年のJRA重賞の出走（data/graded_hist。出走予定馬の分だけ）
NOMS: dict[str, dict] = {}          # 重賞の slug → 特別レース登録馬（data/nominations。JRA発表。プレレーティングより前から出る）
NOM_BY_HORSE: dict[str, dict] = {}  # 馬名 → {date, slug, name}（これからの重賞に特別登録している）
WAKU: dict[str, dict] = {}          # 重賞の slug → 出走馬・枠順（JRA発表。data/races の出馬表か data/waku。これから行われるレースだけ）
PRE_EVAL: dict[str, dict] = {}      # 重賞の slug → G1の事前評価（data/pre_eval。scraper/pre_eval.py が登録馬の段階で作る。いちばん新しい開催日の分）
AUTO_COL: dict[str, str] = {}       # レースID → そのレースの全頭診断の記事（columns の auto: true）
_K: dict = {}                       # graded_cols.keyed（JRA重賞の全年の結果。特集まとめの結果の箱に使う）
AUTO_HUBS: set[str] = set()          # FEATURE_RACE のうち、G1以外の重賞の特集まとめ（自動。column.register_auto_hubs が足す）の series
GRADES = ("G1", "G2", "G3", "J・G1", "J・G2", "J・G3")
JRA_VENUE_CODE ={"01": "札幌", "02": "函館", "03": "福島", "04": "新潟", "05": "東京", "06": "中山", "07": "中京", "08": "京都", "09": "阪神", "10": "小倉"}


def _full_name(abbr: str) -> str:
    """重賞の一覧の略し方（「中山牝馬S」「阪神C」）を正式な名前に。レースガイドが無いレースの名前に使う。"""
    try:
        import graded_cols as G  # noqa: PLC0415
        return G.expand(abbr or "")
    except Exception:  # noqa: BLE001
        return abbr or ""


def _schedule(root, today: str) -> list[dict]:
    global _K
    try:
        sys.path.insert(0, str(root / "scraper"))
        import graded_cols as G  # noqa: PLC0415
        with contextlib.redirect_stdout(io.StringIO()):
            keyed = G.keyed(G.load_all())
    except Exception:  # noqa: BLE001
        return []
    _K = keyed
    lo = (datetime.strptime(today, "%Y%m%d") - timedelta(days=14)).strftime("%Y%m%d")
    out = []
    for slug, years in keyed.items():
        if slug.startswith("abbr:"):
            continue
        for r in years.values():
            if r.get("date", "") >= lo:
                out.append({"date": r["date"], "abbr": r.get("abbr", ""), "grade": r.get("grade", ""), "venue": r.get("venue", ""),
                            "course": (r.get("course") or "").replace(" ", "").replace(",", "").replace("メートル", "m"), "slug": slug})
    out.sort(key=lambda x: (x["date"], x["slug"]))
    return out


def prepare(B, by_date: dict, today: str) -> None:
    """ビルドの最初の方で1回だけ呼ぶ（重賞ページ・馬のページ・コラムより前）。"""
    global _B, TODAY, SCHED
    _B, TODAY = B, today
    import column  # noqa: PLC0415
    import extra  # noqa: PLC0415
    SCHED = _schedule(B.ROOT, today)
    for r in SCHED:
        g = B.load_guide(B.ROOT / "data" / "race_guides" / f"{r['slug']}.json") or {}
        r["name"] = g.get("name") or _full_name(r["abbr"])
        SCHED_BY_SLUG.setdefault(r["slug"], []).append(r)
    PREDS.clear()
    for d, ps in by_date.items():
        for p in ps:
            name = p.get("race_name") or p["_race"].get("race_name") or p["_race"].get("title_text") or ""
            g = extra.grade_of(p["_race"], name)
            if g:
                slug = extra.graded_slug(name, B.VENUE_SLUG.get(B.venue_of(p), "venue"))
                PREDS.setdefault(slug, []).append((d, p, extra.clean_name(name), g))
    for v in PREDS.values():
        v.sort(key=lambda x: (x[0], x[1]["_race"].get("post_time") or ""))
    FEAT.clear(); GDATA.clear(); AUTO_COL.clear()
    cols = column.columns()
    column.register_auto_hubs(cols)  # G1以外の重賞の特集まとめ（自動）も FEATURE_RACE に入れてから、レースごとの特集を集める
    for c in cols:
        if c["draft"]:
            continue
        if c.get("auto") == "true" and c.get("race_id"):
            AUTO_COL[c["race_id"]] = c["slug"]
        s = c.get("series")
        if s in FEATURE_RACE:
            FEAT.setdefault(FEATURE_RACE[s], []).append(c)
        elif s == "gdata" and c.get("race"):
            GDATA.setdefault(c["race"], []).append(c)
    for v in list(FEAT.values()) + list(GDATA.values()):
        v.sort(key=lambda c: int(c.get("order") or 0))
    _load_entries(B, by_date)
    _load_nominations(B)
    _load_waku(B)
    _load_pre_eval(B)


def _load_nominations(B) -> None:
    """data/nominations（scraper/jra_nominations.py が「特別レース登録馬」から作る）のうち、これからの重賞の分を読む。"""
    import unicodedata  # noqa: PLC0415
    import extra  # noqa: PLC0415
    nf = lambda x: unicodedata.normalize("NFKC", str(x or "")).replace(" ", "").replace("\u3000", "")
    NOMS.clear(); NOM_BY_HORSE.clear()
    for f in sorted((B.ROOT / "data" / "nominations").glob("*.json")):
        d = B.load_json(f) or {}
        if not d.get("grade") or d.get("date", "") < TODAY or not d.get("horses"):
            continue
        venue = d.get("venue") or JRA_VENUE_CODE.get((d.get("cname") or "")[9:11], "")
        slug = extra.graded_slug(d.get("race") or "", B.VENUE_SLUG.get(venue, "venue"))
        if slug not in SCHED_BY_SLUG:
            continue
        sch = SCHED_BY_SLUG.get(slug) or []
        name = next((r["name"] for r in sch if r["date"] == d["date"]), "") or d.get("race", "")
        NOMS[slug] = {**d, "name": name, "venue": venue}
        for h in d["horses"]:
            NOM_BY_HORSE.setdefault(nf(h["name"]), {"date": d["date"], "slug": slug, "name": name, "kind": "nom"})


def nominations_section(slug: str) -> str:
    """プレレーティング（出走予定馬）がまだの重賞に出す「特別登録馬」の表（JRA発表）。"""
    d = NOMS.get(slug)
    if not d or slug in ENTRIES or _B is None:
        return ""
    B, esc = _B, _B.esc
    import horses  # noqa: PLC0415
    import unicodedata  # noqa: PLC0415
    nf = lambda x: unicodedata.normalize("NFKC", str(x or "")).replace(" ", "").replace("\u3000", "")
    when = f"このサイトのAI予想は{esc(publish_when(d['date'], slug))}（枠順の確定後）。"
    head = (f"<section class='card' id='entries'><h2>{esc(d['name'])}{d['date'][:4]}の特別登録馬（{len(d['horses'])}頭）</h2>"
            f"<p>{esc(day_jp(d['date']))}の{esc(d['name'])}に特別登録した馬の一覧（JRA発表）。実際に出走する馬は、出馬投票と枠順の確定で決まる。{when}</p>")
    if d.get("fetched_from"):  # JRAの馬ページが読めない間の一覧：手元の近走・通算は古いことがあるので出さず、登録の発表にある項目だけを並べる
        rows = "".join(f"<tr><td class='nm'>{B.link_horse(h['name'])}</td><td class='nw'>{esc(h.get('sex_age', ''))}</td>"
                       f"<td class='nw'>{h['weight'] if h.get('weight') else '-'}</td><td>{esc(h.get('trainer', ''))}"
                       f"{'（' + esc(h['base']) + '）' if h.get('base') else ''}</td><td>{esc(h.get('sire', ''))}</td></tr>" for h in d["horses"])
        return (head + "<div class='scroll'><table class='ent'><thead><tr><th>馬名</th><th>性齢</th><th>斤量</th><th>調教師</th><th>父</th></tr></thead>"
                f"<tbody>{rows}</tbody></table></div><p class='meta'>JRAが発表した特別登録による（{esc((d.get('fetched') or '')[:10])}時点）。"
                "並びは五十音順で、枠順ではない。枠順が発表されると、この表は出走馬・枠順の表に替わる。</p></section>")
    rows = ""
    for h in d["horses"]:
        nm = nf(h["name"])
        x = horses.INFO.get(nm) or {}
        ip = x.get("profile") or {}
        sa = h.get("sex_age") or (f"{ip.get('性別', '')}{re.sub(r'[^0-9]', '', ip.get('馬齢', ''))}" if ip.get("性別") else "")
        run = next((r for r in x.get("runs") or [] if (r.get("finish") or "").isdigit()), None)
        rd = (run or {}).get("date", "")
        rd = rd[5:] if rd[:4] == TODAY[:4] else rd  # 今年なら「11月1日」、去年より前なら「2025年12月28日」
        last = f"{esc(rd)} {esc(horses._where(run))} {esc(run.get('finish', ''))}着" if run else "-"
        rec = x.get("record") or {}
        rows += (f"<tr><td class='nm'>{B.link_horse(h['name'])}</td><td class='nw'>{esc(sa)}</td>"
                 f"<td>{esc(re.sub(r'（.*?）', '', ip.get('調教師名', '')).strip())}</td><td>{last}</td>"
                 f"<td class='nw'>{esc(str(rec.get('starts', '')) + '戦' + str(rec.get('wins', '')) + '勝') if rec else '-'}</td></tr>")
    return (head +
            "<div class='scroll'><table class='ent'><thead><tr><th>馬名</th><th>性齢</th><th>調教師</th><th>直近の出走</th><th>通算</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></div>"
            f"<p class='meta'>出典：JRA「特別レース登録馬」（{esc((d.get('fetched') or '')[:10])}時点）。直近の出走と通算の成績はJRAの競走馬情報による（地方・海外のレースを含む）。"
            "外国馬・地方馬は一覧に入らないことがある。</p></section>")


def _load_entries(B, by_date: dict) -> None:
    """data/entries（scraper/jra_entries.py が JRA のプレレーティングから作る）を読み、出走予定馬の前走と今年の重賞成績を添える。"""
    import unicodedata  # noqa: PLC0415
    nf = lambda x: unicodedata.normalize("NFKC", str(x or "")).replace(" ", "").replace("\u3000", "")
    ENTRIES.clear(); ENTRY_BY_HORSE.clear(); LAST_RUN.clear(); GRADED_YEAR.clear()
    for f in sorted((B.ROOT / "data" / "entries").glob("*.json")):
        d = B.load_json(f) or {}
        if not d.get("horses") or d.get("date", "") < TODAY:
            continue
        if d["slug"] in ENTRIES and ENTRIES[d["slug"]]["date"] <= d["date"]:
            continue
        sch = SCHED_BY_SLUG.get(d["slug"]) or []
        d["name"] = next((r["name"] for r in sch if r["date"] == d["date"]), "") or d.get("race", "")
        d["course"] = next((r["course"] for r in sch if r["date"] == d["date"]), "")
        ENTRIES[d["slug"]] = d
    for slug, d in ENTRIES.items():
        for h in d["horses"]:
            ENTRY_BY_HORSE.setdefault(nf(h["name"]), {"date": d["date"], "slug": slug, "name": d["name"]})
    if not ENTRY_BY_HORSE:
        return
    for d in sorted(by_date):
        if d > TODAY:
            continue
        for p in by_date[d]:
            rows = (p.get("_result") or {}).get("rows") or []
            if not rows:
                continue
            fin = {x.get("number"): x.get("finish") for x in rows}
            for h in p["_race"].get("horses") or []:
                nm = nf(h.get("name"))
                if nm in ENTRY_BY_HORSE and fin.get(h.get("number")) not in (None, ""):
                    LAST_RUN[nm] = {"date": d, "path": B.race_path(d, p), "label": B.race_label(p), "finish": str(fin.get(h.get("number"))),
                                    "pop": h.get("popularity")}
    try:
        import graded_cols as G  # noqa: PLC0415
        with contextlib.redirect_stdout(io.StringIO()):
            all_ = G.load_all()
        for r in all_.get(int(TODAY[:4]), []):
            for x in r.get("rows") or []:
                nm = nf(x.get("name"))
                if nm in ENTRY_BY_HORSE:
                    GRADED_YEAR.setdefault(nm, []).append({"date": r["date"], "race": r.get("abbr", ""), "grade": r.get("grade", ""),
                                                           "fin": x.get("fin"), "pop": x.get("pop")})
        for v in GRADED_YEAR.values():
            v.sort(key=lambda a: a["date"])
    except Exception:  # noqa: BLE001
        pass


def _rating_num(h: dict) -> int:
    m = re.match(r"\d+", h.get("rating") or "")
    return int(m.group(0)) if m else 0


def entries_section(slug: str) -> str:
    """重賞ページに出す「出走予定馬」の表（JRA発表）。これから行われるレースで、発表済みのときだけ。"""
    d = ENTRIES.get(slug)
    if not d or _B is None:
        return ""
    B, esc = _B, _B.esc
    import unicodedata  # noqa: PLC0415
    nf = lambda x: unicodedata.normalize("NFKC", str(x or "")).replace(" ", "").replace("\u3000", "")
    md_ = lambda x: f"{int(x[4:6])}/{int(x[6:8])}"
    rows = ""
    for h in sorted(d["horses"], key=lambda h: (-_rating_num(h), h["name"])):
        nm = nf(h["name"])
        gy = [a for a in GRADED_YEAR.get(nm, []) if a["date"] < d["date"]]
        lr = LAST_RUN.get(nm)
        gl = gy[-1] if gy else None
        last = ""
        if lr and (not gl or lr["date"] >= gl["date"]):
            last = (f"<a href='{lr['path']}'>{esc(md_(lr['date']))} {esc(lr['label'].split(' ', 1)[-1])}</a> {esc(lr['finish'])}"
                    + ("着" if lr["finish"].isdigit() else "") + (f"（{esc(lr['pop'])}人気）" if lr.get("pop") else ""))
        elif gl:
            f_ = gl["fin"]
            last = (f"{esc(md_(gl['date']))} {esc(gl['race'])} {esc(f_)}{'着' if isinstance(f_, int) else ''}"
                    + (f"（{esc(gl['pop'])}人気）" if gl.get("pop") else ""))
        ran = [a for a in gy if isinstance(a["fin"], int)]
        rec = f"{len(ran)}戦{sum(a['fin'] == 1 for a in ran)}勝" if ran else "-"
        tag = (f"<small>（{esc(h.get('country') or '外国')}の馬）</small>" if h.get("foreign")
               else (f"<small>（{esc(h['origin'])}）</small>" if h.get("origin") else ""))
        rows += (f"<tr><td class='nm'>{B.link_horse(h['name'])}{tag}</td><td class='nw'>{esc(h.get('sex', ''))}{esc(h.get('age', ''))}</td>"
                 f"<td>{esc(h.get('trainer', ''))}</td><td>{last or '-'}</td><td class='nw'>{esc(rec)}</td>"
                 f"<td>{esc(h.get('rating') or '-')}<small>{('　' + esc(h['rating_race'])) if h.get('rating_race') else ''}</small></td></tr>")
    n = len(d["horses"])
    reg = (f"特別登録{d['registered']}頭" + (f"と外国馬{d['registered_foreign']}頭" if d.get("registered_foreign") else "")) if d.get("registered") else f"{n}頭"
    pub = d.get("published") or ""
    pub_t = f"{int(pub[5:7])}月{int(pub[8:10])}日" if len(pub) == 10 else ""
    mx = f"出走できるのは最大{d['max_runners']}頭で、" if d.get("max_runners") else ""
    pred = next((p for dd, p, *_ in PREDS.get(slug) or [] if dd == d["date"]), None)
    when = ("AI予想を公開中：<a href='" + B.race_path(d["date"], pred) + "'>全頭の評価と買い目を見る</a>" if pred
            else f"このサイトのAI予想は{esc(publish_when(d['date'], slug))}（枠順の確定後）。")
    return (f"<section class='card' id='entries'><h2>{esc(d['name'])}{d['date'][:4]}の出走予定馬（{esc(reg)}）</h2>"
            f"<p>{esc(day_jp(d['date']))}の{esc(d['name'])}に登録した馬の一覧（JRAが{esc(pub_t)}に発表した、出走予定馬のプレレーティング）。"
            f"{esc(mx)}登録がそれより多いときは、JRAの決まりで出走できる馬が決まる。下の表はレーティングの高い順。{when}</p>"
            "<div class='scroll'><table class='ent'><thead><tr><th>馬名</th><th>性齢</th><th>調教師</th><th>直近の出走（わかる範囲）</th><th>今年のJRA重賞</th><th>レーティング（今年の最高値）</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></div>"
            f"<p class='meta'>出典：JRA「<a href='{esc(d['source'])}' target='_blank' rel='noopener'>{esc(d['name'])} プレレーティング</a>」。"
            "直近の出走は、このサイトが予想したレース（10月26日から）とJRAの重賞の成績のうち新しいもの。オープン特別や海外のレースなどは入らないことがある。今年のJRA重賞は1月からの重賞だけの成績（海外・地方・重賞以外は含まない）。"
            "回避・除外などで変わることがあるので、正式な出走馬は枠順の確定（JRAの発表）で確認してほしい。</p></section>")


def entries_date(slug: str) -> str:
    """題名の元にしたJRAの発表（枠順・出走馬・出走予定馬）を取り込んだ日（YYYY-MM-DD）。サイトマップの更新日に使う。無ければ空。"""
    x = _pre(slug)
    if x:
        return x["since"]
    d = ENTRIES.get(slug)
    return (d.get("fetched") or d.get("published") or "")[:10] if d else ""


def entries_title(slug: str) -> tuple[str, str] | None:
    """JRAの発表（枠順・出走馬・出走予定馬）が出ていて、そのレースの予想がまだのときの (題名の頭, 説明文)。"""
    x = _pre(slug)
    return (x["head"], x["desc"]) if x else None


def _iso(d: str) -> str:
    return f"{d[:4]}-{d[4:6]}-{d[6:8]}"


# JRAの出馬表の発表の型（https://www.jra.go.jp/faq/pop02/2_2.html。2026-12-03に確認）。レースの名前は重賞ページの名前（slug）。
# (1) 木曜の14時すぎに、馬番・枠番つきで発表するG1
WAKU_THU = frozenset({"oka-sho", "satsuki-sho", "tenno-sho-spring", "oaks", "derby", "takarazuka-kinen", "kikka-sho",
                      "tenno-sho-autumn", "japan-cup", "champions-cup"})
# (1)と同じ扱いを、JRAがその年だけ案内しているレース：(重賞ページの名前, 年)
WAKU_THU_ONCE = frozenset({("hopeful-stakes", "2026")})
# (2) 木曜の14時すぎに馬番なしで発表し、金曜の9時すぎに馬番・枠番を付けるG1（前日発売あり）
WAKU_FRI9 = frozenset({"february-stakes", "takamatsunomiya-kinen", "osaka-hai", "nhk-mile-cup", "victoria-mile", "yasuda-kinen",
                       "sprinters-stakes", "shuka-sho", "queen-elizabeth-cup", "mile-championship", "hanshin-juvenile-fillies",
                       "asahi-hai-fs"})
# 有馬記念の公開枠順抽選の時刻（JRAが年ごとに案内する。2026年は「12月24日（木）18時30分ごろ 枠順（馬番）公開抽選」。
# 開始か終了かは書かれていないので、JRAの書き方のまま使う）。案内が無い年は時刻を書かない
# 値は (文に書く時刻, 特集まとめの冒頭の箱に書く短い言い方)
ARIMA_DRAW = {"2026": ("18時30分ごろ", "夜の抽選")}


def _thu(d: str) -> str:
    """レースの週の木曜（JRAが出走馬を発表する日）。"""
    x = _dt(d)
    return (x - timedelta(days=(x.weekday() - 3) % 7)).strftime("%Y%m%d")


def _waku_day(d: str) -> str:
    """レースの週の金曜。(2)のG1と、ほかの土日のG1・J・G1（前日発売あり）の枠順が出る日（9時すぎか10時すぎ）。"""
    x = _dt(d)
    return (x - timedelta(days=(x.weekday() - 4) % 7)).strftime("%Y%m%d")


def _waku_kind(slug: str, d: str, g1: bool | None = None) -> str:
    """枠順の出方。arima＝木曜の公開抽選、thu＝木曜の14時すぎに馬番つき、fri9＝木曜の14時すぎに馬番なし→金曜の朝、
    fri＝木曜の16時すぎに馬番なし→金曜の朝（土日のG1・J・G1）、空＝日が言えない（前日発売の無い重賞・平日や祝日のレースなど）。
    g1 を渡さなければ、日程（SCHED_BY_SLUG）の格を見る。"""
    if slug == "arima-kinen":
        return "arima"
    if _dt(d).weekday() not in (5, 6):
        return ""
    if slug in WAKU_THU or (slug, d[:4]) in WAKU_THU_ONCE:
        return "thu"
    if slug in WAKU_FRI9:
        return "fri9"
    if g1 is None:
        g1 = _sched_of(slug, d).get("grade") in ("G1", "J・G1")
    return "fri" if g1 else ""


def _waku_when(slug: str, d: str) -> str:
    """枠順（馬番）が出る「いつ」。言い切れるのは、JRAの案内にあるレース（_waku_kind）だけ。ほかは空（「枠順の確定で決まる」とだけ書く）。"""
    k = _waku_kind(slug, d)
    if k == "arima":
        tm = ARIMA_DRAW.get(d[:4], ("", ""))[0]
        return f"{day_jp(_thu(d))}の{tm + 'の' if tm else ''}公開抽選"
    if k == "thu":
        return f"{day_jp(_thu(d))}の14時すぎ"
    if k in ("fri9", "fri"):
        return f"{day_jp(_waku_day(d))}の朝"
    return ""


def _waku_by(slug: str, d: str) -> str:
    """「馬番と枠番は〇〇決まる」の〇〇（助詞つき）。"""
    w = _waku_when(slug, d)
    if not w:
        return "枠順の確定で"
    return w + ("で" if w.endswith("抽選") else "に")


def _kg(w) -> str:
    try:
        return f"{float(w):.1f}"
    except (TypeError, ValueError):
        return str(w or "")


def _nf(x) -> str:
    import unicodedata  # noqa: PLC0415
    return unicodedata.normalize("NFKC", str(x or "")).replace(" ", "").replace("　", "")


def _top_names(slug: str, names: list[str], n: int = 3) -> list[str]:
    """説明文に名前を出す馬：JRAのプレレーティングの高い順。無い馬は獲得賞金（JRAの馬ページの総賞金）の多い順。"""
    import horses  # noqa: PLC0415
    rt = {_nf(h["name"]): _rating_num(h) for h in (ENTRIES.get(slug) or {}).get("horses") or []}

    def prize(nm: str) -> int:
        s = ((horses.INFO.get(_nf(nm)) or {}).get("profile") or {}).get("総賞金") or ""
        return int(re.sub(r"\D", "", s) or 0)
    return sorted(names, key=lambda nm: (-rt.get(_nf(nm), 0), -prize(nm)))[:n]


def _sched_of(slug: str, d: str) -> dict:
    return next((r for r in SCHED_BY_SLUG.get(slug) or [] if r["date"] == d), {})


def _pre(slug: str) -> dict | None:
    """これから行われる重賞で、予想がまだのときの、JRAの発表のうち新しいもの：
    枠順（馬番あり）→ 出走馬（木曜の夕方。馬番なし）→ 出走予定馬（G1のプレレーティング）。
    特別登録馬は外国馬が入らず頭数が実際と違うことがあるので、題名には使わない。{phase, head, desc, since} か None。"""
    up = sorted((r for r in SCHED_BY_SLUG.get(slug) or [] if r["date"] >= TODAY), key=lambda r: r["date"])
    if not up or any(dd == up[0]["date"] for dd, *_ in PREDS.get(slug) or []):
        return None
    r = up[0]
    d, name, y = r["date"], r["name"], r["date"][:4]
    where = f"{r.get('venue', '')}{r.get('course', '')}"
    prev = day_jp((_dt(d) - timedelta(days=1)).strftime("%Y%m%d"))
    w = WAKU.get(slug)
    if w and w["date"] == d:
        hs = w["horses"]
        top = _top_names(slug, [h["name"] for h in hs])
        if w["numbered"]:
            pos = {h["name"]: h for h in hs}
            desc = (f"{day_jp(d)}に{where}で行われる{name}{y}の枠順が確定した。"
                    + "、".join(f"{x}は{pos[x].get('frame')}枠{pos[x].get('number')}番" for x in top)
                    + f"。{len(hs)}頭の騎手・斤量つき。AI予想は{prev}の夜までに公開。")
            return {"phase": "waku", "date": d, "head": f"{name}{y}の枠順確定・出走馬{len(hs)}頭", "desc": desc, "since": w["since"]}
        desc = (f"{day_jp(d)}に{where}で行われる{name}{y}の出走馬{len(hs)}頭が決まった。{'、'.join(top)}など、騎手・斤量つき。"
                f"馬番と枠番は{_waku_by(slug, d)}決まり、AI予想は{prev}の夜までに公開。")
        return {"phase": "runners", "date": d, "head": f"{name}{y}の出走馬確定（{len(hs)}頭）", "desc": desc, "since": w["since"]}
    e = ENTRIES.get(slug)
    if e and e["date"] == d:
        n = len(e["horses"])
        names = "、".join(h["name"] for h in sorted(e["horses"], key=lambda h: -_rating_num(h))[:3])
        desc = (f"{day_jp(d)}に{e.get('venue', '') or r.get('venue', '')}{e.get('course', '') or r.get('course', '')}で行われる{e['name']}{y}の出走予定馬{n}頭。"
                f"{names}など、直近の出走・今年の重賞成績・レーティングつき。AI予想は{prev}の夜までに公開。")
        return {"phase": "entries", "date": d, "head": f"{e['name']}{y}の出走予定馬（{n}頭）", "desc": desc,
                "since": (e.get("fetched") or e.get("published") or "")[:10]}
    return None


# ---------- G1の事前評価（登録馬の段階のAIの評価。scraper/pre_eval.py が作る） ----------
def _load_pre_eval(B) -> None:
    PRE_EVAL.clear()
    for f in sorted((B.ROOT / "data" / "pre_eval").glob("*.json")):
        d = B.load_json(f) or {}
        if d.get("slug") and d.get("date") and d.get("horses") and (d["slug"] not in PRE_EVAL or PRE_EVAL[d["slug"]]["date"] < d["date"]):
            PRE_EVAL[d["slug"]] = d


def _pre_eval_mode(slug: str) -> tuple[dict, str] | None:
    """(事前評価, 出し方)。出し方は "table"（確定版の予想がまだ）か "line"（予想が出た・レースが終わった）。無ければ None。"""
    import sitekit  # noqa: PLC0415
    pe = PRE_EVAL.get(slug)
    if not pe:
        return None
    return pe, sitekit.pre_eval_mode(pe["date"], TODAY, any(dd == pe["date"] for dd, *_ in PREDS.get(slug) or []))


def pre_eval_live(slug: str, d: str = "") -> dict | None:
    """表で出している事前評価の見出し用の材料：{date, n, kind, top（暫定の上位3頭）, asof}。出していなければ None。"""
    import sitekit  # noqa: PLC0415
    x = _pre_eval_mode(slug)
    if not x or x[1] != "table" or (d and x[0]["date"] != d):
        return None
    pe = x[0]
    rows = sitekit.pre_eval_rows(pe)
    mk = pe.get("marks") or {}
    top = [mk[k] for k in ("◎", "〇", "▲") if mk.get(k)] or [r["name"] for r in rows[:3]]
    return {"date": pe["date"], "n": pe.get("n") or len(rows), "kind": "出走予定馬" if pe.get("kind") == "entries" else "登録馬",
            "top": top[:3], "asof": pe.get("asof") or ""}


def pre_eval_head(slug: str) -> dict | None:
    """重賞ページの題名を「AI予想｜…の事前評価」にするときの材料（pre_eval_live と同じ形）。
    出走馬・枠順が確定したあとは None（「枠順確定」「出走馬確定」の題名を優先する）。"""
    import sitekit  # noqa: PLC0415
    x = pre_eval_live(slug)
    return x if x and sitekit.pre_eval_owns_title("table", (_pre(slug) or {}).get("phase")) else None


def pre_eval_date(slug: str) -> str:
    """事前評価を作った日（YYYY-MM-DD）。重賞ページの更新日に使う。無ければ空。"""
    return (PRE_EVAL.get(slug) or {}).get("asof") or ""


def pre_eval_section(slug: str) -> str:
    """重賞ページに出す「AIの事前評価」。確定版の予想が出る前は表、出たあとは「事前評価では◎〇〇だった」の1行。"""
    import sitekit  # noqa: PLC0415
    x = _pre_eval_mode(slug)
    if not x or _B is None:
        return ""
    B, esc = _B, _B.esc
    pe, mode = x
    d, name, y = pe["date"], pe.get("name") or "", pe["date"][:4]
    asof = pe.get("asof") or ""
    as_md = f"{int(asof[5:7])}月{int(asof[8:10])}日" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", asof) else ""
    rows = sitekit.pre_eval_rows(pe)
    hon = (pe.get("marks") or {}).get("◎") or (rows[0]["name"] if rows else "")
    if mode == "line":  # 確定版の予想が出たあと（レースのあとも）：何を◎にしていたかだけ残す
        if not hon:
            return ""
        p = next((p for dd, p, *_ in PREDS.get(slug) or [] if dd == d), None)
        h2 = (p or {}).get("marks", {}).get("◎")
        fin = (f"確定版のAI予想は<a href='{B.race_path(d, p)}'>◎{esc(h2)} {esc(B.horse_name(p, h2))}</a>。" if p and h2 is not None else "")
        return (f"<p class='meta' id='pre-eval'>{esc(name)}{y}：{esc(as_md)}時点のAIの事前評価（枠順・騎手・オッズが出る前。成績には数えない）では"
                f"◎{esc(hon)}だった。{fin}</p>")
    kind = "出走予定馬" if pe.get("kind") == "entries" else "登録馬"
    w = WAKU.get(slug) if (WAKU.get(slug) or {}).get("date") == d else None
    runners = {_nf(h["name"]) for h in w["horses"]} if w else None  # 出走馬が確定したあとは、出走しない馬に印を付ける
    trs = ""
    for r in rows:
        gone = runners is not None and _nf(r["name"]) not in runners
        wp = f"{r['win_pct']}%" if r["win_pct"] is not None else "-"
        trs += (f"<tr{' class=\'out\'' if gone else ''}><td class='nw mk'>{esc(r['mark'])}</td>"
                f"<td class='nm'>{B.link_horse(r['name'])}{'<small>（出走せず）</small>' if gone else ''}</td>"
                f"<td class='nw'>{esc(r['score'])}</td><td class='nw'>{esc(wp)}</td><td>{esc(r['comment'])}</td></tr>")
    return (f"<section class='card' id='pre-eval'><h2>{esc(name)}{y} AIの事前評価（{esc(as_md)}時点・{kind}{len(rows)}頭）</h2>"
            + (f"<p>{esc(pe['summary'])}</p>" if pe.get("summary") else "")
            + "<div class='scroll'><table class='ent pre'><thead><tr><th>暫定の印</th><th>馬名</th><th>評価点</th><th>想定勝率</th><th>短評</th></tr></thead>"
            f"<tbody>{trs}</tbody></table></div>"
            f"<p class='meta'>枠順・騎手・オッズが出る前の評価で、成績には数えない。出走しない馬が含まれることがある"
            + ("（出走馬の確定後は「出走せず」と表示）" if runners is not None else "") +
            f"。確定版のAI予想（印と買い目）は{esc(publish_when(d, slug))}。"
            "評価点は、能力（×4）・騎手や厩舎などの人的要素（×2）・条件適性（×1）・展開利（×1）・状態（×1）の45点満点"
            "（<a href='/about/'>予想の方法</a>）。まだ決まっていない騎手・枠順にかかわる軸は、平均の3点にしている。"
            f"評価に使ったのは、JRAが発表した{kind}と、各馬の成績（JRAの競走馬情報の通算成績・直近5走と、このレースの過去の結果）だけ。</p></section>")


def _load_waku(B) -> None:
    """出走馬・枠順（JRA発表）。予想の元データの出馬表（data/races。近走つき。枠順が出た日の早出し予想と前日の夕方に取る）と、
    scraper/jra_waku.py が毎日の昼・午後・夕方・夜と木曜の14:27に取る data/waku を見て、馬番の入っている方を使う。"""
    import extra  # noqa: PLC0415
    WAKU.clear()
    hi = (_dt(TODAY) + timedelta(days=5)).strftime("%Y%m%d")
    for d in sorted({r["date"] for r in SCHED if TODAY <= r["date"] <= hi}):
        cands = [("card", f) for f in sorted((B.ROOT / "data" / "races" / d).glob("jra_*.json"))]
        cands += [("waku", f) for f in sorted((B.ROOT / "data" / "waku").glob(f"{d}_*.json"))]
        for src, f in cands:
            x = B.load_json(f) or {}
            if x.get("grade") not in GRADES or not x.get("horses"):
                continue
            slug = extra.graded_slug(x.get("race_name") or x.get("title_text") or "", B.VENUE_SLUG.get(x.get("venue", ""), "venue"))
            if not _sched_of(slug, d):
                continue
            num = all(h.get("number") for h in x["horses"])
            cur = WAKU.get(slug)
            if cur and (cur["numbered"], cur["src"] == "card") >= (num, src == "card"):
                continue
            WAKU[slug] = {**x, "date": d, "src": src, "numbered": num,
                          "since": (x.get("fetched") or "")[:10] or _iso(min(TODAY, _waku_day(d)))}
    _entries_from_waku()


def _entries_from_waku() -> None:
    """出走馬が決まった重賞の馬を「次走予定」に入れる（馬のページの案内と、Googleに見せる馬のページの判定に使う。2026-12-24）。
    JRAが自動の取得を断るようになり（2026-12-09〜）、出走予定馬・特別登録馬が入らないので、有馬記念の週でも馬のページから有馬記念へ行けなかった。
    出走馬が決まったら、登録だけして出走しない馬は外す。"""
    for slug, w in sorted(WAKU.items(), key=lambda kv: kv[1]["date"]):
        names = {_nf(h["name"]) for h in w["horses"]}
        for by in (ENTRY_BY_HORSE, NOM_BY_HORSE):
            for n in [n for n, e in by.items() if e["slug"] == slug and e["date"] == w["date"] and n not in names]:
                del by[n]
        name = _sched_of(slug, w["date"]).get("name") or w.get("race_name", "")
        for n in names:
            if (ENTRY_BY_HORSE.get(n) or {}).get("date", "9") >= w["date"]:
                ENTRY_BY_HORSE[n] = {"date": w["date"], "slug": slug, "name": name, "kind": "run"}


def waku_section(slug: str) -> str:
    """これから行われる重賞の出走馬・枠順の表（JRA発表）。AI予想を公開していれば、印と予想ページへのリンクも付ける。"""
    w = WAKU.get(slug)
    if not w or _B is None:
        return ""
    B, esc = _B, _B.esc
    d = w["date"]
    name = _sched_of(slug, d).get("name") or w.get("race_name", "")
    pred = next((p for dd, p, *_ in PREDS.get(slug) or [] if dd == d), None)
    mk = B.mark_map(pred) if pred and pred.get("confidence") != "見送り" else {}
    num = w["numbered"]
    hs = sorted(w["horses"], key=lambda h: h.get("number") or 99) if num else list(w["horses"])
    rows = ""
    for h in hs:
        n, fr = h.get("number"), h.get("frame")
        rows += ("<tr>" + (f"<td class='nw'><b class='fr f{esc(fr or '')}'>{esc(fr or '')}</b></td><td class='nw'>{esc(n)}</td>" if num else "")
                 + (f"<td class='nw'><b>{esc(mk.get(n, ''))}</b></td>" if mk else "")
                 + f"<td class='nm'>{B.link_horse(h['name'])}</td><td class='nw'>{esc(h.get('sex_age') or '')}</td>"
                 f"<td class='nw'>{esc(_kg(h.get('weight')))}</td><td>{esc(h.get('jockey') or '')}</td><td>{esc(h.get('trainer') or '')}</td></tr>")
    th = ("<th>枠</th><th>馬番</th>" if num else "") + ("<th>AIの印</th>" if mk else "") + "<th>馬名</th><th>性齢</th><th>斤量</th><th>騎手</th><th>調教師</th>"
    pt = w.get("post_time") or ""
    when = f"{day_jp(d)}{f'{pt}発走' if pt else ''}"
    if num and mk:
        head = f"{name}{d[:4]}の枠順とAIの印"
        intro = (f"{esc(when)}の{esc(name)}の枠順（JRA発表）と、このサイトのAIの印（当日のオッズで変わることがある）。"
                 f"<a href='{B.race_path(d, pred)}'>全頭の評価点・短評と買い目を見る</a>")
    elif num:
        head = f"{name}{d[:4]}の枠順（{len(hs)}頭）"
        intro = f"{esc(when)}の{esc(name)}の枠順が確定した（JRA発表）。このサイトのAI予想は{esc(publish_when(d, slug))}。"
    else:
        head = f"{name}{d[:4]}の出走馬（{len(hs)}頭）"
        intro = (f"{esc(day_jp(d))}の{esc(name)}に出走する{len(hs)}頭が決まった（JRA発表）。馬番と枠番は、{esc(_waku_by(slug, d))}決まる。"
                 f"このサイトのAI予想は{esc(publish_when(d, slug))}（枠順の確定後）。")
    at = (w.get("fetched") or "")[:16]
    return (f"<section class='card' id='entries'><h2>{esc(head)}</h2><p>{intro}</p>"
            f"<div class='scroll wr'><table class='ent nfix wk'><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table></div>"
            f"<p class='meta'>出典：JRA「出馬表」{f'（{esc(at)}時点）' if at else ''}。出走取消・競走除外などで変わることがある。</p></section>")


def live_section(slug: str) -> str:
    """重賞ページ・特集まとめに出すJRA発表の馬の表。出ている中でいちばん新しいもの：枠順（出走馬）→ 出走予定馬 → 特別登録馬。"""
    return waku_section(slug) or entries_section(slug) or nominations_section(slug)


def _guide_name(slug: str) -> str:
    return ((_B.load_json(_B.ROOT / "data" / "race_guides" / f"{slug}.json") or {}).get("name") or "") if _B else ""


def _result_of(slug: str, year: str) -> dict | None:
    """その年のレースの結果：このサイトが予想したレースの結果（data/results）を先に、無ければJRA重賞の成績（data/graded_hist）。"""
    B = _B
    for d, p, name, g in reversed(PREDS.get(slug) or []):
        if d[:4] != year:
            continue
        rows = sorted((x for x in (p.get("_result") or {}).get("rows") or [] if str(x.get("finish") or "").isdigit()),
                      key=lambda x: int(x["finish"]))
        if len(rows) < 3:
            continue
        hs = {h.get("number"): h for h in p["_race"].get("horses") or []}
        r = p["_race"]
        sch = _sched_of(slug, d)
        return {"date": d, "name": sch.get("name") or _guide_name(slug) or name, "p": p,
                "venue": sch.get("venue") or r.get("venue") or B.venue_of(p),
                "course": sch.get("course") or f"{ {'ダ': 'ダート', '障': '障害'}.get(r.get('surface'), r.get('surface') or '') }{r.get('distance') or ''}m".replace(" ", ""),
                "rows": [{"fin": int(x["finish"]), "num": x.get("number"), "frame": (hs.get(x.get("number")) or {}).get("frame"),
                          "name": x.get("name") or (hs.get(x.get("number")) or {}).get("name") or "", "pop": x.get("popularity"),
                          "jockey": (hs.get(x.get("number")) or {}).get("jockey") or ""} for x in rows],
                "pay": {k: [(v.get("combo"), v.get("yen"), v.get("pop")) for v in vs or []] for k, vs in ((p.get("_result") or {}).get("payouts") or {}).items()}}
    r = (_K.get(slug) or {}).get(int(year)) if year.isdigit() else None
    rows = sorted((x for x in (r or {}).get("rows") or [] if isinstance(x.get("fin"), int)), key=lambda x: x["fin"])
    if len(rows) < 3:
        return None
    return {"date": r["date"], "name": _guide_name(slug) or r.get("name") or r.get("abbr") or "", "p": None, "venue": r.get("venue") or "",
            "course": (r.get("course") or "").replace(" ", "").replace(",", "").replace("メートル", "m"),
            "rows": [{"fin": x["fin"], "num": x.get("num"), "frame": x.get("frame"), "name": x.get("name") or "", "pop": x.get("pop"),
                      "jockey": x.get("jockey") or ""} for x in rows],
            "pay": {k: [tuple(v) for v in vs or []] for k, vs in (r.get("pay") or {}).items()}}


def _yen(pay: dict, k: str, pop: bool = False) -> str:
    v = [x for x in pay.get(k) or [] if x and x[1]]
    return "・".join(f"{int(x[1]):,}円" + (f"（{x[2]}番人気）" if pop and len(x) > 2 and x[2] else "") for x in v)


def _hon_line(res: dict) -> str:
    """結果の箱・説明文に使う「AIの◎は〇〇で3着」の文（予想していない・見送りのときは空）。"""
    p = res.get("p")
    if not p or p.get("confidence") == "見送り" or (p.get("marks") or {}).get("◎") is None:
        return ""
    hon = p["marks"]["◎"]
    me = next((x for x in res["rows"] if x.get("num") == hon), None)
    if me:
        return f"AIの◎{_B.horse_name(p, hon)}は{me['fin']}着"
    # 結果を上位5頭までしか持っていないレース（2026-11-01 の中央の11レース）。◎が載っていないのは6着以下で、取消ではない
    # （該当は東京11Rの天皇賞(秋)の◎マスカレードボールだけ。単勝2.5倍で出走し、払い戻しは無かった。2026-12-11 に確認）
    raw = (p.get("_result") or {}).get("rows") or []
    if 0 < len(raw) <= 5 < len(p["_race"].get("horses") or []) and all(str(x.get("finish") or "").isdigit() for x in raw):
        return f"AIの◎{_B.horse_name(p, hon)}は{len(raw) + 1}着以下"
    return f"AIの◎{_B.horse_name(p, hon)}は着順なし（取消・除外・中止など）"


def result_box(slug: str, year: str, full: bool = False) -> str:
    """終わったレースの結果の箱：上位5頭（人気・騎手）、払戻、AIの◎の着順と予想ページへのリンク。
    特集まとめの冒頭には主な払戻（単勝・馬連・3連複・3連単）、「過去の結果」の記事の冒頭（full）には全部の種類を出す。"""
    res = _result_of(slug, year)
    if not res or _B is None:
        return ""
    B, esc = _B, _B.esc
    d, rows = res["date"], res["rows"]
    who = lambda x: x["name"] + (f"（{x['pop']}番人気）" if x.get("pop") else "")
    trs = "".join(
        f"<tr><td class='nw'>{x['fin']}着</td><td class='nw'>"
        + (f"<b class='fr f{esc(x['frame'])}'>{esc(x['num'])}</b>" if x.get("frame") else esc(x.get("num") or ""))
        + f"</td><td class='nm'>{B.link_horse(x['name'])}</td><td class='nw'>{esc(str(x['pop']) + '番人気') if x.get('pop') else '-'}</td>"
        f"<td>{esc(x.get('jockey') or '')}</td></tr>" for x in rows[:5])
    kinds = ("単勝", "複勝", "枠連", "馬連", "ワイド", "馬単", "3連複", "3連単") if full else ("単勝", "馬連", "3連複", "3連単")
    pays = "、".join(f"{k} {_yen(res['pay'], k, pop=k == '3連単')}" for k in kinds if _yen(res["pay"], k))
    ai = ""
    p = res.get("p")
    hl = _hon_line(res)
    if hl:
        sc = B.scored(p)
        bet = ("買い目は的中（払戻" + f"{sc['return']:,}" + "円）。") if sc and sc.get("return") else ("買い目は不的中。" if sc else "")
        ai = f"<p>このサイトの{esc(hl)}。{esc(bet)}<a href='{B.race_path(d, p)}' data-ns='resbox' data-ns-to='race'>AI予想の答え合わせ（全頭の評価点と着順）を見る</a></p>"
    return (f"<section class='card' id='result'><h2>{esc(res['name'])}{year}の結果</h2>"
            f"<p>{esc(day_jp(d))}に{esc(res['venue'])}競馬場の{esc(res['course'])}で行われ、{esc(who(rows[0]))}が勝った。"
            f"2着は{esc(who(rows[1]))}、3着は{esc(who(rows[2]))}。</p>"
            "<div class='scroll'><table class='ent nfix fit'><thead><tr><th>着順</th><th>馬番</th><th>馬名</th><th>人気</th><th>騎手</th></tr></thead>"
            f"<tbody>{trs}</tbody></table></div>" + (f"<p>払戻（100円あたり）：{esc(pays)}。</p>" if pays else "") + ai
            + "<p class='meta'>出典：JRAのレース結果。</p></section>")


def done_box(slug: str, res: dict, where: str, written: str = "") -> str:
    """終わったレースの特集・データ記事（レース前の文のまま残っている記事）の題名のすぐ下に出す、短い結果：上位3頭・3連単と、
    AI予想の答え合わせ・次の重賞の特集への入口（2027-01-01〜）。res は _result_of の形。くわしい結果の箱（result_box）は特集まとめと「過去の結果」の記事に出す。"""
    if not res or _B is None:
        return ""
    B, esc = _B, _B.esc
    d, rows, p = res["date"], res["rows"], res.get("p")
    top = "／".join(f"{x['fin']}着 {x['name']}" + (f"（{x['pop']}番人気）" if x.get("pop") else "") for x in rows[:3])
    pay = _yen(res.get("pay") or {}, "3連単")
    hl = _hon_line(res)
    links = (f"<a href='{B.race_path(d, p)}' data-ns='{esc(where)}-done' data-ns-to='race'>全着順・払戻とAI予想の答え合わせ</a>" if p else
             f"<a href='/graded/{esc(slug)}/' data-ns='{esc(where)}-done' data-ns-to='graded'>{esc(res['name'])}の結果と傾向</a>" if _has_graded(slug) else "")
    nx = _next_hub(d, auto=True)
    if nx:
        links += f"<a href='/column/{esc(nx[0])}/' data-ns='{esc(where)}-done' data-ns-to='hub'>次の重賞：{esc(day_jp(nx[2]))}の{esc(nx[1])}</a>"
    return (f"<section class='card donebox'><p><b>{esc(res['name'])}{esc(d[:4])}は{esc(day_jp(d))}に終わりました</b><br>{esc(top)}。"
            + (f"3連単{esc(pay)}。" if pay else "") + (f"{esc(hl)}。" if hl else "") + "</p>"
            + (f"<p class='meta'>{esc(written)}</p>" if written else "")
            + (f"<p class='go'>{links}</p>" if links else "") + "</section>")


def _graded_slug(d: str, cell: str, g1_only: bool = True) -> str:
    """その日のJRAの重賞のレースの記号。g1_only なら G1（障害の J・G1 を含む）だけ。同じ日に2つ以上あるときは、表のレース名で選ぶ。
    名前のあとの格付けのかっこ（「京阪杯（G3）」）は外して比べる。「天皇賞(秋)」のかっこは名前の一部なので外さない。決められなければ空。"""
    y = int(d[:4])
    c = [(s, r) for s, ys in _K.items() for r in [ys.get(y)] if r and r.get("date") == d
         and (not g1_only or str(r.get("grade") or "").replace("・", "").replace("J", "").strip().upper() == "G1")]
    if len(c) > 1:
        nm = re.sub(r"[（(](?:J・?)?G[123][）)]$", "", cell.strip()).replace(" ", "").replace("　", "")
        c = [(s, r) for s, r in c if nm in ((r.get("name") or "").replace(" ", ""), (r.get("abbr") or "").replace(" ", ""))]
    return c[0][0] if len(c) == 1 else ""


def year_ai_links(body_html: str, year: str, g1_only: bool = True) -> str:
    """「〇年のG1 全レース結果一覧」の表に、同じレースの入口を足す（2026-12-11）。
    この一覧は検索・AIからの入口でいちばん人が来るのに、置いていた案内は「今日のAI予想」で、結果を調べに来た人の用件と合っていなかった
    （11/26〜12/10 で 88人・入口のクリック3回）。終わったレースには「AIの◎は〇着・答え合わせ」、これからのレースには特集かAI予想へのリンクを、
    レース名の欄に出す。このサイトが予想していないレース（公開前の分）には何も足さない。
    g1_only=False は「〇年のJRA重賞 全レース結果一覧（G1・G2・G3）」用（2026-12-11 に別の作業で足された一覧。同じ形の表）。"""
    if _B is None or not year.isdigit():
        return body_html
    B, esc = _B, _B.esc

    def done(m):
        d = f"{year}{int(m.group(2)):02d}{int(m.group(3)):02d}"
        slug = _graded_slug(d, m.group(5), g1_only)
        res = _result_of(slug, year) if slug else None
        hl = _hon_line(res) if res and res["date"] == d else ""
        if not hl:
            return m.group(0)
        return (f"{m.group(1)}{m.group(4)}{m.group(5)}<br><a class='ailink' href='{B.race_path(d, res['p'])}' data-ns='yearlist' data-ns-to='race'>"
                f"{esc(hl.split('（')[0])}｜答え合わせ</a></td>")

    def coming(m):
        d = f"{year}{int(m.group(2)):02d}{int(m.group(3)):02d}"
        slug = _graded_slug(d, m.group(5), g1_only)
        if not slug or d < TODAY:
            return m.group(0)
        t = target(slug)
        if t and t[0] == "pred" and t[1] == d:
            href, txt, to = B.race_path(d, t[2]), "AI予想を公開中", "race"
        elif _hub_col(slug, year):
            href, txt, to = f"/column/{_hub_col(slug, year)}/", f"特集を見る（AI予想は{int(d[4:6])}/{int(d[6:8])}の前日までに公開）", "hub"
        else:
            return m.group(0)
        return (f"{m.group(1)}{m.group(4)}{m.group(5)}<br><a class='ailink' href='{href}' data-ns='yearlist' data-ns-to='{to}'>{esc(txt)}</a></td>")

    out = re.sub(r"(<tr>\s*<td[^>]*>(\d{1,2})/(\d{1,2})</td>\s*)(<td[^>]*>)([^<]+)</td>", done, body_html)
    out = re.sub(r"(<tr>\s*<td[^>]*>(\d{1,2})月(\d{1,2})日[^<]*</td>\s*)(<td[^>]*>)([^<]+)</td>", coming, out)
    i = out.find("class='ailink'")
    if out != body_html and i >= 0:
        txt = ("このサイトのAIがそのレースをどう予想したか（◎の着順と全頭の評価）を見られる" if "｜答え合わせ</a>" in out
               else "過去の傾向をまとめた特集と、AI予想を見られる")
        note = f"<p class='meta'>レース名の下のリンクから、{txt}。</p>"
        j = out.rfind("</h2>", 0, i)
        out = out[:j + 5] + note + out[j + 5:] if j >= 0 else note + out
    return out


def kekka_links(slug: str, year: str, name: str = "") -> list[tuple[str, str, str, str]]:
    """「過去の結果」の記事から、同じレースへの入口（2026-12-11）。(リンク先, 見出し, 説明, 行き先の記号) を出す順に返す：
    その年のレースのAI予想の答え合わせ → その年の特集まとめ → 次の年の特集まとめ → 重賞ページ（傾向と過去のAI予想）。
    過去の結果を調べに来た人に「今日のAI予想」を勧めても用件と合わなかった（11/26〜12/10、ジャパンカップの過去の結果は51人で入口のクリック0〜1回）。
    どれも無ければ空（呼ぶ側は今までの案内のまま）。"""
    if _B is None or not slug or not str(year).isdigit():
        return []
    B, year = _B, str(year)
    res = _result_of(slug, year)
    name = (res or {}).get("name") or name or _guide_name(slug)
    if not name:
        return []
    out = []
    if res and res.get("p") and (hl := _hon_line(res)):
        out.append((B.race_path(res["date"], res["p"]), f"{name}{year}のAI予想の答え合わせ", f"{hl.split('（')[0]}・全頭の評価点と着順", "race"))
    if hub := _hub_col(slug, year):
        sub = (("結果と払戻・" + ("AI予想の答え合わせ・" if res.get("p") else "") + "過去10年の傾向") if res
               else "日程・出走馬・過去10年の傾向。AI予想もここに載る")
        out.append((f"/column/{hub}/", f"{name}{year}の特集まとめ", sub, "hub"))
    if nxt := _hub_col(slug, str(int(year) + 1)):
        out.append((f"/column/{nxt}/", f"{name}{int(year) + 1}の特集まとめ", "次の開催の日程と見どころ", "hubnext"))
    if _has_graded(slug):
        out.append((f"/graded/{slug}/", f"{name}の傾向と過去のAI予想", "このレースのAI予想と結果を年ごとにまとめたページ", "graded"))
    return out


def _pred_since(p: dict, d: str) -> str:
    """予想を最初に公開した日（updates の最初の時刻「11/20 11:30」）。分からなければ今日。"""
    m = re.match(r"(\d{1,2})/(\d{1,2})", ((p.get("updates") or [{}])[0] or {}).get("at") or "")
    if not m:
        return _iso(TODAY)
    y = int(d[:4]) - (1 if int(m.group(1)) > int(d[4:6]) else 0)
    return min(f"{y}-{int(m.group(1)):02d}-{int(m.group(2)):02d}", _iso(TODAY))


def hub_phase(slug: str, year: str) -> dict | None:
    """特集まとめ（〇〇2026-guide）の題名・説明文を、レースの進み具合で変える（検索で使われる言葉が「出走予定馬」→「枠順」→「予想」→「結果」と移るため）。
    出走予定馬（月曜のプレレーティング）→ 出走馬（木曜）→ 枠順（木曜か金曜。_waku_kind）→ AI予想（枠順が出た日から）→ 結果。
    どれでもないとき（登録の前）は None（記事に書いた題名のまま）。{phase, title, desc, since(YYYY-MM-DD)}"""
    if _B is None:
        return None
    B = _B
    tail = "過去10年の傾向もまとめた特集のトップページ。"
    res = _result_of(slug, year)
    if res:
        t = res["rows"]
        who = lambda x: x["name"] + (f"（{x['pop']}番人気）" if x.get("pop") else "")
        tan, t3 = _yen(res["pay"], "単勝"), _yen(res["pay"], "3連単")
        hl = _hon_line(res)
        desc = (f"{res['name']}{year}は{who(t[0])}が勝った。2着{who(t[1])}、3着{who(t[2])}。"
                + (f"単勝{tan}" + (f"、3連単{t3}" if t3 else "") + "。" if tan else "") + (f"{hl}。" if hl else "")
                + f"{day_jp(res['date'])}の{res['venue']}{res['course']}の結果と払戻、AI予想の答え合わせ、" + tail)
        return {"phase": "result", "title": f"{res['name']}{year}の結果と払戻・AI予想の答え合わせ【特集まとめ】", "desc": desc,
                "since": _iso(res["date"])}
    sch = next((r for r in sorted(SCHED_BY_SLUG.get(slug) or [], key=lambda r: r["date"]) if r["date"][:4] == year and r["date"] >= TODAY), None)
    if not sch:
        return None
    d, name = sch["date"], sch["name"]
    where = f"{sch.get('venue', '')}{sch.get('course', '')}"
    pred = next((p for dd, p, *_ in PREDS.get(slug) or [] if dd == d), None)
    if pred:
        pt = pred["_race"].get("post_time") or ""
        head = f"{name}{year}のAI予想"
        when = f"{day_jp(d)}{pt + '発走' if pt else ''}、{where}の"
        mk = pred.get("marks") or {}
        hon = mk.get("◎")
        if pred.get("confidence") == "見送り" or hon is None:
            desc = head + "は見送り（データ不足などで買い目なし）。" + when + "枠順と全頭の評価点、" + tail
        else:
            h = next((x for x in pred["_race"].get("horses") or [] if x.get("number") == hon), {})
            sub = "・".join(f"{m}{B.horse_name(pred, mk[m])}" for m in ("〇", "▲") if mk.get(m) is not None and B.horse_name(pred, mk[m]))
            desc = (head + "は◎" + (f"{h['frame']}枠" if h.get("frame") else "") + f"{hon}番{B.horse_name(pred, hon)}"
                    + (f"、相手は{sub}" if sub else "") + "。" + when + "枠順と全頭の評価点・印、" + tail)
        return {"phase": "pred", "title": f"【AI予想】{name}{year}の枠順と全頭診断・過去10年の傾向【特集まとめ】", "desc": desc,
                "since": _pred_since(pred, d)}
    x = _pre(slug)
    if x and x["date"] == d:
        return {"phase": x["phase"], "title": x["head"] + ("・日程" if x["phase"] == "entries" else "") + "と過去10年の傾向【特集まとめ】",
                "desc": x["desc"] + tail, "since": x["since"]}
    return None


# ---------- 特集まとめの冒頭の箱 ----------
def _md(d: str) -> str:
    x = _dt(d)
    return f"{x.month}/{x.day}({WD[x.weekday()]})"


def _hub_col(slug: str, year: str) -> str:
    """そのレース・その年の特集まとめ（〇〇<年>-guide）の記事名。無ければ空。"""
    return next((c["slug"] for c in FEAT.get(slug) or [] if c["slug"].endswith("-guide") and str(c.get("series", ""))[-4:] == year), "")


def hub_date(series) -> str:
    """特集（series）のレースの日（YYYYMMDD）。レースの特集でない・日程が分からなければ空。"""
    slug = FEATURE_RACE.get(series or "")
    y = str(series or "")[-4:]
    r = (_K.get(slug) or {}).get(int(y)) if slug and y.isdigit() else None
    return (r or {}).get("date", "")


def _next_hub(after: str, auto: bool = False) -> tuple | None:
    """after より後に行われるレースのうち、特集まとめがある、いちばん近いもの：(記事名, レース名, 日付)。
    auto が False（G1などの特集まとめから案内するとき）は、G1以外の重賞の特集まとめ（自動）を選ばない。"""
    best = None
    for series, slug in FEATURE_RACE.items():
        if series in AUTO_HUBS and not auto:
            continue
        y = series[-4:]
        r = (_K.get(slug) or {}).get(int(y)) if y.isdigit() else None
        col = _hub_col(slug, y)
        if r and col and r["date"] > after and r["date"] >= TODAY and (best is None or r["date"] < best[2]):
            best = (col, _guide_name(slug) or r.get("name") or r.get("abbr") or "", r["date"])
    return best


def _hub_days(slug: str, d: str, g1: bool) -> dict:
    """発表の日どり：{出走馬・枠順・AI予想: (日付, 時間帯)}。日が言えないものは入れない（_waku_kind と同じ決まり）。
    言えるのは土日のレース（出走馬は木曜）と有馬記念。枠順は、JRAの案内にあるレースと土日のG1・J・G1だけ。
    AI予想は、木曜に枠順が出るレースは木曜（15:18・20:18・22:18の回）、ほかは金・土の10:38の回から。"""
    x = _dt(d)
    wk = x.weekday() in (5, 6)
    k = _waku_kind(slug, d, g1)
    thu = _thu(d)
    out = {}
    if k == "arima":
        out["出走馬"], out["枠順"] = (thu, "午後"), (thu, ARIMA_DRAW.get(d[:4], ("", "抽選"))[1])
    elif k == "thu":
        out["出走馬"] = out["枠順"] = (thu, "14時すぎ")
    elif wk:
        out["出走馬"] = (thu, "午後" if k == "fri9" else "夕方")
        if k:
            out["枠順"] = (_waku_day(d), "朝")
    if wk or k == "arima":
        first, tm = _pred_first(d, k)
        out["AI予想"] = (first.strftime("%Y%m%d"), tm + "から")
    return out


def _pred_first(d: str, kind: str) -> tuple[datetime, str]:
    """AI予想を最初に出す予定の (日, 時間帯)。木曜に枠順が出るレース（kind が thu・arima）は木曜の夕方（有馬記念は夜）、
    ほかは土曜のレースが金曜の昼、日曜・月曜（祝日）のレースが2日前の昼。予定の日を過ぎても予想がまだなら、今日の昼（レースの日より後にはしない）。"""
    x = _dt(d)
    if kind in ("thu", "arima"):
        first, tm = _dt(_thu(d)), ("夜" if kind == "arima" else "夕方")
    else:
        first, tm = x - timedelta(days=2 if x.weekday() in (6, 0) else 1), "昼"
    if TODAY and _dt(TODAY) > first:
        first, tm = min(_dt(TODAY), x), "昼"
    return first, tm


def _hub_facts(slug: str, year: str, meta: dict | None = None) -> dict | None:
    """特集まとめに出す、そのレースの日程：{date, name, venue, course, grade, cond, jra, res}。
    JRAの重賞の一覧（data/graded_hist）から。一覧に無いレース（地方の東京大賞典など）は、記事の頭書きの
    race_date・race_venue・race_course・race_grade（meta）を使う。どちらも無ければ None。
    冒頭の箱（hub_top）と「よくある質問」（hub_info）が同じ日程を出すように、ここだけで決める。"""
    if _B is None or not str(year).isdigit():
        return None
    row = (_K.get(slug) or {}).get(int(year))
    jra = bool(row)
    if not row and meta and re.fullmatch(r"\d{8}", str(meta.get("date") or "")) and str(meta["date"])[:4] == year:
        row = {"date": str(meta["date"]), "venue": meta.get("venue") or "", "course": meta.get("course") or "",
               "grade": meta.get("grade") or "", "cond": meta.get("cond") or ""}
    res = _result_of(slug, year)
    if not row and not res:
        return None
    d = (res or row)["date"]
    sch = _sched_of(slug, d)
    name = (res or {}).get("name") or sch.get("name") or _guide_name(slug) or (row or {}).get("name") or (row or {}).get("abbr") or ""
    venue = (res or {}).get("venue") or (row or {}).get("venue") or ""
    course = (res or {}).get("course") or ((row or {}).get("course") or "").replace(" ", "").replace(",", "").replace("メートル", "m")
    course = re.sub(r"^ダ(?!ー)", "ダート", re.sub(r"^障(?!害)", "障害", course))  # 一覧の略し方（ダ・障）をそのまま出さない
    return {"date": d, "name": name, "venue": venue, "course": course, "grade": (row or {}).get("grade") or sch.get("grade") or "",
            "cond": (row or {}).get("cond") or "", "jra": jra, "res": res}


def hub_info(slug: str, year: str, meta: dict | None = None, post_hint: str = "") -> dict | None:
    """特集まとめに入れる「よくある質問」（site/hubfaq.py）に渡す、そのレースの日程といまの段階。日程が分からなければ None。
    post_hint は記事に書いた発走の予定時刻（出馬表が出るまでは、これを「予定」として出す）。"""
    f = _hub_facts(slug, year, meta)
    if not f:
        return None
    d = f["date"]
    pred = next((p for dd, p, *_ in PREDS.get(slug) or [] if dd == d), None)
    w = WAKU.get(slug) if (WAKU.get(slug) or {}).get("date") == d else None
    post = (pred or {}).get("_race", {}).get("post_time") or (w or {}).get("post_time") or ""
    phase = "result" if f["res"] else "pred" if pred else (hub_phase(slug, year) or {}).get("phase")
    return {"slug": slug, "name": f["name"], "year": str(year), "date": d, "venue": f["venue"], "course": f["course"], "grade": f["grade"],
            "jra": f["jra"], "post": post or post_hint, "post_fixed": bool(post), "phase": phase,
            "pred_path": _B.race_path(d, pred) if pred else "", "publish": publish_when(d, slug) if f["jra"] else "",
            "today": TODAY, "graded_page": _has_graded(slug), "pre_eval": bool(_has_graded(slug) and pre_eval_live(slug, d))}


def hub_top(slug: str, year: str, anchors: dict | None = None, post_hint: str = "", meta: dict | None = None) -> str:
    """特集まとめ（〇〇<年>-guide）の題名のすぐ下に置く箱：開催日・コース・格、発表の順番のうち今どこか、
    その段階でいちばん見たいページへの大きな入口（AI予想・全頭診断・「AI vs あなた」、出走馬の表、結果）。
    検索から来た人の入口は特集まとめが多いのに、開催日や予想への入口が長い前文の下にあった（スマホで2画面め以降）ため。
    日程はJRAの重賞の一覧（data/graded_hist）から。一覧に無いレース（地方の東京大賞典など）は、記事の頭書きの
    race_date・race_venue・race_course・race_grade（meta）を使う。どちらも無ければ空を返す（記事に書いた前文のまま）。"""
    f = _hub_facts(slug, year, meta)
    if not f:
        return ""
    B, esc = _B, _B.esc
    anchors = anchors or {}
    d, name, venue, course, grade, cond = f["date"], f["name"], f["venue"], f["course"], f["grade"], f["cond"]
    jra, res = f["jra"], f["res"]  # jra：JRAの重賞（出走馬・枠順の表が自動で載る）
    pred = next((p for dd, p, *_ in PREDS.get(slug) or [] if dd == d), None)
    w = WAKU.get(slug) if (WAKU.get(slug) or {}).get("date") == d else None
    e = ENTRIES.get(slug) if (ENTRIES.get(slug) or {}).get("date") == d else None
    nom = NOMS.get(slug) if (NOMS.get(slug) or {}).get("date") == d else None
    post = (pred or {}).get("_race", {}).get("post_time") or (w or {}).get("post_time") or ""
    post_txt = f"{post}発走" if post else (f"{post_hint}発走予定" if post_hint else "")
    days = (_dt(d) - _dt(TODAY)).days
    left = "終了" if res else ("今日" if days == 0 else "明日" if days == 1 else f"あと{days}日" if days > 1 else "")
    skip = bool(pred) and (pred.get("confidence") == "見送り" or (pred.get("marks") or {}).get("◎") is None)
    path = B.race_path(d, pred) if pred else ""
    open_ = bool(pred) and (d > TODAY or B.before_post(d, pred))  # 予想を公開済みで発走前

    # --- 開催日・コース・格 ---
    gc = "・".join(x for x in (grade, cond) if x)
    facts = (f"<div><dt>開催日</dt><dd>{esc(day_jp(d))}"
             + (f"<small>{esc('・'.join(x for x in (post_txt, left) if x))}</small>" if post_txt or left else "") + "</dd></div>"
             + f"<div><dt>コース</dt><dd>{esc(venue)} {esc(course)}" + (f"<small>{esc(gc)}</small>" if gc else "") + "</dd></div>")

    # --- 発表の順番と、今どこか ---
    done = [bool(w or pred or res), bool((w and w["numbered"]) or pred or res), bool(pred or res), bool(res)]
    cur = done.index(False) if False in done else -1
    steps = ""
    prev = (_dt(d) - timedelta(days=1)).strftime("%Y%m%d")
    # 地方のレースは、ふだんの全レースと同じく前日の夜に予想を出す（出走馬・枠順の日どりは主催者しだいなので書かない）
    days_of = _hub_days(slug, d, grade in ("G1", "J・G1")) if jra else {"AI予想": (prev, "夜")}
    pub = publish_when(d, slug) if jra else f"{day_jp(prev)}の夜に公開予定"
    for i, label in enumerate(("出走馬", "枠順", "AI予想", "レース")):
        cls = "done" if done[i] else ("now" if i == cur else "")
        mark = "<i aria-hidden='true'>✓</i>" if done[i] else ""
        day, tm = (d, post) if label == "レース" else days_of.get(label, ("", "枠順のあと" if label == "AI予想" else ""))
        when = ("<span>済み</span>" if done[i] and i < 3
                else (f"<span>{esc(_md(day))}</span>" if day else "") + (f"<span>{esc(tm)}</span>" if tm else ""))
        steps += (f"<li{f' class={chr(39)}{cls}{chr(39)}' if cls else ''}{' aria-current=' + chr(39) + 'step' + chr(39) if i == cur else ''}>"
                  f"<b>{mark}{esc(label)}</b>{when}</li>")

    # --- いまの段階をひとことで ---
    run_when = f"{day_jp(days_of['出走馬'][0])}の{days_of['出走馬'][1]}" if "出走馬" in days_of else ""
    hl = _hon_line(res) if res else ""
    if res:
        t = res["rows"][0]
        now = (f"レースは終わりました。勝ったのは{t['name']}" + (f"（{t['pop']}番人気）" if t.get("pop") else "") + "。"
               + (f"このサイトの{hl}でした。" if hl else ""))
    elif pred and not open_:
        now = "発走しました。結果が確定すると、このページに着順と払戻が載ります。"
    elif pred and skip:
        now = "AI予想は見送り（買い目なし）にしました。全頭の評価点は公開しています。"
    elif pred:
        hon = pred["marks"]["◎"]
        h = next((x for x in pred["_race"].get("horses") or [] if x.get("number") == hon), {})
        now = (f"AI予想を公開しています。◎は" + (f"{h['frame']}枠" if h.get("frame") else "") + f"{hon}番{B.horse_name(pred, hon)}"
               + (f"（自信度{pred['confidence']}）" if pred.get("confidence") else "") + "。当日のオッズで見直すことがあります。")
    elif w and w["numbered"]:
        now = f"枠順が決まりました（{len(w['horses'])}頭）。AI予想は{pub}です。"
    elif w:
        now = f"出走馬{len(w['horses'])}頭が決まりました。馬番と枠番は{_waku_by(slug, d)}決まります。"
    elif e:
        now = (f"JRAが出走予定馬{len(e['horses'])}頭を発表しました。" + (f"出走馬は{run_when}に確定します。" if run_when else "出走馬の確定はこれからです。"))
    elif nom:
        now = (f"JRAが特別登録馬{len(nom['horses'])}頭を発表しました{'' if nom.get('fetched_from') else '（外国馬は入っていません）'}。"
               + (f"出走馬は{run_when}に確定します。" if run_when else "出走馬の確定はこれからです。"))
    elif jra:
        now = ("出走馬の発表はこれからです。" + (f"{run_when}に確定し、" if run_when else "JRAが発表すると、") + "このページに一覧が載ります。")
    else:
        now = f"出走馬の発表はこれからです。主催者が発表したあと、AI予想を{pub.replace('に公開予定', '')}に公開します。"

    # --- 入口 ---
    W = "hubtop"
    btns = ""
    auto = AUTO_COL.get((pred or {}).get("race_id", ""), "")
    trend = anchors.get("trend")
    if res:
        if pred and not skip:
            btns += _a(path, "AI予想の答え合わせを見る", (hl + "。" if hl else "") + "全頭の評価点と着順", W, "race", main=True)
        btns += _a("#result", "結果と払戻", "上位5頭・単勝から3連単まで", W, "result", main=not btns)
        nx = _next_hub(d, auto=f"{slug}{year}" in AUTO_HUBS)
        if nx:
            btns += _a(f"/column/{nx[0]}/", f"次は{nx[1]}（{_md(nx[2])}）", "日程・出走馬・過去10年の傾向の特集まとめ", W, "nexthub")
        if _vs_ok():
            btns += _a("/vs/", "AI vs あなた 月間ランキング", "今月の順位と、AIの◎との対戦成績", W, "vsrank")
    elif pred:
        hon = (pred.get("marks") or {}).get("◎")
        sub = "全頭の評価点と印" if skip else f"◎{hon} {B.horse_name(pred, hon)}・全頭の評価点と買い目"
        btns += _a(path, f"{name}のAI予想を見る", sub, W, "race", main=True)
        if auto:
            btns += _a(f"/column/{auto}/", "全頭診断を読む", "1頭ずつの短評・展開の読み・外れる形", W, "shindan")
        if _vs_ok() and open_ and not skip:
            btns += _a(path + "#vs", "このレースでAIと単勝勝負", "あなたの◎を1頭選ぶだけ・無料。月間ランキングに載る", W, "vs")
        btns += _sim_btn(d, pred, name, W)
        if w:
            btns += _a("#entries", "枠順とAIの印の表", "このページの下にあります", W, "entries")
    else:
        live = ((f"枠順（{len(w['horses'])}頭）" if w["numbered"] else f"出走馬（{len(w['horses'])}頭）") if w
                else f"出走予定馬（{len(e['horses'])}頭）" if e else f"特別登録馬（{len(nom['horses'])}頭）" if nom else "")
        tr_btn = lambda main: _a(trend, anchors.get("trend_head") or "過去10年の傾向", anchors.get("trend_sub") or "人気・枠・年齢・前走のデータ", W, "trend", main=main)
        if live:
            btns += _a("#entries", f"{live}の一覧を見る", "JRAの発表。このページの下にあります", W, "entries", main=True)
        elif trend:
            btns += tr_btn(True)
        pe = pre_eval_live(slug, d) if _has_graded(slug) else None
        if pe:  # 枠順が出る前のAIの事前評価（重賞ページにある）
            btns += _a(f"/graded/{slug}/#pre-eval", "AIの事前評価を見る",
                       f"暫定の上位は{'、'.join(pe['top'])}。{pe['kind']}{pe['n']}頭を採点（枠順が出る前）", W, "preeval")
        vt = (meta or {}).get("vote") or {}
        if vt.get("href") and len(vt.get("top") or []) >= 3:  # ファン投票の最新の順位（有馬記念。記事の頭書き vote: で指した記事から）
            fin = "最終" in (vt.get("label") or "")  # 投票が締め切られたあとは「最新の順位」と書かない（今から投票できるように読めた。2026-12-21）
            btns += _a(vt["href"], "ファン投票の最終結果" if fin else "ファン投票の最新の順位",
                       ((vt.get("label") or "").replace("最終結果", "").strip("（）") + "：" if fin and vt.get("label") else f"{vt.get('label') or ''}：")
                       + "、".join(f"{i}位{x}" for i, x in enumerate(vt["top"][:3], 1)), W, "vote")
        btns += f"<div class='nbtn wait'><b>AI予想は{esc(pub)}</b><small>枠順が決まってから公開します。公開後はここから見られます</small></div>"
        if live and trend:
            btns += tr_btn(False)
        # カレンダー登録・X・「今週末の競馬まとめ」「今日のAI予想」は、前文のあとに出す（hub_after）。
        # 箱に入れていたら、前文がスマホの2画面めの後半（約1340px）まで下がっていた（2026-12-03）
    return (f"<section class='hubtop' aria-label='{esc(name)}{year}の日程といまの段階'><dl class='hubfacts'>{facts}</dl>"
            + ("" if res else f"<ol class='hubsteps'>{steps}</ol>")  # 終わったレースは順番の表示を出さない（全部「済み」になるだけ）
            + f"<p class='hubnow'>{esc(now)}</p><div class='nbtns'>{btns}</div></section>")


def hub_after(slug: str, year: str, meta: dict | None = None) -> str:
    """特集まとめの前文のあとに置く案内：予想の公開を待つ人のためのカレンダー登録・Xと、いま見られるページ（今週末のまとめ・今日の予想）。
    出すのは予想の公開前だけ（公開したあとは、冒頭の箱が予想への入口になる）。特集まとめは検索の入口で、ここで帰る人が多いため。"""
    f = _hub_facts(slug, year, meta)
    if not f or f["res"] or any(dd == f["date"] for dd, *_ in PREDS.get(slug) or []):
        return ""
    W = "hubafter"
    return (f"<div class='hubafter'>{remind(slug, f['date'], f['name'], W)}"
            f"<div class='nbtns'>{_weekend_btn(W)}{_today_btn(W)}</div></div>")


# ---------- 日付の言い方 ----------
def _dt(d: str) -> datetime:
    return datetime.strptime(d, "%Y%m%d")


def day_jp(d: str) -> str:
    x = _dt(d)
    return f"{x.month}月{x.day}日（{WD[x.weekday()]}）"


def publish_when(d: str, slug: str = "") -> str:
    """予想の公開予定。重賞は枠順が出ていれば先に出し、遅くとも前日夜（20:41の回）に出す。
    木曜に枠順が出るレース（slug を渡したときだけ分かる。_waku_kind の thu・arima）は木曜の夕方（有馬記念は夜）から、
    ほかは金・土の10:38の回（明日と明後日の分）から。だから土曜のレースは金曜、日曜・月曜（祝日）のレースは2日前の昼から前日の夜までに出る。"""
    prev = _dt(d) - timedelta(days=1)
    first, tm = _pred_first(d, _waku_kind(slug, d) if slug else "")
    if first.date() > prev.date():  # レースの日になっても予想がまだ（_pred_first が今日の昼にした）：冒頭の箱と同じく今日の昼
        return f"{day_jp(first.strftime('%Y%m%d'))}の{tm}に公開予定"
    if first.date() == prev.date():
        return f"{day_jp(prev.strftime('%Y%m%d'))}の昼〜夜に公開予定"
    return f"{day_jp(first.strftime('%Y%m%d'))}の{tm}〜{day_jp(prev.strftime('%Y%m%d'))}の夜に公開予定"


def coming(days: int = 14) -> list[dict]:
    """この先 days 日の重賞のうち、AI予想がまだのもの（日付順）：[{date, name, grade, venue, when, href}]。
    重賞の一覧（/graded/）の「これからの重賞」に、予想を出したレースと並べる（2026-12-24〜。それまでは予想を出すまで載らず、
    有馬記念の週でも有馬記念が無かった）。中央はJRAの重賞の日程、地方は特集まとめのあるレース（頭書きの race_date）だけ。"""
    end = (_dt(TODAY) + timedelta(days=days)).strftime("%Y%m%d")
    has = {(s, d) for s, v in PREDS.items() for d, *_ in v}
    rows = [{**r, "jra": True} for r in SCHED]
    known = {(r["slug"], r["date"]) for r in rows}
    for slug, cols in FEAT.items():
        for c in cols:
            d = str(c.get("race_date") or "")
            if re.fullmatch(r"\d{8}", d) and (slug, d) not in known and str(c.get("race_venue") or "") not in JRA:
                known.add((slug, d))
                rows.append({"date": d, "slug": slug, "name": _guide_name(slug) or c.get("title", ""), "grade": c.get("race_grade") or "",
                             "venue": c.get("race_venue") or "", "jra": False})
    out = []
    for r in sorted(rows, key=lambda r: (r["date"], r["slug"])):
        d, slug = r["date"], r["slug"]
        if not TODAY <= d <= end or (slug, d) in has:
            continue
        hub = _hub_col(slug, d[:4])
        when = publish_when(d, slug) if r["jra"] else f"{day_jp((_dt(d) - timedelta(days=1)).strftime('%Y%m%d'))}の夜に公開予定"
        out.append({"date": d, "name": r["name"], "grade": r["grade"], "venue": r["venue"], "when": when,
                    "href": f"/graded/{slug}/" if _has_graded(slug) else f"/column/{hub}/" if hub
                    else f"/column/{GDATA[slug][0]['slug']}/" if GDATA.get(slug) else "/weekend/"})
    return out


# ---------- どのレースへ案内するか ----------
SCHED_SOON, SCHED_FAR = 14, 120  # 「次のレース」を案内する範囲（日）。日程には来年の分も入るので、遠いレースは案内しない


def target(slug: str) -> tuple | None:
    """('pred', 日付, 予想, 名前) 予想を公開済みで発走前／('done', …) 発走後3日以内／('sched', 日付, 日程, 名前) 予想はまだ／None。
    終わったばかりのレース（3日以内）があるときは、次のレースが2週間以内でなければ結果を案内する（1年先の同じレースを案内しないように）。"""
    B = _B
    preds = PREDS.get(slug) or []
    for d, p, name, _g in preds:
        if d >= TODAY and B.before_post(d, p) or d > TODAY:
            return ("pred", d, p, name)
    lo = (_dt(TODAY) - timedelta(days=3)).strftime("%Y%m%d")
    done = next((("done", d, p, name) for d, p, name, _g in reversed(preds) if d >= lo), None)
    soon, far = ((_dt(TODAY) + timedelta(days=n)).strftime("%Y%m%d") for n in (SCHED_SOON, SCHED_FAR))
    for r in sorted(SCHED_BY_SLUG.get(slug) or [], key=lambda r: r["date"]):
        if r["date"] >= TODAY and not any(d == r["date"] for d, *_ in preds):
            if r["date"] <= (soon if done else far):
                return ("sched", r["date"], r, r["name"])
            break
    return done


def _a(href: str, head: str, sub: str, where: str, to: str, main: bool = False) -> str:
    esc = _B.esc
    return (f"<a class='nbtn{' main' if main else ''}' href='{esc(href)}' data-ns='{esc(where)}' data-ns-to='{esc(to)}'>"
            f"<b>{esc(head)}</b><small>{esc(sub)}</small></a>")


def _has_graded(slug: str) -> bool:
    """重賞ページ（/graded/<slug>/）が作られるか：予想があるか、レースガイドがあるとき（extra.build_pages と同じ条件）。"""
    return bool(PREDS.get(slug)) or (_B.ROOT / "data" / "race_guides" / f"{slug}.json").exists()


def _vs_ok() -> bool:
    return bool(_B.LEAGUE_URL)


def _race_btns(d: str, p: dict, name: str, where: str) -> str:
    B = _B
    path = B.race_path(d, p)
    hon = (p.get("marks") or {}).get("◎")
    sub = f"◎{hon} {B.horse_name(p, hon)}・全頭の評価点と買い目" if hon is not None and p.get("confidence") != "見送り" else "全頭の評価点と印"
    out = _a(path, f"{day_jp(d)} {name}のAI予想", sub, where, "race", main=True)
    if _vs_ok() and p.get("confidence") != "見送り" and (d > TODAY or B.before_post(d, p)):
        out += _a(path + "#vs", "このレースでAIと単勝勝負", "あなたの◎を1頭選ぶだけ・無料。月間ランキングに載る", where, "vs")
    return out + _sim_btn(d, p, name, where)


SIM_SUB = "AIの勝率と脚質をもとに全頭が走る演出。走らせるたびに結果が変わる"


def _sim_btn(d: str, p: dict, name: str, where: str) -> str:
    """予想ページの中のレースシミュレーション（演出）への入口。全レースにあるのに、特集・重賞・全頭診断のどこからも案内が無かった（2026-12-24）。"""
    import racesim  # noqa: PLC0415
    B = _B
    if d < TODAY or not racesim.sim_data(p, getattr(B, "frame_of", None)):
        return ""
    return _a(B.race_path(d, p) + "#rsim", f"{name}のシミュレーションを見る", SIM_SUB, where, "sim")


def sim_line(race_id: str) -> str:
    """全頭診断（自動の記事）の前文のあとに置く、シミュレーションへの1行。発走前の重賞だけ。"""
    if _B is None:
        return ""
    for rows in PREDS.values():
        for d, p, name, _g in rows:
            if p.get("race_id") == race_id and _sim_btn(d, p, name, "shindan"):
                return (f"<p class='notice nmini'><a href='{_B.race_path(d, p)}#rsim' data-ns='shindan' data-ns-to='sim'>"
                        f"{_B.esc(name)}のレースシミュレーションを見る</a>　{SIM_SUB}</p>")
    return ""


def _today_btn(where: str, main: bool = False) -> str:
    return _a("/", "今日のAI予想", "中央・地方の全レースの印と買い目を公開中", where, "today", main)


def remind(slug: str, d: str, name: str, where: str) -> str:
    """予想の公開前に来た人が、公開のころに戻ってこられるようにする1行：カレンダー登録（Google・.ics）とXのフォロー。
    予定はレース当日の終日。.ics には前日の朝9時の通知を付ける（iPhoneのカレンダーなどで鳴る）。"""
    if _B is None:
        return ""
    from urllib.parse import quote  # noqa: PLC0415
    B, esc = _B, _B.esc
    year = d[:4]
    url = f"{B.BASE_URL}/column/{_hub_col(slug, year)}/" if _hub_col(slug, year) else f"{B.BASE_URL}/weekend/"
    end = (_dt(d) + timedelta(days=1)).strftime("%Y%m%d")
    title = f"{name}{year}｜AI予想を見る（{B.SITE_NAME}）"
    note = f"AI予想は{publish_when(d, slug)}（枠順の確定後）。全頭の評価と買い目： {url}"
    ics_path = f"/cal/{slug}-{year}.ics"
    def fold(x):  # .ics の決まり：, ; \ と改行を逃がす
        return x.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")
    B.write(ics_path, "\r\n".join([
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ai-keiba-log.com//zentou-log//JA", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
        "BEGIN:VEVENT", f"UID:{slug}-{year}@ai-keiba-log.com", f"DTSTAMP:{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        f"DTSTART;VALUE=DATE:{d}", f"DTEND;VALUE=DATE:{end}", f"SUMMARY:{fold(title)}", f"DESCRIPTION:{fold(note)}", f"URL:{url}",
        "TRANSP:TRANSPARENT", "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{fold(name + 'のAI予想を公開中')}", "TRIGGER:-PT15H", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR", ""]))
    gcal = ("https://calendar.google.com/calendar/render?action=TEMPLATE"
            f"&text={quote(title)}&dates={d}/{end}&details={quote(note)}")
    return ("<p class='hubremind'><span>公開を忘れないように</span>"
            f"<a href='{esc(gcal)}' target='_blank' rel='noopener nofollow' data-ns='{esc(where)}' data-ns-to='gcal'>Googleカレンダーに登録</a>"
            f"<a href='{ics_path}' data-ns='{esc(where)}' data-ns-to='ics'>iPhone・Outlookのカレンダーに登録</a>"
            f"<a href='{B.X_URL}' target='_blank' rel='noopener' data-ns='{esc(where)}' data-ns-to='xfollow'>Xで公開の知らせを受け取る</a></p>")


def today_mini(where: str) -> str:
    """レースにひもづかないコラムの冒頭に置く1行。検索から来た人が、今日の予想へ1回で進めるように。"""
    return (f"<p class='notice nmini'><b>今日のAI予想を公開中</b>（中央・地方の全レース）："
            f"<a href='/' data-ns='{_B.esc(where)}-top' data-ns-to='today'>印と買い目を見る</a></p>")


def mid_line(where: str, slug: str | None = None, kekka_year: str = "", kekka_name: str = "") -> str:
    """記事の途中（データを読み終えたあたり）に置く1行。下の「次に見る」まで読まずに帰る人が多いため。
    「過去の結果」の記事（kekka_year を渡す）は、今日のAI予想・今週末のまとめではなく、同じレースへ（2026-12-11）。"""
    if _B is None:
        return ""
    B, esc = _B, _B.esc
    w = esc(where) + "-mid"
    if kekka_year and slug and (ks := kekka_links(slug, kekka_year, kekka_name)):
        t = target(slug)
        pred = bool(t) and t[0] == "pred"
        lead = ("このレースのAI予想を公開中" if pred else "このレースをAIはどう予想した？" if ks[0][3] == "race" else "このレースのAI予想と特集")
        links = [f"<a href='{B.race_path(t[1], t[2])}' data-ns='{w}' data-ns-to='race'>{esc(t[3])}のAI予想（公開中）</a>"] if pred else []
        short = {"race": lambda hd, sb: sb.split("・")[0] + "｜答え合わせ", "graded": lambda hd, sb: "傾向と過去のAI予想"}
        links += [f"<a href='{h}' data-ns='{w}' data-ns-to='{to}'>{esc(short.get(to, lambda hd, sb: hd.replace('の特集まとめ', 'の特集'))(hd, sb))}</a>"
                  for h, hd, sb, to in ks[:3]]
        return f"<p class='notice nmini nmid'><b>{esc(lead)}</b>　" + "　".join(links) + "</p>"
    race = ""
    if slug and (t := target(slug)) and t[0] == "pred":
        race = f"<a href='{B.race_path(t[1], t[2])}' data-ns='{w}' data-ns-to='race'>{esc(t[3])}のAI予想（公開中）</a>　"
    return (f"<p class='notice nmini nmid'><b>このデータをAIはどう使う？</b>　{race}"
            f"<a href='/' data-ns='{w}' data-ns-to='today'>今日のAI予想</a>　"
            f"<a href='/weekend/' data-ns='{w}' data-ns-to='weekend'>今週末の重賞まとめ</a></p>")


def hub_of(slug: str | None) -> str | None:
    """その重賞の、これから行われる年の特集まとめのパス（無ければ None）。過去の結果などのデータ記事・重賞ページ・馬のページから、
    「今週末の競馬まとめ」より先に、そのレースの特集へつなぐ（2026-12-24）。"""
    t = target(slug) if slug else None
    if not t or t[0] != "sched":
        return None
    for c in FEAT.get(slug) or []:
        if c["slug"].endswith(f"{t[1][:4]}-guide") and not c.get("draft"):
            return f"/column/{c['slug']}/"
    return None


def _weekend_btn(where: str, main: bool = False) -> str:
    return _a("/weekend/", "今週末の競馬まとめ", "重賞のAI予想・特集・先週の結果を毎週入れ替え。ブックマークに", where, "weekend", main)


def _buy_guide_btn(slug: str, where: str) -> str:
    """G1 の特集まとめから、馬券の買い方のガイドへ（特集を読む人の多くは、そのあと馬券を買う。2026-11-26〜）。地方の競馬場なら地方の買い方。"""
    venue = next((r.get("venue") for r in SCHED_BY_SLUG.get(slug) or [] if r.get("venue")), "") or \
        (_B.load_json(_B.ROOT / "data" / "race_guides" / f"{slug}.json") or {}).get("venue") or ""
    local = bool(venue) and venue not in JRA
    col = "guide-chiho-baken-kaikata" if local else "guide-jra-baken-kaikata"
    if not (_B.ROOT / "columns" / f"{col}.md").exists():
        return ""
    return _a(f"/column/{col}/", f"馬券の買い方（{'地方競馬' if local else '中央競馬'}）",
              "ネット投票の種類と始め方・20歳から" if local else "ネット投票・競馬場・ウインズでの買い方・20歳から", where, "howtobuy")


def next_card(where: str, slug: str | None = None, race: tuple | None = None, here_graded: bool = False,
              kekka_year: str = "", kekka_name: str = "", hub: str | None = None) -> str:
    """ページの下（馬のページは上）に置く「次に見る」。race=(日付, 予想) を渡せばそのレースへ、slug なら重賞の今年のレースへ。
    「過去の結果」の記事（kekka_year を渡す）は、レースが遠くても同じレースの答え合わせ・特集・重賞ページへ（2026-12-11）。"""
    if _B is None:
        return ""
    B, esc = _B, _B.esc
    btns, note = "", ""
    if race:
        d, p = race
        name = B.race_label(p)
        if d >= TODAY:
            btns = _race_btns(d, p, name, where)
        else:
            btns = _a(B.race_path(d, p), f"{day_jp(d)} {name}の結果とAIの予想", "AIの◎は何着だったか・回顧", where, "race", main=True)
        btns += _weekend_btn(where)
    elif slug and kekka_year and (ks := kekka_links(slug, kekka_year, kekka_name)):
        t = target(slug)
        if t and t[0] == "pred":
            btns = _race_btns(t[1], t[2], t[3], where)
        elif t and t[0] == "sched":
            note = f"<p class='meta'>{esc(day_jp(t[1]))}の{esc(t[3])}のAI予想は、{esc(publish_when(t[1], slug))}（枠順の確定後）。</p>"
        first = not btns
        btns += "".join(_a(h, hd, sb, where, to, main=first and i == 0) for i, (h, hd, sb, to) in enumerate(ks))
    elif slug and (t := target(slug)):
        kind, d, obj, name = t
        if kind == "pred":
            btns = _race_btns(d, obj, name, where) + _weekend_btn(where)
        elif kind == "done":
            btns = (_a(B.race_path(d, obj), f"{day_jp(d)} {name}の結果とAIの予想", "AIの◎は何着だったか・回顧", where, "race", main=True)
                    + _weekend_btn(where))
        else:
            note = f"<p class='meta'>{esc(day_jp(d))}の{esc(name)}のAI予想は、{esc(publish_when(d, slug))}（枠順の確定後）。公開したら下のまとめページにも載ります。</p>"
            btns = ""
            if hub:  # 特集の中の記事：まず特集まとめへ（予想の公開後は、まとめの冒頭の箱が予想への入口になる。2026-12-21）
                btns = _a(hub, f"{name}の特集まとめ", "日程・出走馬・過去10年の傾向。予想を公開したらここから見られる", where, "hub", True)
            if slug in ENTRIES and ENTRIES[slug]["date"] == d:
                btns += _a(f"/graded/{slug}/#entries", f"{name}の出走予定馬{len(ENTRIES[slug]['horses'])}頭", "JRA発表の登録馬。直近の出走・今年の重賞成績つき", where, "entries", not btns)
            btns += _weekend_btn(where, main=not btns)
            if not here_graded and _has_graded(slug):
                btns += _a(f"/graded/{slug}/", f"{name}の傾向と過去のAI予想", "予想を公開したらこのページにも追加", where, "graded")
    if not btns:
        btns = _a("/", "今日のAI予想", "中央・地方の全レースの印と買い目", where, "today", main=True) + _weekend_btn(where)
    if where == "feature" and slug:
        btns += _buy_guide_btn(slug, where)
    if _vs_ok() and "data-ns-to='vs'" not in btns:
        btns += _a("/vs/guide/", "AI vs あなた 月間ランキング", "AIと同じレースで◎を選んで勝負。参加は名前を決めるだけ", where, "vsguide")
    return f"<section class='card nstep'><h2>次に見る</h2>{note}<div class='nbtns'>{btns}</div></section>"


def next_mini(where: str, slug: str, hub: str | None = None) -> str:
    """特集・データ記事の冒頭に置く1行（本文の前に大きな箱を置くと読みにくいので、箱は記事の下に置く）。
    hub は特集まとめのパス（特集の中の記事だけ）。予想の公開前は、今週末のまとめの代わりに特集まとめへ案内する（2026-12-21）。"""
    if _B is None or not (t := target(slug)):
        return ""
    B, esc = _B, _B.esc
    kind, d, obj, name = t
    if kind == "pred":
        return (f"<p class='notice nmini'><b>{esc(name)}のAI予想を公開中</b>（{esc(day_jp(d))}）："
                f"<a href='{B.race_path(d, obj)}' data-ns='{esc(where)}-top' data-ns-to='race'>全頭の評価と買い目を見る</a></p>")
    if kind == "done":
        return (f"<p class='notice nmini'>{esc(day_jp(d))}の{esc(name)}は確定：<a href='{B.race_path(d, obj)}' data-ns='{esc(where)}-top' data-ns-to='race'>"
                f"結果とAIの予想を見る</a></p>")
    if slug in ENTRIES and ENTRIES[slug]["date"] == d:
        e = ENTRIES[slug]
        return (f"<p class='notice nmini'><b>{esc(name)}の出走予定馬{len(e['horses'])}頭</b>（JRA発表）："
                f"<a href='/graded/{slug}/#entries' data-ns='{esc(where)}-top' data-ns-to='entries'>直近の出走・今年の成績つきの一覧を見る</a>"
                f"　AI予想は{esc(publish_when(d, slug))}</p>")
    if hub:
        return (f"<p class='notice nmini'>{esc(name)}（{esc(day_jp(d))}）のAI予想は{esc(publish_when(d, slug))}。"
                f"<a href='{esc(hub)}' data-ns='{esc(where)}-top' data-ns-to='hub'>{esc(name)}の特集まとめ（日程・出走馬・傾向・予想の入口）</a></p>")
    return (f"<p class='notice nmini'>{esc(name)}（{esc(day_jp(d))}）のAI予想は{esc(publish_when(d, slug))}。"
            f"<a href='/weekend/' data-ns='{esc(where)}-top' data-ns-to='weekend'>今週末の競馬まとめ（毎週更新）</a></p>")


# ---------- /weekend/ ----------
def _window(today: str) -> tuple[str, str]:
    t = _dt(today)
    sun = t + timedelta(days=6 - t.weekday())
    end = sun
    mon = (sun + timedelta(days=1)).strftime("%Y%m%d")
    if any(r["date"] == mon for r in SCHED):  # 月曜が祝日で重賞がある週
        end = sun + timedelta(days=1)
    return today, end.strftime("%Y%m%d")


def _feat_links(slug: str, n: int = 2) -> list[tuple[str, str]]:
    """特集の入口（order 1）と2本目。入口は「特集まとめ」、ほかは題名の「｜」より前。"""
    out = []
    for c in (FEAT.get(slug) or [])[:n]:
        t = "特集まとめ" if str(c.get("order")) == "1" else c.get("title", "").split("｜")[0].split("【")[0].strip()
        out.append((f"/column/{c['slug']}/", t))
    return out


def _race_card(r: dict) -> str:
    """今週末の1レース。r：{date, name, grade, venue, course, slug, pred(=(d,p)) or None}"""
    B, esc = _B, _B.esc
    d, slug = r["date"], r["slug"]
    pred = r.get("pred")
    head = (f"<h3><span class='wk-g g{esc(r['grade'].replace('・', ''))}'>{esc(r['grade'])}</span>{esc(r['name'])}</h3>"
            f"<p class='meta'>{esc(day_jp(d))} {esc(r['venue'])} {esc(r.get('course', ''))}</p>")
    if pred:
        p = pred
        path = B.race_path(d, p)
        hon = (p.get("marks") or {}).get("◎")
        sc = B.scored(p)
        if sc and sc.get("stake"):
            res = "的中" if _is_hit(sc) else "不的中"
            fin = sc.get("honmei_finish") or "-"
            status = (f"<p class='wk-st done'>確定：AIの◎{esc(hon)} {B.link_horse(B.horse_name(p, hon))}は{esc(fin)}着（{res}・このレースの回収率{B.roi_txt(sc['stake'], sc['return'])}）"
                      f"　<a href='{path}' data-ns='weekend' data-ns-to='race'>結果と回顧</a></p>")
        elif p.get("confidence") == "見送り":
            status = f"<p class='wk-st'>AIは見送り（自信度が低い）。<a href='{path}' data-ns='weekend' data-ns-to='race'>全頭の評価を見る</a></p>"
        else:
            status = (f"<p class='wk-st on'>AI予想を公開中：◎{esc(hon)} {B.link_horse(B.horse_name(p, hon))}（自信度{esc(p.get('confidence') or '-')}）</p>"
                      f"<div class='nbtns'>{_a(path, '全頭の評価と買い目', '評価点・印・想定勝率', 'weekend', 'race', True)}"
                      + (_a(path + '#vs', 'AIと単勝勝負', '◎を1頭選ぶだけ', 'weekend', 'vs') if _vs_ok() and B.before_post(d, p) else "") + "</div>")
    else:
        status = f"<p class='wk-st'>AI予想は{esc(publish_when(d, slug))}（枠順の確定後）</p>"
    links = []
    if slug in ENTRIES and ENTRIES[slug]["date"] == d:
        links.append(f"<a href='/graded/{slug}/#entries'><b>出走予定馬{len(ENTRIES[slug]['horses'])}頭</b></a>")
    for href, t in _feat_links(slug):
        links.append(f"<a href='{href}'>{esc(t)}</a>")
    if slug in GDATA:
        links.append(f"<a href='/column/{GDATA[slug][0]['slug']}/'>過去20年の結果</a>")
    if _has_graded(slug):
        links.append(f"<a href='/graded/{slug}/'>レースの傾向・過去のAI予想</a>")
    return (f"<li class='wk-r'>{head}{status}" + (f"<p class='wk-l'>{'　'.join(links)}</p>" if links else "") + "</li>")


def build_page(by_date: dict) -> dict[str, str]:
    B = _B
    if B is None:
        return {}
    esc = B.esc
    start, end = _window(TODAY)
    races = []
    seen = set()
    for r in SCHED:
        if start <= r["date"] <= end:
            pred = next((p for d, p, *_ in PREDS.get(r["slug"]) or [] if d == r["date"]), None)
            races.append({**r, "pred": pred})
            seen.add((r["slug"], r["date"]))
    # 地方の重賞は日程の元データが無いので、予想を出したものだけ並べる
    nar = []
    for slug, items in PREDS.items():
        for d, p, name, g in items:
            if start <= d <= end and (slug, d) not in seen and B.venue_of(p) not in JRA:
                r_ = p["_race"]
                course = f"{r_.get('surface') or ''}{r_.get('distance') or ''}m" if r_.get("distance") else ""
                nar.append({"date": d, "name": name, "grade": g, "venue": B.VENUE_NAME.get(B.venue_of(p), B.venue_of(p)), "course": course,
                            "slug": slug, "pred": p})
    races.sort(key=lambda r: (r["date"], {"G1": 0, "J・G1": 1, "G2": 2, "J・G2": 3}.get(r["grade"], 4)))
    nar.sort(key=lambda r: (r["date"], r["name"]))
    g1 = [r for r in races if r["grade"] == "G1"]
    # 先週末（今週の窓の前7日）の重賞の結果
    lo = (_dt(start) - timedelta(days=8)).strftime("%Y%m%d")
    last = []
    for slug, items in PREDS.items():
        for d, p, name, g in items:
            if lo <= d < start and B.scored(p) and B.scored(p).get("stake"):
                last.append((d, p, name, g, slug))
    last.sort(key=lambda x: (x[0], x[1]["_race"].get("post_time") or ""))
    # 来週以降のG1（3つまで）
    later = [r for r in SCHED if r["date"] > end and r["grade"] == "G1"][:3]

    span = f"{day_jp(start)}〜{day_jp(end)}" if start != end else day_jp(start)
    lead = (f"{span}の中央競馬の重賞は{len(races)}レース"
            + (f"。G1は{'、'.join(r['name'] + '（' + day_jp(r['date']) + '）' for r in g1)}" if g1 else "")
            + (f"。地方の重賞のAI予想も{len(nar)}レース公開している" if nar else "")
            + "。このページは、その週の重賞とAI予想の公開状況、特集記事、先週の結果を毎回自動で入れ替えている。")
    body = ("<p class='crumb'><a href='/'>トップ</a> › 今週末の競馬まとめ</p>"
            f"<h1>今週末の競馬まとめ<small>{esc(span)}・毎週更新</small></h1>{B.banner('graded', slim=True)}"
            f"<p class='answer'>{esc(lead)}</p>")
    # ブックマークの案内は、重賞の一覧のあとへ（スマホで挿絵と案内に画面2枚分とられ、重賞が見えなかった。2026-12-18〜）
    bm = ("<section class='card bm'><h2>毎週、ここを見れば足ります</h2>"
            "<p>重賞のAI予想は、枠順が決まったあと<b>レースの前日（日曜・祝日のレースは2日前）の昼から夜</b>に公開します。このページをブックマーク（またはホーム画面に追加）しておくと、週末前に同じ場所で確認できます。</p>"
            "<details><summary>ブックマーク・ホーム画面への追加のしかた</summary><ul>"
            "<li>iPhone（Safari）：画面下の共有ボタン（□に↑）→「ブックマークを追加」または「ホーム画面に追加」</li>"
            "<li>Android（Chrome）：右上の︙ →「☆」または「ホーム画面に追加」</li>"
            "<li>パソコン：Ctrl＋D（Macは⌘＋D）</li></ul></details>"
            f"<p class='meta'>重賞の予想を公開したときは<a href='{B.X_URL}' target='_blank' rel='noopener me'>X（@zentou_log）</a>でもお知らせしています。</p></section>")
    if races:
        body += f"<section class='card'><h2>今週末の重賞（中央）</h2><ul class='wk'>{''.join(_race_card(r) for r in races)}</ul></section>"
    else:
        body += "<section class='card'><h2>今週末の重賞（中央）</h2><p>この期間に中央の重賞はありません。</p></section>"
    body += B.win5_notice("weekend", soon_only=False)  # 次のWIN5の対象5レースのAI予想へ
    if nar:
        body += f"<section class='card'><h2>今週の地方の重賞（AI予想を公開済み）</h2><ul class='wk'>{''.join(_race_card(r) for r in nar)}</ul></section>"
    body += bm
    if _vs_ok():
        body += ("<section class='card'><h2>AI vs あなた（月間ランキング）</h2>"
                 "<p>各レースページで、あなたの◎を1頭選ぶだけでAIと勝負できます。順位はその月に選んだ◎の単勝の回収率。参加は名前を決めるだけで無料です。</p>"
                 f"<div class='nbtns'>{_a('/vs/', '今月のランキングを見る', 'リアルタイムで更新', 'weekend', 'vsrank', True)}"
                 f"{_a('/vs/guide/', '遊び方', '3分で分かる参加のしかた', 'weekend', 'vsguide')}</div></section>")
    if later:
        lis = ""
        for r in later:
            fl = _feat_links(r["slug"])
            lis += (f"<li><b>{esc(r['name'])}</b>（{esc(day_jp(r['date']))}・{esc(r['venue'])}{esc(r['course'])}）"
                    + ("：" + "・".join(f"<a href='{h}'>{esc(t)}</a>" for h, t in fl) if fl else
                       (f"：<a href='/graded/{r['slug']}/'>レースの傾向</a>" if _has_graded(r["slug"]) else ""))
                    + "</li>")
        body += f"<section class='card'><h2>来週以降のG1</h2><ul>{lis}</ul></section>"
    if last:
        rows = ""
        for d, p, name, g, slug in last:
            sc = B.scored(p)
            hon = (p.get("marks") or {}).get("◎")
            rows += (f"<tr><td class='nw'>{esc(day_jp(d))}</td><td><a href='{B.race_path(d, p)}'>{esc(name)}</a>（{esc(g)}）</td>"
                     f"<td>◎{esc(hon)} {B.link_horse(B.horse_name(p, hon))}</td><td>{esc(sc.get('honmei_finish') or '-')}着</td>"
                     f"<td>{'的中' if sc['return'] else '不的中'}</td></tr>")
        hits = sum(1 for x in last if B.scored(x[1])["return"])
        body += (f"<section class='card'><h2>この1週間の重賞の結果（AIの◎）</h2><p>{len(last)}レース中{hits}レースで的中。外れも含めてすべて載せています。</p>"
                 f"<div class='scroll wr'><table><thead><tr><th>日付</th><th>レース</th><th>AIの◎</th><th>着順</th><th>買い目</th></tr></thead><tbody>{rows}</tbody></table></div>"
                 "<p class='meta'><a href='/review/'>重賞回顧の一覧</a>・<a href='/results/'>全レースの成績</a></p></section>")
    body += ("<section class='card'><h2>毎週の流れ</h2><ol>"
             "<li>レースの約2週間前：その重賞の過去20年のデータ記事を公開</li>"
             "<li>G1の週の前半：特集（日程・有力馬・傾向）を更新</li>"
             "<li>レースの前日（日曜・祝日のレースは2日前）の昼〜夜：枠順の確定後に重賞のAI予想を公開</li>"
             "<li>レース当日：朝と昼のオッズで見直し、レース後に結果と回顧を追加</li></ol></section>"
             + B.x_follow("weekend") + B.share_links(B.BASE_URL + "/weekend/", f"今週末の競馬まとめ（{span}）重賞のAI予想と特集"))
    title = f"今週末の競馬まとめ｜重賞のAI予想・G1特集・先週の結果（毎週更新）｜{B.SITE_NAME}"
    desc = lead[:120]
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": B.SITE_NAME, "item": B.BASE_URL + "/"},
        {"@type": "ListItem", "position": 2, "name": "今週末の競馬まとめ", "item": B.BASE_URL + "/weekend/"}]}
    B.write("/weekend/", B.page(title, body, "/weekend/", desc=desc, head_extra=B.jsonld(ld)))
    return {"/weekend/": f"{TODAY[:4]}-{TODAY[4:6]}-{TODAY[6:8]}"}


CSS = """
.ailink{font-size:12px;font-weight:700;white-space:nowrap}
.hubremind{margin:8px 0 0;font-size:13px;line-height:1.6;display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center}.hubremind span{color:var(--mut);width:100%}
.hubremind a{display:inline-block;border:1px solid var(--acc);border-radius:999px;padding:6px 12px;text-decoration:none;color:var(--acc);background:var(--panel);font-weight:700}
.nmid{margin:18px 0}.nmid a{white-space:nowrap}
.tiles{display:grid;gap:8px;grid-template-columns:repeat(3,1fr);margin:10px 0 14px}.tiles a{display:block;border:1px solid var(--line);border-top:3px solid var(--acc);background:var(--panel);padding:10px 12px;text-decoration:none;color:var(--fg);min-height:44px}
.tiles b{display:block;font-size:15px;color:var(--acc);line-height:1.4}.tiles small{display:block;font-size:12px;color:var(--mut);line-height:1.5;margin-top:2px}
@media (max-width:560px){.tiles{grid-template-columns:1fr}.tiles a{display:flex;gap:8px;align-items:baseline;justify-content:space-between}.tiles small{margin:0;text-align:right}}
.nstep h2{margin-bottom:6px}.nbtns{display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));margin:8px 0}
.nbtn{display:block;border:1px solid var(--line);border-left:4px solid var(--acc);background:var(--panel);padding:10px 12px;text-decoration:none;color:var(--fg);min-height:44px}
.nbtn b{display:block;font-size:15px;line-height:1.4;color:var(--acc)}.nbtn small{display:block;font-size:12px;color:var(--mut);line-height:1.5;margin-top:2px}
.nbtn.main{background:var(--acc);border-color:var(--acc)}.nbtn.main b,.nbtn.main small{color:var(--bg)}
.nbtn:hover{text-decoration:none;filter:brightness(1.05)}.nmini a{font-weight:700}
.nbtn.wait{border-style:dashed;border-left-style:solid;border-left-color:var(--line);background:none}.nbtn.wait b{color:var(--fg)}
/* 特集まとめの冒頭：開催日・コース、発表の順番（今どこか）、入口 */
.hubtop{border-top:3px solid var(--rule);border-bottom:1px solid var(--line);background:var(--panel);padding:12px 14px 6px;margin:10px 0 16px}
.hubfacts{display:flex;flex-wrap:wrap;gap:6px 22px;margin:0 0 10px}.hubfacts div{min-width:0}
.hubfacts dt{font-size:12px;color:var(--mut);line-height:1.4}.hubfacts dd{margin:0;font-size:17px;font-weight:700;line-height:1.4}
.hubfacts dd small{display:block;font-size:12px;font-weight:400;color:var(--mut)}
.hubsteps{list-style:none;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;margin:0 0 8px;padding:0}
.hubsteps li{border-top:4px solid var(--line);padding:5px 2px 0;min-width:0}
.hubsteps b{display:block;font-size:13px;line-height:1.4}.hubsteps span{display:block;font-size:11.5px;color:var(--mut);line-height:1.45}
.hubsteps i{font-style:normal;color:var(--acc);margin-right:2px}
.hubsteps li.done{border-top-color:var(--acc)}.hubsteps li.done b{color:var(--mut);font-weight:400}
.hubsteps li.now{border-top-color:var(--fg)}.hubsteps li.now span{color:var(--fg);font-weight:700}
.hubnow{margin:0 0 4px;font-size:15px;line-height:1.7}.hubtop .nbtns{grid-template-columns:repeat(auto-fit,minmax(260px,1fr))}
.hubafter{margin:14px 0 18px}.hubafter .hubremind{margin:0 0 8px}.hubafter .nbtns{grid-template-columns:repeat(auto-fit,minmax(260px,1fr));margin:0}
.wk{list-style:none;padding:0;margin:0}.wk-r{padding:12px 0;border-bottom:1px solid var(--line)}.wk-r:last-child{border-bottom:0}
.wk-r h3{margin:0 0 2px;font-size:17px}.wk-g{display:inline-block;font-size:12px;padding:1px 6px;margin-right:6px;border:1px solid var(--line);vertical-align:2px}
.wk-g.gG1,.wk-g.gJG1{background:var(--acc);color:var(--bg);border-color:var(--acc)}
.wk-st{margin:6px 0}.wk-st.on{font-weight:700}.wk-l{font-size:13px;margin:4px 0 0;line-height:1.9}
.bm{border-left:4px solid var(--acc)}
.ent.pre td.mk{font-weight:700;text-align:center}.ent.pre tr.out td{color:var(--mut)}.ent.pre td:last-child{min-width:14em}
.ent td,.ent th{vertical-align:top}.ent td.nm{white-space:nowrap}.ent small{color:var(--mut);font-size:12px}.bm details{margin:6px 0}.bm summary{cursor:pointer;color:var(--acc)}
/* 枠順・結果の表：1列目が枠・着順なので、馬名用の1列目の幅と固定をやめる */
.scroll table.ent.nfix td:first-child,.scroll table.ent.nfix th:first-child{min-width:0;position:static;box-shadow:none}
@media (max-width:720px){.scroll.wr table.wk :is(th,td){padding:7px 3px;min-width:0}.scroll.wr table.wk td.nm{white-space:normal;min-width:6em}.scroll.wr table.wk td:nth-last-child(-n+2){min-width:3.2em}}
"""

JS = r"""
document.addEventListener('click',function(e){var a=e.target&&e.target.closest?e.target.closest('a[data-ns]'):null;
 if(a&&window.gtag){try{gtag('event','next_step',{from:a.dataset.ns,to:a.dataset.nsTo||''});}catch(x){}return;}
 var n=e.target&&e.target.closest?e.target.closest('header nav a,footer .fnav a'):null;
 if(n&&window.gtag){try{gtag('event','next_step',{from:n.closest('header')?'header':'footer',to:n.getAttribute('href')});}catch(x){}}});
"""
