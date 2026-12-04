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

// ---------- 期待値（/keisan/kitaichi/） ----------
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} と ${b} が違う`);

test('損益分岐の確率は 1 ÷ オッズ。1倍未満のオッズは扱わない', () => {
  near(K.breakEven(5), 0.2);
  near(K.breakEven(1.25), 0.8);
  assert.strictEqual(K.breakEven(0.5), null);
});

test('オッズが示す確率は 払戻率 ÷ オッズ（JRAの券種ごとの払戻率）', () => {
  near(K.impliedProb(5, '単勝'), 0.16);
  near(K.impliedProb(10, '3連単'), 0.0725);
  near(K.impliedProb(4, 'ワイド'), 0.19375);
  assert.strictEqual(K.impliedProb(0, '単勝'), null);
});

test('期待値は オッズ × 当たる確率（100円あたりの戻りは×100）', () => {
  near(K.expectedValue(5, 0.25), 1.25);
  near(K.expectedValue(2.4, 0.5), 1.2);
});

test('オッズがどの帯に入るか', () => {
  const bands = [[1, 1.5], [1.5, 2], [2, 3], [4, 6], [100, Infinity]];
  assert.deepStrictEqual([1.0, 1.49, 1.5, 2.9, 5.9, 3.5, 100, 999, 0.9].map(o => K.oddsBand(o, bands)), [0, 0, 1, 2, 3, -1, 4, 4, -1]);
});

// ---------- 税金（/keisan/zeikin/） ----------
test('一時所得：払戻 − 当たり馬券の購入額 − 特別控除（最高50万円）、総所得に足すのはその半分', () => {
  assert.deepStrictEqual(K.ichiji({ income: 2000000, cost: 500000 }), { gain: 1500000, deduction: 500000, amount: 1000000, half: 500000 });
  assert.deepStrictEqual(K.ichiji({ income: 10000000, cost: 100000 }), { gain: 9900000, deduction: 500000, amount: 9400000, half: 4700000 });
  assert.deepStrictEqual(K.ichiji({ income: 600000, cost: 200000 }), { gain: 400000, deduction: 400000, amount: 0, half: 0 });
  assert.deepStrictEqual(K.ichiji({ income: 100000, cost: 300000 }), { gain: -200000, deduction: 0, amount: 0, half: 0 });
});

test('ほかの一時所得（保険の一時金など）と合わせて50万円を引く', () => {
  assert.deepStrictEqual(K.ichiji({ income: 1000000, cost: 0, otherIncome: 2000000, otherCost: 1200000 }),
    { gain: 1800000, deduction: 500000, amount: 1300000, half: 650000 });
});

test('所得税（速算表）：課税される所得の1,000円未満は切り捨て', () => {
  assert.deepStrictEqual([0, 999, 1949000, 1950000, 3000000, 7000000, 50000000].map(K.incomeTax),
    [0, 0, 97450, 97500, 202500, 974000, 17704000]);
});

test('税金の増え方の目安：所得税（2.1%を足す）と住民税（10%）', () => {
  assert.deepStrictEqual(K.taxIncrease(3000000, 500000), { income: 71470, resident: 50000 });
  assert.deepStrictEqual(K.taxIncrease(3000000, 0), { income: 0, resident: 0 });
});

test('確定申告の目安：会社員は（一時所得の半分＋ほかの所得）が20万円以下なら住民税の申告だけ', () => {
  assert.strictEqual(K.filing({ salaried: true, half: 0, other: 0 }), 'none');
  assert.strictEqual(K.filing({ salaried: true, half: K.ichiji({ income: 900000, cost: 0 }).half, other: 0 }), 'resident');
  assert.strictEqual(K.filing({ salaried: true, half: K.ichiji({ income: 900001, cost: 0 }).half, other: 0 }), 'required');
  assert.strictEqual(K.filing({ salaried: true, half: 150000, other: 60000 }), 'required');
  assert.strictEqual(K.filing({ salaried: false, half: 10000, other: 0 }), 'check');
});

// ---------- 収支ノート（/keisan/shushi/） ----------
test('金額の入力は数字だけを読む（全角・カンマ・円）', () => {
  assert.deepStrictEqual(['1,000円', '１２００', '', 'abc', ' 300 '].map(K.parseAmount), [1000, 1200, 0, 0, 300]);
});

test('金額の入力は「万」も読む（200万円・1万2,000円）', () => {
  assert.deepStrictEqual(['200万円', '1万2,000', '１５万', '万'].map(K.parseAmount), [2000000, 12000, 150000, 0]);
});

test('収支のまとめ：合計・回収率・的中率と、月ごとの集計（新しい月から）', () => {
  const s = K.summarize([{ d: '2026-11-30', b: 1000, r: 0 }, { d: '2026-12-01', b: 2000, r: 3500 }, { d: '2026-12-02', b: 500, r: 0 }]);
  assert.strictEqual(s.n, 3);
  assert.strictEqual(s.bet, 3500);
  assert.strictEqual(s.ret, 3500);
  assert.strictEqual(s.profit, 0);
  assert.strictEqual(s.roi, 100);
  assert.strictEqual(s.hits, 1);
  assert.deepStrictEqual(s.months, [{ ym: '2026-12', n: 2, bet: 2500, ret: 3500, profit: 1000, roi: 140 },
    { ym: '2026-11', n: 1, bet: 1000, ret: 0, profit: -1000, roi: 0 }]);
  const e = K.summarize([]);
  assert.strictEqual(e.n, 0);
  assert.strictEqual(e.roi, null);
});

test('CSV はメモを引用符で囲み、収支の列を付ける', () => {
  assert.strictEqual(K.toCSV([{ d: '2026-12-01', m: '中山 "11R"', b: 1000, r: 2500 }]),
    '日付,メモ,購入額,払戻額,収支\r\n2026-12-01,"中山 ""11R""",1000,2500,1500\r\n');
});

// ---------- 回収率シミュレーター（/keisan/sim/） ----------
// 1行：[日付, 競馬場, 中央か, 自信度, 単勝オッズ×10, 人気, 着順, ◎の単勝払戻, ◎の複勝払戻, サイトの購入額, サイトの払戻, 頭数, 芝ダ, ◎が取消・除外, サイトの的中]
const ROWS = [
  [20261111, 0, 1, 'A', 35, 2, 1, 350, 150, 200, 500, 12, 0, 0, 1],
  [20261112, 1, 0, 'B', 20, 1, 4, 0, 0, 100, 0, 10, 1, 0, 0],
  [20261201, 1, 0, 'C', 80, 4, 3, 0, 240, 100, 240, 14, 1, 0, 1],
  [20261202, 0, 1, '見送り', 50, 3, 2, 0, 180, 0, 0, 16, 0, 0, 0],
  [20261203, 1, 0, 'A', 0, 0, 0, 0, 0, 100, 100, 9, 1, 1, 0],
];
const ALL = { from: 20261101, to: 20261231, area: 'all', venue: -1, conf: ['A', 'B', 'C'], omin: 1, omax: 999, surf: -1 };

test('シミュレーター：◎の単勝（見送りは選んだときだけ・取消の◎は返還なので数えない）', () => {
  const r = K.simulate(ROWS, ALL, 'tan');
  assert.deepStrictEqual([r.n, r.stake, r.ret, r.hit, r.maxLose], [3, 300, 350, 1, 2]);
  assert.deepStrictEqual(r.months, [{ ym: 202611, n: 2, stake: 200, ret: 350 }, { ym: 202612, n: 1, stake: 100, ret: 0 }]);
  assert.strictEqual(r.exTop3, null);
});

test('シミュレーター：◎の複勝・単複・サイトの買い目', () => {
  const f = K.simulate(ROWS, ALL, 'fuku');
  assert.deepStrictEqual([f.n, f.stake, f.ret, f.hit, f.maxLose], [3, 300, 390, 2, 1]);
  const tf = K.simulate(ROWS, ALL, 'tanfuku');
  assert.deepStrictEqual([tf.n, tf.stake, tf.ret], [3, 600, 740]);
  const s = K.simulate(ROWS, { ...ALL, conf: ['A', 'B', 'C', '見送り'] }, 'site');
  assert.deepStrictEqual([s.n, s.stake, s.ret, s.hit], [4, 500, 840, 2]);
});

test('シミュレーター：オッズ・中央地方・競馬場・期間でしぼる', () => {
  assert.deepStrictEqual(['n', 'ret'].map(k => K.simulate(ROWS, { ...ALL, omin: 3, omax: 10 }, 'tan')[k]), [2, 350]);
  assert.strictEqual(K.simulate(ROWS, { ...ALL, area: 'jra' }, 'tan').n, 1);
  assert.strictEqual(K.simulate(ROWS, { ...ALL, venue: 1 }, 'tan').n, 2);
  assert.strictEqual(K.simulate(ROWS, { ...ALL, from: 20261201 }, 'tan').n, 1);
  assert.strictEqual(K.simulate(ROWS, { ...ALL, surf: 0 }, 'tan').n, 1);
});

test('シミュレーター：払戻の大きい3件を除いた回収率（4件以上のとき）', () => {
  const many = [];
  for (let i = 0; i < 10; i++) many.push([20261111 + i, 0, 1, 'A', 30, 1, i < 2 ? 1 : 5, i === 0 ? 1000 : i === 1 ? 300 : 0, 0, 100, 0, 10, 0, 0, 0]);
  many.push([20261125, 0, 1, 'A', 30, 1, 1, 150, 0, 100, 0, 10, 0, 0, 0]);
  const r = K.simulate(many, ALL, 'tan');
  assert.strictEqual(r.n, 11);
  assert.strictEqual(r.ret, 1450);
  assert.strictEqual(r.exTop3, 0);
});
