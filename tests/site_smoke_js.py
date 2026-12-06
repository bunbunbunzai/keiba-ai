"""作ったサイト（_site）を本物のブラウザで開いて、画面の動きを確かめる（手元で実行。公開の手順では動かさない）。

使い方: python tests/site_smoke_js.py [サイトのフォルダ] [--chrome /usr/bin/google-chrome]
- Playwright（pip install playwright）と Chrome が要る。外部への通信（広告・解析）は止めて開く。
- 時計を決まった時刻に止めて、「最終更新から時間がたっています」が出る・出ないを確かめる。
"""
from __future__ import annotations

import argparse
import functools
import http.server
import re
import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

JST = timezone(timedelta(hours=9))


def serve(root: Path) -> tuple[http.server.ThreadingHTTPServer, str]:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):  # noqa: ARG002  開いたファイルを1行ずつ出さない
            pass

    h = functools.partial(Quiet, directory=str(root))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def open_at(browser, url: str, when: datetime | None = None, built: datetime | None = None):
    """url を開く。when でブラウザの時計を止め、built でページを作った時刻（body の data-built）を差し替える。"""
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg = ctx.new_page()

    def route(r):
        if not r.request.url.startswith("http://127.0.0.1"):
            return r.abort()
        if built and r.request.url == url:
            res = r.fetch()
            body = re.sub(r'data-built="[^"]+"', f'data-built="{built.isoformat()}"', res.text(), count=1)
            return r.fulfill(response=res, body=body)
        return r.continue_()

    pg.route("**/*", route)
    if when:
        pg.clock.install(time=when)
    errs: list[str] = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(300)
    return ctx, pg, errs


def built_at(site: Path, rel: str) -> datetime:
    s = (site / rel).read_text(encoding="utf-8")
    return datetime.fromisoformat(re.search(r'data-built="([^"]+)"', s).group(1))


def post_times(site: Path, rel: str, bets_only: bool = False) -> list[datetime]:
    """一覧の行の発走時刻。bets_only：見送りの行を除く（見送りは結果待ちに数えないので、「結果が無いレース」の例に使えない）。"""
    s = (site / rel).read_text(encoding="utf-8")
    if bets_only:
        s = re.sub(r"<li data-conf='見送り'[^>]*>", "<li>", s)
    return sorted({datetime.strptime(p, "%Y%m%d%H%M").replace(tzinfo=JST) for p in re.findall(r"data-post='(\d{12})'", s)})


# ---- 点検 ----
def check_race_toc(browser, base: str, site: Path) -> list[str]:
    """レースページの目次（ページの上のボタンの並び）に、1文字だけの項目（全頭くんの「×」など）が無い。"""
    races = sorted(site.glob("20[0-9][0-9]/*/*/*/*r/index.html"))
    with_ask = [f for f in races if "class='zkh'" in f.read_text(encoding="utf-8")]
    out = []
    for f in (with_ask or races)[-2:]:
        rel = "/" + str(f.parent.relative_to(site)) + "/"
        ctx, pg, errs = open_at(browser, base + rel)
        items = pg.eval_on_selector_all("ul.rtoc a", "els => els.map(e => e.textContent.trim())")
        if not items:
            out.append(f"{rel}：目次が無い")
        if short := [t for t in items if len(t) <= 1]:
            out.append(f"{rel}：目次に1文字の項目がある：{short}")
        if errs:
            out.append(f"{rel}：スクリプトのエラー：{errs[:2]}")
        ctx.close()
    return out


