import { test } from "node:test";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import worker, { LeagueDO } from "../src/index.js";
import { League, jstMs } from "../src/core.js";

function make() {
  const db = new DatabaseSync(":memory:");
  const sql = { exec(q, ...b) {
    const st = db.prepare(q);
    const rows = st.columns().length ? st.all(...b) : (st.run(...b), []);
    return { toArray: () => rows };
  } };
  const clock = { time: jstMs("2026-11-29T23:58") };
  return { db, sql, clock, lg: new League(sql, () => clock.time) };
}

test("登録制限の識別子はJSTの日ごとに替わり、期限が来ると鍵と回数を削除する", async () => {
  const { db, clock, lg } = make();
  const ip = "ip:192.0.2.10";
  await Promise.all([lg.register(ip), lg.register(ip)]);
  const first = db.prepare("SELECT k, n, exp FROM reg_limits").get();
  assert.equal(first.n, 2);
  assert.ok(!first.k.includes("192.0.2.10"));
  assert.equal(first.exp, jstMs("2026-11-30T00:00") / 1000);
  clock.time = jstMs("2026-11-30T00:01");
  await lg.maintainRegistrationLimits();
  assert.equal(db.prepare("SELECT count(*) AS n FROM reg_limits").get().n, 0);
  assert.equal(db.prepare("SELECT count(*) AS n FROM reg_keys").get().n, 0);
  await lg.register(ip);
  const second = db.prepare("SELECT k, n FROM reg_limits").get();
  assert.notEqual(first.k, second.k);
  assert.equal(second.n, 1);
});

test("旧版で保存した登録回数は識別子に移行し、既存の登録を引き継ぐ", async () => {
  const { db, sql, clock, lg } = make();
  const { user_id, token } = await lg.register("ip:192.0.2.20");
  const until = Math.floor(clock.time / 1000) + 200;
  db.prepare("INSERT INTO reg_limits VALUES (?, ?, ?)").run("ip:192.0.2.1", 4, until);
  db.prepare("INSERT INTO reg_limits VALUES (?, ?, ?)").run("ip:192.0.2.2", 2, until - 500);
  const migrated = new League(sql, () => clock.time);
  await migrated.maintainRegistrationLimits();
  await migrated.maintainRegistrationLimits();
  assert.equal(db.prepare("SELECT count(*) AS n FROM reg_limits WHERE k LIKE 'ip:%'").get().n, 0);
  await migrated.register("ip:192.0.2.1");
  await assert.rejects(() => migrated.register("ip:192.0.2.1"), e => e.status === 429);
  assert.equal(await migrated.auth(token), user_id);
});
test("登録のない日も定期実行で期限切れの識別子と鍵を削除する", async () => {
  const { db, clock, lg } = make();
  await lg.register("ip:192.0.2.5");
  clock.time = jstMs("2026-11-30T00:05");
  const state = { env: {}, lg, vs: { settle: async () => {} } };
  const stub = { fetch: (url, init) => LeagueDO.prototype.fetch.call(state, new Request(url, init)) };
  await worker.scheduled({}, { LEAGUE: { idFromName: name => name, get: () => stub } });
  assert.equal(db.prepare("SELECT count(*) AS n FROM reg_limits").get().n, 0);
  assert.equal(db.prepare("SELECT count(*) AS n FROM reg_keys").get().n, 0);
});
