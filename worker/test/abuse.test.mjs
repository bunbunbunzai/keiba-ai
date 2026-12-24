import {test} from "node:test";
import assert from "node:assert/strict";
import {local} from "./local.mjs";
import worker from "../src/index.js";

// Origin を付けない要求（ブラウザ以外のプログラムからの直接の送信）を1件作る。
const bare = (env, headers = {}) => worker.fetch(new Request("https://worker.invalid/ask", {
  method: "POST", headers: { "Content-Type": "application/json", ...headers },
  body: JSON.stringify({ page: "/2026/11/28/tokyo/01r/", q: "レースについて教えて" }),
}), env);

test("Origin の無い要求は、資料の取得にもモデルにも進まず 403 になる", async t => {
  const f = local(t);
  const res = await bare(f.env);
  assert.equal(res.status, 403);
  assert.equal(f.log.materials, 0);
  assert.equal(f.log.models.length, 0);
  assert.equal(f.db.prepare("SELECT count(*) n FROM c").get().n, 0);
});

test("サイトからの要求（Origin がサイトのもの）は今までどおり通る", async t => {
  const f = local(t);
  assert.equal((await f.ask()).status, 200);
  assert.equal((await f.ask({}, { Origin: "https://evil.invalid" })).status, 403);
});

test("開発用の受付元を設定した環境だけ、Origin の無い要求（curl など）も通す", async t => {
  const f = local(t, { DEV_ORIGIN: "http://localhost:8000" });
  assert.equal((await bare(f.env)).status, 200);
  assert.equal((await f.ask({}, { Origin: "https://evil.invalid" })).status, 403);
});

test("IPv6 は同じ /64 の中でアドレスを変えても、同じ利用者として数える", async t => {
  const f = local(t, { LIMIT_IP_MIN: "2" });
  const from = ip => f.ask({}, { "CF-Connecting-IP": ip });
  assert.equal((await from("2001:db8:1:2::1")).status, 200);
  assert.equal((await from("2001:db8:1:2:aaaa:bbbb:cccc:dddd")).status, 200);
  assert.equal((await from("2001:0db8:0001:0002:ffff:ffff:ffff:ffff")).status, 429);
  // 別の /64 は別の利用者
  assert.equal((await from("2001:db8:1:3::1")).status, 200);
});

test("IPv6 の1日の回数も /64 でまとめる", async t => {
  const f = local(t, { LIMIT_IP_DAY: "2", LIMIT_IP_MIN: "100" });
  const from = ip => f.ask({}, { "CF-Connecting-IP": ip });
  assert.equal((await from("2400:4050:1:2::1")).status, 200);
  assert.equal((await from("2400:4050:1:2::2")).status, 200);
  const third = await from("2400:4050:1:2::3");
  assert.equal(third.status, 429);
  assert.match((await third.json()).error, /今日の質問は2回まで/);
});

test("IPv4 はアドレスごとに数える（従来どおり）", async t => {
  const f = local(t, { LIMIT_IP_MIN: "1" });
  const from = ip => f.ask({}, { "CF-Connecting-IP": ip });
  assert.equal((await from("203.0.113.1")).status, 200);
  assert.equal((await from("203.0.113.2")).status, 200);
  assert.equal((await from("203.0.113.1")).status, 429);
  // IPv4 を IPv6 の形で書いたものは、同じ IPv4 として数える
  assert.equal((await from("::ffff:203.0.113.2")).status, 429);
});