def check_stale_notice(browser, base: str, site: Path) -> list[str]:
    """「最終更新から時間がたっています」は、ページが6時間より古く、発走を過ぎても結果が無いレースがあるときだけ出る。"""
    built = built_at(site, "index.html")
    posts = post_times(site, "index.html")
    if not posts:
        return ["index.html：発走時刻の付いたレースが無く、確かめられない"]
    out = []

    def shown(when: datetime, as_built: datetime | None = None) -> bool:
        ctx, pg, errs = open_at(browser, base + "/", when, as_built)
        v = pg.evaluate("(() => { const e = document.querySelector('.notice.stale'); return !!e && !e.hidden; })()")
        if errs:
            out.append(f"スクリプトのエラー（{when:%H:%M}）：{errs[:2]}")
        ctx.close()
        return v

    # 1. 作ってすぐ（1時間後）は、何があっても出ない
    if shown(built + timedelta(hours=1)):
        out.append(f"作って1時間後（{built + timedelta(hours=1):%m/%d %H:%M}）なのに出ている")
    # 2. 朝：前の晩に作ったページ（10時間前）でも、最初のレースの発走前なら出ない（結果待ちのレースが無い）
    morning = posts[0] - timedelta(hours=1)
    if shown(morning, as_built=posts[0] - timedelta(hours=10)):
        out.append(f"最初のレース（{posts[0]:%H:%M}発走）の前の {morning:%H:%M} に、まだ結果待ちのレースが無いのに出ている")
    late = built + timedelta(hours=7)
    # 3. 作ったあとに発走するレースがあり、その発走を過ぎて7時間以上たてば出る（結果の反映が止まっている）
    after = [t for t in post_times(site, "index.html", bets_only=True) if t > built]
    if after:
        when = max(after[0] + timedelta(minutes=5), late)
        if not shown(when):
            out.append(f"{when:%m/%d %H:%M}：{after[0]:%H:%M}発走のレースの結果が無いまま7時間たったのに出ていない")
    return out


def check_rollover(browser, base: str, site: Path) -> list[str]:
    """トップの「今日の予想」は、端末の日付がちょうど翌日になったら、翌日の一覧に替わる（翌日の予想を公開済みのときだけ）。"""
    s = (site / "index.html").read_text(encoding="utf-8")
    m = re.search(r"<template id='today-next' data-date='(\d{8})' data-label='([^']*)'", s)
    if not m:
        print("      （対象なし：翌日の予想がまだ無い。KEIBA_NOW=<前の晩の時刻> を付けて組み立てると確かめられる）")
        return []
    nxt, label = m.group(1), m.group(2)
    cur = re.search(r"<section class='today' id='today' data-date='(\d{8})'", s).group(1)
    day = datetime.strptime(nxt, "%Y%m%d").replace(tzinfo=JST)
    out = []

    def state(when: datetime) -> dict:
        ctx, pg, errs = open_at(browser, base + "/", when)
        v = pg.evaluate("""(() => { const t = document.querySelectorAll('#today'), h = document.querySelector('#top-h1 small'),
            y = document.getElementById('past-prev'), z = document.getElementById('past-next'), tl = document.querySelector(".tiles a[data-ns-to='today'] small");
            return {n: t.length, date: t[0] ? t[0].dataset.date : '', races: t[0] ? new Set([].map.call(t[0].querySelectorAll('.races li[data-post] > a'), e => e.getAttribute('href'))).size : 0,
                    label: h ? h.textContent : '', tile: tl ? tl.textContent : '', prev: !!y && !y.hidden, next: !!z && !z.hidden,
                    rolled: document.body.dataset.rolled || '', gone: t[0] ? t[0].querySelectorAll('.races li.gone').length : 0,
                    visible: t[0] ? t[0].getBoundingClientRect().height > 100 : false}; })()""")
        if errs:
            out.append(f"スクリプトのエラー（{when:%m/%d %H:%M}）：{errs[:2]}")
        ctx.close()
        return v

    a = state(day + timedelta(minutes=10))  # 翌日の 0:10
    if not (a["n"] == 1 and a["date"] == nxt and a["label"] == label and a["rolled"] == "1" and a["races"] > 0 and a["visible"]):
        out.append(f"翌日の0:10に、今日の一覧が {nxt} に替わっていない：{a}")
    if not a["prev"] or a["next"]:
        out.append(f"翌日の0:10に、「過去の予想」の先頭が直っていない（前の日を出し、今日になった日を隠す）：{a}")
    if a["gone"]:
        out.append(f"翌日の0:10なのに、発走済みの印が付いたレースがある：{a}")
    if f"全{a['races']}レース" not in a["tile"]:
        out.append(f"翌日の0:10に、入口のレース数が替わっていない：{a}")
    b = state(day - timedelta(minutes=10))  # 前の日の 23:50
    if not (b["n"] == 1 and b["date"] == cur and b["rolled"] == "" and not b["prev"] and b["visible"]):
        out.append(f"前の日の23:50なのに、今日の一覧が替わっている：{b}")
    c = state(day + timedelta(days=1, minutes=10))  # 2日後（用意した日より先）
    if c["date"] != cur or c["rolled"]:
        out.append(f"2日後なのに、今日の一覧を替えている：{c}")
    return out


