// site/keisan.js（点数計算・合成オッズ）の計算部分のテスト。実行: node --test tests/keisan.test.js
// Python 側の早見表（site/sitekit.py。tests/test_keisan.py）と同じ答えで確かめる。
const test = require('node:test');
const assert = require('node:assert');
const K = require('../site/keisan.js');

test('ボックスの点数', () => {
  assert.deepStrictEqual([2, 3, 4, 5, 6].map(n => K.boxPoints('馬連', n)), [1, 3, 6, 10, 15]);
  assert.deepStrictEqual([2, 3, 4, 5].map(n => K.boxPoints('馬単', n)), [2, 6, 12, 20]);
  assert.deepStrictEqual([3, 4, 5, 6, 7].map(n => K.boxPoints('3連複', n)), [1, 4, 10, 20, 35]);
  assert.deepStrictEqual([3, 4, 5, 6].map(n => K.boxPoints('3連単', n)), [6, 24, 60, 120]);
  assert.strictEqual(K.boxPoints('3連単', 2), 0);
});

test('流しの点数（マルチを含む）', () => {
  assert.strictEqual(K.nagashiPoints('馬連', 1, 5, false), 5);
  assert.strictEqual(K.nagashiPoints('馬単', 1, 5, true), 10);
  assert.strictEqual(K.nagashiPoints('3連複', 1, 5, false), 10);
  assert.strictEqual(K.nagashiPoints('3連複', 2, 5, false), 5);
  assert.strictEqual(K.nagashiPoints('3連単', 1, 5, false), 20);
  assert.strictEqual(K.nagashiPoints('3連単', 1, 5, true), 60);
  assert.strictEqual(K.nagashiPoints('3連単', 2, 5, true), 30);
  assert.strictEqual(K.nagashiPoints('馬連', 2, 5, false), 0);
});

test('フォーメーションは同じ馬を2回使わず、順番の無い券種は重複を1点に数える', () => {
  assert.strictEqual(K.formationPoints('3連単', [[1, 2], [1, 2, 3, 4], [1, 2, 3, 4, 5, 6]]), 24);
  assert.strictEqual(K.formationPoints('3連複', [[1], [2, 3], [2, 3, 4, 5]]), 5);
  assert.strictEqual(K.formationPoints('馬連', [[1, 2], [1, 2, 3]]), 3);
  assert.strictEqual(K.formationPoints('馬単', [[1, 2], [1, 2, 3]]), 4);
  assert.strictEqual(K.formationPoints('3連単', [[1], [1], [2]]), 0);
});

test('WIN5 は各レースで選んだ頭数のかけ算', () => {
  assert.strictEqual(K.win5Points([2, 2, 1, 3, 1]), 12);
  assert.strictEqual(K.win5Points([1, 1, 1, 1, 0]), 0);
});

test('馬番の入力は 1〜18 の数字だけを、重複なしで読む', () => {
  assert.deepStrictEqual(K.parseNums('1,2 3、4・4 19 0 ０８'), [1, 2, 3, 4, 8]);
  assert.deepStrictEqual(K.parseNums(''), []);
});

test('合成オッズ', () => {
  assert.strictEqual(K.syntheticOdds([2, 2]), 1);
  assert.strictEqual(K.syntheticOdds([3, 6]), 2);
  assert.strictEqual(K.syntheticOdds([]), null);
  assert.strictEqual(K.syntheticOdds([0, 5]), null);
});

test('払戻をそろえる配分は100円単位で、どれが当たっても払戻が近くなる', () => {
  const a = K.allocate([2, 4], 1200, 100);
  assert.deepStrictEqual(a.stakes, [800, 400]);
  assert.deepStrictEqual(a.payouts, [1600, 1600]);
  assert.strictEqual(a.total, 1200);
  const b = K.allocate([3, 6], 1000, 100);
  assert.deepStrictEqual(b.stakes, [700, 300]);
  assert.deepStrictEqual(b.payouts, [2100, 1800]);
});

test('配分は1点あたり最低100円で、トリガミになる組み合わせを教える', () => {
  const a = K.allocate([1.5, 50], 300, 100);
  assert.deepStrictEqual(a.stakes, [200, 100]);
  assert.deepStrictEqual(a.payouts, [300, 5000]);
  assert.deepStrictEqual(a.torigami, [false, false]);
  const b = K.allocate([1.2, 1.3], 200, 100);
  assert.deepStrictEqual(b.torigami, [true, true]);
});
