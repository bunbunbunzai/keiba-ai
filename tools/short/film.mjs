// レース再現（site/racesim.js・racesim3d.js）を、縦長 1080x1920 の動画にする。
// 使い方: node film.mjs <作業フォルダ> --trace   … 描かずに時計だけ進めて、実況の時刻と着順を trace.json に書く
//         node film.mjs <作業フォルダ> --part 1/3 … 3つに分けた1つ目だけを part_1.mp4 に書く（run.py が並べて動かし、つなぐ）
//         node film.mjs <作業フォルダ> --stills  … 数コマだけ still_*.jpg に書く（見た目の確認用）
// 作業フォルダの page/index.html は run.py が作る。乱数の種は page の中の SEED で、ここでは変えられない。
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const dir = path.resolve(process.argv[2]);
const mode = process.argv[3] || '';
const FPS = 30;
const root = path.join(dir, 'page');
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.glb': 'model/gltf-binary', '.otf': 'font/otf' };
const srv = http.createServer((q, s) => {
  const f = path.join(root, path.normalize(decodeURIComponent(q.url.split('?')[0])).replace(/\/$/, '/index.html'));
  if (!f.startsWith(root) || !fs.existsSync(f)) { s.writeHead(404); s.end(); return; }
  s.writeHead(200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' });
  fs.createReadStream(f).pipe(s);
});
await new Promise(r => srv.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${srv.address().port}`;

const browser = await chromium.launch({
  ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}),
  args: ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const page = await browser.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
const errors = [];
page.on('pageerror', e => errors.push(String(e)));
await page.route('**/*', r => (r.request().url().startsWith(base) || r.request().url().startsWith('blob:') ? r.continue() : r.abort()));
await page.addInitScript(() => {
  let t = 0, q = [], id = 0;
  performance.now = () => t;
  window.requestAnimationFrame = f => { q.push([++id, f]); return id; };
  window.cancelAnimationFrame = i => { q = q.filter(x => x[0] !== i); };
  const timers = [];
  const realTimeout = window.setTimeout.bind(window);
  window.__holdTimers = false;                       // 走っているあいだの setTimeout（ゴールの1.2秒あとの実況）も同じ時計で動かす
  window.setTimeout = (f, ms, ...a) => (window.__holdTimers ? timers.push([t + (ms || 0), f, a]) : realTimeout(f, ms, ...a));
  window.__step = dt => {
    t += dt;
    const c = q; q = [];
    for (const [, f] of c) f(t);
    for (let i = timers.length - 1; i >= 0; i--) if (timers[i][0] <= t) { const [, f, a] = timers.splice(i, 1)[0]; f(...a); }
  };
});
// 描かなくてよいコマ（下見・静止画のあいだ・ほかの組の受け持ち）は、GPUへの命令だけを飛ばす。時計と計算は同じように進むので結果は変わらない
await page.addInitScript(() => {
  window.__draw = true;
  for (const P of [window.WebGL2RenderingContext, window.WebGLRenderingContext]) {
    if (!P) continue;
    for (const k of ['drawElements', 'drawArrays', 'drawElementsInstanced', 'drawArraysInstanced']) {
      const f = P.prototype[k];
      if (f) P.prototype[k] = function (...a) { if (window.__draw) f.apply(this, a); };
    }
  }
});
const draw = on => page.evaluate(v => { window.__draw = v; }, on);
await page.goto(base + '/index.html?rsimhq=1', { waitUntil: 'load' });
await page.evaluate(() => document.fonts.ready);
const step = (n = 1) => page.evaluate(([n, ms]) => { for (let i = 0; i < n; i++) window.__step(ms); }, [n, 1000 / FPS]);
await step(5);
await page.evaluate(() => document.querySelector('.rsim-views [data-v=tv]').click());
await page.waitForFunction(() => document.querySelector('.rsim-views [data-v=tv]').getAttribute('aria-pressed') === 'true', null, { timeout: 60000, polling: 200 });
await page.evaluate(() => window.layoutShort());
await step(5);
const start = () => page.evaluate(() => { window.__holdTimers = true; window.seedShort(); document.querySelector('.rsim-go').click(); });
const seen = () => page.evaluate(() => ({ call: document.querySelector('.rsim-call').textContent, done: !document.querySelector('.rsim-res').hidden,
  order: window.finishOrder ? window.finishOrder() : null }));

async function run() {
  if (mode === '--trace') {
    await draw(false);
    await start();
    const calls = [];
    for (let n = 1, after = 0; n < 60 * FPS; n++) {
      await step();
      const s = await seen();
      if (!calls.length || calls[calls.length - 1][1] !== s.call) calls.push([+(n / FPS).toFixed(3), s.call]);
      if (s.done && ++after === 2 * FPS) {
        fs.writeFileSync(path.join(dir, 'trace.json'), JSON.stringify({ calls, order: s.order, end: +(n / FPS).toFixed(3) }, null, 1));
        return;
      }
    }
    throw new Error('60秒たってもゴールしない');
  }
  const S = JSON.parse(fs.readFileSync(path.join(dir, 'script.json'), 'utf8'));
  const pre = Math.round(S.pre * FPS), total = Math.round(S.total * FPS);
  const stills = mode === '--stills' ? new Set(S.stills.map(x => Math.round(x * FPS))) : null;
  const [part, parts] = mode === '--part' ? process.argv[4].split('/').map(Number) : [1, 1];
  // 走り出す前のコマは軽い（3Dを描き直さない）ので、走っているコマの数で等分する
  const run0 = total - pre, from = part === 1 ? 0 : pre + Math.floor(run0 * (part - 1) / parts), to = part === parts ? total : pre + Math.floor(run0 * part / parts);
  const wanted = n => (stills ? stills.has(n) : n >= from && n < to);
  const out = path.join(dir, `part_${part}.mp4`);
  let ff = null;
  if (!stills) {
    ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264',
      '-threads', '2', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', out + '.tmp.mp4'], { stdio: ['pipe', 'inherit', 'inherit'] });
  }
  const cues = S.captions;                            // [{at, text}]（動画の時刻）
  let ci = -1, drawing = true;
  for (let n = 0; n < total; n++) {
    if (n === pre) { await page.evaluate(() => { window.zoomShort(1); window.phaseShort('run'); }); await start(); }
    if (n >= pre) {
      if (wanted(n) !== drawing) { drawing = !drawing; await draw(drawing); }
      await step();
    } else if (wanted(n)) await page.evaluate(z => window.zoomShort(z), 1 + 0.16 * n / pre);   // 走り出す前は、ゲートにゆっくり寄る
    while (ci + 1 < cues.length && cues[ci + 1].at * FPS <= n) { ci++; await page.evaluate(t => window.captionShort(t), cues[ci].text); }
    if (!wanted(n)) continue;
    if (stills) { await page.screenshot({ path: path.join(dir, `still_${String(n).padStart(4, '0')}.jpg`), type: 'jpeg', quality: 90 }); continue; }
    const b = await page.screenshot({ type: 'jpeg', quality: 92 });
    if (!ff.stdin.write(b)) await new Promise(r => ff.stdin.once('drain', r));
  }
  const s = await seen();
  if (JSON.stringify(s.order) !== JSON.stringify(S.order)) throw new Error(`撮った着順が下見と違う ${s.order} / ${S.order}`);
  if (ff) {
    ff.stdin.end();
    const rc = await new Promise(r => ff.on('close', r));
    if (rc) throw new Error('ffmpeg ' + rc);
    fs.renameSync(out + '.tmp.mp4', out);
  }
}
try {
  await run();
  if (errors.length) throw new Error('ページのエラー: ' + errors.join(' / '));
} finally { await browser.close(); srv.close(); }