def check_survey(browser, base: str, site: Path) -> list[str]:
    """1問アンケート：開いて10秒後に画面の下へ出る。答え（か閉じる）は1回だけで、そのあとは二度と出ない。出さないページがある。"""
    cols = sorted(site.glob("column/*-kako-kekka/index.html"))
    if not cols:
        return ["確かめるコラムのページが無い"]
    rel = "/" + str(cols[0].parent.relative_to(site)) + "/?survey=1"  # 自動操作のブラウザには出さないので、確認用の印を付けて開く
    out = []

    def open_(ctx, path):
        pg = ctx.new_page()
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("http://127.0.0.1") else r.abort())
        errs: list[str] = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.clock.install()
        pg.goto(base + path, wait_until="load")
        pg.evaluate("window._ev = []; window.gtag = function(){ window._ev.push([].slice.call(arguments)); }")
        return pg, errs

    names = "window._ev.filter(e => e[0] === 'event').map(e => e[1])"
    # 1. 出る・答える・もう出ない
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg, errs = open_(ctx, rel)
    pg.clock.fast_forward(5000)
    if pg.locator(".zksv").count():
        out.append("開いて5秒で、もう出ている（10秒後のはず）")
    pg.clock.fast_forward(6000)
    if pg.locator(".zksv").count() != 1 or pg.locator(".zksv .as button").count() != 5:
        out.append(f"10秒たっても出ない／答えが5つではない：{pg.locator('.zksv').count()}・{pg.locator('.zksv .as button').count()}")
    else:
        box = pg.locator(".zksv").bounding_box()
        # 高さは画面（844px）の2割まで。押す所は34px以上を保つ（小さくして詰めない）
        if box["height"] > 150 or box["y"] + box["height"] > 844 or box["x"] < 0 or box["x"] + box["width"] > 390:
            out.append(f"スマホ幅で大きすぎる・はみ出している：{box}")
        pg.locator(".zksv .as button[data-a='kekka']").click()
        ev = pg.evaluate(names)
        if ev != ["survey_shown", "survey_kekka"]:
            out.append(f"送ったイベントが違う：{ev}")
        if pg.evaluate("localStorage.getItem('zksurvey')") != "kekka":
            out.append("答えを覚えていない")
        if "ありがとう" not in pg.locator(".zksv").inner_text() or pg.locator(".zksv a").get_attribute("href") != "/weekend/":
            out.append(f"答えたあとのお礼とリンクが違う：{pg.locator('.zksv').inner_text()!r}")
        pg.clock.fast_forward(9000)
        if pg.locator(".zksv").count():
            out.append("答えたあと8秒たっても消えない")
    pg2, errs2 = open_(ctx, rel)
    pg2.clock.fast_forward(11000)
    if pg2.locator(".zksv").count():
        out.append("答えた人に、もう一度出ている")
    if errs or errs2:
        out.append(f"スクリプトのエラー：{(errs + errs2)[:2]}")
    ctx.close()
    # 2. 閉じた人にも、もう出ない
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg, _ = open_(ctx, rel)
    pg.clock.fast_forward(11000)
    if pg.locator(".zksv .x").count() == 1:
        pg.locator(".zksv .x").click()
        if pg.evaluate(names) != ["survey_shown", "survey_close"] or pg.evaluate("localStorage.getItem('zksurvey')") != "closed":
            out.append(f"閉じたときの記録が違う：{pg.evaluate(names)}")
    pg2, _ = open_(ctx, rel)
    pg2.clock.fast_forward(11000)
    if pg2.locator(".zksv").count():
        out.append("閉じた人に、もう一度出ている")
    ctx.close()
    # 3. 答えないまま2回見た人には、3回めは出さない。出さないページ（AI vs あなた など）では出ない
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    seen = []
    for _ in range(3):
        pg, _ = open_(ctx, rel)
        pg.clock.fast_forward(11000)
        seen.append(pg.locator(".zksv").count())
        pg.close()
    if seen != [1, 1, 0]:
        out.append(f"答えない人に出す回数が違う（2回まで）：{seen}")
    ctx.close()
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    for path in ("/vs/?survey=1", "/contact/?survey=1"):
        if (site / path.strip("/").split("?")[0] / "index.html").exists():
            pg, _ = open_(ctx, path)
            pg.clock.fast_forward(11000)
            if pg.locator(".zksv").count():
                out.append(f"{path} に出ている")
    # 自動操作のブラウザ（印なし）には出さない
    pg, _ = open_(ctx, rel.split("?")[0])
    pg.clock.fast_forward(11000)
    if pg.locator(".zksv").count():
        out.append("確認用の印が無いのに、自動操作のブラウザに出ている")
    ctx.close()
    return out


