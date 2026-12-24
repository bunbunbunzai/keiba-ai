"""サイト内検索と「あなたの成績」で、データの文字列を HTML として解釈させない（監査 M3）。

検索の名前（馬名・レース名）には、地方競馬の個人協賛レース名のように外部が自由に決める文字列が入る。
それを innerHTML にそのまま入れていた。
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site"))
import build

SEARCH = r"""
const vm = require('node:vm'), assert = require('node:assert/strict');
const js = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const start = js.indexOf("(function(){var f=document.querySelector('.srch')");
const tail = "sr.hidden=false;}})();";
const end = js.indexOf(tail, start) + tail.length;
assert.ok(start >= 0 && end > start, '検索の関数が見つからない');
(async () => {
  const index = JSON.parse(process.argv[1]);
  const sr = {hidden: true, innerHTML: ''};
  const document = {querySelector(){return null;}, getElementById(id){return id === 'sr' ? sr : null;}};
  const ctx = {document, URLSearchParams, location: {search: '?q=' + encodeURIComponent(process.argv[2])},
    setTimeout, clearTimeout, fetch: async () => ({json: async () => index})};
  vm.runInNewContext(js.slice(start, end), ctx);
  await new Promise(r => setImmediate(r)); await new Promise(r => setImmediate(r));
  process.stdout.write(sr.innerHTML);
})().catch(e => {console.error(e); process.exitCode = 1;});
"""


def search(index, q):
    r = subprocess.run(["node", "-e", SEARCH, json.dumps(index), q], input=json.dumps(build.JS), text=True, capture_output=True)
    assert r.returncode == 0, r.stderr[-1500:]
    return r.stdout


def test_search_result_shows_markup_in_a_name_as_text():
    html = search({"r": [["/2026/12/24/kochi/07r/", "12/24 高知7R"]],
                   "e": [["記念<img src=x onerror=alert(1)>杯", "レース", 0]]}, "記念")
    assert "<img" not in html
    assert "記念&lt;img src=x onerror=alert(1)&gt;杯" in html


def test_search_result_escapes_ampersand_and_quotes():
    html = search({"r": [["/a/'onmouseover='alert(1)", "ラベル<b>"]], "e": [["純烈&モナキ紅白W出場記念", "レース<i>", 0]]}, "純烈")
    assert "<b>純烈&amp;モナキ紅白W出場記念</b>" in html
    assert "'onmouseover='" not in html and "<i>" not in html and "ラベル<b>" not in html


def test_search_result_for_ordinary_names_is_unchanged():
    html = search({"r": [["/horse/abc/", "牡3"]], "e": [["イクイノックス", "馬", 0], ["ドウデュース", "馬", 0]]}, "イクイ")
    assert html == "<a href='/horse/abc/'><b>イクイノックス</b><small>馬・牡3</small></a>"


ME = r"""
const vm = require('node:vm'), assert = require('node:assert/strict');
const js = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const path = process.argv[1], label = process.argv[2], key = 'vs:20261128:' + path;
const data = {ai:2, state:'final', fin:{1:'1', 2:'2'}, win:[[1,250]], label};
const dom = () => ({style:{}, addEventListener(){}, appendChild(){}});
const list = dom();
const document = {body:{dataset:{}}, createElement:dom, addEventListener(){},
  getElementById(s){return s === 'me' ? list : null;}, querySelector(){return null;}, querySelectorAll(){return [];}};
const localStorage = {length:1, key(){return key;}, getItem(k){return k === key ? '1' : null;}};
const ctx = {document, localStorage, location:{pathname:'/me/'}, window:{}, URLSearchParams,
  fetch: async () => ({ok:true, json: async () => ({[path]: data})})};
const start = js.indexOf('(function(){\nfunction ga('), end = js.indexOf('\n(function(){\nvar K=', start);
assert.ok(start >= 0 && end > start);
vm.runInNewContext(js.slice(start, end), ctx);
setImmediate(() => setImmediate(() => process.stdout.write(list.innerHTML || '')));
"""


def me(path, label):
    r = subprocess.run(["node", "-e", ME, path, label], input=json.dumps(build.JS), text=True, capture_output=True)
    assert r.returncode == 0, r.stderr[-1500:]
    return r.stdout


def test_my_results_shows_markup_in_a_race_label_as_text():
    html = me("/2026/11/28/kochi/07r/", "高知7R <img src=x onerror=alert(1)>")
    assert "あなたの勝ち" in html
    assert "<img" not in html and "&lt;img" in html


def test_my_results_escapes_the_path_taken_from_browser_storage():
    html = me("/x/'><img src=x onerror=alert(1)>", "高知7R")
    assert "<img" not in html


def test_my_results_for_an_ordinary_race_is_unchanged():
    html = me("/2026/11/28/tokyo/01r/", "東京1R")
    assert "<li><a href='/2026/11/28/tokyo/01r/'><span>11/28 東京1R</span><span>" in html
