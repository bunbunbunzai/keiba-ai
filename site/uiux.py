"""見やすさ・使いやすさの部品（2026-12-13〜）：フッターのリンクの分け方、用語をその場で説明する吹き出し、そのスタイル。

設計：docs/superpowers/specs/2026-12-13-uiux-design.md
"""
from __future__ import annotations

import html


def footer_links(groups: list[tuple[str, list[tuple[str, str] | None]]]) -> str:
    """フッターのリンクを、見出しつきのまとまりに分けて出す。groups は (見出し, [(リンク先, 名前) か None])。
    None（その機能を出していないとき）は飛ばし、空になったまとまりは見出しごと出さない。"""
    cols = []
    for head, items in groups:
        lis = "".join(f"<li><a href='{html.escape(h, quote=True)}'>{html.escape(t)}</a></li>" for h, t in (x for x in items if x))
        if lis:
            cols.append(f"<div><h2>{html.escape(head)}</h2><ul>{lis}</ul></div>")
    return f"<nav class='fnav' aria-label='サイト内のページ'>{''.join(cols)}</nav>" if cols else ""


def tip_text(desc: str, limit: int = 110) -> str:
    """用語の吹き出しに出す文：説明の最初の文（。まで）。長すぎるときは limit 字で切って「…」。文の途中で切れないようにする。"""
    d = " ".join(str(desc).split())
    first = d.split("。")[0] + ("。" if "。" in d else "")
    return first if len(first) <= limit else d[:limit].rstrip("、") + "…"


CSS = """
.tiles.one{display:block;margin:10px 0 14px}
.tiles.one a.main{display:flex;gap:10px;align-items:baseline;justify-content:space-between;border:1px solid var(--acc);border-top:1px solid var(--acc);background:var(--acc);padding:12px 14px;min-height:48px;box-sizing:border-box}
.tiles.one a.main b{color:var(--on-acc);font-size:16px}.tiles.one a.main small{color:var(--on-acc);opacity:.9;margin:0;text-align:right}
.tiles.one a.main:hover{filter:brightness(1.08);text-decoration:none}
.tiles.one .sub{display:flex;flex-wrap:wrap;gap:0 18px;margin-top:4px}
.tiles.one .sub a{display:inline-block;border:0;background:none;padding:9px 0;min-height:0;text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}
.tiles.one .sub a b{display:inline;font-size:14px;font-weight:400}
@media (min-width:561px){.tiles.one{display:flex;flex-wrap:wrap;align-items:center;gap:6px 22px}.tiles.one a.main{flex:0 1 380px}.tiles.one .sub{margin:0}}
details.gmore{margin:0;border-top:1px solid var(--line)}details.gmore>summary{padding:11px 12px;font-size:14px}
details.gmore[open]>summary{color:var(--mut)}
p.legend{margin:18px 0 0;scroll-margin-top:12px}
.term[data-tip]{cursor:help}
.tip{display:block;margin:6px 0 8px;padding:8px 10px;border:1px solid var(--acc);border-left-width:3px;background:var(--panel);color:var(--fg);font-size:13px;font-weight:400;line-height:1.7;text-align:left;white-space:normal;max-width:34em}
.tip a{margin-left:8px;white-space:nowrap}
.fnav{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px 16px;margin:16px 0 10px;padding-top:14px;border-top:1px solid var(--line)}
.fnav h2{font-size:12px;font-weight:700;color:var(--mut);margin:0 0 2px;padding:0;border:0;letter-spacing:.06em}
.fnav ul{list-style:none;margin:0;padding:0}.fnav li{margin:0}
.fnav a{display:block;padding:7px 0;min-height:32px;box-sizing:border-box;color:var(--fg);font-size:13px;line-height:1.4;text-decoration:none}
.fnav a:hover{color:var(--acc);text-decoration:underline}
@media (min-width:721px){.fnav{grid-template-columns:repeat(4,minmax(0,1fr))}}
@media (max-width:420px){header.top nav{gap:0;font-size:13.5px}header.top nav a{padding-left:6px;padding-right:6px}}
@media (max-width:720px){.scroll table.ent.fit td.nm{white-space:normal}.scroll table.ent.fit td,.scroll table.ent.fit th{padding:6px 5px}.scroll table.ent.fit th{white-space:nowrap}}
"""