def _calc_out(pg, tool: str) -> str:
    pg.wait_for_timeout(50)
    return " ".join(pg.locator(f"#{tool} .calc-out").inner_text().split())


def check_tensu_tool(browser, base: str, site: Path) -> list[str]:  # noqa: ARG001
    """点数計算：最初は3連単ボックス5頭＝60点。券種・買い方を変えると点数が変わり、3列目・マルチの欄は券種に合わせて出入りする。"""
    out = []
    ctx, pg, errs = open_at(browser, base + "/keisan/tensu/")
    t = "tensu-tool"
    if "60点" not in _calc_out(pg, t) or "6,000円" not in _calc_out(pg, t):
        out.append(f"最初の表示が3連単ボックス5頭（60点・6,000円）になっていない：{_calc_out(pg, t)}")
    pg.select_option(f"#{t} [name=kind]", "馬連")
    if "10点" not in _calc_out(pg, t):
        out.append(f"馬連ボックス5頭が10点にならない：{_calc_out(pg, t)}")
    pg.select_option(f"#{t} [name=how]", "formation")
    if pg.locator(f"#{t} [data-col3]").is_visible():
        out.append("馬連のフォーメーションなのに3列目が出ている")
    pg.select_option(f"#{t} [name=kind]", "3連単")
    if not pg.locator(f"#{t} [data-col3]").is_visible():
        out.append("馬連から3連単に戻しても、フォーメーションの3列目が出ない")
    if "24点" not in _calc_out(pg, t):
        out.append(f"3連単フォーメーション（1,2／1〜4／1〜6）が24点にならない：{_calc_out(pg, t)}")
    pg.select_option(f"#{t} [name=how]", "nagashi")
    pg.check(f"#{t} [name=multi]")
    if "60点" not in _calc_out(pg, t):
        out.append(f"3連単1頭軸マルチ相手5頭が60点にならない：{_calc_out(pg, t)}")
    pg.select_option(f"#{t} [name=axis]", "2")
    pg.select_option(f"#{t} [name=kind]", "馬連")
    if pg.locator(f"#{t} [name=axis]").input_value() != "1" or "5点" not in _calc_out(pg, t):
        out.append(f"馬連に変えたとき、軸2頭のままになっている（馬連の流しは軸1頭だけ）：{_calc_out(pg, t)}")
    ctx.close()
    ctx2, pg2, errs2 = open_at(browser, base + "/keisan/tensu/#win5")
    if not pg2.locator(f"#{t} [name=w1]").is_visible() or "32点" not in _calc_out(pg2, t):
        out.append(f"#win5 で開いたとき、WIN5の計算（2頭ずつで32点）になっていない：{_calc_out(pg2, t)}")
    ctx2.close()
    return out + [f"スクリプトのエラー：{e}" for e in errs + errs2]


