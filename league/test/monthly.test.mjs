import test from "node:test";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import worker, { LeagueDO } from "../src/index.js";
import { Versus } from "../src/versus.js";

// Durable Objects の exec は呼んだ時点で SQL を処理する。
function storage() {
  const db = new DatabaseSync(":memory:");
  return { exec(query, ...params) {
    const statement = db.prepare(query);
    const rows = statement.all(...params);
    return { toArray: () => rows };
  } };
}

const path = "/2026/11/28/kakuu/01r/";
const date = "20261128";
function race(pay = 300) {
  return { ai: 2, fin: { 1: "1", 2: "2", 3: "-" }, win: [[1, pay]] };
}
function seedPicks(v, count, pickDate = date, racePath = path, number = 1) {
  for (let i = 0; i < count; i++) {
    const id = "u" + i;
    v.run("INSERT OR IGNORE INTO vs_players VALUES(?,?,?,?)", id, id, id, pickDate);
    v.run("INSERT INTO vs_picks VALUES(?,?,?,?,?,?,?)", id, racePath, pickDate, pickDate + "1300", number, "", pickDate);
  }
  v.run("INSERT OR IGNORE INTO vs_sync_days(date,due) VALUES(?,0)", pickDate);
}

test("月末の最終照合が失敗したら既存の成績を保ち、再試行で直してから締める", async () => {
  let now = Date.parse("2026-11-30T23:55:00+09:00");
  let day = { [path]: race() }, calls = 0;
  const v = new Versus(storage(), () => now, async () => { calls++; return day; });
  seedPicks(v, 1);
  await v.settle();
  assert.equal((await v.ranking("2026-11", "u0", 1)).me.stats.ret, 300);
  now += 10 * 60000;
  day = null;
  await v.settle();
  assert.equal(calls, 2);
  assert.equal((await v.ranking("2026-11", "u0", 1)).me.stats.ret, 300);
  await v.settle();
  assert.equal(calls, 2);
  now += 3600000;
  day = { [path]: race(380) };
  await v.settle();
  assert.equal((await v.ranking("2026-11", "u0", 1)).me.stats.ret, 380);
  now += 3600000;
  await v.settle();
  assert.equal(calls, 3);
});

test("多数の投票は再起動後も続きから採点し、同じ資料の再取得で先頭に戻らない", async () => {
  let now = Date.parse("2026-11-28T18:00:00+09:00"), loads = 0;
  const sql = storage();
  const load = async () => ({ [path]: race(300 + ++loads) });
  let v = new Versus(sql, () => now, load);
  seedPicks(v, 405);
  await v.settle();
  assert.equal(v.one("SELECT SUM(n) AS n FROM vs_month_scores").n, 200);
  for (let i = 0; i < 2; i++) {
    now += 60000;
    v = new Versus(sql, () => now, load);
    await v.settle();
  }
  assert.equal(v.one("SELECT SUM(n) AS n FROM vs_month_scores").n, 405);
  assert.equal(loads, 1);
});

test("採点保留の着順は履歴と個人成績に残り、翌月に着順が届いても回収する", async () => {
  let now = Date.parse("2026-12-01T08:00:00+09:00"), rc = race();
  const v = new Versus(storage(), () => now, async () => ({ [path]: rc }));
  seedPicks(v, 1, date, path, 3);
  await v.settle();
  assert.equal((await v.ranking("2026-11", "u0", 1)).me.pending, 1);
  assert.equal(v.history("u0")[0].settled, false);
  rc = { ...rc, fin: { ...rc.fin, 3: "3" } };
  now += 3600000;
  await v.settle();
  const me = (await v.ranking("2026-11", "u0", 1)).me;
  assert.equal(me.pending, 0);
  assert.equal(me.stats.n, 1);
});

test("旧DBの確定結果は取得失敗時も再集計でき、再起動で二重計上しない", async () => {
  const sql = storage(), now = Date.parse("2026-12-10T12:00:00+09:00");
  sql.exec("CREATE TABLE vs_picks(user_id TEXT,path TEXT,date TEXT,post TEXT,number INTEGER,label TEXT,updated_at TEXT,PRIMARY KEY(user_id,path))");
  sql.exec("INSERT INTO vs_picks VALUES('u0',?,?,'',1,'','')", path, date);
  sql.exec("CREATE TABLE vs_results(path TEXT PRIMARY KEY,date TEXT,ai INTEGER,fin TEXT,win TEXT,label TEXT)");
  sql.exec("INSERT INTO vs_results VALUES(?,?,2,?,?, '')", path, date, JSON.stringify(race().fin), JSON.stringify(race().win));
  sql.exec("CREATE TABLE vs_players(user_id TEXT PRIMARY KEY,name TEXT,name_key TEXT UNIQUE,created_at TEXT)");
  sql.exec("INSERT INTO vs_players VALUES('u0','読者さん','読者さん','')");
  for (let i = 0; i < 2; i++) {
    const v = new Versus(sql, () => now + i * 3600000, async () => null);
    await v.settle();
    const me = (await v.ranking("2026-11", "u0", 1)).me;
    assert.deepEqual([me.stats.n, me.stats.ret, me.pending], [1, 300, 0]);
  }
});

