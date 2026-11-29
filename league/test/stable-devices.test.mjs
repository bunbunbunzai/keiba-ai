import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { runInNewContext } from "node:vm";

const page = readFileSync(new URL("../../site/league.py", import.meta.url), "utf8");
const js = page.split('JS = r"""')[1].split('"""')[0];

function browser({blockWrite = false, member = true} = {}) {
  const controls = new Map();
  const form = { querySelector(selector) {
    if (!controls.has(selector)) controls.set(selector, {});
    return controls.get(selector);
  } };
  const calls = [];
  const storage = new Map(member ? [["lg_token", "session-old"]] : []);
  const context = {
    document: { getElementById: () => ({ dataset: { api: "", page: "rules" } }), createElement: () => form },
    localStorage: { getItem: k => storage.get(k), setItem: (k,v) => { if (!blockWrite) storage.set(k,v); } },
    confirm: () => true,
    fetch: async (url, req) => {
      calls.push([url, req.headers.authorization, req.body && JSON.parse(req.body)]);
      if (url === "/api/me") return new Promise(() => {});  // 引き継ぎ後の厩舎の再描画
      const responses = {
        "/api/vs/transfer/issue": { code: "once" },
        "/api/vs/transfer/accept": { token: "session-new" },
        "/api/vs/devices/revoke-others": {},
      };
      return { json: async () => ({ ok: true, data: responses[url] }) };
    },
  };
  // ページが生成する実際の JS を、通信と端末ストレージだけ差し替えて実行する。
  runInNewContext(js.replace(/\}\)\(\);\s*$/, "globalThis.formForTest=deviceForm;})();"), context);
  return { controls, form: context.formForTest(member), calls, storage };
}

test("厩舎には引き継ぎコードだけを表示し、他端末失効には保存済みの新しい認証値を使う", async () => {
  const b = browser();
  assert.doesNotMatch(b.form.innerHTML, /session-old/);
  await b.controls.get("#issue").onclick();
  assert.equal(b.controls.get("#code").textContent, "once");
  await b.controls.get("#revoke").onclick();
  assert.equal(b.storage.get("lg_token"), "session-new");
  assert.deepEqual(b.calls.at(-1), ["/api/vs/devices/revoke-others", "Bearer session-new", {}]);
});

test("未登録の端末でも厩舎を引き継げる", async () => {
  const b = browser({member: false});
  b.controls.get("#rc").value = "once";
  await b.controls.get("#rcb").onclick();
  assert.equal(b.storage.get("lg_token"), "session-new");
  assert.deepEqual(b.calls, [
    ["/api/vs/transfer/accept", undefined, {code: "once"}],
    ["/api/me", "Bearer session-new", undefined],
  ]);
});

test("新しい認証値を保存できないブラウザでは他端末を失効させない", async () => {
  const b = browser({blockWrite: true});
  await b.controls.get("#revoke").onclick();
  assert.equal(b.storage.get("lg_token"), "session-old");
  assert.deepEqual(b.calls.map(([p]) => p), ["/api/vs/transfer/issue", "/api/vs/transfer/accept"]);
  assert.match(b.controls.get("#device-msg").textContent, /保存/);
});