def check_odds_tool(browser, base: str, site: Path) -> list[str]:  # noqa: ARG001
    """合成オッズ：3.0倍と6.0倍なら合成オッズ2.00倍。予算1,000円で700円・300円に分け、トリガミの組み合わせに印が付く。"""
    out = []
    ctx, pg, errs = open_at(browser, base + "/keisan/odds/")
    t = "odds-tool"
    pg.fill(f"#{t} [name=odds]", "3.0\n6.0")
    pg.fill(f"#{t} [name=budget]", "1000")
    s = _calc_out(pg, t)
    if "合成オッズ 2.00倍" not in s or "700円" not in s or "300円" not in s:
        out.append(f"3.0倍・6.0倍・予算1,000円の計算が違う：{s}")
    pg.fill(f"#{t} [name=odds]", "1.2\n1.3")
    pg.fill(f"#{t} [name=budget]", "200")
    if pg.locator(f"#{t} tr.tg").count() != 2:
        out.append(f"1.2倍・1.3倍に200円ではどちらもトリガミなのに、印が2つ付いていない：{_calc_out(pg, t)}")
    pg.fill(f"#{t} [name=budget]", "99999999")  # 大きすぎる予算でも固まらず、100万円までで計算する
    if "合計1,000,000円" not in _calc_out(pg, t) or "100万円まで" not in _calc_out(pg, t):
        out.append(f"予算が100万円を超えたとき、100万円までで計算したと出ない：{_calc_out(pg, t)}")
    ctx.close()
    return out + [f"スクリプトのエラー：{e}" for e in errs]


def check_ev_tool(browser, base: str, site: Path) -> list[str]:  # noqa: ARG001
    """期待値：単勝5.0倍なら損益分岐20.0%・オッズが示す確率16.0%。25%と見積もると100円あたり125円。このサイトの記録の帯も出る。"""
    out = []
    ctx, pg, errs = open_at(browser, base + "/keisan/kitaichi/")
    t = "ev-tool"
    pg.select_option(f"#{t} [name=kind]", "単勝")
    pg.fill(f"#{t} [name=odds]", "5.0")
    pg.fill(f"#{t} [name=prob]", "")
    s = _calc_out(pg, t)
    if "20.0%" not in s or "16.0%" not in s:
        out.append(f"単勝5.0倍の損益分岐・オッズが示す確率が違う：{s}")
    if "4.0〜5.9倍" not in s:
        out.append(f"単勝5.0倍のとき、このサイトの記録（4.0〜5.9倍の帯）が出ない：{s}")
    pg.fill(f"#{t} [name=prob]", "25")
    if "125円" not in _calc_out(pg, t):
        out.append(f"5.0倍・25%の期待値（100円あたり125円）が出ない：{_calc_out(pg, t)}")
    ctx.close()
    return out + [f"スクリプトのエラー：{e}" for e in errs]


def check_tax_tool(browser, base: str, site: Path) -> list[str]:  # noqa: ARG001
    """税金：払戻200万円・当たり馬券50万円なら一時所得100万円、足されるのは50万円。会社員・課税所得300万円なら所得税71,470円・住民税50,000円の目安。"""
    out = []
    ctx, pg, errs = open_at(browser, base + "/keisan/zeikin/")
    t = "tax-tool"
    pg.fill(f"#{t} [name=income]", "2000000")
    pg.fill(f"#{t} [name=cost]", "500000")
    pg.fill(f"#{t} [name=base]", "3000000")
    pg.check(f"#{t} [name=salaried]")
    s = _calc_out(pg, t)
    for w in ("1,000,000円", "500,000円", "71,470円", "50,000円", "確定申告が必要"):
        if w not in s:
            out.append(f"払戻200万円・当たり馬券50万円の計算に「{w}」が無い：{s}")
    pg.fill(f"#{t} [name=income]", "900000")
    pg.fill(f"#{t} [name=cost]", "0")
    if "住民税の申告" not in _calc_out(pg, t):
        out.append(f"払戻90万円（会社員）で「住民税の申告」の案内が出ない：{_calc_out(pg, t)}")
    pg.fill(f"#{t} [name=income]", "600000")
    pg.fill(f"#{t} [name=cost]", "200000")
    if "かからない" not in _calc_out(pg, t):
        out.append(f"利益40万円で「税金はかからない」と出ない：{_calc_out(pg, t)}")
    ctx.close()
    return out + [f"スクリプトのエラー：{e}" for e in errs]