# 用語（.term）：押すと、その場に短い説明を出す。スクリプトが動かないときは、今までどおり用語集へのリンク。
# 修飾キーつき・中クリック（新しいタブで開く操作）は、そのまま通す。
JS = r"""
(function(){var open=null;
function close(){if(!open)return;var t=open;open=null;if(t.tip)t.tip.remove();t.a.setAttribute('aria-expanded','false');t.a.removeAttribute('aria-describedby');}
document.addEventListener('click',function(e){
 var a=e.target&&e.target.closest?e.target.closest('.term[data-tip]'):null;
 if(!a){if(open&&!(e.target.closest&&e.target.closest('.tip')))close();return;}
 if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||e.button)return;
 e.preventDefault();
 if(open&&open.a===a){close();return;}
 close();
 var tip=document.createElement('span');tip.className='tip';tip.setAttribute('role','tooltip');tip.id='tip'+Date.now();
 tip.appendChild(document.createTextNode(a.dataset.tip));
 var m=document.createElement('a');m.href=a.getAttribute('href');m.textContent='用語集でくわしく';tip.appendChild(m);
 var host=a.closest('p,li,td,th,div,section')||a.parentNode;
 if(host&&/^(P|LI|TD|TH)$/.test(host.tagName))host.appendChild(tip);else a.parentNode.insertBefore(tip,a.nextSibling);
 a.setAttribute('aria-expanded','true');a.setAttribute('aria-describedby',tip.id);open={a:a,tip:tip};
 try{if(window.gtag)gtag('event','term_tip',{term:(a.getAttribute('href')||'').split('#')[1]||''});}catch(x){}
});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&open){var a=open.a;close();a.focus();}});
})();
"""


# ---------- 特集への案内の小窓（2026-12-21〜） ----------
# 有馬記念などの見せたいページへ、ほかのページから誘う。逆に、有馬記念のページからは、次の特集（ホープフルS・東京大賞典など）へ誘う。
# 画面をふさぐ大きな窓は使わない（Googleは、読みに来た人の本文を隠す窓を嫌う。また、11月の「はじめての方へ」の帯は
# 129回出て押した人0人、下に出した1問アンケートも174回で3件だった）。ページの半分まで読んだ人にだけ、左下に小さく1回出す。
PROMO_SKIP = ("/", "/privacy/", "/contact/", "/operator/", "/search/", "/thanks/")


def promo_pick(path: str, items: list[dict], n: int = 3) -> list[dict]:
    """そのページで案内する先（最大 n 件）。items は {href, head, sub, skip}（skip はそのページ自身とみなすパスの頭。
    有馬記念の特集なら /column/arima2026- とレースのページ）。いま見ているページと同じ特集は外す。"""
    if path in PROMO_SKIP:
        return []
    out, seen = [], set()
    for it in items:
        if it["href"] in seen or path == it["href"] or any(s and path.startswith(s) for s in it.get("skip") or ()):
            continue
        seen.add(it["href"])
        out.append(it)
    return out[:n]


def promo_box(path: str, items: list[dict]) -> str:
    """案内の小窓の HTML（最初は hidden。出すのは JS）。案内する先が無ければ空。リンクは next_step（from=popup）で数える。"""
    pick = promo_pick(path, items)
    if not pick:
        return ""
    e = lambda s: html.escape(str(s), quote=True)
    m, rest = pick[0], pick[1:]
    subs = "".join(f"<li><a href='{e(x['href'])}' data-ns='popup' data-ns-to='{e(x.get('to') or 'sub')}'>{e(x['head'])}</a></li>" for x in rest)
    return (f"<aside class='promo' hidden aria-label='注目のページ' data-key='{e(m['href'])}'>"
            f"<button type='button' class='px' aria-label='閉じる'>×</button>"
            f"<p class='pk'>{e(m.get('kicker') or '注目')}</p>"
            f"<a class='pm' href='{e(m['href'])}' data-ns='popup' data-ns-to='{e(m.get('to') or 'main')}'><b>{e(m['head'])}</b>"
            + (f"<small>{e(m['sub'])}</small>" if m.get("sub") else "") + "</a>"
            + (f"<ul>{subs}</ul>" if subs else "") + "</aside>")


