"""サイトの見た目と、トップ・レースページの部品（2026-12-24〜）。運営者が作った改善案（モック）をもとに、色・角丸・表の形をそろえた。

- ICONS / icon()：線の絵（SVG）。色は文字の色に合わせる
- feature_slides()：トップの最初の「注目レース」（絵の上に重賞の名前。横にめくれる。自動では動かさない）
- record_panel()・graded_panel()・guide_card()・column_cards()：トップの右の欄と下の3枚
- race_tabs()：レースページの 1R〜12R の切り替え
- CSS / JS：ほかのCSS・JSのあとに足す。お気に入り（しおり）は、いま使っているブラウザにだけ保存する
"""
from __future__ import annotations

import html


def esc(x) -> str:
    return html.escape(str(x if x is not None else ""), quote=True)


ICONS = {
    "search": "<circle cx='11' cy='11' r='7'/><path d='m20 20-4-4'/>",
    "mark": "<path d='M6 3h12v18l-6-5-6 5z'/>",
    "left": "<path d='m15 5-7 7 7 7'/>",
    "right": "<path d='m9 5 7 7-7 7'/>",
    "filter": "<path d='M3 8h9m6 0h3M3 16h3m6 0h9'/><circle cx='15' cy='8' r='3'/><circle cx='9' cy='16' r='3'/>",
}


def icon(name: str, size: int = 22) -> str:
    return (f"<svg class='ic' width='{size}' height='{size}' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' "
            f"stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'>{ICONS[name]}</svg>")


def feature_slides(items: list[dict]) -> str:
    """注目レースの大きな絵。items は {label, name, grade, meta, line, line_cls, href, cta, sub_href, sub, img, srcset}。無ければ空。"""
    if not items:
        return ""
    lis = ""
    for i, x in enumerate(items):
        src = f"<source type='image/webp' srcset='{esc(x['srcset'])}' sizes='(max-width: 1120px) 100vw, 1088px'>" if x.get("srcset") else ""
        load = "loading='eager' fetchpriority='high'" if i == 0 else "loading='lazy'"
        img = (f"<picture>{src}<img src='{esc(x['img'])}' alt='' width='1600' height='580' {load} decoding='async'></picture>" if x.get("img") else "")
        line = f"<p class='fs-line {esc(x.get('line_cls') or '')}'>{esc(x['line'])}</p>" if x.get("line") else ""
        sub = f"<a class='fs-sub' href='{esc(x['sub_href'])}' data-ns='top' data-ns-to='pinned'>{esc(x['sub'])}</a>" if x.get("sub_href") else ""
        lis += (f"<li>{img}<div class='fs-tx'><p class='fs-k'>{esc(x['label'])}</p><h2{' class=\'long\'' if len(x['name']) > 7 else ''}>{esc(x['name'])}{x.get('grade') or ''}</h2>"
                f"<p class='fs-m'>{esc(x['meta'])}</p>{line}"
                f"<p class='fs-b'><a class='btn' href='{esc(x['href'])}' data-ns='top' data-ns-to='feature'>{esc(x['cta'])}</a>{sub}</p></div></li>")
    ctl = (f"<div class='fs-ctl' hidden><button type='button' data-go='-1' aria-label='前の注目レース'>{icon('left', 20)}</button>"
           f"<span class='fs-dots' aria-hidden='true'>{'<i></i>' * len(items)}</span>"
           f"<button type='button' data-go='1' aria-label='次の注目レース'>{icon('right', 20)}</button></div>") if len(items) > 1 else ""
    return f"<section class='fslides' aria-label='注目レース'><ul tabindex='0'>{lis}</ul>{ctl}</section>"