def check_shushi_tool(browser, base: str, site: Path) -> list[str]:  # noqa: ARG001
    """収支ノート：記録を足すと合計と回収率が出て、開き直しても残る。1件ずつ消せて、全部消すは2回押す。"""
    out = []
    ctx, pg, errs = open_at(browser, base + "/keisan/shushi/")
    t = "shushi-tool"

    def add(d, m, b, r):
        pg.fill(f"#{t} [name=d]", d)
        pg.fill(f"#{t} [name=m]", m)
        pg.fill(f"#{t} [name=b]", b)
        pg.fill(f"#{t} [name=r]", r)
        pg.click(f"#{t} button.add")
        pg.wait_for_timeout(50)

    add("2026-12-01", "中山", "1000", "2500")
    s = _calc_out(pg, t)
    if "250.0%" not in s or "+1,500円" not in s:
        out.append(f"1,000円で2,500円の記録の回収率・収支が違う：{s}")
    pg.reload(wait_until="load")
    pg.wait_for_timeout(200)
    if pg.locator(f"#{t} tbody.log tr").count() != 1:
        out.append("開き直したら記録が残っていない")
    pg.click(f"#{t} tbody.log tr button.del")
    pg.wait_for_timeout(50)
    if pg.locator(f"#{t} tbody.log tr").count() != 0:
        out.append("1件の記録を消せない")
    add("2026-12-02", "", "500", "0")
    add("2026-12-03", "", "500", "0")
    pg.click(f"#{t} button.clear")
    if pg.locator(f"#{t} tbody.log tr").count() != 2:
        out.append("全部消すを1回押しただけで消えた（確かめずに消している）")
    pg.click(f"#{t} button.clear")
    pg.wait_for_timeout(50)
    if pg.locator(f"#{t} tbody.log tr").count() != 0:
        out.append("全部消すを2回押しても消えない")
    if not pg.locator(f"#{t} button.csv").count():
        out.append("CSVで保存するボタンが無い")
    ctx.close()
    return out + [f"スクリプトのエラー：{e}" for e in errs]


def check_sim_tool(browser, base: str, site: Path) -> list[str]:
    """回収率シミュレーター：最初は今のルールの期間・◎の単勝で、データ（sim.json）から数えた数と同じになる。サイトの買い目に変えても合う。"""
    import json
    data = json.loads((site / "keisan" / "sim.json").read_text(encoding="utf-8"))
    rule = int(re.search(r"data-rule=['\"](\d+)", (site / "keisan" / "sim" / "index.html").read_text(encoding="utf-8")).group(1))
    rows = [r for r in data["rows"] if r[0] >= rule and r[3] in ("A", "B", "C")]
    tan = [r for r in rows if not r[13]]
    site_rows = [r for r in rows if r[9]]
    out = []
    ctx, pg, errs = open_at(browser, base + "/keisan/sim/")
    t = "sim-tool"
    pg.wait_for_selector(f"#{t} .calc-out b", timeout=10000)
    s = _calc_out(pg, t)
    if f"{len(tan):,}レース" not in s or f"払戻 {sum(r[7] for r in tan):,}円" not in s:
        out.append(f"◎の単勝の数がデータと合わない（{len(tan)}レース・払戻{sum(r[7] for r in tan)}円のはず）：{s}")
    pg.select_option(f"#{t} [name=mode]", "site")
    s = _calc_out(pg, t)
    if f"{len(site_rows):,}レース" not in s or f"払戻 {sum(r[10] for r in site_rows):,}円" not in s:
        out.append(f"サイトの買い目の数がデータと合わない（{len(site_rows)}レース・払戻{sum(r[10] for r in site_rows)}円のはず）：{s}")
    ctx.close()
    return out + [f"スクリプトのエラー：{e}" for e in errs]


