import { test } from "node:test";
import assert from "node:assert/strict";
import { local } from "./local.mjs";

test("最初の送信を予算で断ったときは検索予約を返す", async t => {
  const f = local(t, { QUESTION_INPUT_BYTES: "32" });
  assert.equal((await f.ask()).status, 429);
  assert.equal(f.db.prepare("SELECT used FROM ask_search").get().used, 0);
  f.env.QUESTION_INPUT_BYTES = "98304";
  await f.ask();
  assert.ok(f.log.models[0].tools);
});

test("継続で通信に失敗しても判明済みの検索とトークンを記録する", async t => {
  const f = local(t);
  f.reply(() => f.log.models.length === 1 ? {
    content: [{ type: "text", text: "途中" }], stop_reason: "pause_turn",
    usage: { input_tokens: 100, output_tokens: 7, server_tool_use: { web_search_requests: 1 } },
  } : new Response(null, { status: 503 }));
  assert.equal((await f.ask()).status, 502);
  assert.equal(f.db.prepare("SELECT used FROM ask_search").get().used, 1);
  const turns = f.db.prepare("SELECT actual_out, max_out FROM ask_calls ORDER BY turn").all();
  assert.deepEqual(turns.map(t => t.actual_out), [7, null]);
  assert.equal(turns[1].max_out, 1193);
});

test("継続では前回の出力と検索を引いてから呼ぶ",async t=>{
  const f=local(t,{MAX_ANSWER_TOKENS:"12"});
  f.reply(()=>({content:[{type:"text",text:"前半"}],stop_reason:"pause_turn",
    usage:{input_tokens:80,output_tokens:7,server_tool_use:{web_search_requests:f.log.models.length===1?1:0}}}));
  await f.ask(); assert.deepEqual(f.log.models.map(m=>m.max_tokens),[12,5]); assert.equal(f.log.models[1].tools,undefined);
});
test("最終入力を収められない質問はモデルを呼ばずに止まる",async t=>{
  const f=local(t,{QUESTION_INPUT_BYTES:"32"}); await f.ask(); assert.equal(f.log.models.length,0);
});
test("サイト日次の出力予算を先に確保し、確定した使用量を記録する",async t=>{
  const f=local(t,{MAX_ANSWER_TOKENS:"12",DAILY_OUTPUT_TOKENS:"12"});
  await f.ask(); await f.ask(); assert.deepEqual(f.log.models.map(m=>m.max_tokens),[12,2]);
  const row=f.db.prepare("SELECT SUM(actual_out) AS n FROM ask_calls").get();
  assert.ok(row.n>=10);
});
