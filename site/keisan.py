"""馬券の計算ページ：点数計算（/keisan/tensu/）と合成オッズ（/keisan/odds/）。

計算はブラウザの site/keisan.js がする（テストは tests/keisan.test.js）。ページに文字で置く早見表は site/sitekit.py の
box_points・nagashi_points・synthetic_odds で作る（テストは tests/test_keisan.py）。両方とも同じ式。
2026-12-04 追加（競合のサイトとの比較で、計算の道具が無かったため。docs/superpowers/specs/2026-12-04-competitor-gap-design.md）。
"""
from __future__ import annotations

import sitekit

UPDATED = "2026-12-04"  # ページの中身（説明・早見表）を変えたら更新する
TENSU, ODDS = "/keisan/tensu/", "/keisan/odds/"

# 用語のページから計算へ（#の後ろは、開いたときに選んでおく買い方。keisan.js の PRESET と同じ名前）
GLOSS_LINK = {
    "box": (TENSU + "#box", "ボックスの点数を計算する"),
    "nagashi": (TENSU + "#nagashi", "流しの点数を計算する"),
    "formation": (TENSU + "#formation", "フォーメーションの点数を計算する"),
    "multi": (TENSU + "#multi", "マルチの点数を計算する"),
    "odds": (ODDS, "合成オッズと、払戻をそろえる買い方を計算する"),
}

CSS = (
    ".calc [hidden]{display:none!important}"  # 下の display の指定が hidden より強いため
    ".calc .calc-f{display:flex;flex-wrap:wrap;gap:10px 16px;margin:10px 0;align-items:flex-end}"
    ".calc label{display:grid;gap:4px;font-size:13px;font-weight:700}"
    ".calc label>span{display:flex;align-items:center;gap:4px;font-weight:400}"
    ".calc input,.calc select,.calc textarea{font:inherit;font-weight:400;font-size:16px;padding:6px 8px;border:1px solid var(--line);border-radius:2px;background:var(--panel);color:var(--fg)}"
    ".calc input[type=number]{width:5.5em}.calc label.wide{flex:1 1 220px}.calc textarea{width:100%;resize:vertical}"
    ".calc input[name^=c]{width:11em}.calc label.chk{display:flex;align-items:center;gap:6px;padding-bottom:6px}"
    ".calc label.chk input{width:20px;height:20px}"
    ".calc-out{margin:12px 0 0;padding:10px 12px;background:var(--acc-soft);border-left:4px solid var(--acc)}"
    ".calc-out b{font-size:22px;margin-right:8px}.calc-out small{display:block;color:var(--mut);font-size:12px;margin-top:2px}"
    ".calc-out p{margin:0 0 6px}.calc-out table{margin:6px 0}.calc-out tr.tg td{color:var(--hit);font-weight:700}"
    ".hy td,.hy th{text-align:right}.hy th:first-child,.hy thead th{text-align:left}"
)


def _pts(x: int) -> str:
    return f"{x:,}点" if x else "-"


def box_table() -> str:
    kinds = (("馬連・ワイド", "馬連"), ("馬単", "馬単"), ("3連複", "3連複"), ("3連単", "3連単"))
    head = "".join(f"<th>{t}</th>" for t, _ in kinds)
    trs = "".join(f"<tr><th scope='row'>{n}頭</th>" + "".join(f"<td>{_pts(sitekit.box_points(k, n))}</td>" for _, k in kinds) + "</tr>"
                  for n in range(2, 19))
    return f"<div class='scroll'><table class='hy'><thead><tr><th>選ぶ頭数</th>{head}</tr></thead><tbody>{trs}</tbody></table></div>"


