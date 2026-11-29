import { test } from "node:test";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { createHash } from "node:crypto";
import { LeagueDO, default as worker } from "../src/index.js";

function fixture() {
  const db = new DatabaseSync(":memory:");
  // 配備前と同じ利用者・ランキング名・投票を残した状態から始める。
  db.exec("CREATE TABLE users (id TEXT PRIMARY KEY, token_hash TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL)");
  const old = "old-browser-token";
  db.prepare("INSERT INTO users VALUES (?, ?, ?)").run("reader", createHash("sha256").update(old).digest("hex"), "2026-11-01");
  const sql = { exec(q, ...args) { const rows = db.prepare(q).all(...args); return { toArray: () => rows }; } };
  const state = { storage: { sql, transactionSync(fn) {
    db.exec("SAVEPOINT operation");
    try { const result = fn(); db.exec("RELEASE operation"); return result; }
    catch (err) { db.exec("ROLLBACK TO operation; RELEASE operation"); throw err; }
  } } };
  const env = { SITE_ORIGIN: "https://local.invalid", VS_PUBLIC: "1" };
  let object;
  const restart = () => { object = new LeagueDO(state, env); };
  restart();
  object.vs.saveName("reader", "テスト読者");
  env.LEAGUE = { idFromName: () => "league", get: () => ({
    fetch: (url, init) => object.fetch(new Request(url, init)),
  }) };
  async function api(path, token, body) {
    const headers = token ? { authorization: "Bearer " + token } : {};
    const resp = await worker.fetch(new Request("https://local.invalid/api/vs/" + path, {
      method: body ? "POST" : "GET", headers, body: body && JSON.stringify(body),
    }), env);
    return { status: resp.status, ...await resp.json() };
  }
  return { old, api, restart, db, clock: (time) => { object.lg.now = () => time; } };
}

test("既存の名義を別端末に引き継ぎ、各端末で独立した認証値を使う", async () => {
  const f = fixture();
  assert.equal((await f.api("me", f.old)).data.name, "テスト読者");
  const issue = await f.api("transfer/issue", f.old, {});
  assert.equal(issue.status, 200);
  const { code } = issue.data;
  assert.notEqual(code, f.old);
  assert.equal((await f.api("me", code)).status, 401);
  const attempts = await Promise.all([0, 1].map(() => f.api("transfer/accept", null, { code })));
  assert.deepEqual(attempts.map(x => x.status).sort(), [200, 400]);
  const token = attempts.find(x => x.ok).data.token;
  assert.notEqual(token, f.old);
  assert.notEqual(token, code);
  f.restart();
  for (const t of [f.old, token]) assert.equal((await f.api("me", t)).data.name, "テスト読者");
  assert.equal((await f.api("transfer/accept", null, { code: f.old })).status, 400);
  f.db.close();
});

test("コードの再発行と10分の期限", async () => {
  const f = fixture();
  f.clock(1_000_000);
  const first = await f.api("transfer/issue", f.old, {});
  assert.equal(first.status, 200);
  const second = await f.api("transfer/issue", f.old, {});
  assert.equal((await f.api("transfer/accept", null, { code: first.data.code })).status, 400);
  f.clock(1_600_000);
  assert.equal((await f.api("transfer/accept", null, { code: second.data.code })).status, 400);
  assert.equal((await f.api("me", f.old)).status, 200);
  f.db.close();
});

test("他端末を失効させても新しい端末の名義・旧投票は残る", async () => {
  const f = fixture();
  f.db.prepare("INSERT INTO vs_picks (user_id, path, date, number, post, label, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)").run(
    "reader", "/race/test/", "20261101", 1, "202611011500", "テスト", "2026-11-01");
  async function device() {
    const issued = await f.api("transfer/issue", f.old, {});
    assert.equal(issued.status, 200);
    return (await f.api("transfer/accept", null, { code: issued.data.code })).data.token;
  }
  const other = await device(), here = await device();
  const pending = (await f.api("transfer/issue", other, {})).data.code;
  for (let i = 0; i < 2; i++) assert.equal((await f.api("devices/revoke-others", here, {})).status, 200);
  f.restart();
  assert.equal((await f.api("me", f.old)).status, 401);
  assert.equal((await f.api("me", other)).status, 401);
  assert.equal((await f.api("transfer/accept", null, { code: pending })).status, 400);
  assert.equal((await f.api("me", here)).data.name, "テスト読者");
  assert.equal((await f.api("history", here)).data.picks[0].number, 1);
  f.db.close();
});
