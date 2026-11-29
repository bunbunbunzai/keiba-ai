/** 1つの◎の結果。counted=false は「買わなかった扱い」（取消・除外、払戻なし）。 */
export function judge(number, res) {
  const fin = res.fin || {}, win = res.win || [];
  const mine = fin[String(number)];
  if (res.state === "void") return { counted: false, finish: "取止" };
  if (res.state === "pending") return { counted: false, pending: true, finish: mine == null ? "未取得" : String(mine) };
  const position = value => /^[1-9]\d*$/.test(String(value)) ? Number(value)
    : /^(競走)?中止$|^失格$/.test(String(value)) ? Infinity : null;
  const a = fin[String(res.ai)], me = position(mine), ai = position(a);
  if (/^(出走)?取消$|^(競走)?除外$/.test(String(mine))) return { counted: false, finish: String(mine) };
  if (!win.length || me === null) return { counted: false, finish: mine == null ? "未取得" : String(mine), pending: true };
  const w = Number.isFinite(me) && win.find(x => Number(x[0]) === Number(number));
  const out = { counted: true, finish: String(mine), ret: w ? Number(w[1]) : 0, hit: !!w,
    vs: null, ai: res.ai ?? null, ai_finish: a == null ? null : String(a) };
  // 中止・失格同士は引き分け。一方が取消・除外・着順不明なら対戦だけ保留する。
  if (res.ai != null && ai !== null) out.vs = me < ai ? "win" : me > ai ? "lose" : "draw";
  return out;
}
