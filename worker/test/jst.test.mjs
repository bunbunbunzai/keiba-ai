import {test} from "node:test";
import assert from "node:assert/strict";
import {local} from "./local.mjs";
import {readFileSync} from "node:fs";
test("JSTの日付と受付回数を返し、端末の過去回数による受付停止を外す",async t=>{
 const f=local(t); const value=await (await f.ask()).json();
 assert.equal(value.quota.day,new Date(Date.now()+9*3600e3).toISOString().slice(0,10));
 assert.equal(value.quota.used,1);
 const src=readFileSync(new URL("../../site/build.py",import.meta.url),"utf8");
 assert.ok(!src.includes("if(n>=30)")); assert.ok(src.includes("key(j.quota.day)"));
 const fn=src.match(/function key\(day\)\{[^\n]+/)[0];
 const key=Function(fn+"; return key;")(); assert.notEqual(key("2026-02-11"),key("2026-12-01"));
});
test("設定した日次上限を受付結果と画面に使う", async t => {
  const f = local(t, { LIMIT_IP_DAY: "1" });
  const first = await (await f.ask()).json();
  assert.equal(first.quota.limit, 1);
  const response = await f.ask();
  const denied = await response.json();
  assert.equal(response.status, 429);
  assert.equal(denied.quota.used, 1);
  assert.match(denied.error, /1回/);
  assert.doesNotMatch(denied.error, /30回/);
  const site = readFileSync(new URL("../../site/build.py", import.meta.url), "utf8");
  assert.doesNotMatch(site, /localStorage\.getItem\(key\(\)\)|1日30回までです/);
});

test("受付後に回答を作れなかった質問も受付済みの回数を返す", async t => {
  const f = local(t);
  f.reply(() => new Response("", { status: 503 }));
  t.mock.method(console, "log", () => {});
  const failed = await (await f.ask()).json();
  assert.equal(failed.quota.used, 1);
  assert.equal(failed.quota.limit, 30);
});
