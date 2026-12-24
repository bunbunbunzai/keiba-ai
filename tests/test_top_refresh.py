"""トップページは自分では再読み込みしない。新しい結果が出たら知らせを出し、読者がボタンを押したときだけ読み直す（監査 H1）。"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site"))
import build

# 生成した app.js から「更新の見張り」の即時関数を取り出し、架空のトップページで動かす。
HARNESS = r"""
const vm = require('node:vm'), assert = require('node:assert/strict');
const js = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const start = js.indexOf('(function(){var b=document.body.dataset.built;');
const end = js.indexOf("\ndocument.querySelectorAll('.races li[data-post]')", start);
assert.ok(start >= 0 && end > start, '更新の見張りの関数が見つからない');
const code = js.slice(start, end);

function page(opt) {
  const el = () => ({style:{}, dataset:{}, children:[], attrs:{}, listeners:{},
    setAttribute(k, v){this.attrs[k] = v;}, appendChild(c){this.children.push(c); return c;},
    insertBefore(c){this.children.unshift(c); return c;},
    addEventListener(t, f){this.listeners[t] = f;}});
  const row = (href, done, conf, fin) => ({dataset:Object.assign({post:'202612241500', conf: conf || 'B'}, fin ? {fin:'1'} : {}),
    querySelector(s){return s === 'a' ? {getAttribute(){return href;}} : (done ? {} : null);}});
  const rows = opt.rows.map(r => row(...r));
  const today = Object.assign(el(), {dataset:{date:'20261224'}});
  const timers = [], fetched = [], reloads = [];
  const document = {body:{dataset:{built:new Date().toISOString()}}, activeElement:null,
    visibilityState: opt.hidden ? 'hidden' : 'visible', createElement: el,
    querySelector(s){return s === '.today' ? today : s === '.races li[data-post]' ? (rows[0] || null) : null;},
    querySelectorAll(s){return s === '.races li[data-post]' ? rows : [];}};
  const ctx = {document, Date, JSON, Math, console,
    location:{reload(){reloads.push(1);}},
    setInterval(f, ms){timers.push([f, ms]); return timers.length;}, clearInterval(){},
    fetch: async (u, o) => {fetched.push([u, o]); return {ok:true, json: async () => opt.data || {}};}};
  vm.runInNewContext(code, ctx);
  return {today, timers, fetched, reloads,
    async tick(n){for (let i = 0; i < n; i++){for (const [f] of timers) f(); await new Promise(r => setImmediate(r));}},
    notice(){return today.children.find(c => /fresh/.test(c.className || ''));}};
}
const R = {state:'final', win:[[1, 210]]};  // 結果が出たレース
const P1 = '/2026/12/24/nakayama/01r/', P2 = '/2026/12/24/nakayama/02r/';
(async () => {
  const want = process.argv[1];
  if (want === 'no_auto_reload') {
    // 結果待ちのレースがあり、新しい結果も出ている。それでも何時間たっても勝手には読み直さない。
    const p = page({rows:[[P1, true], [P2, false]], data:{[P1]:R, [P2]:R}});
    await p.tick(40);
    assert.equal(p.reloads.length, 0, '読者が何もしていないのに再読み込みした');
  } else if (want === 'notice_and_button') {
    const p = page({rows:[[P1, true], [P2, false]], data:{[P1]:R, [P2]:R}});
    await p.tick(1);
    assert.equal(p.fetched[0][0], '/vsdata/20261224.json');
    assert.equal(p.fetched[0][1].cache, 'no-store');
    const n = p.notice();
    assert.ok(n, '新しい結果の知らせが出ていない');
    const btn = n.children.find(c => c.textContent === '最新の状態に更新');
    assert.ok(btn && btn.listeners.click, '「最新の状態に更新」のボタンが無い');
    assert.equal(p.reloads.length, 0);
    btn.listeners.click();
    assert.equal(p.reloads.length, 1, 'ボタンを押しても読み直さない');
    await p.tick(5);
    assert.equal(p.today.children.filter(c => /fresh/.test(c.className || '')).length, 1, '知らせが重複した');
    assert.equal(p.fetched.length, 1, '知らせを出したあとも取りに行っている');
  } else if (want === 'nothing_new') {
    // 画面に出ている結果と同じ（2Rはまだ）。知らせは出さない。
    const p = page({rows:[[P1, true], [P2, false]], data:{[P1]:R}});
    await p.tick(3);
    assert.equal(p.notice(), undefined);
    assert.equal(p.reloads.length, 0);
  } else if (want === 'hidden_tab') {
    const p = page({rows:[[P2, false]], data:{[P2]:R}, hidden:true});
    await p.tick(3);
    assert.equal(p.fetched.length, 0, '見えていないタブで通信した');
    assert.equal(p.notice(), undefined);
  } else if (want === 'skipped_race') {
    // 見送りのレースは一覧に結果の印が付かないので、結果が出ていても知らせない（出し続けてしまう）。
    const p = page({rows:[[P1, false, '見送り'], [P2, false]], data:{[P1]:R}});
    await p.tick(3);
    assert.equal(p.notice(), undefined);
  } else if (want === 'no_bet_race') {
    // 買い目の無いレースは、結果が出ても一覧に的中・不的中の印が付かない（data-fin だけ付く）。更新しても知らせが消えない、を防ぐ。
    const p = page({rows:[[P1, false, 'B', true], [P2, false]], data:{[P1]:R}});
    await p.tick(3);
    assert.equal(p.notice(), undefined, '画面に反映済みの結果で知らせを出した');
    // 買い目の無いレースでも、画面を作ったあとに結果が出たら知らせる
    const q = page({rows:[[P1, false, 'B', false]], data:{[P1]:R}});
    await q.tick(1);
    assert.ok(q.notice());
  } else if (want === 'empty_result') {
    // 結果のページは取れたが、着順も払戻もまだ無い。読み直しても何も変わらないので知らせない。取りやめは知らせる。
    const p = page({rows:[[P1, false]], data:{[P1]:{state:'pending', fin:{}, win:[]}}});
    await p.tick(3);
    assert.equal(p.notice(), undefined);
    const q = page({rows:[[P1, false]], data:{[P1]:{state:'void', fin:{}, win:[]}}});
    await q.tick(1);
    assert.ok(q.notice());
  } else if (want === 'all_done') {
    const p = page({rows:[[P1, true], [P2, true]], data:{[P1]:R, [P2]:R}});
    await p.tick(3);
    assert.equal(p.fetched.length, 0, '全レース確定後も取りに行っている');
  } else throw new Error('unknown case ' + want);
})().catch(e => {console.error(e); process.exitCode = 1;});
"""


def run(case):
    r = subprocess.run(["node", "-e", HARNESS, case], input=json.dumps(build.JS), text=True, capture_output=True)
    assert r.returncode == 0, r.stderr[-1500:]


def test_top_page_never_reloads_by_itself():
    run("no_auto_reload")


def test_new_result_shows_a_notice_and_the_button_reloads():
    run("notice_and_button")


def test_no_notice_while_nothing_new():
    run("nothing_new")


def test_hidden_tab_does_not_fetch():
    run("hidden_tab")


def test_skipped_race_does_not_trigger_the_notice():
    run("skipped_race")


def test_race_without_bets_does_not_keep_the_notice():
    run("no_bet_race")


def test_result_page_without_payouts_is_not_new():
    run("empty_result")


def test_row_tells_whether_the_result_is_on_the_page():
    p = {"race_id": "r", "confidence": "B", "marks": {"◎": 1}, "bets": [], "_race": {"venue": "大井", "race_no": 1, "horses": []}}
    assert "data-fin" not in build.race_item("20261224", dict(p))
    assert "data-fin" not in build.race_item("20261224", {**p, "_result": {"rows": [], "payouts": {}}})
    done = {**p, "_result": {"rows": [{"number": 1, "finish": "1"}], "payouts": {"単勝": [{"combo": "1", "yen": 210}]}}}
    assert "data-fin='1'" in build.race_item("20261224", done)


def test_stops_checking_when_every_race_is_settled():
    run("all_done")


def test_app_js_has_no_timed_reload():
    """location.reload() は、読者がボタンを押したときの処理の中にだけある。"""
    import re
    for m in re.finditer(r"location\.reload\(\)", build.JS):
        before = build.JS[max(0, m.start() - 60):m.start()]
        assert "addEventListener('click'" in before, before
