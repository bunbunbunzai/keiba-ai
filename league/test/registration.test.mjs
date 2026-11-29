import { test } from "node:test";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { readFileSync } from "node:fs";
import { League, jstMs } from "../src/core.js";
import { LeagueDO } from "../src/index.js";
import { MIN_PICKS } from "../src/versus.js";

test("配備設定は下限なし（月1戦から公式順位）。コード上の既定は月5戦。自分の成績は1戦から確認できる", () => {
  assert.equal(MIN_PICKS, 5);
  assert.equal(LeagueDO.prototype.vsMin.call({ env: {} }), 5);
  assert.equal(LeagueDO.prototype.vsMin.call({ env: { VS_MIN_PICKS: "12" } }), 12);
  const config = readFileSync(new URL("../wrangler.toml", import.meta.url), "utf8");
  assert.match(config, /^VS_MIN_PICKS = "1"$/m);  // 運営判断（2026-11-19）で下限なし
  const page = readFileSync(new URL("../../site/versus.py", import.meta.url), "utf8");
  assert.match(page, /参加名義数/);
  const guide = readFileSync(new URL("../../worker/src/index.js", import.meta.url), "utf8");
  for (const text of [page, guide]) {
    assert.match(text, /自分の成績は月1戦から/);
    assert.match(text, /公式順位に必要なレース数はランキング表/);
    assert.doesNotMatch(text, /レース数の下限は|1〜2分で/);
  }
});

test("接続元が取得できないときも登録上限を共有する", async () => {
  const db = new DatabaseSync(":memory:");
  const sql = { exec(q, ...b) {
    const st = db.prepare(q);
    const rows = st.columns().length ? st.all(...b) : (st.run(...b), []);
    return { toArray: () => rows };
  } };
  const league = new League(sql, () => jstMs("2026-11-29T10:00"));
  for (let i = 0; i < 5; i++) await league.register();
  await assert.rejects(() => league.register(""), e => e.status === 429);
  assert.equal(db.prepare("SELECT count(*) AS n FROM users").get().n, 5);
});
