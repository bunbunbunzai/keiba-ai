import { test } from "node:test";
import assert from "node:assert/strict";
import { local } from "./local.mjs";

test("切替中の旧Workerは新たに検索せず、応答待ちだった検索の実績は引き継ぐ", async t => {
  const f = local(t);
  const day = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10).replace(/-/g, "");
  const key = "search:" + day;
  const object = f.env.LIMITS.get(f.env.LIMITS.idFromName("global"));
  const send = async body => (await object.fetch("https://limits/", {
    method: "POST", body: JSON.stringify(body),
  })).json();
  assert.ok((await send({ peek: key })).n >= 100);
  assert.ok((await send({ add: { k: key, n: 1, ttl: 86400 } })).ok);
  await f.ask();
  assert.equal(f.log.models[0].tools, undefined);
});

test("検索回数が欠けた応答では、継続も次の質問も検索枠を再利用しない", async t => {
  const f = local(t);
  f.reply(() => ({
    content: [{ type: "text", text: "回答" }],
    stop_reason: f.log.models.length === 1 ? "pause_turn" : "end_turn",
    usage: { input_tokens: 100, output_tokens: 4 },
  }));
  await f.ask();
  await f.ask();
  assert.deepEqual(f.log.models.map(m => Boolean(m.tools)), [true, false, false]);
});

test("旧版で当日計上した検索を新しい予約台帳の残数に反映する", async t => {
  const f = local(t);
  const now = new Date(Date.now() + 9 * 3600e3);
  const day = now.toISOString().slice(0, 10).replace(/-/g, "");
  f.db.prepare("INSERT INTO c VALUES (?, 1, ?)").run("search:" + day, Math.floor(Date.now() / 1000) + 86400);
  await f.ask();
  assert.equal(f.log.models[0].tools, undefined);
});

test("日次1枠は前の質問が終わるまで予約され、未使用の精算後に戻る",async t=>{
  const f=local(t); let resume, started;
  const ready=new Promise(r=>{started=r});
  f.reply(async ()=>{if(!resume){started(); await new Promise(r=>{resume=r})}
    return {content:[{type:"text",text:"回答"}],stop_reason:"end_turn",usage:{input_tokens:20,output_tokens:3,server_tool_use:{web_search_requests:0}}};
  });
  const first=f.ask(); await ready;
  const second=await f.ask(); resume(); await first;
  assert.equal(second.status,200);
  assert.deepEqual(f.log.models.map(m=>!!m.tools),[true,false]);
  await f.ask(); assert.ok(f.log.models[2].tools);
});
test("利用量を取得できなかった呼び出しは検索枠を戻さない",async t=>{
  const f=local(t); f.reply(()=>new Response(null,{status:503}));
  await f.ask(); await f.ask();
  assert.deepEqual(f.log.models.map(m=>!!m.tools),[true,false]);
});
