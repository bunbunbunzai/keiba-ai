"""撮影用のページを作る。サイト全体は組み立てず、レース再現の部品（racesim.py・racesim.js・racesim3d.js）だけを使う。"""
from __future__ import annotations

import html
import json
import shutil
import subprocess
from pathlib import Path

import core

FR = [("#fff", "#111"), ("#222", "#fff"), ("#d33", "#fff"), ("#2a5bd7", "#fff"), ("#f2c200", "#111"), ("#197a3f", "#fff"), ("#f08a24", "#111"), ("#f4a6c6", "#111")]

CSS = """
@font-face{font-family:JP;font-weight:400;src:url(/r.otf)}@font-face{font-family:JP;font-weight:700;src:url(/b.otf)}
:root{--fg:#17302a;--mut:#5b6862;--line:#e0e6e1;--acc:#11623f;--acc-soft:#e7f2ea;--panel:#fff}
*{box-sizing:border-box}body{margin:0;background:#f6f5ef;font-family:JP,sans-serif;color:var(--fg)}
#src{width:540px}
#short{position:fixed;inset:0;width:540px;height:960px;z-index:9;background:#f6f5ef;overflow:hidden;display:flex;flex-direction:column;font-weight:700}
.hd{padding:22px 24px 12px;background:#11623f;color:#fff}
.hd h1{margin:0;font-size:37px;line-height:1.22;letter-spacing:.01em}
.hd h1.l{font-size:30px}.hd h1.xl{font-size:25px}
.hd p{margin:7px 0 0;font-size:17px;color:#ffe9a8}
.hd .rule{margin-top:3px;color:#fff;font-size:17px}
.hd small{display:block;margin-top:7px;font-size:14px;color:#dcebe2}
.sh-stage .rsim-3d{transform-origin:50% 62%}.sh-stage .rsim-stage{margin:0;border:0;border-radius:0}
.cap{padding:16px 24px 0;height:112px;font-size:25px;line-height:1.42}
.low{flex:1;padding:0 24px;overflow:hidden}
.low h2{margin:0 0 6px;font-size:18px;color:var(--mut)}
.low table{width:100%;border-collapse:collapse;background:#fff}
.low td,.low th{padding:7px 8px;font-size:20px;text-align:left;border-top:1px solid var(--line)}
.low th{font-size:14px;color:var(--mut);border:0;padding:6px 8px}
.low .n{text-align:right;white-space:nowrap}
.fr{display:inline-block;min-width:32px;padding:2px 4px;text-align:center;border-radius:4px;border:1px solid #cfd8d2}
.mk{font-size:23px;color:var(--acc)}
.bar{display:inline-block;height:10px;background:var(--acc);opacity:.7;border-radius:5px;margin-left:8px;vertical-align:middle}
.ft{padding:16px 0 34px;background:#17201b;color:#fff;text-align:center;font-size:21px}.ft b{color:#ffe9a8;font-size:26px}
.hide{display:none}
"""

JS = """
const D=JSON.parse(document.getElementById('shortdata').textContent);
window.seedShort=()=>{let s=D.seed|0;Math.random=()=>{s=s+0x6D2B79F5|0;let r=Math.imul(s^s>>>15,1|s);r=r+Math.imul(r^r>>>7,61|r)^r;return((r^r>>>14)>>>0)/4294967296}};
const $=s=>document.querySelector(s);
window.finishOrder=()=>{const t=$('.rsim-res').textContent;if(!t)return null;
 return {top:[...t.split('実際のレース')[0].matchAll(/[123]着 (\\d+) /g)].map(m=>+m[1]),honmei:+(t.match(/番は(\\d+)着/)||[])[1]}};
window.captionShort=t=>{$('.cap').textContent=t};
window.zoomShort=z=>{const c=$('.sh-stage canvas.rsim-3d');c.style.transform=z===1?'':'scale('+z+')'};
window.phaseShort=k=>{for(const e of document.querySelectorAll('[data-phase]'))e.classList.toggle('hide',e.dataset.phase!==k)};
window.layoutShort=()=>{$('.sh-stage').append($('.rsim-stage'));$('#src').style.visibility='hidden';
 const rows=[...document.querySelectorAll('.rsim-tally table')][0].querySelectorAll('tbody tr');
 const tb=$('#tally');[...rows].slice(0,3).forEach(r=>{const c=[...r.children].map(x=>x.textContent);const h=D.horses[c[0]];
  const tr=document.createElement('tr');tr.innerHTML=h.no+'<td class="mk"></td><td></td><td class="n"></td><td class="n"></td>';
  tr.children[1].textContent=c[1];tr.children[2].textContent=c[2];tr.children[3].textContent=c[3];tr.children[4].textContent=c[4];
  const b=document.createElement('span');b.className='bar';b.style.width=Math.round(parseInt(c[3])/10*.9)+'px';tr.children[3].append(b);tb.append(tr)});
 new MutationObserver(()=>{if(!$('.rsim-res').hidden)showResult()}).observe($('.rsim-res'),{attributes:true});
 window.dispatchEvent(new Event('resize'));phaseShort('intro')};
function showResult(){const o=finishOrder(),tb=$('#result');tb.textContent='';
 o.top.forEach((n,i)=>{const h=D.horses[n],tr=document.createElement('tr');tr.innerHTML='<td>'+(i+1)+'着</td>'+h.no+'<td class="mk"></td><td></td>';
  tr.children[2].textContent=h.m;tr.children[3].textContent=h.name;tb.append(tr)});
 $('#hon').textContent='AIの◎'+D.hon+'番'+D.horses[D.hon].name+'は'+o.honmei+'着';phaseShort('result')}
"""