def nagashi_tables() -> str:
    two = (("馬連・ワイド", "馬連", 1, False), ("馬単（1着固定）", "馬単", 1, False), ("馬単マルチ", "馬単", 1, True))
    three = (("3連複 軸1頭", "3連複", 1, False), ("3連複 軸2頭", "3連複", 2, False),
             ("3連単 軸1頭（1着固定）", "3連単", 1, False), ("3連単 軸1頭マルチ", "3連単", 1, True),
             ("3連単 軸2頭（1・2着固定）", "3連単", 2, False), ("3連単 軸2頭マルチ", "3連単", 2, True))

    def table(cols) -> str:
        head = "".join(f"<th>{t}</th>" for t, *_ in cols)
        trs = "".join(f"<tr><th scope='row'>{m}頭</th>" + "".join(f"<td>{_pts(sitekit.nagashi_points(k, a, m, mu))}</td>" for _, k, a, mu in cols) + "</tr>"
                      for m in range(1, 13))
        return f"<div class='scroll'><table class='hy'><thead><tr><th>相手</th>{head}</tr></thead><tbody>{trs}</tbody></table></div>"

    return "<h3>馬連・ワイド・馬単</h3>" + table(two) + "<h3>3連複・3連単</h3>" + table(three)


def tensu_faq() -> list[tuple[str, str]]:
    b, n = sitekit.box_points, sitekit.nagashi_points
    return [
        ("3連単のボックスは何点になる？",
         f"選んだ頭数をnとすると、n×(n−1)×(n−2)点。4頭で{b('3連単', 4)}点、5頭で{b('3連単', 5)}点、6頭で{b('3連単', 6)}点。"
         f"1点100円なら5頭で{b('3連単', 5) * 100:,}円。"),
        ("3連複のボックスは何点になる？",
         f"選んだ頭数から3頭を選ぶ組み合わせの数。4頭で{b('3連複', 4)}点、5頭で{b('3連複', 5)}点、6頭で{b('3連複', 6)}点、7頭で{b('3連複', 7)}点。"),
        ("3連単の1頭軸マルチは何点になる？",
         f"相手の頭数をmとすると、m×(m−1)×3点。相手5頭で{n('3連単', 1, 5, True)}点、6頭で{n('3連単', 1, 6, True)}点。"
         f"軸の馬を1着に固定する流し（相手5頭で{n('3連単', 1, 5)}点）の3倍になる。"),
        ("3連複の軸1頭流しと軸2頭流しは何点になる？",
         f"軸1頭は、相手から2頭を選ぶので m×(m−1)÷2点（相手5頭で{n('3連複', 1, 5)}点）。軸2頭は、相手の頭数と同じ点数（相手5頭で{n('3連複', 2, 5)}点）。"),
        ("フォーメーションの点数はどう数える？",
         "列ごとに選んだ馬から1頭ずつ選んでできる組み合わせを数える。同じ馬が2回入る組み合わせは買えないので数えない。"
         "3連複・馬連・ワイドは、並び順が違うだけの組み合わせを1点にまとめる。"),
        ("WIN5の点数は？", f"5レースそれぞれで選んだ頭数のかけ算。全部2頭ずつなら2×2×2×2×2＝{sitekit.win5_points(2)}点（{sitekit.win5_points(2) * 100:,}円）。"),
    ]


def odds_examples() -> str:
    ex = [(2.0, 2.0), (3.0, 6.0), (4.0, 6.0, 12.0), (5.0, 5.0, 10.0, 10.0), (3.5, 5.2, 8.0)]
    trs = "".join(f"<tr><td>{'・'.join(f'{o:.1f}倍' for o in x)}</td><td>{sitekit.synthetic_odds(list(x)):.2f}倍</td></tr>" for x in ex)
    return f"<div class='scroll'><table class='hy'><thead><tr><th>買う組み合わせのオッズ</th><th>合成オッズ</th></tr></thead><tbody>{trs}</tbody></table></div>"


