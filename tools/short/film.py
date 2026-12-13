"""レースページのシミュレーション（3D 中継）を、縦長 1080x1920 のコマにして撮る。
使い方: film.py <レースページのパス> <題> <出力.mp4 | --stills> [seed]"""
import sys, functools, http.server, threading, subprocess, os
from pathlib import Path
from playwright.sync_api import sync_playwright
path, title, out = sys.argv[1], sys.argv[2], sys.argv[3]
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 7
root = Path('/home/claude/keiba-ai/_site')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1",0), functools.partial(Q, directory=str(root)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
INIT = """
(()=>{ let t=0, q=[], id=0;
 performance.now=()=>t;
 window.requestAnimationFrame=(f)=>{ q.push([++id,f]); return id; };
 window.cancelAnimationFrame=(i)=>{ q=q.filter(x=>x[0]!==i); };
 window.__step=(dt)=>{ t+=dt; const c=q; q=[]; for(const [,f] of c){ try{f(t)}catch(e){console.error(e)} } return q.length; };
 let s=%d; Math.random=()=>{ s|=0; s=s+0x6D2B79F5|0; let r=Math.imul(s^s>>>15,1|s); r=r+Math.imul(r^r>>>7,61|r)^r; return ((r^r>>>14)>>>0)/4294967296; };
})();
"""
LAYOUT = """
(title)=>{
 const card=document.querySelector('section.rsim');
 const o=document.createElement('div'); o.id='short';
 o.innerHTML=`<div class="sh-head"><div class="sh-t"></div><div class="sh-s">AIの勝率どおりに走らせたら</div><div class="sh-b">AIのシミュレーション（演出）・実際のレース映像ではありません</div></div>
 <div class="sh-stage"></div><div class="sh-call"></div><div class="sh-low"></div>
 <div class="sh-foot">全頭の評価は <b>競馬全頭ログ</b> で検索</div>`;
 o.querySelector('.sh-t').textContent=title;
 document.body.appendChild(o);
 o.querySelector('.sh-stage').appendChild(card.querySelector('.rsim-stage'));
 o.querySelector('.sh-call').appendChild(card.querySelector('.rsim-call'));
 const low=o.querySelector('.sh-low'); low.appendChild(card.querySelector('.rsim-res')); low.appendChild(card.querySelector('.rsim-tally'));
 const st=document.createElement('style'); st.textContent=`
 #short{position:fixed;left:0;top:0;width:540px;height:960px;z-index:2147483647;background:#f6f5ef;overflow:hidden;font-family:"Noto Sans CJK JP",sans-serif;color:#17201b;display:flex;flex-direction:column}
 .sh-head{padding:26px 22px 14px;background:#1f6f4a;color:#fff}
 .sh-t{font-size:34px;font-weight:900;line-height:1.2;letter-spacing:.01em}
 .sh-s{font-size:23px;font-weight:700;margin-top:6px;color:#ffe9a8}
 .sh-b{font-size:12.5px;margin-top:8px;opacity:.9}
 .sh-stage .rsim-stage{margin:0;border-radius:0;border:0}
 .sh-call{padding:14px 22px 4px;min-height:92px}
 .sh-call .rsim-call{font-size:23px;font-weight:800;line-height:1.35;margin:0;color:#17201b}
 .sh-low{flex:1;overflow:hidden;padding:0 22px}
 .sh-low h3{font-size:19px;margin:6px 0 4px}
 .sh-low .rsim-tally p, .sh-low .rsim-tally details, .sh-low .rsim-tally summary{display:none}
 .sh-low table{width:100%;font-size:19px;border-collapse:collapse}
 .sh-low td,.sh-low th{padding:7px 6px}
 .sh-low tbody tr:nth-child(n+4){display:none}
 .sh-low .rsim-res{font-size:21px;font-weight:700;line-height:1.5;margin-top:4px}
 .sh-foot{padding:14px 22px 30px;font-size:22px;text-align:center;background:#17201b;color:#fff}
 .sh-foot b{color:#ffe9a8;font-size:26px}
 body>*:not(#short){visibility:hidden}
 `; document.head.appendChild(st);
 window.dispatchEvent(new Event('resize'));
}
"""
stills = out == '--stills'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
    pg = b.new_page(viewport={'width':540,'height':960}, device_scale_factor=2)
    pg.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
    pg.add_init_script(INIT % seed)
    pg.goto(base+path, wait_until='load'); pg.wait_for_timeout(400)
    for _ in range(10): pg.evaluate('__step(16)')
    pg.get_by_role('button', name='3D 中継').click(); pg.wait_for_timeout(6000)
    for _ in range(5): pg.evaluate('__step(16)')
    pg.evaluate(LAYOUT, title)
    for _ in range(5): pg.evaluate('__step(16)')
    pg.evaluate("document.querySelector('.rsim-go').click()")
    ff = None
    if not stills:
        tmp = out[:-4] + '.part.mp4'
        ff = subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-c:v','libx264','-crf','18','-preset','veryfast','-pix_fmt','yuv420p','-r','30',tmp], stdin=subprocess.PIPE)
    n = 0; tail = None; calls = []
    while True:
        pg.evaluate('__step(1000/30)'); n += 1
        _c = pg.evaluate("document.querySelector('.rsim-call').innerText")
        if not calls or calls[-1][1] != _c: calls.append((n, _c))
        if stills:
            if n in (60, 330, 560): pg.screenshot(path=f'still_{n}.jpg', type='jpeg', quality=88)
        else:
            ff.stdin.write(pg.screenshot(type='jpeg', quality=92))
        if tail is None and not pg.evaluate("document.querySelector('.rsim-res').hidden"):
            tail = n + 150   # 結果が出てから 5 秒
            pg.evaluate("document.querySelector('.rsim-tally').style.display='none'")
        if tail and n >= tail: break
        if n > 3000: break
    if stills: pg.screenshot(path='still_end.jpg', type='jpeg', quality=88)
    else:
        ff.stdin.close(); rc = ff.wait()
        if rc == 0: os.replace(tmp, out)
        print('ffmpeg', rc)
    import json; open('calls.json','w').write(json.dumps(calls, ensure_ascii=False))
    print('frames', n, round(n/30,1), 's'); print(pg.evaluate("document.querySelector('.rsim-res').innerText")[:200])
    b.close()
