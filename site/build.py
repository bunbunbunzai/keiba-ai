"""サイト生成：predictions/・data/races/・data/results/ から静的HTMLを _site/ に書き出す。

URL 構成
  /                         今日の予想（次に発走するレースを強調、場ごとに切り替え）
  /YYYY/MM/DD/              日付別の予想一覧（アーカイブ）
  /YYYY/MM/DD/<場>/<NN>r/   レースページ
  /results/                 成績
  /about/  /operator/  /privacy/
  旧URL /races/<日付>/<id>.html は新URLへ転送する

使い方: python site/build.py
"""
from __future__ import annotations

import contextlib
import csv
import os
import html
import json
import re
import shutil
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import column
import racesim
from imgutil import webp_variants
import league
import versus
from urllib.parse import quote
import extra
import og
import strategy
import review
import horses
import monthly
import weekly
import glossdata
import sitekit
import keisan
import design  # 見た目の統一と、トップ・レースページの部品（2026-12-24〜）
import uiux  # 見やすさ・使いやすさの部品（フッターの分け方・用語の吹き出し。2026-12-13〜）
import jitsuryoku  # AI予想の実力と限界・重賞の成績の数字（2026-12-11〜）
import tokui  # AIの得意・不得意（2026-12-25〜）
import ippen as IPPEN  # scraper/（strategy が sys.path に入れる）

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(os.environ.get("SITE_OUT") or ROOT / "_site")  # 出力先。SITE_OUT で変えられる（試しのビルドやテストでリポジトリの中に作らないため）
SITE_NAME = "競馬全頭ログ"
X_URL = "https://x.com/zentou_log"
X_FOLLOW_URL = "https://x.com/intent/follow?screen_name=zentou_log"  # 開くとフォローの確認が出る
IG_URL = "https://www.instagram.com/zentou_log/"
OFUSE_URL = "https://ofuse.me/zentou_log"
# にほんブログ村（競馬予想）のランキング。このリンクが押されると順位のポイントになる（2026-12-13 登録。p_cid はこのサイトの番号）
BLOGMURA_URL = "https://horserace.blogmura.com/keiba_yosou/ranking/in?p_cid=11221381"
# 人気ブログランキング（blog.with2.net、競馬）。同じく、このリンクが押されると順位のポイントになる（2026-12-13 登録。id はこのサイトの番号）
WITH2_URL = "https://blog.with2.net/link/?id=2144070"
CONTACT_MAIL = "keibalog.kouho@gmail.com"
GA_ID = "G-MFLTSL1RVP"
ADSENSE_PUB = "ca-pub-2715397557499691"
ADSENSE_TAG = f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={ADSENSE_PUB}" crossorigin="anonymous"></script>'
# i-mobile（アドネットワーク。2026-12-20〜）。管理画面のサイト「全頭競馬ログ」はプラットフォームが PC なので、
# 規約上スマホには出せない（別のプラットフォームでタグを使うのは禁止）。広い画面でマウス操作の端末のときだけ読み込む。
# 置き場所は本文の下の1か所（スポット「記事下_ビッグバナー」728x90。12/21 に 300x250 の「記事下_レクタングル」から替えた：PCの幅で小さく見えたため）。AdSense と同じく、検索に載せないページには置かない。
IMOBILE = {"pid": 85801, "mid": 598783, "asid": 1958770, "el": "im-c2a625a3fd7e4529af4a9e98fb455a5d"}
IMOBILE_JS = "https://imp-adedge.i-mobile.co.jp/script/v1/spot.js?20220104"
IMOBILE_PC = "(min-width:1024px) and (hover:hover) and (pointer:fine)"


def imobile_slot() -> str:
    """本文の下の i-mobile の枠。PC 以外では枠ごと出さない（hidden のまま、スクリプトも読まない）。"""
    m = IMOBILE
    push = (f'{{pid:{m["pid"]},mid:{m["mid"]},asid:{m["asid"]},type:"banner",display:"inline",elementid:"{m["el"]}"}}')
    return (f'<aside class="imad" hidden aria-label="広告"><span class="pr">PR</span><div id="{m["el"]}"></div></aside>'
            f'<script>if(window.matchMedia&&matchMedia("{IMOBILE_PC}").matches){{'
            f'document.currentScript.previousElementSibling.hidden=false;'
            f'var s=document.createElement("script");s.async=true;s.src="{IMOBILE_JS}";document.head.appendChild(s);'
            f'(window.adsbyimobile=window.adsbyimobile||[]).push({push})}}</script>')


# GA4 の計測。数字に混ざっていたものを外す（2026-11-20。28日分のうち約3割が機械的なアクセス、閲覧数の約半分が運営側の確認だった）
# - 自動操作のブラウザ（navigator.webdriver）、端末の種類を名乗らないもの、今は使われていない端末名を名乗るもの、
#   10年以上前の版のブラウザ（Chrome・Firefox 80より前、Safari 12より前、旧Edge、IE）、800×600の画面は計測しない
#   （米国のデータセンターから英語の環境で1ページだけ開くアクセスが約3割あり、その多くがこの形だった。
#    日本語の環境でも Chrome 109〜110 の人はいるので、版の線引きはそれより十分古いところにする）
# - 運営者の端末は、一度 https://www.ai-keiba-log.com/?zk_internal=1 を開くと、以後 traffic_type=internal を付けて送る
#   （GA4 の「内部トラフィック」データフィルタで外せる。?zk_internal=0 で解除）
GA_TAG = ("<script>(function(){var w=window,n=navigator,ua=n.userAgent||'';"
          "var sc=w.screen||{},v=/(?:Chrome|CriOS|Firefox|FxiOS)\\/(\\d+)/.exec(ua),sv=/Version\\/(\\d+)[.\\d]* (?:Mobile\\/\\S+ )?Safari/.exec(ua);"
          "if(n.webdriver||!/Windows|Mac OS X|Macintosh|Android|iPhone|iPad|iPod|Linux|CrOS/.test(ua)||!/AppleWebKit|Gecko\\//.test(ua)"
          "||/HeadlessChrome|PhantomJS|Konqueror|PalmOS|Blazer|NetFront|SymbianOS|Series ?60|SeaMonkey|MSIE |Trident\\/|Edge\\/1\\d\\.|\\((Mobile|Tablet); rv:/i.test(ua)"
          "||(v&&+v[1]<80)||(sv&&+sv[1]<12)||(sc.width===800&&sc.height===600)){w.gtag=function(){};return;}"
          "var it=false;try{var q=/[?&]zk_internal=([01])/.exec(location.search);if(q){if(q[1]==='1')localStorage.setItem('zk_internal','1');else localStorage.removeItem('zk_internal');}"
          "it=localStorage.getItem('zk_internal')==='1';}catch(e){}"
          "w.dataLayer=w.dataLayer||[];w.gtag=function(){dataLayer.push(arguments);};gtag('js',new Date());"
          f"gtag('config','{GA_ID}',it?{{traffic_type:'internal'}}:{{}});"
          f"var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id={GA_ID}';document.head.appendChild(s);"
          "})();</script>")
SITE_SUB = "中央・地方の全レースを毎日予想。外れも含めて、全部記録する。"
DOMAIN = "www.ai-keiba-log.com"
BASE_URL = f"https://{DOMAIN}"
REPO = "https://github.com/bunbunbunzai/keiba-ai"
JST = timezone(timedelta(hours=9))
MARKS = ["◎", "〇", "▲", "△", "☆"]
# アフィリエイト（TGアフィリエイト・楽天競馬）。リンクIDはTG管理画面で発行したもの
AFF_RAKUTEN = "https://ad2.trafficgate.net/t/r/{id}/1958/319633_399587"
AFF_RAKUTEN_IMG = "https://srv2.trafficgate.net/t/b/{id}/1958/319633_399587"


ASK_URL = __import__("os").environ.get("ASK_URL", "").rstrip("/")  # 「AIに質問」の Workers のURL（空なら機能を出さない）
LEAGUE_URL = versus.resolve_url(os.environ.get("LEAGUE_URL"))  # 「AI vs あなた」月間ランキング（とオーナーズリーグ）のAPI。off・空なら何も作らない
VS_PUBLIC = os.environ.get("VS_PUBLIC") == "1"  # 月間ランキングを一般公開するか（それまでは noindex・プレビューのコードを入れた人だけ）
VS_FOOT = '<a href="/vs/">AI vs あなた ランキング</a>\u3000' if LEAGUE_URL and VS_PUBLIC else ""
LEAGUE_OWNERS = os.environ.get("LEAGUE_OWNERS") == "1"  # オーナーズリーグ（仮想馬）の画面も作るか。いまは出さない
AFF_SAIKYO_URL = "https://px.a8.net/svt/ejp?a8mat=4BE9CR+9T22IA+47AY+601S1"
AFF_SAIKYO_IMG = "https://www20.a8.net/svt/bgt?aid=261005787593&wid=001&eno=01&mid=s00000019609001008000&mc=1"
AFF_SAIKYO_PX = "https://www10.a8.net/0.gif?a8mat=4BE9CR+9T22IA+47AY+601S1"
AFF_SAIKYO_TXT_URL = "https://px.a8.net/svt/ejp?a8mat=4BE9CR+9T22IA+47AY+61Z82"
AFF_SAIKYO_TXT_PX = "https://www14.a8.net/0.gif?a8mat=4BE9CR+9T22IA+47AY+61Z82"
# 日本旅行「赤い風船」（アクセストレード。2026-12-13 提携）。リンクコードは管理画面のものをそのまま使う（アクセストレードは改変禁止。文言も素材のまま）
AFF_NTA_YADO = ('<a href="https://h.accesstrade.net/sp/cc?rk=0100pqw800p1zg" rel="nofollow" referrerpolicy="no-referrer-when-downgrade">宿泊予約 赤い風船'
                '<img src="https://h.accesstrade.net/sp/rr?rk=0100pqw800p1zg" width="1" height="1" border="0" alt=""></a>')
AFF_NTA_JR = ('<a href="https://h.accesstrade.net/sp/cc?rk=0100ocb900p1zg" rel="nofollow" referrerpolicy="no-referrer-when-downgrade">セットでお得！日本旅行の「新幹線+宿泊」セットプラン'
              '<img src="https://h.accesstrade.net/sp/rr?rk=0100ocb900p1zg" width="1" height="1" border="0" alt=""></a>')


# 押しやすさ：小さな文字リンク（パンくず・フッター・出典の一覧）に、指で押せる高さを持たせる
EXTRA_CSS = """
.imad{margin:24px auto 8px;text-align:center;min-height:90px}.imad .pr{display:inline-block;margin:0 0 4px}
.crumb a,.foot .sitemap-links a,.card ul.meta li a{display:inline-block;padding:5px 0;min-height:24px}
.foot .sitemap-links a{padding:6px 2px}.card ul.meta li{margin:2px 0}
.rtoc{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 0;padding:0;list-style:none}.rtoc a{display:inline-block;border:1px solid var(--line);background:var(--panel);color:var(--fg);padding:6px 10px;font-size:13px;border-radius:6px;text-decoration:none}
.hsort{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 8px}.hsort button{border:1px solid var(--line);background:var(--panel);color:var(--fg);padding:6px 10px;font:inherit;font-size:13px;border-radius:6px;cursor:pointer}.hsort button[aria-pressed=true]{background:var(--acc);color:var(--on-acc);border-color:var(--acc)}
details.more{margin:6px 0 4px}details.more>summary{cursor:pointer;color:var(--acc);padding:8px 0;font-size:14px}
.colnav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}.colnav a{display:inline-block;border:1px solid var(--line);background:var(--panel);color:var(--fg);padding:6px 10px;font-size:13px;border-radius:6px;text-decoration:none}
details.colgrp>summary{cursor:pointer;font-weight:700;padding:10px 0;font-size:17px}details.colgrp{border-top:1px solid var(--line);margin-top:14px}
.races li.soon a{cursor:default;color:var(--mut)}.races li.soon a:hover{background:none}.races li.soon .rname{color:var(--fg)}
.vlinks a{display:inline-block;padding:5px 0;margin-right:14px}
table.pay{max-width:520px}.scroll table.pay td:first-child,.scroll table.pay th:first-child{position:static;box-shadow:none;min-width:0;max-width:none}table.pay td.num{text-align:right}table.pay th[rowspan]{vertical-align:middle;border-right:1px solid var(--line)}
table.pay tr.won td{background:var(--hit-soft);color:var(--hit);font-weight:700}table.pay small{display:inline-block;margin-left:8px;padding:0 5px;border:1px solid var(--hit);border-radius:6px;font-size:11px;font-weight:700}
"""


# レースページ：ページ内の目次（各欄へ飛ぶ）と、全頭評価の並べ替え（馬番順／評価点順／印のある馬だけ）
EXTRA_JS = r"""
(function(){var hl=document.querySelector('main ul.hl');if(!hl)return;
function ga(n,p){try{if(window.gtag)gtag('event',n,p||{})}catch(e){}}
var ans=document.querySelector('main .rcard'),hs=[].slice.call(document.querySelectorAll('main section.card>h2:not(.zkh)'));
if(ans&&hs.length>3){var ul=document.createElement('ul');ul.className='rtoc';ul.setAttribute('aria-label','このページの目次');
 hs.forEach(function(h,i){var c=h.cloneNode(true);[].forEach.call(c.querySelectorAll('small,.tag,span'),function(x){x.remove();});var t=c.textContent.trim();if(!t)return;if(!h.id)h.id='s'+i;
  var li=document.createElement('li'),a=document.createElement('a');a.href='#'+h.id;a.textContent=t;a.addEventListener('click',function(){ga('race_toc',{to:t});});li.appendChild(a);ul.appendChild(li);});
 ans.parentNode.insertBefore(ul,ans.nextSibling);}
var rows=[].slice.call(hl.querySelectorAll('li.hr:not(.hd)'));if(rows.length<6)return;
rows.forEach(function(r,i){r.dataset.i=i;r.dataset.sc=parseFloat((r.querySelector('.c-sc')||{}).textContent)||0;r.dataset.mk=((r.querySelector('.c-mk')||{}).textContent||'').trim()?'1':'';});
var bar=document.createElement('div');bar.className='hsort';bar.setAttribute('role','group');bar.setAttribute('aria-label','全頭評価の並べ方');
var mode='no',only=false;
function apply(){var a=rows.slice().sort(function(x,y){return mode==='sc'?(y.dataset.sc-x.dataset.sc)||(x.dataset.i-y.dataset.i):x.dataset.i-y.dataset.i;});
 a.forEach(function(r){r.hidden=only&&!r.dataset.mk;hl.appendChild(r);});
 [].forEach.call(bar.children,function(b){b.setAttribute('aria-pressed',b.dataset.k==='only'?String(only):String(b.dataset.k===mode));});}
[['no','馬番順'],['sc','評価点順'],['only','印のある馬だけ']].forEach(function(x){var b=document.createElement('button');b.type='button';b.dataset.k=x[0];b.textContent=x[1];
 b.onclick=function(){if(x[0]==='only')only=!only;else mode=x[0];apply();ga('race_sort',{mode:mode,only:only});};bar.appendChild(b);});
hl.parentNode.insertBefore(bar,hl);apply();
})();
"""


SUPERSEDED = {
    "mile-kako10nen": "mile-championship-kako-kekka", "mile-ninki-waku": "mile-championship-ninki-waku", "mile-nenrei-kishu": "mile-championship-nenrei-kishu",
    "jc-kako10nen": "japan-cup-kako-kekka", "jc-ninki-haitou": "japan-cup-ninki-waku", "jc-waku": "japan-cup-ninki-waku",
    "jc-nenrei-seibetsu": "japan-cup-nenrei-kishu", "jc-kishu": "japan-cup-nenrei-kishu",
    "champions-cup-kako10nen": "champions-cup-kako-kekka", "arima-kinen-kako10nen": "arima-kinen-kako-kekka",
}


def x_follow(where: str) -> str:
    """X のフォローの案内（1行の帯）。押された場所を next_step で数える（where：race・column・share）。2026-12-24"""
    return (f"<p class='xfollow'><span><b>G1のAI予想と結果をXで出しています。</b>外れた予想も消しません。</span>"
            f"<a href='{X_FOLLOW_URL}' target='_blank' rel='noopener' data-ns='xfollow' data-ns-to='{where}'>Xでフォロー</a></p>")


def share_links(url: str, text: str, tags: str = "競馬全頭ログ") -> str:
    """X・LINE の共有ボタン（レースページ以外：コラム・重賞ページ用）。"""
    return (f"<div class='share'><a href='https://twitter.com/intent/tweet?text={quote(text[:110])}&url={quote(url)}&hashtags={quote(tags)}' target='_blank' rel='noopener'>Xでシェア</a>"
            f"<a href='https://social-plugins.line.me/lineit/share?url={quote(url)}' target='_blank' rel='noopener'>LINEで送る</a></div>")


def aff_saikyo() -> str:
    """競馬最強の法則WEB（A8）：コラム末尾用。人間の予想家と比べたい人向けの文脈で置く。"""
    return (f"<div class='aff affbox saikyo'><span class='pr'>PR</span><p>AIの予想と人間の予想家の見解を比べたい人には、競馬雑誌「競馬最強の法則」の予想情報サイト"
            f"<a href='{AFF_SAIKYO_TXT_URL}' target='_blank' rel='nofollow sponsored noopener' data-aff='saikyo-web'>競馬最強の法則WEB</a>（無料会員登録あり）がある。"
            f"AI予想を読むときの比較材料として使ってほしい。</p>"
            f"<a href='{AFF_SAIKYO_URL}' target='_blank' rel='nofollow sponsored noopener' data-aff='saikyo-web-banner'><img src='{AFF_SAIKYO_IMG}' alt='競馬最強の法則WEB' width='300' height='250' loading='lazy'></a>"
            f"<img src='{AFF_SAIKYO_PX}' alt='' width='1' height='1' style='position:absolute;width:1px;height:1px'>"
            f"<img src='{AFF_SAIKYO_TXT_PX}' alt='' width='1' height='1' style='position:absolute;width:1px;height:1px'></div>")


def aff_rakuten_banner(wide: bool = True) -> str:
    """楽天競馬の公式バナー（TGアフィリエイトの管理画面のもの。2026-11-25）。wide：468x60（ID 37。スマホでは幅に合わせて縮む）、
    False：310x60（ID 67。スマホの幅にそのまま入る。レースページの買い目の下）。728x90（ID 70）はスマホで縮むと字が読めないのでスマホでは使わない。
    PCでは小さく見えるので、画面の幅で出し分ける（2026-11-25）：wide は PC 728x90（ID 70）／スマホ 468x60、wide=False は PC 468x60／スマホ 310x60。
    リンク先のIDをバナーごとに合わせるため、2つ並べて片方を隠す（隠れた側の画像は loading=lazy で読み込まれない）。"""
    # 枠の端から端まで広げる（2026-11-25。元の大きさのままだと、PCでは枠の左に寄って小さく見えた）。縦横の比は変えない
    def one(i, w, h, cls):
        return (f"<a class='affbn {cls}' href='{AFF_RAKUTEN.format(id=i)}' target='_blank' rel='nofollow sponsored noopener' data-aff='rakuten-keiba-banner'>"
                f"<img src='{AFF_RAKUTEN_IMG.format(id=i)}' alt='楽天競馬 エントリーと新規会員登録で1,000円分' width='{w}' height='{h}' style='width:100%;height:auto' loading='lazy'></a>")
    # スマホはどちらも 310x60（468x60 を縮めると字が小さくなるので、縮めずに収まる大きさにする）
    return (one(70, 728, 90, "pc") if wide else one(37, 468, 60, "pc")) + one(67, 310, 60, "sp")


def aff_rakuten(kind: str = "race", banner: bool = True) -> str:
    """楽天競馬への導線。race：買い目の下、venue：場ページ、column：コラム末尾。
    2026-11-25：1行の文だけでは気づかれていなかった（10/27〜11/22でクリック1回）ので、馬券を買う場面のページには公式バナーを足した。
    banner=False：結果が出たあとのレースページ（もう買えないので、文の1行だけにする）。"""
    a = f"<a href='{AFF_RAKUTEN.format(id=14)}' target='_blank' rel='nofollow sponsored noopener' data-aff='rakuten-keiba'>楽天競馬</a>"
    if kind == "race":
        if not banner:
            return f"<p class='aff'><span class='pr'>PR</span>地方競馬の馬券は{a}で買える。全場に対応、登録無料、馬券購入で楽天ポイントが貯まる。</p>"
        return (f"<div class='aff affbox affrace'><span class='pr'>PR</span><p>この買い目は{a}で買える。地方競馬全場に対応、登録無料、馬券購入で楽天ポイントが貯まる。</p>"
                f"{aff_rakuten_banner()}</div>")
    if kind == "venue":
        return (f"<div class='aff affbox'><span class='pr'>PR</span><p>この場の馬券は{a}（地方競馬全場・登録無料）でネット購入できる。</p>{aff_rakuten_banner()}</div>")
    return (f"<div class='aff affbox'><span class='pr'>PR</span><p>地方競馬の馬券をネットで買うなら{a}。全15場（ばんえい含む）に対応し、登録無料。楽天銀行なら入出金が即時で、購入額に応じて楽天ポイントが貯まる。</p>"
            f"{aff_rakuten_banner()}</div>")
# 特P（駐車場の予約。A8.net、2026-12-13 提携・素材ID 016）。リンクコードは管理画面のもの
AFF_TOKUP = ('<a href="https://px.a8.net/svt/ejp?a8mat=4BIPQ3+E1H1DE+43U8+C03K2" rel="nofollow">パーキング予約なら特P（とくぴー）</a>'
             '<img border="0" width="1" height="1" src="https://www16.a8.net/0.gif?a8mat=4BIPQ3+E1H1DE+43U8+C03K2" alt="">')


def aff_travel(venue: str = "") -> str:
    """競馬場へ現地で観に行く人向けの宿・新幹線＋宿（日本旅行）と駐車場の予約（特P）の案内（2026-12-13）。競馬場ページ・G1の特集まとめ・競馬場観戦ガイドに置く。
    venue：競馬場の名前（「中山」など）。空なら場を名指ししない文にする。クリックの計測は外側の data-aff で取る（リンクコードには手を入れない）。"""
    where = f"{venue}競馬場へ" if venue else "競馬場へ"
    return (f"<div class='aff affbox afftravel'><span class='pr'>PR</span><p>{where}遠くから観に行くなら、宿と、新幹線と宿のセットは日本旅行で予約できる。</p>"
            f"<p class='afftx'><span data-aff='nta-yado'>{AFF_NTA_YADO}</span><span data-aff='nta-jr'>{AFF_NTA_JR}</span></p>"
            f"<p>車で行くなら、駐車場の予約サービスで、近くの駐車場を前もって探して予約できる。</p>"
            f"<p class='afftx'><span data-aff='tokup'>{AFF_TOKUP}</span></p></div>")


def aff_line(kind: str = "jra") -> str:
    """重賞ページ・特集まとめ・用語集に置く1行のPR（2026-11-24。それまでは地方のレースページと一部のコラムにしか無く、人が来るページに導線が無かった）。
    jra：中央の重賞（競馬最強の法則WEB）、nar：地方の重賞（楽天競馬）、gloss：用語集（楽天競馬）。"""
    if kind == "jra":
        return (f"<p class='aff'><span class='pr'>PR</span>AIの予想と、人間の予想家の見解を比べたい人には"
                f"<a href='{AFF_SAIKYO_TXT_URL}' target='_blank' rel='nofollow sponsored noopener' data-aff='saikyo-web'>競馬最強の法則WEB</a>（無料会員登録あり）がある。"
                f"<img src='{AFF_SAIKYO_TXT_PX}' alt='' width='1' height='1' style='position:absolute;width:1px;height:1px'></p>")
    a = f"<a href='{AFF_RAKUTEN.format(id=14)}' target='_blank' rel='nofollow sponsored noopener' data-aff='rakuten-keiba'>楽天競馬</a>"
    if kind == "nar":
        return f"<div class='aff affbox'><span class='pr'>PR</span><p>このレースの馬券は{a}（地方競馬全場・登録無料）でネット購入できる。</p>{aff_rakuten_banner()}</div>"
    return f"<p class='aff'><span class='pr'>PR</span>地方競馬は平日も毎日開催している。馬券は{a}（全場対応・登録無料）でネット購入できる。</p>"


STATS_FROM = "20261026"  # 自動運用を始めた日。これより前（試運転）は成績に含めない
GENSEN_FROM = strategy._BT.MIX_FROM  # 厳選レース（自信度A）の成績を数え始めた日。12/26から自信度A・Bの買い目が3連複になったので数え直した（12/12〜12/25はワイド◎-〇の1点、11/11〜12/11は◎の単複1点）
HONMEI_FROM = "20261111"  # ◎と自信度を補正勝率で決め、自信度Aを「厳選」として出し始めた日（12/12からも同じ）。
# ◎の成績（実力と限界・シミュレーター）と、日ごとの一覧の厳選の枠はこの日から。買い目の成績（今のルール・厳選の回収率）は GENSEN_FROM から
VENUE_SLUG = {
    "札幌": "sapporo", "函館": "hakodate", "福島": "fukushima", "新潟": "niigata", "東京": "tokyo",
    "中山": "nakayama", "中京": "chukyo", "京都": "kyoto", "阪神": "hanshin", "小倉": "kokura",
    "帯広ば": "obihiro", "帯広": "obihiro", "門別": "monbetsu", "盛岡": "morioka", "水沢": "mizusawa",
    "浦和": "urawa", "船橋": "funabashi", "大井": "ooi", "川崎": "kawasaki", "金沢": "kanazawa",
    "笠松": "kasamatsu", "名古屋": "nagoya", "園田": "sonoda", "姫路": "himeji", "高知": "kochi", "佐賀": "saga",
}
VENUE_NAME = {"帯広ば": "帯広（ばんえい）"}
# 競馬場の所在地（都道府県・市区町村）。レースページの構造化データ（SportsEvent の location.address）に入れる。
# Google のイベントの構造化データは address が必須で、無いと Search Console でエラー扱いになる（2026-12-20〜）
VENUE_ADDR = {
    "札幌": ("北海道", "札幌市中央区"), "函館": ("北海道", "函館市"), "福島": ("福島県", "福島市"), "新潟": ("新潟県", "新潟市北区"),
    "東京": ("東京都", "府中市"), "中山": ("千葉県", "船橋市"), "中京": ("愛知県", "豊明市"), "京都": ("京都府", "京都市伏見区"),
    "阪神": ("兵庫県", "宝塚市"), "小倉": ("福岡県", "北九州市小倉南区"),
    "帯広ば": ("北海道", "帯広市"), "帯広": ("北海道", "帯広市"), "門別": ("北海道", "沙流郡日高町"), "盛岡": ("岩手県", "盛岡市"),
    "水沢": ("岩手県", "奥州市"), "浦和": ("埼玉県", "さいたま市南区"), "船橋": ("千葉県", "船橋市"), "大井": ("東京都", "品川区"),
    "川崎": ("神奈川県", "川崎市川崎区"), "金沢": ("石川県", "金沢市"), "笠松": ("岐阜県", "羽島郡笠松町"), "名古屋": ("愛知県", "弥富市"),
    "園田": ("兵庫県", "尼崎市"), "姫路": ("兵庫県", "姫路市"), "高知": ("高知県", "高知市"), "佐賀": ("佐賀県", "鳥栖市"),
}


def venue_place(v: str) -> dict:
    """構造化データの Place（競馬場の名前と所在地）。"""
    place = {"@type": "Place", "name": f"{VENUE_NAME.get(v, v)}競馬場"}
    if v in VENUE_ADDR:
        region, city = VENUE_ADDR[v]
        place["address"] = {"@type": "PostalAddress", "addressRegion": region, "addressLocality": city, "addressCountry": "JP"}
    return place


def esc(x) -> str:
    return html.escape("" if x is None else str(x))


def load_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None



_PLAN_RE = re.compile(r"((?P<y>20\d\d)年[^。\d]{0,10}(?:第\d+回[^。\d]{0,3})?(?P<m>\d{1,2})月(?P<d>\d{1,2})日[^。]{0,60}?)行われる予定(?P<e>だ|である|で、)?")


def past_plans(x, today: str):
    """ガイドの文の「2026年は12月13日（日）に第78回が行われる予定だ」を、その日が過ぎたら「行われた」にする（2026-12-24）。
    レースガイド・競馬場ガイドは調べた日の文のままなので、終わったレースが「予定」のまま残っていた。"""
    if isinstance(x, dict):
        return {k: past_plans(v, today) for k, v in x.items()}
    if isinstance(x, list):
        return [past_plans(v, today) for v in x]
    if not isinstance(x, str) or not today:
        return x

    def f(m):
        if f"{m['y']}{int(m['m']):02d}{int(m['d']):02d}" >= today:
            return m[0]
        return m[1] + ("行われ、" if m["e"] == "で、" else "行われた")
    return _PLAN_RE.sub(f, x)


def load_guide(path):
    """レースガイド・競馬場ガイドを読む（終わった予定の言い方を直す）。"""
    return past_plans(load_json(path), TODAY or "")


def fmt_date(d: str) -> str:
    return f"{d[:4]}年{int(d[4:6])}月{int(d[6:8])}日"


def short_date(d: str) -> str:
    """一覧用の短い日付：11月9日（日）。今年以外は年も付ける。"""
    dt = datetime.strptime(d, "%Y%m%d")
    y = "" if d[:4] == now_jst().strftime("%Y") else f"{d[:4]}年"
    return f"{y}{dt.month}月{dt.day}日（{'月火水木金土日'[dt.weekday()]}）"


def md(d: str) -> str:
    return f"{int(d[4:6])}/{int(d[6:8])}"


def roi_txt(stake, ret) -> str:
    return f"{100 * ret / stake:.1f}%" if stake else "―"


def day_path(d: str) -> str:
    return f"/{d[:4]}/{d[4:6]}/{d[6:8]}/"


def venue_of(p: dict) -> str:
    return p.get("venue") or p["_race"].get("venue") or ""


def race_no(p: dict) -> int:
    return int(p.get("race_no") or p["_race"].get("race_no") or 0)


# 高知競馬の1日の最終レース「ファイナルレース」の特集（scraper/kochi_final_cols.py が作る。2026-12-20〜）。
# 高知のファイナルレースのページと、高知の競馬場ページから案内する
KOCHI_FINAL_COL = "kochi-final-race"
KOCHI_FINAL_NOTICE = ("<p class='notice feature'><a href='/column/" + KOCHI_FINAL_COL + "/' data-ns='{ns}' data-ns-to='kochifinal'>"
                      "<b>特集：高知競馬のファイナルレース</b></a>　1番人気の勝率・配当をほかのレースと比べた集計と、これまでの全結果</p>")


def is_kochi_final(p: dict) -> bool:
    return venue_of(p) == "高知" and "ファイナル" in str(p.get("race_name") or (p.get("_race") or {}).get("race_name") or "")


def kochi_final_live() -> bool:
    return (ROOT / "columns" / f"{KOCHI_FINAL_COL}.md").exists()


def race_path(d: str, p: dict) -> str:
    v = venue_of(p)
    return f"{day_path(d)}{VENUE_SLUG.get(v, 'venue')}/{race_no(p):02d}r/"


def frame_of(num, field: int):
    """枠番の標準の割り当て（頭数が8を超えると外枠から2頭ずつ）。"""
    try:
        n, f = int(num), int(field)
    except (TypeError, ValueError):
        return ""
    if f <= 8:
        return n
    base, extra = divmod(f, 8)  # 外側の extra 枠が1頭多い
    sizes = [base + (1 if i >= 8 - extra else 0) for i in range(8)]
    for i, sz in enumerate(sizes):
        if n <= sz:
            return i + 1
        n -= sz
    return 8


def venue_path(v: str) -> str:
    return f"/venue/{VENUE_SLUG.get(v, 'venue')}/"


def jsonld(obj) -> str:
    # 値（レース名・馬名・要約など）に </script> や <!-- があっても、ここで <script> が閉じないようにする（racesim.py と同じ。監査 M4）
    body = json.dumps(obj, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\u0021--")
    return f'<script type="application/ld+json">{body}</script>'


OG_DAYS = 30  # レースごとの共有画像を作る期間（古いレースはサイト共通の画像を使う）
ASSETS = Path(__file__).resolve().parent / "assets"
HAS_ZK = (ASSETS / "zk-normal.png").exists()


def zk_art(pose: str, inner: str) -> str:
    """全頭くんのポーズ違いの絵（assets/zk-<pose>.png）と文章を横に並べる。絵が無ければ文章だけ。"""
    if (ASSETS / f"zk-{pose}.png").exists():
        return f"<div class='zkart'><img src='/assets/zk-{pose}.png' alt='全頭くん' width='96' height='96' loading='lazy'>{inner}</div>"
    return inner


def zk(face: str, size: int = 48) -> str:
    """公式キャラ「全頭くん」の顔（normal/think/joy/sorry）。画像が無ければ空。"""
    if not HAS_ZK:
        return ""
    return f"<img class='zk' src='/assets/zk-{face}.png' alt='全頭くん' width='{size}' height='{size}' loading='lazy'>"


GLOSSARY = [
    ("mark", "印（◎〇▲△☆）", "予想の評価順。◎は本命（1着候補の筆頭）、〇は対抗、▲は単穴（展開次第で勝てる馬）、△は連下（2〜3着候補）、☆は穴（人気薄で一発がある馬）。"),
    ("score", "評価点", "能力・条件適性・展開利・状態・人的要素の5軸を1〜5点で採点し、重みを付けて合計した45点満点の点数。印はこの点数と人気を見て決める。"),
    ("winpct", "想定勝率", "AIがその馬が勝つと見積もった確率（%）。評価点の上位6頭程度に付け、合計は100%以内。オッズを見ないAIの見立てで、妙味の計算に使う。"),
    ("adjpct", "補正勝率", "単勝オッズ（世の中の評価）とAIの評価点を合わせて計算した、その馬が勝つ確率（%）。過去のレースでは、オッズだけ・AIだけのどちらよりも着順をよく当てていた。本命（◎）は補正勝率1位の馬、自信度は◎の補正勝率で決まる（Aは50%以上）。"),
    ("value", "妙味・期待値", "想定勝率×単勝オッズ。1.2以上なら「AIの見立てより配当が高い＝狙い目（妙味あり）」、0.8未満なら「人気ほど勝ち目がない＝過剰人気」。"),
    ("confidence", "自信度", "◎の補正勝率による区分（2026年11月10日から）。A＝50%以上（2回に1回は勝つ見込み）、B＝35〜49%、C＝35%未満。Aのレースは「厳選」として成績を別に出している。「見送り」は判断材料（近走のデータ）が足りないレースで、買い目を出さない。"),
    ("pace", "展開利", "逃げ・先行・差し・追い込みの脚質と、想定ペース・枠順・当日の馬場傾向の組み合わせで、その馬に有利かどうかの見立て。"),
    ("bias", "トラックバイアス", "その日の馬場で、先行馬が残りやすいか、内枠が有利かなどの偏り。その日の午前のレース結果から見極め、傾向がはっきりしているときだけ午後の予想に使う。"),
    ("roi", "回収率", "払戻金の合計÷購入金額の合計×100（%）。100%を超えれば勝ち。このサイトでは、外れたレースも含めて、すべての買い目を1点100円ずつ買ったとして計算している。"),
    ("torigami", "トリガミ", "馬券は当たったが、払戻が買った金額を下回ること。「的中」でも収支はマイナス。"),
    ("motogaeshi", "元返し", "馬券は当たったが、払戻が買った金額と同じで、収支が0円になること。1倍台の人気馬の複勝で起きやすい（複勝の払戻は最低でも100円）。"),
    ("formation", "3連複フォーメーション", "1頭目◎、2頭目〇▲、3頭目は印全部、という組み合わせの3連複。このサイトでは11月2日〜10日に買っていたが、11月11日にやめた（平均の回収率は◎の単複と同程度で、ぶれがはるかに大きかった）。12月26日からは、3頭目の☆を外した ◎→〇▲→〇▲△ を自信度A・Bのレースで買っている。"),
    ("gensen", "厳選レース", "自信度A（◎の補正勝率50%以上）のレース。全体の1割ほどで、成績を別に集計している。買い目は3連複フォーメーション ◎→〇▲→〇▲△（自信度Bと同じ。12月12日〜25日はワイド◎-〇の1点、12月11日までは◎の単複1点）。"),
    ("ippen", "一変候補", "休み明け・前走で大敗したが以前は好走していた馬・前走で人気を裏切った人気薄など、成績が一変するかもしれない馬。実験として毎日記録しているが、予想や成績には数えていない。"),
    ("tanpuku", "単複の切り替え", "◎の単勝か複勝かを人気で決める方式。1〜2番人気は複勝、3〜5番人気は単勝、6番人気以下は買わない。このサイトでは2026年11月11日〜12月11日の買い目だった（12月12日〜25日はワイド◎-〇の1点、12月26日からは自信度A・Bが3連複、Cがワイド◎-〇の1点）。"),
    ("wareta", "AIと人気が割れたレース", "AIが自分の評価で付けた◎が、単勝オッズ（世の中の評価）と合わせた計算では◎から外れたレース。このサイトでは2026年12月12日から、このレースは買い目を出さず印だけにしている。これまでのレースでは、◎と〇が2頭そろって3着以内に入る率がほかのレースより低かった。"),
]
GLOSSARY_ID = {k: t for k, t, _ in GLOSSARY}


def term(key: str, label: str | None = None) -> str:
    """用語に用語集へのリンクと、押すとその場に出る短い説明（data-tip。出すのは uiux.JS）を付ける。"""
    for k, t, d in GLOSSARY:
        if k == key:
            return f"<a class='term' href='/glossary/#{k}' title='{esc(d[:70])}' data-tip='{esc(uiux.tip_text(d))}'>{esc(label or t)}</a>"
    return esc(label or key)


NORTH_VENUES = {"門別", "盛岡", "水沢"}
OVERSEAS_WORDS = ("メルボルン", "凱旋門", "香港", "ドバイ", "ブリーダーズ", "サウジ", "コックス", "ケンタッキー", "フレミントン")


# G1・交流G1ごとの専用の挿絵（assets/g-<slug>.jpg）。レース名に含まれる語で選ぶ。長い名前・紛らわしいものを先に置く
G1_PICS = (
    ("マイルチャンピオンシップ南部杯", "g-nambu"), ("南部杯", "g-nambu"), ("マイルチャンピオンシップ", "g-milecs"),
    ("チャンピオンズカップ", "g-champions"), ("阪神ジュベナイルフィリーズ", "g-hjf"), ("朝日杯フューチュリティ", "g-afs"),
    ("中山大障害", "g-daishogai"), ("ホープフルステークス", "g-hopeful"), ("有馬記念", "g-arima"),
    ("東京大賞典", "g-tokyo-daishoten"), ("フェブラリーステークス", "g-feb"), ("高松宮記念", "g-takamatsu"),
    ("大阪杯", "g-osaka"), ("桜花賞", "g-oka"), ("中山グランドジャンプ", "g-ngj"), ("皐月賞", "g-satsuki"),
    ("天皇賞(春)", "g-tenno-spring"), ("天皇賞（春）", "g-tenno-spring"), ("天皇賞(秋)", "g-tenno-autumn"), ("天皇賞（秋）", "g-tenno-autumn"),
    ("NHKマイルカップ", "g-nhk"), ("ＮＨＫマイルカップ", "g-nhk"), ("ヴィクトリアマイル", "g-victoria"),
    ("優駿牝馬", "g-oaks"), ("オークス", "g-oaks"), ("東京優駿", "g-derby"), ("日本ダービー", "g-derby"),
    ("安田記念", "g-yasuda"), ("宝塚記念", "g-takarazuka"), ("スプリンターズステークス", "g-sprinters"),
    ("秋華賞", "g-shuka"), ("菊花賞", "g-kikka"), ("エリザベス女王杯", "g-elizabeth"), ("ジャパンカップ", "g-japancup"),
    ("ジャパンダートクラシック", "g-jdc"), ("かしわ記念", "g-kashiwa"), ("川崎記念", "g-kawasaki"), ("帝王賞", "g-teio"),
    ("全日本2歳優駿", "g-zennihon"), ("全日本２歳優駿", "g-zennihon"),
)


# G1以外の重賞で、専用の絵（Geminiで作った版画風）があるもの。絵が無い重賞は、コース・季節の汎用の絵になる。
JUSHO_PICS = (
    ("阪神カップ", "g-hanshin-cup"), ("ターコイズ", "g-turquoise"), ("中日新聞杯", "g-chunichi"),
    ("カペラ", "g-capella"), ("ステイヤーズ", "g-stayers"), ("京阪杯", "g-keihan"),
    ("京都2歳", "g-kyoto-2sai"), ("東京スポーツ杯2歳", "g-tospo-2sai"), ("東スポ2歳", "g-tospo-2sai"),
    ("鳴尾記念", "g-naruo"), ("福島記念", "g-fukushima-kinen"), ("フェアリーS", "g-fairy"),
    ("フェアリーステークス", "g-fairy"), ("シンザン記念", "g-shinzan"), ("日経新春杯", "g-nikkei-shinshun"),
    ("京成杯", "g-keisei"), ("アメリカジョッキー", "g-ajcc"), ("AJCC", "g-ajcc"),
)
NOT_JUSHO = ("京成杯オータム", "京成杯AH")  # 名前が似ている別の重賞


def g1_pic(name: str) -> str:
    """G1・重賞の専用の挿絵の stem（無ければ空文字）。金杯は G3 だが年始の特集に専用の絵がある。"""
    n = name or ""
    pics = (*G1_PICS, ("金杯", "g-kimpai"), *(() if any(w in n for w in NOT_JUSHO) else JUSHO_PICS))
    for word, slug in pics:
        if word in n and (ASSETS / f"{slug}.jpg").exists():
            return slug
    return ""


def race_pic(name: str = "", venue: str = "", surface: str = "", distance=0, post_time: str = "", date: str = "") -> str:
    """重賞の挿絵（assets/<stem>.jpg の stem）を、G1は専用の絵、それ以外はコース・季節・時間帯から選ぶ。無ければ空文字。"""
    n, sf = name or "", surface or ""
    own = g1_pic(n)
    if own:
        return own
    try:
        dist = int(distance or 0)
    except (TypeError, ValueError):
        dist = 0
    month = int(date[4:6]) if len(date or "") >= 6 and date[4:6].isdigit() else 0
    if venue == "帯広" or "ばんえい" in n:
        cands = ["col-banei-yosou"]
    elif any(w in n + venue for w in OVERSEAS_WORDS):
        cands = ["g-overseas", "g-turf-autumn"]
    elif "障害" in n or sf.startswith("障"):
        cands = ["g-jump"]
    elif sf == "芝":
        season = {3: "spring", 4: "spring", 5: "spring", 6: "summer", 7: "summer", 8: "summer",
                  9: "autumn", 10: "autumn", 11: "autumn"}.get(month, "winter")
        cands = (["g-sprint"] if 0 < dist <= 1400 else ["g-stayer"] if dist >= 2500 else []) + [f"g-turf-{season}", "g-turf-autumn"]
    else:
        night = (post_time or "") >= "17:00"
        cands = (["g-dirt-night"] if night else []) + (["g-dirt-north"] if venue in NORTH_VENUES else []) \
            + (["g-dirt-seaside"] if venue == "高知" else []) + ["g-dirt-day", "g-dirt-night"]
    for c in cands:
        if (ASSETS / f"{c}.jpg").exists():
            return c
    return ""


def venue_pic(v: str, surface: str = "", distance=0, date: str = "") -> str:
    """競馬場の見出し画像の slug。場ごとの絵（ban-v-<場>.jpg）が無ければ芝・ダートの汎用の絵。"""
    slug = VENUE_SLUG.get(v, "")
    if slug and (ASSETS / f"ban-v-{slug}.jpg").exists():
        return f"v-{slug}"
    if surface:
        pic = race_pic("", v, surface, distance, "", date)
        if pic.startswith("g-"):
            return pic
    return VENUE_PIC.get(v, "dirt")


def banner(slug: str, alt: str = "", slim: bool = False) -> str:
    """ページ見出し用の挿絵（site/assets/ban-<slug>.jpg があるときだけ）。見出し直下で最初に見える画像なので先に読む。"""
    f = ASSETS / f"ban-{slug}.jpg"
    if not f.exists():
        return ""
    vs = webp_variants(f, OUT / "assets", widths=(400, 800, 1600))  # 400px は小さい画面・画素比1の端末向け（点検 T30）
    src = (f"<source type='image/webp' srcset='{', '.join(f'/assets/{n} {w}w' for w, n in vs)}' sizes='(max-width: 960px) 100vw, 928px'>"
           if vs else "")
    return (f"<div class='banner{' slim' if slim else ''}'><picture>{src}<img src='/assets/ban-{slug}.jpg' alt='{esc(alt)}' width='1600' height='580' "
            f"loading='eager' fetchpriority='high' decoding='async'></picture></div>")


def with_banner(html: str) -> str:
    """固定ページの文字列（ABOUT など）に書いた <!--banner:名前--> を、見出しの挿絵に置き換える。
    モジュールの定数の中で banner() を呼ぶと、import しただけで _site/assets/ と .imgcache/ に画像を書いてしまう
    （pytest を流すだけでリポジトリに _site/ ができていた。監査 M11）。ページを書き出すときにここを通す。"""
    return re.sub(r"<!--banner:([a-z0-9_-]+)-->", lambda m: banner(m.group(1)), html)


NOINDEX_PAGES: dict[str, str] = {}  # Google にだけ載せないページ → その設定に変わった日（"" は最初から）。/sitemap-noindex.xml を作る
# Google にだけ載せない（サイトマップに入れない）が、Bing などには今までどおり IndexNow で更新を知らせるページ → 更新日（2026-12-11〜）。
# 外したページをサイトマップから抜くだけだと Bing にも知らせなくなる（IndexNow の一覧はサイトマップと同じ lastmod から作るため）。
# 値は外す前の lastmod と同じにして、Bing への知らせ（_site/indexnow-state.json）を1文字も変えない
BING_ONLY: dict[str, str] = {}


_OG_SIZE: dict = {}


def og_size(og_image: str) -> tuple[int, int]:
    """OG画像の実寸（記事の挿絵は1200×800などで、共通の1200×630と違う。点検 T28）。読めなければ1200×630。"""
    if og_image not in _OG_SIZE:
        size = (1200, 630)
        if og_image.startswith("/assets/") and (ASSETS / og_image[len("/assets/"):]).exists():
            try:
                from PIL import Image
                with Image.open(ASSETS / og_image[len("/assets/"):]) as im:
                    size = im.size
            except Exception:  # noqa: BLE001
                pass
        _OG_SIZE[og_image] = size
    return _OG_SIZE[og_image]


# AdSense のコードを入れないページ（一覧・案内・決まりごと。2027-01-01〜）。Google のポリシーは、移動のための画面や中身の少ない画面に広告を置くことを認めていない
ADSENSE_OFF = {"/contact/", "/privacy/", "/operator/", "/changelog/", "/venue/", "/horse/", "/days/", "/monthly/", "/review/", "/keisan/"}
ADSENSE_MIN_CHARS = 1000  # 本文の文字（タグ・スクリプト・空白を除く）がこれより少ないページにも入れない


def adsense_ok(path: str, body: str, noindex: bool | str) -> bool:
    """AdSense のコードを入れるページか（2027-01-01〜。「有用性の低いコンテンツ」の判定への対応）。
    Google の検索に載せない設定のページ（一般戦・馬・用語など約4,900）にも入っていたのを、Google に見せていて読む中身のあるページだけにする。
    トップは AdSense のサイトの確認に使われるので、いつも入れる。"""
    if path == "/":
        return True
    if noindex or path in ADSENSE_OFF:
        return False
    text = re.sub(r"<(script|style|svg)\b.*?</\1>|<[^>]+>|\s+", "", body, flags=re.S)
    return len(text) >= ADSENSE_MIN_CHARS


def page(title: str, body: str, path: str, desc: str = "", noindex: bool | str = False, head_extra: str = "",
         og_image: str = "/og/default.jpg", hidden: str | None = None, ads: bool | None = None) -> str:
    """ads は広告（i-mobile・案内の小窓）を置くか。AdSense のコードは、さらに adsense_ok のページにだけ入れる。省くと、どの検索にも載せないページ（noindex=True：404・検索・送信完了・見送りなど）には入れない
    （中身の無い画面に広告コードを置かない。AdSense の再審査対策、2026-12-18〜）。
    noindex=True はどの検索にも載せない（下書き・見送りなど）。noindex="google" は Google の検索にだけ載せない
    （2026-11-23〜。Googleの評価のために数を絞るページ用。BingやChatGPTなどの検索からは今までどおり見える）。
    hidden は、そのページが Google に載せない設定へ変わった日（YYYY-MM-DD）。"" は生まれたときから載せないページ。
    省くと sitekit.NOINDEX_SINCE（馬・騎手・データ記事をまとめて載せない設定にした日）。"""
    if noindex == "google":
        NOINDEX_PAGES[path] = sitekit.NOINDEX_SINCE if hidden is None else hidden
    if ads is None:
        ads = noindex is not True
    d = desc or "AIが日本の競馬（JRA・地方）の全レースを毎日予想し、外れも含めた全予想の回収率を公開しています。"
    if noindex is not True and path != "/" and "BreadcrumbList" not in head_extra:
        head_extra = jsonld(auto_breadcrumb(title, path)) + head_extra
    og_type = "article" if '"@type": "Article"' in head_extra else "website"
    robots = ('<meta name="robots" content="noindex">' if noindex is True
              else '<meta name="robots" content="max-image-preview:large">'
              + ('<meta name="googlebot" content="noindex">' if noindex == "google" else ""))
    return f"""<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
{GA_TAG}
{ADSENSE_TAG if ads and adsense_ok(path, body, noindex) else ""}
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(d)}">
<link rel="canonical" href="{BASE_URL}{path}">
{robots}
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(d)}">
<meta property="og:url" content="{BASE_URL}{path}"><meta property="og:type" content="{og_type}"><meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:image" content="{BASE_URL}{og_image}"><meta property="og:image:width" content="{og_size(og_image)[0]}"><meta property="og:image:height" content="{og_size(og_image)[1]}">
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{BASE_URL}{og_image}">
<meta name="theme-color" content="#11623f"><link rel="manifest" href="/manifest.webmanifest">
{FAVICON}<link rel="alternate" type="application/rss+xml" title="{SITE_NAME}" href="/feed.xml">
<link rel="stylesheet" href="/style.css?v={ASSET_V}">
{head_extra}
</head><body data-built="{BUILT_ISO}">
<a class="skip" href="#main">本文へ</a>
<header class="top"><div class="wrap">
<div class="bar"><a class="logo" href="/">{'<img src="/assets/zk-normal.png" alt="" width="44" height="44">' if HAS_ZK else ''}<b>{SITE_NAME}</b></a>
<nav aria-label="メニュー"><a href="/">今日の予想</a><a href="/weekend/">今週末</a><a href="/graded/">重賞</a><a href="/results/">成績</a>{nav_slot()}{'<a href="/column/">コラム</a>' if HAS_COLUMN else ''}</nav>
<div class="tools-h"><a class="sopen" href="/search/" aria-label="検索">{design.icon("search", 24)}</a><a class="favlink" href="/me/#fav" aria-label="お気に入り">{design.icon("mark", 24)}</a></div></div>
<form class="srch" action="/search/" role="search"><input type="search" name="q" placeholder="馬名・レース名で検索" aria-label="サイト内検索" autocomplete="off"><div class="sres" hidden></div></form>
</div></header>
<main class="wrap" id="main">{body}{imobile_slot() if ads else ""}</main>
{uiux.promo_box(path, PROMO) if ads else ""}<a class="totop" href="#main" hidden aria-label="ページの先頭へ">↑</a>
<footer class="wrap foot">
{HEADER_ROI}
<p>{SITE_SUB}</p>
<p>本サイトの予想は情報提供を目的としたもので、的中や利益を保証するものではありません。馬券の購入はご自身の判断と責任で行ってください。20歳未満の方は馬券を購入できません。</p>
<p class="help">馬券を買いすぎてしまう不安があるときは、<a href="https://www.jra.go.jp/news/other/izon.html" target="_blank" rel="noopener">JRAの案内する相談先（公営競技ギャンブル依存症カウンセリングセンター）</a>へ。</p>
<p>出走表や結果など正式な情報は、各主催者の発表をご確認ください。成績は、すべての買い目を1点100円ずつ買ったとして計算しています。</p>
<p class="support">このサイトは個人が運営しています。サーバー代やX投稿のAPI代の支援は <a href="{OFUSE_URL}" target="_blank" rel="noopener">OFUSE（投げ銭・ファンレター）</a> から。支援の有無で予想の内容や公開範囲は変わりません。</p>
<p class="sns">G1のAI予想と結果は <a href="{X_URL}" target="_blank" rel="noopener me">X（@zentou_log）</a> でも配信中</p>
<p class="rank">ランキング参加中：<a href="{BLOGMURA_URL}" target="_blank" rel="noopener">にほんブログ村 競馬予想</a>・<a href="{WITH2_URL}" target="_blank" rel="noopener">人気ブログランキング 競馬</a></p>
{footer_nav()}
<p class="prefs"><button type="button" class="theme" data-mode="auto">表示：自動</button></p>
</footer>
<script src="/app.js?v={ASSET_V}"></script>
</body></html>"""


# パンくずの中間（一覧のページ）の名前。構造化データのパンくずを自動で作るときに使う
CRUMB_HUBS = {
    "/course/": "コース別のデータ", "/venue/": "競馬場ガイド", "/jockey/": "騎手別のデータ", "/horse/": "馬別のAI評価履歴",
    "/column/": "コラム", "/glossary/": "用語集", "/graded/": "重賞のAI予想", "/days/": "過去の予想", "/monthly/": "月次レポート",
    "/review/": "重賞回顧", "/keisan/": "馬券の計算ツール", "/meiba/": "名馬", "/win5/": "WIN5予想", "/vs/": "AI vs あなた",
}


def auto_breadcrumb(title: str, path: str) -> dict:
    """構造化データのパンくず（BreadcrumbList）を、URL の形から作る（2026-12-20〜）。
    個別に作っていないページ（コース・一覧・日付など約140ページ）にも、検索結果とAIにサイト内の位置が伝わるように。
    トップ › （一覧のページ） › このページ。日付のページ（/2026/12/20/）の一覧は「過去の予想」。"""
    name = re.sub(r"\s*[|｜]\s*" + re.escape(SITE_NAME) + r"\s*$", "", title).strip() or title
    items = [(SITE_NAME, "/")]
    seg = path.strip("/").split("/")[0] if path.strip("/") else ""
    hub = "/days/" if seg.isdigit() else f"/{seg}/"
    if hub != path and hub in CRUMB_HUBS:
        items.append((CRUMB_HUBS[hub], hub))
    items.append((name, path))
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": BASE_URL + u} for i, (n, u) in enumerate(items, 1)]}


def footer_nav() -> str:
    """フッターのリンク（4つのまとまり。2026-12-13〜。それまでは19本が区切りなしで並んでいた）。リンク先は減らしていない。"""
    return uiux.footer_links([
        ("予想", [("/graded/", "重賞"), ("/venue/", "競馬場別"), ("/win5/", "WIN5予想") if WIN5_FOOT else None, ("/days/", "過去の予想"), ("/ippen/", "実験中の狙い馬")]),
        ("成績", [("/strategy/", "買い方別の回収率"), ("/monthly/", "月次レポート"), ("/review/", "重賞回顧"), ("/tokui/", "AIの得意・不得意"), ("/limits/", "AI予想の実力と限界"),
                  ("/vs/", "AI vs あなた ランキング") if VS_FOOT else None]),
        ("読みもの", [("/column/", "コラム"), ("/glossary/", "用語集"), ("/course/", "コース別"), ("/jockey/", "騎手別"), ("/horse/", "馬別"),
                      ("/keisan/", "馬券の計算ツール"), ("/furusato/", "馬のふるさと納税")]),
        ("このサイト", [("/about/", "予想の方法"), ("/changelog/", "更新履歴"), ("/operator/", "運営者情報"), ("/privacy/", "プライバシーポリシー"), ("/contact/", "お問い合わせ")]),
    ])


FAVICON = ('<link rel="icon" href="/assets/favicon.png" type="image/png"><link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">'
           if (ASSETS / "favicon.png").exists() else "")
LOGO = (ASSETS / "logo-mark.png").exists()
HEADER_ROI = ""  # build() の最初に設定（今月の回収率。外れも含む）
HAS_COLUMN = any(not c["draft"] for c in column.columns())


def write(path: str, content: str) -> None:
    f = OUT / path.lstrip("/")
    if path.endswith("/"):
        f = f / "index.html"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(content, encoding="utf-8")


# ---------------- データ読み込み ----------------
def all_dates() -> list[str]:
    return sorted({p.name for p in (ROOT / "predictions").glob("*") if p.is_dir()}, reverse=True)


TODAY = ""


def now_jst() -> datetime:
    """いまの日本時間。環境変数 KEIBA_NOW（ISO形式。時差が無ければ日本時間として読む）があれば、その時刻として組み立てる。
    手元の確認とテスト用（日付が変わる前後のトップの表示を確かめる）。公開の手順では使わない。"""
    v = os.environ.get("KEIBA_NOW", "").strip()
    if v:
        t = datetime.fromisoformat(v)
        return t if t.tzinfo else t.replace(tzinfo=JST)
    return datetime.now(JST)


@contextlib.contextmanager
def as_today(d: str):
    """with の間だけ、d を「今日」として一覧を作る（トップに入れておく、日付が変わったあとに差し替える分）。"""
    global TODAY
    saved, TODAY = TODAY, d
    try:
        yield
    finally:
        TODAY = saved


def rollover_template(nxt: str, n: int, inner: str) -> str:
    """トップに入れておく、翌日の「今日の予想」の一覧（<template> の中は、差し替えるまで画面にも検索にも出ない）。
    0時を過ぎても、サイトの作り直しまで前の日が「今日」と出ていた（作り直しは2〜6時になる。2026-12-03）。
    翌日の予想は前の晩に公開済みなので、開いた端末の日付が nxt なら、スクリプト（ROLL_JS）がこの中身に差し替える。"""
    return (f"<template id='today-next' data-date='{nxt}' data-label='{esc(fmt_date(nxt))}' data-n='{n}'>"
            f"<section class='today' id='today' data-date='{nxt}'>{inner}</section></template>")

BUILT_ISO = ""
SCORE_UPDATED: dict[str, str] = {}
VOID_TXT = "取りやめ"  # 主催者が競走を取りやめたレースに出す言葉（一覧の印・当日の成績）


def scored(p: dict) -> dict | None:
    sc = p.get("_score")
    return sc if sc and "stake" in sc and not sc.get("voided") else None


def cancelled(p: dict) -> bool:
    """レースが取りやめになったか（主催者が競走を取りやめ、馬券はすべて返還）。結果のファイルから見分ける（sitekit.race_cancelled）。
    採点の voided は「払戻が無い」という意味で、結果がまだ出ていないレースも同じ値になる。それだけでは見分けられず、
    取りやめのレースがずっと「結果待ち」と出ていた（2026-12-06 の高知・佐賀の17レース）。"""
    return sitekit.race_cancelled(p.get("_result"))


def predictions(date: str) -> list[dict]:
    score = load_json(ROOT / "data" / "results" / date / "score.json") or {}
    SCORE_UPDATED[date] = (score.get("updated") or "")[-5:]
    sc_by = {r.get("race_id"): r for r in score.get("races", [])}
    out = []
    for f in sorted((ROOT / "predictions" / date).glob("*.json")):
        p = load_json(f)
        if not p:
            continue
        p["_race"] = load_json(ROOT / "data" / "races" / date / f"{p['race_id']}.json") or {}
        for h_ in p["_race"].get("horses") or []:  # 騎手名：見習いの印を外し、地方の略称は正式な氏名に（分かる分だけ）
            if h_.get("jockey"):
                h_["jockey_raw"] = h_["jockey"]  # 出馬表に書かれたままの形（前走の騎手との比べ・減量の印の集計に使う。site/glossdata.py）
                mk_ = re.search(r"[▲△☆★◇]", h_["jockey"])
                if mk_:
                    h_["jockey_mark"] = mk_.group(0)
                h_["jockey"] = extra.jockey_name(h_["jockey"], h_.get("jockey_id"))
        p["_score"] = sc_by.get(p["race_id"])
        p["_result"] = load_json(ROOT / "data" / "results" / date / f"{p.get('results_key') or p['race_id']}.json") or {}
        out.append(p)
    out.sort(key=lambda p: (p["_race"].get("post_time") or "99:99", venue_of(p), race_no(p)))
    return out


def ledger() -> list[dict]:
    f = ROOT / "results_ledger.csv"
    if not f.exists():
        return []
    with f.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    # 試運転分と見送り（投資0円）は成績から外す
    return [r for r in rows if r["date"] >= STATS_FROM and int(r["stake"] or 0) > 0]


BIAS: dict[str, dict] = {}


def bias_for(date: str, p: dict) -> tuple[str, dict] | None:
    """その日のその場（芝/ダ）の最新のバイアス判定。"""
    if date not in BIAS:
        b, upd = {}, ""
        for src in ("jra", "rakuten"):
            d = load_json(ROOT / "data" / "bias" / f"{date}_{src}.json") or {}
            b.update(d.get("bias", {}))
            upd = max(upd, d.get("updated") or "")
        BIAS[date] = {"bias": b, "updated": upd}
    r = p["_race"]
    key = f"{venue_of(p)}{'芝' if r.get('surface') == '芝' else 'ダ'}"
    v = BIAS[date]["bias"].get(key)
    return (key, dict(v, updated=BIAS[date]["updated"][-5:])) if v else None


# ---------------- 部品 ----------------
def mark_map(p: dict) -> dict:
    out = {}
    for m in MARKS:
        v = p.get("marks", {}).get(m)
        for n in (v if isinstance(v, list) else [v] if v is not None else []):
            out[n] = m
    return out


def horse_name(p: dict, num) -> str:
    for h in p["_race"].get("horses", []) or []:
        if h.get("number") == num:
            return h.get("name") or ""
    return next((e.get("name") for e in p.get("horses", []) if e.get("number") == num), "") or ""


def race_label(p: dict) -> str:
    # 全角の「Ｃ３」などは半角にそろえ、同じ語の繰り返し（園田・盛岡の「C2二 C2二 3歳以上」）と、区分だけの「重賞」を外す
    name = sitekit.tidy_race_name(p.get("race_name") or p["_race"].get("race_name") or p["_race"].get("title_text") or "")
    return f"{venue_of(p)}{race_no(p)}R {name}".strip()


NOW_KEY = ""  # build() の最初に設定（YYYYMMDDHHMM・日本時間）。発走前かどうかの判定に使う


def before_post(date: str, p: dict) -> bool:
    """ビルドした時点でまだ発走前のレースか（発走時刻が分からないときは False）。"""
    pt = (p.get("_race") or {}).get("post_time") or ""
    if not NOW_KEY or not re.fullmatch(r"\d{1,2}:\d{2}", pt):
        return False
    return f"{date}{pt.zfill(5).replace(':', '')}" > NOW_KEY


def is_hit(sc: dict) -> bool:
    """当たり券が1点以上あるか。返還（取消・除外）だけのレースは的中に数えない。hit_count が無い古い採点は払戻の有無で見る。"""
    if sc.get("hit_count") is not None:
        return int(sc["hit_count"]) > 0
    return (sc.get("return") or 0) > 0


def row_hit(r: dict) -> bool:
    """成績の記録（results_ledger.csv）の1行が的中か。hit_n 列が空の古い行は払戻の有無で見る。"""
    if str(r.get("hit_n") or "").strip() != "":
        return int(r["hit_n"]) > 0
    return int(r.get("return") or 0) > 0


def top_txt(sc: dict) -> str:
    """1〜3着の馬番。同着は「6・10（1着同着）」のようにまとめる。"""
    pl = sc.get("placings")
    if not pl:
        return "-".join(str(x) for x in sc.get("top3", []) if x is not None)
    groups: dict = {}
    for pos, n in pl:
        groups.setdefault(pos, []).append(str(n))
    return "-".join("・".join(v) + (f"（{pos}着同着）" if len(v) > 1 else "") for pos, v in sorted(groups.items()))


def top_list(p: dict, sc: dict) -> str:
    """結果の欄の1〜3着：着順・馬番・馬名・このサイトの印（読者が馬番だけで照らし合わせなくて済むように）。"""
    pl = sc.get("placings") or [(i + 1, n) for i, n in enumerate(sc.get("top3", [])) if n is not None]
    if not pl:
        return ""
    marks: dict = {}
    for m, v in (p.get("marks") or {}).items():
        for n in (v if isinstance(v, list) else [v]):
            if n is not None:
                marks.setdefault(n, m)
    items = "".join(
        f"<li><b>{esc(pos)}着</b> {esc(n)} {esc(horse_name(p, n))}" + (f"<span class='tm'>{esc(marks[n])}</span>" if n in marks else "") + "</li>"
        for pos, n in sorted(pl, key=lambda x: (x[0], str(x[1]))))
    return f"<ol class='top3'>{items}</ol>"


def result_text(p: dict, date: str = "") -> str:
    sc = p.get("_score")
    if cancelled(p):
        return "レースは取りやめ（馬券は返還）"
    if not sc or "stake" not in sc:
        return ""
    if sc.get("voided"):
        # 結果のファイルは発走前から空のまま置かれるので、発走前のレースには結果の文を付けない
        return "" if date and before_post(date, p) else "結果待ち、または返還"
    top = top_txt(sc)
    if not sc.get("stake"):
        return f"結果は{top}（買い目なし・印のみ）"
    if is_hit(sc):
        return f"結果は{top}で的中（払戻{sc['return']:,}円）"
    if sc.get("return"):
        return f"結果は{top}で不的中（取消・除外の返還{sc['return']:,}円）"
    return f"結果は{top}で不的中"


def answer_sentence(date: str, p: dict) -> str:
    hon = p.get("marks", {}).get("◎")
    pt = (p.get("_race") or {}).get("post_time") or ""
    pre = before_post(date, p) and not cancelled(p)
    base = f"{race_label(p)}（{fmt_date(date)}{f' {pt}発走' if pre and pt else ''}）のAI予想は"
    if p.get("confidence") == "見送り":
        s = base + "見送り（データ不足などで買い目なし）。"
    else:
        s = base + f"◎{hon}{horse_name(p, hon)}、自信度{p.get('confidence')}。"
    rt = result_text(p, date)
    return s + (rt + "。" if rt else "")


MARK_STATS: dict = {}  # 「全頭くんに質問」用：過去の記録（全体・場・コースごと）
BET_TYPES = ("単勝", "複勝", "馬連", "ワイド", "馬単", "3連複", "3連単")


def course_key(p: dict) -> str:
    r = p.get("_race") or {}
    if not r.get("distance"):
        return ""
    return f"{venue_of(p)}{r.get('surface') or ''}{r.get('distance')}m"


def build_mark_stats(by_date: dict) -> dict:
    """結果が出た全レースから、全頭くんが質問に答えるための記録を数える（全体・場・コースごと）。"""
    labels = list(MARKS) + ["無印"]
    acc: dict = {}
    for d, preds in by_date.items():
        if d < STATS_FROM:
            continue
        for p in preds:
            sc = p.get("_score") or {}
            # 同着でも各馬を正式な順位で数える（placings が無い古い採点は top3 の並びを順位とみなす）
            pl = sc.get("placings") or [[i, x] for i, x in enumerate(sc.get("top3") or [], 1) if x is not None]
            top = [n for _, n in pl]
            winners = [n for pos, n in pl if pos == 1]
            if not winners or len(top) < 3 or sc.get("voided") or not p.get("marks"):
                continue
            mk = mark_map(p)
            horses = p["_race"].get("horses", []) or []
            nums = {h.get("number") for h in horses} or set(mk)
            field = len(nums)
            odds = sorted((h.get("odds"), h.get("number")) for h in horses if h.get("odds"))
            fav = odds[0][1] if odds and len(odds) == field else None
            rows = {x.get("number"): x for x in (p.get("_result") or {}).get("rows", []) or []}
            w = rows.get(winners[0]) or {}
            pays = (p.get("_result") or {}).get("payouts") or {}
            for key in {"全体", venue_of(p), course_key(p)} - {""}:
                a = acc.setdefault(key, {"races": 0, "pos": {k: {m: 0 for m in labels} for k in (1, 2, 3)},
                                         "horses": {m: 0 for m in labels}, "fin": {m: {1: 0, 2: 0, 3: 0} for m in labels},
                                         "pay": {t: [] for t in BET_TYPES}, "top2m": 0, "top3m": 0,
                                         "fav_n": 0, "fav_win": 0, "fav_top3": 0, "w_n": 0, "w_front": 0, "w_inner": 0,
                                         "stake": 0, "ret": 0, "bet_n": 0, "hit": 0})
                a["races"] += 1
                for n in nums:
                    a["horses"][mk.get(n, "無印")] += 1
                for i, n in pl:
                    m = mk.get(n, "無印")
                    a["pos"][i][m] += 1
                    a["fin"][m][i] += 1
                a["top2m"] += all(n in mk for pos, n in pl if pos <= 2)
                a["top3m"] += all(n in mk for n in top)
                for t in BET_TYPES:
                    a["pay"][t] += [int(x["yen"]) for x in pays.get(t, []) if x.get("yen")]
                if fav is not None:
                    a["fav_n"] += 1
                    a["fav_win"] += fav in winners
                    a["fav_top3"] += fav in top
                if w.get("pos4") and field:
                    a["w_n"] += 1
                    a["w_front"] += int(w["pos4"]) <= 3
                    a["w_inner"] += int(winners[0]) <= max(1, field // 3)
                if sc.get("stake"):
                    a["stake"] += sc["stake"]
                    a["ret"] += sc.get("return") or 0
                    a["bet_n"] += 1
                    a["hit"] += is_hit(sc)
    return acc


def mark_stats_text(key: str, label: str, full: bool = True) -> str:
    a = MARK_STATS.get(key)
    if not a or a["races"] < 10:
        return ""
    labels = list(MARKS) + ["無印"]
    pct = lambda x, n: f"{100 * x / n:.0f}%" if n else "-"
    few = "（レース数が少ないので参考程度）" if a["races"] < 50 else ""
    lines = [f"■{label}：{fmt_date(STATS_FROM)}以降・結果が出た{a['races']}レース{few}"]
    lines.append("［A］各着順の馬に付いていた印（レース単位。例：2着の行の△は「2着馬が△だったレースの割合」。各行の合計100%）")
    for i in (1, 2, 3):
        lines.append(f"  {i}着馬の印：" + "・".join(f"{m}{pct(a['pos'][i][m], a['races'])}" for m in labels))
    lines.append(f"  1・2着がどちらも印のある馬だったレース{pct(a['top2m'], a['races'])}、1〜3着が全部印のある馬だったレース{pct(a['top3m'], a['races'])}")
    if full:
        lines.append("［B］その印の馬1頭あたりの着順の割合（△や無印は1レースに複数頭いるので［A］より小さくなる）")
        for m in labels:
            h = a["horses"][m]
            if h:
                f = a["fin"][m]
                lines.append(f"  {m}（延べ{h}頭）：1着{pct(f[1], h)}・2着{pct(f[2], h)}・3着{pct(f[3], h)}・3着以内{pct(f[1] + f[2] + f[3], h)}")
    pay = []
    for t in BET_TYPES:
        v = sorted(a["pay"][t])
        if len(v) >= 5:
            pay.append(f"{t} 中央値{v[len(v) // 2]:,}円・平均{sum(v) // len(v):,}円・最高{v[-1]:,}円・1万円以上{pct(sum(x >= 10000 for x in v), len(v))}")
    if pay:
        lines.append("［C］100円あたりの払戻（的中した組み合わせの配当。複勝・ワイドは3つ分）：" + "／".join(pay))
    if a["fav_n"] >= 10:
        lines.append(f"［D］1番人気（予想時点のオッズ）の勝率{pct(a['fav_win'], a['fav_n'])}・3着以内{pct(a['fav_top3'], a['fav_n'])}（{a['fav_n']}レース）")
    if a["w_n"] >= 10:
        lines.append(f"［E］勝ち馬のうち4コーナー3番手以内{pct(a['w_front'], a['w_n'])}、内枠（馬番が頭数の1/3以内）{pct(a['w_inner'], a['w_n'])}（{a['w_n']}レース）")
    if a["bet_n"]:
        lines.append(f"［F］このサイトの買い目の成績：的中率{pct(a['hit'], a['bet_n'])}・回収率{pct(a['ret'], a['stake'])}（{a['bet_n']}レース、1点100円）")
    return "\n".join(lines)


HIST_STATS: dict = {}  # 過去の公式レース結果（data/history）の集計。AIの予想とは無関係


def build_hist_stats() -> dict:
    acc: dict = {}
    for src, area in (("jra", "中央"), ("local", "地方")):
        for f in sorted((ROOT / "data" / "history" / src).glob("*/*.jsonl")):
            for line in f.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                rows = [x for x in r.get("rows") or [] if str(x[0]).isdigit()]
                if len(rows) < 3:
                    continue
                rows.sort(key=lambda x: int(x[0]))
                win = rows[0]
                n = r.get("n") or len(rows)
                course = f"{r['v']}{r.get('s') or ''}{r['m']}m" if r.get("m") else ""
                tan = (r.get("pay") or {}).get("単勝") or []
                for key in {area, r["v"], course} - {""}:
                    a = acc.setdefault(key, {"races": 0, "first": r["d"], "last": r["d"], "pay": {t: [] for t in BET_TYPES},
                                             "pop_n": 0, "pop1_win": 0, "pop1_top3": 0, "winpop": [0, 0, 0],
                                             "odds_n": 0, "odds": [0, 0, 0], "w_n": 0, "w_front": 0, "w_inner": 0})
                    a["races"] += 1
                    a["first"], a["last"] = min(a["first"], r["d"]), max(a["last"], r["d"])
                    for t in BET_TYPES:
                        a["pay"][t] += [int(y) for _, y in (r.get("pay") or {}).get(t, []) if y]
                    pops = [x[4] for x in rows]
                    if all(isinstance(x, int) for x in pops[:3]) and 1 in [x[4] for x in rows if isinstance(x[4], int)]:
                        a["pop_n"] += 1
                        a["pop1_win"] += win[4] == 1
                        a["pop1_top3"] += 1 in pops[:3]
                        a["winpop"][0 if win[4] <= 1 else 1 if win[4] <= 3 else 2] += 1
                    if tan:
                        o = int(tan[0][1]) / 100
                        a["odds_n"] += 1
                        a["odds"][0 if o < 3 else 1 if o < 10 else 2] += 1
                    if win[3]:
                        a["w_n"] += 1
                        a["w_front"] += int(win[3]) <= 3
                        a["w_inner"] += isinstance(win[1], int) and win[1] <= max(1, n // 3)
    return acc


def hist_stats_text(key: str, label: str) -> str:
    a = HIST_STATS.get(key)
    if not a or a["races"] < 30:
        return ""
    pct = lambda x, n: f"{100 * x / n:.0f}%" if n else "-"
    fd = lambda d: f"{d[:4]}/{int(d[4:6])}/{int(d[6:])}"
    lines = [f"■{label}：{fd(a['first'])}〜{fd(a['last'])}の{a['races']:,}レース"]
    pay = []
    for t in BET_TYPES:
        v = sorted(a["pay"][t])
        if len(v) >= 30:
            pay.append(f"{t} 中央値{v[len(v) // 2]:,}円・平均{sum(v) // len(v):,}円・1万円以上{pct(sum(x >= 10000 for x in v), len(v))}")
    if pay:
        lines.append("  払戻（100円あたり）：" + "／".join(pay))
    if a["pop_n"] >= 30:
        w = a["winpop"]
        lines.append(f"  1番人気の勝率{pct(a['pop1_win'], a['pop_n'])}・3着以内{pct(a['pop1_top3'], a['pop_n'])}。勝ち馬の人気：1番人気{pct(w[0], a['pop_n'])}・2〜3番人気{pct(w[1], a['pop_n'])}・4番人気以下{pct(w[2], a['pop_n'])}")
    if a["odds_n"] >= 30:
        o = a["odds"]
        lines.append(f"  勝ち馬の単勝オッズ：3倍未満{pct(o[0], a['odds_n'])}・3〜9.9倍{pct(o[1], a['odds_n'])}・10倍以上{pct(o[2], a['odds_n'])}")
    if a["w_n"] >= 30:
        lines.append(f"  勝ち馬のうち4コーナー3番手以内{pct(a['w_front'], a['w_n'])}、内枠（馬番が頭数の1/3以内）{pct(a['w_inner'], a['w_n'])}")
    return "\n".join(lines)


# 全頭くんの質問例（タップでそのまま送れる）。レース前と結果が出たあとで分ける
ASK_CHIPS = ("◎を選んだ理由は？", "穴で面白い馬は？", "このコースは前に行く馬が有利？", "買い目の考え方を教えて")
ASK_CHIPS_DONE = ("予想と結果を振り返って", "勝ち馬の評価はどうだった？", "展開の読みは合っていた？")


def ask_context(date: str, p: dict) -> str:
    """「AIに質問」に渡すレース情報：出馬表と近走（digest と同じ形）＋AIの予想。"""
    import sys as _s
    sp = str(ROOT / "scraper")
    if sp not in _s.path:
        _s.path.insert(0, sp)
    try:
        import digest as _dg
        base = _dg.detail(p["_race"], date)
    except Exception:  # noqa: BLE001
        base = ""
    mk = p.get("marks", {})
    marks = "、".join(f"{m}{mk[m]}{horse_name(p, mk[m])}" for m in ("◎", "〇", "▲") if mk.get(m) is not None)
    sub = "、".join(f"{m}{'・'.join(str(x) for x in (v if isinstance(v, list) else [v]))}" for m, v in ((k, mk.get(k)) for k in ("△", "☆")) if v)
    ev = "\n".join(f"{e.get('number')} {e.get('name')}：評価点{e.get('score')}" + (f" 補正勝率{e.get('adj_pct'):.0f}%" if isinstance(e.get("adj_pct"), (int, float)) else "") + (f" AIの想定勝率{e.get('win_pct')}%" if e.get("win_pct") is not None else "") + f" {e.get('comment') or ''}" for e in p.get("horses", []))
    bets = "、".join(f"{b['type']} {b['combo']}" for b in p.get("bets", []))
    ctx = (f"{base}\n\n【AIの予想】印：{marks}" + (f"、{sub}" if sub else "") + f"。自信度{p.get('confidence')}（A＝補正勝率50%以上。オッズ・人気は予想を書いた時点の値で、いまのオッズとは違うことがある）\n要約：{p.get('summary')}\n展開予想：{p.get('pace')}\n買い目（各100円）：{bets}\n全頭の評価：\n{ev}")
    ck = course_key(p)
    hist = "\n\n".join(x for x in (mark_stats_text("全体", "全レース"), mark_stats_text(venue_of(p), f"{venue_of(p)}のレース"),
                                    mark_stats_text(ck, f"このコース（{ck}）のレース", full=False) if ck else "") if x)
    area = "中央" if str(p.get("race_id", "")).startswith("jra") or p.get("source") == "jra" or venue_of(p) in ("札幌", "函館", "福島", "新潟", "東京", "中山", "中京", "京都", "阪神", "小倉") else "地方"
    big = "\n".join(x for x in (hist_stats_text(area, f"{area}競馬の全レース"), hist_stats_text(venue_of(p), f"{venue_of(p)}の全レース"),
                                  hist_stats_text(ck, f"このコース（{ck}）の全レース") if ck else "") if x)
    if big:
        big = "\n\n【過去の公式レース結果（AIの予想とは無関係。主催者が公開した結果から集計。数が多いので傾向の根拠に向く）】\n" + big
    if hist:
        hist = ("\n\n【このサイトの過去の記録（印ごとの着順・配当・人気・脚質・このサイトの成績）】\n" + hist
                + "\n（このサイトの買い目は、2026年12月26日から自信度A・Bが3連複フォーメーション（◎→〇▲→〇▲△）、Cがワイド◎-〇の1点（AIと人気の見立てが割れたレースは買わない）。12月12日〜25日はワイド◎-〇の1点、11月11日〜12月11日は◎の単勝か複勝の1点、11月10日までは自信度Aのレースで3連複フォーメーション（◎→〇▲→印全部）も買っていた。3連単・馬単は買っていない）")
    hist = big + hist
    return ctx[:14000 - len(hist)] + hist


# ---------------- レースページ ----------------
JRA_VENUES = ("札幌", "函館", "福島", "新潟", "東京", "中山", "中京", "京都", "阪神", "小倉")
HIDE_LOCAL_AFTER = 3  # 地方の重賞以外のレース予想は、レースの日からこの日数たったらGoogleに載せない
HIDE_JRA_AFTER = 7    # 中央の重賞以外のレース予想は1週間


def _graded_race(p: dict) -> bool:
    r = p.get("_race") or {}
    return bool(extra.grade_of(r, p.get("race_name") or r.get("race_name") or r.get("title_text") or ""))


def old_race_hidden(date: str, p: dict) -> bool:
    """2026-11-20〜12-10 の決まり：重賞以外のレースで、レースの日から地方は3日（2026-11-20〜）、中央は7日（11-23〜）たったもの。
    いまは Google には race_hidden で最初から載せないが、Bing などへの更新の知らせ（IndexNow）はこの期間のまま続ける
    （知らせる回数を増やしも減らしもしない）。"""
    if _graded_race(p):
        return False
    jra = venue_of(p) in JRA_VENUES or str(p.get("race_id", "")).startswith("jra")
    days = HIDE_JRA_AFTER if jra else HIDE_LOCAL_AFTER
    lim = (datetime.strptime(TODAY, "%Y%m%d") - timedelta(days=days)).strftime("%Y%m%d") if TODAY else ""
    return bool(lim) and date <= lim


def race_hidden(date: str, p: dict) -> bool:
    """Googleに載せないレース予想のページ：重賞以外のレースは、最初から載せない（2026-12-11〜）。
    毎日のレースは1日に100前後あり、検索から来ることがほとんど無い（11/7〜14 でも1日8回ほどの表示）。同じ形のページが毎日増え続けると、
    Googleにサイト全体を「量産されたページ」と見られやすい（11月のコアアップデートで落ちたのは、まさにこの形のフォルダ）。
    それまでは地方3日・中央7日たってから外していた（old_race_hidden）。予想を探す人の入口は、競馬場ページ・日付ページ・重賞。
    ページ自体（成績の記録）とサイト内のリンクは残し、BingやChatGPTなどからは今までどおり見える（page の noindex="google"）。"""
    return not _graded_race(p)


def race_hidden_since(date: str, p: dict) -> str:
    """race_hidden のレースが、Google に載せない設定へ変わった日（YYYY-MM-DD）。/sitemap-noindex.xml の更新日になる。
    今までの決まりですでに外れていたレースはその日（地方は 2026-11-20、中央は 11-23 に決まりを入れた）。
    12/11 まで Google に見せていたレースは 12/11。それより後のレースは ""（生まれたときから載せない。見直しを頼む意味が無い）。"""
    jra = venue_of(p) in JRA_VENUES or str(p.get("race_id", "")).startswith("jra")
    old = sitekit.hidden_since(date, HIDE_JRA_AFTER if jra else HIDE_LOCAL_AFTER, "2026-11-23" if jra else "2026-11-20")
    if old <= sitekit.GOOGLE_OFF_SINCE:
        return old
    return sitekit.GOOGLE_OFF_SINCE if date <= sitekit.GOOGLE_OFF_SINCE.replace("-", "") else ""


DAY_VISIBLE_DAYS = 7  # 日付ページ（/YYYY/MM/DD/）を Google に見せる日数（2026-12-11〜。中央の一般戦のレースページと同じ7日）


def day_hidden(d: str) -> bool:
    """Google に載せない日付ページ：レースの日から7日をこえたもの（2026-12-11〜）。その日の予想を探す人はもういない。
    ページと一覧（/days/）・Bing などは今のまま。"""
    lim = (datetime.strptime(TODAY, "%Y%m%d") - timedelta(days=DAY_VISIBLE_DAYS)).strftime("%Y%m%d") if TODAY else ""
    return bool(lim) and d <= lim


def day_hidden_since(d: str) -> str:
    """day_hidden の日付ページが Google に載せない設定へ変わった日（YYYY-MM-DD）。"""
    return sitekit.hidden_since(d, DAY_VISIBLE_DAYS, sitekit.GOOGLE_OFF_SINCE)


_GUIDES: dict[tuple[str, str], str] = {}


def guide_of(gslug: str, year: str) -> str:
    """重賞の slug と年 → その年の特集まとめ（〇〇<年>-guide）の記事名。無ければ空。
    weekly.prepare（FEAT を作る）はレースページより後に走るので、ここで一度だけ記事を読んで対応を作る。"""
    if not _GUIDES:
        cols = column.columns()
        column.register_auto_hubs(cols)
        for c in cols:
            s_ = str(c.get("series") or "")
            if not c.get("draft") and c["slug"].endswith("-guide") and s_ in weekly.FEATURE_RACE:
                _GUIDES.setdefault((weekly.FEATURE_RACE[s_], s_[-4:]), c["slug"])
        _GUIDES.setdefault(("", ""), "")  # 記事が1本も無くても、読み直さない
    return _GUIDES.get((gslug, year), "")


def race_page(date: str, p: dict, prev_next: tuple, same: list[dict] | None = None) -> str:
    r = p["_race"]
    mk = mark_map(p)
    horses = {h.get("number"): h for h in r.get("horses", []) or []}
    evals = {e.get("number"): e for e in p.get("horses", [])}
    sc = p.get("_score") or {}
    top3 = sc.get("top3") or []
    fin_by = {x.get("number"): x for x in (p.get("_result") or {}).get("rows", []) or []}
    rows = []
    for num in sorted(set(horses) | set(evals), key=lambda x: (x is None, x)):
        h, e = horses.get(num, {}), evals.get(num, {})
        fr = fin_by.get(num) or {}
        fin = fr.get("finish")
        if fin is None:  # 着順の表が欠けているときは採点の順位（同着も正式な順位）で補う
            fin = next((pos for pos, x in (sc.get("placings") or []) if x == num), None)
            if fin is None and num in top3 and not sc.get("placings"):
                fin = top3.index(num) + 1
        fin_txt = f"{fin}着" if str(fin or "").isdigit() else (esc(fin) if fin else "")
        odds, wp = h.get("odds"), e.get("win_pct")
        val, tag = "", ""
        try:
            if odds and wp:
                v = float(odds) * float(wp) / 100
                val = f"{v:.2f}"
                tag = "<span class='tag good'>妙味</span>" if v >= 1.2 else "<span class='tag bad'>過剰人気</span>" if v < 0.8 else ""
        except (TypeError, ValueError):
            pass
        pop = h.get("popularity") or fr.get("popularity")
        adj = e.get("adj_pct")
        prob_txt = f"補正勝率{adj:.0f}%" if isinstance(adj, (int, float)) else (f"勝率{esc(wp)}%" if wp else "")
        rows.append(
            f"<li class='hr{' mk' if num in mk else ''}{' k1' if mk.get(num) == '◎' else ''}{' top' if str(fin) in ('1', '2', '3') else ''}'>"
            f"<span class='c-no'><b class='fr f{esc(h.get('frame') or fr.get('frame') or frame_of(num, len(horses) or len(evals)))}'>{esc(num)}</b></span>"
            f"<span class='c-mk mark{ {'◎': ' k1', '▲': ' k3'}.get(mk.get(num), '')}'>{esc(mk.get(num, ''))}</span>"
            f"<span class='c-nm'><b>{link_horse(h.get('name') or e.get('name'))}</b><small>{link_jockey(h.get('jockey'))}{' ・' + esc(h.get('sex_age')) if h.get('sex_age') else ''}</small></span>"
            f"<span class='c-od'>{esc(odds) if odds else '-'}<small>{f'{esc(pop)}人気' if pop else ''}</small></span>"
            f"<span class='c-sc'>{score_bar(e.get('score'))}<small>{prob_txt}</small></span>"
            f"<span class='c-vl'>{val or '-'}{tag}</span>"
            f"<span class='c-fn'>{fin_txt}</span>"
            f"<span class='c-cm'>{esc(e.get('comment'))}</span></li>")
    hits = set()
    for x in sc.get("hits", []) or []:
        hits.add(" ".join(x.split()[:2]))
    bets = "".join(
        f"<li class='{'won' if f'{b['type']} {b['combo']}' in hits else ''}'>{esc(b['type'])} {esc(b['combo'])}"
        + (f"<span class='bo'>{b['odds']:.1f}倍{'（推定）' if b.get('odds_src') == '推定' else ''}</span>" if isinstance(b.get("odds"), (int, float)) else "")
        + "</li>"
        for b in p.get("bets", []))
    if p.get("bet_note"):
        bets_note = f"<p class='betnote'>{esc(p['bet_note'])}。" + ("推定は単勝オッズから計算した目安で、実際のオッズとは違う。" if "推定" in p["bet_note"] else "") + "</p>"
    else:
        bets_note = ""
    bets_note += ref_combos(p)
    marks_html = "".join(
        f"<div class='m'><b>{m}</b><span>{esc(n)} {esc(horse_name(p, n))}</span></div>"
        for m in ("◎", "〇", "▲") for n in [p.get("marks", {}).get(m)] if n is not None)
    sub = [p.get("marks", {}).get(m) for m in ("△", "☆")]
    subs = "　".join(f"{m}{'・'.join(str(x) for x in (v if isinstance(v, list) else [v]))}"
                    for m, v in zip(("△", "☆"), sub) if v)
    res_html = ""
    off = cancelled(p)
    if off:  # 取りやめ：着順も払戻も無い。成績にも数えていないことを書く
        res_html = (f"<section class='card'><h2>結果</h2><p class='big'>このレースは{VOID_TXT}になった</p>"
                    "<p>馬券はすべて返還。このサイトの成績には数えていない。</p></section>")
    elif sc and "stake" in sc and not sc.get("voided") and not sc.get("stake"):
        # 見送り・買い目0点：購入していないので的中・不的中は出さない（◎の着順だけ示す）
        res_html = (f"<section class='card'><h2>結果</h2>{top_list(p, sc)}<p>{'' if top_list(p, sc) else f'1〜3着：{esc(top_txt(sc))}／'}"
                    f"◎は{esc(sc.get('honmei_finish') or '-')}着</p>"
                    f"<p class='big'>{'見送り' if p.get('confidence') == '見送り' else '買い目なし（印のみ）'}　このレースは購入していない</p>"
                    + payout_html(p, []) + "</section>")
    elif sc and "stake" in sc and not sc.get("voided"):
        hit = is_hit(sc)
        tg = hit and sc["return"] < sc["stake"]
        even = hit and sc["return"] == sc["stake"]
        res_html = (f"<section class='card'><h2>結果</h2>{top_list(p, sc)}<p>{'' if top_list(p, sc) else f'1〜3着：{esc(top_txt(sc))}／'}"
                    f"◎は{esc(sc.get('honmei_finish') or '-')}着</p>"
                    f"<p class='big {'tg' if tg else 'hit' if hit else 'miss'}'>{'的中（トリガミ：払戻が購入額を下回る）' if tg else '的中（元返し：払戻が購入額と同じ）' if even else '的中' if hit else '不的中（取消・除外の返還あり）' if sc['return'] else '不的中'}　購入{sc['stake']:,}円・払戻{sc['return']:,}円・"
                    f"このレースの回収率{roi_txt(sc['stake'], sc['return'])}（収支{sc['return'] - sc['stake']:+,}円）</p>"
                    + "".join(f"<p>{esc(x)}</p>" for x in sc.get("hits", []))
                    + payout_html(p, sc.get("hits"))
                    + (f"<h3>回顧</h3><div class='kaiko'>{zk('joy' if hit and not tg and not even else 'sorry', 48)}<p><b>全頭くん</b>{esc(rv['text'])}</p></div>" if (rv := load_json(ROOT / "data" / "reviews" / date / f"{p['race_id']}.json")) and rv.get("text") else "")
                    + (f"<p class='meta'>{esc(SCORE_UPDATED.get(date))}時点の結果</p>" if SCORE_UPDATED.get(date) else "") + "</section>")
    gname0 = p.get("race_name") or r.get("race_name") or r.get("title_text") or ""
    g0 = extra.grade_of(r, gname0)
    graded_link = ""
    if g0:
        gslug = extra.graded_slug(gname0, VENUE_SLUG.get(venue_of(p), "venue"))
        graded_link = (f"<p class='meta'>{esc(extra.clean_name(gname0))}の過去のAI予想と結果は"
                       f"<a href='/graded/{gslug}/'>{esc(extra.clean_name(gname0))} AI予想まとめ</a>へ。</p>")
        if (ROOT / "columns" / f"{gslug}-{date[:4]}.md").exists():
            graded_link = (f"<p class='notice'><a href='/column/{gslug}-{date[:4]}/'>{esc(extra.clean_name(gname0))}{date[:4]} の全頭診断記事（根拠・展開・人気との比較・結果の回顧）を読む →</a></p>"
                           + graded_link)
    # シェア
    from urllib.parse import quote
    share_text = answer_sentence(date, p)
    tags = "競馬予想,AI予想" + (f",{extra.clean_name(gname0).replace('(', '').replace(')', '')}" if g0 else "")
    url = BASE_URL + race_path(date, p)
    share_html = (f"<div class='share'><a href='https://twitter.com/intent/tweet?text={quote(share_text[:110])}&url={quote(url)}&hashtags={quote(tags)}' target='_blank' rel='noopener'>Xでシェア</a>"
                  f"<a href='https://social-plugins.line.me/lineit/share?url={quote(url)}' target='_blank' rel='noopener'>LINEで送る</a></div>")
    if not g0:  # 重賞は上（結論のあと）に出すので、ここには出さない
        share_html = x_follow("share") + share_html
    # AI vs あなた（発走前だけ選べる。結果が出たら勝敗を表示）
    vs_html = ""
    hon = p.get("marks", {}).get("◎")
    if p.get("confidence") != "見送り" and horses:
        result = versus.race_result(p.get("_result") or {}, horses)
        opts = "".join(f"<option value='{n}'>{n} {esc(h.get('name'))}</option>" for n, h in sorted(horses.items(), key=lambda kv: (kv[0] is None, kv[0])) if n is not None)
        post = f"{date}{(r.get('post_time') or '23:59').replace(':', '')}"
        vs_html = (f"<section class='card vs' id='vs' data-key='vs:{date}:{race_path(date, p)}' data-post='{post}' data-ai='{esc(hon)}' "
                   f"data-result='{esc(json.dumps(result))}' data-url='{esc(url)}' data-label='{esc(race_label(p))}'{versus.race_attrs(LEAGUE_URL, VS_PUBLIC)}>"
                   f"<h2>AI vs あなた</h2><p class='meta'>あなたの◎を1頭選んで、AIの◎（{esc(hon)}番）と勝負。発走前まで選び直せる（月間ランキングに参加していなければ、選んだ馬はいまお使いのブラウザにだけ保存されます）。</p>"
                   f"<div class='pick'><select aria-label='あなたの◎にする馬'><option value=''>馬を選ぶ</option>{opts}</select> <button type='button' class='go'>この馬に決める</button></div>"
                   f"<p class='r'></p><p class='meta'><a href='/me/'>あなたの成績（累計）を見る</a></p></section>" + (versus.SCRIPT if LEAGUE_URL else ""))
    bias_html = ""
    bz = bias_for(date, p)
    if bz:
        key, b = bz
        bias_html = (f"<section class='card bias'><h2>当日の{term('bias', 'トラックバイアス')}</h2><p class='big'>{esc(key)}：{esc(b['judgement'])}"
                     f"<span class='conf'>傾向の強さ：{esc(b['confidence'])}</span></p>"
                     f"<p class='meta'>この日ここまでの{esc(len(b.get('races', [])))}レースで1・2着に来た馬のうち、"
                     f"先行していた馬が{int(b['front_share'] * 100)}%、内枠の馬が{int(b['inner_share'] * 100)}%、外枠の馬が{int(b['outer_share'] * 100)}%"
                     f"（{esc(b['updated'])}時点。予想を出したときの判定はこのページの更新履歴にある）。"
                     + ("<a href='/column/track-bias/'>トラックバイアスとは</a>" if HAS_COLUMN else "") + "</p></section>")
    ask_html = ""
    # 全頭くんへの質問：発走前に加えて、結果が出たあと7日間は「なぜ外れた？」などの振り返りも聞ける（結果を渡す）
    _res_rows = (p.get("_result") or {}).get("rows") or []
    ask_done = bool(_res_rows) and not off and date >= (now_jst() - timedelta(days=7)).strftime("%Y%m%d")
    if ASK_URL and p.get("confidence") != "見送り" and (date >= TODAY or ask_done) and horses:
        post_ = f"{date}{(r.get('post_time') or '23:59').replace(':', '')}"
        try:
            post_dt = datetime.strptime(post_, "%Y%m%d%H%M").replace(tzinfo=JST) - timedelta(minutes=5)  # 質問は発走5分前まで（予想の書き換えは20分前までのまま）
            post_key = post_dt.strftime("%Y%m%d%H%M")
        except ValueError:
            post_key = post_
        ctx = ask_context(date, p)
        if ask_done:
            _pay = (p.get("_result") or {}).get("payouts") or {}
            _fin = "、".join(f"{x.get('finish')}着 {x.get('number')}番{(horses.get(x.get('number')) or {}).get('name') or ''}" for x in _res_rows if str(x.get("finish")).isdigit())
            _out = "、".join(f"{x.get('number')}番（{x.get('finish')}）" for x in _res_rows if not str(x.get("finish")).isdigit() and x.get("finish") not in (None, "", "-"))
            _sc = scored(p)
            _rv = load_json(ROOT / "data" / "reviews" / date / f"{p['race_id']}.json") or {}
            ctx += ("\n\n【結果】このレースは確定している。着順：" + _fin + ("。取消・除外など：" + _out if _out else "")
                    + "。払戻（100円あたり）：" + "／".join(f"{k} " + "・".join(f"{y.get('combo')} {y.get('yen')}円" for y in v) for k, v in _pay.items() if not k.startswith("_") and k in ("単勝", "複勝", "馬連", "馬単", "ワイド", "3連複", "3連単"))
                    + (f"。このサイトの買い目の結果：購入{_sc['stake']}円・払戻{_sc['return']}円（{'・'.join(_sc.get('hits') or []) or '的中なし'}）" if _sc and _sc.get("stake") else "。このサイトは買い目なし（印だけ）")
                    + (f"。全頭くんの回顧：{_rv.get('text')}" if _rv.get("text") else ""))
        (OUT / "askdata" / date).mkdir(parents=True, exist_ok=True)
        (OUT / "askdata" / date / f"{VENUE_SLUG.get(venue_of(p), 'venue')}-{race_no(p):02d}.json").write_text(
            json.dumps({"label": race_label(p), "post": post_key, "context": ctx, **({"done": True} if ask_done else {})}, ensure_ascii=False), encoding="utf-8")
        ask_html = (f"<section class='card zkteaser'>{zk('normal', 48)}<p>{'このレースの結果と予想の振り返りを' if ask_done else 'このレースのことを'}<b>全頭くん</b>に聞ける。<br><span class='meta'>画面右下のボタンからも開けます</span></p><button type='button' class='zkopen'>質問する</button></section>"
                    f"<button type='button' class='zkfab' aria-label='全頭くんに質問できるよ' aria-expanded='false' aria-controls='askpop'>{zk('normal', 56) or '?'}<span class='zktip'>質問できるよ</span></button>"
                    f"<section id='askpop' class='card ask askpop' role='dialog' aria-label='全頭くんに質問' data-page='{race_path(date, p)}' data-post='{post_key}' data-url='{ASK_URL}'{" data-zk='1'" if HAS_ZK else ''}{" data-done='1'" if ask_done else ''}>"
                    f"<h2 class='zkh'>{zk('normal', 48)}<span>全頭くんに質問<small>{esc(race_label(p))}について答えます</small></span><button type='button' class='zkclose' aria-label='閉じる'>×</button></h2><p class='meta'>出走馬の近走やAIの評価、これまでの予想の記録をもとに答えます。下の質問をタップして聞けます。続けて質問できるよう、会話開始から30分だけ直近3往復を一時保存します。氏名や連絡先は入力しないでください。{'結果についての質問は、レースの日から7日間受け付けます。' if ask_done else '発走前の質問は5分前まで受け付けます。'}日ごとの上限や混雑状況により、早めに受付を終えることがあります{'' if ask_done else '（予想そのものは発走20分前以降は変わりません）'}。<span class='zkquota'></span></p>"
                    f"<div class='zkchips' role='group' aria-label='質問の例'>{''.join(f"<button type='button' class='zkchip'>{esc(c)}</button>" for c in (ASK_CHIPS_DONE if ask_done else ASK_CHIPS))}</div>"
                    f"<div class='pick'><input type='text' maxlength='200' placeholder='{'「なぜ外れた？」など、結果について質問' if ask_done else '自分の言葉で質問してもOK'}' aria-label='質問'> <button type='button' class='go'>聞く</button></div>"
                    f"<div class='alog'></div><p class='meta'>答えはAIの見立てで、的中を保証するものではありません。サイトの記録に無いことはWebで調べて答えることがあり、そのときは出典を表示します。質問の内容は回答に使い、続きの質問のために30分だけ保存します。</p></section>")
    updates = "".join(f"<li><b>{esc(u.get('at'))}</b> {esc(u.get('text'))}</li>" for u in p.get("updates", []))
    meta = "・".join(x for x in [
        fmt_date(date),
        f"{r['post_time']}発走" if r.get("post_time") else "",
        f"{r.get('surface') or ''}{r.get('distance')}m" if r.get("distance") else "",
        f"{r.get('field')}頭" if r.get("field") else ""] if x)
    prev, nxt = prev_next
    nav = "<nav class='pn'>" + (f"<a href='{race_path(date, prev)}'>← {esc(race_label(prev))}</a>" if prev else "<span></span>") + \
          (f"<a href='{race_path(date, nxt)}'>{esc(race_label(nxt))} →</a>" if nxt else "") + "</nav>"
    venue = venue_of(p)
    path = race_path(date, p)
    start = f"{date[:4]}-{date[4:6]}-{date[6:8]}" + (f"T{r['post_time']}:00+09:00" if r.get("post_time") else "")
    ld = [
        {"@context": "https://schema.org", "@type": "SportsEvent", "name": race_label(p), "sport": "競馬",
         "startDate": start, "eventStatus": f"https://schema.org/{'EventCancelled' if off else 'EventScheduled'}",
         "location": venue_place(venue),
         "description": answer_sentence(date, p), "url": BASE_URL + path},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": BASE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": f"{fmt_date(date)}の予想", "item": BASE_URL + day_path(date)},
            {"@type": "ListItem", "position": 3, "name": race_label(p), "item": BASE_URL + path}]},
    ]
    gcol = guide_of(extra.graded_slug(gname0, VENUE_SLUG.get(venue_of(p), "venue")), date[:4]) if g0 else ""
    guide_top = (f"<p class='notice feature'><a href='/column/{gcol}/' data-ns='race' data-ns-to='guide'><b>{esc(extra.clean_name(gname0))}{date[:4]}の特集まとめ</b></a>"
                 "　過去10年の傾向と関連の記事をまとめて見る</p>") if gcol else ""
    if not guide_top and is_kochi_final(p) and kochi_final_live():
        guide_top = KOCHI_FINAL_NOTICE.format(ns="race")
    tabs = design.race_tabs([(race_no(q), race_path(date, q)) for q in same or []], race_no(p))
    fav_label = f"{md(date)} {VENUE_NAME.get(venue, venue)} {race_no(p)}R {race_short(p, 30)}"
    aff = aff_rakuten('race', banner=not scored(p) and not off) if not str(p['race_id']).startswith('jra_') and p.get('confidence') != '見送り' else ''
    updates_html = (f'<section class="card"><h2>更新履歴</h2>' + (f"<details class='fold'><summary>{len(p.get('updates', []))}件の更新を見る</summary><ul>{updates}</ul></details>" if len(p.get('updates', [])) > 2 else f"<ul>{updates}</ul>") + '</section>') if updates else ''
    body = f"""
<p class="crumb"><a href="/">トップ</a> › <a href="{day_path(date)}">{fmt_date(date)}</a> › <a href="{venue_path(venue)}">{esc(VENUE_NAME.get(venue, venue))}</a> › {race_no(p)}R</p>
<div class="rcard" data-fav="{path}" data-favt="{esc(fav_label)}"><h1>{esc(race_label(p))} 予想</h1><p class="meta">{esc(meta)}{course_link(p)}　{term("confidence", "自信度")} <span class="conf c{esc(p.get('confidence'))}">{esc(p.get('confidence'))}</span>{"<a class='gensen' href='/results/#gensen'>厳選レース</a>" if p.get('confidence') == 'A' and date >= HONMEI_FROM else ''}</p>
<p class="answer">{esc(answer_sentence(date, p))}</p>{tabs}</div>
{win5_tag(date, p)}{guide_top}{pre_odds_notice(date, p)}
<div class="rgrid">
<section class="card">
<h2>AI予想</h2><div class="mtop"><div class="marks">{marks_html}</div>{f"<p class='subs'>{esc(subs)}</p>" if subs else ''}</div>
{plain_line(p)}<p class="sum">{esc(p.get('summary'))}</p>{ai_top_line(p)}</section>
<div class="rside"><section class="card"><h2>買い目<small>各100円・計{len(p.get('bets', []))}点</small></h2><ul class="bets">{bets or '<li>買い目なし</li>'}</ul>{bets_note}{aff}</section>
{res_html}{x_follow('race') if g0 else ''}</div>
<div class="rrest">
<section class="card"><h2>全頭評価<small>{len(rows)}頭</small></h2>
<ul class="hl"><li class="hr hd"><span class="c-no">馬番</span><span class="c-mk">印</span><span class="c-nm">馬名・騎手</span><span class="c-od">単勝</span><span class="c-sc">評価点</span><span class="c-vl">妙味</span><span class="c-fn">着順</span><span class="c-cm">短評</span></li>{''.join(rows)}</ul>
<p class="meta">{term("score", "評価点")}は45点満点。{term("adjpct", "補正勝率")}は単勝オッズとAIの評価点を合わせた勝つ確率で、◎と自信度はこれで決めている。{term("value", "妙味")}は「AIの{term("winpct", "想定勝率")}×単勝オッズ」（参考）。1.2以上なら配当の割に勝ち目がある狙い目、0.8未満なら人気しすぎ（過剰人気）という目安（オッズは予想を出した時点のもの）。用語は<a href="/glossary/">用語集</a>へ。</p></section>
<section class="card"><h2>{term("pace", "展開予想")}</h2><p>{esc(p.get('pace'))}</p></section>
{bias_html}
{vs_html}
{ask_html}
{racesim.section(p, frame_of, RACESIM_V, d3=f"/racesim3d.js?v={RACESIM3D_V}" if g0 else None)}
{ippen_line(date, p)}
{updates_html}
</div></div>
{graded_link}
{share_html}
{nav}
"""
    hon = p.get("marks", {}).get("◎")
    title = f"{race_label(p)} 予想【{md(date)}】AI全頭評価・買い目と結果 | {SITE_NAME}"
    gname = p.get("race_name") or r.get("race_name") or r.get("title_text") or ""
    g = extra.grade_of(r, gname)
    if g:
        cn = extra.clean_name(gname)
        # 結果が出たら「結果」で調べる人向けの題名に変える（レースのあとは「予想」より「結果」で探される）
        done = any(str(x.get("finish") or "").isdigit() for x in (p.get("_result") or {}).get("rows") or [])
        title = (f"{cn}{date[:4]}（{g}）の結果とAI予想の答え合わせ｜{SITE_NAME}" if done
                 else f"【AI予想】{cn}{date[:4]}（{g}） 全頭診断と買い目｜{SITE_NAME}")
    # 説明文は120〜150字ほどに（Bingの指摘：短すぎる）。答え → コース・頭数・発走 → 相手の印 → 載っているもの、の順
    _mk = p.get("marks", {})
    _sub = "・".join(f"{m}{horse_name(p, _mk[m])}" for m in ("〇", "▲") if _mk.get(m) is not None and horse_name(p, _mk[m]))
    _cond = race_cond(p).replace(" ", "・") + (f"・{r.get('post_time')}発走" if r.get("post_time") else "")
    _done = any(str(x.get("finish") or "").isdigit() for x in (p.get("_result") or {}).get("rows") or [])
    desc = (answer_sentence(date, p) + (f"{_cond}。" if _cond else "") + (f"相手は{_sub}。" if _sub else "")
            + "全頭の評価点・短評と買い目" + ("、結果と払戻" if _done else "") + "を掲載。")
    hide = race_hidden(date, p)
    return page(title, body, path, desc=desc, noindex=True if p.get("confidence") == "見送り" else ("google" if hide else False),
                head_extra="".join(jsonld(x) for x in ld), og_image=race_og(date, p), hidden=race_hidden_since(date, p) if hide else None)


ARIMA_TEXT = "ファン投票の最終結果（1位ダノンデサイル）と、過去の全着順から見た人気・枠・年齢・騎手の傾向。AI予想は12月24日（木）の夜から。"
# いちばん近い特集とは別に、期間中はずっと出す特集：(表示を始める日, 表示する最終日, リンク, 見出し, 説明)。
# 有馬記念は年でいちばん検索されるレースなのに、上の「最初に当てはまる1つ」だと前の週のG1に隠れてレースの日まで出なかった（2026-12-13）
# 6つ目はそのレースの重賞の slug：AI予想を公開したら、見出しとリンクを予想そのものへ切り替える（pinned_top。2026-12-21〜）
FEATURES_PINNED = [
    ("20261201", "20261227", "/column/arima2026-guide/", "特集：有馬記念2026（12月27日）", ARIMA_TEXT, "arima-kinen"),
]
# 上のメニューに期間中だけ出す特集：(出し始める日, 最終日, リンク, メニューの文字)。出している間は「AI vs あなた」の枠を譲る
# （有馬記念の特集が、トップでは一覧のずっと下、メニューには無く、入口が遠かった。2026-12-18〜）
NAV_PINNED = [
    ("20261201", "20261227", "/column/arima2026-guide/", "有馬記念"),
]


def _col_ok(href: str) -> bool:
    return (ROOT / "columns" / (href.strip("/").split("/")[-1] + ".md")).exists()


def nav_slot() -> str:
    """上のメニューの5つ目の枠。期間中の特集があればそれ、無ければ「AI vs あなた」（使えるときだけ）。"""
    for first, last, href, label in NAV_PINNED:
        if first <= TODAY <= last and _col_ok(href):
            return f'<a class="feat" href="{href}">{esc(label)}</a>'
    return '<a href="/vs/">AI vs あなた</a>' if VS_FOOT else ""


def _pinned_pred(by_date: dict | None, d: str, slug: str) -> dict | None:
    """期間中ずっとの特集のレース（d の重賞 slug）の予想。まだ無ければ None。"""
    for p in (by_date or {}).get(d) or []:
        name = p.get("race_name") or p["_race"].get("race_name") or p["_race"].get("title_text") or ""
        if extra.grade_of(p["_race"], name) and extra.graded_slug(name, VENUE_SLUG.get(venue_of(p), "venue")) == slug:
            return p
    return None


def pinned_top(by_date: dict | None = None) -> str:
    """トップの最初の画面（入口のボタンのすぐ下）に出す、期間中ずっとの特集。2026-12-18 に一覧の下から上へ移した。
    AI予想を公開したら、見出しを予想へのリンクに切り替え、特集まとめは後ろのリンクにする（「AI予想は〇日の夜から」が残っていたため。2026-12-21）。"""
    out = ""
    for first, last, href, title, text, slug in FEATURES_PINNED:
        if not (first <= TODAY <= last and _col_ok(href)):
            continue
        p = _pinned_pred(by_date, last, slug) if slug else None
        if p:
            nm = re.sub(r"[（(].*$", "", title.replace("特集：", "")).strip()
            hon = (p.get("marks") or {}).get("◎")
            done = not before_post(last, p)
            head = f"{nm}の結果とAIの予想" if done else f"{nm}のAI予想を公開中"
            sub = ("AIの◎は何着だったか・払戻" if done
                   else "全頭の評価点と印" if p.get("confidence") == "見送り" or hon is None
                   else f"◎{hon} {horse_name(p, hon)}・全頭の評価点と買い目")
            out += (f"<p class='notice feature pin'><a href='{race_path(last, p)}' data-ns='top' data-ns-to='pinned-race'><b>{esc(head)}</b></a>"
                    f"　{esc(sub)}。<a href='{href}' data-ns='top' data-ns-to='pinned'>特集まとめ（過去10年の傾向・出走馬）</a></p>")
        else:
            out += f"<p class='notice feature pin'><a href='{href}' data-ns='top' data-ns-to='pinned'><b>{esc(title)}</b></a>　{esc(text)}</p>"
    return out


def feature_races(by_date: dict, days: int = 10) -> list[dict]:
    """トップの「注目レース」と「注目の重賞」に出す重賞（今日から days 日先まで）。予想の無いレースは出馬表から拾い、特集記事へつなぐ。
    順番は、期間中の特集のレース → G1 → 日付の近い順。まだ予想も特集も重賞のページも無いレースは出さない。"""
    last = (datetime.strptime(TODAY, "%Y%m%d") + timedelta(days=days)).strftime("%Y%m%d")
    cand: dict[str, tuple[str, dict, bool]] = {}
    for d in sorted(by_date):
        if TODAY <= d <= last:
            for p in by_date[d]:
                cand[p["race_id"]] = (d, p, True)
    for venue in upcoming_cards(TODAY).values():
        for d, cards in venue.items():
            for c in cards if d <= last else []:
                cand.setdefault(c["race_id"], (d, {"race_id": c["race_id"], "_race": c}, False))
    out = []
    for d, p, pred in cand.values():
        r = p["_race"]
        raw = p.get("race_name") or r.get("race_name") or r.get("title_text") or ""
        g = extra.grade_of(r, raw)
        if not g:
            continue
        name, v = extra.clean_name(raw), venue_of(p)
        slug = extra.graded_slug(raw, VENUE_SLUG.get(v, "venue"))
        pinned = next((x for x in FEATURES_PINNED if x[0] <= TODAY <= x[1] and x[1] == d and x[5] == slug), None)
        guide = guide_of(slug, d[:4])
        hub = f"/column/{guide}/" if guide else ""
        href = race_path(d, p) if pred else hub
        if not href or (pred and p.get("confidence") == "見送り"):
            continue
        hon, sc = (p.get("marks") or {}).get("◎"), scored(p) if pred else None
        line, cls = "", ""
        if pred and cancelled(p):
            line = VOID_TXT
        elif sc:
            hit = bool(sc.get("stake")) and is_hit(sc)
            line, cls = f"結果 {top_txt(sc)}" + ("　的中" if hit else "　不的中" if sc.get("stake") else ""), "hit" if hit else ""
        elif hon is not None:
            line = f"AIの◎は {hon} {horse_name(p, hon)}"
        pic = race_pic(raw, v, r.get("surface") or "", r.get("distance") or 0, r.get("post_time") or "", d)
        img, srcset = "", ""
        if pic:
            f = ASSETS / (f"ban-{pic}.jpg" if (ASSETS / f"ban-{pic}.jpg").exists() else f"{pic}.jpg")
            img = f"/assets/{f.name}"
            srcset = ", ".join(f"/assets/{n} {w}w" for w, n in webp_variants(f, OUT / "assets", widths=(800, 1600)))
        when = f"{short_date(d)}　{VENUE_NAME.get(v, v)}{race_no(p)}R"
        meta = "　".join(x for x in (when, race_cond(p).split(" ")[0], f"{r['post_time']}発走" if r.get("post_time") else "") if x)
        badge = grade_badge(p)
        out.append({"date": d, "pinned": bool(pinned), "key": (not pinned, g not in ("G1", "Jpn1"), d),
                    "slide": {"label": "注目レース", "name": name, "grade": badge, "meta": meta, "line": line, "line_cls": cls, "href": href,
                              "cta": ("結果と予想を見る" if sc else "全頭診断を見る") if pred else "特集を見る",
                              "sub_href": hub if pred else "", "sub": "過去10年の傾向・特集まとめ", "img": img, "srcset": srcset},
                    "side": {"href": href, "when": when, "name": name, "grade": badge,
                             "thumb": f"/assets/{pic}-s.jpg" if pic and (ASSETS / f"{pic}-s.jpg").exists() else ""}})
    return sorted(out, key=lambda x: x["key"])


# トップの下に出すコラム：(記事, 分類, 見出し, 説明)
TOP_COLUMNS = [
    ("guide-shutsuba-yomikata", "入門", "出馬表のどこを見ればいい？", "馬番や枠、斤量、前走成績の読み方を一つずつ確認。"),
    ("yosou-page-mikata", "予想の見方", "◎・〇・▲と評価点の読み方", "予想ページの印・自信度・妙味の意味を説明。"),
    ("jishindo", "データの見方", "自信度A・B・Cは信じていい？", "自信度ごとの的中率と回収率を実際の記録で確かめる。"),
]


def top_columns() -> list[dict]:
    return [{"href": f"/column/{s}/", "img": f"/assets/col-{s}-s.jpg", "kicker": k, "title": t, "text": x}
            for s, k, t, x in TOP_COLUMNS if _col_ok(f"/column/{s}/") and (ASSETS / f"col-{s}-s.jpg").exists()]


def _feat_short(title: str) -> tuple[str, str]:
    """「特集：有馬記念2026（12月27日）」→（"有馬記念2026", "12月27日"）。"""
    t = title.replace("特集：", "").strip()
    m = re.match(r"(.*?)[（(]([^）)]*)[）)]\s*$", t)
    return (m.group(1).strip(), m.group(2)) if m else (t, "")


# 小窓では長い説明は読まれないので、特集まとめに何があるかだけを短く
PROMO_SUB = "過去10年の傾向・出走馬・AI予想の入口を1ページに"


PROMO: list[dict] = []  # build() で作る。案内の小窓（uiux.promo_box）の行き先の候補、先にあるほど優先


def promo_items(by_date: dict, days: int = 10) -> list[dict]:
    """案内の小窓（2026-12-21〜）の行き先：期間中ずっとの特集（有馬記念。AI予想を出したら予想へ）→
    この先 days 日のうちに行われるほかの特集（近い順）→ 今週末のまとめ。skip は「そのページ自身」とみなすパスの頭。"""
    lim = (datetime.strptime(TODAY, "%Y%m%d") + timedelta(days=days)).strftime("%Y%m%d")
    out: list[dict] = []
    for first, last, href, title, text, slug in FEATURES_PINNED:
        if not (first <= TODAY <= last and _col_ok(href)):
            continue
        nm, when = _feat_short(title)
        skip = [href.rsplit("-guide/", 1)[0] + "-", f"/graded/{slug}/"]
        p = _pinned_pred(by_date, last, slug) if slug else None
        if p:
            rp = race_path(last, p)
            hon = (p.get("marks") or {}).get("◎")
            done = not before_post(last, p)
            out.append({"href": rp, "to": "pinned-race", "kicker": "結果" if done else "AI予想を公開中", "skip": skip + [rp],
                        "head": re.sub(r"\d{4}$", "", nm) + ("の結果とAIの予想" if done else "のAI予想"),
                        "sub": ("AIの◎は何着だったか・払戻" if done else f"◎{hon} {horse_name(p, hon)}・全頭の評価点と買い目" if hon is not None
                                else "全頭の評価点と印")})
            out.append({"href": href, "to": "pinned", "head": f"{nm}の特集まとめ", "skip": skip})
        else:
            out.append({"href": href, "to": "pinned", "kicker": f"特集・{when}" if when else "特集", "head": f"{nm}の特集まとめ",
                        "sub": PROMO_SUB, "skip": skip})
    for last, href, title, text in FEATURES:
        if TODAY <= last <= lim and _col_ok(href) and all(o["href"] != href for o in out):
            nm, when = _feat_short(title)
            out.append({"href": href, "to": "feature", "kicker": f"特集・{when}" if when else "特集", "head": f"{nm}の特集まとめ",
                        "sub": PROMO_SUB, "skip": [href.rsplit("-guide/", 1)[0] + "-"]})
    out.append({"href": "/weekend/", "to": "weekend", "kicker": "毎週更新", "head": "今週末の競馬まとめ",
                "sub": "重賞のAI予想の公開状況・特集・先週の結果", "skip": ["/weekend/"]})
    return out


FEATURES = [  # トップに出す特集（期間限定）：(表示する最終日, リンク, 見出し, 説明)。日付の近い順に並べ、最初に当てはまる1つを出す
    ("20261115", "/column/eliza2026-guide/", "特集：エリザベス女王杯2026（11月15日）",
     "過去10年の全着順から、人気・枠・年齢・騎手の傾向と今年の出走馬をまとめた。"),
    ("20261122", "/column/mile2026-guide/", "特集：マイルチャンピオンシップ2026（11月22日）",
     "過去10年の全着順から、人気・枠・年齢・騎手の傾向と、2026年のマイル路線をまとめた。"),
    ("20261129", "/column/jc2026-guide/", "特集：ジャパンカップ2026（11月29日）",
     "過去10年の全着順から、人気・枠・年齢・前走・騎手の傾向と、カランダガン、ダノンデサイルなど有力馬を15本の記事でまとめた。"),
    ("20261206", "/column/champions-cup2026-guide/", "特集：チャンピオンズカップ2026（12月6日）",
     "過去10年の全着順から、人気・枠・年齢・騎手の傾向と、JBC・みやこSなど前哨戦の結果をまとめた。"),
    ("20261213", "/column/hanshin-jf2026-guide/", "特集：阪神ジュベナイルフィリーズ2026（12月13日）",
     "今年の2歳重賞の結果と、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧、登録馬をまとめた。"),
    ("20261220", "/column/asahi-hai-fs2026-guide/", "特集：朝日杯フューチュリティステークス2026（12月20日）",
     "今年の2歳重賞の結果と、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧、登録馬をまとめた。"),
    ("20261226", "/column/hopeful2026-guide/", "特集：ホープフルステークス・中山大障害2026（12月26日）",
     "2歳の中距離G1と障害のG1。今年の重賞の結果と、過去10年の傾向・勝ち馬・登録馬をまとめた。"),
    ("20261227", "/column/arima2026-guide/", "特集：有馬記念2026（12月27日）", ARIMA_TEXT),
    ("20261229", "/column/tokyo-daishoten2026-guide/", "特集：東京大賞典2026（12月29日）",
     "オメガパフュームの4連覇、2025年の地方馬の優勝など、過去10年の勝ち馬と前哨戦の結果をまとめた。"),
    # 2027年（日付はJRAが発表した2027年の重賞の一覧による。特集まとめは scraper/g1_hub_cols.py がレースの約5か月前から作る）
    ("20270104", "/column/nakayama-kimpai2027-guide/", "特集：中山金杯・京都金杯2027（1月4日）",
     "年明け最初の重賞。前哨戦の結果と、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270221", "/column/february-stakes2027-guide/", "特集：フェブラリーステークス2027（2月21日）",
     "その年最初のG1。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270328", "/column/takamatsunomiya-kinen2027-guide/", "特集：高松宮記念2027（3月28日）",
     "春のスプリントG1。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270404", "/column/osaka-hai2027-guide/", "特集：大阪杯2027（4月4日）",
     "春の中距離G1。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270411", "/column/oka-sho2027-guide/", "特集：桜花賞2027（4月11日）",
     "牝馬三冠の1戦目。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270418", "/column/satsuki-sho2027-guide/", "特集：皐月賞2027（4月18日）",
     "クラシック三冠の1戦目。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270502", "/column/tenno-sho-spring2027-guide/", "特集：天皇賞(春)2027（5月2日）",
     "芝3200mのG1。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270509", "/column/nhk-mile-cup2027-guide/", "特集：NHKマイルカップ2027（5月9日）",
     "3歳のマイルG1。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270516", "/column/victoria-mile2027-guide/", "特集：ヴィクトリアマイル2027（5月16日）",
     "春の牝馬のG1。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270523", "/column/oaks2027-guide/", "特集：オークス2027（5月23日）",
     "牝馬三冠の2戦目。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270530", "/column/derby2027-guide/", "特集：日本ダービー2027（5月30日）",
     "3歳馬の頂点を決めるG1。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270606", "/column/yasuda-kinen2027-guide/", "特集：安田記念2027（6月6日）",
     "春のマイルG1。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
    ("20270613", "/column/takarazuka-kinen2027-guide/", "特集：宝塚記念2027（6月13日）",
     "上半期のグランプリ。前哨戦の日程と結果、過去10年の人気・枠・騎手の傾向、勝ち馬の一覧をまとめた。"),
]
FEATURE_HUBS = (("2027", "/column/g1-nittei-2027/", "2027年のG1日程を見る"), ("2026", "/column/aki-g1-2026/", "秋のG1特集をすべて見る"))  # 特集の一覧（年ごと。バナーの末尾にリンクする）


def feature_banner() -> str:
    _ok = _col_ok
    out = ""
    for last, href, title, text in FEATURES:
        if TODAY <= last and _ok(href):
            hub = next((f"　<a href='{h}'>{esc(t)}</a>" for y, h, t in FEATURE_HUBS
                        if last[:4] == y and _ok(h)), "")
            pinned = {h for f_, l_, h, *_ in FEATURES_PINNED if f_ <= TODAY <= l_}
            if href not in pinned:  # 期間中ずっとの特集は、トップの最初の画面に出している（pinned_top）
                out = f"<p class='notice feature'><a href='{href}'><b>{esc(title)}</b></a>　{esc(text)}{hub}</p>"
            break
    return out


def payout_html(p: dict, hits) -> str:
    """終わったレースの全券種の払戻金（100円あたり）。このサイトの買い目で当たった組み合わせに印を付ける（2026-12-04〜）。"""
    rows = sitekit.payout_rows((p.get("_result") or {}).get("payouts"), hits)
    if not rows:
        return ""
    trs = "".join(
        ("<tr class='won'>" if x["won"] else "<tr>")
        + (f"<th scope='row' rowspan='{x['span']}'>{esc(x['type'])}</th>" if x["span"] else "")
        + f"<td>{esc(x['combo'])}{'<small>このサイトの的中</small>' if x['won'] else ''}</td><td class='num'>{x['yen']:,}円</td></tr>"
        for x in rows)
    return ("<h3>払戻金</h3><div class='scroll payw'><table class='pay'><thead><tr><th>券種</th><th>組み合わせ</th><th>払戻（100円あたり）</th></tr></thead>"
            f"<tbody>{trs}</tbody></table></div>")


def pre_odds(date: str, p: dict) -> bool:
    """オッズが出る前に作った予想で、まだ結果が出ていないか（当日朝・発走前にオッズで見直す）。"""
    if p.get("confidence") == "見送り" or date < TODAY or (p.get("_result") or {}).get("payouts"):
        return False
    return (p.get("blend") or {}).get("kind") == "評価点のみ"


def pre_odds_notice(date: str, p: dict) -> str:
    if not pre_odds(date, p):
        return ""
    return ("<p class='notice pre-odds'>この予想は単勝オッズが出る前（前日夜）に作ったもの。オッズが出たら（中央は当日朝、地方は発走の90〜22分前）、"
            "オッズを入れて◎・自信度・買い目（買うかどうか、3連複かワイドか、相手の馬）を決め直す。変わったときはこのページの更新履歴に残る。</p>")


def race_og(date: str, p: dict) -> str:
    """直近 OG_DAYS 日のレースは専用の共有画像を作る。"""
    cutoff = (now_jst() - timedelta(days=OG_DAYS)).strftime("%Y%m%d")
    if date < cutoff:
        return "/og/default.jpg"
    r = p["_race"]
    rel = f"/og/{date}/{VENUE_SLUG.get(venue_of(p), 'venue')}-{race_no(p):02d}.jpg"
    marks = [] if p.get("confidence") == "見送り" else [
        (m, str(n), horse_name(p, n)) for m in ("◎", "〇", "▲") for n in [p.get("marks", {}).get(m)] if n is not None]
    sc = scored(p)
    res = None
    if sc and sc["stake"]:
        res = ((f"的中 回収率{roi_txt(sc['stake'], sc['return'])}", sc["return"] >= sc["stake"]) if is_hit(sc) else ("不的中", False))
    meta = "・".join(x for x in [f"{r['post_time']}発走" if r.get("post_time") else "",
                                f"{r.get('surface') or ''}{r.get('distance')}m" if r.get("distance") else "",
                                f"{r.get('field')}頭" if r.get("field") else ""] if x)
    og.race_image(OUT / rel.lstrip("/"), f"{fmt_date(date)} {VENUE_NAME.get(venue_of(p), venue_of(p))}",
                  f"{race_label(p)} AI予想", meta, marks, p.get("confidence") or "", res,
                  bg=race_pic(race_label(p), venue_of(p), r.get("surface") or "", r.get("distance"), r.get("post_time") or "", date))
    return rel


def redirect_page(to: str) -> str:
    return (f'<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="robots" content="noindex">'
            f'<link rel="canonical" href="{BASE_URL}{to}"><meta http-equiv="refresh" content="0; url={to}">'
            f'<title>移動しました</title></head><body><a href="{to}">こちらへ移動しました</a></body></html>')


# ---------------- 一覧 ----------------
GRADE_CLASS = {"G1": "g1", "G2": "g2", "G3": "g3", "J・G1": "g1", "J・G2": "g2", "J・G3": "g3", "L": "gl"}


def grade_badge(p: dict) -> str:
    g = extra.grade_of(p["_race"], p.get("race_name") or p["_race"].get("race_name") or "")
    if not g:
        return ""
    cls = GRADE_CLASS.get(g, "gj")
    return f"<span class='gr {cls}'>{esc(g)}</span>"


def race_short(p: dict, n: int = 18) -> str:
    """一覧用の短いレース名（重賞は正式名、それ以外は条件名を切り詰め）。"""
    name = p.get("race_name") or p["_race"].get("race_name") or p["_race"].get("title_text") or ""
    name = " ".join(extra.nfkc(name).split())
    g = extra.grade_of(p["_race"], name)  # 格付けは整える前の名前で見る（「重賞」の語で見分けるレースがある）
    name = extra.clean_name(name) if g else sitekit.tidy_race_name(name)
    return name[:n] + ("…" if len(name) > n else "")


def race_cond(p: dict) -> str:
    r = p["_race"]
    return " ".join(x for x in (f"{r.get('surface') or ''}{r.get('distance')}m" if r.get("distance") else "",
                                f"{r.get('field')}頭" if r.get("field") else "") if x)


ALL_DATES: list[str] = []
DAY_N: dict[str, int] = {}  # 日付 → 公開した予想のレース数（main が入れる）
LINK_HORSES: set = set()
INDEXNOW_SUFFIX: dict = {}  # ページ → 更新日に足す印（結果が出たレースの "r" など）。Bingなどへの更新のお知らせ（site/indexnow.py）で「変わった」と分かるように
LINK_JOCKEYS: set = set()
LINK_COURSES: set = set()
FEED_EXTRA: list = []
VENUE_PIC = {"東京": "turf", "京都": "turf", "中山": "turf", "阪神": "turf", "新潟": "turf", "福島": "turf", "中京": "turf", "小倉": "turf", "札幌": "turf", "函館": "turf", "帯広": "banei"}


def date_tabs(date: str) -> str:
    """前日・当日・翌日の切り替え（予想がある日だけ）。"""
    ds = sorted(ALL_DATES)
    if date not in ds:
        return ""
    i = ds.index(date)
    items = []
    shown = ds[max(0, i - 2): i + 2]
    for k, d in enumerate(shown):
        href = "/" if d == TODAY else day_path(d)
        lbl = f"{int(d[4:6])}/{int(d[6:8])}({'月火水木金土日'[datetime(int(d[:4]), int(d[4:6]), int(d[6:8])).weekday()]})"
        # 4日分あるときは、スマホでは一番古い日を出さない（「過去の日付」まで画面に収める）
        cls = " ".join(x for x in ("on" if d == date else "", "old" if k == 0 and len(shown) >= 4 and d != date else "") if x)
        items.append(f"<a href='{href}' class='{cls}'>{esc(lbl)}{'<small>今日</small>' if d == TODAY else ''}</a>")
    return f"<nav class='dtabs' aria-label='日付'>{''.join(items)}<a href='/days/' class='more'>過去の日付</a></nav>"


def hero(date: str, preds: list[dict]) -> tuple[str, str | None]:
    """その日の目玉レース：発走前の重賞があればそれ、無ければ勝負レースの1位。"""
    cand = [p for p in preds if p.get("confidence") != "見送り" and extra.grade_of(p["_race"], p.get("race_name") or p["_race"].get("race_name") or "")]
    cand = [p for p in cand if not scored(p) and not cancelled(p)] or cand  # 発走前の重賞を先に（取りやめは「これから」ではない）
    pk = picks(preds, 1)
    p = (sorted(cand, key=lambda q: q["_race"].get("post_time") or "99")[0] if cand else (pk[0] if pk else None))
    if not p:
        return "", None
    hon = p["marks"].get("◎")
    if hon is None:
        return "", None
    r = p["_race"]
    sc = scored(p)
    wp, od, val = honmei_value(p)
    marks = "".join(f"<span><b>{m}</b>{p['marks'][m]} {esc(horse_name(p, p['marks'][m]))}</span>" for m in ("◎", "〇", "▲") if p["marks"].get(m) is not None)
    if cancelled(p):
        res = f"<p class='hres'>{VOID_TXT}（馬券は返還）</p>"
    elif sc and sc["stake"]:
        top = top_txt(sc)
        res = (f"<p class='hres {'hit' if is_hit(sc) and sc['return'] >= sc['stake'] else 'tg' if is_hit(sc) else 'miss'}'>結果 {esc(top)}　"
               f"{'的中' if is_hit(sc) else '不的中'}　回収率{roi_txt(sc['stake'], sc['return'])}</p>")
    else:
        res = f"<p class='hres'>{esc(r.get('post_time') or '')}発走" + (f"　{'補正勝率' if p.get('blend') else '想定勝率'}{wp:.0f}%" if wp is not None else "") + (f"　単勝{od:.1f}倍" if od else "") + "</p>"
    img = race_og(date, p)
    vs = webp_variants(OUT / img.lstrip("/"), (OUT / img.lstrip("/")).parent, widths=(600,)) if img != "/og/default.jpg" else []
    hero_src = f"<source type='image/webp' srcset='{str(Path(img).parent)}/{vs[0][1]}'>" if vs else ""
    lbl = "今日の重賞" if (extra.grade_of(r, p.get("race_name") or r.get("race_name") or "") and date == TODAY) else "注目レース" if extra.grade_of(r, p.get("race_name") or r.get("race_name") or "") else "今日の勝負レース" if date == TODAY else "この日の勝負レース"
    return (f"<section class='hero'><a href='{race_path(date, p)}'><picture>{hero_src}<img src='{img}' alt='{esc(extra.nfkc(race_label(p)))}のAI予想' width='600' height='315' loading='eager' fetchpriority='high'></picture></a>"
            f"<div class='hbody'><p class='hlabel'>{lbl}{grade_badge(p)}</p>"
            f"<h2><a href='{race_path(date, p)}'>{esc(extra.nfkc(race_label(p)))}</a></h2><p class='meta'>{esc(race_cond(p))}　自信度 <span class='conf c{esc(p.get('confidence'))}'>{esc(p.get('confidence'))}</span></p>"
            f"<p class='hmarks'>{marks}</p>{res}</div></section>"), p["race_id"]


def score_bar(score) -> str:
    """評価点（45点満点）と、その長さの棒。"""
    if score is None:
        return "-"
    try:
        w = max(0, min(100, round(100 * float(score) / 45)))
    except (TypeError, ValueError):
        return esc(score)
    return f"<b>{esc(score)}</b><i class='sbar' aria-hidden='true'><i style='width:{w}%'></i></i>"


def link_horse(name) -> str:
    nm = extra.nfkc(name or "").replace(" ", "")
    return f"<a href='/horse/{extra.short_id(nm)}/'>{esc(name)}</a>" if nm in LINK_HORSES else esc(name)


def link_jockey(name) -> str:
    nm = extra.nfkc(name or "").replace(" ", "")
    return f"<a href='/jockey/{extra.short_id(nm)}/'>{esc(name)}</a>" if nm in LINK_JOCKEYS else esc(name)


def course_link(p: dict) -> str:
    r = p["_race"]
    if not r.get("distance"):
        return ""
    surf = "turf" if r.get("surface") == "芝" else "jump" if r.get("surface") == "障" else "dirt"
    key = f"{VENUE_SLUG.get(venue_of(p), 'venue')}-{surf}-{int(r['distance'])}"
    if key not in LINK_COURSES:
        return ""
    return f"　<a href='/course/{key}/'>このコースの傾向</a>"


def ref_combos(p) -> str:
    """◎と〇・▲の参考の組み合わせ（ワイド・馬連）。買い目ではなく、成績にも数えない（2026-11-24から）。
    ワイド◎-〇を買うレース（自信度C）では、買い目と同じ組み合わせは出さない（AIと人気の見立てが割れて
    買わなかったレースでは、ワイド◎-〇も参考に出る）。"""
    m = p.get("marks") or {}

    def first(v):
        return v[0] if isinstance(v, list) and v else (None if isinstance(v, list) else v)

    h, o, s = first(m.get("◎")), first(m.get("〇")), first(m.get("▲"))
    if p.get("confidence") == "見送り" or h is None or o is None:
        return ""
    pay = (p.get("_result") or {}).get("payouts") or {}

    def key(a, b):
        return "-".join(str(x) for x in sorted([a, b], key=lambda x: int(x)))

    def paid(kind, combo):
        for x in pay.get(kind, []) or []:
            try:
                if key(*str(x.get("combo")).split("-")) == combo:
                    return x.get("yen")
            except (TypeError, ValueError):
                pass
        return None

    try:
        items = [("ワイド", key(h, o)), ("馬連", key(h, o))] + ([("ワイド", key(h, s))] if s is not None else [])
        bought = {(b.get("type"), key(*str(b.get("combo")).split("-"))) for b in p.get("bets") or [] if str(b.get("combo")).count("-") == 1}
    except (TypeError, ValueError):
        return ""
    items = [x for x in items if x not in bought]
    if not items:
        return ""
    done = bool(pay.get("ワイド") or pay.get("馬連"))
    lis = ""
    for kind, combo in items:
        y = paid(kind, combo) if done else None
        lis += (f"<li class='{'won' if y else ''}'>{kind} {esc(combo)}"
                + (f"<span class='bo'>{'的中 ' + format(y, ',') + '円' if y else '外れ'}</span>" if done else "") + "</li>")
    return ("<div class='refc'><h3>ほかの組み合わせ（参考）</h3>"
            f"<ul class='bets ref'>{lis}</ul>"
            "<p class='betnote'>◎と〇・▲の組み合わせ。このサイトの買い目ではなく、成績にも数えない。</p></div>")


def plain_line(p: dict) -> str:
    """初めての人向けの一言要約。印と買い目の型から機械的に作る。"""
    m = p.get("marks", {})
    hon = m.get("◎")
    if hon is None or p.get("confidence") == "見送り":
        return "<p class='plain'>一言でいうと：データ不足のため、このレースは買い目を出していない。</p>"
    rest = "・".join(f"{k}{m[k]}{horse_name(p, m[k])}" for k in ("〇", "▲") if m.get(k) is not None)
    bets = p.get("bets", [])
    kinds = []
    for b in bets:
        if b["type"] not in kinds:
            kinds.append(b["type"])
    if bets:
        bt = "買い目は" + "・".join(kinds) + f"で{len(bets)}点（各100円）"
    elif p.get("bet_note") == strategy._BT.SPLIT_NOTE:
        bt = "買い目は出していない（AIと人気の見立てが割れたため）"
    else:
        bt = "買い目は出していない"
    return (f"<p class='plain'>一言でいうと：本命は<b>◎{hon} {esc(horse_name(p, hon))}</b>" + (f"、相手は{esc(rest)}" if rest else "")
            + f"。{esc(bt)}。自信度{esc(p.get('confidence'))}。</p>")


FIN_ATTR = " data-fin='1'"  # 一覧の行：このレースの結果は、このページを作った時点で出ている（買い目が無く、的中・不的中の印が付かないレースも）


def result_out(p: dict) -> bool:
    """単勝の払戻が出た、または取りやめ。トップの「新しいレース結果が出ています」（app.js）が /vsdata/ を見る条件と同じ。"""
    r = versus.race_result(p.get("_result") or {}, [])
    return bool(r["win"]) or r["state"] == "void"


def race_item(date: str, p: dict) -> str:
    sc = scored(p)
    badge = ""
    if cancelled(p):  # 取りやめ：印を出しておく（無いと、画面のスクリプトが発走時刻のあとに「結果待ち」を足す）
        badge = f"<span class='res void'>{VOID_TXT}</span>"
    elif sc and sc["stake"]:
        cls, txt = sitekit.result_badge(sc["stake"], sc["return"], roi_txt(sc["stake"], sc["return"]), is_hit(sc))
        head, _, tail = txt.partition(" ")
        badge = f"<span class='res {cls}'>{esc(head)} <small>{esc(tail)}</small></span>"
    elif p.get("confidence") != "見送り" and not p.get("bets"):
        # 印だけのレース：結果が出たあとも「結果待ち」のままに見えていた（買っていないので的中・不的中が無い。2026-12-24）
        fin = str((sc or {}).get("honmei_finish") or "")
        badge = f"<span class='res {'void' if sc else 'nobet'}'>買い目なし{f' <small>◎は{fin}着</small>' if fin.isdigit() else ''}</span>"
    hon = p.get("marks", {}).get("◎")
    # 見送りの行は、右の印が「見送り」なので、◎の欄は「買い目なし」にする（同じ言葉が2つ並んでいた。2026-12-07）
    hon_txt = "買い目なし" if p.get("confidence") == "見送り" else f"◎{hon} {horse_name(p, hon)}"
    odds_txt = ""
    if hon is not None and p.get("confidence") != "見送り":
        hh = next((h for h in p["_race"].get("horses", []) or [] if h.get("number") == hon), None)
        if hh and hh.get("odds"):
            odds_txt = f"<small class='odds'>{hh['odds']}倍{f'・{hh['popularity']}人気' if hh.get('popularity') else ''}</small>"
    if pre_odds(date, p):
        odds_txt += "<small class='odds pre'>オッズ反映前</small>"
    pt = p["_race"].get("post_time") or ""
    hon_html = esc(hon_txt).replace("◎", "<b class='hm'>◎</b>", 1)
    return (f"<li data-conf='{esc(p.get('confidence'))}' data-venue='{esc(venue_of(p))}' data-post='{date}{pt.replace(':', '')}'{FIN_ATTR if result_out(p) else ''}>"
            f"<a href='{race_path(date, p)}'>{race_when(p)}"
            f"<span class='rinfo'><span class='rname'>{esc(race_short(p, 30))}{grade_badge(p)}{'<span class=\'gensen\'>厳選</span>' if p.get('confidence') == 'A' and date >= HONMEI_FROM else ''}</span>"
            f"<span class='rsub'>{esc(race_cond(p))}</span></span>"
            f"<span class='hon'>{hon_html}{' ' + odds_txt if odds_txt else ''}</span>"
            f"<span class='conf c{esc(p.get('confidence'))}'>{esc(p.get('confidence'))}</span>{badge}</a></li>")


def race_when(p: dict) -> str:
    """一覧の左の欄：発走時刻と、競馬場・レース番号。"""
    return (f"<span class='rtime'><b>{esc(p['_race'].get('post_time') or '')}</b>"
            f"<small>{esc(VENUE_NAME.get(venue_of(p), venue_of(p)))} <span class='rb'>{race_no(p)}R</span></small></span>")


def day_stats(preds: list[dict]) -> tuple[int, int]:
    done = [p["_score"] for p in preds if p.get("_score") and "stake" in p["_score"] and not p["_score"].get("voided")]
    return sum(s["stake"] for s in done), sum(s["return"] for s in done)


def filters(preds: list[dict], extra_html: str = "") -> str:
    """一覧の上の切り替え：競馬場（レース数つき）と、「絞り込み」の中に自信度・競馬場ごとのページ。"""
    n: dict[str, int] = defaultdict(int)
    for p in preds:
        n[venue_of(p)] += 1
    vb = "".join(f"<button type='button' data-venue='{esc(v)}'>{esc(VENUE_NAME.get(v, v))}<small>{n[v]}</small></button>" for v in sorted(n))
    return (f"<div class='rbar'><div class='filters vtabs' data-kind='venue'><button type='button' class='on' data-venue='all'>すべて<small>{len(preds)}</small></button>{vb}</div>"
            f"<details class='fbox'><summary>{design.icon('filter', 20)}<span class='fl'>絞り込み</span></summary>"
            "<div class='filters' data-kind='conf'><button type='button' class='on' data-conf='all'>全自信度</button><button type='button' data-conf='A'>A（厳選）</button>"
            "<button type='button' data-conf='B'>B</button><button type='button' data-conf='C'>C</button><button type='button' data-conf='見送り'>見送り</button></div>"
            f"{extra_html}</details></div>")


def scoreboard(date: str, preds: list[dict]) -> str:
    """当日のここまでの成績（レースが確定するたびに更新）。"""
    # 見送りと買い目0点（印だけ）のレースは購入していないので、的中率の分母に入れない
    bet_all = [p for p in preds if p.get("confidence") != "見送り" and p.get("bets")]
    # 取りやめのレース（馬券は返還）は結果が出ないので、分母に入れない。入れると、その日がずっと「集計の途中」に見える
    off = [p for p in bet_all if cancelled(p)]
    bet = [p for p in bet_all if not cancelled(p)]
    done = [scored(p) for p in bet if scored(p)]
    if not done:
        return (f"<p class='meta live0'>当日の成績：結果が出たレース 0／{len(bet)}{f'（{VOID_TXT}{len(off)}レースは数えない）' if off else ''}。"
                + ("最初のレースの結果が出ると、的中数と回収率がここに出る。" if bet else "") + "</p>")
    st, rt = sum(s["stake"] for s in done), sum(s["return"] for s in done)
    hit = sum(1 for s in done if is_hit(s))
    win = sum(1 for s in done if str(s.get("honmei_finish")) == "1")
    top3 = sum(1 for s in done if str(s.get("honmei_finish")) in ("1", "2", "3"))
    rows = []
    for v in sorted({venue_of(p) for p in bet_all}):
        vb = [p for p in bet if venue_of(p) == v]
        vd = [scored(p) for p in vb if scored(p)]
        vo = sum(1 for p in off if venue_of(p) == v)
        vs, vr = sum(s["stake"] for s in vd), sum(s["return"] for s in vd)
        rows.append(f"<tr><td>{esc(VENUE_NAME.get(v, v))}</td><td>{len(vd)}／{len(vb)}{f'<small>{VOID_TXT}{vo}</small>' if vo else ''}</td>"
                    f"<td>{sum(1 for s in vd if is_hit(s))}</td><td>{roi_txt(vs, vr)}</td><td>{vr - vs:+,}円</td></tr>")
    upd = SCORE_UPDATED.get(date)
    return (f"<section class='card live'><h2>当日の成績{f'（{esc(upd)}時点）' if upd else ''}</h2>"
            f"<div class='kpis'><div><b>{len(done)}／{len(bet)}</b><span>結果が出たレース</span></div>"
            f"<div><b>{hit}</b><span>的中レース（{100 * hit / len(done):.0f}%）・うちプラス{sum(1 for s in done if s['return'] > s['stake'])}</span></div>"
            f"<div><b>{roi_txt(st, rt)}</b><span>当日回収率</span></div>"
            f"<div><b>{rt - st:+,}円</b><span>収支（購入{st:,}円）</span></div>"
            f"<div><b>{win}・{top3}</b><span>◎の1着・3着内</span></div></div>"
            + (f"<p class='meta'>このほかに{len(off)}レースが{VOID_TXT}（馬券は返還）。成績には数えていない。</p>" if off else "")
            + f"<div class='scroll wr'><table><thead><tr><th>場</th><th>終了</th><th>的中</th><th>回収率</th><th>収支</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>"
            f"<p class='meta'>レースの結果が出るたびに自動で更新（数分おき）。買い目を1点100円ずつ買った計算で、買い目を出さなかった「見送り」のレースは含まない。</p></section>")


CONF_RANK = {"A": 3, "B": 2, "C": 1}


def ai_top_line(p: dict) -> str:
    """AIの評価点1位が◎（補正勝率1位）と違うとき、その馬を示す。"""
    bl = p.get("blend") or {}
    top, hon = bl.get("ai_top"), (p.get("marks") or {}).get("◎")
    if top is None or hon is None or int(top) == int(hon):
        return ""
    sc = {h.get("number"): h.get("score") for h in p.get("horses", [])}
    return (f"<p class='aitop'>AIの評価点1位は<b>{top} {esc(horse_name(p, top))}</b>（評価点{esc(sc.get(top))}）。"
            f"本命はオッズとAIの評価を合わせた補正勝率で決めており、◎{hon}は補正勝率{bl.get('honmei_pct')}%で1位。"
            f"オッズを見ないAIの見立てでは{top}番が上。</p>")


def honmei_value(p: dict) -> tuple[float | None, float | None, float | None]:
    """◎の勝つ確率（補正勝率があればそれ、無ければAIの想定勝率）・単勝オッズ・期待値（勝率×オッズ）。"""
    hon = p.get("marks", {}).get("◎")
    if hon is None:
        return None, None, None
    wp = next((h.get("adj_pct") if isinstance(h.get("adj_pct"), (int, float)) else h.get("win_pct")
               for h in p.get("horses", []) if h.get("number") == hon), None)
    od = next((h.get("odds") for h in p["_race"].get("horses", []) or [] if h.get("number") == hon), None)
    try:
        wp = float(wp) if wp is not None else None
        od = float(od) if od else None
    except (TypeError, ValueError):
        wp, od = None, None
    val = round(wp / 100 * od, 2) if wp is not None and od else None
    return wp, od, val


def picks(preds: list[dict], n: int = 3) -> list[dict]:
    """その日の勝負レース：的中しやすい順（自信度、◎の人気、中央、重賞、想定勝率で加点）。
    期待値（勝率×オッズ）順にしないのは、これまでの成績で期待値が高い区分ほど回収率が低かったため（/strategy/ 参照）。"""
    cand = []
    for p in preds:
        if p.get("confidence") == "見送り" or p.get("marks", {}).get("◎") is None:
            continue
        wp, od, val = honmei_value(p)
        hon = p["marks"]["◎"]
        pop = next((h.get("popularity") for h in p["_race"].get("horses", []) or [] if h.get("number") == hon), None)
        g = extra.grade_of(p["_race"], p.get("race_name") or p["_race"].get("race_name") or "")
        score = 2.0 * CONF_RANK.get(p.get("confidence"), 0)
        score += 1.5 if str(p["race_id"]).startswith("jra_") else 0
        score += 1.0 if g else 0
        score += {1: 2.0, 2: 1.5, 3: 1.5}.get(pop, 0.5 if pop and pop <= 6 else 0)
        score += min(wp or 0, 40) / 40
        cand.append((score, p))
    cand.sort(key=lambda x: x[0], reverse=True)
    return [p for _, p in cand[:n]]


def picks_html(date: str, preds: list[dict], today: bool, exclude: str | None = None) -> str:
    ps = [p for p in picks(preds, 4) if p['race_id'] != exclude][:3]
    if len(ps) < 2:
        return ""
    items = []
    for p in ps:
        hon = p["marks"]["◎"]
        wp, od, val = honmei_value(p)
        sc = scored(p)
        if cancelled(p):
            res = f"<span class='res void'>{VOID_TXT}</span>"
        elif sc and sc["stake"]:
            res = (f"<span class='res miss'>不的中</span>" if not is_hit(sc) else
                   f"<span class='res {'tg' if sc['return'] < sc['stake'] else 'hit'}'>的中 回収率{roi_txt(sc['stake'], sc['return'])}</span>")
        else:
            res = f"<span class='res wait'>{esc(p['_race'].get('post_time') or '')}発走</span>"
        meta = "・".join(x for x in (f"{'補正勝率' if p.get('blend') else '想定勝率'}{wp:.0f}%" if wp is not None else "", f"単勝{od:.1f}倍" if od else "",
                                     f"期待値{val:.2f}" if val is not None else "") if x)
        items.append(f"<li><a href='{race_path(date, p)}'><span class='rno'>{esc(extra.nfkc(race_label(p)))}</span>"
                     f"<span class='hon'>◎{hon} {esc(horse_name(p, hon))}</span><span class='conf c{esc(p.get('confidence'))}'>{esc(p.get('confidence'))}</span>"
                     f"{res}<span class='meta'>{esc(meta)}</span></a></li>")
    return (f"<section class='card picks'><h2>{'今日' if today else 'この日'}の{'ほかの' if exclude else ''}勝負レース</h2><ul class='races'>{''.join(items)}</ul>"
            f"<p class='meta'>AIが「当てやすい」と見た3レース。自信度や◎の人気などから選んでいる（配当が高い順ではない）。買い方ごとの回収率は<a href='/strategy/'>買い方別</a>へ。</p></section>")


GENSEN: dict = {}
IPPEN_BY_RACE: dict[tuple[str, str], list[dict]] = {}


def ippen_line(date: str, p: dict) -> str:
    """レースページ：このレースの一変候補（実験・成績に数えない）。"""
    rows = IPPEN_BY_RACE.get((date, p["race_id"])) or []
    if not rows:
        return ""
    mk = {int(n): m for m, v in (p.get("marks") or {}).items() for n in (v if isinstance(v, list) else [v]) if n is not None}
    items = "".join(f"<li><b>{r['number']}</b> {esc(r.get('name'))}{('（' + esc(mk[r['number']]) + '）') if r['number'] in mk else ''}："
                    + "・".join(esc(IPPEN.TYPES[t]) for t in r["types"]) + "</li>" for r in rows)
    return (f"<section class='card ippen'><h2>実験中の狙い馬<small>予想と成績には使っていない</small></h2><ul>{items}</ul>"
            f"<p class='meta'>{term('ippen', '一変候補')}（休み明け・前走の大敗など）と、AIの評価点1位なのに◎にならなかった馬を毎日記録している。効果があるかは<a href='/ippen/'>実験中の狙い馬</a>で判定中。</p></section>")


def _ippen_table(stats: dict) -> str:
    def ci(v, lo_hi):
        return f"{v:.0f}%<small>（{lo_hi[0]:.0f}〜{lo_hi[1]:.0f}）</small>"
    rows = []
    for k, label in IPPEN.TYPES.items():
        st = stats.get(k) or {"n": 0}
        if not st["n"]:
            rows.append(f"<tr><td>{esc(label)}</td><td>0</td><td>―</td><td>―</td><td>―</td><td>―</td></tr>")
            continue
        rows.append(f"<tr><td>{esc(label)}</td><td>{st['n']}</td><td>{st['win']:.1f}%</td><td>{st['top3']:.1f}%</td>"
                    f"<td>{ci(st['tan_roi'], st['tan_ci'])}</td><td>{ci(st['fuku_roi'], st['fuku_ci'])}</td></tr>")
    return ("<div class='scroll wr'><table><thead><tr><th>条件</th><th>頭数</th><th>勝率</th><th>3着内率</th><th>単勝回収率（95%区間）</th><th>複勝回収率（95%区間）</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table></div>")


def ippen_page(by_date: dict) -> str:
    card_dates = sorted(x.name for x in (ROOT / "data" / "races").iterdir() if x.is_dir() and x.name.isdigit())
    fwd, back = defaultdict(list), defaultdict(list)
    back_dates = [d for d in card_dates if d < IPPEN.FORWARD_FROM]
    fwd_dates = [d for d in card_dates if d >= IPPEN.FORWARD_FROM]
    for d in card_dates:
        for r in IPPEN.outcomes(d, IPPEN.load(d)):
            for t in r["types"]:
                (fwd if d >= IPPEN.FORWARD_FROM else back)[t].append(r)
    fs = {k: IPPEN.summarize(v) for k, v in fwd.items()}
    bs = {k: IPPEN.summarize(v) for k, v in back.items()}
    since = f"{int(IPPEN.FORWARD_FROM[4:6])}月{int(IPPEN.FORWARD_FROM[6:8])}日"
    left = [f"{IPPEN.TYPES[k].split('（')[0]}はあと{max(0, IPPEN.JUDGE_N - (fs.get(k) or {}).get('n', 0))}頭" for k in IPPEN.TYPES]
    # 最新日の候補（予想ページがあればリンク）
    pred_of = {(d, q["race_id"]): q for d, ps in by_date.items() for q in ps}
    latest = max((d for d in fwd_dates if (ROOT / "data" / "ippen" / f"{d}.json").exists()), default=None)
    lst = ""
    if latest:
        rows = IPPEN.load(latest)
        by_race = defaultdict(list)
        for r in rows:
            by_race[r["race_id"]].append(r)
        items = []
        for rid, rs in by_race.items():
            q = pred_of.get((latest, rid))
            r0 = rs[0]
            lab = f"{VENUE_NAME.get(r0.get('venue'), r0.get('venue') or '')} {r0.get('race_no')}R" + (f"（{r0['post_time']}）" if r0.get("post_time") else "")
            lab_html = f"<a href='{race_path(latest, q)}'>{esc(lab)}</a>" if q else esc(lab)
            hs = "、".join(f"{r['number']} {esc(r.get('name'))}（" + "・".join(esc(IPPEN.TYPES[t].split('（')[0]) for t in r["types"]) + "）" for r in rs)
            items.append(f"<li>{lab_html}：{hs}</li>")
        lst = (f"<section class='card'><h2>{fmt_date(latest)}の記録<small>{len(rows)}頭</small></h2>"
               f"<ul class='ippen-list'>{''.join(items)}</ul><p class='meta'>発走20分前を過ぎたレースの記録は書き換えない。人気薄の判定は発走前の単勝オッズで更新する。</p></section>")
    back_range = f"{fmt_date(back_dates[0])}〜{fmt_date(back_dates[-1])}" if back_dates else ""
    body = f"""<p class="crumb"><a href="/">トップ</a> › <a href="/results/">成績</a> › 実験中の狙い馬</p>
<h1>実験中の狙い馬<small>一変候補とAIの独自評価・成績に数えない</small></h1>
<p class="answer">休み明けや前走の大敗などで人気を落とし、成績が一変するかもしれない馬（一変候補）と、AIがオッズと違う見方をした馬を、条件を先に決めて{since}から毎日記録している。AIの印・買い目・成績には使っていない。条件ごとに{IPPEN.JUDGE_N}頭たまったら、単勝・複勝の回収率で効果を判定する（判定まで、{esc('、'.join(left))}）。</p>
<section class="card"><h2>条件</h2><ul>
<li><b>休み明け（90日超）</b>：前走から90日を超えて間が空いた馬</li>
<li><b>前走大敗からの巻き返し</b>：前走が下位3分の1の着順（6頭立て以上）だが、その前の4走に上位4分の1以内の好走がある馬</li>
<li><b>前走で人気を裏切った人気薄</b>：前走1〜3番人気で6着以下に負け、今回は4番人気以下の馬</li>
<li><b>AIの評価点1位（◎ではない馬）</b>：AIが自分の評価で1位にしたのに、単勝オッズを合わせた{term('adjpct', '補正勝率')}では◎にならなかった馬（AIがオッズと違う見方をした馬。11月11日に追加）</li></ul>
<p class="meta">条件は出馬表（近走の成績と単勝オッズ）とAIの評価点だけで決まり、レースの結果は使わない。1頭が複数の条件に当てはまることがある。</p></section>
<section class="card"><h2>{since}からの記録</h2>{_ippen_table(fs)}
<p class="meta">各100円で単勝・複勝を買った計算。かっこ内は、偶然のぶれを考えた95%の範囲（ブートストラップ法）。範囲の下限が100%を超えた条件だけ、予想に取り入れるかを検討する。</p></section>
{lst}
<section class="card"><h2>参考：過去の出馬表に当てはめた場合</h2>{_ippen_table(bs)}
<p class="meta">{esc(back_range)}の出馬表に同じ条件を当てはめた数字。この期間を見てから実験を決めたので、判定には使わない。</p></section>
<p class="meta">ここに載る馬は買い目ではない。予想の方法は<a href="/about/">予想の方法</a>、全体の成績は<a href="/results/">成績</a>へ。</p>"""
    return page(f"実験中の狙い馬：一変候補とAIの独自評価の記録 | {SITE_NAME}", body, "/ippen/",
                desc="休み明け・前走大敗からの巻き返し・前走で人気を裏切った人気薄と、AIの評価点1位なのに◎にならなかった馬を毎日記録し、単勝・複勝の回収率で効果を検証する実験。AIの予想と成績には使っていない。")


def gensen_stats(by_date: dict, led: list[dict]) -> dict:
    """厳選レース（自信度A）の成績。実績は GENSEN_FROM から、参考は それより前のレースに今の決め方（補正勝率の◎・自信度Aは3連複 ◎→〇▲→〇▲△）を当てはめたもの。"""
    arows = [r for r in led if r["date"] >= GENSEN_FROM and r.get("confidence") == "A"]
    act = totals(arows)
    cum, cs, cr = [], 0, 0
    for d in sorted({r["date"] for r in arows}):
        cs += sum(int(r["stake"]) for r in arows if r["date"] == d); cr += sum(int(r["return"]) for r in arows if r["date"] == d)
        cum.append((d, 100 * cr / cs if cs else 100))
    n = st = rt = top3 = win = 0
    for d, ps in by_date.items():
        if not (STATS_FROM <= d < GENSEN_FROM):
            continue
        for p in ps:
            sc, res = scored(p), p.get("_result") or {}
            if not sc or not sc["stake"] or not res.get("payouts"):
                continue
            try:
                q = strategy._BL.blend(p, p["_race"])
            except Exception:  # noqa: BLE001
                q = None
            if not q or q.get("confidence") != "A":
                continue
            bets, _ = strategy._BT.build(q, p["_race"], rule="mix")
            hon = int(q["marks"]["◎"])
            fin = next((r.get("finish") for r in res.get("rows") or [] if str(r.get("number")) == str(hon)), None)
            n += 1
            st += 100 * len(bets)
            rt += sum(strategy._pay(res, b["type"], str(b["combo"])) for b in bets)
            win += str(fin).strip() == "1"
            top3 += str(fin).strip() in ("1", "2", "3")
    ref = {"n": n, "roi": roi_txt(st, rt), "win": f"{100 * win / n:.0f}%" if n else "―", "top3": f"{100 * top3 / n:.0f}%" if n else "―"}
    return {"act": act, "ref": ref, "cum": cum}


def gensen_line() -> str:
    """厳選レースの累計成績の1〜2文。"""
    if not GENSEN:
        return ""
    a, r = GENSEN["act"], GENSEN["ref"]
    since = f"{int(GENSEN_FROM[4:6])}月{int(GENSEN_FROM[6:8])}日"
    act = (f"{since}からの実績は{a['n']}レース・回収率{a['roi']}・的中率{a['hit']}・◎の3着内率{a['top3']}。" if a["n"]
           else f"{since}から集計を始めた（結果が出たレースはまだ無い）。")
    ref = (f"参考：それより前の{r['n']}レースに今の決め方を当てはめると、◎の3着内率{r['top3']}・回収率{r['roi']}"
           "（補正勝率の計算式を作った期間と重なるため、実際より良く出やすい）。" if r["n"] else "")
    return act + ref


def gensen_day(date: str, preds: list[dict]) -> str:
    """その日の厳選レース（自信度A）の一覧。"""
    if date < HONMEI_FROM:
        return ""
    a = [p for p in preds if p.get("confidence") == "A"]
    when = "今日" if date == TODAY else "この日"
    head = f"<h2>{when}の厳選レース<small>自信度A・{len(a)}レース</small></h2>"
    act = GENSEN.get("act") or {}
    rec = (f"{int(GENSEN_FROM[4:6])}月{int(GENSEN_FROM[6:8])}日からの実績は{act['n']}レース・回収率{act['roi']}・◎の3着内率{act['top3']}。"
           if act.get("n") else "")
    expl = (f"<p class='meta'>◎の{term('adjpct', '補正勝率')}が50%以上のレース。買い目は3連複フォーメーション ◎→〇▲→〇▲△（△が2頭なら5点）。"
            f"{esc(rec)}<a href='/results/#gensen'>厳選レースの成績</a></p>")
    kp = (f"<div class='gkpi'><div><b>{esc(act['hit'])}</b><span>的中率</span></div><div><b>{esc(act['top3'])}</b><span>◎の3着内率</span></div>"
          f"<div><b>{esc(act['roi'])}</b><span>回収率</span></div><div><b>{act['n']}</b><span>レース（{int(GENSEN_FROM[4:6])}/{int(GENSEN_FROM[6:8])}〜）</span></div></div>"
          if act.get("n") else "")
    if not a:  # 無い日に大きな枠を出すと、スマホの最初の画面がそれで埋まる（2026-11-26〜1行に）
        return (f"<p class='meta gensen-none'>{when}の厳選レース（◎の{term('adjpct', '補正勝率')}50%以上）は無し。"
                f"{esc(rec)}<a href='/results/#gensen'>厳選レースの成績</a></p>")
    if date == TODAY:  # 今日は、これから走るレースを先に（発走済みが上に並ぶと、最初の3行が終わったレースで埋まる）
        a = sorted(a, key=lambda p: (not before_post(date, p), p["_race"].get("post_time") or "99"))
    # 5行以上の日は3行だけ見せる（12行並ぶと、スマホで全レースの一覧まで画面2枚分かかっていた。2026-12-13〜）
    shown, rest = (a, []) if len(a) <= GENSEN_SHOW + 1 else (a[:GENSEN_SHOW], a[GENSEN_SHOW:])
    more = (f"<details class='more gmore'><summary>残りの{len(rest)}レースも表示</summary><ul class='races rlist'>"
            + "".join(race_item(date, p) for p in rest) + "</ul></details>" if rest else "")
    return (f"<section class='card gensen-box'>{head}{kp}<ul class='races rlist'>"
            + "".join(race_item(date, p) for p in shown) + f"</ul>{more}{expl}</section>")


GENSEN_SHOW = 3  # 厳選レースの枠で、最初に見せる行数
RECENT_HIT_DAYS = 3


def recent_hits(by_date: dict, upto: str) -> str:
    """トップ：直近3日の的中（払戻の大きい順に5件）。外れを隠さないよう、同じ期間の全体の的中数と回収率も必ず添える。"""
    ds = [d for d in sorted(by_date, reverse=True) if d <= upto][:RECENT_HIT_DAYS]
    done = [(d, p, scored(p)) for d in ds for p in by_date[d] if scored(p) and scored(p).get("stake") and not scored(p).get("voided")]
    wins = sorted([x for x in done if x[2]["return"] > x[2]["stake"]], key=lambda x: -x[2]["return"])[:5]
    if len(done) < 10 or not wins:
        return ""
    st, rt = sum(x[2]["stake"] for x in done), sum(x[2]["return"] for x in done)
    lis = "".join(
        f"<li><a href='{race_path(d, p)}'><span class='rno'>{md(d)} {esc(extra.nfkc(race_label(p)))}</span>"
        f"<span class='hon'>◎{p['marks'].get('◎')} {esc(horse_name(p, p['marks'].get('◎')))}</span>"
        f"<span class='res hit'>{esc((sc.get('hits') or [''])[0])}</span></a></li>" for d, p, sc in wins)
    return (f"<section class='card picks hits'><h2>直近{len(ds)}日の的中<small>払戻の大きい順</small></h2><ul class='races'>{lis}</ul>"
            f"<p class='meta'>この{len(ds)}日間は{len(done)}レース中{sum(1 for x in done if is_hit(x[2]))}レース的中・回収率{roi_txt(st, rt)}（外れたレースも含む）。"
            f"<a href='/results/'>すべての成績</a></p></section>")


def day_list(date: str, preds: list[dict], mid: str = "", pre: str = "", top: bool = False) -> str:
    """その日の画面。上から、目玉 → 全レースの一覧（12件ずつ）→ 厳選 → 重賞 → pre（PR）→ 当日の成績 → mid（的中・特集などの案内）。
    2026-12-24 に、一覧を厳選・PRより前へ出した。top はトップページ（目玉は上の「注目レース」に出すので、ここでは出さない）。"""
    venues = sorted({venue_of(p) for p in preds})
    today = date == TODAY
    h, hid = ("", None) if top else hero(date, preds)
    tomorrow = (datetime.strptime(date, "%Y%m%d") + timedelta(days=1)).strftime("%Y%m%d")
    # 「公開しました」だと全レースそろったように読める（夜の時点では数レースのことがある）ので、いまのレース数を出す（2026-12-18〜）
    tmr = (f"<p class='notice'><a href='{day_path(tomorrow)}'>明日（{fmt_date(tomorrow)}）の予想　いま{DAY_N[tomorrow]}レースを公開中 →</a></p>"
           if today and DAY_N.get(tomorrow) else "")
    stale = "<p class='notice stale' hidden>このページの最終更新から時間がたっています。結果の反映が遅れている可能性があります。</p>" if today else ""
    gl = [p for p in preds if extra.grade_of(p["_race"], p.get("race_name") or p["_race"].get("race_name") or "")]
    glist = ""
    if len(gl) >= 2:  # 目玉レースに出した重賞は、ここには並べない（すぐ上と同じレースが続いていた。2026-12-13〜）
        rest_g = [p for p in gl if p["race_id"] != hid]
        glist = ("<section class='card'><h2>{}の{}重賞</h2><ul class='races rlist'>".format("今日" if today else "この日", "ほかの" if len(rest_g) < len(gl) else "")
                 + "".join(race_item(date, p) for p in sorted(rest_g, key=lambda q: q["_race"].get("post_time") or "")) + "</ul></section>")
    # 今日の一覧から、各競馬場のページ（その場の全レースと、まだのレースの公開の目安）へ
    vlinks = "".join(f"<a href='{venue_path(v)}'>{esc(VENUE_NAME.get(v, v))}</a>" for v in venues if v in VENUE_SLUG) if today else ""
    # 勝負レースは、厳選（自信度A）が無い日だけ（ある日は同じレースが厳選・勝負・一覧の3か所に出ていた）
    pk = "" if any(p.get("confidence") == "A" for p in preds) and date >= HONMEI_FROM else picks_html(date, preds, today, hid)
    legend = ("<p class='meta legend'>A・B・Cは自信度（Aがいちばん高い）。"
              + ("<span class='gensen'>厳選</span>は、◎が勝つ見込みが特に高いと見たレース。" if date >= HONMEI_FROM else "")
              + f"決め方は<a href='/about/'>予想の方法</a>へ。</p>")
    # 一覧は12件ずつ見せる（design.JS の paged。スクリプトが動かないときは全部出る）
    box = ("<div class='rbox' id='all'>"
           + filters(preds, f"<p class='meta vlinks'>競馬場ごとの予想：{vlinks}</p>" if vlinks else "")
           + ("<p class='jump'><a href='#next' class='to-next'>次の発走へ ↓</a><button type='button' class='toggle-gone'>発走済みを表示</button></p>" if today else "")
           + "<div class='rhead' aria-hidden='true'><span>発走</span><span>レース名</span><span>AI本命</span><span>自信度</span><span>結果</span></div>"
           + "<ul class='races rlist paged'>" + "".join(race_item(date, p) for p in preds) + "</ul></div>")
    return (stale + date_tabs(date) + h + box + legend + tmr + gensen_day(date, preds) + glist + pk + pre + scoreboard(date, preds) + mid)


PAST_ON_TOP = 14  # トップの「過去の予想」に出す日数（それより前は /days/ へ）


def days_page(day_rows: list[tuple], money: dict[str, tuple[int, int]]) -> str:
    """/days/：予想を出したすべての日付を月ごとに（新しい順）。月の合計も出す。"""
    by_month: dict[str, list] = defaultdict(list)
    for d, n, roi in day_rows:
        by_month[d[:6]].append((d, n, roi))
    secs, jump = [], []
    for ym in sorted(by_month, reverse=True):
        rows = by_month[ym]
        st = sum(money.get(d, (0, 0))[0] for d, _, _ in rows)
        rt = sum(money.get(d, (0, 0))[1] for d, _, _ in rows)
        label = f"{int(ym[:4])}年{int(ym[4:])}月"
        jump.append(f"<a class='jn' href='#m{ym}'>{label}</a>")
        lis = "".join(f"<li><a href='{day_path(d)}'><span>{short_date(d)}　{n}レース</span><span>回収率 {roi}</span></a></li>" for d, n, roi in rows)
        mon = (f"<p class='meta'><a href='/monthly/{ym[:4]}-{ym[4:]}/'>{label}の月次レポート</a>（場別・買い方別の成績）</p>"
               if (OUT / "monthly" / f"{ym[:4]}-{ym[4:]}").exists() else "")
        secs.append(f"<section class='card' id='m{ym}'><h2>{label}<small>{len(rows)}日・{sum(n for _, n, _ in rows):,}レース・回収率{roi_txt(st, rt)}</small></h2>"
                    f"<ul class='days'>{lis}</ul>{mon}</section>")
    body = ("<p class='crumb'><a href='/'>トップ</a> › 過去の予想</p><h1>過去の予想（日付別）</h1>"
            f"<p class='answer'>これまでに予想を出した{len(day_rows)}日分の一覧。日付を開くと、その日の全レースの印・買い目と結果が見られる。回収率は外れも含めて、買い目を1点100円ずつ買った計算。</p>"
            + (f"<p class='jumpnav'>{''.join(jump)}</p>" if len(jump) > 1 else "") + "".join(secs))
    return page(f"過去の競馬AI予想 日付別一覧 | {SITE_NAME}", body, "/days/",
                desc=f"競馬全頭ログがこれまでに予想を出した{len(day_rows)}日分の一覧。日付ごとの全レースのAI予想と回収率。")


# ---------------- 成績 ----------------
def svg_line(points: list[float], w=860, h=220, labels: list[str] | None = None) -> str:
    """累計回収率の折れ線。SVGは幅に合わせて拡大・縮小されるので、文字の大きさがそろうように
    PC用（横長）とスマホ用（縦長・目盛りを間引く）の2枚を作り、CSSで出し分ける。"""
    if len(points) < 2:
        return ""
    return _svg_line(points, w, h, labels, "wide", 8) + _svg_line(points, 360, 220, labels, "narrow", 4)


def _svg_line(points: list[float], w: int, h: int, labels: list[str] | None, cls: str, max_labels: int) -> str:
    h_plot = h - 20 if labels else h
    lo, hi = min(points + [100]), max(points + [100])
    pad = (hi - lo) * 0.1 or 10
    lo, hi = lo - pad, hi + pad
    xs = [i * (w - 60) / (len(points) - 1) + 40 for i in range(len(points))]
    ys = [h_plot - 20 - (v - lo) / (hi - lo) * (h_plot - 40) for v in points]
    y100 = h_plot - 20 - (100 - lo) / (hi - lo) * (h_plot - 40)
    step = max(1, -(-len(points) // max_labels))
    # 目盛りは最初から間引き、最後の日（最新）は必ず出す。最後と近すぎる目盛りは重なるので外す
    idx = [i for i in range(0, len(points), step) if len(points) - 1 - i >= step * 0.75 or i == len(points) - 1]
    if len(points) - 1 not in idx:
        idx.append(len(points) - 1)
    lab = "".join(f"<text x='{xs[i]:.1f}' y='{h - 4}' class='lbl mid'>{esc(labels[i])}</text>" for i in idx) if labels else ""
    dots = "".join(f"<circle cx='{x:.1f}' cy='{y:.1f}' r='2.5' class='pt'/>" for x, y in zip(xs, ys)) if len(points) <= 40 else ""
    path = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(zip(xs, ys)))
    desc_ = f"累計回収率の推移。最初{points[0]:.1f}%から最新{points[-1]:.1f}%。最高{max(points):.1f}%、最低{min(points):.1f}%。点線は100%。"
    return (f"<svg viewBox='0 0 {w} {h}' class='chart {cls}' role='img' aria-label='{esc(desc_)}'><title>{esc(desc_)}</title>"
            f"<line x1='38' x2='{w - 10}' y1='{y100:.1f}' y2='{y100:.1f}' class='base'/>"
            f"<text x='2' y='{y100 + 4:.1f}' class='lbl'>100%</text>"
            f"<path d='{path}' class='ln'/>{dots}{lab}<circle cx='{xs[-1]:.1f}' cy='{ys[-1]:.1f}' r='4' class='pt'/>"
            f"<text x='{xs[-1] - 4:.1f}' y='{ys[-1] - 8:.1f}' class='lbl end'>{points[-1]:.1f}%</text></svg>")


def totals(rows) -> dict:
    n = len(rows)
    st = sum(int(r["stake"]) for r in rows)
    rt = sum(int(r["return"]) for r in rows)
    return {"n": n, "stake": st, "ret": rt, "roi": roi_txt(st, rt),
            "win": f"{100 * sum(r['honmei_finish'] == '1' for r in rows) / n:.1f}%" if n else "―",
            "top3": f"{100 * sum(r['honmei_finish'] in ('1', '2', '3') for r in rows) / n:.1f}%" if n else "―",
            "hit": f"{100 * sum(row_hit(r) for r in rows) / n:.1f}%" if n else "―"}


def gensen_chart() -> str:
    """厳選レースの累計回収率の推移（2日分以上の実績があるとき）。"""
    pts = GENSEN.get("cum") or []
    if len(pts) < 2:
        return ""
    return "<h3>厳選レースの累計回収率の推移</h3>" + svg_line([v for _, v in pts], labels=[md(d) for d, _ in pts])


def gensen_table() -> str:
    if not GENSEN:
        return ""
    a, r = GENSEN["act"], GENSEN["ref"]
    since = f"{int(GENSEN_FROM[4:6])}/{int(GENSEN_FROM[6:8])}〜"
    rows = (f"<tr><td>実績（{since}）</td><td>{a['n']}</td><td>{a['roi'] if a['n'] else '―'}</td><td>{a['hit']}</td><td>{a['win']}</td><td>{a['top3']}</td></tr>"
            f"<tr><td>参考（{since[:-1]}より前に当てはめ）</td><td>{r['n']}</td><td>{r['roi']}</td><td>―</td><td>{r['win']}</td><td>{r['top3']}</td></tr>")
    return ("<div class='scroll wr'><table><thead><tr><th>期間</th><th>レース</th><th>回収率</th><th>的中率</th><th>◎の勝率</th><th>◎の3着内率</th></tr></thead>"
            f"<tbody>{rows}</tbody></table></div>")


RULE_FROM = GENSEN_FROM  # 今の予想ルール（◎は補正勝率・買い目は自信度A・Bが3連複、Cがワイド◎-〇の1点）を始めた日
RULE_MIN = 30            # 今のルールの成績を見出しに出すレース数の目安


def rule_label() -> str:
    return f"{int(RULE_FROM[4:6])}月{int(RULE_FROM[6:8])}日〜"


def stats_table(groups: dict, label: str, raw: bool = False) -> str:
    """成績の表（区分・レース・回収率・的中率・◎の勝率・◎の3着内率）。groups：区分 → totals の形。"""
    body = "".join(f"<tr><td>{k if raw else esc(k)}</td><td>{v['n']}</td><td>{v['roi']}</td><td>{v['hit']}</td><td>{v['win']}</td><td>{v['top3']}</td></tr>"
                   for k, v in groups.items())
    return (f"<table><thead><tr><th>{label}</th><th>レース</th><th>回収率</th><th>的中率</th><th>◎の勝率</th><th>◎の3着内率</th></tr></thead>"
            f"<tbody>{body}</tbody></table>")


RACE_CLASS: dict[str, str] = {}  # レースID → 「G1」「中央の重賞」「地方の重賞」「重賞以外」（build() が入れる。成績ページの重賞の表に使う）


def race_class(p: dict) -> str:
    g = extra.grade_of(p.get("_race") or {}, p.get("race_name") or (p.get("_race") or {}).get("race_name") or (p.get("_race") or {}).get("title_text") or "")
    if not g:
        return "重賞以外"
    if str(g) in jitsuryoku.G1_GRADES:
        return "G1"
    jra = venue_of(p) in JRA_VENUES or str(p.get("race_id", "")).startswith("jra")
    return "中央の重賞" if jra else "地方の重賞"


def graded_section(rows: list[dict]) -> str:
    """成績ページの「重賞の成績」（全期間。2026-12-11〜）。G1（Jpn1・J・G1 を含む）・中央の重賞・地方の重賞・重賞以外。"""
    by = defaultdict(list)
    for r in rows:
        by[RACE_CLASS.get(r["race_id"], "重賞以外")].append(r)
    groups = {k: totals(by[k]) for k in ("G1", "中央の重賞", "地方の重賞", "重賞以外") if by.get(k)}
    if not groups:
        return ""
    return ("<section class='card' id='graded'><h2>重賞の成績（全期間）</h2>"
            "<p>重賞だけを取り出した成績。G1にはダートグレードのJpn1と障害のJ・G1も入れている。地方の重賞は各地の格付け（SⅠ〜SⅢなど）を含む。</p>"
            f"<div class='scroll wr'>{stats_table(groups, '区分')}</div>"
            "<p class='meta'>買い目を出したレースだけ（見送りは含まない）。レース数が少ない区分は、高配当が1回出るだけで回収率が大きく動く。"
            "重賞ごとの予想と結果は<a href='/graded/'>重賞一覧</a>へ。</p></section>")


def jitsuryoku_rows(by_date: dict) -> list[dict]:
    """AI予想の実力と限界（/limits/）に使う、レースごとの行（site/jitsuryoku.py の形）。結果が出たレースだけ（取りやめは除く）。
    数えるのは成績の記録（results_ledger.csv）と同じレース（10/26〜・買い目あり）と、見送りのレース。1番人気は発走の約8分前の記録（data/final_odds。11/11〜）。"""
    out = []
    for d in sorted(by_date):
        if d < STATS_FROM:  # 成績ページと同じく、毎日の自動予想を始めた日から（試運転の分は数えない）
            continue
        for p in by_date[d]:
            res = p.get("_result") or {}
            if not res.get("rows") or cancelled(p):
                continue
            skip = p.get("confidence") == "見送り"
            sc = scored(p) or {}
            if not skip and not int(sc.get("stake") or 0):  # 買い目が無い（印だけ）・採点が無いレースは、成績の記録と同じく数えない
                continue
            r = p.get("_race") or {}
            fo = load_json(ROOT / "data" / "final_odds" / d / f"{p['race_id']}.json") or {}
            out.append({"d": d, "jra": venue_of(p) in JRA_VENUES or str(p.get("race_id", "")).startswith("jra"),
                        "surface": str(r.get("surface") or "")[:1],
                        "grade": extra.grade_of(r, p.get("race_name") or r.get("race_name") or r.get("title_text") or ""),
                        "skip": skip, "honmei": (p.get("marks") or {}).get("◎"),
                        "fin": {x.get("number"): jitsuryoku.finish_of(x) for x in res["rows"] if x.get("number") is not None},
                        "pop": fo.get("popularity"), "scores": {e.get("number"): e.get("score") for e in p.get("horses") or []},
                        "stake": 0 if skip else int(sc.get("stake") or 0), "ret": 0 if skip else int(sc.get("return") or 0)})
    return out


def site_record_html(t: dict, rows: list[dict], asof: str) -> str:
    """コラムの下の「このサイトについて」に入れる、このサイトの成績の数字（2026-12-11〜）。
    成績ページ（/results/ の全体と「重賞の成績」）と同じ記録・同じ数え方で、組み立てのたびに計算する。rows は成績の記録（ledger）。"""
    below = "（100%には届いていない）" if t["stake"] and t["ret"] < t["stake"] else ""
    s = f"{asof}までに{t['n']:,}レースを予想して、◎が3着以内に入った割合は{t['top3']}、買い目どおりに買った回収率は{t['roi']}{below}。"
    graded = [r for r in rows if RACE_CLASS.get(r["race_id"], "重賞以外") != "重賞以外"]
    g1 = [r for r in graded if RACE_CLASS.get(r["race_id"]) == "G1"]
    if graded:
        s += (f"重賞は{len(graded)}レースで◎の3着内率{totals(graded)['top3']}"
              + (f"、G1は{len(g1)}レースで◎が3着以内に{sum(r['honmei_finish'] in ('1', '2', '3') for r in g1)}回。" if g1 else "。"))
    return esc(s)


# トップから案内する、このサイトの記録を集計した記事（2027-01-01〜）
TOP_DATA_COLUMNS = [("/column/ninki-shoritsu/", "人気別の勝率・3着内率"), ("/column/wakujun-yuri/", "枠順別の勝率"),
                    ("/column/kyakushitsu-shoritsu/", "4コーナーの位置別の勝率"), ("/column/yasumiake/", "前走からの間隔別の勝率")]


def top_about(record: str) -> str:
    """トップの下の「このサイトについて」（2027-01-01〜）。初めて来た人に、何を記録しているサイトかと、独自の集計の入口を示す。"""
    data = "・".join(f"<a href='{u}'>{esc(t)}</a>" for u, t in TOP_DATA_COLUMNS if _col_ok(u))
    return ("<section class='card' id='about-site'><h2>このサイトについて</h2>"
            f"<p>競馬全頭ログは、AIに中央・地方の全レースを予想させ、外れも含めて結果を残している個人の記録サイト。{record}</p>"
            "<p>記録は、次のページで自分の目で確かめられる。結果が入るたびに数字が変わる。</p>"
            "<ul><li><a href='/limits/'>AI予想の実力と限界</a>：◎と1番人気の着順を、同じレースで比べた記録</li>"
            "<li><a href='/tokui/'>AIの得意・不得意</a>：競馬場・距離・頭数・人気ごとの、◎の走り方</li>"
            "<li><a href='/strategy/'>買い方別の回収率</a>：同じ予想を、違う券種や条件で買った場合の比較</li></ul>"
            + (f"<p>レースの結果を集計した記事：{data}</p>" if data else "")
            + "<p>予想の作り方は<a href='/about/'>予想の方法</a>に、作っている人と、AIとの分担は<a href='/operator/'>運営者情報</a>に書いている。</p></section>")


def _period_html(rows: list[dict], venue_of_race: dict, full: bool) -> str:
    """成績ページの1期間ぶん（KPI・推移・自信度別・場別・月別・券種別・日別）。"""
    by_day = defaultdict(list)
    for r in rows:
        by_day[r["date"]].append(r)
    days = sorted(by_day)
    if not rows:
        return "<p class='notice'>この期間はまだ結果が出たレースが無い。結果が出るたびに自動で更新される。</p>"
    cum, cs, cr = [], 0, 0
    for d in days:
        cs += sum(int(r["stake"]) for r in by_day[d]); cr += sum(int(r["return"]) for r in by_day[d])
        cum.append(100 * cr / cs if cs else 100)
    t = totals(rows)

    table = stats_table

    daily = {f"<a class='nw' href='{day_path(d)}'>{esc(short_date(d))}</a>": totals(by_day[d]) for d in sorted(by_day, reverse=True)}  # 日付からその日の予想へ
    by_month = defaultdict(list)
    for r in rows:
        by_month[r["date"][:6]].append(r)
    monthly_ = {f"{m[:4]}年{int(m[4:6])}月": totals(v) for m, v in sorted(by_month.items(), reverse=True)}
    month_sentence = "　".join(f"{k}は{v['n']}レースで回収率{v['roi']}、◎勝率{v['win']}。" for k, v in list(monthly_.items())[:3])
    conf = defaultdict(list)
    ven = defaultdict(list)
    for r in rows:
        conf[r["confidence"] or "-"].append(r)
        ven[venue_of_race.get(r["race_id"], "-")].append(r)
    venue_link = lambda k: f"<a href='{venue_path(k)}'>{esc(VENUE_NAME.get(k, k))}</a>" if k in VENUE_SLUG else esc(k)  # noqa: E731
    pl = 0
    for r in rows:
        pl += int(r["return"]) - int(r["stake"])
    conf_note = ("<p class='meta'>実際に出した買い目の成績。自信度の決め方は11月10日に、買い目の組み方は11月11日・12月12日・12月26日に変えたので、全期間の数字には古いルールの分が混ざる（11月9日まではAIの想定勝率でA〜Cを決め、11月10日までは自信度Aのレースで3連複も買っていた）。</p>"
                 if full else "<p class='meta'>自信度Aは「厳選レース」（◎の補正勝率50%以上）。</p>")
    return (f"<div class='kpis'><div><b>{t['n']}</b><span>予想したレース</span></div><div><b>{t['roi']}</b><span>回収率</span></div>"
            f"<div><b>{t['hit']}</b><span>的中率</span></div><div><b>{t['top3']}</b><span>◎の3着内率</span></div><div><b>{pl:+,}円</b><span>収支（各点100円）</span></div></div>"
            f"<section class='card'><h2>累計回収率の推移</h2>{svg_line(cum, labels=[md(d) for d in days]) or '<p>2日分以上たまると表示します。</p>'}</section>"
            f"<section class='card'><h2>自信度別</h2><div class='scroll wr'>{table({k: totals(v) for k, v in sorted(conf.items())}, '自信度')}</div>{conf_note}</section>"
            f"<section class='card'><h2>場別</h2><div class='scroll wr'>{table({venue_link(k): totals(v) for k, v in sorted(ven.items(), key=lambda kv: -len(kv[1]))}, '場', raw=True)}</div></section>"
            + (f"<section class='card'><h2>月別</h2><p>{month_sentence}</p><div class='scroll wr'>{table(monthly_, '月')}</div></section>" if full else "")
            + (f"<section class='card'><h2>券種別</h2>{column.stats(STATS_FROM)[1]['table_bets']}</section>" if full else "")
            + f"<section class='card'><h2>日別</h2><div class='scroll wr'>{table(daily, '日付', raw=True)}</div><p class='meta'>日付を押すと、その日の全レースの予想と結果を見られる。</p></section>")


def baseline_section(by_date: dict) -> str:
    """買い方別のページ：「人気どおりに買うだけ」の回収率と、このサイトの買い目を同じレースで比べる（2026-11-26〜）。
    サイトの買い目と同じ形（3連複かワイド）を人気順の印で買った場合も並べ、サイトが買わなかった（AIと人気の見立てが割れた）レースは比べない。
    人気は発走の約8分前に記録した単勝の人気（data/final_odds）。記録が無いレースと、払戻が無効のレースは比べない。"""
    def collect(lo: str, hi: str | None) -> list[dict]:
        out = []
        for d in sorted(by_date):
            if d < lo or (hi and d >= hi):
                continue
            for p in by_date[d]:
                sc = p.get("_score") or {}
                if sc.get("voided"):
                    continue
                fo = load_json(ROOT / "data" / "final_odds" / d / f"{p['race_id']}.json") or {}
                out.append({"d": d, "pop": fo.get("popularity"), "payouts": (p.get("_result") or {}).get("payouts"),
                            "stake": sc.get("stake") or 0, "ret": sc.get("return") or 0,
                            "trio": any(b.get("type") == "3連複" for b in p.get("bets") or []), "honmei": (p.get("marks") or {}).get("◎"),
                            "jra": venue_of(p) in JRA_VENUES or str(p.get("race_id", "")).startswith("jra")})
        return out

    since = RULE_FROM
    rows = collect(RULE_FROM, None)
    b = sitekit.favorite_baseline(rows)
    prev = ""
    if not b or b["all"]["n"] < RULE_MIN:  # 今のルールのレースが少ないうちは、前のルール（ワイド◎-〇の1点）の期間で比べる
        since = strategy._BT.WIDE_FROM
        rows = collect(since, RULE_FROM)
        b = sitekit.favorite_baseline(rows)
        prev = (f"今のルール（{rule_label()}、買い目は自信度A・Bが3連複・Cがワイド）のレースが{RULE_MIN}レースたまるまでは、"
                "前のルール（12月12日〜25日、買い目はワイド◎-〇の1点）の期間で比べている。")
    if not b:
        return ""
    last = max(r["d"] for r in rows if r["pop"] and (r["payouts"] or {}).get("複勝"))  # 比べた最後の日（今日の分は人気の記録がまだ無いことが多い）
    # スマホでは表の右側が隠れるので、このサイトの買い目を左に置く
    trs = "".join(f"<tr><td>{lab}</td><td><b>{x['site']:.1f}%</b></td><td>{x['mirror']:.1f}%</td><td>{x['fuku']:.1f}%</td><td>{x['tan']:.1f}%</td><td>{x['n']}</td>"
                  f"<td>{round(x['same'] / x['n'] * 100)}%</td></tr>"
                  for key, lab in (("all", "全体"), ("jra", "中央"), ("nar", "地方")) if (x := b.get(key)))
    a = b["all"]
    # 同じ券種の基準（自信度A・Bの3連複は人気順の3連複、ワイドは1・2番人気のワイド）と比べる
    same_kind = a["mirror"]
    kind_txt = "同じ券種を人気順に"
    gap = a["site"] - same_kind
    verdict = (f"この期間は、このサイトの買い目（{a['site']:.1f}%）が、{kind_txt}買うだけの回収率（{same_kind:.1f}%）を{gap:.1f}ポイント上回っている。" if gap > 0 else
               f"この期間は、このサイトの買い目（{a['site']:.1f}%）が、{kind_txt}買うだけの回収率（{same_kind:.1f}%）に届いていない。")
    return (f"<section class='card' id='baseline'><h2>比べる基準：人気どおりに買うなら</h2>"
            f"<p>{int(since[4:6])}月{int(since[6:8])}日〜{int(last[4:6])}月{int(last[6:8])}日の{a['n']}レースで、人気どおりに100円ずつ買った場合"
            f"（同じ券種を人気順に、1番人気の複勝・単勝）と、このサイトの買い目の回収率を、同じレースで比べた。{esc(prev + verdict)}</p>"
            "<div class='scroll wr'><table><thead><tr><th>区分</th><th>このサイトの買い目</th><th>同じ券種を人気順に</th><th>1番人気の複勝</th><th>1番人気の単勝</th><th>レース数</th><th>◎が1番人気</th></tr></thead>"
            f"<tbody>{trs}</tbody></table></div>"
            "<p class='meta'>「同じ券種を人気順に」は、サイトがワイドを買ったレースは1・2番人気のワイド、3連複を買ったレースは1番人気→2・3番人気→2〜5番人気の3連複フォーメーション（5点）を買った場合。"
            "人気は発走の約8分前に記録した単勝の人気で、最終の人気と少し違うことがある（記録が無いレースは比べていない）。"
            "このサイトが買わなかったレース（AIと人気の見立てが割れたレースなど）は比べていない。"
            "単勝・複勝は売上の2割ほど、ワイドは2割強、3連複は4分の1ほどが差し引かれてから払い戻されるので、人気どおりに買い続けても回収率はふつう100%に届かない。"
            "1番人気の複勝は当たりやすく戻りもいいが、予想をしなくても買える。AIの予想に意味があるかは、同じ券種の基準を上回れるかで見られる。</p></section>")


def roi_phrase(t: dict, tn: dict) -> str:
    """検索結果の説明文などに出す回収率。ページの上と同じく今のルールの数字を先に書き、全期間の累計も必ず添える
    （説明文は累計だけ、ページの上は今のルールだけで、同じサイトの数字に見えなかった。2026-12-07）。
    t：全期間、tn：今のルールになってから（totals の形）。今のルールのレース数が少ないうちは累計だけ。"""
    if tn["n"] >= RULE_MIN:
        return f"今のルール（{rule_label()}）の回収率{tn['roi']}・全期間の累計{t['roi']}"
    return f"累計回収率{t['roi']}"


def results_title(t: dict, tn: dict) -> str:
    """成績ページの題名（サイト名の前まで）。"""
    if tn["n"] >= RULE_MIN:
        return f"AI競馬予想の成績・回収率（今のルール{tn['roi']}・全期間{t['roi']}）"
    return f"AI競馬予想の成績・回収率（{t['n']}レース累計{t['roi']}）"


def results_desc(t: dict, tn: dict, asof: str) -> str:
    """成績ページの説明文。"""
    if tn["n"] >= RULE_MIN:
        return (f"AI競馬予想の全成績。{asof}時点で、今のルール（{rule_label()}）は{tn['n']}レース・回収率{tn['roi']}、"
                f"全期間は{t['n']}レース・累計回収率{t['roi']}。自信度別・場別・日別の回収率。")
    return f"AI競馬予想の全成績。{asof}時点で{t['n']}レース、累計回収率{t['roi']}、◎勝率{t['win']}。自信度別・場別・日別の回収率。"


# 長尺動画（2027-01-01 18:00公開。https://youtu.be/5ZUE7x_jrhM）の説明文は /results/ につながっている。動画の数字と、このページの数字の関係を先に伝える
VIDEO_BRIDGE = {"name": "AIに全国の競馬を2か月任せたら、64万円はいくら残る？", "span": "10月26日〜12月25日", "races": 2769}


def video_bridge(t: dict) -> str:
    """動画から来た人への案内（成績ページの先頭）。「全期間の成績を見る」は、下のタブを全期間に切り替えてから動く（JS の a[data-ptab]）。"""
    v = VIDEO_BRIDGE
    return (f"<section class='card vbridge' id='from-video'><p><b>動画「{esc(v['name'])}」から来た方へ</b><br>"
            f"動画の数字は、{v['span']}の{v['races']:,}レース分です。その後のレースも足した最新の数字（{t['n']:,}レース）は「全期間」で見られます。</p>"
            "<p><a href='#period' data-ptab='all' data-ns='video' data-ns-to='results-all'>全期間の成績を見る</a>"
            "<a href='/' data-ns='video' data-ns-to='top'>今日のAI予想を見る（無料）</a></p></section>")


def results_page(rows: list[dict], venue_of_race: dict) -> str:
    days = sorted({r["date"] for r in rows})
    t = totals(rows)
    now_rows = [r for r in rows if r["date"] >= RULE_FROM]
    tn = totals(now_rows)
    asof = fmt_date(days[-1]) if days else ""
    default = "now" if len(now_rows) >= RULE_MIN else "all"
    now_txt = (f"今のルール（{rule_label()}）では{tn['n']}レース・回収率{tn['roi']}・◎の3着内率{tn['top3']}。" if tn["n"]
               else f"今のルール（{rule_label()}）の成績は、結果が出しだい集計する。")
    body = f"""<h1>成績</h1>{banner("results", slim=True)}
{video_bridge(t)}
<p class="answer">{SITE_NAME}のAI予想の成績は、{asof}時点で{t['n']}レース・累計回収率{t['roi']}（◎が1着になった割合{t['win']}、3着以内に入った割合{t['top3']}）。{esc(now_txt)}外れも含めたすべての予想を、買い目を1点100円ずつ買ったとして計算している。</p>
<div class="filters ptabs" id="period" role="tablist" data-def="{default}"><button type="button" data-p="now" role="tab">今のルール（{int(RULE_FROM[4:6])}/{int(RULE_FROM[6:8])}〜）</button><button type="button" data-p="all" role="tab">全期間（10/26〜）</button></div>
<p class="meta">今のルール：◎と自信度は補正勝率（単勝オッズとAIの評価を合わせた勝つ確率）で決め、買い目は自信度A・Bは3連複フォーメーション（◎→〇▲→〇▲△）、Cはワイド◎-〇の1点（{term('wareta', 'AIと人気の見立てが割れたレース')}は買わない）。12月12日〜25日はワイド◎-〇の1点、12月11日までの買い目は◎の単勝か複勝の1点だった。ルールを変えた経緯は<a href="/changelog/">更新履歴</a>へ。</p>
<div class="period" data-p="now"><h2 class="ph">今のルール（{rule_label()}）</h2>{_period_html(now_rows, venue_of_race, False)}</div>
<div class="period" data-p="all"><h2 class="ph">全期間</h2>{_period_html(rows, venue_of_race, True)}</div>
{graded_section(rows)}
<section class="card gensen-box" id="gensen"><h2>厳選レース（自信度A）</h2><p>◎の{term('adjpct', '補正勝率')}が50%以上のレースを「厳選」とし、{int(HONMEI_FROM[4:6])}月{int(HONMEI_FROM[6:8])}日から成績を別に出している（買い目を3連複に変えた{int(GENSEN_FROM[4:6])}月{int(GENSEN_FROM[6:8])}日から数え直した）。買い目は3連複フォーメーション ◎→〇▲→〇▲△。全体の1割ほどのレースに絞った場合の成績が分かる。</p>
{gensen_table()}{gensen_chart()}<p class="meta">{esc(gensen_line())}</p></section>
<p class="notice"><a href="/tokui/"><b>AIの得意・不得意</b></a>　競馬場・距離・頭数・人気ごとに、◎がよく走る条件と走らない条件を並べたページ。</p>
<p class="meta">買い方を変えた場合の回収率は<a href="/strategy/">買い方別</a>、成績に数えない実験は<a href="/ippen/">実験中の狙い馬</a>、コースごとの成績と傾向は<a href="/course/">コース別</a>、騎手ごとは<a href="/jockey/">騎手別</a>、重賞は<a href="/graded/">重賞一覧</a>へ。</p>
<p class="meta">毎日の自動予想を始めた2026年10月26日以降のレースが対象。買い目を出さなかった「見送り」のレースは含まない。{esc(sitekit.no_forecast_note(sitekit.no_forecast_days(ROOT)))}全予想の記録（CSV）は<a href="/data/results_ledger.csv" download>ダウンロード</a>でき、<a href="{REPO}/blob/main/results_ledger.csv">GitHub</a>でも公開している。</p>"""
    ld = {"@context": "https://schema.org", "@type": "Dataset", "name": f"{SITE_NAME} AI競馬予想 全成績",
          "description": "日本の競馬（JRA・地方）全レースのAI予想と結果・回収率の記録（買い目を1点100円ずつ買った計算）",
          "url": BASE_URL + "/results/", "license": "https://creativecommons.org/licenses/by/4.0/",
          "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv",
                            "contentUrl": BASE_URL + "/data/results_ledger.csv"}]}
    return page(f"{results_title(t, tn)} | {SITE_NAME}", body, "/results/",
                desc=results_desc(t, tn, asof),
                head_extra=jsonld(ld))


# ---------------- 競馬場ページ ----------------
def venue_guide_html(slug: str) -> str:
    """競馬場ガイド（data/venue_notes、AIがWeb検索で調べて書いたもの）。"""
    g = load_guide(ROOT / "data" / "venue_notes" / f"{slug}.json")
    if not g:
        return ""
    facts = "".join(f"<tr><th>{esc(x.get('k'))}</th><td>{esc(x.get('v'))}</td></tr>" for x in g.get("facts") or [])
    secs = "".join(f"<h3>{esc(x.get('h'))}</h3><p>{esc(x.get('text'))}</p>" for x in g.get("sections") or [])
    src = "".join(f"<li><a href='{esc(x['url'])}' rel='nofollow noopener' target='_blank'>{esc(x['title'])}</a></li>" for x in g.get("sources") or [] if str(x.get("url", "")).startswith("http"))
    return (f"<section class='card'><h2>{esc(g['name'])}競馬場ガイド</h2><p>{esc(g['lead'])}</p>"
            + (f"<div class='scroll'><table class='facts'><tbody>{facts}</tbody></table></div>" if facts else "") + secs
            + (f"<p class='meta'>出典：</p><ul class='meta'>{src}</ul>" if src else "")
            + f"<p class='meta'>過去の公式レース結果の集計と、公開情報をもとにAIが{esc(g['updated'])}にまとめたガイド。正式な情報は主催者の発表を確認してほしい。</p></section>")


JRA_VENUE_SLUGS = ("sapporo", "hakodate", "fukushima", "niigata", "tokyo", "nakayama", "chukyo", "kyoto", "hanshin", "kokura")


def upcoming_cards(today: str) -> dict[str, dict[str, list[dict]]]:
    """今日以降の出馬表（data/races/<日付>/）を、競馬場ごと・開催日ごとに集める：{競馬場: {日付: [出馬表]}}。
    予想がまだ無いレースも入る（競馬場ページの「次の開催日」は出馬表から決める）。"""
    out: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for dd in sorted((ROOT / "data" / "races").glob("2*")):
        if not dd.is_dir() or not re.fullmatch(r"\d{8}", dd.name) or dd.name < today:
            continue
        for f in sorted(dd.glob("*.json")):
            c = load_json(f) or {}
            slug = VENUE_SLUG.get(c.get("venue") or "")
            if slug and c.get("race_id"):
                out[slug][dd.name].append(c)
    return out


def race_early(date: str, card: dict) -> bool:
    """前日の夜に予想を出すレースか（重賞・WIN5の対象）。13時より前に発走するレースは sitekit.publish_note が発走時刻で見る。"""
    return bool(extra.grade_of(card, card.get("race_name") or "")
                or sitekit.win5_leg(WIN5_DAYS, date, card.get("venue") or "", card.get("race_no")))


def soon_item(date: str, card: dict) -> str:
    """予想がまだ無いレースの行（リンクなし）：発走時刻・条件と、予想を公開する目安。"""
    p = {"race_id": card.get("race_id"), "_race": card}
    pt = card.get("post_time") or ""
    note = sitekit.publish_note(date, pt, race_early(date, card), NOW_KEY)
    return (f"<li class='soon' data-venue='{esc(venue_of(p))}' data-post='{date}{pt.replace(':', '')}'><a>{race_when(p)}"
            f"<span class='rinfo'><span class='rname'>{esc(race_short(p, 30))}{grade_badge(p)}</span>"
            f"<span class='rsub'>{esc(race_cond(p))}</span></span>"
            f"<span class='hon'></span><span class='res wait'>{esc(note)}</span></a></li>")


def venue_pages(by_date: dict, led: list[dict], venue_of_race: dict) -> dict[str, str]:
    """/venue/<slug>/：次の開催日の全レース（予想と、まだのレースの公開の目安）・場ごとの成績・当日バイアスの履歴・最近の予想。
    {path: lastmod} を返す。"""
    groups = defaultdict(list)  # slug -> [(date, p)]
    for d, ps in by_date.items():
        for p in ps:
            v = venue_of(p)
            if v in VENUE_SLUG:
                groups[VENUE_SLUG[v]].append((d, p))
    up = upcoming_cards(TODAY)
    today_iso = f"{TODAY[:4]}-{TODAY[4:6]}-{TODAY[6:8]}"
    out = {}
    listed: list[tuple] = []  # 一覧（/venue/）用：(slug, 名前, 予想したレース数, 次の開催日 or "", その日のレース数)
    for slug in list(dict.fromkeys(list(groups) + sorted(up))):
        items = groups.get(slug, [])
        meet = sitekit.next_meeting(up.get(slug) or {}, NOW_KEY)
        if not items and not meet:
            continue
        items.sort(key=lambda x: (x[0], x[1]["_race"].get("post_time") or ""), reverse=True)
        v = venue_of(items[0][1]) if items else (meet[1][0].get("venue") or "")
        name = VENUE_NAME.get(v, v)
        rows = [r for r in led if VENUE_SLUG.get(venue_of_race.get(r["race_id"], "")) == slug]
        t = totals(rows)
        dates = sorted({d for d, _ in items}, reverse=True)
        # バイアスの履歴
        brows = []
        for d in dates[:30]:
            for src in ("jra", "rakuten"):
                for key, b in ((load_json(ROOT / "data" / "bias" / f"{d}_{src}.json") or {}).get("bias") or {}).items():
                    if key.startswith(v):
                        brows.append(f"<tr><td><a href='{day_path(d)}'>{fmt_date(d)}</a></td><td>{esc(key)}</td><td>{esc(b['judgement'])}</td>"
                                     f"<td>{esc(b['confidence'])}</td><td>{int(b['front_share'] * 100)}%</td><td>{len(b.get('races', []))}</td></tr>")
        bias_html = ("<section class='card'><h2>当日バイアスの履歴</h2><div class='scroll wr'><table><thead><tr><th>日付</th><th>コース</th><th>傾向</th><th>強さ</th>"
                     "<th>連対馬の先行率</th><th>参照R</th></tr></thead><tbody>" + "".join(brows) + "</tbody></table></div>"
                     "<p class='meta'>その日のレースで1・2着に来た馬の、4コーナーでの位置と馬番から見極めている（その日の最終的な判定）。</p></section>") if brows else ""
        path = f"/venue/{slug}/"
        record = (f"成績は{t['n']}レース・回収率{t['roi']}、◎の勝率{t['win']}・3着内率{t['top3']}（買い目を1点100円ずつ買った計算、外れも含む）。" if t["n"]
                  else "成績はレースの結果が出たあとに表示される。")
        # 次の開催日（出馬表から決める。予想がまだのレースも並べ、公開の目安を書く）
        meet_html, faq, nd = "", [], ""
        if meet:
            nd, cards = meet
            by_id = {p["race_id"]: p for p in by_date.get(nd, []) if VENUE_SLUG.get(venue_of(p)) == slug}
            ids = {c["race_id"] for c in cards}
            lis = "".join(race_item(nd, by_id[c["race_id"]]) if c["race_id"] in by_id else soon_item(nd, c) for c in cards)
            lis += "".join(race_item(nd, p) for i, p in by_id.items() if i not in ids)  # 出馬表を読めなかったレース（予想だけある）
            n_all = len(cards) + sum(1 for i in by_id if i not in ids)
            title, h1 = sitekit.venue_heads(name, nd, n_all, SITE_NAME, banei=slug == "obihiro")
            mlead = sitekit.meeting_lead(name, nd, cards, len(by_id))
            lead = mlead + ("これまでの" + record if t["n"] else "")
            desc = f"{name}競馬のAI予想。{mlead}全レースの◎・自信度・買い目と、結果・回収率を無料で公開している。"
            faq = sitekit.venue_faq(name, nd, cards, t, slug in JRA_VENUE_SLUGS)
            meet_html = (f"<section class='card' id='meeting'><h2>{esc(sitekit.md_wd(nd))}の{esc(name)}競馬 全{n_all}レース</h2>"
                         f"<ul class='races rlist'>{lis}</ul>"
                         "<p class='meta'>予想を公開したレースには、◎と自信度を出している（レースを押すと、全頭の評価と買い目を見られる）。"
                         "まだのレースには、公開の目安を書いた。発走時刻は変わることがある。"
                         + (f"<a href='{day_path(nd)}'>{esc(sitekit.md_wd(nd))}の全競馬場の予想を見る</a>" if nd in by_date else "") + "</p></section>")
            INDEXNOW_SUFFIX[path] = sitekit.meeting_mark(nd, n_all, len(by_id))
        else:
            title, h1 = f"{name}競馬のAI予想・回収率と当日バイアス | {SITE_NAME}", f"{name}競馬場ガイドとAI予想の成績"
            lead = f"{name}競馬のAI予想は、{fmt_date(dates[-1])}から{len(items)}レースを公開している。" + record
            desc = f"{name}競馬の全レースAI予想。{lead[:80]}"
        rdates = [d for d in dates if d != nd][:3]  # 次の開催日の分は上に出しているので、ここでは出さない
        recent = []
        for d in rdates:
            lis = "".join(race_item(d, p) for dd, p in sorted(items, key=lambda x: x[1]["_race"].get("post_time") or "") if dd == d)
            recent.append(f"<h3><a href='{day_path(d)}'>{fmt_date(d)}</a></h3><ul class='races'>{lis}</ul>")
        days_html = "".join(f"<li><a href='{day_path(d)}'><span>{fmt_date(d)}</span><span>{sum(1 for dd, _ in items if dd == d)}レース</span></a></li>"
                            for d in [x for x in dates if x != nd and x not in rdates][:27])
        body = (f"<p class='crumb'><a href='/'>トップ</a> › <a href='/venue/'>競馬場</a> › {esc(name)}</p>"
                f"<h1>{esc(h1)}</h1>{banner(venue_pic(v), name + '競馬場')}<p class='answer'>{esc(lead)}</p>" + meet_html +
                (f"<div class='kpis'><div><b>{t['n']}</b><span>予想したレース</span></div><div><b>{t['roi']}</b><span>回収率</span></div>"
                 f"<div><b>{t['hit']}</b><span>的中率</span></div><div><b>{t['top3']}</b><span>◎の3着内率</span></div></div>" if items else "")  # まだ1レースも予想していない場には出さない
                + (aff_rakuten('venue') if slug not in JRA_VENUE_SLUGS else "")
                + aff_travel(name)
                + (KOCHI_FINAL_NOTICE.format(ns="venue") if slug == "kochi" and kochi_final_live() else "")
                + (furusato_line('venue') if slug == 'ooi' and any('大井競馬場' in it['title'] for it in furusato_items('visit')) else "")
                + sitekit.faq_html(faq, f"{name}競馬のよくある質問")
                + venue_guide_html(slug)
                + (f"<section class='card'><h2>最近の予想</h2>{''.join(recent)}</section>" if recent else "") + bias_html
                + (f"<section class='card'><h2>過去の開催日</h2><ul class='days'>{days_html}</ul></section>" if days_html else ""))
        ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": BASE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "競馬場", "item": BASE_URL + "/venue/"},
            {"@type": "ListItem", "position": 3, "name": name, "item": BASE_URL + path}]}
        write(path, page(title, body, path, desc=desc, head_extra=jsonld(ld) + (jsonld(sitekit.faq_ld(faq)) if faq else "")))
        # 次の開催日を出しているページは、作った日を更新日にする（日付とレースの一覧が入れ替わる）
        out[path] = today_iso if meet else f"{dates[0][:4]}-{dates[0][4:6]}-{dates[0][6:8]}"
        listed.append((slug, name, len(items), nd, n_all if meet else 0))
    # 一覧
    # 予想がまだ無い場（開催時期外など）も、ガイドがあればページを作る
    guide_only = []
    for f in sorted((ROOT / "data" / "venue_notes").glob("*.json")):
        if f"/venue/{f.stem}/" in out:
            continue
        g = load_json(f) or {}
        name, path = g.get("name", f.stem), f"/venue/{f.stem}/"
        body = (f"<p class='crumb'><a href='/'>トップ</a> › <a href='/venue/'>競馬場</a> › {esc(name)}</p>"
                f"<h1>{esc(name)}競馬場ガイド</h1><p class='answer'>{esc(g.get('lead', ''))}</p>" + venue_guide_html(f.stem)
                + "<p class='meta'>この競馬場のAI予想は、開催が始まるとこのページに載る。</p>")
        write(path, page(f"{name}競馬場ガイド｜コースの特徴と傾向｜{SITE_NAME}", body, path, desc=g.get("lead", "")[:120]))
        out[path] = f"{g.get('updated', '')}"
        guide_only.append((f.stem, name))
    # 次の開催日がある場を上に（日付の近い順）。その下は、予想したレースの多い順
    listed.sort(key=lambda x: (0, x[3], -x[2]) if x[3] else (1, "", -x[2]))
    lis = "".join(f"<li><a href='/venue/{slug}/'><span>{esc(name)}</span>"
                  + (f"<span>{esc(sitekit.md_wd(nd))}・{n_meet}レース</span>" if nd else f"<span>{n}レース</span>") + "</a></li>"
                  for slug, name, n, nd, n_meet in listed)
    lis += "".join(f"<li><a href='/venue/{slug}/'><span>{esc(name)}</span><span>競馬場ガイド</span></a></li>" for slug, name in guide_only)
    write("/venue/", page(f"競馬場別のAI予想と成績 | {SITE_NAME}",
                          f"<p class='crumb'><a href='/'>トップ</a> › 競馬場</p><h1>競馬場別のAI予想と成績</h1>{banner('venue')}"
                          f"<p class='answer'>中央・地方の各競馬場ごとに、次の開催日の全レースのAI予想と、回収率・当日バイアスの履歴をまとめている。"
                          f"日付のある競馬場は、その日の開催の予想を見られる。</p><ul class='days'>{lis}</ul>",
                          "/venue/", desc="競馬場ごとの、次の開催日の全レースのAI予想と、回収率・トラックバイアスの履歴。"))
    out["/venue/"] = max((x for x in out.values() if x), default=None)
    return out


# ---------------- WIN5（対象5レースのAI予想を1ページで。対象レースは JRA の発表から scraper/jra_win5.py が取る） ----------------
WIN5_DAYS: dict = (load_json(ROOT / "data" / "win5.json") or {}).get("days") or {}  # 開催日 → {close, legs}
WIN5_FOOT = '<a href="/win5/">WIN5予想</a>　' if WIN5_DAYS else ""
WIN5_HISTORY = 8  # 「これまでの記録」に出す開催日の数


def win5_tag(date: str, p: dict) -> str:
    """レースページに出す「WIN5の◯レース目」の札（対象レースだけ）。"""
    n = sitekit.win5_leg(WIN5_DAYS, date, venue_of(p), race_no(p))
    return (f"<p class='meta'><span class='gensen'>WIN5の{n}レース目</span>　<a href='/win5/'>WIN5の対象5レースとAI予想を見る</a></p>" if n else "")


def _win5_legs(date: str, by_date: dict) -> list[dict]:
    """その開催日の対象5レース：[{n, venue, race_no, p（予想。無ければ None）, card（出馬表。無ければ {}）, honmei, winner, fin}]"""
    cards = None
    out = []
    for n, leg in enumerate(WIN5_DAYS[date]["legs"], 1):
        p = next((q for q in by_date.get(date) or [] if venue_of(q) == leg["venue"] and race_no(q) == int(leg["race_no"])), None)
        card = (p or {}).get("_race") or {}
        if not p:
            if cards is None:
                cards = [c for c in (load_json(f) for f in sorted((ROOT / "data" / "races" / date).glob("*.json"))) if c]
            card = next((c for c in cards if c.get("venue") == leg["venue"] and int(c.get("race_no") or 0) == int(leg["race_no"])), {})
        rows = ((p or {}).get("_result") or {}).get("rows") or []
        hon = (p or {}).get("marks", {}).get("◎") if p and p.get("confidence") != "見送り" else None
        out.append({"n": n, "venue": leg["venue"], "race_no": int(leg["race_no"]), "p": p, "card": card, "honmei": hon,
                    "winner": next((x.get("number") for x in rows if str(x.get("finish")) == "1"), None),
                    "fin": next((str(x.get("finish")) for x in rows if hon is not None and x.get("number") == hon), "")})
    return out


def win5_page(by_date: dict) -> dict[str, str]:
    """/win5/：次のWIN5の開催日（今日を含む、いちばん近い日）の対象5レースと、AIの◎。{path: lastmod} を返す。
    対象レースのデータがまだ無いときはページを作らない。買い方はすすめない（点数の計算だけ）。成績には数えない。"""
    if not WIN5_DAYS:
        return {}
    path = "/win5/"
    nd = sitekit.win5_next(WIN5_DAYS, TODAY)
    # これまでの記録：結果が出ている開催日を新しい順に
    hist = ""
    n_hist = 0
    for d in sorted((x for x in WIN5_DAYS if x <= TODAY and x != nd), reverse=True):
        if n_hist >= WIN5_HISTORY:
            break
        legs = _win5_legs(d, by_date)
        hit, done = sitekit.win5_hits([{"honmei": x["honmei"], "winner": x["winner"]} if x["p"] else None for x in legs])
        if not done:
            continue
        n_hist += 1
        cells = "".join(f"<td class='nw'>{'○' if x['honmei'] is not None and x['honmei'] == x['winner'] else '―' if not x['p'] or x['winner'] is None else '×'}</td>" for x in legs)
        hist += (f"<tr><td class='nw'><a href='{day_path(d)}'>{esc(sitekit.md_wd(d))}</a></td>{cells}"
                 f"<td class='nw'>{done}レース中{hit}レース</td></tr>")
    hist_html = ("<section class='card' id='record'><h2>これまでの記録（◎が1着だったレース）</h2>"
                 "<div class='scroll wr'><table><thead><tr><th>開催日</th><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th><th>◎が1着</th></tr></thead>"
                 f"<tbody>{hist}</tbody></table></div>"
                 "<p class='meta'>○は◎が1着、×はそれ以外、―は予想や結果が無いレース。WIN5は5レースすべての1着を当てたときだけ的中になる。"
                 "この表は◎の記録を並べただけで、このサイトの成績（回収率）には数えていない。</p></section>") if hist else ""
    src = ("<p class='meta'>対象レースと発売の締め切り時刻は、JRAの発表（<a href='https://www.jra.go.jp/kouza/win5/info/racelist.html' rel='nofollow noopener' target='_blank'>WIN5対象レース</a>）による。"
           "締め切り時刻は変わることがあるので、買う前にJRAの案内で確かめてほしい。馬券は20歳から購入できる。</p>")
    gl = load_json(ROOT / "data" / "glossary" / "win5.json") or {}
    what = (gl.get("short") or "JRAが指定する5つのレースの1着をすべて当てる馬券。") + "くわしくは用語集の「WIN5」にまとめた。"
    if not nd:  # 次の開催日の対象レースが、まだJRAから出ていない
        title = f"WIN5予想｜対象5レースのAI予想と、これまでの記録｜{SITE_NAME}"
        body = ("<p class='crumb'><a href='/'>トップ</a> › WIN5予想</p><h1>WIN5予想</h1>"
                "<p class='answer'>WIN5の対象5レースについて、AIの◎と自信度を1ページにまとめている。次回の対象レースは、JRAの発表後に掲載する。</p>"
                + hist_html + sitekit.faq_html([("WIN5とは？", what)]) + "<p class='meta'><a href='/glossary/win5/'>用語集：WIN5</a></p>" + src)
        write(path, page(title, body, path, desc="WIN5の対象5レースのAI予想（◎と自信度）と、これまでの◎の記録。次回の対象レースはJRAの発表後に掲載する。"))
        return {path: f"{TODAY[:4]}-{TODAY[4:6]}-{TODAY[6:8]}"}
    close = WIN5_DAYS[nd]["close"]
    legs = _win5_legs(nd, by_date)
    day = sitekit.md_wd(nd)
    names = "・".join(f"{x['venue']}{x['race_no']}R" for x in legs)
    n_pred = sum(1 for x in legs if x["p"])
    trs = ""
    for x in legs:
        p, card = x["p"], x["card"]
        q = p or {"race_id": card.get("race_id"), "_race": card, "venue": x["venue"], "race_no": x["race_no"]}
        rname = f"{esc(x['venue'])}{x['race_no']}R {esc(race_short(q, 22))}{grade_badge(q)}"
        pt = card.get("post_time") or ""
        if p:
            mm = p.get("marks") or {}
            aite = "　".join(f"{m}{mm[m]} {horse_name(p, mm[m])}" for m in ("〇", "▲") if mm.get(m) is not None)
            hon = "見送り" if x["honmei"] is None else f"◎{x['honmei']} {horse_name(p, x['honmei'])}"
            res = (f"{x['fin']}{'着' if x['fin'].isdigit() else ''}" if x["fin"] else "") if x["winner"] is not None else ""
            trs += (f"<tr><td class='nw'>{x['n']}</td><td><a href='{race_path(nd, p)}'>{rname}</a></td><td class='nw'>{esc(pt)}</td>"
                    f"<td>{esc(hon)}</td><td class='nw'><span class='conf c{esc(p.get('confidence'))}'>{esc(p.get('confidence'))}</span></td>"
                    f"<td>{esc(aite)}</td><td class='nw'>{esc(res)}</td></tr>")
        else:
            note = sitekit.publish_note(nd, pt, True, NOW_KEY)  # WIN5の対象レースは、重賞と同じく前日の夜に予想する
            trs += (f"<tr><td class='nw'>{x['n']}</td><td>{rname}</td><td class='nw'>{esc(pt)}</td>"
                    f"<td colspan='4' class='meta'>{esc(note)}</td></tr>")
    closed = bool(NOW_KEY) and NOW_KEY >= sitekit.post_key(nd, close)  # 作った時点で、発売の締め切りを過ぎている
    lead = (f"{day}のWIN5は、{names}の5レースが対象。発売の締め切りは{close}（JRAの発表。変わることがある）"
            + ("で、この日の発売は終わっている。" if closed else "。")
            + (f"AIの予想は{n_pred}レースを公開している。" if n_pred
               else "AIの予想は準備中。" if sitekit.publish_note(nd, "", True, NOW_KEY) == "予想は準備中" else f"AIの予想は、{sitekit.NIGHT_BEFORE}に公開する。"))
    faq = [(f"{day}のWIN5の締め切りは何時？", f"{close}（JRAの発表）。変わることがあるので、買う前にJRAの案内で確かめてほしい。"),
           (f"{day}のWIN5の対象レースは？", f"{names}の5レース（JRAの発表）。"),
           ("WIN5のAI予想はいつ出る？", f"対象の5レースは、{sitekit.NIGHT_BEFORE}に公開する。当日のオッズや馬体重が出たら見直すことがある。"),
           ("WIN5とは？", what)]
    body = (f"<p class='crumb'><a href='/'>トップ</a> › WIN5予想</p><h1>WIN5予想（{esc(day)}の対象5レース）</h1>"
            f"<p class='answer'>{esc(lead)}</p>"
            f"<section class='card' id='legs'><h2>{esc(day)}のWIN5 対象5レースとAIの◎</h2>"
            "<div class='scroll wr'><table><thead><tr><th></th><th>レース</th><th>発走</th><th>AIの◎</th><th>自信度</th><th>相手</th><th>◎の結果</th></tr></thead>"
            f"<tbody>{trs}</tbody></table></div>"
            "<p class='meta'>レース名を押すと、全頭の評価と印の理由を見られる。◎と自信度は、単勝オッズとAIの評価点を合わせて決めている"
            "（<a href='/about/'>予想の方法</a>）。発走時刻は変わることがある。</p></section>"
            "<section class='card' id='points'><h2>点数の目安</h2>"
            f"<p>5レースとも◎だけを選ぶと{sitekit.win5_points(1)}点（100円）。◎と〇の2頭ずつなら2×2×2×2×2＝{sitekit.win5_points(2)}点（3,200円）、"
            f"◎〇▲の3頭ずつなら3×3×3×3×3＝{sitekit.win5_points(3)}点（24,300円）になる。1点は100円。"
            "5レースすべての1着を当てたときだけ的中になり、1レースでも外れると払戻は無い。ここに載せているのは点数の計算だけで、買い方をすすめるものではない。</p>"
            f"<p>ほかの頭数の組み合わせは<a href='{keisan.TENSU}#win5'>馬券の点数計算</a>で出せる。</p></section>"
            + hist_html + sitekit.faq_html(faq, "WIN5のよくある質問")
            + "<p class='meta'><a href='/glossary/win5/'>用語集：WIN5</a>　<a href='/weekend/'>今週末の競馬まとめ</a></p>" + src)
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": BASE_URL + "/"},
        {"@type": "ListItem", "position": 2, "name": "WIN5予想", "item": BASE_URL + path}]}
    write(path, page(sitekit.win5_title(nd, close, SITE_NAME), body, path,
                     desc=f"{day}のWIN5の対象5レース（{names}）と、AIの◎・自信度。発売の締め切りは{close}。予想は{sitekit.NIGHT_BEFORE}に公開し、当日のオッズで見直す。",
                     head_extra=jsonld(ld) + jsonld(sitekit.faq_ld(faq))))
    INDEXNOW_SUFFIX[path] = sitekit.meeting_mark(nd, 5, n_pred)
    return {path: f"{TODAY[:4]}-{TODAY[4:6]}-{TODAY[6:8]}"}


def win5_notice(where: str = "top", soon_only: bool = True) -> str:
    """トップ・今週末の競馬まとめに出す1行。soon_only のときは、次のWIN5が今日か明日のときだけ（トップ：中央の開催がある日とその前の日）。"""
    nd = sitekit.win5_next(WIN5_DAYS, TODAY) if WIN5_DAYS and TODAY else None
    if not nd or (soon_only and (datetime.strptime(nd, "%Y%m%d") - datetime.strptime(TODAY, "%Y%m%d")).days > 1):
        return ""
    return (f"<p class='notice'><a href='/win5/' data-ns='{esc(where)}' data-ns-to='win5'><b>WIN5予想</b></a>　{esc(sitekit.md_wd(nd))}の対象5レースの、AIの◎と自信度を1ページにまとめた"
            f"（発売の締め切りは{esc(WIN5_DAYS[nd]['close'])}）。</p>")


# ---------------- SNS投稿の確認ページ（検索には出さない） ----------------
def social_page() -> None:
    sdir = ROOT / "social"
    if not sdir.exists():
        return
    keep = (now_jst() - timedelta(days=14)).strftime("%Y%m%d")  # 公開サイトに置くSNS画像は直近14日分だけ（サイト容量を抑える）
    for sd in sdir.iterdir():
        if sd.is_dir() and sd.name.isdigit() and sd.name >= keep:
            shutil.copytree(sd, OUT / "social" / sd.name, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.json"))
        elif sd.is_file() and sd.suffix != ".json":
            (OUT / "social").mkdir(parents=True, exist_ok=True)
            shutil.copy2(sd, OUT / "social" / sd.name)
    label = {"posted": "投稿済み", "draft": "下書き（鍵が未設定）", "pending": "投稿待ち", "failed": "失敗", "off": "対象外"}
    blocks = []
    # 日付のフォルダだけを数える（schedule/ などが「直近7日」の1枠を取っていた。監査 M6）
    for d in sorted((p.name for p in sdir.iterdir() if p.is_dir() and p.name.isdigit()), reverse=True)[:7]:
        st = load_json(sdir / d / "posts.json") or {}
        for pid, e in sorted((st.get("posts") or {}).items(), key=lambda kv: kv[1].get("created", ""), reverse=True):
            blocks.append(
                f"<section class='card sp'>" + (f"<img src='{esc(e['image'])}' alt='' loading='lazy' width='270' height='338'>" if e.get("image") else "") +  # 画像の無い投稿で生成全体を止めない
                f"<div><p class='meta'>{esc(fmt_date(d))}・{esc(e.get('kind'))}・作成 {esc(e.get('created'))}</p>"
                f"<p>X：{esc(label.get(e.get('x'), e.get('x')))}　Instagram：{esc(label.get(e.get('instagram'), e.get('instagram')))}</p>"
                f"<h3>Xの文面</h3><pre>{esc(e.get('x_text'))}</pre><h3>Instagramの文面</h3><pre>{esc(e.get('ig_caption'))}</pre>"
                + "".join(f"<p class='miss'>{esc(k)}：{esc(e[k])}</p>" for k in ('x_error', 'instagram_error') if e.get(k)) + "</div></section>")
    write("/social/", page(f"SNS投稿の確認 | {SITE_NAME}", "<h1>SNS投稿の確認</h1><p class='meta'>運営者用。直近7日分の自動投稿（下書きを含む）。</p>"
                           + ("".join(blocks) or "<p>まだありません。</p>"), "/social/", noindex=True))


# ---------------- 固定ページ ----------------
ABOUT = f"""<h1>予想の方法</h1><!--banner:about-->
<p class="answer">{SITE_NAME}は、AI（Anthropic社のClaude）が日本の中央競馬（JRA）と地方競馬の全レースを毎日予想し、外れも含めた全予想の回収率を公開するサイトである。</p>
<section class="card"><h2>更新のタイミング</h2><ul>
<li>前日夜：翌日の出馬表と各馬の近5走をもとに、午前に発走するレースと、重賞・WIN5の対象レースを予想</li>
<li>当日朝：その日のオッズを見て、前日夜に出した午前のレースの予想を見直す（本命の入れ替えや買い目の調整）</li>
<li>当日昼：当日のオッズ・馬体重と、午前の結果から判定した馬場の傾向をもとに、午後のレースを予想（前日の予想も見直す）</li>
<li>夕方：午後の結果から判定した馬場の傾向と取り直したオッズで、17時以降に発走するレースの予想を見直す</li>
<li>レースの結果が出たら（数分ごとに確認）：的中と回収率を更新。その日の全レースが終わったら1日分の成績を確定</li></ul></section>
<section class="card"><h2>評価の5軸（45点満点）</h2><ul>
<li>能力（×4）：直近5走の着順（頭数に対する順位）、相手、着差、時計、前走の人気。不利のあった走は内容で補正</li>
<li>人的（×2）：騎手と厩舎の最近の成績</li>
<li>条件適性（×1）：距離、コース、馬場状態、回り</li>
<li>展開利（×1）：想定ペースと脚質、枠順、当日の馬場の傾向</li>
<li>状態・ローテ（×1）：間隔、休み明け、馬体重</li></ul>
<p class="meta">配点は2026年11月10日に変えた（それまでは、能力×3・条件適性×2・展開利×2・状態×1・人的×1）。実際の着順をよく説明していた軸を重くした。</p></section>
<section class="card"><h2>印・自信度・買い目</h2><p>印は◎（本命）〇（対抗）▲（単穴）△（連下）☆（穴）。2026年11月10日からは、本命（◎）と自信度を「補正勝率」で決めている。補正勝率は、単勝オッズ（世の中の評価）とAIの評価点を合わせて計算した勝つ確率で、過去約740レースではオッズだけ・AIの評価だけのどちらよりも着順をよく当てた。◎は補正勝率1位の馬で、自信度はA（◎の補正勝率50%以上）・B（35〜49%）・C（35%未満）・見送りの4段階。AIが自分の評価だけで選んだ1位（評価点1位）が◎と違うときは、レースページに「AIの評価点1位」として表示している。評価点の配点は、実績で着順を説明していた割合に合わせて、能力を最も重く、次に騎手・厩舎の最近の成績を重く見ている。AIの想定勝率に単勝オッズを掛けた「妙味」は参考として表示している。判断材料が足りないレースは「見送り」にして買い目を出さない。買い目は2026年12月26日のレースから、自信度で券種を分けている。自信度A・Bは3連複フォーメーション ◎→〇▲→〇▲△（1頭目◎、2頭目〇か▲、3頭目〇▲△のどれか。△が2頭なら5点。☆は入れない）、自信度Cはワイド◎-〇の1点（◎と〇の2頭がどちらも3着以内に入れば的中）。3連複は点数が多いので、当たっても払戻が購入額を下回ること（トリガミ）がある。AIが自分の評価で付けた◎が、オッズと合わせた計算で◎から外れたレース（AIと人気の見立てが割れたレース）は、買い目を出さず印だけにする。出走を取り消した馬は外して組み直す（ワイドは▲と組む）。発走の90〜22分前にオッズを見て決め直すので、買うかどうか・券種・相手が変わることがある。3連複にしたのは、当たったときの払戻が大きく、推奨どおりに買う楽しみがある買い目にするため。10月26日〜12月24日の約2,000レースに当てはめると回収率は約77%で、ワイドだけの場合とほとんど変わらない（大当たり3件を除くと約72%で、ワイドだけの約76%より低い）。購入額は1レース平均で約3倍になる。12月12日〜25日は、どの自信度のレースもワイド◎-〇の1点だった。12月11日までの買い目は◎の単勝か複勝の1点（1〜2番人気は複勝、3〜5番人気は単勝）だったが、◎の複勝は当たっても100〜110円のことが多く、1番人気の複勝を買うだけでも同じくらい戻る。そこで12月12日に、予想の力が数字に出るワイドにした（11月11日〜12月10日のレースに当てはめると、回収率は単複の約85%に対して約81%と少し下がる）。11月10日までは自信度Aのレースで3連複フォーメーション（◎→〇▲→印全部）も買っていた。自信度Aのレースは「厳選」として成績を別に出している。単勝・複勝・馬連・馬単・3連単は使わない。</p></section>
<section class="card"><h2>当たらないこともある</h2><p>回収率は100%を下回っている。どこが弱いか、数字をどう見るかは<a href="/limits/">AI予想の実力と限界</a>に、全レースの記録で正直にまとめている。</p></section>
<section class="card support-box"><h2>運営を支援する</h2><p>予想・集計・SNS投稿はすべて自動で動いていますが、サーバー代などの運営費は個人で負担しています。応援してもよいと思ったら、<a href="{OFUSE_URL}" target="_blank" rel="noopener">OFUSE（オフセ）</a>からファンレターと一緒に支援できます（コンビニ・PayPay・クレジットカード対応）。支援の有無で予想の内容や公開範囲は変わりません。</p><p><a class="btn" href="{OFUSE_URL}" target="_blank" rel="noopener">OFUSEで応援する</a></p></section>
<section class="card"><h2>よくある質問</h2>
<h3>回収率はどう計算していますか</h3><p>すべての買い目を1点100円ずつ買ったとして、「払戻の合計÷購入額の合計」で計算しています。外れたレースも除外しません。</p>
<h3>どのレースを予想していますか</h3><p>JRAと地方競馬の、その日に開催される全レースです。データが不足するレースは「見送り」として記録します。</p>
<h3>予想のルールは変わりますか</h3><p>成績をもとに、毎週見直しています。変えたときは<a href="/changelog/">更新履歴</a>に日付と理由を書き、<a href="/strategy/">買い方別の回収率</a>で効果を確かめられるようにしています。</p><h3>予想は後から変わりますか</h3><p>当日の朝・昼・夕方に、オッズや馬場の傾向を見て前日の予想を見直すことがあります。その場合は各レースページの「更新履歴」に変更理由を残します。発走後の変更はしません。</p><h3>予想は無料で見られますか</h3><p>はい。すべてのページを無料で見られ、会員登録もありません。運営費は広告・アフィリエイト・OFUSEの支援でまかなっていて、予想の印や買い目は広告の有無で変えていません。</p><h3>どのAIが予想していますか</h3><p>Anthropic社のClaudeです。作成手順とプログラムは<a href="{REPO}">GitHub</a>で公開しています。</p><h3>予想はいつ公開されますか</h3><p>13時より前に発走するレースと、重賞・WIN5の対象レースは前日の21時ごろ、それ以外は当日の12時30分ごろです。</p><h3>過去の予想と結果は見られますか</h3><p><a href="/days/">過去の予想</a>から日付ごとに見られます。外れたレースも消さずに残しています。</p><h3>全頭くんとは何ですか</h3><p>サイトのキャラクターです。レースページの「全頭くんに質問」から、そのレースや過去の記録についてAIに質問できます。</p><h3>「AI vs あなた」とは何ですか</h3><p>レースごとに自分の◎を1頭選んで、AIの◎と勝負する遊びです。{'<a href="/vs/">月間ランキング</a>' if VS_FOOT else '月間ランキング'}に参加すると、単勝の回収率で順位が付きます。</p></section>
<section class="card"><h2>データについて</h2><p>出走表・オッズ・結果は、主催者などが公開している情報をもとにしています。正式な情報は、必ず主催者の発表でご確認ください。</p></section>"""

FAQ_LD = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
    {"@type": "Question", "name": "回収率はどう計算していますか",
     "acceptedAnswer": {"@type": "Answer", "text": "すべての買い目を1点100円ずつ買ったとして、「払戻の合計÷購入額の合計」で計算しています。外れたレースも除外しません。"}},
    {"@type": "Question", "name": "どのレースを予想していますか",
     "acceptedAnswer": {"@type": "Answer", "text": "JRAと地方競馬の、その日に開催される全レースです。データが不足するレースは見送りとして記録します。"}},
    {"@type": "Question", "name": "予想のルールは変わりますか",
     "acceptedAnswer": {"@type": "Answer", "text": "成績をもとに、毎週見直しています。変えたときは更新履歴に日付と理由を書き、買い方別の回収率ページで効果を確かめられるようにしています。"}},
    {"@type": "Question", "name": "予想は後から変わりますか",
     "acceptedAnswer": {"@type": "Answer", "text": "当日の朝・昼・夕方にオッズや馬場の傾向を見て前日の予想を見直すことがあり、変更理由を更新履歴に残します。発走後の変更はしません。"}},
    {"@type": "Question", "name": "予想は無料で見られますか",
     "acceptedAnswer": {"@type": "Answer", "text": "はい。すべてのページを無料で見られ、会員登録もありません。運営費は広告・アフィリエイト・OFUSEの支援でまかなっていて、予想の印や買い目は広告の有無で変えていません。"}},
    {"@type": "Question", "name": "どのAIが予想していますか",
     "acceptedAnswer": {"@type": "Answer", "text": "Anthropic社のClaudeです。作成手順とプログラムはGitHubで公開しています。"}},
    {"@type": "Question", "name": "予想はいつ公開されますか",
     "acceptedAnswer": {"@type": "Answer", "text": "13時より前に発走するレースと、重賞・WIN5の対象レースは前日の21時ごろ、それ以外は当日の12時30分ごろです。"}},
    {"@type": "Question", "name": "過去の予想と結果は見られますか",
     "acceptedAnswer": {"@type": "Answer", "text": "「過去の予想」から日付ごとに見られます。外れたレースも消さずに残しています。"}},
    {"@type": "Question", "name": "全頭くんとは何ですか",
     "acceptedAnswer": {"@type": "Answer", "text": "サイトのキャラクターです。レースページの「全頭くんに質問」から、そのレースや過去の記録についてAIに質問できます。"}},
    {"@type": "Question", "name": "「AI vs あなた」とは何ですか",
     "acceptedAnswer": {"@type": "Answer", "text": "レースごとに自分の◎を1頭選んで、AIの◎と勝負する遊びです。月間ランキングに参加すると、単勝の回収率で順位が付きます。"}}]}

CONTACT = f"""<h1>お問い合わせ</h1><!--banner:contact-->
<p class="answer">予想の内容についてのご意見、データの誤り、サイトの不具合、広告掲載や取材のご相談などは、このフォームからお送りください。通常2〜3日以内に返信します。</p>
<form class="contact" action="https://formsubmit.co/{CONTACT_MAIL}" method="POST">
<input type="hidden" name="_subject" value="【競馬全頭ログ】お問い合わせ">
<input type="hidden" name="_template" value="table">
<input type="hidden" name="_captcha" value="true">
<input type="hidden" name="_next" value="{BASE_URL}/contact/thanks/">
<input type="text" name="_honey" style="display:none" tabindex="-1" autocomplete="off">
<label>お名前（ニックネーム可）<input type="text" name="name" required maxlength="60"></label>
<label>メールアドレス<input type="email" name="email" required></label>
<label>種類<select name="kind">
<option>予想・データについて</option><option>サイトの不具合</option><option>広告掲載・取材</option><option>その他</option></select></label>
<label>対象のページ（任意）<input type="url" name="page" placeholder="https://www.ai-keiba-log.com/..."></label>
<label>内容<textarea name="message" rows="7" required maxlength="3000"></textarea></label>
<p class="meta">送信いただいた内容は、回答のためにのみ使用します。<a href="/privacy/">プライバシーポリシー</a></p>
<button type="submit" class="btn">送信する</button>
</form>
<p class="meta">フォームが使えない場合は、メールで {CONTACT_MAIL} へお送りください。</p>"""

THANKS = f"""<h1>送信しました</h1>
{zk_art("bow", '<p class="answer">お問い合わせを受け付けました。通常2〜3日以内に、ご記入のメールアドレスへ返信します。</p>')}
<p><a href="/">トップへ戻る</a></p>"""

GLOSS_COLUMN = {  # 用語 → このサイトの実データのコラム
    "tansho": "tansho-fukusho", "fukusho": "tansho-fukusho", "umaren": "umaren-umatan-wide", "umatan": "umaren-umatan-wide", "wide": "umaren-umatan-wide",
    "sanrenpuku": "sanrenpuku-formation", "formation": "sanrenpuku-formation", "box": "baken-tensu-keisan", "nagashi": "baken-tensu-keisan",
    "ten": "baken-tensu-keisan", "odds": "odds-shoritsu", "ninki": "ninki-shoritsu", "kitaichi": "kitaichi-kai", "kaishuritsu-gen": "kaishuritsu",
    "nige": "kyakushitsu-shoritsu", "senko": "kyakushitsu-shoritsu", "sashi": "kyakushitsu-shoritsu", "oikomi": "kyakushitsu-shoritsu",
    "kyakushitsu": "kyakushitsu-shoritsu", "uchiwaku": "wakujun-yuri", "bataiju": "bataiju", "yasumiake": "yasumiake", "rento": "yasumiake",
    "katai": "areru-race", "banei": "banei-yosou", "jiba": "chuo-chihou", "ai-yoso": "ai-keiba-yosou-ataru", "netto": "chihou-keiba-net",
    "shirushi-gen": "yosou-page-mikata", "honmei": "nibanninki", "kojoritsu": "baken-shurui", "ukeoi": "kaishuritsu",
}


def glossary_terms() -> list[dict]:
    out = []
    for f in sorted((ROOT / "data" / "glossary").glob("*.json")):
        x = load_json(f)
        if x and x.get("term"):
            out.append(x)
    return out


def glossary_page() -> str:
    items = "".join(f"<dt id='{k}'>{esc(t)}</dt><dd>{esc(d)}</dd>" for k, t, d in GLOSSARY)
    terms = glossary_terms()
    cats: dict = {}
    for x in terms:
        cats.setdefault(x.get("category", "その他"), []).append(x)
    gen = "".join(f"<section class='card'><h2>{esc(c)}</h2><ul class='gl-list'>"
                  + "".join(f"<li><a href='/glossary/{esc(x['slug'])}/'><b>{esc(x['term'])}</b></a><span>{esc(x['short'])}</span></li>" for x in lst)
                  + "</ul></section>" for c, lst in cats.items())
    return page(f"競馬用語集：馬券・レース・コース・展開の言葉{f'（{len(terms)}語）' if terms else ''} | {SITE_NAME}",
                f"<p class='crumb'><a href='/'>トップ</a> › 用語集</p><h1>競馬用語集</h1>" + banner("glossary") +
                f"<p class='answer'>競馬でよく使う言葉を、始めたばかりの人にも分かるように説明している。それぞれの用語のページには、払戻の大きさ・人気別の成績・このサイトのAIの成績など、実際のレースから数えた数字も載せている。予想ページの用語をタップするとここに飛ぶ。</p>"
                + gen + f"<section class='card'><h2>このサイトの予想で使う言葉</h2><dl class='gloss'>{items}</dl></section>", "/glossary/",
                desc="競馬用語集。単勝・複勝・3連単などの馬券、重賞・ハンデ戦などのレース、逃げ・差しなどの展開、馬体重・斤量など、競馬の言葉を初心者向けに説明。")


def glossary_term_pages() -> dict[str, str]:
    terms = glossary_terms()
    by = {x["slug"]: x for x in terms}
    out = {}
    for x in terms:
        path = f"/glossary/{x['slug']}/"
        rel = "".join(f"<li><a href='/glossary/{r}/'>{esc(by[r]['term'])}</a>：{esc(by[r]['short'])}</li>" for r in x.get("related") or [] if r in by)
        same = [y for y in terms if y.get("category") == x.get("category") and y["slug"] != x["slug"]][:8]
        col = GLOSS_COLUMN.get(x["slug"])
        col_ok = bool(col and (ROOT / "columns" / f"{col}.md").exists())
        # このサイトが集めた記録から、その用語に関係する数字を足す（一般的な説明だけでは、どのサイトにもある内容になるため）
        gd_html, _gd_text = glossdata.section(x["slug"], x["term"])
        if gd_html and col_ok:  # くわしい解説のコラムがある用語は、数字の箱の最後から案内する
            gd_html = gd_html.replace("<p class='meta'>元にした記録", f"<p>この用語をデータでくわしく見た<a href='/column/{col}/'>コラム</a>もある。</p><p class='meta'>元にした記録", 1)
        col_html = (gd_html or (f"<section class='card'><h2>実際のデータで見る</h2><p>このサイトの全レースの記録を使った解説：<a href='/column/{col}/'>コラムを読む</a></p></section>"
                                if col_ok else ""))
        ld = {"@context": "https://schema.org", "@type": "DefinedTerm", "name": x["term"], "description": x["short"],
              "inDefinedTermSet": {"@type": "DefinedTermSet", "name": f"{SITE_NAME} 競馬用語集", "url": BASE_URL + "/glossary/"}, "url": BASE_URL + path}
        body = (f"<p class='crumb'><a href='/'>トップ</a> › <a href='/glossary/'>用語集</a> › {esc(x['term'])}</p>"
                f"<h1>{esc(x['term'])}<small class='meta'>（{esc(x.get('reading', ''))}）</small>とは</h1><p class='answer'>{esc(x['short'])}</p>"
                f"<section class='card'><h2>説明</h2><p>{esc(x['body'])}</p>"
                + (f"<h3>例</h3><p>{esc(x['example'])}</p>" if x.get("example") else "")
                + (f"<h3>予想やデータを見るときのポイント</h3><p>{esc(x['tip'])}</p>" if x.get("tip") else "") + "</section>"
                + ("<p class='notice'><a href='/win5/'>WIN5の対象5レースと、AIの◎を見る →</a></p>" if x["slug"] == "win5" and WIN5_DAYS else "")
                + (f"<p class='notice'><a href='{keisan.GLOSS_LINK[x['slug']][0]}'>{esc(keisan.GLOSS_LINK[x['slug']][1])} →</a></p>" if x["slug"] in keisan.GLOSS_LINK else "")
                + col_html
                + (f"<section class='card'><h2>関連する用語</h2><ul>{rel}</ul></section>" if rel else "")
                + (f"<section class='card'><h2>「{esc(x.get('category', ''))}」のほかの用語</h2><p>" + "　".join(f"<a href='/glossary/{y['slug']}/'>{esc(y['term'])}</a>" for y in same) + "</p></section>" if same else "")
                + f"<p class='meta'>AIが書いた説明を、{esc(x.get('updated', ''))}時点で掲載。ルールの正式な内容は主催者の発表を確認してほしい。</p>"
                + aff_line("gloss") + weekly.next_card("glossary"))
        # 題名に答えの要点を入れる（検索では5〜7位に出ているのに押されていなかった。「とは｜用語集」だけでは中身が伝わらない）
        # 文の終わりの言い切り（「〜ということ。」など）を外す。外したあとに「という」「と」が残る形（文の途中で切れて見える）は使わない
        gist = re.sub(r"(ということ|のことである|のことをいう|である|のこと|こと|をいう|を指す|を表す)?。$", "", x["short"].strip())
        gist = gist if len(gist) <= 30 and not re.search(r"(という|といった|を|が|に|で|や|、)$", gist) else ""
        title = (f"{x['term']}とは？{gist}{'【競馬用語】' if len(x['term']) + len(gist) <= 26 else ''}｜{SITE_NAME}" if gist else f"{x['term']}とは？意味と使い方を例つきで解説【競馬用語】｜{SITE_NAME}")
        desc = (f"{x['term']}（{x['reading']}）とは、" if x.get("reading") else f"{x['term']}とは、") + x["short"] + (f" 例：{x['example']}" if x.get("example") else "")
        bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": BASE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "用語集", "item": BASE_URL + "/glossary/"},
            {"@type": "ListItem", "position": 3, "name": x["term"], "item": BASE_URL + path}]}
        # 1語ずつのページは Google にだけ載せない（2026-12-11〜。11月のコアアップデートで落ちた「1語1ページ」の形。一覧の /glossary/ は載せる）
        write(path, page(title, body, path, desc=desc[:118], head_extra=jsonld(ld) + jsonld(bc), noindex="google", hidden=sitekit.GOOGLE_OFF_SINCE))
        # 更新日：数字は毎日少しずつ変わるが、検索エンジンへのお知らせは週に1回で足りるので、その週の月曜にする
        wk = (datetime.strptime(TODAY, "%Y%m%d") - timedelta(days=datetime.strptime(TODAY, "%Y%m%d").weekday())).strftime("%Y-%m-%d") if TODAY else ""
        out[path] = max(x.get("updated") or "", wk) if gd_html else x.get("updated")
    return out


FURUSATO = load_json(ROOT / "data" / "furusato.json") or {}
FURU_GROUPS = [("support", "引退した馬を支援する", "引退した競走馬が余生を過ごす牧場や、その世話をする団体への寄付。返礼品のないものが多く、少額から選べる。"),
               ("visit", "馬に会う・競馬場で観る", "牧場や施設で馬に会える券、競馬場の指定席、自分の名前を付けられるレースなど、出かけて楽しむ返礼品。"),
               ("meiba", "名馬ごとのグッズ", "引退した名馬が暮らす町や、ゆかりのある町の返礼品。同じ馬の品が続くように並べている。"),
               ("jra", "トレーニング・センターの町の品", "JRAの美浦（茨城県）・栗東（滋賀県）のトレーニング・センターにちなんだ返礼品。調教で使われたゼッケンや蹄鉄など。"),
               ("goods", "そのほかの馬・競馬のグッズ", "勝負服や蹄鉄を使った品、馬のまちのお菓子など。")]


def furusato_url(it: dict) -> str:
    """楽天ふるさと納税の返礼品へのリンク（A8.net 経由の楽天アフィリエイト）。A8の楽天ツールが出すリンクと同じ形に組み立てる。"""
    from urllib.parse import quote
    q = lambda x: quote(x, safe="")  # noqa: E731
    inner = (f"https://hb.afl.rakuten.co.jp/hgc/{it['hgc']}/{FURUSATO['media']}_{FURUSATO['a8mat'].replace('+', '_')}"
             f"?pc={q(it['item'])}&m={q(it['m'])}&rafcid={FURUSATO['rafcid']}")
    return f"https://rpx.a8.net/svt/ejp?a8mat={FURUSATO['a8mat']}&rakuten=y&a8ejpredirect={q(inner)}"


def furusato_items(group: str | None = None) -> list[dict]:
    out = [it for it in FURUSATO.get("items", []) if (group is None or it["group"] == group) and not (it.get("until") and TODAY and TODAY > it["until"])]
    return sorted(out, key=lambda it: it.get("horse", "")) if group == "meiba" else out


def furusato_card(it: dict, page_link: bool = False) -> str:
    u = furusato_url(it)
    a = f"href='{u}' target='_blank' rel='nofollow sponsored noopener' data-aff='rakuten-furusato'"
    return (f"<li><a class='fimg' {a} tabindex='-1' aria-hidden='true'><img src='{esc(it['img'])}?_ex=128x128' alt='' width='96' height='96' loading='lazy'></a>"
            f"<div><b>{esc(it['title'])}</b>" + (f"<a class='fhorse' href='/meiba/{MEIBA_SLUG[it['horse']]}/'>{esc(it['horse'])}の現在</a>" if page_link and it.get("horse") in MEIBA_SLUG else "") + f"<span class='meta'>{esc(it['city'])}・寄付額 {esc(it['price'])}</span>"
            f"<p>{esc(it['note'])}</p><a class='fbtn' {a}>楽天ふるさと納税で見る</a></div></li>")


def furusato_page() -> str:
    """馬に関わるふるさと納税のまとめ（2026-11-25）。競馬そのものの広告がほとんど無いので、馬券を買わない人にも関係のある案内として作った。
    ポイント還元の話は書かない（2025年10月から、ふるさと納税サイトのポイント付与は禁止）。"""
    chk = FURUSATO.get("checked", "")
    chk_jp = f"{int(chk[:4])}年{int(chk[5:7])}月{int(chk[8:10])}日" if chk else ""
    horses = list(dict.fromkeys(it["horse"] for it in furusato_items("meiba") if it.get("horse")))
    toc = ("<p class='ftoc'>" + "".join(f"<a href='#{g}'>{esc(h)}（{len(furusato_items(g))}）</a>" for g, h, _ in FURU_GROUPS if furusato_items(g)) + "</p>"
           + (f"<p class='meta'>名馬：{'・'.join((f'<a href=\'/meiba/{MEIBA_SLUG[h]}/\'>{esc(h)}</a>' if h in MEIBA_SLUG else esc(h)) for h in horses)}</p>" if horses else ""))
    secs = toc + "".join(
        f"<section class='card'><h2 id='{g}'>{esc(h)}</h2><p>{esc(lead)}</p><ul class='furu'>{''.join(furusato_card(it, page_link=True) for it in furusato_items(g))}</ul></section>"
        for g, h, lead in FURU_GROUPS if furusato_items(g))
    n = len(furusato_items())
    body = (f"<p class='crumb'><a href='/'>トップ</a> › 馬に関わるふるさと納税</p><h1>馬に関わるふるさと納税まとめ</h1>"
            f"<p class='answer'>引退した競走馬の支援、馬に会える券や競馬場の指定席、名馬ごとのグッズ、トレーニング・センターの町の品など、馬と競馬に関わるふるさと納税の返礼品を{n}件まとめた。"
            f"寄付額は1,000円からあり、返礼品を受け取らずに馬の支援だけをすることもできる。</p>"
            f"<p class='aff'><span class='pr'>PR</span>このページのリンクは広告（楽天ふるさと納税）を含む。寄付額と受付の状況は{chk_jp}に確認したもので、変わることがある。申し込みの前に、リンク先の表示を確かめてほしい。</p>"
            + secs
            + ("<p class='notice'><a href='/column/guide-intaiba-shien/'><b>引退した競走馬を支援する方法</b></a>　寄付・会いに行く・グッズ・競技会の4つの入口と、関係者の取り組みをまとめたガイド。</p>"
               if (ROOT / "columns" / "guide-intaiba-shien.md").exists() else "") +
            "<section class='card'><h2>ふるさと納税のしくみ（かんたんに）</h2><ul>"
            "<li>自治体に寄付をすると、寄付額から2,000円を引いた額が、所得税と住民税から差し引かれる。</li>"
            "<li>差し引かれる額には上限があり、収入や家族の人数で変わる。上限を超えた分は自己負担になる。</li>"
            "<li>その年の分として扱われるのは、12月31日までに支払いが済んだ寄付。</li>"
            "<li>会社員などで寄付先が5つまでなら、確定申告をしなくてよい「ワンストップ特例」が使える（寄付のたびに申請が必要）。</li></ul>"
            "<p class='meta'>正確な条件と上限の額は、総務省の「ふるさと納税ポータルサイト」や各サイトの計算ページで確認してほしい。</p></section>"
            "<section class='card'><h2>このページについて</h2><p>このサイトの運営者が、楽天市場に出ている返礼品から馬・競馬に関わるものを選んだ。"
            "寄付の集まり方や使い道は自治体と各団体が決めていて、このサイトは関わっていない。返礼品は予告なく終わることがある。</p></section>"
            + f"<img src='https://www16.a8.net/0.gif?a8mat={FURUSATO.get('a8mat', '')}' alt='' width='1' height='1' style='position:absolute;width:1px;height:1px'>"
            + share_links(BASE_URL + "/furusato/", "馬に関わるふるさと納税まとめ（引退馬の支援・競馬場の指定席・名馬のグッズ）"))
    return page(f"馬に関わるふるさと納税まとめ｜引退馬の支援・競馬場の指定席・名馬グッズ｜{SITE_NAME}", body, "/furusato/",
                desc=f"引退した競走馬の支援（1,000円〜）、馬に会える券、大井競馬場の指定席、名馬のグッズなど、馬と競馬に関わるふるさと納税の返礼品{n}件を種類別にまとめた。")


MEIBA = load_json(ROOT / "data" / "meiba.json") or {}
MEIBA_SLUG = {x["name"]: x["slug"] for x in MEIBA.get("items", [])}


def meiba_pages() -> dict[str, str]:
    """引退した名馬のページ（2026-11-25）。馬名で調べた人に、現役のころの成績・引退後の暮らし・応援のしかた（ふるさと納税のグッズと寄付）をまとめて見せる。
    事実は data/meiba.json の sources で確かめたものだけを書く。"""
    out = {}
    chk = MEIBA.get("checked", "")
    chk_jp = f"{int(chk[:4])}年{int(chk[5:7])}月{int(chk[8:10])}日" if chk else ""
    allx = MEIBA.get("items", [])
    for x in allx:
        path = f"/meiba/{x['slug']}/"
        goods = [it for it in furusato_items("meiba") if it.get("horse") == x["name"]]
        sup = [it for it in furusato_items("support") if "ヴェルサイユ" in it["title"]]
        prof = "".join(f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in [["生年月日", x["born"]]] + x.get("profile", []))
        others = "　".join(f"<a href='/meiba/{y['slug']}/'>{esc(y['name'])}</a>" for y in allx if y["slug"] != x["slug"])
        src = "".join(f"<li><a href='{esc(u)}' target='_blank' rel='noopener'>{esc(t)}</a></li>" for t, u in x.get("sources", []))
        body = (f"<p class='crumb'><a href='/'>トップ</a> › <a href='/furusato/#meiba'>馬に関わるふるさと納税</a> › {esc(x['name'])}</p>"
                f"<h1>{esc(x['name'])}の現在：引退後の暮らしと応援のしかた</h1>"
                f"<p class='answer'>{esc(x['now'])}（{chk_jp}に確認）{esc(x['career'])}</p>"
                f"<section class='card'><h2>プロフィール</h2><div class='scroll'><table><tbody>{prof}</tbody></table></div></section>"
                f"<section class='card'><h2>主な成績</h2><p>{esc(x['career'])}</p><ul>{''.join(f'<li>{esc(w)}</li>' for w in x['wins'])}</ul></section>"
                f"<section class='card'><h2>引退してから</h2><p>{esc(x['after'])}</p><p>{esc(x['now'])}</p>"
                "<p class='meta'>馬の居場所や見学の可否は変わることがある。会いに行く前に、牧場の公式サイトで見学の決まりを確認してほしい。</p></section>"
                + (f"<section class='card'><h2>{esc(x['name'])}を応援する</h2>"
                   "<p class='aff'><span class='pr'>PR</span>下のリンクは広告（楽天ふるさと納税）を含む。寄付額と受付の状況は変わることがある。</p>"
                   f"<ul class='furu'>{''.join(furusato_card(it) for it in goods + sup)}</ul>"
                   "<p class='meta'>ほかの名馬のグッズや、引退馬を支援する寄付は<a href='/furusato/'>馬に関わるふるさと納税まとめ</a>に載せている。"
                   "支援のしかた全体は<a href='/column/guide-intaiba-shien/'>引退した競走馬を支援する方法</a>にまとめた。</p></section>" if goods or sup else "")
                + f"<section class='card'><h2>同じ牧場で暮らす名馬</h2><p>{others}</p></section>"
                f"<section class='card'><h2>出典</h2><ul>{src}</ul><p class='meta'>公開情報をもとにAIがまとめた（{chk_jp}時点）。</p></section>"
                + (f"<img src='https://www16.a8.net/0.gif?a8mat={FURUSATO.get('a8mat', '')}' alt='' width='1' height='1' style='position:absolute;width:1px;height:1px'>" if goods or sup else "")
                + share_links(BASE_URL + path, f"{x['name']}の現在：引退後の暮らしと応援のしかた"))
        bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": SITE_NAME, "item": BASE_URL + "/"},
            {"@type": "ListItem", "position": 2, "name": "馬に関わるふるさと納税", "item": BASE_URL + "/furusato/"},
            {"@type": "ListItem", "position": 3, "name": x["name"], "item": BASE_URL + path}]}
        # Google にだけ載せない（2026-12-11〜。ふるさと納税の案内が中心の短いページ。Bing などには今までどおり見える）
        write(path, page(f"{x['name']}の現在｜引退後の暮らし・主な成績・グッズ｜{SITE_NAME}", body, path,
                         desc=(x["now"] + x["career"])[:118], head_extra=jsonld(bc), noindex="google", hidden=sitekit.GOOGLE_OFF_SINCE))
        out[path] = chk
    return out


def furusato_line(where: str = "") -> str:
    """ほかのページからの案内（サイト内リンク。広告ではない）。"""
    if not FURUSATO.get("items"):
        return ""
    return (f"<p class='notice'><a href='/furusato/' data-ns='{where}' data-ns-to='furusato'><b>馬に関わるふるさと納税まとめ</b></a>　"
            "引退した競走馬の支援（1,000円〜）、競馬場の指定席、名馬のグッズ。今年の分は12月31日まで。</p>")


def limits_page(t: dict, worst_venue: tuple[str, str] | None, jrows: list[dict]) -> str:
    """AI予想の実力と限界（/limits/。2026-12-11 に作り直し）。数字は全レースの記録から組み立てのたびに計算する（site/jitsuryoku.py）。
    それまでは本文が短く、「◎の複勝だけなら80%前後」など手で書いた数字が古くなっていた。"""
    P = jitsuryoku.pct
    now = [r for r in jrows if r["d"] >= HONMEI_FROM]  # ◎の決め方（補正勝率）は11/11から同じ。12/12に変えたのは買い目だけ
    since = f"{int(HONMEI_FROM[4:6])}月{int(HONMEI_FROM[6:8])}日"
    fav = jitsuryoku.compare_favorite(now)
    ai = jitsuryoku.compare_ai_top(now)
    sk = jitsuryoku.skip_stats(jrows)
    seg = jitsuryoku.segments(jrows)
    a = fav.get("all")
    below = t["stake"] and t["ret"] < t["stake"]
    lead = (f"このサイトの予想は、{'現時点で馬券の収支をプラスにできていない' if below else '今のところ収支はプラス'}（全期間{t['n']:,}レースで累計回収率{t['roi']}）。"
            f"一方で、◎の馬が3着以内に入った割合は{t['top3']}。")
    if a and a["n"]:
        lead += f"{since}からの{a['n']:,}レースでは、◎の3着内率{P(a['hon_top3'], a['n'])}に対して、同じレースの1番人気は{P(a['fav_top3'], a['n'])}だった。"
    lead += "どこが当たっていて、どこが当たっていないかを、全レースの記録で正直にまとめた。"

    def fav_row(lab: str, x: dict, same: bool = True) -> str:
        return (f"<tr><td>{lab}</td><td>{x['n']:,}</td><td>{P(x['hon_win'], x['n'])}</td><td><b>{P(x['hon_top3'], x['n'])}</b></td>"
                f"<td>{P(x['fav_win'], x['n'])}</td><td>{P(x['fav_top3'], x['n'])}</td><td>{P(x['same'], x['n']) if same else '―'}</td></tr>")
    fav_html = ""
    if a and a["n"]:
        d = a["diff"]
        trs = "".join(fav_row(lab, fav[k]) for k, lab in (("all", "全体"), ("jra", "中央"), ("nar", "地方")) if fav.get(k))
        if d["n"]:
            trs += fav_row("◎が1番人気でないレース", {**d, "same": 0}, same=False)
        if d["n"]:
            cmp_ = "下回っている" if d["hon_top3"] < d["fav_top3"] else ("上回っている" if d["hon_top3"] > d["fav_top3"] else "同じ")
            note = (f"◎を1番人気以外の馬にしたレース（{d['n']:,}レース）では、◎の3着内率は{P(d['hon_top3'], d['n'])}で、"
                    f"そのレースの1番人気（{P(d['fav_top3'], d['n'])}）を{cmp_}。"
                    + ("人気と違う馬を本命にして当てるのは、まだできていない。" if cmp_ == "下回っている" else ""))
        else:
            note = ""
        fav_html = (f"<section class='card'><h2>◎と1番人気を比べる</h2><p>{since}から、同じレースの1番人気と◎の着順を比べた（{a['n']:,}レース）。"
                    f"◎が1番人気だったのは{P(a['same'], a['n'])}。{esc(note)}</p>"
                    "<div class='scroll wr'><table><thead><tr><th>区分</th><th>レース</th><th>◎の勝率</th><th>◎の3着内率</th><th>1番人気の勝率</th><th>1番人気の3着内率</th><th>◎が1番人気</th></tr></thead>"
                    f"<tbody>{trs}</tbody></table></div>"
                    "<p class='meta'>人気は発走の約8分前に記録した単勝の人気で、最終の人気と少し違うことがある（記録が無いレースは比べていない）。"
                    "見送りのレースと、◎が取消・除外になったレースは含まない。馬券の回収率の比べ方は<a href='/strategy/#baseline'>買い方別</a>にある。</p></section>")
    ai_html = ""
    if ai["n"]:
        better = ai["hon_top3"] > ai["ai_top3"]
        ai_html = (f"<section class='card'><h2>AIの評価だけの1位と、オッズを合わせた◎</h2>"
                   f"<p>{since}から、◎はAIの評価点と単勝オッズ（世の中の見立て）を合わせた{term('adjpct', '補正勝率')}で決めている。"
                   f"{ai['races']:,}レースのうち{ai['n']:,}レースで、AIの評価点が最も高い馬と◎が違った。そのレースの成績は次のとおり。"
                   f"{'AIの評価だけで本命を決めるより、オッズを合わせたほうが当たっている。' if better else 'この期間は、オッズを合わせた◎が、AIの評価だけの1位より当たっていない。'}</p>"
                   "<div class='scroll wr'><table><thead><tr><th>本命の決め方</th><th>レース</th><th>勝率</th><th>3着内率</th></tr></thead><tbody>"
                   f"<tr><td>AIの評価点だけの1位</td><td>{ai['n']:,}</td><td>{P(ai['ai_win'], ai['n'])}</td><td>{P(ai['ai_top3'], ai['n'])}</td></tr>"
                   f"<tr><td>◎（オッズを合わせた1位）</td><td>{ai['n']:,}</td><td>{P(ai['hon_win'], ai['n'])}</td><td><b>{P(ai['hon_top3'], ai['n'])}</b></td></tr>"
                   "</tbody></table></div><p class='meta'>評価点の1位が同点で2頭以上いたレース、見送りのレースは含まない。2頭が同じ馬だったレースは比べていない。</p></section>")
    skip_html = ""
    if sk["skip"]["n"]:
        x, y = sk["skip"], sk["bought"]
        skip_html = (f"<section class='card'><h2>見送りにしたレース</h2><p>判断の材料が足りないとして買い目を出さなかった「見送り」は{x['n']:,}レース。"
                     f"その場合も◎は付けて着順を記録していて、3着内率は{P(x['top3'], x['n'])}だった（買い目を出したレースは{P(y['top3'], y['n'])}）。"
                     f"{'見送りの判断は、当たりにくいレースをおおむね避けられている。' if x['top3'] * y['n'] < y['top3'] * x['n'] else 'この期間は、見送りにしたレースのほうが◎がよく当たっていた。'}</p></section>")
    segs = [(lab, v) for lab, v in seg if v["n"]]
    seg_html = ""
    if segs:
        trs = "".join(f"<tr><td>{esc(lab)}</td><td>{v['n']:,}</td><td>{P(v['win'], v['n'])}</td><td>{P(v['top3'], v['n'])}</td><td>{v['roi']}</td></tr>" for lab, v in segs)
        wv = f"場別では{esc(worst_venue[0])}が最も悪い（回収率{esc(worst_venue[1])}）。" if worst_venue else ""
        seg_html = ("<section class='card'><h2>レースの種類ごと</h2>"
                    f"<p>{wv}場ごと・自信度ごとの成績は<a href='/results/'>成績</a>、距離・頭数・人気ごとの◎の成績は<a href='/tokui/'>AIの得意・不得意</a>、重賞だけの成績は<a href='/results/#graded'>成績の「重賞の成績」</a>にある。</p>"
                    "<div class='scroll wr'><table><thead><tr><th>区分</th><th>レース</th><th>◎の勝率</th><th>◎の3着内率</th><th>回収率</th></tr></thead>"
                    f"<tbody>{trs}</tbody></table></div><p class='meta'>全期間（10/26〜）。見送りは含まない。回収率は買い目どおりに各点100円で買った場合。重賞と重賞以外は、中央・地方の両方を含む。</p></section>")
    body = (f"<p class='crumb'><a href='/'>トップ</a> › AI予想の実力と限界</p><h1>AI予想の実力と限界</h1>{banner('limits')}"
            + zk_art('study', f"<p class='answer'>{esc(lead)}</p>")
            + fav_html + ai_html + skip_html + seg_html
            + """<section class='card'><h2>AIが苦手なこと</h2>
<ul><li>通過順や脚質のデータが取れないレース（ばんえい競馬など）。</li><li>転入初戦や休み明けなど、近走データが足りない馬。これらは「見送り」にしている。</li><li>当日の馬場の急変、出遅れ、不利などの偶然。予想は発走20分前以降は変えない。</li><li>前日夜に出す予想。オッズが出ていない時点で本命を決めるため、当日に出した予想より成績が悪い。2026年11月7日からは、当日朝にその日のオッズで見直している。</li><li>オッズが締め切り直前に大きく動くレース。予想に使うのは予想を出した時点のオッズで、最終オッズとは違う。</li></ul></section>
<section class='card'><h2>この数字の見方</h2>
<ul><li>どの数字も、外れたレースを除外せずに数えている。回収率は、すべての買い目を1点100円ずつ買ったとして計算している。都合のいい期間だけを切り取っていない。</li><li>レース数が少ない（目安50レース未満）数字は、高配当が1回出ただけで大きく動くので、参考程度に。</li><li>数字は全レースの記録から毎日計算し直している。記録はCSVで<a href='/data/results_ledger.csv' download>ダウンロード</a>できる。</li><li>◎が取消・除外になったレースは、このページの表（1番人気との比較・見送り・レースの種類ごと）では数えていない。そのため、<a href='/results/'>成績</a>の数字と少し違うことがある。</li><li>予想のルールは成績を見て変えることがある。変更は<a href='/changelog/'>更新履歴</a>に残す。</li></ul></section>
<section class='card'><h2>お願い</h2><p>予想は情報提供であり、的中や利益を保証しない。馬券はご自身の判断と責任で、無理のない金額で。20歳未満の方は馬券を購入できない。</p></section>""")
    desc = (f"競馬全頭ログのAI予想を全{t['n']:,}レースの記録で検証。◎の3着内率{t['top3']}"
            + (f"、同じレースの1番人気は{P(a['fav_top3'], a['n'])}" if a and a["n"] else "")
            + f"。AIの評価だけの1位との比較、見送りにしたレース、苦手なレースの種類。累計回収率{t['roi']}。")
    return page(f"AI予想の実力と限界｜◎と1番人気の比較・見送り・苦手なレース | {SITE_NAME}", body, "/limits/", desc=desc)


def tokui_rows(by_date: dict) -> list[dict]:
    """「AIの得意・不得意」に使う、レースごとの行（site/tokui.py）。◎の決め方が今と同じ日から、結果が出たレースだけ。"""
    tracks = tokui.track_index(p for ps in by_date.values() for p in ps)
    rows = (tokui.make_row(d, p, tracks) for d in sorted(by_date) if d >= HONMEI_FROM for p in by_date[d] if not cancelled(p))
    return [r for r in rows if r]


def tokui_page(rows: list[dict]) -> str:
    """AIの得意・不得意（/tokui/。2026-12-25〜）。数字は組み立てのたびに全レースの記録から計算する。"""
    t = tokui.total(rows)
    body = (f"<p class='crumb'><a href='/'>トップ</a> › AIの得意・不得意</p><h1>AIの得意・不得意</h1>{banner('limits', slim=True)}" + tokui.sections(rows)
            + "<p class='notice'>買い目どおりに買った成績は<a href='/results/'>成績</a>、1番人気との比較や見送りの成績は<a href='/limits/'>AI予想の実力と限界</a>、予想の決まりを変えた記録は<a href='/changelog/'>更新履歴</a>へ。</p>"
            "<p class='meta'>予想は情報提供であり、的中や利益を保証しない。馬券はご自身の判断と責任で。20歳未満の方は馬券を購入できない。</p>")
    desc = (f"AIの競馬予想は、どの競馬場・距離・頭数でよく当たり、どこで外れるか。{t['n']:,}レースの記録から、◎の3着以内の割合（全体{jitsuryoku.pct(t['top3'], t['n'])}）と、"
            "単勝・複勝を100円ずつ買ったときの戻りを条件ごとに、悪い数字も含めて公開。")
    return page(f"AIの得意・不得意｜競馬場・距離・頭数ごとの◎の成績 | {SITE_NAME}", body, "/tokui/", desc=desc)


SITE_CHANGES = [
    ("2027-01-01", "コラムに、作っている人と運営者情報への案内を載せた。運営者情報に、AIと運営者の分担、数字の出し方、誤りを見つけたときの直し方、広告と予想の関係を書き足した。トップの下に、このサイトの記録を確かめられるページへの案内を置いた。"),
    ("2026-12-25", "「AIの得意・不得意」のページを公開した。AIの◎がどの競馬場・距離・頭数・人気でよく走り、どこで走らないかを、悪い数字も含めて全レースの記録から並べている。数字は結果が入るたびに自動で変わる。"),
    ("2026-12-24", "サイトの見た目を作り直した。トップは注目の重賞の絵と、発走時刻・レース名・AIの◎・自信度・結果を並べた一覧に。レースページは1Rから最終Rまでをその場で切り替えられ、評価点を棒で見比べられる。気になるレースはしおりの印でお気に入りに入れられる（いまお使いのブラウザにだけ保存）。"),
    ("2026-12-21", "ページを半分ほど読んだところで、画面の左下に注目の特集（有馬記念など）への小さな案内を1回だけ出すようにした。有馬記念のページを読んでいる人には、次のホープフルステークス・東京大賞典の特集を案内する。×で閉じると3日間は出ない。"),
    ("2026-12-20", "特集「高知競馬のファイナルレース」を公開した。高知競馬の1日の最終レースを、このサイトが記録した結果から集計し、1番人気の勝率と配当をほかのレースと比べ、全レースの結果とAI予想の成績（外れも含む）を載せた。開催のたびに自動で更新する。高知のファイナルレースのページと、高知の競馬場ページから案内している。"),
    ("2026-12-20", "読みやすさを直した。レースページの結果に1〜3着の馬名とこのサイトの印を出し、ページ下の前後のレースへのリンクがスマホで切れないようにした。"
                   "発走済みのレースの「AI vs あなた」は短くし、発走前のレースへの案内にした。成績の日別の表は日付を短くし、押すとその日の予想へ移るようにした。"),
    ("2026-12-13", "12月12日（土）の中央競馬36レースは、出馬表を取得できず予想を出せなかった。成績のページにそのことを書いた（この日の中央のレースは成績に入っていない）。"
                   "重賞の結果の一覧は、JRAの成績ページを読めない間は別の取得元の確定結果から作り、出典にそのレース名を書く。"),
    ("2026-12-25", "買い目を12月26日のレースから自信度A・Bは3連複、Cはワイド◎-〇の1点にしたのに合わせて、サイトの説明を直した。買い方別のページに新しい買い方と自信度ごとの内訳を足し、"
                   "「比べる基準」は、サイトと同じ券種を人気順に買った場合と比べるようにした。成績の「今のルール」と厳選レースの回収率は、12月26日から数え直す。"),
    ("2026-12-11", "買い目を12月12日からワイド◎-〇の1点にしたのに合わせて、サイトの説明を直した。買い方別のページの「比べる基準」に、"
                   "人気どおりに買った場合として「1・2番人気のワイド」を足した（サイトが買わなかったレースは比べない）。"
                   "レースページの「相手を絡めるなら（参考）」は「ほかの組み合わせ（参考）」にし、買い目と同じ組み合わせを出さないようにした。"
                   "用語集に「AIと人気が割れたレース」を足した。"),
    ("2026-12-07", "取りやめになったレースを「取りやめ」と表示するようにした。12月6日の高知・佐賀の4R以降（17レース）が「結果待ち」のままになっていた。"
                   "馬券は返還になるので、当日の成績の数にも入れていない。"),
    ("2026-12-07", "画面の下に出していたアンケートをやめた。見送りのレースの行に「見送り」が2つ並んでいたのと、"
                   "スマホで「過去の結果」の表の2着・3着が画面からはみ出していたのを直した。"
                   "検索結果に出る説明文の回収率は、ページの上と同じく今のルールの数字を先に書き、全期間の累計も並べるようにした。"),
    ("2026-12-07", "東京大賞典のレースガイドと「過去10年の結果」、年末年始の競馬日程、地方競馬の馬券の買い方の記事に、楽天競馬のPRを載せた"
                   "（東京大賞典のレースガイドには、中央のレース向けのPRが出ていた）。"),
    ("2026-12-04", "馬券の計算ツールを増やした：期待値の計算（このサイトの記録のオッズ別の勝率つき）、AI予想の回収率シミュレーター（◎を条件別に買い続けたら）、"
                   "収支ノート（記録はブラウザだけに保存）、競馬の税金（一時所得）の目安。計算ツールの入口のページも作った。"),
    ("2026-12-04", "結果の出たレースのページに、全券種（単勝〜3連単）の払戻金の一覧を載せた。このサイトの買い目で当たった組み合わせには印を付けている。"
                   "馬券の点数計算（ボックス・流し・マルチ・フォーメーション・WIN5）と、合成オッズの計算（払戻をそろえる買い方・トリガミの確認）のページを作った。"),
    ("2026-12-04", "馬ごとのページを、重賞に出た馬・これからの重賞に登録した馬と、よく読まれているページに絞った（中身の少ないページを約1万1千整理した）。"
                   "ページが無くなった馬は、サイト内の検索に馬名を入れると、その馬が走ったレースのAI予想を見られる。"
                   "騎手ごとのページは、騎手別の一覧1ページにまとめた。"),
    ("2026-11-29", "競馬場ごとのページを、次の開催日の全レースのAI予想を見られる形にした（予想がまだのレースには、公開の目安を書いている）。"
                   "G1は、枠順が出る前の登録馬の段階から「AIの事前評価」を重賞のページに載せるようにした（確定版の予想とは別で、成績には数えない）。"
                   "WIN5の対象5レースについて、AIの◎をまとめたページを作り、対象レースの予想を前日の夜に出すようにした（WIN5としての買い目は出さず、成績にも数えない）。"
                   "「予想の方法」に書いていた評価の5軸の配点が古いままだったので、11月10日からの配点に直した。"),
    ("2026-11-26", "「買い方別の回収率」に、1番人気の馬を買うだけの場合との比較を載せた（11月11日からの、発走前の人気が分かるレース。今のところ、このサイトの買い目はこの基準に届いていない）。"
                   "払戻が購入額と同じだったレースは「的中・元返し ±0円」と書くようにした。園田・盛岡のレース名で同じ語が2回並んでいたのを直した。"
                   "レースページの目次に「×」が出ていたのと、朝のまだ発走前の時間に「最終更新から時間がたっています」と出ていたのを直した。"
                   "厳選レースが無い日は、大きな枠をやめて1行にした。見出しの書体を端末の明朝体にして、読み込み中に画面がずれないようにした。"
                   "フッターに、馬券を買いすぎてしまう不安があるときの相談先を載せた。コラムをRSSでも配信するようにした。G1の特集まとめから馬券の買い方の説明へ進めるようにした。"),
    ("2026-11-25", "引退した名馬のページを8頭ぶん作った（オジュウチョウサン、タニノギムレット、ワンダーアキュート、アドマイヤジャパン、ローズキングダム、エイシンフラッシュ、ヒルノダムール、トランセンド）。主な成績、引退後の暮らし、応援のしかたを、出典つきで載せている。"),
    ("2026-11-25", "ガイド「引退した競走馬を支援する方法」を追加した。ふるさと納税まとめの説明文のうち、牧場の場所などの書き方が不正確だったところを直した（Yogiboヴェルサイユリゾートファームは日高町にあり、グッズは平取町の返礼品）。"),
    ("2026-11-25", "「馬に関わるふるさと納税まとめ」のページを作った。引退した競走馬の支援、馬に会える券や競馬場の指定席、名馬ごとのグッズ（オジュウチョウサン、タニノギムレット、オグリキャップなど）、美浦・栗東のトレーニング・センターの町の品を種類別に載せている（43件）。リンクは広告（楽天ふるさと納税）で、ページの上にその旨を書いた。"),
    ("2026-11-25", "楽天競馬のPRに公式のバナーを足した。対象は、馬券を買う場面のページ（結果が出る前の地方のレースページの買い目の下、地方の競馬場ページ、地方の重賞ページ、地方競馬のコラムの末尾）。バナーの大きさは画面の幅で出し分ける（PCは728×90、スマホは310×60）。結果が出たあとのレースページと用語集は、これまでどおり文の1行だけ。"),
    ("2026-11-24", "最初の画面を見直した。トップは説明文を短くして今のルールの回収率を先に書き、今日の目玉レースと厳選レース（的中率・◎の3着内率・回収率つき）を上に、直近3日の的中（同じ期間の全体の的中数と回収率つき）をその下に置いた。レースページは◎〇▲と自信度を一番上に移し、ページ内の目次はスマホで横1行にした。過去の日の一覧は最初の12レースだけを見せ、残りはボタンで開く。スマホではヘッダーを低くした。重賞ページ・特集まとめ・用語集にPRの案内を1行足し、PRのリンクがどの種類のページで押されたかを記録するようにした。"),
    ("2026-11-24", "レースページの買い目の下に「相手を絡めるなら（参考）」として、◎と〇・▲のワイド・馬連の組み合わせを載せた。このサイトの買い目ではなく、成績にも数えない（◎の複勝にワイドか馬連を1点足すと、自信度Aのレースの回収率が約100%から約85%に下がったため、買い目は◎の単勝か複勝1点のままにしている）。結果が出たあとは、当たり外れと払戻を表示する。"),
    ("2026-11-23", "G1の特集まとめの冒頭に、開催日・コースと、発表の順番（出走馬 → 枠順 → AI予想 → レース）のうち今どこまで進んだか、その時点の入口（出走馬の一覧、AI予想・全頭診断・「AI vs あなた」、結果と答え合わせ）をまとめた箱を置いた。用語集のすべての用語に、実際のレースの数字を足した（中央競馬の約1万レースの払戻・人気別の成績・枠や4コーナーの位置ごとの成績、今年の重賞の結果、このサイトのAIの印の成績など。サイトの更新のたびに数え直す）。"),
    ("2026-11-23", "2027年のG1日程の一覧と、2027年の特集まとめ（中山金杯・京都金杯・フェブラリーステークス・高松宮記念・大阪杯・桜花賞・中山グランドジャンプ・皐月賞）を公開した。日付はJRAが発表した2027年の重賞の一覧による。前哨戦の結果は、レースが終わるたびに自動で入る。天皇賞（春）より先のレースは、レースの約5か月前から順に公開する。X（@zentou_log）への自動投稿は、G1の予想と結果だけにした。"),
    ("2026-11-20", "G1の特集まとめは、レースが近づくと題名と中身が自動で変わるようにした。出走予定馬の発表、出走馬の確定（木曜の夕方）、枠順の確定（金曜の朝）、AI予想の公開と進むごとにJRAの発表の表を入れ替え、枠順の表にはAIの印も付ける。レースが終わると、結果・払戻・AIの◎の着順を記事の冒頭に載せる。"),
    ("2026-11-20", "阪神ジュベナイルフィリーズ・朝日杯フューチュリティステークス・ホープフルステークス・中山大障害・東京大賞典の特集まとめを追加した（日程・条件、今年の前哨戦の結果、過去10年の傾向と勝ち馬）。G1の特集まとめには、JRAが発表した登録馬の一覧が自動で載るようにした。レースのページなどの説明文を、検索結果で中身が伝わる長さにした。"),
    ("2026-11-20", "G1の出走予定馬と重賞に登録した馬は、AIがまだ評価していなくても馬のページを作るようにした（JRAの競走馬情報から、これまでの成績・毛色・馬名の意味・セリ・生産牧場・獲得賞金・JRAの重賞の勝ちを載せる）。今ある馬のページにも同じ情報を足した。重賞ページの題名に、レースの年と日付を入れた。レースのあとの2週間は、結果とAI予想の答え合わせを先に出す。"),
    ("2026-11-20", "有馬記念ファン投票で、JRAの投票サイトの一覧に出てこない馬を紹介する記事を6本追加（POGで人気だった馬、名牝の子、名馬の弟・妹、白毛の馬、名前が面白い馬、障害の名馬）。重賞の「前走別の成績」、2026年の重賞の振り返り（G1全結果・高配当・騎手・調教師など9本）、G1の記録（2006年以降の7本）、JRAを走った3歳以上の全頭の競走馬情報から数えた「競走馬のデータ」（毛色の割合、馬名の付け方と冠名、セリ出身馬の成績の3本）を追加した。重賞の過去データ記事は、レースの5週間前に出すようにした。"),
    ("2026-11-20", "G1の出走予定馬（JRAが発表する登録馬とプレレーティング）を、重賞ページに直近の出走・今年の重賞成績つきで載せるようにした。毎日昼に確かめ、発表があれば自動で更新する。登録馬に載った馬のページには次走予定を出す。"),
    ("2026-11-20", "コラム本文に出てくる馬の名前から、その馬の成績とAI評価のページへ進めるようにした。サイトマップの更新日を、記事の中身が変わった日に直した（これまでは毎日すべての記事を更新扱いにしていた）。初めての人への案内の帯は、記事を読みに来た最初のページでは出さないようにした。"),
    ("2026-11-20", "「今週末の競馬まとめ」ページを追加。その週の重賞とAI予想の公開予定・特集・この1週間の結果を毎週自動で入れ替える。馬・重賞・特集・用語のページの下に、そのレースのAI予想と「AI vs あなた」へ進む「次に見る」を追加。"),
    ("2026-11-19", "「AI vs あなた」に月間ランキングを追加。名前を決めて各レースで◎を選ぶと、◎の単勝の回収率で順位が出る。AIの◎との対戦成績も並ぶ（参加無料）。"),
    ("2026-11-19", "重賞の判定を直した。レース名に「重賞」の文字があるだけの条件戦と準重賞が、重賞として表示・投稿されていた（11月3日・5日・19日の4レース）。また、東海菊花賞・ばんえい菊花賞・兵庫クイーンカップが、中央の菊花賞・クイーンカップの重賞ページに混ざっていたので、それぞれ別のページに分けた。"),
    ("2026-10-26", "毎日の自動予想を開始。全レースの予想・結果・回収率の公開を始めた。"),
    ("2026-10-30", "レースごとの的中・回収率を、確定のたびに更新するようにした。初心者向けコラムの準備。"),
    ("2026-11-01", "サイト名を「競馬全頭ログ」に変更。XとInstagramへの自動投稿（的中・重賞・毎晩の全成績）を開始。コラム4本を公開。買い方別の回収率、週次の重賞回顧、馬別ページを追加。"),
    ("2026-11-02", "買い目の組み方を1つに決めた（◎の単勝か複勝を人気で切り替え＋3連複フォーメーション）。デザインを刷新。挿絵を追加。お問い合わせフォームと支援（OFUSE）の導線を設置。"),
    ("2026-11-13", "特集「ジャパンカップ2026」を公開。過去10年の全着順から人気・枠・年齢・前走・騎手の傾向と、有力馬を15本の記事にまとめた。"),
    ("2026-11-13", "秋のG1の特集を追加。エリザベス女王杯・マイルCS・チャンピオンズカップ・有馬記念の過去10年の傾向と今年の出走馬、JBC2026の結果とAI予想の振り返り、5つのG1の比較など24本を公開した。"),
    ("2026-11-11", "買い目を◎の単勝か複勝の1点だけにし、3連複をやめた。自信度Aのレースを「厳選」として成績を別に表示（推移グラフ・月次レポートにも）。成績ページで「今のルール」と「全期間」を切り替えられるようにした。成績に数えない実験として「一変候補」と「AIの評価点1位（◎ではない馬）」の記録を始めた。オッズが出る前の予想に「オッズ反映前」と表示。Xで朝に厳選レース、夜に厳選の結果を投稿。"),
    ("2026-11-10", "本命（◎）と自信度を、単勝オッズとAIの評価を合わせた「補正勝率」で決めるようにした。AIの評価点1位が◎と違うときはレースページに表示。評価点の配点を見直し、騎手・厩舎の最近の成績を予想の材料に加えた。"),
    ("2026-11-10", "ページの表示を軽くした（画像を軽い形式・画面に合った大きさで配信、文字のフォントを後から読み込む）。本文中のリンクに下線を付け、スマホで押しやすくした。トップの過去の予想の一覧をスマホで読みやすくした。"),
    ("2026-11-08", "買い目をオッズを見て組むようにした。3連複は当たっても購入額を下回る組み合わせ（トリガミ）を外し、3連複を買うときは複勝を買わない。レースページの買い目の横にオッズを表示。"),
    ("2026-11-07", "574レース分の成績から予想ルールを見直した。3連複は自信度Aのレースだけに絞り、2番人気を本命にする基準を厳しくし、当日朝にオッズで前日予想を見直す回を追加。初めて訪れた人向けに、全頭くんがサイトの見方を案内するポップアップを追加。地方競馬のオッズの読み取りの不具合も直した。"),
    ("2026-11-04", "公式キャラクター「全頭くん」が登場。レースページ右下のボタンから、そのレースについて全頭くんに質問できるようにした。結果欄の振り返りも全頭くんが担当。サイト全体の言葉づかいを、初めての人にも分かる表現に見直した。"),
    ("2026-11-03", "コラムを21本追加（AI予想は当たるのか、3連複フォーメーション、単勝と複勝、期待値買い、自信度、中央と地方、2番人気の本命、予想ページの見方、ばんえい競馬、脚質別・枠順別・オッズ別・頭数別・馬体重別・間隔別の勝率、点数計算早見表、ChatGPTでの予想、地方競馬のネット投票、馬連・馬単・ワイド、トリガミ、当たらない理由）。数字はすべて実データから自動更新。"),
    ("2026-11-13", "表示を見直した。「見送り」の表示崩れ、PCのレース一覧の列のずれ、スマホで日付タブ・表・回収率のグラフが読みにくかった点を直し、表は横に動かせることが分かるようにした。発走前のレースに「結果待ち」と出ていたのを直した。コラムに目次と関連記事を付け、過去の予想は月ごとの一覧（過去の日付）にまとめた。プライバシーポリシーに広告・アフィリエイト・全頭くんへの質問の扱いを追記。"),
    ("2026-11-16", "Xの「今日の厳選レース」の投稿時間を昼（当日昼の予想が出そろった後）に変えた。朝の時間帯では厳選レースがまだ決まっておらず、11月11日からの5日間は投稿できていなかった。"),
    ("2026-11-16", "JRAの重賞（G1〜G3・障害重賞）ごとに、過去10年の結果一覧、人気・枠順・脚質の傾向、年齢・騎手・厩舎の傾向の記事を、開催の約2週間前に自動で公開するようにした。JRA公式の成績を集計して作る。"),
    ("2026-11-16", "重賞のデータ記事を、過去10年から過去20年（2006年以降）の集計に広げた。"),
    ("2026-11-16", "重賞ごとに「ジンクス・データの偏り」の記事も自動で公開するようにした。過去10年の全着順から偏りの大きい数字を拾っている。"),
]


def changelog_page() -> str:
    # 読者向けの言葉で書いた予想ルールの変更（技術的な記録は PREDICT.md の「成績からの調整履歴」）
    rules = load_json(ROOT / "data" / "rule_changes.json") or []
    r_html = "".join(f"<li><b>{esc(x.get('date'))}</b>　{esc(x.get('text'))}</li>" for x in sorted(rules, key=lambda x: x.get("date", ""), reverse=True))
    s_html = "".join(f"<li><b>{esc(d)}</b>　{esc(x)}</li>" for d, x in sorted(SITE_CHANGES, reverse=True))
    body = (f"<p class='crumb'><a href='/'>トップ</a> › 更新履歴</p><h1>更新履歴</h1>" + banner("changelog") +
            f"<p class='answer'>予想のルールとサイトの機能を変えたときの記録。予想のルールは毎週月曜に成績を見直し、変えたときはその理由もここに書いている。</p>"
            f"<section class='card'><h2>予想ルールの変更</h2><ul class='log'>{r_html or '<li>まだありません。</li>'}</ul></section>"
            f"<section class='card'><h2>サイトの変更</h2><ul class='log'>{s_html}</ul></section>")
    return page(f"更新履歴 | {SITE_NAME}", body, "/changelog/", desc="競馬全頭ログの予想ルール（買い目・自信度・見送りの基準）とサイト機能の変更履歴。いつから何を変えたかを日付つきで記録し、成績の数字がどのルールのものかを確かめられる。")


OPERATOR = f"""<h1>運営者情報</h1><!--banner:operator-->
<section class="card"><table>
<tr><th>サイト名</th><td>{SITE_NAME}（{SITE_SUB}）</td></tr>
<tr><th>URL</th><td>{BASE_URL}/</td></tr>
<tr><th>運営</th><td>全頭ログの中の人（個人で運営）</td></tr>
<tr><th>内容</th><td>AIによる競馬予想と、その成績（回収率）の記録・公開</td></tr>
<tr><th>予想の作成</th><td>AI（Anthropic社のClaude）が公開データをもとに作成。作成手順とプログラムは<a href="{REPO}">GitHub</a>で公開</td></tr>
<tr><th>SNS</th><td><a href="{X_URL}">X（@zentou_log）</a>・<a href="{IG_URL}">Instagram（@zentou_log）</a></td></tr>
<tr><th>運営の支援</th><td><a href="{OFUSE_URL}">OFUSE（ofuse.me/zentou_log）</a></td></tr>
<tr><th>お問い合わせ</th><td><a href="/contact/">お問い合わせフォーム</a>、またはメール {CONTACT_MAIL}</td></tr>
</table></section>
<section class="card"><h2>運営者について</h2><p>中央競馬の予想に、以前からAIを使ってきました。全頭に印を付けてもらううちに、AIの予想を全レース絞らずに出して、当たりも外れも回収率まで記録したらどこまで通用するのかを確かめたくなり、このサイトを始めました。</p><p>予想はAI（Claude）が作り、私は作り方の見直しと成績の記録を担当しています。良い日も悪い日も、数字はそのまま載せます。</p><p>JRAや地方競馬の主催者とは関係のない、個人のサイトです。</p></section>
<section class="card"><h2>AIと運営者の分担</h2><ul>
<li><b>AI（Claude）</b>：全レースの予想（印・評価点・自信度・見解）、結果の振り返り。コース・重賞のガイドやコラムの文章も、AIを使って作っています。</li>
<li><b>プログラム</b>：結果の取り込み、的中と回収率の計算、ページの更新。</li>
<li><b>運営者</b>：何を記録して公開するかの判断、予想のルールと作り方の見直し、お問い合わせへの返信。</li></ul></section>
<section class="card"><h2>数字の出し方</h2><p>的中率や回収率は、発走前に公開した予想と、確定した結果・払戻から計算しています。すべての買い目を1点100円ずつ買ったものとして、外れたレースも入れています。発走したあとに予想を変えることはありません。数え方は<a href="/about/">予想の方法</a>、うまくいっていない点は<a href="/limits/">AI予想の実力と限界</a>にまとめています。</p></section>
<section class="card"><h2>誤りを見つけたとき</h2><p>データや文章の誤りは、<a href="/contact/">お問い合わせフォーム</a>から知らせてください。サイトの仕組みや数え方を直したときは、<a href="/changelog/">更新履歴</a>に日付と内容を残しています。</p></section>
<section class="card"><h2>広告と予想の関係</h2><p>このサイトは広告とアフィリエイト、支援で運営費をまかなっています。広告のリンクには「PR」と書き、広告の有無で予想の印や買い目を変えることはありません。くわしくは<a href="/privacy/">プライバシーポリシー</a>へ。</p></section>
<section class="card"><h2>免責事項</h2><p>本サイトの予想・情報は正確性や完全性を保証するものではありません。本サイトの情報を利用して生じた損害について、運営者は責任を負いません。馬券の購入はご自身の判断と責任で行ってください。</p></section>"""

PRIVACY = f"""<h1>プライバシーポリシー</h1>
<p class="answer">このサイトで扱う情報と、その使い方をまとめています。会員登録はなく、氏名やメールアドレスを入力しなくても、すべてのページを見られます。</p>
<section class="card"><h2>個人情報の取り扱い</h2><p>本サイトは、閲覧者の氏名やメールアドレスなどの個人情報を収集していません。お問い合わせの際にご提供いただいた情報は、回答のためにのみ使用し、法令に基づく場合を除いて第三者に提供しません。</p></section>
<section class="card"><h2>お問い合わせフォーム</h2><p><a href="/contact/">お問い合わせフォーム</a>の内容は、メール転送サービス「FormSubmit」を通じて運営者のメールアドレスに届きます。送信された内容は回答のためにのみ使用します。</p></section>
<section class="card"><h2>アクセス解析について</h2><p>本サイトでは、Google LLCのアクセス解析ツール「Googleアナリティクス」を利用しています。Googleアナリティクスはデータ収集のためにCookieを使用し、閲覧したページや滞在時間、おおよその地域、使用端末などの情報を収集します。これらの情報は匿名で収集されており、個人を特定するものではありません。データの取り扱いについては<a href="https://policies.google.com/technologies/partner-sites?hl=ja" target="_blank" rel="noopener">Googleのサービスを使用するサイトやアプリから収集した情報のGoogleによる使用</a>をご覧ください。収集を望まない場合は、ブラウザの設定でCookieを無効にするか、<a href="https://tools.google.com/dlpage/gaoptout?hl=ja" target="_blank" rel="noopener">Googleアナリティクス オプトアウト アドオン</a>をご利用ください。</p></section>
<section class="card"><h2>広告について（Google AdSense）</h2><p>本サイトは、第三者配信の広告サービス「Google AdSense（グーグルアドセンス）」を利用しています。</p>
<ul><li>Googleなどの第三者配信事業者は、Cookieを使用して、ユーザーがこのサイトや他のサイトに過去にアクセスした際の情報に基づいて広告を配信します。</li>
<li>Googleが広告Cookieを使用することにより、ユーザーがこのサイトや他のサイトにアクセスした際の情報に基づいて、Googleやそのパートナーが適切な広告をユーザーに表示できます。</li>
<li>ユーザーは、Googleの<a href="https://adssettings.google.com/" target="_blank" rel="noopener">広告設定</a>でパーソナライズ広告を無効にできます。また、<a href="https://www.aboutads.info/" target="_blank" rel="noopener">www.aboutads.info</a>にアクセスすれば、第三者配信事業者のCookieによるパーソナライズ広告を無効にできます。</li></ul>
<p>Googleによる広告でのCookieの使い方は、<a href="https://policies.google.com/technologies/ads?hl=ja" target="_blank" rel="noopener">広告（Googleのポリシーと規約）</a>をご覧ください。</p></section>
<section class="card"><h2>広告について（i-mobile）</h2><p>本サイトは、株式会社アイモバイルの広告配信サービス「i-mobile」を利用しています（パソコンで見たときだけ、本文の下に表示）。i-mobile は、広告の配信と効果の測定のためにCookieなどを使用することがあります。取り扱いは<a href="https://www.i-mobile.co.jp/privacy.html" target="_blank" rel="noopener">株式会社アイモバイルのプライバシーポリシー</a>をご覧ください。</p></section>
<section class="card"><h2>アフィリエイトについて</h2><p>本サイトは、A8.net・TGアフィリエイト（楽天競馬など）・アクセストレード（日本旅行）のアフィリエイトプログラムに参加しています。紹介したサービスへの登録や申し込みがあった場合、運営者が報酬を受け取ることがあります。各サービスは成果を確認するためにCookieなどを使用することがあります。</p></section>
<section class="card"><h2>広告の表記</h2><p>本サイトに掲載する広告・アフィリエイトリンクには「PR」と明記します。予想の印・買い目・成績は、広告の有無や報酬によって変えていません。</p></section>
<section class="card"><h2>全頭くんへの質問（AIの回答）について</h2><p>レースページの「全頭くんに質問」に入力した質問は、回答を作るために、Cloudflare社のサーバーを通じてAnthropic社のAI（Claude）に送られます。続きの質問に答えるため、レースと会話IDに結び付けて直近3往復の質問・回答をCloudflare社のサーバーに一時保存します。会話開始から30分で利用期限が切れ、期限を迎えた履歴は自動削除します。送られた質問のAnthropic社での取り扱いは、<a href="https://www.anthropic.com/legal/privacy" target="_blank" rel="noopener">同社のプライバシーポリシー</a>に従います。使いすぎを防ぐため、IPアドレスごとの質問回数を1日単位で記録し、期限が過ぎた記録は自動で消します。質問欄には、氏名・連絡先などの個人情報を入力しないでください。</p></section>
<section class="card"><h2>「AI vs あなた」月間ランキングについて</h2><p>月間ランキングに参加すると、決めた名前と、各レースで選んだ◎の記録を、ランキングの集計と表示のためにCloudflare社のサーバーに保存します。登録の集中を防ぐため、接続元のIPアドレスから日替わりの鍵で作った識別子と登録回数を記録します。元のIPアドレスは登録制限の記録に保存しません。識別子・鍵・回数は日本時間の翌0時に期限を迎え、定期処理で削除します。名前・回収率・的中数・AIとの対戦成績はランキングのページで誰でも見られます。メールアドレスなどは集めません。参加する前にこのブラウザで選んでいた◎のうち、発走前のレースのものは、参加後にそのレースのページを開いたときにランキングに記録します。参加しない場合、選んだ◎はお使いのブラウザにだけ保存されます。</p></section>
<section class="card"><h2>ブラウザへの保存</h2><p>表示の設定（ライト・ダーク）、レース一覧の絞り込み、「AI vs あなた」で選んだ馬、その日の質問回数、サイト案内を見たかどうかは、お使いのブラウザの中（ローカルストレージ）に保存します。このうち「AI vs あなた」で選んだ馬は、月間ランキングに参加している場合だけ、上のとおりランキングのためにCloudflare社のサーバーにも記録します。それ以外は本サイトのサーバーには送りません。ブラウザの設定から消すことができます。</p></section>
<section class="card"><h2>外部のサービスに送られる情報</h2><p>ページを表示すると、次のサービスにアクセスの情報（IPアドレス、ブラウザの種類、見たページのURLなど）が送られます。</p>
<div class="scroll"><table class="facts"><tbody>
<tr><th>Googleアナリティクス（Google LLC）</th><td>アクセス解析</td></tr>
<tr><th>Google AdSense（Google LLC）</th><td>広告の配信</td></tr>
<tr><th>i-mobile（株式会社アイモバイル）</th><td>広告の配信（パソコンで見たときだけ）</td></tr>
<tr><th>A8.net・TGアフィリエイト</th><td>広告の表示と成果の確認（広告のあるページだけ）</td></tr>
<tr><th>Cloudflare・Anthropic</th><td>全頭くんへの質問の回答（質問したときだけ）</td></tr>
<tr><th>Cloudflare</th><td>「AI vs あなた」月間ランキング：ランキングと自分の成績の表示（ランキングのページやレースページを開いたとき）、名前の登録と◎の記録（参加して◎を選んだときだけ）</td></tr>
<tr><th>FormSubmit</th><td>お問い合わせの転送（送信したときだけ）</td></tr>
</tbody></table></div></section>
<section class="card"><h2>改定</h2><p>本ポリシーは必要に応じて改定することがあります。制定日：2026年10月27日／改定日：2026年12月20日（広告配信サービス「i-mobile」の利用を追記）。それまでの改定：2026年11月29日（「AI vs あなた」月間ランキングで送る情報と送るときを明記。使わなくなったGoogle Fontsを一覧から削除）、2026年11月13日（広告・アフィリエイト・全頭くんへの質問・ブラウザへの保存・外部のサービスに送られる情報について追記）</p></section>"""

CSS = """.ask .alog{margin-top:10px}.ask .qa{border-top:1px solid var(--line);padding:8px 0}.ask .qa .q{color:var(--mut);font-size:13px}.ask .qa .a{margin:4px 0 0;line-height:1.7;white-space:pre-wrap}.zkchips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}.zkchip{background:var(--acc-soft);color:inherit;border:1px solid var(--acc);border-radius:999px;padding:6px 12px;font-size:13px;cursor:pointer}.zkchip:disabled{opacity:.4;cursor:not-allowed}.ask input{flex:1;min-width:0}.ask .pick{display:flex;gap:8px}.ask .err{color:var(--hit);font-size:13px}
.kaiko{display:flex;gap:10px;align-items:flex-start;border-left:3px solid var(--acc);padding:8px 10px;background:var(--acc-soft);line-height:1.7}.kaiko p{margin:0}.kaiko b{display:block;font-size:12px;color:var(--mut)}
.zk{flex:none}
.zkh{display:flex;align-items:center;gap:10px}.zkh small{display:block;font-size:12px;font-weight:400;color:var(--mut)}
.ask .qa .q{text-align:right}.ask .bub{display:flex;gap:8px;align-items:flex-start;margin-top:6px}.ask .bub .a,.ask .bub .err{position:relative;margin:0;background:var(--acc-soft);border-radius:12px;padding:8px 12px}
.ask .bub .a:before,.ask .bub .err:before{content:'';position:absolute;left:-6px;top:14px;border:6px solid transparent;border-left:0;border-right-color:var(--acc-soft)}
.gl-list{list-style:none;padding:0}.gl-list li{padding:6px 0;border-bottom:1px solid var(--line)}.gl-list li span{display:block;color:var(--mut);font-size:13px}.facts th{text-align:left;white-space:nowrap;padding-right:12px}
.zkfoot{display:flex;gap:12px;align-items:center}.zkfoot p{margin:0}.ask .src{margin:4px 0 0 48px;font-size:12px;color:var(--mut)}.ask .src a{color:var(--mut)}
.card.zkteaser{display:flex;gap:12px;align-items:center;border:1px solid var(--line);border-radius:12px;padding:12px 14px;background:var(--panel)}.zkteaser p{margin:0;flex:1}
.zkopen,.ask .go{background:var(--acc);color:var(--on-acc);border:0;border-radius:8px;padding:8px 14px;font-weight:700;cursor:pointer}
.ask .go:disabled{opacity:.4;cursor:not-allowed}.ask input:disabled{cursor:not-allowed}
.zkfab{position:fixed;right:16px;bottom:16px;z-index:60;width:68px;height:68px;border-radius:50%;border:3px solid var(--acc);background:#fff;padding:2px;cursor:pointer;box-shadow:0 6px 18px rgba(0,0,0,.22)}
.zkfab img{width:100%;height:100%}body:has(.zkfab) .totop{right:30px;bottom:96px}body:has(.askpop.open) .totop{display:none}.zkfab[aria-expanded=true]{transform:scale(.9)}
.zktip{position:absolute;right:76px;bottom:18px;white-space:nowrap;background:var(--panel);color:var(--fg);border:1px solid var(--line);border-radius:10px;padding:4px 10px;font-size:13px;font-weight:700;box-shadow:0 2px 6px rgba(0,0,0,.12)}
.zkfab[aria-expanded=true] .zktip,.zkfab.seen .zktip{display:none}
.card.askpop{display:none;position:fixed;right:16px;bottom:96px;z-index:61;width:380px;max-width:calc(100vw - 32px);max-height:min(72vh,600px);overflow:auto;margin:0;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:12px 16px 14px;box-shadow:0 12px 32px rgba(0,0,0,.25)}
.card.askpop.open{display:block}.card.askpop .zkh{position:sticky;top:-12px;background:var(--panel);margin:-12px -16px 8px;padding:12px 16px 8px;font-size:17px;border-bottom:1px solid var(--line)}
.zkclose{margin-left:auto;align-self:flex-start;background:none;border:0;font-size:24px;line-height:1;color:var(--mut);cursor:pointer;padding:0 4px}
@media (max-width:520px){.card.askpop{left:8px;right:8px;width:auto;max-width:none;bottom:92px;max-height:68vh}}
@media (prefers-reduced-motion:no-preference){.askpop.open{animation:zkup .18s ease-out}@keyframes zkup{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}}
.aff{font-size:13px;color:var(--mut);margin:10px 0 0;padding:8px 10px;border:1px dashed var(--line);background:var(--bg)}.aff a{color:var(--acc);font-weight:700}.pr{display:inline-block;font-size:10px;border:1px solid var(--mut);border-radius:6px;padding:0 4px;margin-right:6px;vertical-align:middle;color:var(--mut)}
.affbox{margin:24px 0}.affbox.affrace{margin:12px 0 0}.affbox .pr{margin-bottom:6px}.affbn{display:block;max-width:100%}.affbn.pc{display:none}@media (min-width:800px){.affbn.pc{display:block}.affbn.sp{display:none}}.affbox p{margin:0 0 8px;font-size:14px;color:var(--fg)}.affbox img{max-width:100%;height:auto;display:block}.affbox .afftx{margin:0 0 8px}.affbox .afftx:last-child{margin:0}.affbox .afftx span{display:block;margin:4px 0}.affbox .afftx img{display:inline;width:1px;height:1px}
:root{--mincho:"Hiragino Mincho ProN","Yu Mincho","YuMincho","Noto Serif JP","Noto Serif CJK JP",serif;--on-acc:#fff;--bg:#fafbf9;--panel:#fff;--fg:#17302a;--mut:#5b6862;--line:#e0e6e1;--rule:#17302a;--acc:#11623f;--acc-soft:#e7f2ea;--hit:#b8281c;--hit-soft:#fbeae7;--tg:#8a6100;--miss:#68736d;--head-bg:#f0f5f1;--hon:#c43d1f;--hon-bg:#fff9ec;--tan:#2f66a3;--ca:#7d5200;--ca-bg:#ffe9b5;--cc:#48617a;--cc-bg:#eaeff4;--card:var(--panel);--won:var(--hit-soft)}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#141614;--panel:#1c1f1c;--fg:#ecefe9;--mut:#a4aba5;--line:#343934;--rule:#ecefe9;--acc:#6cc497;--on-acc:#0f1a14;--acc-soft:#1f2e26;--hit:#ff7b8c;--hit-soft:#3a2126;--tg:#d9a93a;--miss:#8b918c;--head-bg:#232823;--hon:#ff8f70;--hon-bg:#2b2618;--tan:#7fb0e8;--ca:#f2c65a;--ca-bg:#3d3114;--cc:#a9bdd1;--cc-bg:#28313a}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.75 "BIZ UDPGothic","Hiragino Sans","Noto Sans JP",system-ui,sans-serif;font-variant-numeric:tabular-nums}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}main p a:not([class]),.col li a:not([class]),.card ul:not([class]) li>a:not([class]),.foot p:not(.sitemap-links):not(.sns) a{text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}.foot .sitemap-links a,.foot .sns a{display:inline-block;padding:6px 2px;min-height:24px}:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.wrap{max-width:960px;margin:0 auto;padding:0 16px}
h1,h2,h3,.kpis b,.marks b,.sum{font-weight:700;letter-spacing:.01em}
h1{font-size:28px;line-height:1.35;margin:22px 0 6px}h2{font-size:19px;line-height:1.4;margin:22px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--line)}h3{font-size:16px;margin:18px 0 6px}
p{margin:8px 0}
/* ヘッダー：帳面の表紙 */
.top{background:var(--panel);border-bottom:1px solid var(--line)}.top .wrap{padding:0 16px}
.bar{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;padding:12px 0 8px}.bar .logo{flex:1 1 240px}.roi-badge{margin-left:auto}
.logo{display:flex;align-items:center;gap:12px;color:var(--fg);line-height:1.25}.logo:hover{text-decoration:none}.logo img{display:block}
.logo span{display:flex;flex-direction:column}.logo b{font-family:inherit;font-weight:800;font-size:22px;letter-spacing:.04em}.logo small{font-size:12px;color:var(--mut);margin-top:2px}
.roi-badge{font-size:13px;color:var(--mut);white-space:nowrap;border-left:1px solid var(--line);padding-left:12px}.roi-badge b{color:var(--fg);font-size:18px;font-family:inherit;margin-left:2px}.roi-badge:hover{text-decoration:none}
nav{display:flex;gap:0 2px;font-size:14px;overflow-x:auto;scrollbar-width:none;margin:0 -16px;padding:0 12px}nav::-webkit-scrollbar{display:none}
nav a{white-space:nowrap;color:var(--fg);padding:8px 10px 9px;border-bottom:3px solid transparent;margin-bottom:-3px}nav a:hover{text-decoration:none;color:var(--acc)}nav a.on{border-bottom-color:var(--acc);color:var(--acc);font-weight:700}
/* 本文 */
main{padding-bottom:24px}
.meta,.crumb{color:var(--mut);font-size:13px;margin:0 0 10px}.crumb{margin-top:14px}
.answer{font-size:17px;line-height:1.8;margin:10px 0 18px;padding:0}
.card{background:none;border:0;padding:0;margin:30px 0}.card>h2:first-child{margin-top:0}.today>h2{font-size:24px;border:0;padding:0;margin:18px 0 0}
.big{font-size:17px;font-weight:700}.sum{font-size:18px;line-height:1.8;font-weight:700;margin:6px 0 14px}.miss{color:var(--miss)}.hit{color:var(--hit);font-weight:700}.tg{color:var(--tg);font-weight:700}
/* 印 */
.marks{display:flex;flex-wrap:wrap;gap:6px 28px;margin:4px 0 6px}.marks .m{display:flex;align-items:baseline;gap:8px;padding:2px 0}
.marks b{font-size:28px;color:var(--acc);line-height:1}.marks span{font-weight:700;font-size:18px}.marks .m:first-child span{font-size:20px}.subs{color:var(--mut);margin:0 0 8px}
.conf{display:inline-block;min-width:26px;text-align:center;border-radius:6px;font-size:12px;font-weight:700;padding:0 6px;border:1px solid var(--line);line-height:20px;vertical-align:middle}
.gensen{display:inline-block;font-size:11px;font-weight:700;color:var(--acc);border:1px solid var(--acc);border-radius:6px;padding:0 4px;margin-left:6px;line-height:16px;vertical-align:1px;font-family:inherit}
.card h2 small{font-size:13px;color:var(--mut);margin-left:8px;font-weight:400;font-family:"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic UI","Yu Gothic","Noto Sans JP","Noto Sans CJK JP",Meiryo,system-ui,sans-serif}.ippen ul{margin:4px 0;padding-left:1.2em}.ippen-list li{margin:4px 0}
.gensen-box{border-left:3px solid var(--acc)}.odds.pre{color:var(--mut);border:1px dashed var(--line);padding:0 4px;margin-left:4px;border-radius:6px}
.cA{background:var(--acc);color:var(--on-acc);border-color:var(--acc)}.cB{color:var(--acc);border-color:var(--acc)}.cC{color:var(--mut)}.c見送り{color:var(--mut);border-style:dashed}
.bets{display:flex;flex-wrap:wrap;gap:6px 8px;list-style:none;padding:0;margin:6px 0}.bets li{border:1px solid var(--line);background:var(--panel);border-radius:6px;padding:2px 9px;font-size:14px}.bets li.won{background:var(--hit-soft);border-color:var(--hit);color:var(--hit);font-weight:700}
/* 一覧：出馬表のような罫線の行 */
.races{list-style:none;padding:0;margin:0;background:var(--panel);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.races li+li{border-top:1px solid var(--line)}
.races a{display:flex;flex-wrap:wrap;gap:2px 12px;align-items:center;padding:9px 10px;color:var(--fg);border-left:4px solid transparent}.races a:hover{text-decoration:none;background:var(--acc-soft)}
.races li.next a{border-left-color:var(--acc);background:var(--acc-soft)}.races li.next .rt::after{content:" 次"; color:var(--acc);font-weight:700}
.races li.gone a{color:var(--mut)}.races li.gone .rno,.races li.gone .hon{color:var(--fg)}
.rno{font-weight:700;min-width:78px}.rt{color:var(--mut);font-size:13px;min-width:44px}.hon{flex:1;min-width:150px}
.res{font-size:13px}.res.wait,.res.void{color:var(--mut)}.live .kpis{margin:8px 0}.live td small{margin-left:6px;color:var(--mut)}
.races.fold li.gone:not(.keep){display:none}.races.fold li.gone.keep{opacity:.9}
.picks .races a{flex-wrap:wrap;row-gap:2px;padding:10px}.picks .rno{flex-basis:100%;font-size:16px;min-width:0}.picks .meta{margin:0;flex-basis:100%}.picks .res{margin-left:auto}
.jump{display:flex;gap:12px;align-items:center;font-size:13px;margin:10px 0 6px}
.jump button,.filters button,.share a,.share button,.vs .go{border:1px solid var(--line);background:var(--panel);color:var(--fg);border-radius:6px;padding:3px 12px;font:inherit;font-size:13px;cursor:pointer}
.card.vbridge,.card.donebox{border-left:5px solid var(--acc)}.vbridge p,.donebox p{margin:.3em 0}.vbridge p a,.donebox p.go a{display:inline-block;margin-right:1.2em;padding:4px 0}.filters{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 6px}.ptabs button{font-size:14px;padding:5px 14px}.period .ph{font-size:16px;margin:14px 0 0;color:var(--mut)}.filters button.on{background:var(--acc);color:var(--on-acc);border-color:var(--acc)}
.xfollow{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;margin:16px 0;padding:10px 14px;background:var(--panel);border:1px solid var(--line);border-radius:12px;font-size:14px}.xfollow span{flex:1 1 220px}.xfollow a{background:var(--fg);color:var(--bg);text-decoration:none;font-weight:700;padding:9px 18px;border-radius:6px;white-space:nowrap}
.share{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}.vs select{font:inherit;padding:4px;border-radius:6px;border:1px solid var(--line);background:var(--panel);color:var(--fg)}.vs .r{font-weight:700;margin-top:8px}
/* 数字の帯 */
.kpis{display:flex;flex-wrap:wrap;margin:14px 0;background:var(--panel);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.kpis div{flex:1 1 140px;padding:10px 14px 8px;border-right:1px solid var(--line)}.kpis div:last-child{border-right:0}
.kpis b{display:block;font-size:26px;line-height:1.2}.kpis span{color:var(--mut);font-size:12px;display:block;margin-top:2px}
/* 表 */
table{border-collapse:collapse;width:100%;font-size:14px;background:var(--panel)}th{border-bottom:1px solid var(--line);font-weight:700;font-size:13px}th,td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;vertical-align:top}
.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}.scroll table{white-space:nowrap}.scroll td:first-child{white-space:normal;min-width:9em}
.horses th,.horses td:not(.cmt){white-space:nowrap}.horses .cmt{min-width:260px}.mark{font-weight:700;color:var(--acc)}tr.mk td{background:var(--acc-soft)}
.chart{width:100%;height:auto}.chart .ln{fill:none;stroke:var(--acc);stroke-width:2.5}.chart .base{stroke:var(--mut);stroke-dasharray:4 4}.chart .pt{fill:var(--acc)}.chart .lbl{fill:var(--mut);font-size:12px}.chart .end{text-anchor:end;fill:var(--fg)}.chart .mid{text-anchor:middle}
.days{list-style:none;padding:0;margin:0;background:var(--panel);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.days li+li{border-top:1px solid var(--line)}
.days a{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 12px;padding:9px 10px;color:var(--fg)}.days a:hover{text-decoration:none;background:var(--acc-soft)}.days a span:last-child{color:var(--mut);white-space:nowrap}
.pn{display:flex;justify-content:space-between;gap:12px;margin:24px 0;font-size:14px}.pn a{flex:1 1 0;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.pn a:last-child:not(:first-child){text-align:right}ol.top3{list-style:none;margin:6px 0 4px;padding:0}ol.top3 li{padding:4px 0;border-bottom:1px solid var(--line);font-size:16px}ol.top3 li:last-child{border-bottom:0}ol.top3 b{display:inline-block;min-width:2.6em}ol.top3 .tm{margin-left:8px;color:var(--acc);font-weight:700}.scroll.payw{max-width:520px}.scroll a.nw{white-space:nowrap}
.foot{color:var(--mut);font-size:12px;padding:20px 16px 44px;border-top:1px solid var(--line);max-width:960px}.foot .sns a,.foot .sitemap-links a{color:var(--fg)}
.sp{display:grid;grid-template-columns:270px 1fr;gap:16px}.sp img{width:100%;height:auto}.sp pre{white-space:pre-wrap;font:inherit;font-size:13px;background:var(--panel);padding:8px;border:1px solid var(--line)}
@media (max-width:720px){.sp{grid-template-columns:1fr}}
/* 全頭評価：馬柱 */
.hl .hr[hidden]{display:none}.hl{list-style:none;padding:0;margin:0;background:var(--panel);border-top:1px solid var(--line)}.hr{display:grid;grid-template-columns:48px 28px minmax(150px,1.4fr) 70px 64px 76px 48px 2.2fr;gap:4px 10px;align-items:start;padding:8px 6px;border-bottom:1px solid var(--line);font-size:14px}
.hr small{display:block;color:var(--mut);font-size:12px;font-weight:400}.hr.hd{font-size:12px;color:var(--mut);font-weight:700;border-bottom:1px solid var(--line)}
.hr.mk{background:var(--acc-soft)}.hr.top .c-fn{color:var(--hit);font-weight:700}.c-cm{color:var(--fg);font-size:13px;line-height:1.6}.c-mk{font-size:18px;color:var(--acc);font-weight:700;line-height:1}
.fr{display:inline-block;min-width:28px;text-align:center;border-radius:6px;border:1px solid var(--line);padding:1px 4px;font-weight:700}
.f1{background:#fff;color:#111}.f2{background:#222;color:#fff}.f3{background:#d33;color:#fff}.f4{background:#2a5bd7;color:#fff}.f5{background:#f2c200;color:#111}.f6{background:#197a3f;color:#fff}.f7{background:#f08a24;color:#111}.f8{background:#f4a6c6;color:#111}
.tag{display:inline-block;margin-left:4px;font-size:11px;border-radius:6px;padding:0 4px}.tag.good{background:var(--acc);color:var(--on-acc)}.tag.bad{background:var(--line);color:var(--fg)}
.bias .conf{margin-left:8px;vertical-align:middle}
@media (max-width:720px){h1{font-size:24px}.roi-badge{border:0;padding:0;font-size:12px;flex-basis:100%;margin:0}.roi-badge b{font-size:16px}.logo b{font-size:20px}.logo small{font-size:11px}.hr.hd{display:none}.hr{grid-template-columns:40px 22px 1fr 1fr 1fr;grid-template-areas:"no mk nm nm fn" "no mk od sc vl" "cm cm cm cm cm";padding:10px 4px;gap:4px 8px}
.c-no{grid-area:no}.c-mk{grid-area:mk}.c-nm{grid-area:nm}.c-fn{grid-area:fn;text-align:right}.c-od{grid-area:od}.c-sc{grid-area:sc}.c-vl{grid-area:vl;text-align:right}.c-cm{grid-area:cm}
.c-od::before{content:"単勝";display:block;color:var(--mut);font-size:11px}.c-sc::before{content:"評価点";display:block;color:var(--mut);font-size:11px}.c-vl::before{content:"妙味";display:block;color:var(--mut);font-size:11px}
.kpis div{flex-basis:46%}.kpis div:nth-child(2n){border-right:0}.kpis div{border-bottom:1px solid var(--line)}}
/* コラム */
.col{line-height:1.9;max-width:720px}.col .hero{width:100%;height:auto;margin:8px 0}.col h2{margin:32px 0 10px}.col table{margin:8px 0}
.note{border:1px dashed var(--line);padding:8px 12px;font-size:14px;color:var(--mut)}
.draft{background:#fff4d6;color:#6b4e00;padding:6px 10px;font-size:13px;margin-top:12px}
.cols{list-style:none;padding:0;margin:0;background:var(--panel);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.cols li+li{border-top:1px solid var(--line)}.cols a{display:flex;flex-direction:column;gap:2px;padding:10px 12px;color:var(--fg)}.cols a:hover{text-decoration:none;background:var(--acc-soft)}.cols span{color:var(--mut);font-size:13px}
.cols li.wth a{flex-direction:row;align-items:center;gap:12px}
.cols .th{width:96px;height:64px;object-fit:cover;flex:none;border:1px solid var(--line);background:var(--line)}
.cols .tx{display:flex;flex-direction:column;gap:2px;color:var(--fg);font-size:inherit;min-width:0}
.cols .tx span{color:var(--mut);font-size:13px}
.zkart{display:flex;gap:14px;align-items:center;margin:8px 0 14px}
.zkart img{width:96px;height:96px;flex:none}
.zkart p{margin:0}
@media (prefers-reduced-motion:no-preference){nav a,.races a,.days a{transition:background-color .15s}}
/* 日付タブ・競馬場タブ */
.dtabs{display:flex;gap:0;margin:14px 0 10px;border-bottom:1px solid var(--line);overflow-x:auto;scrollbar-width:none}.dtabs::-webkit-scrollbar{display:none}
.dtabs a{white-space:nowrap;padding:7px 14px;color:var(--fg);border:1px solid var(--line);border-bottom:0;background:var(--panel);margin-right:-1px;font-size:14px;line-height:1.3;display:flex;flex-direction:column;align-items:center}.dtabs a small{font-size:10px;color:var(--mut)}
.dtabs a.on{background:var(--acc);color:var(--on-acc);border-color:var(--acc)}.dtabs a.on small{color:var(--bg)}.dtabs a.more{margin-left:auto;border:0;background:none;color:var(--acc);font-size:13px;justify-content:center}.dtabs a:hover{text-decoration:none}
.filters.vtabs{gap:0;margin:16px 0 0;border-bottom:1px solid var(--line)}.filters.vtabs button{border:0;border-bottom:3px solid transparent;margin-bottom:-1px;background:none;padding:6px 12px;font-size:14px}.filters.vtabs button.on{background:none;color:var(--acc);border-bottom-color:var(--acc);font-weight:700}
.filters[data-kind=conf]{margin:8px 0 4px}.filters[data-kind=conf] button{font-size:12px;padding:2px 10px}
/* 目玉レース */
.hero{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:0 20px;align-items:center;background:var(--panel);border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin:0 0 14px;padding:14px}
.hero img{width:100%;height:auto;display:block;border:1px solid var(--line)}.hero h2{border:0;padding:0;margin:2px 0 4px;font-size:22px}.hero h2 a{color:var(--fg)}.hero .meta{margin:0 0 8px}
.aitop{font-size:14px;background:var(--acc-soft);padding:8px 10px;margin:8px 0;line-height:1.7}.hlabel{margin:0;font-size:13px;color:var(--mut)}.hmarks{display:flex;flex-wrap:wrap;gap:4px 18px;margin:4px 0;font-weight:700}.hmarks b{color:var(--acc);font-size:20px;margin-right:4px;font-family:inherit}
.hres{margin:6px 0 0;font-weight:700;font-size:15px}.hres.miss{color:var(--miss)}
@media (max-width:720px){.hero{grid-template-columns:1fr;gap:10px;padding:12px}.hero h2{font-size:20px}}
/* レース行 */
.rlist a{display:grid;grid-template-columns:52px minmax(0,1.4fr) minmax(0,1fr) 30px auto;gap:2px 10px;align-items:center;padding:8px 10px 8px 8px}
.rb{display:inline-block;background:var(--acc);color:var(--on-acc);font-weight:700;font-size:13px;text-align:center;padding:3px 0;border-radius:6px;line-height:1.2;font-family:inherit}
.rinfo{display:flex;flex-direction:column;min-width:0}.rname{font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.rsub{color:var(--mut);font-size:12px;white-space:nowrap}
.rlist .hon{min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.rlist .res{text-align:right;white-space:nowrap}
.rlist li.gone .rb{background:var(--mut)}.rlist li.next .rb{background:var(--acc)}.rlist li.next .rsub::after{content:"　次に発走";color:var(--acc);font-weight:700}
.gr{display:inline-block;margin-left:6px;font-size:11px;font-weight:700;padding:0 6px;border-radius:6px;color:#fff;line-height:18px;vertical-align:middle;font-family:"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic UI","Yu Gothic","Noto Sans JP","Noto Sans CJK JP",Meiryo,system-ui,sans-serif}
.g1{background:#1b4fd8}.g2{background:#d0342c}.g3{background:#2b8a3e}.gj{background:#6b3fa0}.gl{background:#555}
@media (max-width:720px){.rlist a{grid-template-columns:44px minmax(0,1fr) 28px;grid-template-areas:"rb info conf" "rb hon hon" "rb res res"}.rlist .rb{grid-area:rb;align-self:start}.rlist .rinfo{grid-area:info}.rlist .conf{grid-area:conf}.rlist .hon{grid-area:hon;white-space:normal}.rlist .res{grid-area:res;text-align:left}}
h1 small{display:block;font-size:14px;color:var(--mut);font-family:"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic UI","Yu Gothic","Noto Sans JP","Noto Sans CJK JP",Meiryo,system-ui,sans-serif;font-weight:400;margin-top:2px}

.banner{margin:6px 0 14px}.banner img{width:100%;height:auto;aspect-ratio:16/5;object-fit:cover;object-position:right center;display:block;border:1px solid var(--line)}@media (max-width:720px){.banner img{aspect-ratio:16/8}.banner.slim img{aspect-ratio:16/4}}.live .banner{margin:4px 0 10px}.venue-pic{float:right;width:min(42%,360px);margin:0 0 10px 16px}.venue-pic img{width:100%;height:auto;display:block;border:1px solid var(--line)}@media (max-width:720px){.venue-pic{float:none;width:100%;margin:0 0 10px}}

.support{margin-top:10px}.btn{display:inline-block;background:var(--acc);color:var(--on-acc);padding:7px 16px;border-radius:6px;font-weight:700}.btn:hover{text-decoration:none;opacity:.9}

.contact{max-width:560px;display:grid;gap:12px}.contact label{display:grid;gap:4px;font-size:14px;font-weight:700}.contact input,.contact select,.contact textarea{font:inherit;font-weight:400;padding:8px 10px;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--fg);width:100%}.contact textarea{resize:vertical}.contact .btn{border:0;font:inherit;font-weight:700;cursor:pointer;justify-self:start}

.notice{background:var(--acc-soft);border-left:4px solid var(--acc);padding:8px 12px;margin:12px 0;font-size:14px}.notice.stale{background:#fff4d6;border-left-color:#c98a00;color:#5a3d00}.notice.fresh .btn{border:0;font:inherit;font-weight:700;cursor:pointer;margin-left:10px}.odds{display:block;color:var(--mut);font-size:12px;font-weight:400}.rlist .hon{white-space:normal}

.term{color:inherit;border-bottom:1px dotted var(--acc);text-decoration:none}.term:hover{color:var(--acc);text-decoration:none}.plain{background:var(--panel);border:1px solid var(--line);padding:8px 12px;margin:0 0 10px;font-size:15px}.gloss dt{font-weight:700;margin-top:14px;font-family:inherit;font-size:17px}.gloss dd{margin:2px 0 0;padding-left:0}.log{padding-left:1.2em}.log li{margin:6px 0}

.srch{position:relative;margin:0 0 6px}.srch input{width:100%;max-width:360px;font:inherit;font-size:14px;padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:var(--panel);color:var(--fg)}.sres{position:absolute;z-index:20;left:0;top:100%;width:100%;max-width:360px;background:var(--panel);border:1px solid var(--line);box-shadow:0 6px 18px rgba(0,0,0,.08)}.sres a{display:flex;flex-direction:column;padding:6px 10px;color:var(--fg);border-bottom:1px solid var(--line)}.sres a:hover{background:var(--acc-soft);text-decoration:none}.sres small{color:var(--mut);font-size:12px}.sres p{padding:6px 10px}#sr a{display:flex;justify-content:space-between;gap:12px;padding:8px 10px;border-bottom:1px solid var(--line);color:var(--fg)}#sr{background:var(--panel);border-top:1px solid var(--line)}

:root[data-theme=dark]{--bg:#141614;--panel:#1c1f1c;--fg:#ecefe9;--mut:#a4aba5;--line:#343934;--rule:#ecefe9;--acc:#6cc497;--on-acc:#0f1a14;--acc-soft:#1f2e26;--hit:#ff7b8c;--hit-soft:#3a2126;--tg:#d9a93a;--miss:#8b918c;--head-bg:#232823;--hon:#ff8f70;--hon-bg:#2b2618;--tan:#7fb0e8;--ca:#f2c65a;--ca-bg:#3d3114;--cc:#a9bdd1;--cc-bg:#28313a}
:root[data-theme=light]{--bg:#fafbf9;--panel:#fff;--fg:#17302a;--mut:#5b6862;--line:#e0e6e1;--rule:#17302a;--acc:#11623f;--acc-soft:#e7f2ea;--hit:#b8281c;--hit-soft:#fbeae7;--tg:#8a6100;--miss:#68736d;--head-bg:#f0f5f1;--hon:#c43d1f;--hon-bg:#fff9ec;--tan:#2f66a3;--ca:#7d5200;--ca-bg:#ffe9b5;--cc:#48617a;--cc-bg:#eaeff4}
.skip{position:absolute;left:-999px;top:8px;background:var(--acc);color:var(--on-acc);padding:6px 12px;z-index:50}.skip:focus{left:8px}
.totop{position:fixed;right:14px;bottom:18px;width:40px;height:40px;border-radius:50%;background:var(--acc);color:var(--on-acc);display:flex;align-items:center;justify-content:center;font-size:18px;box-shadow:0 2px 8px rgba(0,0,0,.2);z-index:30}.totop:hover{text-decoration:none}
.prefs .theme{border:1px solid var(--line);background:var(--panel);color:var(--fg);border-radius:6px;padding:2px 10px;font:inherit;font-size:12px;cursor:pointer}
th.sortable{cursor:pointer;user-select:none}th.sortable:hover{color:var(--acc)}th[data-dir=asc]::after{content:" ▲";font-size:10px}th[data-dir=desc]::after{content:" ▼";font-size:10px}
.cd{color:var(--acc);font-weight:700}
.bets .bo{margin-left:.5em;font-size:12px;color:var(--mut);font-weight:400}.betnote{font-size:13px;color:var(--mut);margin:6px 0 0;line-height:1.6}.mtop{margin:10px 0 4px;padding:10px 14px;background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--acc)}.mtop .marks{margin:0 0 2px}.mtop .subs{margin:0 0 4px}.mtop .mconf{margin:0;font-size:14px}.mtop a.gensen{margin-left:8px;font-size:12px;border:1px solid var(--acc);color:var(--acc);padding:1px 8px;border-radius:6px;font-weight:700}
.gkpi{display:flex;flex-wrap:wrap;gap:4px 22px;margin:6px 0 8px}.gkpi div{display:flex;flex-direction:column}.gkpi b{font-family:inherit;font-size:24px;line-height:1.2;color:var(--acc)}.gkpi span{font-size:12px;color:var(--mut)}
.live0{margin:10px 0}.hits h2 small{font-size:12px;color:var(--mut);font-weight:400;margin-left:8px}details.fold summary{cursor:pointer;color:var(--acc);font-size:14px}
@media (max-width:720px){.logo small{display:none}.bar{padding:8px 0 6px;flex-wrap:nowrap}.bar .logo{flex:1 1 auto}.logo img{width:36px;height:36px}.roi-badge{flex-basis:auto!important;margin-left:auto!important;text-align:right;white-space:nowrap}.roi-badge .rn{display:none}ul.rtoc{flex-wrap:nowrap;overflow-x:auto;-webkit-overflow-scrolling:touch;padding-bottom:4px}ul.rtoc li{flex:0 0 auto}.gkpi{gap:4px 16px}.gkpi b{font-size:20px}.mtop .marks{gap:2px 18px}.mtop .marks b{font-size:22px}.mtop .marks span{font-size:16px}.mtop .marks .m:first-child span{font-size:18px}}
.fhorse{display:inline-block;font-size:12px;margin:2px 0;color:var(--acc)}.ftoc{display:flex;flex-wrap:wrap;gap:6px 8px;margin:12px 0 6px}.ftoc a{border:1px solid var(--line);padding:4px 10px;font-size:13px;text-decoration:none;background:var(--panel)}.furu{list-style:none;margin:0;padding:0}.furu li{display:flex;gap:12px;padding:12px 0;border-top:1px solid var(--line)}.furu li:first-child{border-top:0}.furu .fimg{flex:0 0 96px}.furu img{display:block;width:96px;height:96px;object-fit:cover;background:var(--panel)}.furu b{display:block;line-height:1.5}.furu .meta{display:block;margin:2px 0}.furu p{margin:4px 0 8px;font-size:14px}.fbtn{display:inline-block;border:1px solid var(--acc);color:var(--acc);padding:4px 12px;font-size:13px;font-weight:700;text-decoration:none;border-radius:6px}.fbtn:hover{background:var(--acc);color:var(--on-acc)}
.refc{margin-top:14px;padding-top:10px;border-top:1px dashed var(--line)}.refc h3{margin:0 0 4px;font-size:14px}.bets.ref li{border-style:dashed;background:transparent}
.zkw-bg{position:fixed;inset:0;z-index:80;background:rgba(10,20,14,.45);display:flex;align-items:center;justify-content:center;padding:16px}
.zkw{position:relative;width:420px;max-width:100%;background:var(--panel);color:var(--fg);border-radius:18px;padding:20px 20px 16px;box-shadow:0 16px 40px rgba(0,0,0,.3);border-top:6px solid var(--acc)}
.zkw .zkw-in{display:flex;gap:14px;align-items:flex-start}.zkw img{flex:none;width:96px;height:96px}
.zkw h2{margin:2px 0 6px;font-size:18px;line-height:1.4}.zkw p{margin:0 0 6px;line-height:1.75;font-size:15px}.zkw ul{margin:4px 0 6px;padding-left:1.2em;line-height:1.7;font-size:14px}
.zkw .mk{display:inline-block;min-width:1.4em;font-weight:700;color:var(--acc)}
.zkw-nav{display:flex;align-items:center;gap:8px;margin-top:12px}.zkw-dots{display:flex;gap:6px;flex:1}.zkw-dots i{width:8px;height:8px;border-radius:50%;background:var(--line)}.zkw-dots i.on{background:var(--acc)}
.zkw button{font:inherit;cursor:pointer;border-radius:8px;padding:8px 14px;font-weight:700}.zkw .pri{background:var(--acc);color:var(--on-acc);border:0}.zkw .sec{background:transparent;color:var(--mut);border:1px solid var(--line)}
.zkw .x{position:absolute;right:8px;top:8px;border:0;background:transparent;color:var(--mut);font-size:20px;line-height:1;padding:6px 8px}
.zkw .links{display:flex;flex-wrap:wrap;gap:8px;margin-top:6px}.zkw .links a{font-size:14px}
.zkw-start{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}.zkw-start .pri{flex:1}
@media (max-width:560px){.zkw-bg{align-items:flex-end;padding:0}.zkw{border-radius:18px 18px 0 0;width:100%;padding-bottom:calc(16px + env(safe-area-inset-bottom))}.zkw img{width:72px;height:72px}}
@media (prefers-reduced-motion:no-preference){.zkw{animation:zkwin .28s ease-out}@keyframes zkwin{from{transform:translateY(16px);opacity:0}to{transform:none;opacity:1}}}
.prefs .zkguide{border:1px solid var(--line);background:var(--panel);color:var(--fg);border-radius:6px;padding:2px 10px;font:inherit;font-size:12px;cursor:pointer;margin-left:6px}
/* 表示の見直し（2026-11-13）：崩れの修正とスマホでの読みやすさ */
.totop[hidden]{display:none}
.conf{white-space:nowrap}
@media (min-width:721px){.rlist a{grid-template-columns:52px minmax(0,1.3fr) minmax(0,1fr) 52px 176px}.rlist .conf{justify-self:center}.rlist .res{white-space:normal}
.hr{grid-template-columns:48px 28px minmax(150px,1.4fr) 70px 86px 76px 48px 2.2fr}}
@media (max-width:720px){.rlist a{grid-template-columns:44px minmax(0,1fr) auto}.rlist .conf{justify-self:end}}
.odds.pre{display:block;border:0;padding:0;margin:1px 0 0;font-size:11px}
@media (max-width:520px){.dtabs a{padding:6px 9px;font-size:13px}.dtabs a.more{padding:6px 2px 6px 8px;font-size:12px}.dtabs a.old{display:none}}
header nav a.feat{font-weight:700;color:var(--acc)}
header nav.ovf{-webkit-mask-image:linear-gradient(to right,transparent,#000 28px,#000 calc(100% - 36px),transparent);mask-image:linear-gradient(to right,transparent,#000 28px,#000 calc(100% - 36px),transparent)}
header nav.ovf.beg{-webkit-mask-image:linear-gradient(to right,#000 calc(100% - 36px),transparent);mask-image:linear-gradient(to right,#000 calc(100% - 36px),transparent)}
header nav.ovf.end{-webkit-mask-image:linear-gradient(to right,transparent,#000 28px);mask-image:linear-gradient(to right,transparent,#000 28px)}
.chart.narrow{display:none}
@media (max-width:600px){.chart.wide{display:none}.chart.narrow{display:block}}
.scroll{background:linear-gradient(to right,var(--panel) 30%,transparent) left center/24px 100% no-repeat local,linear-gradient(to left,var(--panel) 30%,transparent) right center/24px 100% no-repeat local,radial-gradient(farthest-side at 0 50%,rgba(127,127,127,.4),transparent) left center/10px 100% no-repeat scroll,radial-gradient(farthest-side at 100% 50%,rgba(127,127,127,.4),transparent) right center/10px 100% no-repeat scroll;background-color:var(--panel)}
@media (min-width:721px){.scroll table{white-space:normal}.scroll td:first-child{min-width:4.5em}}
.scroll>table{background:transparent}
.scroll table.facts{white-space:normal}.facts td{min-width:8em}.scroll td.nw{white-space:nowrap;min-width:0}
@media (max-width:720px){.scroll th:first-child,.scroll td:first-child{position:sticky;left:0;z-index:1;background:var(--panel);box-shadow:inset -1px 0 0 var(--line)}
.scroll tr.mk td:first-child{background:var(--acc-soft)}.scroll td:first-child{min-width:8.5em;max-width:11em}
.scroll .facts th:first-child{position:static;box-shadow:none;white-space:normal;width:7.5em}
.kpis b{font-size:clamp(19px,5.6vw,26px)}}
.scroll table.yr th:first-child,.scroll table.yr td:first-child{min-width:0;max-width:none;white-space:nowrap}
@media (max-width:720px){.scroll table.fit{white-space:normal;font-size:13px}.scroll table.fit th,.scroll table.fit td{padding:6px 5px}
.scroll table.fit th:first-child,.scroll table.fit td:first-child{position:static;box-shadow:none}
.scroll table.dt td:first-child{min-width:4.4em}.scroll table.st th,.scroll table.st td{white-space:nowrap}.scroll table.st th:first-child,.scroll table.st td:first-child{min-width:0;max-width:7.5em;white-space:normal}}
@media (max-width:720px){.scroll.wr table{white-space:normal;font-size:13px}.scroll.wr th,.scroll.wr td{padding:6px 5px}
.scroll.wr th:first-child,.scroll.wr td:first-child{position:static;box-shadow:none;min-width:0;max-width:none}.scroll.wr td:first-child:not(.nw){min-width:4em}.scroll.wr th{min-width:2.6em}.scroll.wr td.hm{min-width:5.2em}.scroll.wr td.hj{min-width:3.8em}.scroll.wr .ailink{white-space:normal;display:inline}
.scroll.tk table{font-size:12px}.scroll.tk th,.scroll.tk td{padding:6px 3px}.scroll.tk td:not(:first-child){white-space:nowrap}}
.scroll table.dt{white-space:normal}.scroll table.dt td:first-child{min-width:4.4em;max-width:none}.scroll .dt .ailink{white-space:normal;display:inline}
.kpis b{overflow-wrap:anywhere}
/* 年の一覧（yk）：1行を「日付・レース｜勝ち馬・騎手・単勝｜2着｜3着・3連単」の4つに組む */
.scroll table.yk,.yk thead,.yk tbody{display:block}.scroll table.yk{white-space:normal;font-size:14px}
.yk tr{display:grid;grid-template-columns:1.2fr 1fr 1fr 1fr;grid-template-rows:auto auto auto 1fr;column-gap:10px;padding:8px 6px;border-bottom:1px solid var(--line)}
.scroll .yk th,.scroll .yk td{display:block;position:static;box-shadow:none;background:none;border:0;padding:0;min-width:0;max-width:none;white-space:normal;overflow-wrap:anywhere}
.yk thead th:nth-child(1),.yk thead th:nth-child(n+6){display:none!important}
.yk thead th:nth-child(2){grid-column:1}
.yk td:nth-child(1){grid-area:1/1}.yk td:nth-child(2){grid-area:2/1/5/2}.yk td:nth-child(3){grid-area:1/2/3/3}
.yk td:nth-child(4){grid-area:1/3/3/4}.yk td:nth-child(5){grid-area:1/4/3/5}.yk td:nth-child(6){grid-area:3/2}
.yk td:nth-child(7){grid-area:4/2}.yk td:nth-child(8){grid-area:3/4/5/5}
.yk td:nth-child(1),.yk td:nth-child(n+6){font-size:12px;color:var(--mut)}
.yk td:nth-child(7)::before{content:"単勝 "}.yk td:nth-child(8)::before{content:"3連単 "}
.scroll .yk .ailink{display:inline;white-space:normal}
.scroll .zs td:first-child,.scroll .zs th:first-child{min-width:0}@media (min-width:721px){.scroll .zs th,.scroll .zs td{padding-left:6px;padding-right:6px}}
.soonp{display:block;color:var(--mut);font-size:12px}
@media (max-width:720px){.scroll table.yk{font-size:13px}.yk tr{column-gap:8px;padding:8px 2px}.yk td:nth-child(8)::before{display:block}
/* 全頭診断（zs）：1頭を2段に。上段は印・馬番・馬名・評価点・想定勝率・単勝、下段は枠・騎手・斤量・判定 */
.scroll table.zs,.zs thead,.zs tbody{display:block}.scroll table.zs{white-space:normal;font-size:14px}
.zs tr{display:grid;grid-template-columns:20px 24px minmax(0,1fr) auto 44px 44px 44px;column-gap:4px;align-items:baseline;padding:7px 2px;border-bottom:1px solid var(--line)}
.scroll .zs th,.scroll .zs td{display:block;position:static;box-shadow:none;background:none;border:0;padding:0;min-width:0;max-width:none;width:auto;white-space:normal}
.zs th:nth-child(1),.zs th:nth-child(4),.zs th:nth-child(5),.zs th:nth-child(6),.zs th:nth-child(10){display:none!important}
.zs th{font-size:11px;line-height:1.3}.zs th:nth-child(2){grid-area:1/1/2/3}
.zs td:nth-child(1){grid-area:1/1}.zs td:nth-child(2){grid-area:1/2}.zs :is(th,td):nth-child(3){grid-area:1/3/2/5}
.zs :is(th,td):nth-child(7){grid-area:1/5;text-align:right}.zs :is(th,td):nth-child(8){grid-area:1/6;text-align:right}.zs :is(th,td):nth-child(9){grid-area:1/7;text-align:right}
.zs td:nth-child(4){grid-area:2/1/3/3}.zs td:nth-child(6){grid-area:2/3}.zs td:nth-child(5){grid-area:2/4}.zs td:nth-child(10){grid-area:2/5/3/8;text-align:right}
.zs td:nth-child(4),.zs td:nth-child(5),.zs td:nth-child(6),.zs td:nth-child(10){font-size:12px;color:var(--mut)}
.zs td:nth-child(4):not(:empty)::after{content:"枠"}.zs td:nth-child(5):not(:empty)::after{content:"kg"}
.zs td:nth-child(7){font-weight:700}}
.jumpnav{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 4px;font-size:13px}
.jumpnav a{border:1px solid var(--line);background:var(--panel);color:var(--fg);border-radius:6px;padding:3px 10px}
.jumpnav a:hover{text-decoration:none;border-color:var(--acc);color:var(--acc)}
nav.toc{display:block;margin:16px 0 20px;padding:10px 16px 12px;background:var(--panel);border:1px solid var(--line);border-left:3px solid var(--acc);overflow:visible;font-size:14px}
.toc p{margin:0 0 4px;font-weight:700}.toc ol{margin:0;padding-left:1.4em;line-height:1.8}.toc a{color:var(--fg);white-space:normal}
.col h2[id],.card[id],h2[id]{scroll-margin-top:12px}
.morelink{margin:8px 0 0;font-size:14px;text-align:right}
.cols.rel .tx span{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
@media (max-width:720px){.cols .tx span{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.cols .tx b{font-size:15px;line-height:1.55}.cols .th{width:84px;height:56px}}
"""

# トップ：日付が変わったら、作り直しを待たずに「今日の予想」を翌日の分（<template id='today-next'>）に差し替える。
# 一覧を差し替えてから、発走済みの印・「次の発走へ」・自動の読み直しなどの初期化が走るように、スクリプトの先頭に置く。
# 差し替えるのは、開いた端末の日本時間の日付が、用意した翌日とちょうど同じときだけ（それより先の日・前の日では何もしない）
ROLL_JS = """(function(){var tp=document.getElementById('today-next'),t=document.getElementById('today');if(!tp||!t||!tp.content)return;
var d=new Date(Date.now()+9*3600e3).toISOString().slice(0,10).replace(/-/g,'');if(d!==tp.dataset.date)return;
t.replaceWith(tp.content);
var h=document.querySelector('#top-h1 small');if(h)h.textContent=tp.dataset.label;
var s=document.querySelector('.thead .cnt');if(s)s.textContent=tp.dataset.n+'R';
var y=document.getElementById('past-prev');if(y)y.hidden=false;var z=document.getElementById('past-next');if(z)z.hidden=true;
document.body.dataset.rolled='1';try{if(window.gtag)gtag('event','top_rollover',{date:tp.dataset.date})}catch(e){}})();
"""
JS = ROLL_JS + """(function(){document.querySelectorAll('.ptabs').forEach(function(t){var bs=t.querySelectorAll('button');function show(k){bs.forEach(function(b){var on=b.dataset.p===k;b.classList.toggle('on',on);b.setAttribute('aria-selected',on?'true':'false')});document.querySelectorAll('.period').forEach(function(d){d.hidden=d.dataset.p!==k});}bs.forEach(function(b){b.addEventListener('click',function(){show(b.dataset.p);try{localStorage.setItem('period',b.dataset.p)}catch(e){}})});var k=t.dataset.def;try{var v=localStorage.getItem('period');if(v)k=v}catch(e){}if(!t.querySelector("[data-p='"+k+"']"))k=t.dataset.def;show(k);document.querySelectorAll('a[data-ptab]').forEach(function(a){a.addEventListener('click',function(){show(a.dataset.ptab)})});});})();
(function(){var s=document.querySelector('.ask');if(!s)return;var inp=s.querySelector('input'),btn=s.querySelector('.go'),log=s.querySelector('.alog'),busy=false,conversation=null,turn=0,chips=s.querySelectorAll('.zkchip');
function key(day){return 'askn:'+day;}
function add(cls,t){var d=document.createElement('div');d.className='qa';var q=document.createElement('p');q.className=cls;q.textContent=t;d.appendChild(q);log.appendChild(d);return d;}
function go(via){var q=(inp.value||'').trim();if(!q||busy)return;
busy=true;btn.disabled=true;var box=add('q',q);var bub=document.createElement('div');bub.className='bub';var im=null;if(s.dataset.zk){im=document.createElement('img');im.className='zk';im.width=40;im.height=40;im.alt='全頭くん';im.src='/assets/zk-think.png';bub.appendChild(im);}var a=document.createElement('p');a.className='a';a.textContent='考え中…';bub.appendChild(a);box.appendChild(bub);function face(f){if(im)im.src='/assets/zk-'+f+'.png';}inp.value='';
fetch(s.dataset.url+'/ask',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({page:s.dataset.page,q:q,conversation:conversation})}).then(function(r){return r.json().then(function(j){return [r.status,j];});}).then(function(x){var j=x[1];if(j.quota){try{localStorage.setItem(key(j.quota.day),String(j.quota.used));}catch(e){}var info=s.querySelector('.zkquota');if(info&&Number.isInteger(j.quota.limit))info.textContent=' 本日の受付回数は'+j.quota.used+'／'+j.quota.limit+'回です。';}if(j.answer){a.textContent=j.answer;face('normal');if(j.conversation){conversation=j.conversation;turn++;}if(j.sources&&j.sources.length){var sp=document.createElement('p');sp.className='src';sp.appendChild(document.createTextNode('出典：'));j.sources.forEach(function(x,i){if(!/^https?:/.test(x.url))return;var l=document.createElement('a');l.href=x.url;l.target='_blank';l.rel='noopener nofollow';l.textContent=x.title||x.url;if(i)sp.appendChild(document.createTextNode('、'));sp.appendChild(l);});box.appendChild(sp);}if(window.gtag)gtag('event','ask',{page:location.pathname,via:via==='chip'?'chip':'text',turn:turn});log.scrollTop=log.scrollHeight;bub.scrollIntoView({block:'nearest'});}else{a.className='err';a.textContent=j.error||'うまく答えられませんでした。聞き方を変えてもう一度どうぞ。';face('sorry');}}).catch(function(){a.className='err';a.textContent='つながりませんでした。通信状態を確認して、もう一度どうぞ。';face('sorry');}).then(function(){busy=false;btn.disabled=false;});}
var fab=document.querySelector('.zkfab');function open(v){s.classList.toggle('open',v);if(fab){fab.setAttribute('aria-expanded',v?'true':'false');fab.classList.add('seen');}try{sessionStorage.setItem('zkseen','1');}catch(e){}if(v&&!inp.disabled)setTimeout(function(){inp.focus();},50);if(v&&window.gtag)gtag('event','ask_open',{page:location.pathname});}
try{if(sessionStorage.getItem('zkseen')&&fab)fab.classList.add('seen');}catch(e){}
if(fab)fab.addEventListener('click',function(){open(!s.classList.contains('open'));});
document.querySelectorAll('.zkopen').forEach(function(b){b.addEventListener('click',function(){open(true);});});
var cl=s.querySelector('.zkclose');if(cl)cl.addEventListener('click',function(){open(false);if(fab)fab.focus();});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&s.classList.contains('open')){open(false);if(fab)fab.focus();}});
btn.addEventListener('click',function(){go();});inp.addEventListener('keydown',function(e){if(e.key==='Enter'&&!e.isComposing){e.preventDefault();go();}});chips.forEach(function(c){c.addEventListener('click',function(){if(busy||inp.disabled)return;inp.value=c.textContent;go('chip');});});
var post=s.dataset.post,now=new Date(Date.now()+9*3600*1000),k=now.toISOString().slice(0,10).replace(/-/g,'')+now.toISOString().slice(11,16).replace(':','');if(post&&k>=post&&!s.dataset.done){inp.disabled=true;btn.disabled=true;chips.forEach(function(c){c.disabled=true;});inp.placeholder='発走5分前を過ぎたので、質問の受付は終わりました';}})();
(function(){
function ga(n,p){try{if(window.gtag)gtag('event',n,p||{})}catch(e){}}
document.addEventListener('click',function(e){var a=e.target.closest('a');if(!a)return;var h=a.href||'';
 if(a.closest('.share')){ga('share',{method:/line/.test(h)?'line':'x',page:location.pathname});return;}
 if(/x\\.com\\/(zentou_log|intent\\/follow)|instagram\\.com\\/zentou_log/.test(h)){ga('sns_follow',{network:/instagram/.test(h)?'instagram':'x'});return;}
 var af=(a.closest('[data-aff]')||a).dataset.aff;if(af){var pp=location.pathname,pt=/^[/]\\d{4}[/]\\d\\d[/]\\d\\d[/][^/]+[/]/.test(pp)?'race':/^[/]venue[/]/.test(pp)?'venue':/^[/]graded[/]/.test(pp)?'graded':/^[/]glossary[/]/.test(pp)?'glossary':/^[/]column[/].*-guide[/]/.test(pp)?'hub':/^[/]column[/]/.test(pp)?'column':pp==='/'?'top':'other';
  ga('affiliate_click',{program:af,page:pp,placement:pt});ga('aff_click_'+pt,{program:af,page:pp});}});
(function(){var p=location.pathname,best=null;document.querySelectorAll('header nav a').forEach(function(a){var h=a.getAttribute('href');if(h==='/'?(p==='/'||/^[/]\\d{4}[/]/.test(p)):p.indexOf(h)===0){if(!best||h.length>best.getAttribute('href').length)best=a;}});if(best)best.classList.add('on');})();
(function(){var f=document.querySelector('.srch'),inp=f&&f.querySelector('input'),box=f&&f.querySelector('.sres'),idx=null,t;
 function norm(x){return (x||'').normalize('NFKC').replace(/[\\s　]/g,'').toLowerCase();}
 /* 名前（馬名・レース名）やラベルは外から来る文字列。HTML として解釈させない（監査 M3） */
 function esc(x){return String(x==null?'':x).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
 function load(cb){if(idx)return cb(idx);fetch('/search.json').then(function(r){return r.json()}).then(function(j){idx=j;cb(j)}).catch(function(){cb({})});}
 function render(q,el,limit){var k=norm(q);if(!k){el.innerHTML='';el.hidden=true;return;}load(function(j){var E=j.e||[],R=j.r||[];var hits=E.filter(function(e){return norm(e[0]).indexOf(k)>=0}).slice(0,limit);
  el.innerHTML=hits.length?hits.map(function(e){var r=R[e[2]]||['#',''];return "<a href='"+esc(r[0])+"'><b>"+esc(e[0])+"</b><small>"+esc(e[1])+(r[1]?'・'+esc(r[1]):'')+"</small></a>"}).join(''):"<p class='meta'>見つかりませんでした。</p>";el.hidden=false;});}
 if(inp){inp.addEventListener('input',function(){clearTimeout(t);t=setTimeout(function(){render(inp.value,box,8)},120)});
  inp.addEventListener('blur',function(e){if(e.relatedTarget&&box.contains(e.relatedTarget))return;setTimeout(function(){if(!box.contains(document.activeElement))box.hidden=true},200)});box&&box.addEventListener('focusout',function(e){if(!e.relatedTarget||(!box.contains(e.relatedTarget)&&e.relatedTarget!==inp))box.hidden=true;});inp.addEventListener('focus',function(){if(inp.value)render(inp.value,box,8)});
  f.addEventListener('submit',function(e){if(!inp.value.trim())e.preventDefault();});}
 var sr=document.getElementById('sr');if(sr){var q=new URLSearchParams(location.search).get('q')||'';if(inp)inp.value=q;render(q,sr,100);sr.hidden=false;}})();
/*VS_JUDGE*/
function matchText(number,rc) {
 if (!rc || !rc.state || rc.state==='pending') return {text:'結果待ち',pending:true};
 var j=judge(number,rc);
 if (j.pending) return {text:'結果待ち',pending:true};
 if (!j.vs) return {text:'対戦対象外'};
 function finish(f){return /^[0-9]+$/.test(f)?f+'着':f;}
 var outcome={win:'あなたの勝ち',lose:'AIの勝ち',draw:'引き分け'}[j.vs];
 return {vs:j.vs,text:'あなたの◎'+number+'番は'+finish(j.finish)+'、AIの◎'+rc.ai+'番は'+finish(j.ai_finish)+' → '+outcome};
}
(function(){var el=document.getElementById('me');if(!el)return;var picks=[];/* 端末に保存した鍵とレース名は HTML として解釈させない（監査 M3） */function esc(x){return String(x==null?'':x).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}try{for(var i=0;i<localStorage.length;i++){var k=localStorage.key(i);if(k&&k.indexOf('vs:')===0){var m=k.match(/^vs:(\\d{8}):(.+)$/);if(m)picks.push({d:m[1],path:m[2],pick:localStorage.getItem(k)});}}}catch(e){}
 if(!picks.length){el.innerHTML="<p>まだ選んだレースがありません。<a href='/'>今日の予想</a>のレースページで、発走前に自分の◎を選べます。</p>";return;}
 var dates=picks.map(function(p){return p.d}).filter(function(v,i,a){return a.indexOf(v)===i});var win=0,lose=0,draw=0,pend=0,rows=[];
 Promise.all(dates.map(function(d){return fetch('/vsdata/'+d+'.json').then(function(r){return r.ok?r.json():{}}).catch(function(){return {}}).then(function(j){return [d,j]})})).then(function(all){var data={};all.forEach(function(x){data[x[0]]=x[1]});
  picks.sort(function(a,b){return a.d<b.d?1:-1}).forEach(function(p){
   var r=(data[p.d]||{})[p.path],out=matchText(p.pick,r);
   if(out.vs==='win')win++;else if(out.vs==='lose')lose++;else if(out.vs==='draw')draw++;else if(out.pending)pend++;
   rows.push([p,r?r.label:p.path,out.text]);});
  var html="<div class='kpis'><div><b>"+win+"勝"+lose+"敗"+(draw?draw+"分":"")+"</b><span>あなた vs AI</span></div><div><b>"+(win+lose?Math.round(100*win/(win+lose)):0)+"%</b><span>あなたの勝率</span></div><div><b>"+pend+"</b><span>結果待ち</span></div></div>";
  html+="<ul class='days'>"+rows.map(function(x){var p=x[0],lab=x[1],t=x[2];return "<li><a href='"+esc(p.path)+"'><span>"+p.d.slice(4,6).replace(/^0/,'')+"/"+p.d.slice(6).replace(/^0/,'')+" "+esc(lab)+"</span><span>"+esc(t)+"</span></a></li>"}).join('')+"</ul>";el.innerHTML=html;});})();
var st={venue:'all',conf:'all'};try{var sv=JSON.parse(localStorage.getItem('filters')||'{}');if(sv.venue&&document.querySelector(".filters button[data-venue='"+sv.venue+"']"))st.venue=sv.venue;if(sv.conf&&document.querySelector(".filters button[data-conf='"+sv.conf+"']"))st.conf=sv.conf;}catch(e){}
document.querySelectorAll('.filters[data-kind]').forEach(function(f){var k=f.dataset.kind;f.querySelectorAll('button').forEach(function(b){b.classList.toggle('on',b.dataset[k]===st[k])});});if(st.venue!=='all'||st.conf!=='all')setTimeout(function(){apply()},0);
(function(){var b=document.querySelector('.totop');if(!b)return;window.addEventListener('scroll',function(){b.hidden=window.scrollY<800},{passive:true});})();
(function(){var btn=document.querySelector('.theme');if(!btn)return;var modes=['auto','light','dark'],lbl={auto:'表示：自動',light:'表示：ライト',dark:'表示：ダーク'};var m='auto';try{m=localStorage.getItem('theme')||'auto'}catch(e){}
 function apply(){if(m==='auto')document.documentElement.removeAttribute('data-theme');else document.documentElement.setAttribute('data-theme',m);btn.textContent=lbl[m];btn.dataset.mode=m;}
 apply();btn.addEventListener('click',function(){m=modes[(modes.indexOf(m)+1)%3];try{localStorage.setItem('theme',m)}catch(e){}apply();});})();
(function(){document.querySelectorAll('table').forEach(function(t){var ths=t.querySelectorAll('thead th');if(ths.length<2||t.querySelectorAll('tbody tr').length<3)return;ths.forEach(function(th,i){th.classList.add('sortable');th.tabIndex=0;th.setAttribute('role','columnheader');th.setAttribute('aria-sort','none');th.title='押すと並べ替え';th.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();th.click();}});th.addEventListener('click',function(){var tb=t.querySelector('tbody'),rows=[].slice.call(tb.rows),asc=th.dataset.dir!=='asc';
  rows.sort(function(a,b){var x=(a.cells[i]||{}).textContent||'',y=(b.cells[i]||{}).textContent||'';var nx=parseFloat(x.replace(/[^0-9.+-]/g,'')),ny=parseFloat(y.replace(/[^0-9.+-]/g,''));if(!isNaN(nx)&&!isNaN(ny))return asc?nx-ny:ny-nx;return asc?x.localeCompare(y,'ja'):y.localeCompare(x,'ja');});
  rows.forEach(function(r){tb.appendChild(r)});ths.forEach(function(h){delete h.dataset.dir;h.setAttribute('aria-sort','none')});th.dataset.dir=asc?'asc':'desc';th.setAttribute('aria-sort',asc?'ascending':'descending');});});});})();
(function(){var li=document.querySelector('.races li.next');if(!li)return;var p=li.dataset.post;if(!p||p.length<12)return;var t=new Date(p.slice(0,4)+'-'+p.slice(4,6)+'-'+p.slice(6,8)+'T'+p.slice(8,10)+':'+p.slice(10,12)+':00+09:00').getTime();var el=li.querySelector('.rsub');if(!el)return;var sp=document.createElement('span');sp.className='cd';el.appendChild(sp);
 function tick(){var m=Math.round((t-Date.now())/60000);sp.textContent=m>0?'　あと'+(m>=60?Math.floor(m/60)+'時間'+(m%60)+'分':m+'分'):'';}tick();setInterval(tick,30000);})();
function apply(){var fs=document.querySelectorAll('.filters[data-kind]');if(!fs.length)return;var last=fs[fs.length-1];[].forEach.call(document.querySelectorAll('.races'),function(ul){if(!(last.compareDocumentPosition(ul)&4))return;ul.querySelectorAll('li').forEach(function(li){
 var ok=(st.venue==='all'||li.dataset.venue===st.venue)&&(st.conf==='all'||li.dataset.conf===st.conf);li.style.display=ok?'':'none';});});}
document.querySelectorAll('.filters[data-kind]').forEach(function(f){f.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;
 f.querySelectorAll('button').forEach(function(x){x.classList.toggle('on',x===b)});var k=f.dataset.kind;st[k]=b.dataset[k];try{localStorage.setItem('filters',JSON.stringify(st))}catch(e){}apply();});});
var now=new Date(Date.now()+9*3600e3),s=now.toISOString().replace(/[-:T]/g,'').slice(0,12),first=null;
(function(){var b=document.body.dataset.built;if(!b)return;var age=(Date.now()-Date.parse(b))/36e5;var st=document.querySelector('.notice.stale');if(st&&age>6){var nowk=new Date(Date.now()+9*3600e3).toISOString().replace(/[-:T]/g,'').slice(0,12),rows=[].slice.call(document.querySelectorAll('.races li[data-post]')).filter(function(li){return li.dataset.post.length>=12});if(!rows.length||rows.some(function(li){return li.dataset.post<=nowk&&li.dataset.conf!=='見送り'&&!li.querySelector('.res.hit,.res.miss,.res.tg,.res.void')}))st.hidden=false;}
 /* 結果待ちのレースがある日のトップ：ページは自分では読み直さない（広告の表示回数と閲覧数が、読者の操作なしに増えるため。監査 H1）。
    タブが見えている間だけ5分おきに結果の一覧（/vsdata/）を見て、画面にまだ出ていない結果（単勝の払戻か取りやめ）があれば知らせを出す。
    買い目の無いレースは結果の印が付かないので、行の data-fin で反映済みと見分ける。読み直すのは読者がボタンを押したとき */
 if(document.querySelector('.today')&&document.querySelector('.races li[data-post]')){var pend=function(){return [].filter.call(document.querySelectorAll('.races li[data-post]'),function(li){return !li.dataset.fin&&!li.querySelector('.res.hit,.res.miss,.res.tg,.res.void')&&li.dataset.conf!=='見送り'})};
  if(pend().length){var told=false,iv=setInterval(function(){var td=document.querySelector('.today');if(told||!td||document.visibilityState!=='visible')return;
   fetch('/vsdata/'+td.dataset.date+'.json',{cache:'no-store'}).then(function(r){return r.ok?r.json():{}}).then(function(j){
    if(told||!pend().some(function(li){var a=li.querySelector('a'),x=a&&j[a.getAttribute('href')];return x&&((x.win||[]).length||x.state==='void')}))return;told=true;clearInterval(iv);
    var p=document.createElement('p'),bt=document.createElement('button');p.className='notice fresh';p.setAttribute('role','status');p.textContent='新しいレース結果が出ています。';
    bt.type='button';bt.className='btn';bt.textContent='最新の状態に更新';bt.addEventListener('click',function(){location.reload()});p.appendChild(bt);td.insertBefore(p,td.firstChild);}).catch(function(){});},5*60*1000);}}})();
document.querySelectorAll('.races li[data-post]').forEach(function(li){var p=li.dataset.post;if(p.length<12)return;
 if(p<=s){li.classList.add('gone');if(!li.querySelector('.res')&&li.dataset.conf!=='見送り'){var w=document.createElement('span');w.className='res wait';w.textContent='結果待ち';li.querySelector('a').appendChild(w);}}else if(!first){first=li;}});
var tn=document.querySelector('.to-next'),tb=document.querySelector('.toggle-gone'),jp=tn&&tn.closest('.jump'),tl=jp&&jp.closest('.rbox')?jp.closest('.rbox').querySelector('ul.races'):null;
/* 「次の発走へ」の行は、ボタンと同じ箱の一覧の中から選ぶ（トップでも日付別の一覧でも同じ。以前はトップの .today だけで動いていた） */
if(tl){first=null;[].some.call(tl.querySelectorAll('li[data-post]'),function(li){if(li.dataset.post.length>=12&&li.dataset.post>s){first=li;return true;}return false;});}
if(first&&tl){first.classList.add('next');first.id='next';}
if(tl&&tb){var gone=tl.querySelectorAll('li.gone');if(gone.length>3&&first){gone.forEach(function(li,i){if(i>=gone.length-2)li.classList.add('keep')});tl.classList.add('fold');tb.textContent='発走済み'+gone.length+'レースを表示';
 tb.addEventListener('click',function(){var f=tl.classList.toggle('fold');tb.textContent=f?'発走済み'+gone.length+'レースを表示':'発走済みを隠す';ga('toggle_gone',{open:!f});});}else{tb.style.display='none';}}
if(tn&&!first){tn.style.display='none';}
if(jp&&tn&&tb&&tn.style.display==='none'&&(!tl||!tl.classList.contains('fold')))jp.style.display='none';
document.querySelectorAll('.vs').forEach(function(v){
 var key=v.dataset.key,result={},pick=null;try{result=JSON.parse(v.dataset.result||'{}');result.ai=v.dataset.ai;}catch(e){}
 try{pick=localStorage.getItem(key)}catch(e){}
 var started=v.dataset.post<=s,r=v.querySelector('.r'),sel=v.querySelector('select'),btn=v.querySelector('.go');
 function nowk(){return new Date(Date.now()+9*3600e3).toISOString().replace(/[-:T]/g,'').slice(0,12);}
 function show(){
  started=v.dataset.post<=nowk();
  if(!pick){if(started){v.querySelector('.pick').style.display='none';var ex=v.querySelector('h2+.meta');if(ex)ex.style.display='none';v.classList.add('done');r.innerHTML='このレースは発走済み。<a href="/#all">発走前のレース</a>で、AIの◎と勝負できる。';}return;}
  if(!started){v.querySelector('.pick').style.display='';sel.value=pick;btn.textContent='この馬に変更する';r.textContent='あなたの◎：'+pick+'番（発走前なら選び直せます）';return;}
  v.querySelector('.pick').style.display='none';
  var match=matchText(pick,result);
  r.textContent=match.vs?match.text:'あなたの◎'+pick+'番：'+match.text;
  if(!match.vs)return;
  var t=v.dataset.label+'で競馬全頭ログのAIと勝負：'+match.text;
  var a2=document.createElement('a');a2.href='https://twitter.com/intent/tweet?text='+encodeURIComponent(t)+'&url='+encodeURIComponent(v.dataset.url)+'&hashtags='+encodeURIComponent('競馬全頭ログ');a2.target='_blank';a2.rel='noopener';a2.textContent='結果をXでシェア';
  var d=document.createElement('div');d.className='share';d.appendChild(a2);v.appendChild(d);}
 if(btn)btn.addEventListener('click',function(){if(!sel.value)return;if(v.dataset.post<=nowk()){show();return;}pick=sel.value;try{localStorage.setItem(key,pick)}catch(e){}ga('vs_pick',{race:v.dataset.label});show();});
 show();});
})();
(function(){
var K='zkwelcome',SK=['/privacy/','/contact/','/operator/','/search/'];
var S=[
 {f:'bow',h:'このサイトについて',b:'<p>中央競馬（JRA）と地方競馬の<b>全レース</b>を、AIが毎日予想しています。</p><p>当たったレースだけでなく、<b>外れも含めた全部の成績</b>を公開しているのが特長です。</p>'},
 {f:'point',h:'予想の見方',b:'<p>各レースに印を付けています。</p><ul><li><span class="mk">◎</span>本命：いちばん勝ちそうな馬</li><li><span class="mk">〇</span>対抗　<span class="mk">▲</span>単穴：◎を負かす候補</li><li><span class="mk">△</span>連下　<span class="mk">☆</span>穴：3着までに来そうな馬</li></ul><p><b>自信度A・B・C</b>は◎が勝つ見込みの高さ。Aがいちばん自信ありです。</p>'},
 {f:'calc',h:'成績の見方',b:'<p>成績は、買い目を<b>1点100円ずつ全部買った</b>として計算しています。</p><p><b>回収率</b>が100%を超えればプラス、下回ればマイナス。今の数字は<a href="/results/">成績</a>ページで毎日更新しています。</p>'},
 {f:'study',h:'わからないことは聞いてね',b:'<p>レースページの右下にいる僕のボタンから、そのレースについて質問できます（「△は3連単で2着まで入れる？」など）。</p><p>言葉がわからないときは<a href="/glossary/">用語集</a>、競馬自体がはじめてなら<a href="/column/guide-keiba-hajimekata/">競馬の始め方</a>からどうぞ。</p>'},
 /*VS_STEP*/
 {f:'cheer',h:'さいごに',b:'<p>予想は情報提供で、当たりを約束するものではありません。馬券は<b>20歳から</b>、無理のない金額で楽しんでください。</p><div class="links"><a href="/">今日の予想を見る</a><a href="/about/">予想の方法</a><a href="/limits/">AI予想の限界</a><a href="https://x.com/zentou_log" target="_blank" rel="noopener">Xで重賞予想を受け取る</a></div>'}
];
function ga(n,p){try{if(window.gtag)gtag('event',n,p||{})}catch(e){}}
function seen(v){try{if(v)localStorage.setItem(K,v);return localStorage.getItem(K);}catch(e){return 'x';}}
var bg=null,last=null;
function close(how,step){if(!bg)return;bg.remove();bg=null;document.removeEventListener('keydown',kd,true);seen(how);ga('welcome_'+how,{step:step||0});if(last&&last.focus)last.focus();}
function kd(e){if(!bg)return;if(e.key==='Escape'){e.preventDefault();close(bg.dataset.step==='0'?'skip':'close',+bg.dataset.step);return;}
 if(e.key==='Tab'){var f=bg.querySelectorAll('a,button');if(!f.length)return;var a=f[0],z=f[f.length-1];if(e.shiftKey&&document.activeElement===a){e.preventDefault();z.focus();}else if(!e.shiftKey&&document.activeElement===z){e.preventDefault();a.focus();}}}
function img(f){return '<img src="/assets/zk-'+f+'.png" alt="" width="96" height="96">';}
function render(i){var d=bg.querySelector('.zkw');bg.dataset.step=String(i);
 if(i===0){d.innerHTML='<button type="button" class="x" aria-label="閉じる">×</button><div class="zkw-in">'+img('normal')+'<div><h2 id="zkw-h">はじめまして、全頭くんです</h2><p>このサイトの見方を、1分で案内しましょうか？</p></div></div><div class="zkw-start"><button type="button" class="pri go">案内してもらう</button><button type="button" class="sec no">自分で見てみる</button></div>';
  d.querySelector('.go').onclick=function(){ga('welcome_start');render(1);};d.querySelector('.no').onclick=function(){close('skip',0);};d.querySelector('.x').onclick=function(){close('skip',0);};d.querySelector('.go').focus();return;}
 var x=S[i-1],n=S.length,dots='';for(var k=1;k<=n;k++)dots+='<i class="'+(k===i?'on':'')+'"></i>';
 d.innerHTML='<button type="button" class="x" aria-label="閉じる">×</button><div class="zkw-in">'+img(x.f)+'<div><h2 id="zkw-h">'+x.h+'</h2>'+x.b+'</div></div><div class="zkw-nav"><div class="zkw-dots" aria-label="'+i+' / '+n+'">'+dots+'</div>'+(i>1?'<button type="button" class="sec back">戻る</button>':'')+'<button type="button" class="pri next">'+(i<n?'次へ':'はじめる')+'</button></div>';
 d.querySelector('.next').onclick=function(){if(i<n)render(i+1);else close('done',n);};var b=d.querySelector('.back');if(b)b.onclick=function(){render(i-1);};
 d.querySelector('.x').onclick=function(){close(i<n?'close':'done',i);};d.querySelectorAll('.links a,.zkw-in a').forEach(function(a){a.addEventListener('click',function(){seen('done');ga('welcome_link',{to:a.getAttribute('href'),step:i});});});
 d.querySelector('.next').focus();}
function show(i){if(bg)return;last=document.activeElement;bg=document.createElement('div');bg.className='zkw-bg';bg.innerHTML='<div class="zkw" role="dialog" aria-modal="true" aria-labelledby="zkw-h"></div>';
 bg.addEventListener('click',function(e){if(e.target===bg)close(bg.dataset.step==='0'?'skip':'close',+bg.dataset.step);});document.body.appendChild(bg);document.addEventListener('keydown',kd,true);render(i);}
var fb=document.querySelector('.prefs');if(fb){var gb=document.createElement('button');gb.type='button';gb.className='zkguide';gb.textContent='全頭くんのサイト案内';gb.onclick=function(){ga('welcome_reopen');show(1);};fb.appendChild(gb);}
/* 「はじめての方へ」の帯は外した（2026-12-03）。7日間で129回出て、案内を始めた人は0人だった（閉じた人が3人）。
   案内は、ページの下の「全頭くんのサイト案内」からいつでも開ける */
})();
/* 画面の下に出していた1問アンケート（来た目的を1つ選ぶ帯。2026-12-03〜12-06）は外した（2026-12-07）。174回出て、答えは3件、閉じた人が33人だった。
   何を見に来たかは、入口のページの記録（GA4）で分かる */
(function(){var n=document.querySelector('header nav');if(!n)return;function f(){var o=n.scrollWidth>n.clientWidth+4;n.classList.toggle('ovf',o);n.classList.toggle('beg',n.scrollLeft<=4);n.classList.toggle('end',!o||n.scrollLeft+n.clientWidth>=n.scrollWidth-4);}var a=n.querySelector('a.on');if(a&&a.offsetLeft+a.offsetWidth>n.clientWidth)n.scrollLeft=a.offsetLeft-(n.clientWidth-a.offsetWidth)/2;f();n.addEventListener('scroll',f,{passive:true});window.addEventListener('resize',f);})();
"""


import hashlib as _hashlib
CSS += racesim.CSS
CSS += keisan.CSS
# 同じ単勝・勝敗判定をブラウザのレース画面と端末履歴にも組み込む。
JS = JS.replace("/*VS_JUDGE*/", (ROOT / "league/src/judge.js").read_text(encoding="utf-8").replace("export function ", "function "))
RACESIM_JS = (Path(__file__).resolve().parent / "racesim.js").read_text(encoding="utf-8")  # レースページでだけ読み込む
RACESIM_V = _hashlib.md5(RACESIM_JS.encode("utf-8")).hexdigest()[:8]
KEISAN_JS = (Path(__file__).resolve().parent / "keisan.js").read_text(encoding="utf-8")  # 点数計算・合成オッズのページでだけ読み込む
KEISAN_V = _hashlib.md5(KEISAN_JS.encode("utf-8")).hexdigest()[:8]
RACESIM3D_JS = (Path(__file__).resolve().parent / "racesim3d.js").read_bytes()  # 重賞の3D表示（site/3d で three.js から作る）
RACEHORSE_GLB = (Path(__file__).resolve().parent / "3d" / "racehorse.glb").read_bytes()  # 馬と騎手の3Dモデル
RACESIM3D_V = _hashlib.md5(RACESIM3D_JS + RACEHORSE_GLB).hexdigest()[:8]
ASSET_V = _hashlib.md5((CSS + JS + EXTRA_CSS + EXTRA_JS + weekly.CSS + weekly.JS + glossdata.CSS + uiux.CSS + uiux.JS + uiux.PROMO_CSS + uiux.PROMO_JS + design.CSS + design.JS).encode("utf-8")).hexdigest()[:8]  # 追加分の見た目を変えたときも古いCSSが残らないように


def build() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / "style.css").write_text(CSS + EXTRA_CSS + weekly.CSS + glossdata.CSS + uiux.CSS + uiux.PROMO_CSS + design.CSS, encoding="utf-8")
    (OUT / "manifest.webmanifest").write_text(json.dumps({
        "name": SITE_NAME, "short_name": SITE_NAME, "start_url": "/", "display": "standalone", "background_color": "#fafbf9", "theme_color": "#11623f", "lang": "ja",
        "icons": [{"src": "/assets/logo-mark.png", "sizes": "512x512", "type": "image/png"}, {"src": "/assets/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/assets/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}, {"src": "/assets/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"}]},
        ensure_ascii=False), encoding="utf-8")
    (OUT / "ads.txt").write_text(f"google.com, {ADSENSE_PUB.replace('ca-', '')}, DIRECT, f08c47fec0942fa0\n", encoding="utf-8")
    # 全頭くんのサイト案内：月間ランキングを公開している間は、その紹介を1枚足す
    _vs_step = ("{f:'trophy',h:'僕と勝負しませんか',b:'<p>各レースページの下にある<b>「AI vs あなた」</b>で、あなたの◎を1頭選ぶと、僕の◎と勝負できます。</p>"
                "<p>名前を決めて参加すると、<b>月間ランキング</b>に載ります。順位は◎の単勝の回収率。参加は無料です。</p>"
                "<div class=\"links\"><a href=\"/vs/guide/\">遊び方</a><a href=\"/vs/\">ランキングを見る</a></div>'},") if LEAGUE_URL and VS_PUBLIC else ""
    (OUT / "app.js").write_text(JS.replace("/*VS_STEP*/", _vs_step) + EXTRA_JS + weekly.JS + uiux.JS + uiux.PROMO_JS + design.JS, encoding="utf-8")
    (OUT / "racesim.js").write_text(RACESIM_JS, encoding="utf-8")
    (OUT / "keisan.js").write_text(KEISAN_JS, encoding="utf-8")
    (OUT / "racesim3d.js").write_bytes(RACESIM3D_JS)
    (OUT / "racehorse.glb").write_bytes(RACEHORSE_GLB)
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    global HEADER_ROI
    led0 = ledger()
    mon = now_jst().strftime("%Y%m")
    mrows = [r for r in led0 if r["date"].startswith(mon)] or [r for r in led0 if r["date"][:6] == max((x["date"][:6] for x in led0), default="")]
    nrows = [r for r in led0 if r["date"] >= RULE_FROM]
    if len(nrows) >= RULE_MIN:  # 今のルールの成績がたまったら、見出しはそちらを出す
        st0, rt0 = sum(int(r["stake"]) for r in nrows), sum(int(r["return"]) for r in nrows)
        HEADER_ROI = (f"<a class='roi-badge' href='/results/'>{int(RULE_FROM[4:6])}/{int(RULE_FROM[6:8])}〜の回収率 <b>{roi_txt(st0, rt0)}</b>"
                      f"<span class='rn'>（{len(nrows)}レース・外れも含む）</span></a>")
    elif mrows:
        st0, rt0 = sum(int(r["stake"]) for r in mrows), sum(int(r["return"]) for r in mrows)
        HEADER_ROI = (f"<a class='roi-badge' href='/results/'>{int(mrows[0]['date'][4:6])}月の回収率 <b>{roi_txt(st0, rt0)}</b>"
                      f"<span class='rn'>（{len(mrows)}レース・外れも含む）</span></a>")
    if ASSETS.exists():
        shutil.copytree(ASSETS, OUT / "assets", ignore=shutil.ignore_patterns("og-base.png", "src", "sns-*"))
    og.site_image(OUT / "og" / "default.jpg", "全レースAI予想と回収率の記録",
                  ["中央競馬・地方競馬の全レースを毎日予想", "外れも含めた全成績を公開"])
    now = now_jst()
    today = now.strftime("%Y%m%d")
    global TODAY, ALL_DATES, BUILT_ISO, NOW_KEY
    NOINDEX_PAGES.clear()
    TODAY = today
    BUILT_ISO = now.strftime('%Y-%m-%dT%H:%M:%S+09:00')
    NOW_KEY = now.strftime("%Y%m%d%H%M")
    dates = all_dates()
    ALL_DATES = list(dates)
    lastmod: dict[str, str] = {}
    venue_of_race: dict[str, str] = {}
    day_rows = []
    day_money: dict[str, tuple[int, int]] = {}
    today_iso_ = now.strftime("%Y-%m-%d")
    by_date = {}
    for d in dates:
        by_date[d] = predictions(d)
    DAY_N.clear(); DAY_N.update({d: len(ps) for d, ps in by_date.items() if ps})
    PROMO[:] = promo_items(by_date)
    GENSEN.clear(); GENSEN.update(gensen_stats(by_date, ledger()))
    IPPEN_BY_RACE.clear()
    for d in dates:
        if d >= IPPEN.FORWARD_FROM:
            for r in IPPEN.load(d):
                IPPEN_BY_RACE.setdefault((d, r["race_id"]), []).append(r)
    global MARK_STATS
    MARK_STATS = build_mark_stats(by_date)
    global HIST_STATS
    HIST_STATS = build_hist_stats()
    # 内部リンク用：コース別ページが作られる対象を先に数える
    _cc = defaultdict(int)
    for d, ps in by_date.items():
        for p in ps:
            if d >= STATS_FROM:
                sc_ = scored(p)
                r_ = p["_race"]
                if sc_ and sc_["stake"] and r_.get("distance"):
                    surf = "turf" if r_.get("surface") == "芝" else "jump" if r_.get("surface") == "障" else "dirt"
                    _cc[f"{VENUE_SLUG.get(venue_of(p), 'venue')}-{surf}-{int(r_['distance'])}"] += 1
    # 馬のページを作る馬（2026-12-04〜）：重賞に関わる馬と、読者が入ってきたページの馬だけ（horses.page_names）。
    # それまでは「2回以上評価・AIの寸評あり・重賞で評価」で約1万2千ページあり、サイトの約8割がほぼ同じ作りの薄いページだった
    LINK_HORSES.clear(); LINK_HORSES.update(horses.page_names(by_date, horses.hist_runners(ROOT), horses.visited_ids(ROOT)))
    import sys as _sys
    horses.prepare(_sys.modules[__name__])  # JRAの馬ページの情報（毛色・馬名の意味など）
    # 騎手ごとのページは作らない（2026-12-04〜。中身は本文600字ほどで、30日間に入口になった回数は0）。成績は /jockey/ の一覧1ページにまとめる
    LINK_JOCKEYS.clear()
    LINK_COURSES.clear(); LINK_COURSES.update(k for k, n in _cc.items() if n >= 5)
    for d in dates:
        ps = by_date[d]
        for i, p in enumerate(ps):
            venue_of_race[p["race_id"]] = venue_of(p)
            same = [q for q in ps if venue_of(q) == venue_of(p)]
            j = same.index(p)
            pn = (same[j - 1] if j > 0 else None, same[j + 1] if j + 1 < len(same) else None)
            path = race_path(d, p)
            write(path, race_page(d, p, pn, same))
            write(f"/races/{d}/{p['race_id']}.html", redirect_page(path))
            if p.get("confidence") != "見送り" and not old_race_hidden(d, p):
                # Google に見せるのは重賞だけ（race_hidden）。一般戦も、今までどおりの期間は Bing などに知らせる（BING_ONLY）
                (BING_ONLY if race_hidden(d, p) else lastmod)[path] = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
                if (p.get("_result") or {}).get("rows"):
                    INDEXNOW_SUFFIX[path] = "r"  # 結果が載ったら、もう1回だけ知らせる
        st, rt = day_stats(ps)
        day_rows.append((d, len(ps), roi_txt(st, rt)))
        day_money[d] = (st, rt)
        dog = "/og/default.jpg"
        if d >= (now_jst() - timedelta(days=OG_DAYS)).strftime("%Y%m%d"):
            dog = f"/og/{d}/day.jpg"
            _done = [scored(p) for p in ps if scored(p) and scored(p)["stake"]]
            og.site_image(OUT / dog.lstrip("/"), f"{fmt_date(d)}の予想　{len({venue_of(p) for p in ps})}場・{len(ps)}レース",
                          [f"確定{len(_done)}レース　的中{sum(1 for x in _done if is_hit(x))}　回収率{roi_txt(st, rt)}" if _done else "全レースの印・買い目を公開中",
                           "外れも含めた全成績を公開"])
        write(day_path(d), page(f"{fmt_date(d)}の競馬AI予想 全{len(ps)}レース | {SITE_NAME}",
                                f"<p class='crumb'><a href='/'>トップ</a> › {fmt_date(d)}</p><h1>{fmt_date(d)}のAI予想</h1>"
                                f"<p class='answer'>{fmt_date(d)}は{len({venue_of(p) for p in ps})}場・{len(ps)}レースを予想。当日回収率は{roi_txt(st, rt)}。</p>"
                                + day_list(d, ps), day_path(d),
                                desc=(f"{fmt_date(d)}の競馬（JRA・地方）全{len(ps)}レースのAI予想と結果。当日回収率{roi_txt(st, rt)}。"
                                      f"開催は{'・'.join(dict.fromkeys(VENUE_NAME.get(venue_of(p), venue_of(p)) for p in ps))}。"
                                      "レースごとの◎・自信度・買い目と、的中・払戻を1ページの一覧で見られる。"), og_image=dog,
                                noindex="google" if day_hidden(d) else False, hidden=day_hidden_since(d) if day_hidden(d) else None))
        (BING_ONLY if day_hidden(d) else lastmod)[day_path(d)] = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
    # トップ：今日（無ければ最新日）を中心に
    led = ledger()
    RACE_CLASS.clear(); RACE_CLASS.update({p["race_id"]: race_class(p) for d in by_date for p in by_date[d]})
    JROWS = jitsuryoku_rows(by_date)  # AI予想の実力と限界・重賞の成績・コラムの「このサイトについて」の数字
    t = totals(led)
    tn_ = totals([r for r in led if r["date"] >= RULE_FROM])
    main_d = today if today in by_date else (dates[0] if dates else None)
    roll_d = ""  # 日付が変わったあとに差し替える日（翌日）。無ければ空
    if main_d:
        head = "今日の予想" if main_d == today else f"{fmt_date(main_d)}の予想"
        def _mid_of(d: str) -> str:
            """一覧の途中に入れる案内（直近の的中・特集・今週末のまとめ・WIN5 など）。d は一覧の日。"""
            m_ = (recent_hits(by_date, main_d) + feature_banner()
                  + "<p class='notice'><a href='/weekend/' data-ns='top' data-ns-to='weekend'><b>今週末の競馬まとめ</b></a>　重賞のAI予想の公開状況・特集・先週の結果を毎週入れ替えています（ブックマーク推奨）。</p>"
                  + win5_notice("top")
                  + (furusato_line("top") if TODAY[4:6] in ("11", "12") else ""))
            return m_
        def _pre_of(d: str) -> str:
            """一覧の前に入れるPR。地方の開催がある日だけ（全体の3割が見るページに、収益の出口が無かった）。"""
            return aff_rakuten("top") if d == TODAY and any(not str(p["race_id"]).startswith("jra_") for p in by_date[d]) else ""
        top_list = f"<section class='today' id='today' data-date='{main_d}'>{day_list(main_d, by_date[main_d], mid=_mid_of(main_d), pre=_pre_of(main_d), top=True)}</section>"
        # 日付が変わったあと、作り直しを待たずに「今日」を切り替えるための材料（翌日の予想を公開済みのときだけ）
        nxt_d = (datetime.strptime(main_d, "%Y%m%d") + timedelta(days=1)).strftime("%Y%m%d")
        if main_d == today and nxt_d in by_date:
            with as_today(nxt_d):
                roll_d = nxt_d
                top_list += rollover_template(nxt_d, len(by_date[nxt_d]), day_list(nxt_d, by_date[nxt_d], mid=_mid_of(nxt_d), pre=_pre_of(nxt_d), top=True))
    else:
        head, top_list = "今日の予想", "<p>予想はまだありません。</p>"
    # 先の日付（明日以降の公開済みの分）は「過去」ではないので出さない。明日の分は一覧の上の案内と日付のタブから行ける（2026-12-18〜）
    past_rows = [x for x in day_rows if main_d and x[0] < main_d]
    past = "".join(f"<li><a href='{day_path(d)}'><span>{short_date(d)}　{n}レース</span><span>回収率 {roi}</span></a></li>"
                   for d, n, roi in past_rows[:PAST_ON_TOP])
    if roll_d:  # 差し替えたあとは、今日だった日を「過去の予想」の先頭に出し、今日になった日の行を隠す（ROLL_JS）
        past = "".join(f"<li id='past-prev' hidden><a href='{day_path(d)}'><span>{short_date(d)}　{n}レース</span><span>回収率 {roi}</span></a></li>"
                       for d, n, roi in day_rows if d == main_d) + past
    if len(past_rows) > PAST_ON_TOP:  # トップには直近だけ。全部の日付は /days/ に月ごとにまとめる
        past += f"<li><a href='/days/'><span>すべての日付（{len(day_rows)}日分）</span><span>月ごとに見る →</span></a></li>"
    feats = feature_races(by_date)
    rrows = [r for r in led if r["date"] >= RULE_FROM]
    rrows = rrows if len(rrows) >= RULE_MIN else led
    daily: dict[str, list[int]] = {}
    for r_ in rrows:
        x = daily.setdefault(r_["date"], [0, 0])
        x[0] += int(r_["stake"]); x[1] += int(r_["return"])
    rdays = sorted(d for d, x in daily.items() if x[0])
    span = f"{md(rdays[0])}〜{md(rdays[-1])}" if rdays else ""
    side = (design.record_panel(span, totals(rrows), [(md(d), 100 * daily[d][1] / daily[d][0]) for d in rdays[-14:]], bool(VS_FOOT)) if rdays else "")
    side += design.graded_panel([x["side"] for x in sorted(feats[:4], key=lambda x: x["date"])])
    side += design.guide_card("/column/yosou-page-mikata/") if _col_ok("/column/yosou-page-mikata/") else ""
    body = (design.feature_slides([x["slide"] for x in feats[:3]])
            + ("" if any(x["pinned"] for x in feats[:3]) else pinned_top(by_date))
            + "<div class='tgrid'><div>"
            + f"<div class='thead'><h1 id='top-h1'>{head}<small>{fmt_date(main_d) if main_d else ''}</small></h1>"
            + (f"<span class='cnt'>{len(by_date[main_d])}R</span>" if main_d else "")
            + f"<span class='meta'>最終更新 {now.strftime('%m/%d %H:%M')}</span></div>"
            + "<p class='answer'>AIが中央・地方の全レースを毎日予想し、外れたレースも含めた成績を公開している。"
            + (f"今のルール（{rule_label()}）の回収率は{tn_['roi']}（{tn_['n']}レース）。" if tn_["n"] >= RULE_MIN else f"累計回収率は{t['roi']}（{t['n']}レース）。")
            + "</p>" + top_list + f"</div><aside class='tside'>{side}</aside></div>"
            + design.column_cards(top_columns())
            + top_about(site_record_html(t, led, fmt_date(max(r["date"] for r in led))) if led else "")
            + (f"<section id='past'><h2>過去の予想</h2><ul class='days'>{past}</ul></section>" if past else ""))
    site_ld = [{"@context": "https://schema.org", "@type": "Organization", "name": SITE_NAME, "url": BASE_URL + "/", "logo": BASE_URL + "/assets/logo-mark.png",
                "sameAs": [X_URL, IG_URL], "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "url": BASE_URL + "/contact/"}},
               {"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": BASE_URL + "/",
                "potentialAction": {"@type": "SearchAction", "target": {"@type": "EntryPoint", "urlTemplate": BASE_URL + "/search/?q={search_term_string}"}, "query-input": "required name=search_term_string"}}]
    write("/", page(f"{SITE_NAME}｜今日の競馬AI予想（JRA・地方 全レース）と回収率", body, "/",
                    desc=(f"AIが中央競馬・地方競馬の全レースを毎日予想。今日の予想と、外れも含めた全成績を公開している。{roi_phrase(t, tn_)}。"
                          "重賞の全頭診断と過去20年のデータ、G1の特集、競馬場ごとの傾向、初心者向けの用語集とコラムもある。"),
                    head_extra="".join(jsonld(x) for x in site_ld),
                    og_image=f"/og/{main_d}/day.jpg" if main_d and (OUT / "og" / main_d / "day.jpg").exists() else "/og/default.jpg"))
    write("/results/", results_page(led, venue_of_race))
    write("/ippen/", ippen_page(by_date))
    # 戦略別回収率
    sg = strategy.collect(by_date, STATS_FROM)
    s_body, s_rank = strategy.render(sg, esc, roi_txt, f"{int(STATS_FROM[4:6])}月{int(STATS_FROM[6:8])}日", fmt_date(max(by_date)) if by_date else "")
    s_best = f"回収率が最も高い買い方は「{s_rank[0][0]}」の{s_rank[0][1]:.1f}%（{s_rank[0][2]}レース）。" if s_rank else ""
    s_body += baseline_section(by_date)
    write("/strategy/", page(f"買い方別の回収率：◎単勝だけ・自信度別・期待値別で比べる | {SITE_NAME}",
                             f"<p class='crumb'><a href='/'>トップ</a> › <a href='/results/'>成績</a> › 買い方別</p><h1>買い方別の回収率</h1>{banner('strategy')}" + s_body
                             + "<p class='notice'><a href='/keisan/sim/'>競馬場・自信度・オッズなどの条件を自分で選んで計算する（回収率シミュレーター） →</a></p>"
                             + "<p class='meta'>全体の成績は<a href='/results/'>成績ページ</a>、券種の説明は<a href='/column/baken-shurui/'>コラム</a>へ。</p>",
                             "/strategy/", desc=f"同じAI予想でも買い方で回収率はどう変わるか。◎の単勝だけ、自信度別、期待値別、人気別、券種別の回収率を全レースの実データで比較。{s_best}"))
    lastmod.update(venue_pages(by_date, led, venue_of_race))
    lastmod.update(win5_page(by_date))
    import sys as _sys
    weekly.prepare(_sys.modules[__name__], by_date, today)
    LINK_HORSES.update(horses.extra_names())  # G1の出走予定馬（JRAの馬ページの情報がある馬）にもページを作り、出走予定馬の表からリンクする
    lastmod.update(extra.build_pages(_sys.modules[__name__], by_date, today))
    lastmod.update(review.build_pages(_sys.modules[__name__], by_date, today))
    lastmod.update(horses.build_pages(_sys.modules[__name__], by_date, today))
    lastmod.update(monthly.build_pages(_sys.modules[__name__], by_date, led, venue_of_race, today))
    write("/days/", days_page(day_rows, day_money))  # 月次レポートへのリンクを付けるので、月次の後に作る
    lastmod["/days/"] = today_iso_
    FEED_EXTRA[:] = [(k, "重賞回顧 " + k.split("/")[2]) for k in lastmod if k.startswith("/review/2")][:3] + \
                    [(k, "月次レポート " + k.split("/")[2]) for k in lastmod if k.startswith("/monthly/2")][:2]
    # 検索索引（馬名・レース名・重賞名 → ページ）。小さく保つため、馬は最新1件のレースページへ
    idx: dict[str, list] = {}
    RECENT_NAMED = (datetime.strptime(TODAY or max(by_date), "%Y%m%d") - timedelta(days=30)).strftime("%Y%m%d") if by_date else ""
    NAMED_RACE = re.compile(r"(ステークス|Ｓ|S|賞|特別|カップ|杯|記念|ハンデ|オープン|ジャンプ|ダービー|オークス|マイル|スプリント|チャレンジ)")
    CLASS_ONLY = re.compile(r"^(\d歳.*|.*クラス|新馬|未勝利|[A-C]\d.*|.*選抜.*|一般.*)$")
    for d in sorted(by_date):  # 古い順に回して最新で上書き
        for p_ in by_date[d]:
            for e in p_.get("horses", []):
                nm = extra.nfkc(e.get("name") or "").replace(" ", "")
                if nm:
                    hp = OUT / "horse" / extra.short_id(nm) / "index.html"
                    idx[nm] = ["馬", f"/horse/{extra.short_id(nm)}/" if hp.exists() else race_path(d, p_), f"{md(d)} {VENUE_NAME.get(venue_of(p_), venue_of(p_))}{race_no(p_)}R"]
            rn = extra.nfkc(p_.get("race_name") or p_["_race"].get("race_name") or "").strip()
            if rn and extra.grade_of(p_["_race"], rn):
                cn = extra.clean_name(rn)
                idx[cn] = ["重賞", f"/graded/{extra.graded_slug(rn, VENUE_SLUG.get(venue_of(p_), 'venue'))}/", f"{md(d)} {VENUE_NAME.get(venue_of(p_), venue_of(p_))}"]
            elif rn and d >= RECENT_NAMED and NAMED_RACE.search(rn) and not CLASS_ONLY.search(extra.clean_name(rn)):
                # 重賞以外でも、固有の名前があるレース（〇〇ステークス・〇〇賞など）は直近30日分をレースページへ（点検 T12）
                nm_ = re.sub(r"\s*(?:[A-C]\d[A-Za-z0-9\-一二三四五六七八九十]*|競走)$", "", extra.clean_name(rn)).strip()
                idx[nm_ or extra.clean_name(rn)] = ["レース", race_path(d, p_), f"{md(d)} {VENUE_NAME.get(venue_of(p_), venue_of(p_))}{race_no(p_)}R"]
    for v, slug in VENUE_SLUG.items():
        if (OUT / "venue" / slug / "index.html").exists():
            idx[VENUE_NAME.get(v, v) + "競馬"] = ["競馬場", f"/venue/{slug}/", ""]
    for d, ps in by_date.items():
        fins = {}
        for p_ in ps:
            if p_.get("_result"):
                nums = [h["number"] for h in p_["_race"].get("horses", []) if h.get("number") is not None]
                fins[race_path(d, p_)] = {**versus.race_result(p_["_result"], nums),
                                          "ai": p_.get("marks", {}).get("◎"), "label": race_label(p_)}
        (OUT / "vsdata").mkdir(exist_ok=True)
        (OUT / "vsdata" / f"{d}.json").write_text(json.dumps(fins, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # 圧縮した形：{"r":[[path,label],...],"e":[[name,type,rIndex],...]}
    paths: dict[tuple, int] = {}
    ents = []
    for k, (typ, path_, lab) in idx.items():
        key = (path_, lab)
        if key not in paths:
            paths[key] = len(paths)
        ents.append([k, typ, paths[key]])
    (OUT / "search.json").write_text(json.dumps({"r": [list(k) for k in paths], "e": ents}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    write("/search/", page(f"検索 | {SITE_NAME}", "<p class='crumb'><a href='/'>トップ</a> › 検索</p><h1>検索</h1>" + banner("search") + "<p class='meta'>馬名・レース名（重賞と、直近30日の名前のあるレース）・競馬場名で探せる。</p><div id='sr'></div>", "/search/", noindex=True))
    write("/me/", page(f"お気に入りとあなたの成績 | {SITE_NAME}",
                       "<p class='crumb'><a href='/'>トップ</a> › あなたの成績</p><h1>お気に入りとあなたの成績</h1>" + banner("mine") +
                       "<section class='card' id='fav'><h2>お気に入りのレース</h2><div id='favlist'></div><p class='meta'>いまお使いのブラウザにだけ保存されます。</p></section><h2>AI vs あなた</h2>" +
                       "<p class='answer'>各レースページの「AI vs あなた」で選んだ◎の成績。記録は、いまお使いのブラウザに保存される。月間ランキングに参加している場合は、選んだ◎がランキングの集計のためにCloudflare社のサーバーにも記録される。</p>"
                       "<div id='me'><p class='meta'>読み込み中…</p></div>"
                       + ("<p class='notice'><a href='/vs/'>月間ランキングに参加する（名前を決めるだけ・無料）→</a>　<a href='/vs/guide/'>遊び方</a></p>" if LEAGUE_URL and VS_PUBLIC else "") +
                       "<p class='meta'>勝敗は「あなたの◎の着順」と「AIの◎の着順」を比べて決める。同着は引き分け。結果がまだ出ていないレースは数えない。</p>", "/me/", noindex=True))
    write("/glossary/", glossary_page())
    try:  # 用語のページに足す「実際のレースの数字」を数える。数えられなくても、用語のページは説明だけで出す
        glossdata.prepare(_sys.modules[__name__], by_date, sg, weekly._K)
    except Exception as e:  # noqa: BLE001
        print("glossdata: 集計に失敗", repr(e))
        glossdata._B = None
    BING_ONLY.update(glossary_term_pages())  # 1語ずつのページは Google にだけ載せない（2026-12-11〜）。Bing などには今までどおり知らせる
    lastmod.update(keisan.build_pages(_sys.modules[__name__], by_date))  # 馬券の計算ツール（点数・合成オッズ・期待値・シミュレーター・収支・税金）
    _vb = defaultdict(lambda: [0, 0, 0])
    for r in led:
        v = venue_of_race.get(r["race_id"], "")
        if v:
            _vb[v][0] += int(r["stake"]); _vb[v][1] += int(r["return"]); _vb[v][2] += 1
    _wv = min(((v, x) for v, x in _vb.items() if x[2] >= 20), key=lambda kv: kv[1][1] / kv[1][0], default=None)
    if FURUSATO.get("items"):
        write("/furusato/", furusato_page())
    _meiba_mod = meiba_pages() if MEIBA.get("items") else {}
    write("/limits/", limits_page(t, (VENUE_NAME.get(_wv[0], _wv[0]), roi_txt(_wv[1][0], _wv[1][1])) if _wv else None, JROWS))
    TROWS = tokui_rows(by_date)
    if TROWS:
        write("/tokui/", tokui_page(TROWS))
    write("/changelog/", changelog_page())
    write("/contact/", page(f"お問い合わせ | {SITE_NAME}", f"<p class='crumb'><a href='/'>トップ</a> › お問い合わせ</p>" + with_banner(CONTACT), "/contact/",
                            desc="競馬全頭ログへのお問い合わせフォーム。予想やデータについてのご意見、不具合の報告、広告掲載・取材のご相談。"))
    write("/contact/thanks/", page(f"送信しました | {SITE_NAME}", THANKS, "/contact/thanks/", noindex=True))
    write("/about/", page(f"予想の方法とよくある質問 | {SITE_NAME}", with_banner(ABOUT), "/about/", head_extra=jsonld(FAQ_LD),
                          desc="競馬全頭ログの予想の作り方（評価の5軸・印・自信度・買い目）と、回収率の計算方法。"))
    write("/operator/", page(f"運営者情報 | {SITE_NAME}", with_banner(OPERATOR), "/operator/", desc=f"{SITE_NAME}の運営者情報。個人で運営しているAI競馬予想サイトで、運営者がサイトを始めた理由、AI（Claude）による予想の作り方、連絡先・SNS・運営の支援をまとめている。"))
    write("/privacy/", page(f"プライバシーポリシー | {SITE_NAME}", PRIVACY, "/privacy/", desc=f"{SITE_NAME}のプライバシーポリシー。アクセス解析・広告（Google AdSense）・アフィリエイト・お問い合わせ・全頭くんへの質問で扱う情報と、その使い方。Cookieの使い方と、アクセス解析やパーソナライズ広告を止める方法も載せている。"))
    today_iso = now.strftime("%Y-%m-%d")
    column.HORSE_NAMES = LINK_HORSES
    column.SITE_RECORD = site_record_html(t, led, fmt_date(max(r["date"] for r in led)) if led else "")
    column.EXTRA_VARS = jitsuryoku.column_vars([r for r in JROWS if r["d"] >= HONMEI_FROM], JROWS, HONMEI_FROM)
    lastmod.update(column.build(write, page, jsonld, BASE_URL, SITE_NAME, STATS_FROM, today_iso))
    lastmod.update(weekly.build_page(by_date))
    if LEAGUE_URL:  # 「AI vs あなた」月間ランキング（一般公開までは noindex・ナビに載せない）
        versus.build(write, page, OUT, LEAGUE_URL, SITE_NAME, VS_PUBLIC, jsonld=jsonld, zk_art=zk_art, base_url=BASE_URL)
        _days, _ai = versus.game_data(
            by_date, race_path, race_label,
            lambda d_, p_: (d_ + p_["_race"]["post_time"].replace(":", "")) if re.fullmatch(r"\d{2}:\d{2}", str(p_["_race"].get("post_time") or "")) else "",
            lambda p_: sorted(h.get("number") for h in (p_["_race"].get("horses") or []) if isinstance(h.get("number"), int)))
        versus.write_game_data(OUT, _days, _ai)
        if VS_PUBLIC:
            lastmod["/vs/"] = today_iso
            lastmod["/vs/guide/"] = today_iso
        if LEAGUE_OWNERS:
            league.build(write, page, OUT, LEAGUE_URL, SITE_NAME)
    for old, new in (("/graded/kyoto-5c5158c3/", "/graded/kyoto-jump-stakes/"), ("/column/kyoto-5c5158c3-2026/", "/column/kyoto-jump-stakes-2026/")):
        write(old, redirect_page(new))  # 重賞ページの名前を付け直した分
    # 名前に「重賞」の文字があるだけで重賞扱いになっていたレース（準重賞・「重賞開催日は…」という名前の条件戦）の重賞ページは、レースのページへ移す
    for old, new in (("/graded/funabashi-d11f4652/", "/2026/11/03/funabashi/11r/"), ("/graded/kasamatsu-f1bb69d9/", "/2026/11/05/kasamatsu/06r/"),
                     ("/graded/kasamatsu-f9df2766/", "/2026/11/19/kasamatsu/06r/"), ("/graded/ooi-113b42bf/", "/2026/11/19/ooi/11r/")):
        if not (OUT / old.strip("/") / "index.html").exists() and (OUT / new.strip("/") / "index.html").exists():
            write(old, redirect_page(new))
    _cs = {c["slug"] for c in column.columns() if not c["draft"]}
    # ばんえい菊花賞の診断記事は、中央の菊花賞と同じ記事名（kikka-sho-2026）で作られていた。記事名を直し、古いURLから移す
    if "kikka-sho-2026" not in _cs and "banei-kikka-sho-2026" in _cs:
        write("/column/kikka-sho-2026/", redirect_page("/column/banei-kikka-sho-2026/"))
    # G1の特集のうち、過去20年の記事と題材が重なる10年版（結果一覧・人気と枠順・年齢と騎手）は、20年の記事へ移す
    for old, new in SUPERSEDED.items():
        if old not in _cs and new in _cs:
            write(f"/column/{old}/", redirect_page(f"/column/{new}/"))
    for sl in _cs:  # 重賞の結果一覧は、20年分にしたときに記事名を変えた（古いURLから移す）
        if sl.endswith("-kako-kekka") and sl[:-11] + "-kako10nen" not in _cs:
            write(f"/column/{sl[:-11]}-kako10nen/", redirect_page(f"/column/{sl}/"))
    # 公開した最初のころのURL（results.html・about.html）。転送だけのページにすると、/results・/about（末尾の / なし）で
    # 空のページが返る（GitHub Pages が 〇〇.html を先に返す）ので、いまのページと同じ中身を置く（2026-12-07〜）
    for old, new in (("results.html", "/results/"), ("about.html", "/about/")):
        if not sitekit.copy_page(OUT, new, old):
            (OUT / old).write_text(redirect_page(new), encoding="utf-8")
    social_page()
    write("/404.html", page(f"ページが見つかりません | {SITE_NAME}",
                            "<h1>ページが見つかりません</h1>" + zk_art("lost", "<p class='answer'>URLが変わったか、削除された可能性がある。上の虫めがねの印を押すと、馬名やレース名で探せる。</p>") +
                            "<ul><li><a href='/'>今日の予想</a></li><li><a href='/graded/'>重賞</a></li><li><a href='/results/'>成績</a></li><li><a href='/venue/'>競馬場別</a></li><li><a href='/column/'>コラム</a></li></ul>",
                            "/404.html", noindex=True))
    items = []
    for d, n, roi in day_rows[:30]:
        items.append(f"<item><title>{esc(fmt_date(d))}の競馬AI予想（{n}レース・回収率{esc(roi)}）</title>"
                     f"<link>{BASE_URL}{day_path(d)}</link><guid>{BASE_URL}{day_path(d)}</guid>"
                     f"<pubDate>{datetime.strptime(d, '%Y%m%d').replace(tzinfo=JST, hour=9).strftime('%a, %d %b %Y %H:%M:%S %z')}</pubDate>"
                     f"<description>{esc(fmt_date(d))}の中央・地方全{n}レースのAI予想と結果。当日回収率{esc(roi)}。</description></item>")
    for path_, title_ in [(x, y) for x, y in FEED_EXTRA][:10]:
        items.append(f"<item><title>{esc(title_)}</title><link>{BASE_URL}{path_}</link><guid>{BASE_URL}{path_}</guid>"
                     f"<pubDate>{now.strftime('%a, %d %b %Y %H:%M:%S %z')}</pubDate><description>{esc(title_)}</description></item>")
    # コラム（新しく書いた・書き直した順に15本）。Google に載せないデータ記事は入れない（2026-11-26〜）
    try:
        _fc = [c for c in column.columns() if f"/column/{c['slug']}/" not in NOINDEX_PAGES]
    except Exception:  # noqa: BLE001
        _fc = []
    _fdesc = {f"/column/{c['slug']}/": c.get("description") or c["title"] for c in _fc}
    for path_, title_, day_ in sitekit.column_feed(_fc):
        try:
            pub = datetime.strptime(day_[:10], "%Y-%m-%d").replace(tzinfo=JST, hour=9)
        except ValueError:
            continue
        items.append(f"<item><title>{esc(title_)}</title><link>{BASE_URL}{path_}</link><guid>{BASE_URL}{path_}</guid>"
                     f"<pubDate>{pub.strftime('%a, %d %b %Y %H:%M:%S %z')}</pubDate><description>{esc(_fdesc.get(path_, title_))}</description></item>")
    (OUT / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
        f"<title>{SITE_NAME}</title><link>{BASE_URL}/</link><description>{SITE_SUB}</description><language>ja</language>"
        + "".join(items) + "</channel></rss>\n", encoding="utf-8")
    k = Path(__file__).resolve().parent / "indexnow_key.txt"
    if k.exists():
        (OUT / f"{k.read_text().strip()}.txt").write_text(k.read_text().strip(), encoding="utf-8")
    (OUT / "data").mkdir(exist_ok=True)
    if (ROOT / "results_ledger.csv").exists():
        shutil.copy(ROOT / "results_ledger.csv", OUT / "data" / "results_ledger.csv")
    (OUT / "CNAME").write_text(DOMAIN + "\n", encoding="utf-8")
    try:
        import imgutil
        imgutil.prune()  # 使われなくなった画像の作り置きを消す
    except Exception:  # noqa: BLE001
        pass
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n"  # 公開前のランキングは各ページの noindex で検索から外す（robots.txt で拒否すると noindex を読めない。点検 T31）
                                    + f"Sitemap: {BASE_URL}/sitemap.xml\n", encoding="utf-8")
    # AI検索向けの案内：主なページに加えて、特集（G1ごと）とデータ記事（G1の記録・今年の振り返り・競走馬のデータ）も載せる
    try:
        _cols = [c for c in column.columns() if not c["draft"]]
    except Exception:  # noqa: BLE001
        _cols = []
    # 特集は、コラムの一覧と同じ順（これから行われるレース → 記録集 → 終わったレース）で、入口の記事（order 1）へ直接リンクする。
    # 以前は /column/#シリーズ名 の一覧の見出しを指していて、AIの回答から来てもまた一覧で探す必要があった（2026-12-20〜）。
    # まとめて出す特集（2027年のG1・G2/G3の特集まとめ）は、近いレースの特集まとめを5本ずつ
    try:
        _secs = column.index_sections(_cols, today_iso.replace("-", ""))
    except Exception:  # noqa: BLE001
        _secs = []
    _feat = ""
    for sid, head, note, feats in _secs:
        if not feats:
            continue
        if sid in column.FEATURE_GROUP:
            _feat += f"- {head}：{note}\n" + "".join(f"  - [{c['title']}]({BASE_URL}/column/{c['slug']}/)\n" for c in feats[:5])
        else:
            _feat += f"- [{head}]({BASE_URL}/column/{feats[0]['slug']}/)：{note}\n"
    _data = "".join(f"- [{c['title']}]({BASE_URL}/column/{c['slug']}/)\n" for c in _cols if c.get("series") in ("g1kiroku", "year2026", "g1nen", "umadata"))
    _more = (f"\n## 調べもの\n\n- [競馬用語集]({BASE_URL}/glossary/)：馬券・レース・展開の言葉の意味\n- [競馬場ガイド]({BASE_URL}/venue/)：中央・地方の競馬場ごとのAI予想の成績と当日の傾向\n"
             f"- [コース別のデータ]({BASE_URL}/course/)\n- [騎手別のデータ]({BASE_URL}/jockey/)\n- [AI予想の実力と限界]({BASE_URL}/limits/)：◎と1番人気の比較・見送りにしたレース・苦手なレースの種類\n"
             + (f"- [AIの得意・不得意]({BASE_URL}/tokui/)：競馬場・芝とダート・距離・頭数・人気・馬場ごとの◎の1着率・3着以内率と、単勝・複勝を100円ずつ買ったときの戻り\n" if TROWS else "") +
             f"- [馬券の計算ツール]({BASE_URL}/keisan/)：点数計算・合成オッズ・期待値・AI予想の回収率シミュレーター・収支ノート・競馬の税金（一時所得）の目安\n"
             + (f"\n## 特集\n\n{_feat}" if _feat else "") + (f"\n## データ記事\n\n{_data}" if _data else ""))
    (OUT / "llms.txt").write_text(
        f"# {SITE_NAME}\n\n> AI（Claude）が日本の競馬（JRA・地方）の全レースを毎日予想し、外れも含めた全予想の回収率を公開するサイト。\n\n"
        f"最終更新：{today_iso}（毎日自動で更新）。予想・成績の数字は、すべての買い目を1点100円ずつ買ったとして計算し、外れも含む。\n\n"
        f"- [今日の予想]({BASE_URL}/)\n- [今週末の競馬まとめ]({BASE_URL}/weekend/)：今週の重賞とAI予想の公開状況・G1特集・この1週間の重賞の結果（毎週更新）\n"
        f"- [重賞のAI予想一覧]({BASE_URL}/graded/)\n- [成績・回収率]({BASE_URL}/results/)：{roi_phrase(t, tn_)}（全期間{t['n']}レース）\n"
        f"- [買い方別の回収率]({BASE_URL}/strategy/)\n- [重賞回顧]({BASE_URL}/review/)\n- [馬別のAI評価履歴]({BASE_URL}/horse/)\n- [予想の方法]({BASE_URL}/about/)\n" + (f"- [初心者向けコラム]({BASE_URL}/column/)：馬券の種類・回収率・人気と勝率などを実データで解説\n" if HAS_COLUMN else "") + f"- [全予想の記録CSV]({REPO}/blob/main/results_ledger.csv)\n"
        + _more, encoding="utf-8")
    fixed = {"/": today_iso, "/results/": today_iso, "/strategy/": today_iso, "/ippen/": today_iso, "/about/": None, "/contact/": None, "/glossary/": None, "/limits/": today_iso, **({"/tokui/": today_iso} if TROWS else {}), **({"/furusato/": FURUSATO.get("checked")} if FURUSATO.get("items") else {}), "/changelog/": today_iso, "/operator/": None, "/privacy/": None}
    BING_ONLY.update(_meiba_mod)  # 名馬のページは Google にだけ載せない（2026-12-11〜）。Bing などには今までどおり知らせる
    # 更新日は今日より先にしない（前の日に予想を出すレースや、その馬・コースのページはレースの日付が入り、未来の日付になっていた）
    sm = "".join(f"<url><loc>{BASE_URL}{u}</loc>{f'<lastmod>{min(m, today_iso)}</lastmod>' if m else ''}</url>"
                 for u, m in list(fixed.items()) + sorted(lastmod.items(), reverse=True))
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + sm + "</urlset>\n", encoding="utf-8")
    # Google にだけ載せない設定へ変わったページの一覧。Search Console の「サイトマップ」から送り、早めに見直してもらう。
    # Bing には知らせたくないので robots.txt には書かない（Bing などには今までどおり見えるページ）
    (OUT / "sitemap-noindex.xml").write_text(sitekit.noindex_sitemap(NOINDEX_PAGES, BASE_URL, today_iso), encoding="utf-8")
    # 消したページの一覧（data/removed_urls.json）。これも Search Console から送り、Google に早く 404 を見てもらう（2026-12-11〜）。
    # Bing には消したときに IndexNow で知らせてあるので robots.txt には書かない。またできたページは入れない
    _removed = (load_json(ROOT / "data" / "removed_urls.json") or {}).get("removed") or {}
    (OUT / "sitemap-removed.xml").write_text(
        sitekit.removed_sitemap(_removed, lambda u: (OUT / u.lstrip("/") / "index.html").exists(), BASE_URL, today_iso), encoding="utf-8")
    # Bingなどへの更新のお知らせ（IndexNow）用：ページごとの「いまの状態」（更新日＋印）の一覧。
    # site/indexnow.py が公開中の一覧と比べ、新しいページ・状態が変わったページだけを送る（同じページの送り直しをやめる）。
    # Googleにだけ載せないページのうち、G2・G3の重賞データ記事は Bing には知らせる（column.BING_EXTRA）
    # Google にだけ載せないページのうち、外す前にサイトマップにあったもの（BING_ONLY）も、同じ値で入れる（2026-12-11〜）
    state = {u: (min(m, today_iso) if m else "-") + INDEXNOW_SUFFIX.get(u, "")
             for u, m in list(BING_ONLY.items()) + list(fixed.items()) + list(lastmod.items())}
    state.update({u: min(m, today_iso) for u, m in getattr(column, "BING_EXTRA", {}).items() if u not in state})
    (OUT / "indexnow-state.json").write_text(json.dumps(state, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    # サイト全体の大きさとファイル数（GitHub Pages の上限は1GB）。毎日の見張り（.github/workflows/size.yml）が公開中のこれを読む。必ず最後に書く
    stats = sitekit.dir_stats(OUT)
    (OUT / "build-stats.json").write_text(json.dumps({**stats, "built": BUILT_ISO}), encoding="utf-8")
    print(f"built {len(dates)} days into {OUT}（{stats['bytes'] / 1e6:,.0f}MB・{stats['files']:,}ファイル）")


if __name__ == "__main__":
    build()
