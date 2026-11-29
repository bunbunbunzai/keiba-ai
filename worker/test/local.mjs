import { DatabaseSync } from "node:sqlite";
import worker, { Limits } from "../src/index.js";

export function local(t, overrides = {}) {
  const db = new DatabaseSync(":memory:");
  const sql = {exec(query, ...params) {
    const st = db.prepare(query);
    const rows = st.columns().length ? st.all(...params) : (st.run(...params), []);
    return { toArray: () => rows };
  }};
  let alarmAt = null;
  const state = {blockConcurrencyWhile: fn => fn(), storage:{sql,
    setAlarm: async time => { alarmAt = time; }, transactionSync(fn) {
    db.exec("BEGIN");
    try { const result = fn(); db.exec("COMMIT"); return result; }
    catch (err) { db.exec("ROLLBACK"); throw err; }
  }}};
  const obj = new Limits(state);
  const env = { SITE_ORIGIN:"https://reader.invalid", ANTHROPIC_API_KEY:"mock-only", LIMIT_SEARCH_DAY:"1",
    LIMITS:{idFromName:n=>n,get:()=>({fetch:(u,i)=>obj.fetch(new Request(u,i))})}, ...overrides };
  const log = { models:[], materials:0 };
  let answer = () => ({content:[{type:"text",text:"回答"}], stop_reason:"end_turn",
    usage:{input_tokens:100, output_tokens:10, server_tool_use:{web_search_requests:0}}});
  const old = globalThis.caches;
  globalThis.caches = {default:{match:async()=>null,put:async()=>{}}};
  t.mock.method(globalThis,"fetch",async (url, init) => {
    if (String(url).startsWith(env.SITE_ORIGIN + "/askdata/")) {
      log.materials++; return Response.json({context:"レース資料",done:true});
    }
    if (String(url) !== "https://api.anthropic.com/v1/messages") throw Error("想定外の通信");
    const payload = JSON.parse(init.body);
    log.models.push(payload);
    const result = await answer(payload);
    return result instanceof Response ? result : Response.json(result);
  });
  t.after(()=>{globalThis.caches=old; db.close();});
  const ask = (body={}, headers={})=>worker.fetch(new Request("https://worker.invalid/ask",{
    method:"POST", headers:{"Content-Type":"application/json",Origin:env.SITE_ORIGIN,...headers},
    body:JSON.stringify({page:"/2026/11/28/tokyo/01r/",q:"レースについて教えて",...body})
  }),env);
  return {env,db,log,ask,nextAlarm: () => alarmAt, fireAlarm: async () => { alarmAt = null; await obj.alarm(); }, reply(fn){answer=fn}};
}