def check_cancelled_today(browser, base: str, site: Path) -> list[str]:
    """取りやめのレースがある日のトップ：その行は「取りやめ」のままで「結果待ち」を足さない。ほかの結果がそろっていれば、古いページの注意は出ず、再読み込みもしない。"""
    s = (site / "index.html").read_text(encoding="utf-8")
    today = s[s.find("<section class='today'"):]
    if "res void" not in today:
        print("      （対象なし：今日の一覧に取りやめのレースが無い。KEIBA_NOW=2026-12-06T22:30:00 を付けて組み立てると確かめられる）")
        return []
    cur = re.search(r"<section class='today' id='today' data-date='(\d{8})'", s).group(1)
    posts = [t for t in post_times(site, "index.html") if f"{t:%Y%m%d}" == cur]
    # その日の最後の発走の1時間後（日付が変わると翌日の一覧に替わるので、23:50 までに収める）
    when = min(posts[-1] + timedelta(hours=1), posts[-1].replace(hour=23, minute=50))
    ctx, pg, errs = open_at(browser, base + "/", when, when - timedelta(hours=7))
    v = pg.evaluate("""(() => { const rows = [].slice.call(document.querySelectorAll('.today .races li[data-post]'));
        const st = document.querySelector('.notice.stale');
        return {void: rows.filter(li => li.querySelector('.res.void')).length,
                both: rows.filter(li => li.querySelector('.res.void') && li.querySelector('.res.wait')).length,
                pend: rows.filter(li => !li.querySelector('.res.hit,.res.miss,.res.tg,.res.void') && li.dataset.conf !== '見送り').length,
                stale: !!st && !st.hidden}; })()""")
    out = [f"スクリプトのエラー：{e}" for e in errs[:2]]
    if v["both"]:
        out.append(f"取りやめの行に「結果待ち」が足されている：{v}")
    if not v["pend"]:
        if v["stale"]:
            out.append(f"結果待ちのレースが無いのに「最終更新から時間がたっています」が出ている：{v}")
        pg.evaluate("window.__same = 1")
        pg.clock.run_for(6 * 60 * 1000)
        pg.wait_for_timeout(500)
        if pg.evaluate("window.__same") != 1:
            out.append(f"結果待ちのレースが無いのに、5分後にページを読み込み直している：{v}")
    ctx.close()
    return out


CHECKS = [check_race_toc, check_stale_notice, check_rollover, check_survey, check_tensu_tool, check_odds_tool,
          check_ev_tool, check_tax_tool, check_shushi_tool, check_sim_tool, check_cancelled_today]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("site", nargs="?", default=str(Path(__file__).resolve().parent.parent / "_site"))
    ap.add_argument("--chrome", default="")
    a = ap.parse_args()
    site = Path(a.site)
    srv, base = serve(site)
    bad = 0
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": a.chrome} if a.chrome else {}), args=["--no-sandbox"])
        for chk in CHECKS:
            try:
                problems = chk(b, base, site)
            except Exception as e:  # noqa: BLE001
                problems = [f"点検が途中で止まった：{type(e).__name__}: {e}"]
            print(f"{'NG' if problems else 'ok'}  {chk.__name__[6:]}：{(chk.__doc__ or '').strip().splitlines()[0]}")
            for x in problems:
                print(f"      - {x}")
            bad += bool(problems)
        b.close()
    srv.shutdown()
    print(f"\n{len(CHECKS) - bad}/{len(CHECKS)} ok")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
