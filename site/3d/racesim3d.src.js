/* The 2D player owns the clock, probabilistic finishing order and input data.
   This view is constructed only after the reader selects a 3D camera.
   Build with npm ci && npm run build in site/3d. */
import {
  ACESFilmicToneMapping, DirectionalLight, Fog, HemisphereLight, PerspectiveCamera,
  PCFShadowMap, Scene, SRGBColorSpace, Vector3, WebGLRenderer,
} from 'three';
import { createQuality } from './quality.mjs';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { createCourse } from './course.js';
import { createHorseRig } from './racehorse.js';
import { createRaceMotion } from './race-motion.js';
import { createBroadcast } from './broadcast.js';
import { createFieldLOD } from './field-lod.js';

// Distinct coat/point combinations and single-colour jerseys, keyed by race
// and saddle number so replay, view changes and LOD changes preserve identity.
const coats = [
  ['#aa552f', '#884526', '#9a4d2c'],  // chestnut
  ['#764329', '#251c19', '#382722'],  // bay
  ['#41302c', '#1c1819', '#251d1d'],  // dark bay
  ['#c0beb6', '#787979', '#666563'],  // grey
];
const jerseys = ['#16716d', '#ce4d3f', '#366fb2', '#ce8528', '#785d98', '#377747',
  '#b44676', '#566d85', '#725037', '#b4a043', '#4962a5', '#8c3e45'];
function colorsFor(data, api) {
  const seed = api.hashStr(data.id || '');
  return data.horses.map(h => {
    const [body, points, legs] = coats[((h.n * 3 + seed) >>> 0) % coats.length];
    return { body, points, legs, silk: jerseys[((h.n * 5 + seed) >>> 0) % jerseys.length],
      cap: (api.FR[h.f] || api.FR[1])[0] };
  });
}

