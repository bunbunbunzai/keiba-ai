// 「AI vs あなた」月間ランキングの画面の通し確認（ローカル）：node test/vs-walkthrough.cjs <_siteのパス> <出力先> <レースページのパス>
// ローカル用 .dev.vars：PREVIEW_CODE=preview-123、VS_PUBLIC=0、LEAGUE_PUBLIC=0、VS_MIN_PICKS=1、
// SITE_ORIGIN と VS_DATA_ORIGIN はともに http://127.0.0.1:8780。空のローカルDBで wrangler dev --local --test-scheduled を起動。
// _site は LEAGUE_URL=http://127.0.0.1:8787、VS_PUBLIC=0 で生成する。指定したレースの時刻・結果はメモリ上で切り替える。
const { chromium, devices } = require("playwright");
const http = require("http"), fs = require("fs"), path = require("path");
const [root, out, racePath] = process.argv.slice(2);
const API = "http://127.0.0.1:8787", S = "http://127.0.0.1:8780";
const key = (m) => new Date(Date.now() + 9 * 3600e3 + m * 60e3).toISOString().slice(0, 16).replace(/[-T:]/g, "");
const date = racePath.split("/").slice(1, 4).join("");
const rankingUrl = S + "/vs/?ym=" + date.slice(0, 4) + "-" + date.slice(4, 6);
const day = JSON.parse(fs.readFileSync(path.join(root, "vsgame", date + ".json"), "utf8"));
const rc = day[racePath]; if (!rc) throw new Error("対戦データにこのレースが無い: " + racePath);
rc.post = key(30);
rc.state = "pending"; rc.revision = "walkthrough-pending";
delete rc.fin; delete rc.win;
fs.mkdirSync(out, { recursive: true });
const srv = http.createServer((q, r) => { let p = decodeURIComponent(q.url.split("?")[0]);
  if (p === `/vsgame/${date}.json`) { r.writeHead(200, { "content-type": "application/json" }); return r.end(JSON.stringify(day)); }
  let f = path.join(root, p); if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, "index.html");
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end("nf"); }
  r.writeHead(200, { "content-type": ({ ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp" })[path.extname(f)] || "application/octet-stream" });
  if (p === racePath) {
    const page = fs.readFileSync(f, "utf8").replace(/(<section\b[^>]*\bid='vs'[^>]*\bdata-post=')\d{12}'/, (_, prefix) => prefix + rc.post + "'");
    return r.end(page);
  }
  fs.createReadStream(f).pipe(r); }).listen(8780, "127.0.0.1");
const user = async (m, p, b, t) => { const h = { "content-type": "application/json", "x-league-preview": "preview-123" }; if (t) h.authorization = "Bearer " + t;
  const r = await fetch(API + p, { method: m, redirect: "error", headers: h, body: b ? JSON.stringify(b) : undefined }); const j = await r.json(); if (!j.ok) throw new Error(p + " " + j.error); return j.data; };
(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH, args: [
    "--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
  ] });
  const ctx = await b.newContext({ ...devices["iPhone 13"], serviceWorkers: "block" });
  await ctx.route("**/*", async route => {
    if (![S, API].includes(new URL(route.request().url()).origin)) return route.abort();
    const response = await route.fetch({ maxRedirects: 0 });
    await route.fulfill({ response });
  });
  const pg = await ctx.newPage(); const errors = [];
  pg.on("pageerror", (e) => errors.push(String(e)));
  const shot = async (n) => { await pg.waitForTimeout(500); await pg.screenshot({ path: `${out}/vs-${n}.png`, fullPage: n !== "2-race" }); };
  const sfx = String(Date.now()).slice(-5);
  // 公開前：コードを入れていない人には、レースページに何も足されない
  await pg.goto(S + racePath); await pg.waitForTimeout(600);
  if (await pg.locator(".vs-sv").count()) throw new Error("コード無しなのにランキングの案内が出ている");
  // 入口 → コード → 名前
  await pg.goto(rankingUrl); await pg.waitForSelector("#vs-app input"); await shot("0-gate");
  await pg.fill("#vs-app input", "wrong"); await pg.click("#vs-app button"); await pg.waitForSelector("#vs-app .vs-msg:not(:empty)");
  await pg.fill("#vs-app input", "preview-123"); await pg.click("#vs-app button"); await pg.waitForSelector("#vs-app .vs-rank"); await shot("1-join");
  await pg.fill("#vs-app input[maxlength]", "アオゾラ" + sfx); await pg.getByRole("button", { name: "この名前で参加する" }).click(); await pg.waitForSelector("#vs-app .vs-btn");
  // レースページで◎を選ぶ → 記録される
  await pg.goto(S + racePath); await pg.waitForSelector(".vs .vs-sv");
  const mine = rc.nums.find((n) => n !== rc.ai);
  await pg.selectOption(".vs select", String(mine)); await pg.click(".vs .go"); await pg.waitForFunction(() => /記録しました/.test(document.querySelector(".vs .vs-sv").textContent));
  await pg.locator(".vs").scrollIntoViewIfNeeded(); await shot("2-race");
  // ほかの参加者（API）：AIと同じ◎
  const t = (await user("POST", "/api/register", {})).token; await user("POST", "/api/vs/name", { name: "ミドリ" + sfx }, t); await user("POST", "/api/vs/pick", { path: racePath, number: rc.ai }, t);
  // 結果待ちの表示 → 発走を過ぎたら変更不可 → 結果が入る（あなたの◎が1着・単勝1,280円）
  await pg.goto(rankingUrl); await pg.waitForSelector("#vs-app .vs-rank"); await shot("3-pending");
  rc.post = key(-1);
  let late = ""; try { await user("POST", "/api/vs/pick", { path: racePath, number: rc.ai }, await pg.evaluate(() => localStorage.getItem("vs_token"))); } catch (e) { late = String(e.message); }
  if (!/発走時刻を過ぎた/.test(late)) throw new Error("発走後なのに変更できた: " + late);
  const order = [mine, rc.ai, ...rc.nums.filter((n) => n !== mine && n !== rc.ai)];
  rc.fin = Object.fromEntries(order.map((n, i) => [String(n), String(i + 1)])); rc.win = [[mine, 1280]];
  rc.state = "final"; rc.revision = "walkthrough-final";
  const sync = await fetch(API + "/cdn-cgi/handler/scheduled?cron=" + encodeURIComponent("* * * * *"), { redirect: "error" });
  if (!sync.ok) throw new Error("ローカルの定期同期を起動できませんでした: " + sync.status);
  await pg.goto(rankingUrl); await pg.waitForSelector("#vs-app .vs-rank tbody tr.me"); await shot("4-ranking");
  const rows = await pg.$$eval("#vs-app .vs-rank tbody tr", (trs) => trs.map((tr) => [...tr.children].map((td) => td.textContent)));
  const me = rows.find((r) => r[1] === "アオゾラ" + sfx), ot = rows.find((r) => r[1] === "ミドリ" + sfx);
  console.log(JSON.stringify(rows));
  if (!me || me[2] !== "1280.0%" || me[3] !== "1／1" || me[4] !== "1勝0敗") throw new Error("自分の行が想定と違う");
  if (!ot || ot[2] !== "0.0%" || ot[4] !== "0勝0敗1分") throw new Error("相手の行が想定と違う");
  // 別端末の初回表示から、発行したコードを使って自分の成績へ戻れる。
  await pg.locator("#vs-app summary").click();
  await pg.getByRole("button", { name: "10分間有効なコードを発行" }).click();
  const issued = await pg.locator("#vs-app output:not(:empty)").textContent();
  const previous = await pg.evaluate(() => localStorage.getItem("vs_token"));
  await pg.evaluate(() => { localStorage.removeItem("vs_token"); localStorage.removeItem("vs_name"); });
  await pg.reload();
  await pg.getByLabel("受け取った引き継ぎコード").fill(issued);
  await pg.getByRole("button", { name: "この端末で引き継ぐ" }).click();
  await pg.waitForSelector("#vs-app .vs-rank tbody tr.me");
  const next = await pg.evaluate(() => localStorage.getItem("vs_token"));
  if (!next || next === issued || next === previous) throw new Error("引き継ぎ先の端末にセッションが発行されていません");
  console.log("page errors:", errors.length ? errors : "none");
  await b.close(); srv.close();
  if (errors.length) process.exit(1);
})().catch((e) => { console.error(e); process.exit(1); });
