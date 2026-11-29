import {test} from "node:test";
import assert from "node:assert/strict";
import {local} from "./local.mjs";
import {readFileSync} from "node:fs";
test("サーバーが保存した同じレースの履歴だけを直近の会話として使う",async t=>{
 const f=local(t);
 const first=await (await f.ask({history:[{q:"前の質問",a:"過去の回答"}]})).json();
 assert.equal(f.log.models[0].messages.length,1);
 assert.ok(first.conversation);
 await f.ask({conversation:first.conversation});
 assert.equal(f.log.models[1].messages[1].content,"回答");
 await f.ask({page:"/2026/11/28/tokyo/02r/",conversation:first.conversation});
 assert.equal(f.log.models[2].messages.length,1);
 f.db.prepare("UPDATE ask_history SET exp=0").run();
 await f.ask({conversation:first.conversation});
 assert.equal(f.log.models[3].messages.length,1);
});
test("直近の会話だけを最初の回答から30分で失効させ、閲覧がなくても削除する", async t => {
  let now = Date.UTC(2026, 10, 29, 3);
  t.mock.method(Date, "now", () => now);
  const f = local(t);
  const start = now;
  const first = await (await f.ask()).json();
  assert.equal(f.nextAlarm(), start + 1800000);
  now += 20 * 60000;
  await f.ask({ conversation: first.conversation });
  const other = await (await f.ask({ page: "/2026/11/28/tokyo/02r/" })).json();
  assert.equal(f.nextAlarm(), start + 1800000);
  now = start + 1800000;
  await f.fireAlarm();
  const remaining = f.db.prepare("SELECT id FROM ask_history").all();
  assert.deepEqual(remaining.map(r => r.id), [other.conversation]);
  assert.equal(f.nextAlarm(), start + 50 * 60000);
  now = start + 50 * 60000;
  await f.fireAlarm();
  assert.equal(f.db.prepare("SELECT count(*) AS n FROM ask_history").get().n, 0);
  assert.equal(f.nextAlarm(), null);
  const site = readFileSync(new URL("../../site/build.py", import.meta.url), "utf8");
  assert.match(site, /会話開始から30分/);
  assert.doesNotMatch(site, /本サイトは質問の内容を保存しません/);
});

test("同じ会話が続いても保存するのは直近3往復だけ", async t => {
  const f = local(t);
  let conversation = null;
  for (const q of ["一つ目", "二つ目", "三つ目", "四つ目"]) {
    conversation = (await (await f.ask({ q, conversation })).json()).conversation;
  }
  const rows = f.db.prepare("SELECT turns FROM ask_history").all();
  assert.equal(rows.length, 1);
  assert.deepEqual(JSON.parse(rows[0].turns).map(turn => turn.q), ["二つ目", "三つ目", "四つ目"]);
});
