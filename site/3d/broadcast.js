import { Vector3 } from 'three';

const clamp = (value, lo, hi) => Math.max(lo, Math.min(hi, value));
const SHOTS = {
  gate: 'スタート', back: '追走', bend: '最終コーナー',
  head: '直線・正面', line: 'ゴール前', runoff: 'ゴール後', chase: '追走カメラ', top: '俯瞰',
};

// Rail-mounted cameras use the local course tangent and the outward lane
// normal. Both vectors reverse naturally on a mirrored or straight course.
export function createBroadcast({ camera, stage, data, G, P3, api }) {
  const aim = new Vector3(), eye = new Vector3(), target = new Vector3();
  const tangent = new Vector3(), outside = new Vector3(), scratch = new Vector3();
  const base = new Vector3(), pack = new Vector3(), across = new Vector3();
  const hud = document.createElement('div');
  Object.assign(hud.style, {
    position: 'absolute', inset: '0', pointerEvents: 'none', zIndex: '2',
    color: '#fff', font: '600 clamp(10px,2vw,14px)/1.35 system-ui,sans-serif',
    fontVariantNumeric: 'tabular-nums', textShadow: 'none',
  });
  function element(parent, tag, css) {
    const el = document.createElement(tag);
    el.style.cssText = css;
    parent.append(el);
    return el;
  }
  const panel = element(hud, 'div', 'position:absolute;top:8px;left:8px;background:rgba(13,34,32,.88);border-radius:3px;overflow:hidden;max-width:54%;');
  const distance = element(panel, 'span', 'display:inline-block;padding:.32em .6em;border-left:3px solid #b4d86b;font-weight:750;');
  const angle = element(panel, 'span', 'display:inline-block;padding:.32em .6em .32em 0;color:#d8e6df;font-size:.9em;');
  const progress = element(panel, 'span', 'display:block;height:2px;background:#c5dc86;transform-origin:left;');
  const result = element(hud, 'div', 'position:absolute;right:8px;top:8px;min-width:5em;max-width:41%;background:rgba(16,34,33,.9);border-radius:3px;overflow:hidden;');
  const title = element(result, 'div', 'padding:.3em .55em;background:#185742;color:white;font-size:.86em;');
  title.textContent = 'シミュレーション着順';
  result.setAttribute('role', 'status');
  result.setAttribute('aria-live', 'polite');
  result.hidden = true;
  const rows = Array.from({ length: Math.min(3, data.horses.length) }, (_, i) => {
    const row = element(result, 'div', 'display:flex;align-items:center;gap:.4em;padding:.2em .5em;border-top:1px solid #ffffff28;');
    const rank = element(row, 'b', 'white-space:nowrap;font-size:.9em;');
    rank.textContent = (i + 1) + '着';
    const num = element(row, 'b', 'min-width:1.45em;text-align:center;border-radius:2px;');
    const name = element(row, 'span', 'overflow:hidden;text-overflow:ellipsis;white-space:nowrap;');
    return { row, num, name, index: -1 };
  });
  const leaders = element(hud, 'div', 'position:absolute;left:8px;bottom:8px;max-width:calc(100% - 16px);border-radius:3px;overflow:hidden;background:rgba(13,34,32,.88);');
  const leaderList = element(leaders, 'div', 'display:flex;');
  const runningRows = Array.from({ length: Math.min(2, data.horses.length) }, (_, k) => {
    const row = element(leaderList, 'span', 'display:flex;align-items:center;min-width:0;gap:.35em;padding:.25em .55em;');
    const rank = element(row, 'span', 'white-space:nowrap;color:#d7e6d9;font-size:.85em;');
    rank.textContent = k === 0 ? '先頭' : '2番手';
    const num = element(row, 'b', 'min-width:1.45em;text-align:center;border-radius:2px;');
    const name = element(row, 'span', 'max-width:10em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;');
    return { num, name, index: -1 };
  });
  let showLeaders = false;
  leaders.hidden = true;
  stage.append(hud);
  let lastShot = '', lastClock = -1, lastDistance = null, lastProgress = -1;

  function paintRunner(row, index) {
    row.index = index;
    const horse = data.horses[index];
    const colors = api.FR[horse.f] || ['#ddd', '#111'];
    row.num.style.background = colors[0];
    row.num.style.color = colors[1];
    row.num.textContent = horse.n;
    row.name.textContent = horse.name;
  }

  function update(view, f, states, dt) {
    if (!states.length || !f.order.length) return;
    const leader = f.order[0], u = f.prog[leader];
    const remaining = G.Dpx - u;
    const fraction = clamp(u / Math.max(1, G.Dpx), 0, 1);
    // Use physical approach to the last straight, even after multiple laps.
    const homeStretch = G.straight ? Math.min(410, G.Dpx * .42) : G.uf;
    let shot;
    if (view === 'goal') shot = 'line';
    else if (view === 'top' || view === 'chase') shot = view;
    else if (fraction < .055 && remaining > 150) shot = 'gate';
    else if (f.fin.length && remaining < -Math.min(68, G.coast * .65)) shot = 'runoff';
    else if (remaining <= Math.min(94, homeStretch * .35)) shot = 'line';
    else if (remaining <= homeStretch) shot = 'head';
    else if (!G.straight && remaining < homeStretch + Math.PI * G.Rb * .65) shot = 'bend';
    else shot = 'back';

    // Center moving shots on the leading group. A new leader doesn't cause
    // a sudden jump between horses in different lanes.
    let count = 0, spread = 0;
    pack.set(0, 0, 0);
    const maxFocus = shot === 'gate' ? f.order.length : shot === 'line' || shot === 'head' ? 3 : 6;
    for (let n = 0; n < f.order.length && n < maxFocus; n++) {
      const i = f.order[n];
      const gap = Math.max(0, u - f.prog[i]);
      if (shot !== 'gate' && n && gap > 72) break;
      pack.add(states[i].pos);
      spread = Math.max(spread, gap);
      count++;
    }
    pack.multiplyScalar(1 / Math.max(count, 1));
    pack.y = 9;
    const station = shot === 'line' ? G.Dpx : u;
    P3(station, 0, base);
    P3(station + 2, 0, tangent).sub(P3(station - 2, 0, scratch)).normalize();
    outside.copy(P3(station, 1, scratch)).sub(base).normalize();
    target.copy(pack);
    const narrow = Math.max(1, 1.5 / Math.max(.5, camera.aspect));
    let forward = 0, lateral = 0, height = 0, fov = 31;
    if (shot === 'gate') {
      // Perspective-fit the near and far stalls. Aiming at the arithmetic
      // midpoint alone leaves the closest edge disproportionately enlarged.
      const side = .42, front = Math.sqrt(1 - side * side);
      across.copy(outside).multiplyScalar(front).addScaledVector(tangent, -side);
      const span = .84 * camera.aspect * Math.tan(16 * Math.PI / 180);
      let left = Infinity, right = -Infinity;
      for (const s of states) {
        scratch.copy(s.pos).sub(pack);
        const x = scratch.dot(across);
        const depth = scratch.dot(tangent) * front + scratch.dot(outside) * side;
        left = Math.min(left, x - span * depth - 6);
        right = Math.max(right, x + span * depth + 6);
      }
      const dist = Math.max(54, (right - left) / (2 * Math.max(.12, span)));
      pack.addScaledVector(across, (left + right) * .5);
      target.copy(pack);
      forward = front * dist; lateral = side * dist;
      height = 10 + .095 * dist; fov = 32;
    } else if (shot === 'back' || shot === 'runoff') {
      forward = shot === 'back' ? 18 : -28;
      lateral = (92 + spread * .45) * narrow; height = 26;
      target.addScaledVector(tangent, 4);
    } else if (shot === 'bend') {
      forward = 73; lateral = 88 * narrow; height = 36; fov = 30;
    } else if (shot === 'head') {
      forward = (107 + .15 * spread) * narrow; lateral = 48; height = 21; fov = 22;
    } else if (shot === 'chase') {
      forward = -80 * narrow; lateral = 42; height = 34; fov = 38;
    } else if (shot === 'top') {
      forward = -38; lateral = 62; height = (172 + .7 * spread) * narrow; fov = 41;
    } else {
      // Fixed camera on the finish line. Follow pans before / after passage;
      // the line and crossing order remain readable at the decisive instant.
      const rail = Math.max(60, G.lanes * G.laneW);
      eye.copy(base).addScaledVector(outside, rail + 41 * narrow).addScaledVector(tangent, 44);
      eye.y = 29;
      const close = clamp(1 - Math.abs(remaining) / 95, 0, 1);
      scratch.copy(base).addScaledVector(outside, rail * .44);
      scratch.y = 8;
      target.lerp(scratch, .48 * close);
      fov = 23;
    }
    if (shot !== 'line') {
      eye.copy(pack).addScaledVector(tangent, forward).addScaledVector(outside, lateral);
      eye.y = height;
    }

    const cut = shot !== lastShot || f.clock < lastClock || f.clock - lastClock > 1.5;
    const lag = cut ? 1 : 1 - Math.exp(-8 * clamp(dt || 1 / 60, 0, .2));
    camera.position.lerp(eye, lag);
    aim.lerp(target, lag);
    camera.lookAt(aim);
    if (camera.fov !== fov) {
      camera.fov = fov;
      camera.updateProjectionMatrix();
    }
    if (shot !== lastShot) angle.textContent = SHOTS[shot];
    const meters = Math.min(data.dist, Math.ceil(Math.max(0, remaining) / G.Dpx * data.dist / 10) * 10);
    if (meters !== lastDistance) {
      distance.textContent = meters ? '残り約 ' + meters + ' m' : 'ゴール';
      lastDistance = meters;
    }
    const step = Math.round(fraction * 100);
    if (step !== lastProgress) { progress.style.transform = 'scaleX(' + step / 100 + ')'; lastProgress = step; }
    if (result.hidden !== !f.fin.length) result.hidden = !f.fin.length;
    const running = u > 1 && !f.fin.length;
    if (running !== showLeaders) { leaders.hidden = !running; showLeaders = running; }
    if (running) for (let k = 0; k < runningRows.length; k++) {
      const row = runningRows[k], index = f.order[k];
      if (row.index === index) continue;
      paintRunner(row, index);
    }
    for (let k = 0; k < rows.length; k++) {
      const row = rows[k], index = f.fin[k] ?? -1;
      if (row.index === index) continue;
      row.row.style.display = index < 0 ? 'none' : 'flex';
      if (index < 0) row.index = -1;
      else paintRunner(row, index);
    }
    lastShot = shot; lastClock = f.clock;
  }
  function reset() {
    lastShot = ''; lastClock = -1;
    result.hidden = true;
    showLeaders = false; leaders.hidden = true;
    for (const row of rows) { row.index = -1; row.row.style.display = 'none'; }
  }
  reset();
  return { update, aim, reset, show(on) { hud.hidden = !on; }, dispose() { hud.remove(); } };
}