test("同期は2日まで。失敗した日を待つ間に別の日の投票を処理する", async () => {
  const now = Date.parse("2026-11-30T12:00:00+09:00"), calls = [];
  const v = new Versus(storage(), () => now, async d => { calls.push(d); return null; });
  for (const dd of ["26", "27", "28"]) seedPicks(v, 1, "202611" + dd, path.replace("/28/", "/" + dd + "/"));
  await v.settle();
  assert.equal(calls.length, 2);
  await v.settle();
  assert.equal(new Set(calls).size, 3);
  await v.settle();
  assert.equal(calls.length, 3);
});

test("結果の本文が止まったら10秒で取得を中断し、次の同期で再試行する", async t => {
  let now = Date.parse("2026-11-28T18:00:00+09:00");
  let calls = 0, interrupted = false;
  const deadlines = [];
  t.mock.method(Date, "now", () => now);
  let timer;
  t.mock.method(AbortSignal, "timeout", ms => {
    deadlines.push(ms);
    timer = new AbortController();
    return timer.signal;
  });
  t.mock.method(globalThis, "fetch", async (_url, options) => {
    calls++;
    if (calls > 1) return Response.json({ [path]: race() });
    return { ok: true, json: () => {
      // 現物の fetch と同じく、ヘッダー到着後の本文読込も signal で中断する。
      if (!options?.signal) throw new Error("取得期限の指定がない");
      return new Promise((_resolve, reject) => {
        options.signal.addEventListener("abort", () => {
          interrupted = true; reject(options.signal.reason);
        }, { once: true });
        queueMicrotask(() => timer.abort());
      });
    } };
  });
  const league = new LeagueDO({ storage: { sql: storage(), transactionSync: fn => fn() } },
    { VS_DATA_ORIGIN: "https://fixtures.invalid" });
  seedPicks(league.vs, 1);
  await Promise.all([league.vs.settle(), league.vs.settle()]);
  assert.deepEqual(deadlines, [10000]);
  assert.equal(interrupted, true);
  await league.vs.settle();
  assert.equal(calls, 1);
  now += 60000;
  await league.vs.settle();
  assert.equal(calls, 2);
  assert.equal((await league.vs.ranking("2026-11", "u0", 1)).me.stats.ret, 300);
});

test("POSTのバイト上限は宣言時とストリーム読込中に適用する", async () => {
  const env = { VS_PUBLIC: "1" };
  let readerCalls = 0;
  const declared = { url: "https://unit.invalid/api/vs/name", method: "POST", headers: new Headers({ "content-length": "16385" }),
    get body() { readerCalls++; throw new Error("本文は読まない"); } };
  assert.equal((await worker.fetch(declared, env)).status, 413);
  assert.equal(readerCalls, 0);
  let canceled = false;
  const body = new ReadableStream({
    pull(controller) { controller.enqueue(new Uint8Array(8193)); },
    cancel() { canceled = true; },
  });
  const req = new Request(declared.url, { method: "POST", body, duplex: "half" });
  assert.equal((await worker.fetch(req, env)).status, 413);
  assert.equal(canceled, true);
});

test("更新制限は名義ごとに効き、制限中も閲覧できる", async t => {
  t.mock.method(Date, "now", () => Date.parse("2026-11-28T18:00:00+09:00"));
  const sql = storage();
  const league = new LeagueDO({ storage: { sql, transactionSync: f => f() } }, {});
  const { token } = await league.lg.register();
  const run = (op) => league.fetch(new Request("https://do.invalid/", {
    method: "POST", body: JSON.stringify({ op, args: { name: "読者さん", ym: "2026-11" }, token }),
  }));
  for (let i = 0; i < 30; i++) assert.equal((await run("vs.name")).status, 200);
  assert.equal((await run("vs.name")).status, 429);
  assert.equal((await run("vs.ranking")).status, 200);
});