PROMO_CSS = """
.promo{position:fixed;left:12px;bottom:12px;z-index:55;width:340px;max-width:calc(100vw - 24px);box-sizing:border-box;background:var(--bg);color:var(--fg);border:1px solid var(--acc);border-left-width:4px;box-shadow:0 6px 20px rgba(0,0,0,.18);padding:10px 34px 10px 12px;font-size:13px;line-height:1.5;transform:translateY(130%);transition:transform .25s ease-out}
.promo.on{transform:none}
.promo .pk{margin:0 0 2px;font-size:11px;font-weight:700;color:var(--acc);letter-spacing:.06em}
.promo a.pm{display:block;color:var(--fg);text-decoration:none;padding:2px 0 4px}.promo a.pm b{display:block;font-size:15px;color:var(--acc);text-decoration:underline;text-underline-offset:3px}
.promo a.pm small{display:block;color:var(--mut);font-size:12px;margin-top:2px}
.promo ul{list-style:none;margin:4px 0 0;padding:6px 0 0;border-top:1px solid var(--line)}.promo li{margin:0}
.promo li a{display:block;padding:5px 0;font-size:13px}
.promo .px{position:absolute;top:4px;right:4px;width:30px;height:30px;border:0;background:none;color:var(--mut);font-size:18px;line-height:1;cursor:pointer}
@media (max-width:560px){.promo{left:8px;right:62px;width:auto;max-width:none;bottom:8px;padding:8px 32px 8px 10px}body:has(.zkfab) .promo{right:88px}.promo ul,.promo a.pm small{display:none}}
@media (prefers-reduced-motion:reduce){.promo{transition:none}}
@media print{.promo{display:none!important}}
"""

# 出す条件：ページの半分まで読んだ（短いページは20秒いた）、開いてから6秒以上。1回の訪問で1回だけ。
# ×で閉じた案内先は3日出さない。押した案内先はもう出さない。全頭くんの案内・質問の窓が開いているときは出さない。
PROMO_JS = r"""
(function(){var b=document.querySelector('aside.promo');if(!b)return;
function ga(n,p){try{if(window.gtag)gtag('event',n,p||{})}catch(e){}}
function g(k){try{return localStorage.getItem(k)}catch(e){return null}}function s(k,v){try{localStorage.setItem(k,v)}catch(e){}}
var key=b.dataset.key,t0=Date.now(),done=false;
try{if(sessionStorage.getItem('promo'))return;}catch(e){}
if(g('promo-c:'+key))return;var x=+g('promo-x:'+key)||0;if(Date.now()-x<3*864e5)return;
function busy(){return document.querySelector('.zkw-bg,.askpop.open');}
function show(){if(done||busy())return;done=true;try{sessionStorage.setItem('promo','1')}catch(e){}
 b.hidden=false;requestAnimationFrame(function(){requestAnimationFrame(function(){b.classList.add('on');});});ga('promo_show',{to:key});
 window.removeEventListener('scroll',chk);}
function chk(){if(done||Date.now()-t0<6000)return;var h=document.documentElement,max=h.scrollHeight-innerHeight;
 if(max<innerHeight*.5||(window.scrollY||h.scrollTop)>=max*.5)show();}
window.addEventListener('scroll',chk,{passive:true});
setTimeout(function(){var h=document.documentElement;if(h.scrollHeight-innerHeight<innerHeight*.5)show();else chk();},20000);
b.querySelector('.px').addEventListener('click',function(){s('promo-x:'+key,String(Date.now()));b.classList.remove('on');setTimeout(function(){b.hidden=true;},260);ga('promo_close',{to:key});});
b.querySelectorAll('a').forEach(function(a){a.addEventListener('click',function(){s('promo-c:'+a.getAttribute('href'),'1');});});
})();
"""
