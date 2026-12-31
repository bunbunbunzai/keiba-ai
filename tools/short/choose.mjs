// 撮る回を決める。◎が2着以内に入るまで走らせて、最初に入った回を選ぶ（何回目だったかも返し、画面と説明文に書く）。
// 使い方: node choose.mjs < {"horses":[{n,p}],"hon":◎の馬番,"seed":種}   → {"seed":撮る回の種,"tries":何回目か,"top":[1着,2着]}
// 種はレースIDから決まり（core.seed_of）、1回ごとに1ずつ進める。相手や着順で選び直す口は無い。
import { createRequire } from 'node:module';
import fs from 'node:fs';
const sim = createRequire(import.meta.url)('../../site/racesim.js');
const d = JSON.parse(fs.readFileSync(0, 'utf8'));
const ws = d.horses.map(h => Math.max(h.p, 0.05));

for (let i = 0; i < 10000; i++) {
  const seed = (d.seed + i) >>> 0;
  // ページの「スタート」は、Math.random を1回引いた値を種にする（racesim.js のボタンの処理）。その最初の抽選が着順になる
  const inner = (sim.rng(seed)() * 4294967296) >>> 0;
  const top = sim.plOrder(ws, sim.rng(inner)).slice(0, 2).map(j => d.horses[j].n);
  if (!top.includes(d.hon)) continue;
  console.log(JSON.stringify({ seed, tries: i + 1, top }));
  process.exit(0);
}
throw new Error('◎が2着以内に入る回が見つからない');