def choose(p: dict) -> dict:
    """どの回を撮るか（choose.mjs）。◎が2着以内に入るまで走らせて、最初に入った回。"""
    import racesim  # noqa: PLC0415
    from build import frame_of  # noqa: PLC0415
    d = racesim.sim_data(p, frame_of)
    if not d:
        raise ValueError("レース再現が作れないレース")
    q = {"hon": core.marks_of(p)["◎"][0], "horses": d["horses"], "seed": core.seed_of(p["race_id"])}
    r = subprocess.run(["node", str(Path(__file__).with_name("choose.mjs"))], input=json.dumps(q), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def build(p: dict, out: Path, chosen: dict) -> None:
    """out/index.html と、読み込む部品を書く。"""
    import racesim  # noqa: PLC0415
    from build import frame_of  # noqa: PLC0415
    e = html.escape
    out.mkdir(parents=True, exist_ok=True)
    site = core.ROOT / "site"
    for a, b in ((site / "racesim.js", "racesim.js"), (site / "racesim3d.js", "racesim3d.js"), (site / "3d" / "racehorse.glb", "racehorse.glb"),
                 (site / "fonts" / "NotoSansJP-Regular.otf", "r.otf"), (site / "fonts" / "NotoSansJP-Bold.otf", "b.otf")):
        shutil.copyfile(a, out / b)
    q = {**p, "_result": None, "_score": None}  # 結果が出ているレースで試すときも、実際の着順は画面に出さない
    sec = racesim.section(q, frame_of, "1", d3="/racesim3d.js?v=1")
    if not sec:
        raise ValueError("レース再現が作れないレース")
    mk = core.marks_of(p)
    mark = {n: m for m, v in mk.items() for n in v}
    sim = racesim.sim_data(q, frame_of)
    horses = {h["n"]: {"name": h["name"], "m": mark.get(h["n"], ""),
                       "no": f'<td><b class="fr" style="background:{FR[h["f"] - 1][0]};color:{FR[h["f"] - 1][1]}">{h["n"]}</b></td>'} for h in sim["horses"]}
    data = json.dumps({"seed": chosen["seed"], "hon": mk["◎"][0], "horses": horses}, ensure_ascii=False).replace("</", "<\\/")
    r, d, name = p["_race"], p["_date"], p["_name"]
    cls = "xl" if len(name) > 15 else "l" if len(name) > 9 else ""
    when = f"{int(d[4:6])}月{int(d[6:])}日 {p.get('venue') or r['venue']}{'芝' if r['surface'] == '芝' else 'ダート'}{r['distance']}m・{len(r['horses'])}頭"
    top = "".join(f'<tr><td class="mk">{m}</td>{horses[mk[m][0]]["no"]}<td>{e(horses[mk[m][0]]["name"])}</td></tr>' for m in core.MAIN if m in mk)
    (out / "index.html").write_text(f"""<!doctype html><html lang="ja"><meta charset="utf-8"><title>short</title><style>{racesim.CSS}{CSS}</style>
<div id="src">{sec}</div>
<div id="short"><div class="hd"><h1 class="{cls}">{e(name)}を<br>AIに走らせてみた</h1><p>{e(when)}</p><p class="rule">{core.how(chosen['tries'])}</p><small>AIのシミュレーションです。実際のレース映像ではありません</small></div>
<div class="sh-stage"></div><div class="cap"></div>
<div class="low"><div data-phase="intro"><h2>AIの印</h2><table>{top}</table></div>
<div data-phase="run" class="hide"><h2>AIの勝率で1,000回走らせると</h2><table><thead><tr><th>馬番</th><th>印</th><th>馬名</th><th class="n">1着</th><th class="n">3着以内</th></tr></thead><tbody id="tally"></tbody></table></div>
<div data-phase="result" class="hide"><h2>この回の結果（シミュレーション）</h2><table><tbody id="result"></tbody></table><h2 id="hon" style="margin-top:8px;font-size:20px;color:var(--fg)"></h2></div></div>
<div class="ft">全頭の評価は <b>競馬全頭ログ</b> で検索</div></div>
<script type="application/json" id="shortdata">{data}</script><script>{JS}</script></html>""", encoding="utf-8")