ODDS_FAQ = [
    ("合成オッズとは？", "いくつかの組み合わせをまとめて買ったとき、全体で何倍の馬券と同じになるかを表す数字。"
                       "払戻がそろうように買えば、どれが当たっても、使ったお金のおよそ合成オッズ倍が戻る。"),
    ("合成オッズの計算方法は？", "1 ÷（1/オッズ ＋ 1/オッズ ＋ …）。たとえば3.0倍と6.0倍なら、1 ÷（1/3 ＋ 1/6）＝2.0倍になる。"),
    ("合成オッズが1倍を下回るとどうなる？", "どれが当たっても、払戻が使ったお金より少なくなる（トリガミ）。点数を増やすほど当たりやすくはなるが、合成オッズは下がっていく。"),
    ("払戻をそろえる買い方とは？", "オッズの低い組み合わせに多く、高い組み合わせに少なく買って、どれが当たっても払戻がほぼ同じになるようにする買い方。"
                              "金額はオッズの逆数の割合で分ける。馬券は100円単位なので、払戻は完全にはそろわない。"),
    ("オッズが変わったらどうする？", "オッズは発売の締め切りまで変わる。この計算は入れたオッズのままなので、買う直前のオッズで計算し直してほしい。"),
]


def _ld(B, path: str, name: str, faq: list[tuple[str, str]]) -> str:
    crumb = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": B.SITE_NAME, "item": B.BASE_URL + "/"},
        {"@type": "ListItem", "position": 2, "name": name, "item": B.BASE_URL + path}]}
    return B.jsonld(crumb) + B.jsonld(sitekit.faq_ld(faq))


def _script(B) -> str:
    return f"<script src='/keisan.js?v={B.KEISAN_V}' defer></script>"


