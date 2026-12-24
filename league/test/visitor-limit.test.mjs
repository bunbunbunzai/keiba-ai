import test from "node:test";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import worker, { LeagueDO } from "../src/index.js";
import { ipKey } from "../src/core.js";

function make(t) {
  t.mock.method(Date, "now", () => Date.parse("2026-11-28T18:00:00+09:00"));
  const db = new DatabaseSync(":memory:");
  const sql = { exec(query, ...params) {
    const st = db.prepare(query);
    const rows = st.all(...params);
    return { toArray: () => rows };
  } };
  const league = new LeagueDO({ storage: { sql, transactionSync: f => f() } }, {});
  const send = (op, ip, token = "", args = {}) => league.fetch(new Request("https://do.invalid/", {
    method: "POST", body: JSON.stringify({ op, args, token, ip }),
  }));
  return { db, league, send };
}
const text = async res => (await res.json()).error || "";

test("未登録の1人が連続で送っても、別の人の新規登録と端末の引き継ぎは止まらない", async t => {
  const { send } = make(t);
  // 1つの送信元から、1分間の更新の枠（30回）を使い切るまで登録を送る
  for (let i = 0; i < 30; i++) await send("register", "192.0.2.1");
  const blocked = await send("register", "192.0.2.1");
  assert.equal(blocked.status, 429);
  assert.match(await text(blocked), /更新が続いています/);
  // 別の送信元の人は、今までどおり登録できる
  const other = await send("register", "192.0.2.2");
  assert.equal(other.status, 200);
  // 端末の引き継ぎ（番号の入力）も、回数の枠では止まらない（番号が違うという返事になる）
  const accept = await send("vs.transfer.accept", "192.0.2.3", "", { code: "000000" });
  assert.doesNotMatch(await text(accept), /更新が続いています/);
});

test("無効なトークンを付けた要求も、送信元ごとに数える", async t => {
  const { send } = make(t);
  for (let i = 0; i < 31; i++) await send("vs.name", "192.0.2.1", "no-such-token", { name: "あ" });
  assert.match(await text(await send("vs.name", "192.0.2.1", "no-such-token", { name: "あ" })), /更新が続いています/);
  assert.equal((await send("register", "192.0.2.2")).status, 200);
});

test("回数制限の表に、送信元のIPアドレスそのものは残さない", async t => {
  const { db, send } = make(t);
  await send("register", "192.0.2.77");
  const keys = db.prepare("SELECT k FROM update_limits").all().map(r => r.k);
  assert.ok(keys.length >= 2);
  assert.ok(keys.every(k => !k.includes("192.0.2.77")), keys.join(" "));
});

test("送信元が分からない要求は、今までどおり1つの枠で数える", async t => {
  const { send } = make(t);
  for (let i = 0; i < 30; i++) await send("vs.transfer.accept", "", "", { code: "000000" });
  assert.match(await text(await send("vs.transfer.accept", "", "", { code: "000000" })), /更新が続いています/);
});

test("IPv6 は /64 にまとめ、IPv4 はそのまま", () => {
  assert.equal(ipKey("2001:db8:1:2::1"), ipKey("2001:0db8:0001:0002:aaaa:bbbb:cccc:dddd"));
  assert.notEqual(ipKey("2001:db8:1:2::1"), ipKey("2001:db8:1:3::1"));
  assert.equal(ipKey("203.0.113.5"), "203.0.113.5");
  assert.equal(ipKey("::ffff:203.0.113.5"), "203.0.113.5");
  assert.equal(ipKey(""), "");
});

test("入口の Worker は、IPv6 の送信元を /64 にまとめて渡す", async () => {
  const seen = [];
  const env = { VS_PUBLIC: "1", LEAGUE: { idFromName: n => n, get: () => ({ fetch: async (u, init) => {
    seen.push(JSON.parse(init.body).ip); return Response.json({ ok: true, data: {} });
  } }) } };
  const post = ip => worker.fetch(new Request("https://unit.invalid/api/register", {
    method: "POST", headers: { "CF-Connecting-IP": ip }, body: "{}",
  }), env);
  await post("2001:db8:1:2::1"); await post("2001:db8:1:2:ffff::9"); await post("198.51.100.7");
  assert.equal(seen[0], seen[1]);
  assert.equal(seen[2], "198.51.100.7");
});