def daily_chart(points: list[tuple[str, float]]) -> str:
    """日ごとの回収率の折れ線（右の欄の幅）。points は (日付の表示, 回収率%)。点線は100%（元が取れる線）。"""
    if len(points) < 2:
        return ""
    w, h, x0, x1, y0, y1 = 300, 150, 40, 288, 12, 118
    top = max(120.0, max(v for _, v in points) * 1.05)
    xs = [x0 + i * (x1 - x0) / (len(points) - 1) for i in range(len(points))]

    def y(v: float) -> float:
        return y1 - v / top * (y1 - y0)

    d = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y(v):.1f}" for i, (x, (_, v)) in enumerate(zip(xs, points)))
    step = max(1, -(-(len(points) - 1) // 4))
    ticks = [i for i in range(len(points) - 1, -1, -step)]
    lab = "".join(f"<text x='{xs[i]:.1f}' y='140' class='lbl {'end' if i == len(points) - 1 else 'mid'}'>{esc(points[i][0])}</text>" for i in ticks)
    grid = "".join(f"<line x1='{x0}' x2='{x1}' y1='{y(v):.1f}' y2='{y(v):.1f}' class='{c}'/><text x='{x0 - 6}' y='{y(v) + 4:.1f}' class='lbl end'>{v}%</text>"
                   for v, c in ((0, "gl0"), (50, "gl0"), (100, "base")))
    say = f"日別回収率。{points[0][0]}は{points[0][1]:.0f}%、最新の{points[-1][0]}は{points[-1][1]:.0f}%。最高{max(v for _, v in points):.0f}%、最低{min(v for _, v in points):.0f}%。点線は100%。"
    dots = "".join(f"<circle cx='{x:.1f}' cy='{y(v):.1f}' r='2.5' class='pt'><title>{esc(t)}　{v:.1f}%</title></circle>" for x, (t, v) in zip(xs, points))
    return (f"<svg class='chart daily' viewBox='0 0 {w} {h}' role='img' aria-label='{esc(say)}'>{grid}"
            f"<path d='{d} L{xs[-1]:.1f},{y1} L{xs[0]:.1f},{y1} Z' class='area'/><path d='{d}' class='ln'/>{dots}"
            f"<circle cx='{xs[-1]:.1f}' cy='{y(points[-1][1]):.1f}' r='4.5' class='pt'/>{lab}</svg>")


def record_panel(span: str, t: dict, points: list[tuple[str, float]], vs: bool) -> str:
    """予想成績の欄。t は build.totals()（外れも含む全レース）。"""
    sub = ("<a href='/vs/guide/' data-ns='top-tile' data-ns-to='vsguide'>AIと◎で勝負する（無料）</a>" if vs
           else "<a href='/about/' data-ns='top-tile' data-ns-to='about'>予想の方法を知る</a>")
    chart = daily_chart(points)
    return ("<section class='card rec'><div class='shead'><h2>予想成績</h2><a href='/results/' data-ns='top-tile' data-ns-to='results'>詳細を見る</a></div>"
            f"<p class='meta rec-s'><span>{esc(span)}</span><span>全{t['n']}レース・外れも含む</span></p>"
            f"<dl class='rec-n'><div><dt>回収率</dt><dd>{esc(t['roi'])}</dd></div><div><dt>的中率</dt><dd>{esc(t['hit'])}</dd></div>"
            f"<div><dt>◎の3着内率</dt><dd>{esc(t['top3'])}</dd></div></dl>"
            + (f"<h3>日別回収率<small>直近{len(points)}日・点線は100%</small></h3>{chart}" if chart else "")
            + f"<p class='rec-l'>{sub}</p></section>")


def graded_panel(items: list[dict]) -> str:
    """これからの重賞の欄。items は {href, thumb, when, name, grade}。"""
    if not items:
        return ""
    lis = "".join(f"<li><a href='{esc(x['href'])}' data-ns='top' data-ns-to='graded-side'>"
                  + (f"<img src='{esc(x['thumb'])}' alt='' width='96' height='64' loading='lazy'>" if x.get("thumb") else "")
                  + f"<span><small>{esc(x['when'])}</small><b>{esc(x['name'])}{x.get('grade') or ''}</b></span></a></li>" for x in items)
    return ("<section class='card gside'><div class='shead'><h2>注目の重賞</h2><a href='/graded/'>すべて見る</a></div>"
            f"<ul class='gs'>{lis}</ul></section>")


def guide_card(href: str) -> str:
    return (f"<a class='gcard' href='{esc(href)}' data-ns='guide' data-ns-to='mikata'><span><small>はじめての方へ</small><b>全頭ログの見方</b>"
            "予想印や自信度の意味を解説</span><img src='/assets/zk-study.png' alt='' width='84' height='84' loading='lazy'></a>")


def column_cards(items: list[dict]) -> str:
    """トップの下の競馬コラム3枚。items は {href, img, kicker, title, text}。"""
    if not items:
        return ""
    lis = "".join(f"<li><a href='{esc(x['href'])}' data-ns='top' data-ns-to='column'><img src='{esc(x['img'])}' alt='' width='360' height='240' loading='lazy'>"
                  f"<span><small>{esc(x['kicker'])}</small><b>{esc(x['title'])}</b>{esc(x['text'])}</span></a></li>" for x in items)
    return f"<section class='ccards'><div class='shead'><h2>競馬コラム</h2><a href='/column/'>コラム一覧</a></div><ul>{lis}</ul></section>"


def race_tabs(items: list[tuple[int, str]], cur: int) -> str:
    """同じ日・同じ場のレースの切り替え。items は (レース番号, リンク先)。"""
    if len(items) < 2:
        return ""
    return ("<nav class='rnos' aria-label='同じ競馬場のレース'>"
            + "".join(f"<a href='{esc(h)}'{' class=\'on\' aria-current=\'page\'' if n == cur else ''}>{n}R</a>" for n, h in items) + "</nav>")


CSS = """
/* ---- 2026-12-24 デザインの統一 ---- */
.ic{flex:none;display:block}
.wrap,.foot{max-width:1120px}
h1{font-size:28px;margin:22px 0 8px}h2{font-size:21px;border:0;padding:0;margin:28px 0 12px}h3{font-size:16px}
.shead{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin:0 0 12px}.shead h2{margin:0}.shead>a{font-size:14px;font-weight:700;white-space:nowrap}
/* ヘッダー */
.top .bar{display:flex;flex-wrap:nowrap;align-items:center;gap:0 20px;padding:0;min-height:72px}
.top .bar .logo{flex:none;gap:10px;color:var(--acc)}.top .logo b{font-size:22px;letter-spacing:.02em;white-space:nowrap}
.top nav{flex:1 1 auto;justify-content:center;align-self:stretch;margin:0;padding:0;gap:0 4px;font-size:15px}
.top nav a{display:flex;align-items:center;padding:4px 10px 0;margin:0;border-bottom:4px solid transparent;font-weight:700}
.top nav a.on{border-bottom-color:var(--acc)}
.top .tools-h{flex:none;display:flex;gap:4px;align-items:center}.top .tools-h a{position:relative;display:flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:50%;color:var(--acc)}
.top .tools-h a:hover{background:var(--acc-soft)}.favn{position:absolute;right:2px;top:2px;min-width:18px;height:18px;border-radius:9px;background:var(--acc);color:var(--on-acc);font-size:11px;line-height:18px;text-align:center;padding:0 4px;font-weight:700}
.top .srch{display:none;margin:0;padding:6px 0 12px}.top .srch.open{display:block}.top .srch input{max-width:none;font-size:16px;padding:11px 14px;border-radius:10px}.top .sres{max-width:none;border-radius:0 0 10px 10px;overflow:hidden;top:calc(100% - 12px)}
@media (max-width:860px){.top .bar{flex-wrap:wrap;gap:0;min-height:0}.top .bar .logo{flex:1 1 auto;padding:8px 0 4px}.top .logo b{font-size:20px}
.top nav{order:3;flex:1 0 100%;justify-content:flex-start;margin:0 -16px;padding:0 8px;overflow-x:auto;font-size:14px;gap:0}.top nav a{padding:8px 9px 7px;border-bottom-width:3px}}
/* 白い箱 */
.card,.card.live,#past{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:20px 22px;margin:20px 0}
.card>h2:first-child{margin-top:0}.card>:last-child{margin-bottom:0}
.card .races,.card .kpis,.card .days,.card .hl{border-left:0;border-right:0}
.gensen-box{border-left:1px solid var(--line)}
.races,.days,.cols,.kpis,#sr{border-radius:14px;border:1px solid var(--line);overflow:hidden}.card .races,.card .days,.card .kpis,#past .days{border-radius:0;border-width:1px 0}
.scroll{border:1px solid var(--line);border-radius:12px}.scroll th{background:var(--head-bg)}.scroll>table{margin:0}.col .scroll>table{margin:0}.col .scroll{margin:12px 0}.scroll>table tr:last-child td{border-bottom:0}
.banner img,.banner.slim img{aspect-ratio:16/4}@media (max-width:720px){.banner:not(.slim) img{aspect-ratio:16/7}}
.banner img,.venue-pic img,.hero img,.cols .th,.col .hero{border-radius:14px;border:0}.cols .th{border-radius:8px}
.hero{border-radius:16px;border:1px solid var(--line);padding:16px}.hero img{border-radius:10px}.col img.hero{padding:0;border:0}
main.wrap:has(>article.col){max-width:792px}main:has(>article.col) .col{max-width:none}
.notice{border:0;border-radius:12px;padding:11px 16px}.plain,.mtop,.note,.aff{border-radius:12px}nav.toc,.hubtop{border:1px solid var(--line);border-radius:14px}
.btn,.zkopen,.ask .go{border-radius:10px}.btn{padding:10px 20px}
.tiles a,.nbtn{border:1px solid var(--line);border-radius:12px}.nbtn.wait{border:1px dashed var(--line)}
.promo{border-radius:14px;border:1px solid var(--line);background:var(--panel)}
.conf{min-width:32px;font-size:15px;line-height:30px;border:0;border-radius:8px;padding:0 8px}
.cA{background:var(--ca-bg);color:var(--ca)}.cB{background:var(--acc-soft);color:var(--acc)}.cC{background:var(--cc-bg);color:var(--cc)}.c見送り{background:none;border:1px dashed var(--line);font-size:12px;line-height:26px;padding:0 6px}
.chart .area{fill:var(--acc);opacity:.13}.chart .gl0{stroke:var(--line)}
/* 日付・競馬場の切り替え */
.dtabs{border:0;gap:8px;margin:14px 0;padding:0}.dtabs a{border:1px solid var(--line);border-radius:10px;margin:0;padding:8px 14px;min-height:44px;justify-content:center}
.dtabs a.on{background:var(--acc);border-color:var(--acc);color:var(--on-acc);font-weight:700}.dtabs a.on small{color:var(--on-acc)}
.rbox{background:var(--panel);border:1px solid var(--line);border-radius:16px;margin:0;scroll-margin-top:12px;overflow:hidden}
.rbar{display:flex;flex-wrap:wrap;align-items:flex-start;gap:8px;padding:14px 16px}
.rbar .filters.vtabs{flex:1 1 0;min-width:0;border:0;margin:0;gap:4px;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}.rbar .vtabs::-webkit-scrollbar{display:none}
.rbar .filters.vtabs button{border:0;margin:0;border-radius:10px;padding:0 13px;min-height:44px;font-weight:700;white-space:nowrap;color:var(--mut)}.rbar .vtabs button small{font-weight:400;margin-left:5px;font-size:12px}
.rbar .filters.vtabs button.on{background:var(--acc);color:var(--on-acc)}
.fbox{flex:none}.fbox[open]{flex:1 0 100%}.fbox>summary{list-style:none;display:flex;width:max-content;margin-left:auto;align-items:center;gap:8px;border:1px solid var(--line);border-radius:10px;padding:0 14px;min-height:44px;box-sizing:border-box;font-size:14px;font-weight:700;color:var(--acc);cursor:pointer}.fbox>summary::-webkit-details-marker{display:none}
.fbox.act>summary{background:var(--acc-soft);border-color:var(--acc)}
.filters[data-kind=conf] button{font-size:13px;padding:0 14px;min-height:40px;border-radius:10px}.filters button.on{background:var(--acc);border-color:var(--acc);color:var(--on-acc)}
.rbox .jump{padding:0 16px;margin:0 0 12px}.jump button{border-radius:10px;padding:6px 14px}
/* 全レースの一覧 */
.rhead,.rlist a{display:grid;grid-template-columns:78px minmax(0,1fr) minmax(0,1.15fr) 52px 104px;gap:2px 10px;align-items:center}
.rhead{background:var(--head-bg);color:var(--mut);font-size:13px;font-weight:700;padding:10px 60px 10px 18px;border-top:1px solid var(--line)}.rhead span:nth-child(n+4){text-align:center}
.rbox .races{border:0;border-top:1px solid var(--line);border-radius:0}
.rlist li{position:relative}.rlist a{padding:13px 60px 13px 14px;min-height:76px}
.rtime b{display:block;font-size:18px;line-height:1.35}.rtime small{display:block;font-size:13px;color:var(--mut);font-weight:700;white-space:nowrap}
.rtime .rb{display:inline;background:none!important;color:inherit;font:inherit;padding:0}
.rname{white-space:normal;line-height:1.5;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}.rsub{font-size:13px;white-space:normal}
.rlist .hon{font-weight:700;line-height:1.5}.hm{color:var(--hon);margin-right:4px;font-weight:700}.odds{font-size:13px}
.rlist .conf{justify-self:center}.rlist .res{text-align:center;white-space:normal;line-height:1.5;font-size:14px;font-weight:700}.rlist .res small{display:block;font-size:12px;font-weight:400}.rlist .res.hit small,.rlist .res.tg small{font-weight:700}
.rlist li.gone .rtime b,.rlist li.gone .rname{color:var(--fg)}
.rlist li.soon a{grid-template-columns:84px minmax(0,1.6fr) minmax(0,1fr);padding-right:14px}.rlist li.soon .hon{display:none}.rlist li.soon .res{text-align:right;font-weight:400;font-size:13px}
.fav{border:0;background:none;color:var(--mut);width:44px;height:44px;display:flex;align-items:center;justify-content:center;cursor:pointer;border-radius:50%;padding:0}.fav:hover{color:var(--acc);background:var(--acc-soft)}.fav[aria-pressed=true]{color:var(--acc)}.fav[aria-pressed=true] path{fill:currentColor}
.rlist .fav{position:absolute;right:9px;top:50%;margin-top:-22px}
.races li.over{display:none}
.rpage{display:flex;align-items:center;justify-content:center;gap:16px;padding:18px 16px;border-top:1px solid var(--line);position:relative}
.rpage button{border:1px solid var(--line);background:var(--panel);color:var(--acc);border-radius:10px;font:inherit;font-weight:700;padding:0 32px;min-height:48px;cursor:pointer}.rpage button:hover{background:var(--acc-soft)}.rpage span{font-size:13px;color:var(--mut)}
.rnone{padding:24px 18px;margin:0;border-top:1px solid var(--line);color:var(--mut)}
@media (max-width:720px){.rhead{display:none}
.rlist a{grid-template-columns:62px minmax(0,1fr) 40px;grid-template-areas:"tm info conf" "tm hon hon" "tm res res";gap:3px 10px;padding:12px 48px 12px 12px}
.rlist .rtime{grid-area:tm;align-self:start}.rtime b{font-size:17px}.rtime small{font-size:12px;white-space:normal}.rlist .res{text-align:left}.rlist .res small{display:inline;margin-left:6px}.rlist .conf{align-self:start}
.rlist .hon{white-space:normal}.odds{display:inline-block}.rlist .fav{right:2px;top:6px;margin:0}
.rlist li.soon a{grid-template-columns:62px minmax(0,1fr);grid-template-areas:"tm info" "tm res"}.rlist li.soon .res{text-align:left}
.rbar{padding:10px}.fbox>summary{padding:0 11px}.fbox:not([open])>summary .fl{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.rpage button{flex:1;padding:0 10px}.card,.card.live,#past{padding:16px 14px;border-radius:14px}
.dtabs{gap:6px}.dtabs a{padding:8px 9px;font-size:13px}.dtabs a.more{padding:8px 2px}
.card .scroll{margin-left:-14px;margin-right:-14px;border-width:1px 0;border-radius:0}.scroll th:first-child{background:var(--head-bg)}
.rlist li .res{padding-top:1px}.card .rlist a{padding-left:0}}
/* トップ */
.fslides{position:relative;margin:20px 0 26px;border-radius:18px;overflow:hidden;border:1px solid var(--line);background:#fcf5e6}
.fslides>ul{display:flex;list-style:none;margin:0;padding:0;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none}.fslides>ul::-webkit-scrollbar{display:none}
.fslides li{position:relative;flex:0 0 100%;min-width:0;scroll-snap-align:start;display:flex;align-items:center;min-height:320px;color:#17302a}
.fslides img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:right center}
.fslides li::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#fcf5e6 0,#fcf5e6 26%,rgba(252,245,230,.86) 42%,rgba(252,245,230,0) 66%)}
.fs-tx{position:relative;z-index:1;padding:26px 40px 30px;max-width:600px}
.fs-k{margin:0;font-weight:700;color:#7d5514;font-size:16px}
.fslides h2{font-family:var(--mincho);font-weight:700;font-size:clamp(28px,4.6vw,52px);line-height:1.25;margin:4px 0 8px;color:#123f2e;letter-spacing:.03em;text-wrap:balance}
.fslides h2.long{font-size:clamp(22px,3.4vw,36px);letter-spacing:0}
.fslides .gr{font-size:17px;line-height:1;padding:6px 10px;border-radius:6px;margin-left:12px;letter-spacing:0;vertical-align:.35em}
.fs-m,.fs-line{margin:0 0 6px;font-size:15px}.fs-line{font-weight:700}.fs-line.hit{color:#b3122b}
.fs-b{display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;margin:16px 0 0}.fslides .btn{background:#11623f;color:#fff;font-size:17px;padding:12px 28px}.fs-sub{color:#11623f;font-weight:700;font-size:14px}
.fs-ctl{position:absolute;right:20px;bottom:18px;z-index:2;display:flex;align-items:center;gap:12px}.fs-ctl[hidden]{display:none}
.fs-ctl button{width:44px;height:44px;border-radius:50%;border:0;background:#fffdf7;color:#17302a;display:flex;align-items:center;justify-content:center;cursor:pointer;box-shadow:0 1px 5px rgba(20,40,30,.28)}
.fs-dots{display:flex;gap:7px}.fs-dots i{width:9px;height:9px;border-radius:5px;background:#fffdf7;opacity:.75;box-shadow:0 0 2px rgba(20,40,30,.5)}.fs-dots i.on{width:22px;opacity:1}
@media (max-width:720px){.fslides{margin:12px 0 20px;border-radius:14px}.fslides li{display:block;min-height:0;padding-top:43%}.fslides img{height:auto;aspect-ratio:1.9;bottom:auto}
.fslides li::after{background:linear-gradient(180deg,rgba(252,245,230,0) 0,rgba(252,245,230,0) 27vw,#fcf5e6 47vw)}.fs-tx{padding:0 18px 20px}.fs-ctl{right:12px;bottom:auto;top:calc(43vw - 74px)}.fs-ctl button{width:40px;height:40px}
.fslides h2{font-size:clamp(26px,7.6vw,34px)}.fslides h2.long{font-size:clamp(20px,5.9vw,26px)}.fslides .gr{font-size:14px;padding:5px 8px;margin-left:8px}.fslides .btn{padding:11px 22px;font-size:16px}}
.thead{display:flex;flex-wrap:wrap;align-items:center;gap:4px 12px;margin:0}.thead h1{display:flex;align-items:center;flex-wrap:wrap;gap:4px 10px;margin:0;font-size:26px}.thead h1 small{display:inline;margin:0;font-size:15px}
.cnt{background:var(--acc-soft);color:var(--acc);font-weight:700;border-radius:999px;padding:3px 12px;font-size:15px}.thead .meta{margin:0}
.tgrid .answer{font-size:14px;line-height:1.8;color:var(--mut);margin:8px 0 0}
.tgrid{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:0 24px;align-items:start}.tgrid>*{min-width:0}.tside .card:first-child{margin-top:0}
.tside{display:grid;grid-template-columns:minmax(0,1fr);gap:20px}.tside .card{margin:0}
@media (max-width:1000px){.tgrid{grid-template-columns:minmax(0,1fr)}.tside{margin:20px 0}}
@media (min-width:640px) and (max-width:1000px){.tside{grid-template-columns:1fr 1fr;align-items:start}}
.rec-s{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}.rec-n{display:grid;grid-template-columns:repeat(3,1fr);margin:0;padding:0 0 14px;border-bottom:1px solid var(--line);text-align:center}.rec-n div+div{border-left:1px solid var(--line)}
.rec-n dt{font-size:12px;color:var(--mut);white-space:nowrap}.rec-n dd{margin:0;font-size:22px;font-weight:700;line-height:1.4}.rec-n div:first-child dd{color:var(--acc)}
.rec h3{display:flex;justify-content:space-between;align-items:baseline;margin:14px 0 6px}.rec h3 small{font-size:12px;font-weight:400;color:var(--mut)}.rec-l{font-size:14px;font-weight:700}
.gside ul{list-style:none;margin:0;padding:0}.gside li+li{border-top:1px solid var(--line)}.gside li a{display:flex;gap:12px;align-items:center;padding:10px 0;color:var(--fg)}.gside li:last-child a{padding-bottom:0}.gside img{width:84px;height:62px;object-fit:cover;border-radius:8px;flex:none}
.gside li a:hover{text-decoration:none}.gside li a:hover b{color:var(--acc)}
.gside small{display:block;color:var(--mut);font-size:13px}.gside b{line-height:1.5}
.gcard{display:flex;align-items:center;justify-content:space-between;gap:10px;background:var(--acc-soft);border:1px solid var(--line);border-radius:16px;padding:16px 18px;color:var(--mut);font-size:14px}.gcard:hover{text-decoration:none;border-color:var(--acc)}.gcard small{display:block;color:var(--acc);font-weight:700;font-size:13px}.gcard b{display:block;color:var(--fg);font-size:20px;line-height:1.5}
.ccards{margin:32px 0}.ccards ul{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}
.ccards a:not(.shead a){display:block;height:100%;background:var(--panel);border:1px solid var(--line);border-radius:16px;overflow:hidden;color:var(--mut);font-size:14px;line-height:1.7}.ccards li a:hover{text-decoration:none;border-color:var(--acc)}
.ccards img{display:block;width:100%;height:170px;object-fit:cover}.ccards li span{display:block;padding:14px 18px 18px}.ccards small{display:block;color:var(--acc);font-weight:700;font-size:13px}.ccards b{display:block;color:var(--fg);font-size:18px;line-height:1.5;margin:2px 0 4px}
@media (max-width:720px){.ccards ul{grid-template-columns:1fr;gap:12px}.ccards li a{display:flex!important}.ccards img{width:112px;height:auto;flex:none}.ccards li span{padding:12px 14px}.ccards b{font-size:16px}}
#past{margin:32px 0}#past h2{margin-top:0}
/* レースページ */
.rcard{background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:22px 26px;margin:12px 0 20px;position:relative}
.rcard h1{margin:0 56px 6px 0}.rcard>.meta{font-size:15px;margin:0}.rcard .conf{margin-left:4px}.rcard>.fav{position:absolute;right:16px;top:16px;border:1px solid var(--line)}
.rcard .answer{margin:10px 0 0;font-size:15px;line-height:1.8;max-width:52em}
.rnos{margin:16px 0 0;padding:16px 0 0;border-top:1px solid var(--line);gap:8px;overflow-x:auto}.rnos a{flex:none;min-width:52px;min-height:42px;display:flex;align-items:center;justify-content:center;border:1px solid var(--line);border-radius:9px;margin:0;padding:0 8px;color:var(--acc);font-weight:700}
.rnos a.on{background:var(--acc);border-color:var(--acc);color:var(--on-acc)}.rnos a:hover:not(.on){background:var(--acc-soft)}
.rgrid{display:grid;grid-template-columns:minmax(0,1fr) 350px;grid-template-rows:auto 1fr;gap:20px 20px;align-items:start}.rgrid>*{min-width:0}.rgrid .card{margin:0}
.rside{grid-column:2;grid-row:1/3;display:grid;grid-template-columns:minmax(0,1fr);gap:20px}.rrest{grid-column:1;grid-row:2;display:grid;grid-template-columns:minmax(0,1fr);gap:20px}.rrest>*{min-width:0}
@media (max-width:1000px){.rgrid{grid-template-columns:minmax(0,1fr);grid-template-rows:none}.rside,.rrest{grid-column:auto;grid-row:auto}}
.mtop{background:none;border:0;padding:0;margin:0 0 12px}.mtop .marks{display:grid;gap:8px}.mtop .marks .m{padding:0;gap:14px}.marks b,.mtop .marks b{font-size:22px;min-width:1.2em;text-align:center}.mtop .marks span,.mtop .marks .m:first-child span{font-size:18px}
.marks .m:first-child b,.c-mk.k1{color:var(--hon)}.c-mk.k3,.marks .m:nth-child(3) b{color:var(--tan)}
.plain{background:var(--acc-soft);border:0}.sum{font-size:16px;font-weight:400}
.rside .bets li{background:var(--acc-soft);border:0;border-radius:10px;padding:10px 16px;font-size:18px;font-weight:700;flex:1 1 100%;display:flex;justify-content:space-between;align-items:baseline}
.rside .bets li.won{background:var(--hit-soft)}.rside .bets.ref li{background:none;border:1px dashed var(--line);font-size:14px;font-weight:400;padding:6px 12px}.rside .scroll.payw{max-width:none}
.rside .big{font-size:16px;line-height:1.7}
.hl{border:0}.hr{grid-template-columns:30px 36px minmax(0,1fr) 78px 76px 70px 52px;gap:2px 12px;align-items:center;padding:13px 8px;font-size:15px}
.hr.hd{background:var(--head-bg);border-bottom:1px solid var(--line)}.hr.hd .c-cm{display:none}.hr.hd .c-mk{font-size:12px;color:inherit}.hr .c-mk{order:-1;text-align:center}.hr>span:nth-child(n+4):not(.c-cm){text-align:center}
.hr .c-cm{grid-column:3/-1;color:var(--mut);padding-top:2px}.hr.mk{background:none}.hr.k1{background:var(--hon-bg)}.hr .c-nm b{font-size:16px}
.c-sc b{font-size:16px}.sbar{display:block;height:4px;border-radius:2px;background:var(--line);margin:3px 0;overflow:hidden}.sbar i{display:block;height:100%;background:var(--acc);border-radius:2px}
.tag.good,.tag.bad{margin-left:0;display:block}
.hsort button,.rtoc a{border-radius:9px}.hsort button[aria-pressed=true]{background:var(--acc);border-color:var(--acc);color:var(--on-acc)}
.rtoc{margin:0 0 16px}
@media (max-width:720px){.rcard{padding:16px 14px}.rcard>.fav{right:8px;top:8px}.rcard h1{font-size:22px;margin-right:44px}
.hr{grid-template-columns:26px 34px 1fr 1fr 1fr;grid-template-areas:"mk no nm nm fn" "mk no sc od vl" "cm cm cm cm cm";padding:12px 0;gap:6px 8px}.hr .c-cm{grid-column:auto;grid-area:cm}.hr .c-no,.hr .c-mk{align-self:start;padding-top:2px}
.hr>span:nth-child(n+4):not(.c-cm){text-align:left}.hr .c-fn{text-align:right!important}.hr.k1{margin:0 -14px;padding-left:14px;padding-right:14px}}
.favs{list-style:none;margin:0;padding:0}.favs li{display:flex;align-items:center;border-top:1px solid var(--line)}.favs li:first-child{border-top:0}.favs a{flex:1;padding:12px 0;color:var(--fg);font-weight:700}.favs small{display:block;color:var(--mut);font-weight:400}
.foot{border-top:1px solid var(--line);margin-top:32px}.foot .roi-badge{display:inline-block;border:0;padding:0;margin:0 0 6px;font-size:14px}
@media (prefers-reduced-motion:no-preference){.fslides>ul{scroll-behavior:smooth}}
"""

JS = r"""
(function(){
function ga(n,p){try{if(window.gtag)gtag('event',n,p||{})}catch(e){}}
/* 検索：虫めがねを押すと、その場に入力欄を出す（スクリプトが動かないときは検索ページへ） */
var sb=document.querySelector('.top .sopen'),sf=document.querySelector('.top .srch');
if(sb&&sf){sb.setAttribute('role','button');sb.setAttribute('aria-expanded','false');sb.addEventListener('click',function(e){if(e.metaKey||e.ctrlKey||e.shiftKey)return;e.preventDefault();
 var o=sf.classList.toggle('open');sb.setAttribute('aria-expanded',o?'true':'false');if(o)sf.querySelector('input').focus();});
 if(location.pathname==='/search/'){sf.classList.add('open');sb.setAttribute('aria-expanded','true');}}
/* 注目レース */
document.querySelectorAll('.fslides').forEach(function(s){var ul=s.querySelector('ul'),c=s.querySelector('.fs-ctl');if(!c)return;var d=c.querySelectorAll('i'),n=d.length;c.hidden=false;
 function cur(){return Math.min(n-1,Math.max(0,Math.round(ul.scrollLeft/ul.clientWidth)));}
 function paint(){var k=cur();d.forEach(function(x,i){x.classList.toggle('on',i===k)});}
 ul.addEventListener('scroll',paint,{passive:true});paint();
 c.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;ul.scrollTo({left:((cur()+ +b.dataset.go+n)%n)*ul.clientWidth});ga('feature_slide');});});
/* お気に入り */
var KEY='fav',SVG="<svg width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linejoin='round' aria-hidden='true'><path d='M6 3h12v18l-6-5-6 5z'/></svg>";
function load(){try{var v=JSON.parse(localStorage.getItem(KEY)||'[]');return Array.isArray(v)?v.filter(function(x){return x&&/^\/\d{4}\//.test(x.p)}):[]}catch(e){return []}}
function has(p){return load().some(function(x){return x.p===p})}
function count(){var n=load().length,h=document.querySelector('.favlink');if(!h)return;var b=h.querySelector('.favn');if(!b){b=document.createElement('span');b.className='favn';h.appendChild(b);}b.textContent=n;b.hidden=!n;b.style.display=n?'':'none';h.setAttribute('aria-label','お気に入り'+(n?'（'+n+'件）':''));}
function paintAll(){document.querySelectorAll('.fav[data-p]').forEach(function(b){var on=has(b.dataset.p);b.setAttribute('aria-pressed',on?'true':'false');b.title=on?'お気に入りから外す':'お気に入りに入れる';});count();}
function button(p,t){var b=document.createElement('button');b.type='button';b.className='fav';b.dataset.p=p;b.dataset.t=t;b.innerHTML=SVG;b.setAttribute('aria-label',t+'をお気に入りに入れる');return b;}
document.querySelectorAll('.rlist li:not(.soon)').forEach(function(li){var a=li.querySelector('a[href]'),m=a&&a.getAttribute('href').match(/^\/(\d{4})\/(\d\d)\/(\d\d)\//);if(!m)return;
 var v=li.querySelector('.rtime small'),n=li.querySelector('.rname');li.appendChild(button(a.getAttribute('href'),(+m[2])+'/'+(+m[3])+' '+(v?v.textContent.trim():'')+' '+(n?n.textContent.trim():'')));});
var rc=document.querySelector('.rcard[data-fav]');if(rc)rc.appendChild(button(rc.dataset.fav,rc.dataset.favt));
function toggle(p,t){var a=load(),on=!has(p);a=a.filter(function(x){return x.p!==p});if(on)a.unshift({p:p,t:t});try{localStorage.setItem(KEY,JSON.stringify(a.slice(0,200)))}catch(e){}ga('fav',{on:on});paintAll();list();}
document.addEventListener('click',function(e){var b=e.target.closest?e.target.closest('.fav[data-p]'):null;if(b)toggle(b.dataset.p,b.dataset.t);});
function list(){var el=document.getElementById('favlist');if(!el)return;var a=load();el.textContent='';
 if(!a.length){var q=document.createElement('p');q.textContent='まだありません。レースの一覧やレースページのしおりの印を押すと、ここに並びます。';el.appendChild(q);return;}
 var ul=document.createElement('ul');ul.className='favs';a.forEach(function(x){var li=document.createElement('li'),k=document.createElement('a');k.href=x.p;k.textContent=x.t||x.p;li.appendChild(k);li.appendChild(button(x.p,x.t||x.p));ul.appendChild(li);});el.appendChild(ul);}
list();paintAll();
/* 全レースの一覧：12件ずつ見せる。絞り込み・発走済みの表示を変えたら数え直す */
var STEP=12;
document.querySelectorAll('ul.paged').forEach(function(ul){var lim=STEP,box=document.createElement('div'),b=document.createElement('button'),s=document.createElement('span'),none=document.createElement('p');
 box.className='rpage';b.type='button';box.appendChild(b);box.appendChild(s);none.className='rnone';none.textContent='この条件のレースはありません。絞り込みを変えてください。';ul.after(none,box);
 function draw(){var a=[].filter.call(ul.children,function(li){return li.style.display!=='none'&&!(ul.classList.contains('fold')&&li.classList.contains('gone')&&!li.classList.contains('keep'));});
  a.forEach(function(li,i){li.classList.toggle('over',i>=lim)});var rest=a.length-lim;none.hidden=a.length>0;box.style.display=rest>0?'':'none';b.textContent='さらに'+Math.min(STEP,rest)+'件を表示';s.textContent=Math.min(lim,a.length)+' / '+a.length+'件';}
 b.addEventListener('click',function(){lim+=STEP;draw();ga('races_more',{shown:lim});});
 var r=ul.closest('.rbox');if(r)r.addEventListener('click',function(e){if(e.target.closest('.filters button')){lim=STEP;draw();}else if(e.target.closest('.toggle-gone'))draw();});
 var nx=ul.querySelector('li.next');if(nx){var v=[].filter.call(ul.children,function(li){return li.offsetParent});var i=v.indexOf(nx);if(i>=lim)lim=Math.ceil((i+1)/STEP)*STEP;}
 setTimeout(draw,0);});
document.querySelectorAll('.fbox').forEach(function(f){function p(){var on=f.querySelector('button.on');f.classList.toggle('act',!!on&&on.dataset.conf!=='all');}p();if(f.classList.contains('act'))f.open=true;f.addEventListener('click',function(){setTimeout(p,0)});});
var on=document.querySelector('.rnos a.on');if(on)on.parentNode.scrollLeft=on.offsetLeft-on.parentNode.clientWidth/2;
})();
"""