def tensu_page(B) -> str:
    win5 = "".join(f"<label>{i}レース目<span><input name='w{i}' type='number' min='1' max='18' value='2' inputmode='numeric'>頭</span></label>" for i in range(1, 6))
    tool = (
        "<section class='card calc' id='tensu-tool'><h2>点数と金額を計算する</h2>"
        "<div class='calc-f'>"
        "<label>券種<select name='kind'><option>馬連</option><option>ワイド</option><option>馬単</option><option>3連複</option>"
        "<option selected>3連単</option><option>WIN5</option></select></label>"
        "<label data-nowin5>買い方<select name='how'><option value='box' selected>ボックス</option><option value='nagashi'>流し</option>"
        "<option value='formation'>フォーメーション</option></select></label>"
        "<label>1点の金額<span><input name='unit' type='number' min='100' step='100' value='100' inputmode='numeric'>円</span></label></div>"
        "<div class='calc-f' data-how='box'><label>選ぶ頭数<span><input name='box_n' type='number' min='1' max='18' value='5' inputmode='numeric'>頭</span></label></div>"
        "<div class='calc-f' data-how='nagashi' hidden><label>軸<select name='axis'><option value='1'>1頭</option><option value='2' data-axis2>2頭</option></select></label>"
        "<label>相手<span><input name='m' type='number' min='1' max='17' value='5' inputmode='numeric'>頭</span></label>"
        "<label class='chk' data-multi><input name='multi' type='checkbox'>マルチ</label></div>"
        "<div class='calc-f' data-how='formation' hidden><label>1列目<input name='c1' value='1,2' inputmode='numeric'></label>"
        "<label>2列目<input name='c2' value='1,2,3,4' inputmode='numeric'></label>"
        "<label data-col3>3列目<input name='c3' value='1,2,3,4,5,6' inputmode='numeric'></label>"
        "<p class='meta'>馬番を「,」か空白で区切って入れる。馬単・3連単は、1列目が1着、2列目が2着、3列目が3着。</p></div>"
        f"<div class='calc-f' data-how='win5' hidden>{win5}</div>"
        "<div class='calc-out' aria-live='polite'><noscript>計算にはJavaScriptを使う。下の早見表は、そのまま読める。</noscript></div>"
        "<p class='meta'>入れた数字はこのブラウザの中だけで計算し、どこにも送らない。</p></section>")
    how = (
        "<section class='card'><h2>買い方の違いと点数の数え方</h2>"
        "<h3><a href='/glossary/box/'>ボックス</a></h3><p>選んだ馬の、すべての組み合わせを買う。3連単は n×(n−1)×(n−2)点、3連複は n×(n−1)×(n−2)÷6点（nは選んだ頭数）。"
        "頭数が増えると点数は一気に増える（3連単は5頭で60点、7頭で210点）。</p>"
        "<h3><a href='/glossary/nagashi/'>流し</a>と<a href='/glossary/multi/'>マルチ</a></h3><p>軸に決めた馬と、相手に選んだ馬を組み合わせる。3連単の軸1頭（1着固定）は m×(m−1)点（mは相手の頭数）。"
        "2着固定・3着固定も同じ点数。マルチは、軸の馬が何着に来ても当たるように着順を入れ替えた分も買う買い方で、軸1頭は3倍、軸2頭は6倍の点数になる。</p>"
        "<h3><a href='/glossary/formation/'>フォーメーション</a></h3><p>1着・2着・3着の候補を列ごとに選び、1頭ずつ組み合わせる。同じ馬が2回入る組み合わせは買えないので点数に入らない。"
        "ボックスより点数をしぼれる。</p>"
        "<h3><a href='/glossary/win5/'>WIN5</a></h3><p>指定された5レースの1着をすべて当てる馬券。点数は、5レースそれぞれで選んだ頭数のかけ算。</p></section>")
    body = (
        "<p class='crumb'><a href='/'>トップ</a> › 点数計算</p><h1>馬券の点数計算ツール（ボックス・流し・フォーメーション・WIN5）</h1>"
        f"<p class='answer'>券種と買い方を選んで頭数を入れると、点数と合計金額がすぐに出る。3連単のボックス5頭は{sitekit.box_points('3連単', 5)}点"
        f"（1点100円で{sitekit.box_points('3連単', 5) * 100:,}円）、3連複の軸1頭流しで相手5頭は{sitekit.nagashi_points('3連複', 1, 5)}点。よく使う組み合わせは下の早見表にもまとめた。</p>"
        + tool
        + f"<section class='card' id='hy-box'><h2>ボックスの点数 早見表</h2>{box_table()}</section>"
        + f"<section class='card' id='hy-nagashi'><h2>流しの点数 早見表</h2>{nagashi_tables()}"
        "<p class='meta'>「-」は、その頭数では組み合わせができないもの。</p></section>"
        + how + sitekit.faq_html(tensu_faq(), "点数計算のよくある質問")
        + "<section class='card'><h2>あわせて使う</h2><ul>"
        f"<li><a href='{ODDS}'>合成オッズの計算</a>：買う組み合わせのオッズから、まとめた倍率と、払戻をそろえる買い方を出す</li>"
        "<li><a href='/column/baken-tensu-keisan/'>点数の早見表と、点数を増やしすぎないための考え方</a>（コラム）</li>"
        "<li><a href='/column/sanrenpuku-formation/'>3連複フォーメーションの点数の数え方</a>（コラム）</li>"
        "<li><a href='/column/baken-shurui/'>馬券の種類と、券種ごとの回収率</a>（このサイトの全レースの記録から）</li>"
        "<li><a href='/strategy/'>買い方別の回収率</a>：同じAI予想でも、買い方で成績はどう変わるか</li></ul>"
        "<p class='meta'>ここで出すのは組み合わせの数だけで、買い方をすすめるものではない。取消・除外の馬を含む組み合わせは返還になる。馬券は20歳から。</p></section>"
        + _script(B))
    return B.page(f"馬券の点数計算ツール｜3連単・3連複のボックス・流し・マルチ・フォーメーション・WIN5 | {B.SITE_NAME}", body, TENSU,
                  desc=("馬券の点数と金額をすぐに計算できる道具。3連単・3連複・馬単・馬連・ワイドのボックス・流し（マルチ）・フォーメーションと、WIN5に対応。"
                        "3連単ボックス5頭は60点など、ボックスと流しの点数の早見表つき。"),
                  head_extra=_ld(B, TENSU, "馬券の点数計算ツール", tensu_faq()))


