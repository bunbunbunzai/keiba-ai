/* 馬券の点数計算（/keisan/tensu/）と合成オッズ・払戻をそろえる配分（/keisan/odds/）。
   計算の部分は node から require できる（tests/keisan.test.js）。早見表の数字は Python 側（site/sitekit.py）と同じ式。 */
(function () {
  'use strict';

  // ---------- 計算 ----------
  function comb(n, r) {
    if (r < 0 || r > n) return 0;
    var x = 1;
    for (var i = 1; i <= r; i++) x = x * (n - r + i) / i;
    return Math.round(x);
  }
  function perm(n, r) {
    if (r < 0 || r > n) return 0;
    var x = 1;
    for (var i = 0; i < r; i++) x *= (n - i);
    return x;
  }

  // ボックス：馬連・ワイド nC2、馬単 nP2、3連複 nC3、3連単 nP3
  function boxPoints(kind, n) {
    switch (kind) {
      case '馬連': case 'ワイド': return comb(n, 2);
      case '馬単': return perm(n, 2);
      case '3連複': return comb(n, 3);
      case '3連単': return perm(n, 3);
    }
    return 0;
  }

  // 流し：軸 axis 頭・相手 m 頭。multi はマルチ（馬単×2、3連単 軸1頭×3・軸2頭×6）
  function nagashiPoints(kind, axis, m, multi) {
    var k = kind + ':' + axis;
    switch (k) {
      case '馬連:1': case 'ワイド:1': return m;
      case '馬単:1': return m * (multi ? 2 : 1);
      case '3連複:1': return comb(m, 2);
      case '3連複:2': return m;
      case '3連単:1': return perm(m, 2) * (multi ? 3 : 1);
      case '3連単:2': return m * (multi ? 6 : 1);
    }
    return 0;
  }

  // フォーメーション：列ごとの馬番から、同じ馬を2回使わない組み合わせを数える。順番の無い券種は同じ組を1点に数える
  function formationPoints(kind, cols) {
    var ordered = (kind === '馬単' || kind === '3連単');
    var need = (kind === '3連複' || kind === '3連単') ? 3 : 2;
    if (!cols || cols.length < need) return 0;
    var seen = {}, n = 0;
    function walk(i, picked) {
      if (i === need) {
        var key = ordered ? picked.join('-') : picked.slice().sort(function (a, b) { return a - b; }).join('-');
        if (!seen[key]) { seen[key] = 1; n++; }
        return;
      }
      var col = cols[i] || [];
      for (var j = 0; j < col.length; j++) {
        if (picked.indexOf(col[j]) >= 0) continue;
        walk(i + 1, picked.concat([col[j]]));
      }
    }
    walk(0, []);
    return n;
  }

  function win5Points(counts) {
    var x = 1;
    for (var i = 0; i < 5; i++) x *= Math.max(0, Math.floor(Number(counts[i]) || 0));
    return x;
  }

  // 馬番の入力（「1,2 3」「１、２」など）→ 1〜18 の数字の並び（重複なし・入力の順）
  function parseNums(s) {
    var t = String(s || '').replace(/[０-９]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0xFEE0); });
    var out = [];
    (t.match(/\d+/g) || []).forEach(function (x) {
      var v = parseInt(x, 10);
      if (v >= 1 && v <= 18 && out.indexOf(v) < 0) out.push(v);
    });
    return out;
  }

  // 合成オッズ：1 ÷（1/オッズ の合計）。小数2桁
  function syntheticOdds(odds) {
    if (!odds || !odds.length) return null;
    var s = 0;
    for (var i = 0; i < odds.length; i++) {
      if (!(odds[i] > 0)) return null;
      s += 1 / odds[i];
    }
    return Math.round(100 / s) / 100;
  }

  // 払戻をそろえる配分：まず全部に1単位ずつ、残りの予算は「いま払戻がいちばん少ない組み合わせ」に1単位ずつ足す
  // （どれが当たっても、いちばん少ない払戻ができるだけ多くなる）。予算が足りなければ1単位ずつだけ買う。
  function allocate(odds, budget, unit) {
    unit = unit || 100;
    var n = odds.length, stakes = [], i;
    for (i = 0; i < n; i++) stakes.push(unit);
    var total = unit * n;
    while (total + unit <= budget) {
      var low = 0;
      for (i = 1; i < n; i++) if (stakes[i] * odds[i] < stakes[low] * odds[low]) low = i;
      stakes[low] += unit;
      total += unit;
    }
    var payouts = stakes.map(function (s, j) { return Math.round(s * odds[j]); });
    return { stakes: stakes, payouts: payouts, total: total,
             torigami: payouts.map(function (p) { return p < total; }) };
  }

  // ---------- 期待値（/keisan/kitaichi/） ----------
  // JRAの券種ごとの払戻率（2014年6月7日から。https://www.jra.go.jp/news/other/20140303.html）。地方競馬は主催者ごとに違う
  var PAYOUT_RATE = { '単勝': 0.8, '複勝': 0.8, '枠連': 0.775, '馬連': 0.775, 'ワイド': 0.775, '馬単': 0.75, '3連複': 0.75, '3連単': 0.725, 'WIN5': 0.7 };
  function breakEven(odds) { return odds >= 1 ? 1 / odds : null; }  // これより高い確率なら、100円あたりの戻りが100円を超える
  function impliedProb(odds, kind) { return odds > 0 && PAYOUT_RATE[kind] ? PAYOUT_RATE[kind] / odds : null; }
  function expectedValue(odds, p) { return odds * p; }  // 1円あたりの戻り（×100 で100円あたり）
  function oddsBand(odds, bands) {
    for (var i = 0; i < bands.length; i++) if (odds >= bands[i][0] && odds < bands[i][1]) return i;
    return -1;
  }

  // ---------- 税金（/keisan/zeikin/）国税庁 No.1490・No.2260・No.1900 ----------
  var SPECIAL = 500000;  // 一時所得の特別控除（最高50万円）
  function ichiji(x) {
    var gain = (Number(x.income) || 0) + (Number(x.otherIncome) || 0) - (Number(x.cost) || 0) - (Number(x.otherCost) || 0);
    var deduction = Math.min(SPECIAL, Math.max(0, gain));
    var amount = Math.max(0, gain - deduction);
    return { gain: gain, deduction: deduction, amount: amount, half: amount / 2 };  // 総所得金額に足すのは半分
  }
  var BRACKETS = [[1950000, 5, 0], [3300000, 10, 97500], [6950000, 20, 427500], [9000000, 23, 636000],
                  [18000000, 33, 1536000], [40000000, 40, 2796000], [Infinity, 45, 4796000]];
  function incomeTax(taxable) {  // 所得税の速算表。課税される所得金額の1,000円未満は切り捨て
    var t = Math.floor(Math.max(0, Number(taxable) || 0) / 1000) * 1000;
    if (t < 1000) return 0;
    for (var i = 0; i < BRACKETS.length; i++) if (t < BRACKETS[i][0]) return t * BRACKETS[i][1] / 100 - BRACKETS[i][2];
    return 0;
  }
  function taxIncrease(base, add) {  // 足される所得による増え方の目安（所得税は復興特別所得税2.1%を足す。住民税は所得割10%）
    var a = Math.max(0, Math.floor(Number(add) || 0)), b = Math.max(0, Number(base) || 0);
    var d = incomeTax(b + a) - incomeTax(b);
    return { income: Math.floor(d * 1021 / 1000), resident: Math.floor(a / 10) };
  }
  function filing(x) {  // none：税金はかからない／resident：所得税の確定申告は原則いらないが住民税の申告がいる／required：確定申告がいる／check：ほかの所得しだい
    if (!(x.half > 0)) return 'none';
    if (!x.salaried) return 'check';
    return x.half + (Number(x.other) || 0) <= 200000 ? 'resident' : 'required';
  }

  // ---------- 収支ノート（/keisan/shushi/） ----------
  function parseAmount(s) {  // 「1,000円」「１２００」「200万円」「1万2,000」→ 円の整数
    var t = String(s == null ? '' : s).replace(/[０-９]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0xFEE0); });
    function digits(x) { var d = x.replace(/[^0-9]/g, ''); return d ? parseInt(d, 10) : 0; }
    var k = t.indexOf('万');
    return k >= 0 ? digits(t.slice(0, k)) * 10000 + digits(t.slice(k + 1)) : digits(t);
  }
  function summarize(entries) {
    var s = { n: 0, bet: 0, ret: 0, profit: 0, roi: null, hits: 0, months: [] }, by = {};
    (entries || []).forEach(function (e) {
      var b = Number(e.b) || 0, r = Number(e.r) || 0, ym = String(e.d || '').slice(0, 7);
      s.n++; s.bet += b; s.ret += r; if (r > 0) s.hits++;
      var m = by[ym] || (by[ym] = { ym: ym, n: 0, bet: 0, ret: 0 });
      m.n++; m.bet += b; m.ret += r;
    });
    s.profit = s.ret - s.bet;
    s.roi = s.bet ? s.ret / s.bet * 100 : null;
    s.months = Object.keys(by).sort().reverse().map(function (k) {
      var m = by[k];
      return { ym: m.ym, n: m.n, bet: m.bet, ret: m.ret, profit: m.ret - m.bet, roi: m.bet ? m.ret / m.bet * 100 : null };
    });
    return s;
  }
  function toCSV(entries) {
    var q = function (x) { return '"' + String(x == null ? '' : x).replace(/"/g, '""') + '"'; };
    return '日付,メモ,購入額,払戻額,収支\r\n' + (entries || []).map(function (e) {
      return [e.d, q(e.m), e.b, e.r, (Number(e.r) || 0) - (Number(e.b) || 0)].join(',');
    }).join('\r\n') + ((entries || []).length ? '\r\n' : '');
  }

  // ---------- 回収率シミュレーター（/keisan/sim/） ----------
  // 1行：[日付, 競馬場, 中央か, 自信度, 単勝オッズ×10, 人気, 着順, ◎の単勝払戻, ◎の複勝払戻, サイトの購入額, サイトの払戻, 頭数, 芝ダ, ◎が取消・除外, サイトの的中]
  // （site/keisan.py の sim_rows と同じ並び）
  function simulate(rows, f, mode) {
    var r = { n: 0, stake: 0, ret: 0, hit: 0, maxLose: 0, exTop3: null, months: [] }, by = {}, lose = 0, rets = [];
    var oddsOn = f.omin > 1 || f.omax < 999;
    for (var i = 0; i < rows.length; i++) {
      var x = rows[i];
      if (x[0] < f.from || x[0] > f.to) continue;
      if (f.area === 'jra' && !x[2]) continue;
      if (f.area === 'nar' && x[2]) continue;
      if (f.venue >= 0 && x[1] !== f.venue) continue;
      if (f.conf.indexOf(x[3]) < 0) continue;
      if (f.surf >= 0 && x[12] !== f.surf) continue;
      if (oddsOn && (!x[4] || x[4] / 10 < f.omin || x[4] / 10 > f.omax)) continue;
      var stake, ret, hit;
      if (mode === 'site') {
        if (!x[9]) continue;
        stake = x[9]; ret = x[10]; hit = !!x[14];
      } else {
        if (x[13]) continue;  // ◎が取消・除外：単勝・複勝は返還になる
        stake = mode === 'tanfuku' ? 200 : 100;
        ret = mode === 'tan' ? x[7] : mode === 'fuku' ? x[8] : x[7] + x[8];
        hit = ret > 0;
      }
      r.n++; r.stake += stake; r.ret += ret;
      if (hit) { r.hit++; lose = 0; } else { lose++; if (lose > r.maxLose) r.maxLose = lose; }
      rets.push([stake, ret]);
      var ym = Math.floor(x[0] / 100), m = by[ym] || (by[ym] = { ym: ym, n: 0, stake: 0, ret: 0 });
      m.n++; m.stake += stake; m.ret += ret;
    }
    if (rets.length > 3) {  // 払戻の大きい3件を除いた回収率（大当たり数件に支えられていないかの確認）
      var rest = rets.slice().sort(function (a, b) { return b[1] - a[1]; }).slice(3);
      var s = 0, t = 0;
      rest.forEach(function (y) { s += y[0]; t += y[1]; });
      r.exTop3 = s ? t / s * 100 : null;
    }
    r.months = Object.keys(by).map(Number).sort(function (a, b) { return a - b; }).map(function (k) { return by[k]; });
    return r;
  }

  var api = { comb: comb, perm: perm, boxPoints: boxPoints, nagashiPoints: nagashiPoints, formationPoints: formationPoints,
              win5Points: win5Points, parseNums: parseNums, syntheticOdds: syntheticOdds, allocate: allocate,
              PAYOUT_RATE: PAYOUT_RATE, breakEven: breakEven, impliedProb: impliedProb, expectedValue: expectedValue, oddsBand: oddsBand,
              ichiji: ichiji, incomeTax: incomeTax, taxIncrease: taxIncrease, filing: filing,
              parseAmount: parseAmount, summarize: summarize, toCSV: toCSV, simulate: simulate };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof document === 'undefined') return;

  // ---------- 画面 ----------
  function $(root, sel) { return root.querySelector(sel); }
  function $$(root, sel) { return Array.prototype.slice.call(root.querySelectorAll(sel)); }
  function yen(x) { return x.toLocaleString('ja-JP') + '円'; }
  function used(tool) {  // 使われたかだけを数える（入れた数字は送らない）
    var done = false;
    return function () {
      if (done) return;
      done = true;
      try { if (window.gtag) window.gtag('event', 'keisan_use', { tool: tool }); } catch (e) { /* 数えられなくても計算は続ける */ }
    };
  }
  // 用語のページなどから #box・#multi のように開いたとき、その買い方を選んでおく（site/keisan.py の GLOSS_LINK と同じ名前）
  var PRESET = { box: { how: 'box' }, nagashi: { how: 'nagashi' }, formation: { how: 'formation' },
                 multi: { how: 'nagashi', multi: true }, win5: { kind: 'WIN5' } };

  function tensu(root) {
    var kind = $(root, '[name=kind]'), how = $(root, '[name=how]'), axis = $(root, '[name=axis]'),
        multiBox = $(root, '[name=multi]'), out = $(root, '.calc-out'), ping = used('tensu');
    var pre = PRESET[(location.hash || '').slice(1)];
    if (pre) {
      if (pre.kind) kind.value = pre.kind;
      if (pre.how) how.value = pre.how;
      if (pre.multi) multiBox.checked = true;
    }
    function num(name) { return Number($(root, '[name=' + name + ']').value) || 0; }
    function show() {
      var k = kind.value, h = k === 'WIN5' ? 'win5' : how.value, tri = (k === '3連複' || k === '3連単');
      var unit = Math.max(100, Math.round(num('unit') / 100) * 100);
      $$(root, '[data-how]').forEach(function (el) { el.hidden = el.getAttribute('data-how') !== h; });
      $$(root, '[data-nowin5]').forEach(function (el) { el.hidden = k === 'WIN5'; });
      $$(root, '[data-col3]').forEach(function (el) { el.hidden = !tri; });
      $$(root, '[data-multi]').forEach(function (el) { el.hidden = !(k === '馬単' || k === '3連単'); });
      $$(root, '[data-axis2]').forEach(function (el) { el.disabled = !tri; });
      if (!tri && axis.value === '2') axis.value = '1';  // 馬連・ワイド・馬単の流しは軸1頭だけ
      var pts = 0, note = '';
      if (h === 'win5') {
        var legs = [1, 2, 3, 4, 5].map(function (i) { return num('w' + i); });
        pts = win5Points(legs);
        note = 'WIN5（' + legs.join('×') + '）';
      } else if (h === 'box') {
        pts = boxPoints(k, num('box_n'));
        note = k + 'ボックス' + num('box_n') + '頭';
      } else if (h === 'nagashi') {
        var ax = Number(axis.value) || 1, multi = multiBox.checked && (k === '馬単' || k === '3連単');
        pts = nagashiPoints(k, ax, num('m'), multi);
        note = k + ' 軸' + ax + '頭・相手' + num('m') + '頭の流し' + (multi ? '（マルチ）' : '');
      } else {
        var cols = [1, 2, 3].map(function (i) { return parseNums($(root, '[name=c' + i + ']').value); });
        pts = formationPoints(k, cols);
        note = k + 'フォーメーション（' + cols.slice(0, tri ? 3 : 2).map(function (c) { return c.length; }).join('×') + '頭から）';
      }
      out.innerHTML = '<b>' + pts.toLocaleString('ja-JP') + '点</b>' + yen(pts * unit) +
        '<small>' + note + '・1点' + yen(unit) + (pts ? '' : '。この選び方では組み合わせができない') + '</small>';
    }
    function onInput() { ping(); show(); }
    root.addEventListener('input', onInput);
    root.addEventListener('change', onInput);
    show();
  }

  var MAX_BUDGET = 1000000;

  function odds(root) {
    var out = $(root, '.calc-out'), ping = used('odds');
    function show() {
      var t = String($(root, '[name=odds]').value || '').replace(/[０-９．]/g, function (c) {
        return c === '．' ? '.' : String.fromCharCode(c.charCodeAt(0) - 0xFEE0);
      });
      var o = (t.match(/\d+(?:\.\d+)?/g) || []).map(Number).filter(function (x) { return x >= 1; }).slice(0, 30);
      var asked = Math.max(100, Math.round((Number($(root, '[name=budget]').value) || 0) / 100) * 100);
      var budget = Math.min(asked, MAX_BUDGET);  // 大きすぎる予算で計算に時間がかからないように
      if (!o.length) { out.innerHTML = '<p><small>オッズを1つ以上入れると計算する（1行に1つ。1.0倍以上）。</small></p>'; return; }
      var so = syntheticOdds(o), a = allocate(o, budget, 100);
      var rows = o.map(function (x, i) {
        var diff = a.payouts[i] - a.total;
        return '<tr' + (a.torigami[i] ? ' class="tg"' : '') + '><td>' + x.toFixed(1) + '倍</td><td>' + yen(a.stakes[i]) + '</td><td>' +
          yen(a.payouts[i]) + '</td><td>' + (diff >= 0 ? '+' : '−') + yen(Math.abs(diff)) + (a.torigami[i] ? '（トリガミ）' : '') + '</td></tr>';
      }).join('');
      out.innerHTML = '<p><b>合成オッズ ' + so.toFixed(2) + '倍</b><small>' + o.length + '点をまとめて1つの馬券と見たときの倍率' +
        (so < 1 ? '。1倍を下回っているので、どれが当たっても損になる' : '') + '</small></p>' +
        '<div class="scroll"><table><thead><tr><th>オッズ</th><th>買う金額</th><th>当たったときの払戻</th><th>収支</th></tr></thead><tbody>' + rows +
        '</tbody></table></div><p class="meta">合計' + yen(a.total) + '。100円単位なので、払戻は完全にはそろわない。' +
        (a.total > budget ? '予算より多いのは、どの組み合わせも最低100円買うため。' : '') +
        (asked > MAX_BUDGET ? '予算は100万円までで計算した。' : '') + '</p>';
    }
    function onInput() { ping(); show(); }
    root.addEventListener('input', onInput);
    show();
  }

  function num(s) {  // 小数（全角の数字・小数点も読む）。読めなければ NaN
    var t = String(s == null ? '' : s).replace(/[０-９．]/g, function (c) { return c === '．' ? '.' : String.fromCharCode(c.charCodeAt(0) - 0xFEE0); });
    return t.trim() === '' ? NaN : parseFloat(t);
  }
  function pct(p) { var v = p * 100; return v.toFixed(v < 1 ? 2 : 1) + '%'; }
  function signed(x) { return (x >= 0 ? '+' : '−') + yen(Math.abs(x)); }
  function escHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; });
  }
  function listen(root, fn, ping) {
    function on() { ping(); fn(); }
    root.addEventListener('input', on);
    root.addEventListener('change', on);
  }

  // 期待値
  function ev(root) {
    var out = $(root, '.calc-out'), bands = [];
    try { bands = JSON.parse(root.getAttribute('data-bands') || '[]'); } catch (e) { bands = []; }
    function show() {
      var kind = $(root, '[name=kind]').value, o = num($(root, '[name=odds]').value), pr = num($(root, '[name=prob]').value) / 100;
      if (!(o >= 1)) { out.innerHTML = '<p><small>オッズを1.0倍以上で入れると計算する。</small></p>'; return; }
      var h = '<p><b>損益分岐の確率 ' + pct(breakEven(o)) + '</b><small>当たる確率をこれより高く見積もるなら、期待値は100円を超える</small></p>' +
        '<p>オッズが示す確率 ' + pct(impliedProb(o, kind)) + '<small>JRAの' + kind + 'の払戻率' + Math.round(PAYOUT_RATE[kind] * 1000) / 10 +
        '%を、オッズで割った値。地方競馬は主催者ごとに払戻率が違う</small></p>';
      if (pr > 0 && pr <= 1) {
        var e = Math.round(expectedValue(o, pr) * 100);
        h += '<p>期待値 ' + o.toFixed(1) + '倍 × ' + pct(pr) + ' ＝ <b>100円あたり' + e + '円</b><small>' +
          (e >= 100 ? '100円より' + (e - 100) + '円多く戻る計算' : '100円より' + (100 - e) + '円少なく戻る計算') + '（見立てが正しい場合）</small></p>';
      } else {
        h += '<p><small>当たる確率（あなたの見立て）を％で入れると、期待値が出る。</small></p>';
      }
      if (kind === '単勝' && bands.length) {
        var i = oddsBand(o, bands.map(function (b) { return [b[0], b[1]]; }));
        if (i >= 0) {
          var b = bands[i];
          h += b[3] >= 30
            ? '<p>このサイトの記録：予想に使った単勝オッズが' + b[2] + 'の馬は、' + b[3].toLocaleString('ja-JP') + '頭のうち' + pct(b[4] / b[3]) +
              'が勝った<small>3着内 ' + pct(b[5] / b[3]) + '・単勝を100円ずつ買った回収率 ' + pct(b[6] / (b[3] * 100)) + '</small></p>'
            : '<p><small>このサイトの記録では、予想に使った単勝オッズが' + b[2] + 'の馬は、まだ' + b[3] + '頭だけ。</small></p>';
        }
      }
      out.innerHTML = h;
    }
    listen(root, show, used('kitaichi'));
    show();
  }

  // 税金
  function tax(root) {
    var out = $(root, '.calc-out');
    function a(name) { var el = $(root, '[name=' + name + ']'); return el ? parseAmount(el.value) : 0; }
    var MSG = {
      none: '競馬の払戻に税金はかからない（一時所得が0円）。',
      resident: '所得税の確定申告は原則いらない（足される額とほかの所得の合計が20万円以下）。ただし、住民税の申告は必要。',
      required: '確定申告が必要（足される額とほかの所得の合計が20万円を超える）。',
      check: '会社員など以外の人は、ほかの所得と合わせて、確定申告が必要かを確かめる。'
    };
    function show() {
      var x = ichiji({ income: a('income'), cost: a('cost'), otherIncome: a('oi'), otherCost: a('oc') }), half = Math.floor(x.half);
      var f = filing({ salaried: $(root, '[name=salaried]').checked, half: x.half, other: a('other') });
      var h = '<p><b>一時所得の金額 ' + yen(x.amount) + '</b><small>払戻金など ' + yen(a('income') + a('oi')) + ' − 当たり馬券の購入額など ' +
        yen(a('cost') + a('oc')) + ' − 特別控除 ' + yen(x.deduction) + '</small></p>' +
        '<p>ほかの所得に足される額（一時所得の2分の1） <b>' + yen(half) + '</b></p><p class="tx-' + f + '">' + MSG[f] + '</p>';
      if (half > 0) {
        var base = a('base'), t = taxIncrease(base, half);
        h += '<p>税金の目安：所得税（復興特別所得税を含む）' + yen(t.income) + '・住民税 ' + yen(t.resident) + '　合計 ' + yen(t.income + t.resident) +
          '<small>競馬の分を足す前の「課税される所得金額」が' + yen(base) + 'の人の場合。令和8年分の税率で、住民税は所得割10%として計算した目安</small></p>';
      }
      out.innerHTML = h;
    }
    listen(root, show, used('zeikin'));
    show();
  }

  // 収支ノート（記録はこのブラウザの localStorage だけ）
  function shushi(root) {
    var KEY = 'keisan_shushi_v1', out = $(root, '.calc-out'), log = $(root, 'tbody.log'), mon = $(root, '.months'), ping = used('shushi');
    var list = [], store = true, armed = 0, clr = $(root, 'button.clear'), dIn = $(root, '[name=d]');
    try {
      list = JSON.parse(window.localStorage.getItem(KEY) || '[]');
      if (!Array.isArray(list)) list = [];
    } catch (e) { store = false; list = []; }
    function save() { try { window.localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { store = false; } }
    function pad(n) { return (n < 10 ? '0' : '') + n; }
    if (dIn && !dIn.value) { var t = new Date(); dIn.value = t.getFullYear() + '-' + pad(t.getMonth() + 1) + '-' + pad(t.getDate()); }
    function render() {
      var s = summarize(list);
      out.innerHTML = s.n
        ? '<p><b>回収率 ' + (s.roi == null ? '-' : s.roi.toFixed(1) + '%') + '</b>' + s.n + '件・購入 ' + yen(s.bet) + '・払戻 ' + yen(s.ret) +
          '・収支 ' + signed(s.profit) + '<small>的中率 ' + (s.hits / s.n * 100).toFixed(1) + '%（払戻があった' + s.hits + '件）</small></p>'
        : '<p><small>まだ記録がない。上の欄に日付と、買った金額・払戻を入れて「記録する」を押す。</small></p>';
      if (!store) out.innerHTML += '<p><small>このブラウザでは記録を保存できない（計算はできる）。</small></p>';
      mon.innerHTML = s.months.length > 1 || (s.months.length === 1 && s.n > 1)
        ? '<div class="scroll"><table><thead><tr><th>月</th><th>件数</th><th>購入</th><th>払戻</th><th>収支</th><th>回収率</th></tr></thead><tbody>' +
          s.months.map(function (m) {
            return '<tr><td>' + m.ym.replace('-', '年') + '月</td><td>' + m.n + '</td><td>' + yen(m.bet) + '</td><td>' + yen(m.ret) + '</td><td>' +
              signed(m.profit) + '</td><td>' + (m.roi == null ? '-' : m.roi.toFixed(1) + '%') + '</td></tr>';
          }).join('') + '</tbody></table></div>'
        : '';
      log.innerHTML = list.slice().sort(function (x, y) { return x.d < y.d ? 1 : x.d > y.d ? -1 : y.id - x.id; }).map(function (e) {
        return '<tr><td>' + escHtml(e.d) + '</td><td>' + escHtml(e.m) + '</td><td class="num">' + yen(e.b) + '</td><td class="num">' + yen(e.r) +
          '</td><td class="num">' + signed(e.r - e.b) + '</td><td><button type="button" class="del" data-id="' + e.id + '" aria-label="この記録を消す">消す</button></td></tr>';
      }).join('');
    }
    $(root, 'button.add').addEventListener('click', function () {
      var b = parseAmount($(root, '[name=b]').value), r = parseAmount($(root, '[name=r]').value), d = dIn.value;
      if (!/^\d{4}-\d{2}-\d{2}$/.test(d) || !(b > 0 || r > 0)) {
        out.innerHTML = '<p><small>日付と、買った金額か払戻を入れてから「記録する」を押す。</small></p>';
        return;
      }
      list.push({ id: Date.now() * 1000 + Math.floor(Math.random() * 1000), d: d, m: String($(root, '[name=m]').value || '').slice(0, 60), b: b, r: r });
      save();
      ping();
      $(root, '[name=b]').value = '';
      $(root, '[name=r]').value = '';
      $(root, '[name=m]').value = '';
      render();
    });
    log.addEventListener('click', function (e) {
      var t = e.target.closest ? e.target.closest('button.del') : null;
      if (!t) return;
      var id = Number(t.getAttribute('data-id'));
      list = list.filter(function (x) { return x.id !== id; });
      save();
      render();
    });
    clr.addEventListener('click', function () {  // 間違えて全部消さないように、2回押したときだけ消す
      if (!list.length) return;
      if (Date.now() - armed > 5000) { armed = Date.now(); clr.textContent = '本当に全部消す（もう一度押す）'; return; }
      armed = 0;
      list = [];
      save();
      clr.textContent = '全部消す';
      render();
    });
    $(root, 'button.csv').addEventListener('click', function () {
      var rows = list.slice().sort(function (x, y) { return x.d < y.d ? -1 : x.d > y.d ? 1 : x.id - y.id; });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob(['﻿' + toCSV(rows)], { type: 'text/csv' }));
      a.download = 'keiba-shushi.csv';
      document.body.appendChild(a);
      a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 0);
    });
    render();
  }

  // 回収率シミュレーター（データは /keisan/sim.json。site/keisan.py の sim_data が作る）
  function sim(root) {
    var out = $(root, '.calc-out'), mon = $(root, '.months'), data = null, rule = Number(root.getAttribute('data-rule')) || 0;
    function sel(n) { return $(root, '[name=' + n + ']'); }
    out.innerHTML = '<p><small>記録を読み込んでいる…</small></p>';
    function filters() {
      var p = sel('period').value, from = 0, to = 99999999;
      if (p === 'rule') from = rule;
      else if (/^\d{6}$/.test(p)) { from = Number(p) * 100 + 1; to = Number(p) * 100 + 31; }
      var omin = num(sel('omin').value), omax = num(sel('omax').value);
      return { from: from, to: to, area: sel('area').value, venue: Number(sel('venue').value), surf: Number(sel('surf').value),
               conf: $$(root, '[name=conf]').filter(function (c) { return c.checked; }).map(function (c) { return c.value; }),
               omin: omin >= 1 ? omin : 1, omax: omax >= 1 ? omax : 999 };
    }
    function show() {
      if (!data) return;
      var r = simulate(data.rows, filters(), sel('mode').value);
      if (!r.n) { out.innerHTML = '<p><small>この条件に当てはまるレースが無い。</small></p>'; mon.innerHTML = ''; return; }
      out.innerHTML = '<p><b>回収率 ' + (r.ret / r.stake * 100).toFixed(1) + '%</b>' + r.n.toLocaleString('ja-JP') + 'レース・的中 ' +
        r.hit.toLocaleString('ja-JP') + '回（' + (r.hit / r.n * 100).toFixed(1) + '%）<small>購入 ' + yen(r.stake) + '・払戻 ' + yen(r.ret) +
        '・収支 ' + signed(r.ret - r.stake) + '</small></p><p><small>' +
        (r.exTop3 == null ? '' : '払戻の大きい3件を除くと回収率 ' + r.exTop3.toFixed(1) + '%・') + 'いちばん長い連敗 ' + r.maxLose + 'レース' +
        (r.n < 50 ? '。レース数が少ないので、偶然の影響が大きい' : '') + '</small></p>';
      mon.innerHTML = '<div class="scroll"><table><thead><tr><th>月</th><th>レース</th><th>購入</th><th>払戻</th><th>回収率</th></tr></thead><tbody>' +
        r.months.map(function (m) {
          var ym = String(m.ym);
          return '<tr><td>' + ym.slice(0, 4) + '年' + Number(ym.slice(4)) + '月</td><td>' + m.n + '</td><td>' + yen(m.stake) + '</td><td>' + yen(m.ret) +
            '</td><td>' + (m.ret / m.stake * 100).toFixed(1) + '%</td></tr>';
        }).join('') + '</tbody></table></div>';
    }
    fetch(root.getAttribute('data-src')).then(function (res) {
      if (!res.ok) throw new Error(String(res.status));
      return res.json();
    }).then(function (d) {
      data = d;
      var cnt = {}, months = {};
      d.rows.forEach(function (x) { cnt[x[1]] = (cnt[x[1]] || 0) + 1; months[Math.floor(x[0] / 100)] = 1; });
      Object.keys(cnt).map(Number).sort(function (a, b) { return cnt[b] - cnt[a]; }).forEach(function (i) {
        var o = document.createElement('option');
        o.value = String(i);
        o.textContent = d.venues[i] + '（' + cnt[i] + '）';
        sel('venue').appendChild(o);
      });
      Object.keys(months).sort().reverse().forEach(function (m) {
        var o = document.createElement('option');
        o.value = m;
        o.textContent = m.slice(0, 4) + '年' + Number(m.slice(4)) + '月';
        sel('period').appendChild(o);
      });
      show();
    }).catch(function () { out.innerHTML = '<p><small>記録を読み込めなかった。ページを開き直してほしい。</small></p>'; });
    listen(root, show, used('sim'));
  }

  function boot() {
    $$(document, '#tensu-tool').forEach(tensu);
    $$(document, '#odds-tool').forEach(odds);
    $$(document, '#ev-tool').forEach(ev);
    $$(document, '#tax-tool').forEach(tax);
    $$(document, '#shushi-tool').forEach(shushi);
    $$(document, '#sim-tool').forEach(sim);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
