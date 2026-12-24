import {test} from "node:test";
import assert from "node:assert/strict";
import {local} from "./local.mjs";
import worker from "../src/index.js";
test("受付元、本文量、入力型、入口枠をレース資料の取得前に確認する",async t=>{
 const f=local(t,{LIMIT_IP_MIN:"1"});
 assert.equal((await f.ask({}, {Origin:"http://localhost:1234"})).status,403);
 assert.equal((await f.ask({q:2})).status,400);
 assert.equal((await f.ask({q:"あ".repeat(3000)})).status,413);
 assert.equal(f.log.materials,0);
 assert.equal((await f.ask()).status,200); assert.equal((await f.ask()).status,429);
 assert.equal(f.log.materials,1);
});

test("開発用の受付元を明示した場合だけ許可し、JSON の形式を確認する", async t => {
  const origin = "http://localhost:8000";
  const f = local(t, { DEV_ORIGIN: origin });
  assert.equal((await f.ask({}, { Origin: origin, "Content-Type": "application/json; charset=utf-8" })).status, 200);
  assert.equal((await f.ask({}, { Origin: origin, "Content-Type": "text/plain" })).status, 415);
  assert.equal(f.log.materials, 1);
});

test("長さの予告がない分割本文も UTF-8 のバイト数で制限する", async t => {
  const f = local(t);
  const encoder = new TextEncoder();
  const chunks = ['{"q":"', "馬".repeat(1400), "馬".repeat(1400), '"}'];
  const stream = new ReadableStream({
    pull(controller) {
      if (chunks.length) controller.enqueue(encoder.encode(chunks.shift()));
      else controller.close();
    },
  });
  const req = new Request("https://worker.invalid/ask", {
    method: "POST", headers: { "content-type": "application/json", Origin: f.env.SITE_ORIGIN }, body: stream, duplex: "half",
  });
  assert.equal(req.headers.has("content-length"), false);
  assert.equal((await worker.fetch(req, f.env)).status, 413);
  assert.equal(f.log.materials, 0);
  assert.equal(f.db.prepare("SELECT count(*) n FROM c").get().n, 0);
});