export async function create(stage, data, api) {
  const width = stage.clientWidth || 600;
  const quality = createQuality(width, navigator, /[?&]rsimhq=1(?:&|$)/.test(location.search));
  const G = api.geom(1200, data.straight ? 320 : 600, data);
  // Reserve one real stall per runner before narrowing to racing lanes.
  const band = Math.max(G.lanes * G.laneW, 7.3 * data.horses.length);
  G.abreast = true;
  G.laneW = 8.6;
  G.lanes = Math.max(4, Math.ceil(band / G.laneW));
  const width3D = G.lanes * G.laneW + 3;
  if (G.straight) {
    G.y0 = G.top + 1.5;
    G.bot = G.top + width3D;
  } else {
    G.Ri = G.Ro - width3D;
    G.Rb = G.Ri + 1.5;
    G.P = 2 * G.Ls + 2 * Math.PI * G.Rb;
    const unitsPerMetre = G.P / data.lap;
    G.uf = Math.min(data.home * unitsPerMetre, G.Ls - 6);
    G.Dpx = data.dist * unitsPerMetre;
    G.us = G.uf - G.Dpx;
  }
  G.coast = G.straight ? 25 : 260;
  const origin = G.straight ? 0 : G.us;
  function P3(u, lane, out = new Vector3()) {
    const p = api.pt(G, origin + u, lane);
    return out.set(p[0] - G.W / 2, 0, p[1] - G.H / 2);
  }
  const canvas = document.createElement('canvas');
  canvas.className = 'rsim-3d';
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', 'レースシミュレーションの3D中継');
  const scene = new Scene();
  const camera = new PerspectiveCamera(32, 16 / 9, 1.5, 11500);
  const renderer = new WebGLRenderer({
    canvas, antialias: quality.level >= 1, powerPreference: 'high-performance',
  });
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.shadowMap.enabled = quality.level === 2;
  scene.fog = new Fog('#c9d9dd', 1100, 4600);
  scene.add(new HemisphereLight('#e1efff', '#8c7959', 1.75));
  const sun = new DirectionalLight('#fff0d8', 2.45);
  sun.castShadow = renderer.shadowMap.enabled;
  sun.shadow.mapSize.set(1024, 1024);
  sun.shadow.bias = -0.00035;
  sun.shadow.normalBias = 0.24;
  sun.shadow.camera.near = 10;
  sun.shadow.camera.far = 2000;
  scene.add(sun, sun.target);
  const sunDir = new Vector3(-0.42, 0.75, 0.38).normalize();

  const palette = colorsFor(data, api);
  let detailed = [], field, course, broadcast;
  const motion = createRaceMotion(G, data, P3);
  // Complete asynchronous model loading before adding controls or a canvas.
  // On a narrow/low-memory device the one-draw field is sufficient on its own.
  try {
    if (quality.level === 2) {
      const asset = new URL('racehorse.glb', import.meta.url);
      asset.search = new URL(import.meta.url).search;
      const gltf = await new GLTFLoader().loadAsync(asset.href);
      detailed = data.horses.map((h, i) => createHorseRig(gltf, h.n, palette[i]));
      for (const horse of detailed) scene.add(horse.root);
    }
    field = createFieldLOD(scene, data, palette);
    field.visible = quality.level < 2;
    course = createCourse(scene, { G, data, P3, api, quality: quality.level });
    stage.appendChild(canvas);
    broadcast = createBroadcast({camera, stage, data, G, P3, api});
  } catch (error) {
    for (const horse of detailed) horse.dispose();
    field?.dispose();
    course?.dispose();
    canvas.remove();
    renderer.dispose();
    throw error;
  }
  let currentWidth = 0, currentHeight = 0, lastTime = 0, lastClock = -1;
  let view = 'tv', shadowHalf = 0;
  const proj = new Vector3(), up = new Vector3(0, 1, 0);
  function setSize() {
    renderer.setPixelRatio(quality.pixelRatio(window.devicePixelRatio || 1));
    renderer.setSize(currentWidth, currentHeight, false);
    canvas.dataset.quality = ['low', 'medium', 'high'][quality.level];
  }
  function resize() {
    const w = Math.max(1, Math.round(stage.clientWidth || 600));
    const h = Math.round(w < 600 ? Math.max(200, w * 0.67) : Math.max(220, Math.min(460, w * 0.56)));
    if (w === currentWidth && h === currentHeight) return;
    currentWidth = w;
    currentHeight = h;
    canvas.style.width = '100%';
    canvas.style.height = h + 'px';
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    setSize();
    broadcast.reset();
  }
  function draw(f) {
    const now = performance.now();
    const wall = lastTime ? (now - lastTime) / 1000 : 0;
    const dt = lastClock < 0 || f.clock < lastClock ? 0 : Math.min(0.1, f.clock - lastClock);
    lastTime = now;
    lastClock = f.clock;
    if (f.running && !document.hidden && quality.observe(wall)) {
      sun.castShadow = renderer.shadowMap.enabled = quality.level === 2;
      field.visible = quality.level < 2;
      for (const horse of detailed) horse.root.visible = !field.visible;
      course.setQuality(quality.level);
      setSize();
    }
    const states = motion.sample(f, dt);
    course.updateGate(f.t);
    broadcast.update(view, f, states, dt);
    camera.updateMatrixWorld();
    const tanV = Math.tan(camera.fov * Math.PI / 360), tanH = camera.aspect * tanV;
    for (let i = 0; i < states.length; i++) {
      const s = states[i];
      if (field.visible) {
        field.update(i, s.pos, s.yaw, s.lean, s.phase, s.speed, s.drive);
      } else {
        const horse = detailed[i];
        // A conservative view-space box includes the legs, head and rider at
        // every pose; avoid submitting 16 skinned primitives for off-screen runners.
        proj.copy(s.pos).addScaledVector(up, 9).applyMatrix4(camera.matrixWorldInverse);
        const z = -proj.z, margin = 30;
        horse.root.visible = z + margin > camera.near && Math.abs(proj.x) < z * tanH + margin &&
          Math.abs(proj.y) < z * tanV + margin;
        if (horse.root.visible) {
          horse.root.position.copy(s.pos);
          horse.root.rotation.y = s.yaw;
          horse.update(s.phase, s.speed, s.lean, s.drive);
        }
      }
      course.updateHorse(i, s.pos, s.yaw, s.speed, dt, s.phase);
    }
    if (field.visible) field.finishFrame();
    if (sun.castShadow) {
      const half = view === 'top' ? 750 : 175;
      const target = sun.target.position;
      target.copy(broadcast.aim);
      sun.position.copy(target).addScaledVector(sunDir, 950);
      if (shadowHalf !== half) {
        shadowHalf = half;
        Object.assign(sun.shadow.camera, { left: -half, right: half, top: half, bottom: -half });
        sun.shadow.camera.updateProjectionMatrix();
      }
    }
    course.step(dt, camera, renderer);
    renderer.render(scene, camera);
  }
  return {
    kind: '3d', geom: () => G, resize, draw,
    show(on) {
      lastClock = -1;
      lastTime = 0;
      canvas.style.display = on ? '' : 'none';
      broadcast.show(on);
      broadcast.reset();
    },
    setView(mode) {
      view = mode;
      broadcast.reset();
    },
  };
}
