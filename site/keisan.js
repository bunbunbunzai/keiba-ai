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

  var api = { comb: comb, perm: perm, boxPoints: boxPoints, nagashiPoints: nagashiPoints, formationPoints: formationPoints,
              win5Points: win5Points, parseNums: parseNums, syntheticOdds: syntheticOdds, allocate: allocate };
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

  function boot() {
    $$(document, '#tensu-tool').forEach(tensu);
    $$(document, '#odds-tool').forEach(odds);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
