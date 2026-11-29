// All longitudinal positions (including the run-out) belong to the shared
// race engine. Only the sideways path and the pose are chosen here.
const STALL_PITCH = 7.3;
const NOSE_OFFSET = 11;
const clamp = (x, lo, hi) => Math.max(lo, Math.min(hi, x));
function smooth(lo, hi, x) {
  const t = clamp((x - lo) / (hi - lo), 0, 1);
  return t * t * (3 - 2 * t);
}

export function createRaceMotion(G, data, P3) {
  // The 2D engine assigns stalls by the horse's index in the input array.
  const count = data.horses.length;
  const pitch = STALL_PITCH / G.laneW;
  const minLane = pitch / 2, maxLane = G.lanes - minLane;
  const gate = data.horses.map((_, i) => G.lanes / 2 + (i - (count - 1) / 2) * pitch);
  const states = gate.map((lane, i) => ({
    pos: P3(0, lane), lane, yaw: 0, lean: 0, phase: i * 0.381966, speed: 0, drive: 0
  }));
  const gap = new Float64Array(count * count);
  const upper = new Float64Array(count);
  const before = P3(0, 0), after = P3(0, 0), nose = P3(0, 0);
  let lastClock = -1, lastTime = -1;

  function sample(f, dt) {
    const reset = lastClock < 0 || f.t < lastTime || f.clock < lastClock;
    const elapsed = reset ? 0 : Math.max(0, f.clock - lastClock);
    const seconds = Number.isFinite(elapsed) ? elapsed : Math.max(0, dt || 0);
    const blend = reset ? 1 : -Math.expm1(-seconds * 5);
    const speedBlend = reset ? 1 : -Math.expm1(-seconds * 8);
    const driveZone = 1 - smooth(0, Math.max(1, f.home), f.rem);
    lastClock = f.clock;
    lastTime = f.t;

    // When two runners get alongside one another reserve a full stall width.
    // Start opening the passage before their bodies overlap. A stable inside/
    // outside order for each overlapping pair also handles simultaneous passes.
    // Propagate upper limits backwards so a packed field never hits the rail.
    for (let i = count - 1; i >= 0; --i) {
      upper[i] = maxLane;
      for (let j = i + 1; j < count; ++j) {
        let d = Math.abs(f.prog[i] - f.prog[j]);
        if (!G.straight) {
          d %= G.P;
          d = Math.min(d, G.P - d);
        }
        // Beyond the lookahead these two runners can take either lane.
        // Bring the lower bound up continuously from "unconstrained".
        const proximity = 1 - smooth(26, 64, d);
        const space = pitch - (1 - proximity) * (G.lanes + pitch);
        gap[i * count + j] = space;
        upper[i] = Math.min(upper[i], upper[j] - space);
      }
    }

    for (let i = 0; i < count; ++i) {
      const s = states[i], u = f.prog[i];
      let lower = minLane;
      for (let j = 0; j < i; ++j) {
        lower = Math.max(lower, states[j].lane + gap[j * count + i]);
      }
      const release = smooth(5, 110, u);
      const aim = gate[i] + release * (clamp(f.lane[i], minLane, maxLane) - gate[i]);
      s.lane = clamp(s.lane + blend * (aim - s.lane), lower, upper[i]);

      P3(u - 9, s.lane, before);
      P3(u + 9, s.lane, after);
      P3(u, s.lane, nose);
      const ax = nose.x - before.x, az = nose.z - before.z;
      const bx = after.x - nose.x, bz = after.z - nose.z;
      const chord = Math.hypot(ax + bx, az + bz) || 1;
      const tx = (ax + bx) / chord, tz = (az + bz) / chord;
      const x = nose.x - tx * NOSE_OFFSET, z = nose.z - tz * NOSE_OFFSET;
      const dx = x - s.pos.x, dz = z - s.pos.z;
      const travel = reset ? 0 : Math.hypot(dx, dz);
      const courseYaw = -Math.atan2(tz, tx);
      if (reset) {
        s.phase = i * 0.381966 + u / 60;
        s.speed = f.t > 0 && f.running ? 1 : 0;
      } else if (seconds > 0) {
        const reference = Math.max(1, f.vref * (f.slow || 1));
        const pace = Math.min(1, travel / (seconds * reference));
        s.speed += speedBlend * (pace - s.speed);
        s.phase += travel / (46 + 14 * s.speed);
      }
      // Only a slight steering angle is needed: a racehorse's body remains
      // almost parallel to the rail while it changes paths.
      const steer = travel > 0.001 ? Math.atan2(tx * dz - tz * dx, tx * dx + tz * dz) : 0;
      s.yaw = courseYaw - clamp(steer, -0.055, 0.055);
      const bend = Math.atan2(ax * bz - az * bx, ax * bx + az * bz);
      s.lean = clamp(bend * 3.8, -0.16, 0.16) * s.speed * s.speed;
      s.drive = s.speed * driveZone * (1 - smooth(G.Dpx, G.Dpx + 55, u));
      s.pos.set(x, 0, z);
    }
    return states;
  }
  return { sample };
}
