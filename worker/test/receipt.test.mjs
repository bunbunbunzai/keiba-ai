import {test} from "node:test";
import assert from "node:assert/strict";
import {local} from "./local.mjs";
test("失敗した呼び出しの受付番号でログを照合できる",async t=>{
 const f=local(t), lines=[]; t.mock.method(console,"log", s=>lines.push(s));
 f.reply(()=>new Response("非表示の上流メッセージ",{status:503}));
 const one=await (await f.ask()).json();
 assert.match(one.receipt,/^[a-f0-9]{8}$/); assert.equal(JSON.parse(lines[0]).receipt,one.receipt);
 assert.deepEqual(Object.keys(JSON.parse(lines[0])).sort(),["kind","receipt","status"]);
 f.reply(()=>({content:[],stop_reason:"end_turn",usage:{input_tokens:20,output_tokens:0}}));
 const r=await f.ask(), two=await r.json(); assert.equal(r.status,502); assert.equal(two.debug,undefined);
 assert.match(two.error,new RegExp(two.receipt)); assert.ok(!lines.join("").includes("上流メッセージ"));
});

test("資料の一時障害と設定不足でも受付番号を示し、応答本文や例外文を記録しない", async t => {
  const f = local(t), lines = [];
  t.mock.method(console, "log", line => lines.push(JSON.parse(line)));
  t.mock.method(globalThis, "fetch", async () => new Response("保守中の詳細情報", { status: 503 }));
  const unavailable = await f.ask();
  assert.equal(unavailable.status, 502);
  const first = await unavailable.json();
  assert.deepEqual(lines[0], { kind: "race_data", status: 503, receipt: first.receipt });
  assert.match(first.error, new RegExp(first.receipt));
  f.env.ANTHROPIC_API_KEY = "";
  const unconfigured = await f.ask();
  assert.equal(unconfigured.status, 503);
  const second = await unconfigured.json();
  assert.deepEqual(lines[1], { kind: "configuration", status: 503, receipt: second.receipt });
  assert.match(second.error, new RegExp(second.receipt));
  assert.notEqual(first.receipt, second.receipt);
  assert.ok(!JSON.stringify([first, second, lines]).includes("詳細情報"));
});
