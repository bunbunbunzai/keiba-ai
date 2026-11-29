"""生成したJSを架空のレースページと端末履歴で動かし、両方の勝敗表示を確かめる。"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "site"))
import build


def test_local_versus_results():
    runner = r"""
const vm = require('node:vm'), assert = require('node:assert/strict');
const js = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
const races = [
  ['中止','2','final','AIの勝ち'], ['2','競走中止','final','あなたの勝ち'],
  ['失格','中止','final','引き分け'], ['2','取消','final','対戦対象外'],
  ['除外','1','final','対戦対象外'], ['2',null,'pending','結果待ち'],
  ['1','2','pending','結果待ち'], ['1','2','void','対戦対象外'],
];
(async () => {
 for (const [me,ai,state,want] of races) {
  const path='/2026/11/28/tokyo/01r/', key='vs:20261128:'+path;
  const data={ai:2,state,fin:{1:me,2:ai},win:[[3,250]],label:'東京1R'};
  const dom=()=>({style:{},addEventListener(){},appendChild(){}});
  const rr=dom(), list=dom(), pick=dom();
  const card={...dom(),dataset:{key,ai:'2',post:'202611280900',fin:JSON.stringify(data.fin),result:JSON.stringify(data),state},
   querySelector(s){return s==='.r'?rr:pick;}};
  const document={body:{dataset:{}},createElement:dom,addEventListener(){},
   getElementById(s){return s==='me'?list:null;},querySelector(){return null;},querySelectorAll(s){return s==='.vs'?[card]:[];}};
  const localStorage={length:1,key(){return key;},getItem(k){return k===key?'1':null;}};
  const ctx={document,localStorage,location:{pathname:'/me/'},window:{},URLSearchParams,
    fetch:async()=>({ok:true,json:async()=>({[path]:data})})};
  // レース表示と端末履歴を持つ即時関数を、生成した本体からそのまま取り出す。
  const start=js.indexOf('(function(){\nfunction ga('), end=js.indexOf('\n(function(){\nvar K=',start);
  assert.ok(start>=0 && end>start);
  vm.runInNewContext(js.slice(start,end),ctx);
  await new Promise(resolve=>setImmediate(resolve));
  assert.ok(rr.textContent.includes(want), rr.textContent+' / '+want);
  assert.ok(list.innerHTML.includes(want), list.innerHTML+' / '+want);
  assert.ok(!/中止着|失格着|除外着|取消着/.test(rr.textContent+list.innerHTML));
 }
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
    subprocess.run(["node", "-e", runner], input=json.dumps(build.JS), text=True, check=True)