def odds_page(B) -> str:
    tool = (
        "<section class='card calc' id='odds-tool'><h2>合成オッズと買い方を計算する</h2><div class='calc-f'>"
        "<label class='wide'>買う組み合わせのオッズ（1行に1つ）<textarea name='odds' rows='4' inputmode='decimal'>3.5\n5.2\n8.0</textarea></label>"
        "<label>予算<span><input name='budget' type='number' min='100' max='1000000' step='100' value='3000' inputmode='numeric'>円</span></label></div>"
        "<div class='calc-out' aria-live='polite'><noscript>計算にはJavaScriptを使う。</noscript></div>"
        "<p class='meta'>入れた数字はこのブラウザの中だけで計算し、どこにも送らない。</p></section>")
    body = (
        "<p class='crumb'><a href='/'>トップ</a> › 合成オッズの計算</p><h1>合成オッズの計算と、払戻をそろえる買い方</h1>"
        "<p class='answer'>買う組み合わせのオッズを入れると、合成オッズ（まとめて1つの馬券と見たときの倍率）が出る。"
        "予算を入れると、どれが当たっても払戻がほぼ同じになる買い方を100円単位で出し、当たっても損になる組み合わせ（トリガミ）に印を付ける。</p>"
        + tool
        + "<section class='card'><h2>合成オッズの計算方法</h2>"
        "<p>合成オッズ ＝ 1 ÷（1/オッズ1 ＋ 1/オッズ2 ＋ …）。払戻がそろうように買えば、どれが当たっても、使ったお金のおよそ合成オッズ倍が戻る。</p>"
        + odds_examples()
        + "<p>合成オッズが1倍を下回ると、どれが当たっても損になる。点数を増やすほど当たりやすくはなるが、合成オッズは下がる。"
        "合成オッズは、当たる確率とは別のもの。当たったのに損をする仕組みは<a href='/column/torigami/'>トリガミのコラム</a>にくわしく書いた。</p></section>"
        "<section class='card'><h2>払戻をそろえる買い方（資金の分け方）</h2>"
        "<p>オッズの低い組み合わせに多く、高い組み合わせに少なく買う。金額はオッズの逆数の割合で分ける。"
        "たとえば2.0倍と4.0倍に1,200円なら、800円と400円に分けると、どちらが当たっても1,600円になる。</p>"
        "<p>上の計算では、まず全部に100円ずつ買い、残りの予算を「いま払戻がいちばん少ない組み合わせ」に100円ずつ足していく。"
        "どれが当たっても、いちばん少ない払戻ができるだけ多くなる分け方になる。</p>"
        "<p class='meta'>このサイトのAI予想の成績は、この買い方ではなく、どの組み合わせも100円ずつ買う「均等買い」で数えている。</p></section>"
        + sitekit.faq_html(ODDS_FAQ, "合成オッズのよくある質問")
        + "<section class='card'><h2>あわせて使う</h2><ul>"
        f"<li><a href='{TENSU}'>馬券の点数計算</a>：ボックス・流し・フォーメーションの点数と金額</li>"
        "<li><a href='/glossary/odds/'>用語集：オッズ</a></li>"
        "<li><a href='/results/'>このサイトのAI予想の成績</a>：外れも含めた全レースの回収率</li></ul>"
        "<p class='meta'>ここで出すのは入れたオッズでの計算だけで、買い方をすすめるものではない。馬券は20歳から。</p></section>"
        + _script(B))
    return B.page(f"合成オッズの計算｜払戻をそろえる買い方とトリガミの確認 | {B.SITE_NAME}", body, ODDS,
                  desc=("買う組み合わせのオッズを入れると、合成オッズと、どれが当たっても払戻がほぼ同じになる買い方（100円単位）を計算する道具。"
                        "トリガミになる組み合わせも分かる。合成オッズの計算方法と例つき。"),
                  head_extra=_ld(B, ODDS, "合成オッズの計算", ODDS_FAQ))


def build_pages(B) -> dict[str, str]:
    B.write(TENSU, tensu_page(B))
    B.write(ODDS, odds_page(B))
    return {TENSU: UPDATED, ODDS: UPDATED}
