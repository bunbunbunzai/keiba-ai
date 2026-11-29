import test from 'node:test';
import assert from 'node:assert/strict';
import { createRaceMotion } from '../race-motion.js';

const laneW = 8.6;
const pitch = 7.3;
const count = 18;
const field = { horses: Array.from({ length: count }, (_, i) => ({ num: i + 1 })) };
const straight = { laneW, lanes: count * pitch / laneW, Dpx: 2000, straight: true };
class Point {
  set(x, y, z) { Object.assign(this, { x, y, z }); return this; }
}
const straightPoint = (u, lane, out = new Point()) => out.set(u, 0, lane * laneW);

function frame(t, prog, lane) {
  return { t, clock: t * 20, vref: 100, slow: 1, rem: (1 - t) * 1200,
    home: 350, running: true, prog, lane };
}

test('18 runners sharing target lanes can overtake and finish without intersecting or reordering the result', () => {
  const motion = createRaceMotion(straight, field, straightPoint);
  for (let step = 0; step <= 630; ++step) {
    const t = step / 600;
    const prog = field.horses.map((_, i) => 2000 * t + 75 * t * Math.sin(i + t * 10));
    const lane = field.horses.map((_, i) => (Math.sin(t * 9 + i) + 1) * 1.5);
    const states = motion.sample(frame(t, prog, lane), 1 / 30);
    for (let i = 0; i < count; ++i) {
      const s = states[i];
      assert.ok(Math.abs(s.pos.x + 11 - prog[i]) < 1e-8);
      assert.ok(s.pos.z >= pitch / 2 - 1e-8 && s.pos.z <= count * pitch - pitch / 2 + 1e-8);
      if (!step) assert.ok(Math.abs(s.pos.z - (i + 0.5) * pitch) < 1e-8);
      for (let j = i + 1; j < count; ++j) {
        if (Math.abs(prog[i] - prog[j]) <= 26) {
          assert.ok(states[j].pos.z - s.pos.z >= pitch - 1e-8);
        }
      }
    }
  }
  const still = frame(0, new Array(count).fill(0), new Array(count).fill(0));
  const states = motion.sample(still, 1 / 30);
  assert.equal(states[0].phase, 0);
  assert.equal(states[0].speed, 0);
  assert.ok(Math.abs(states[count - 1].pos.z - (count - 0.5) * pitch) < 1e-8);
});

test('opposite turns bank oppositely and separation works across the lap seam', () => {
  const radius = 160;
  const G = { ...straight, straight: false, P: 2 * Math.PI * radius };
  for (const sign of [-1, 1]) {
    const point = (u, lane, out = new Point()) => out.set((radius + lane * laneW) * Math.cos(u / radius), 0,
      sign * (radius + lane * laneW) * Math.sin(u / radius));
    const race = createRaceMotion(G, { horses: field.horses.slice(0, 2) }, point);
    let states;
    for (let step = 0; step <= 60; ++step) {
      const u = step * 2;
      states = race.sample(frame(step / 600, [u, G.P + u - 1], [0, 0]), 1 / 30);
    }
    assert.ok(states[0].lean * sign > 0.02);
    assert.ok(states[1].lane - states[0].lane >= pitch / laneW - 1e-8);
    assert.ok(states[0].phase > 1);
    const phase = states[0].phase;
    race.sample(frame(0.1, [120, G.P + 119], [0, 0]), 0);
    assert.equal(states[0].phase, phase);
  }
});
