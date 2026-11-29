// Procedural, unbranded racecourse. Lengths use the simulation's world units.
import {
  BackSide, BoxGeometry, BufferGeometry, CanvasTexture, Color, DoubleSide,
  Float32BufferAttribute, Group, InstancedMesh, Mesh,
  MeshBasicMaterial, MeshStandardMaterial, Object3D, PlaneGeometry, Points,
  RepeatWrapping, ShaderMaterial, SphereGeometry, SRGBColorSpace,
  DynamicDrawUsage,
} from 'three';

const TAU = 2 * Math.PI;

function canvasMap(size, paint, repeat = false) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  paint(canvas.getContext('2d'), size);
  const texture = new CanvasTexture(canvas);
  texture.colorSpace = SRGBColorSpace;
  if (repeat) {
    texture.wrapS = texture.wrapT = RepeatWrapping;
    texture.anisotropy = 2;
  }
  return texture;
}

function surfaceMap(turf, wet, random, infield = false) {
  return canvasMap(128, (ctx, size) => {
    const base = turf ? (infield ? [109, 138, 77] : [91, 124, 62]) : [[173, 143, 108], [153, 124, 92], [130, 104, 80], [104, 84, 67]][wet];
    const grid = ctx.createImageData(size, size);
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const offset = (y * size + x) * 4;
        const rake = Math.sin(TAU * (8 * y / size + 0.28 * Math.sin(TAU * x / size)));
        const mow = infield ? 3.4 * Math.tanh(4 * Math.sin(y * TAU / size)) : 0;
        const grain = (turf ? 11 : 19) * (random() - 0.5) + (turf ? 2 : 6) * rake + mow;
        for (let c = 0; c < 3; c++) grid.data[offset + c] = base[c] + grain;
        grid.data[offset + 3] = 255;
      }
    }
    ctx.putImageData(grid, 0, 0);
    for (let k = 0; k < (turf ? 880 : 430); k++) {
      ctx.fillStyle = random() > 0.44 ? 'rgba(255,245,207,.13)' : 'rgba(43,38,27,.18)';
      const x = random() * size, y = random() * size;
      if (turf) {
        ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + 3 + random() * 3, y - 1.2);
        ctx.lineTo(x + 1, y + 1); ctx.fill();
      } else ctx.fillRect(x, y, 1 + random() * 1.5, 1);
    }
  }, true);
}

// Batch small solid pieces, including all rail joints, instead of issuing one draw per post.
function solidBatch(parent, geometry, instances) {
  const batch = new InstancedMesh(geometry, new MeshStandardMaterial({ roughness: 0.88 }), instances.length);
  const tmp = new Object3D();
  for (let i = 0; i < instances.length; i++) {
    const [x, y, z, sx, sy, sz, yaw, color] = instances[i];
    tmp.position.set(x, y, z); tmp.scale.set(sx, sy, sz); tmp.rotation.set(0, yaw, 0);
    tmp.updateMatrix(); batch.setMatrixAt(i, tmp.matrix); batch.setColorAt(i, new Color(color));
  }
  parent.add(batch);
  return batch;
}

// A seamless strip of small deciduous trees. Crown clusters, leaf highlights and
// exposed forked trunks are baked once. The whole belt takes one draw per frame.
function treeline(parent, random, G) {
  const map = canvasMap(128, (ctx, height) => {
    const width = 1024; ctx.canvas.width = width;
    const colors = [
      ['#81938a', '#93a387', '#a6b098'], ['#677e70', '#7e9175', '#97a385'],
      ['#465f53', '#607753', '#809263'], ['#506954', '#78885b', '#96a471']
    ];
    function lobe(x, y, r, squash, color) {
      ctx.fillStyle = color; ctx.beginPath();
      for (let j = 0; j < 12; j++) {
        const a = TAU * j / 12, n = r * (.77 + .30 * random());
        const px = x + Math.cos(a) * n, py = y + Math.sin(a) * n * squash;
        if (!j) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.closePath(); ctx.fill();
    }
    const grove = [];
    for (let depth = 0; depth < 3; depth++) {
      for (let i = 0; i < 67; i++) {
        const x = (i + random()) / 67 * width;
        const groveHeight = 0.66 + .23 * Math.sin(5 * TAU * x / width) + .19 * Math.sin(2 * TAU * x / width + depth);
        const h = (37 + 47 * random()) * groveHeight + 8;
        const w = h * (.19 + .47 * random());
        const color = colors[depth < 2 ? depth : random() < .64 ? 2 : 3];
        grove.push({x, h, w, color, phase: TAU * random()});
      }
    }
    // Overdraw each seam with the same pixels so mipmaps cannot reveal a join.
    for (const {x, h, w, color, phase} of grove) {
      const cx = x, cy = height - h * .61;
      ctx.strokeStyle = color[0]; ctx.lineWidth = Math.max(1, w * .082);
      ctx.beginPath(); ctx.moveTo(cx + 1, height); ctx.lineTo(cx, cy); ctx.stroke();
      for (let b = -1; b <= 1; b += 2) {
        ctx.beginPath(); ctx.moveTo(cx, height-h*.27); ctx.lineTo(cx+b*w*.34, height-h*.52); ctx.stroke();
      }
      for (let c = 0; c < 11; c++) {
        const a = phase + c * 2.4, s = Math.sqrt(c/12);
        const bx = cx + Math.cos(a) * w * .58*s, by = cy + Math.sin(a) * h * .245*s;
        const r = w * (.21 + random() * .29);
        lobe(bx, by, r, h / (w * 2.2), color[0]);
        lobe(bx - r * .16, by - r * .29, r * .83, h / (w * 2.2), color[1]);
        ctx.fillStyle = color[2]; ctx.globalAlpha = .4;
        for (let k = 0; k < 12; k++) ctx.fillRect(bx + (random() - .56)*r, by - random()*r*.81, .9 + random()*1.6, .7 + random()*1.1);
        ctx.globalAlpha = 1;
      }
    }
    // Blend the two edges over a narrow section with a half-shifted copy.
    const seam = document.createElement('canvas'); seam.width = 64; seam.height = height;
    const s = seam.getContext('2d'); s.drawImage(ctx.canvas, 460, 0, 64, height, 0, 0, 64, height);
    s.globalCompositeOperation = 'destination-in';
    const fade = s.createLinearGradient(0, 0, 64, 0);
    fade.addColorStop(0, 'transparent'); fade.addColorStop(.42, '#000'); fade.addColorStop(.58, '#000'); fade.addColorStop(1, 'transparent');
    s.fillStyle = fade; s.fillRect(0, 0, 64, height);
    ctx.drawImage(seam, -32, 0); ctx.drawImage(seam, width-32, 0);
  });
  map.wrapS = RepeatWrapping;
  const coords = [], uv = [], indices = [];
  for (let i = 0; i <= 120; i++) {
    const a = TAU * i / 120;
    const setback = 25 * Math.sin(3*a) + 14 * Math.cos(7*a);
    const x = (G.W*.75 + setback) * Math.cos(a);
    const z = (G.H*1.05 + setback) * Math.sin(a);
    coords.push(x, -.5, z, x, 58, z); uv.push(i / 120 * 10, 0, i / 120 * 10, 1);
    if (i) {const k = 2*i; indices.push(k-2,k,k+1,k-2,k+1,k-1);}
  }
  const geo = new BufferGeometry();
  geo.setAttribute('position', new Float32BufferAttribute(coords,3));
  geo.setAttribute('uv',new Float32BufferAttribute(uv,2)); geo.setIndex(indices);
  parent.add(new Mesh(geo, new MeshBasicMaterial({ map, side: DoubleSide, alphaTest:.32, toneMapped:false })));
}

function environment(parent, random, G) {
  const skyMap = canvasMap(256, (ctx, size) => {
    const width = size * 4;
    ctx.canvas.width = width;
    const gradient = ctx.createLinearGradient(0, 0, 0, size);
    gradient.addColorStop(0, '#407aaa'); gradient.addColorStop(.39, '#629dc7');
    gradient.addColorStop(.47, '#8bb8d3'); gradient.addColorStop(.51, '#c8d9df');
    gradient.addColorStop(1, '#c9d8df');
    ctx.fillStyle = gradient; ctx.fillRect(0, 0, width, size);
    for (let bank = 0; bank < 48; bank++) {
      const x = 29 + random() * (width - 58), y = size * (.405 + .086 * random());
      const height = .17 + .29 * random(), widthFactor = .48 + random() * 1.3;
      for (let i = 0; i < 12; i++) {
        const px = x + (random() - .5) * 32 * widthFactor, py = y + (random() - .5) * 5;
        ctx.save(); ctx.translate(px, py); ctx.scale(1, height);
        const r = 3 + 11 * random(), haze = ctx.createRadialGradient(0, 0, 0, 0, 0, r);
        haze.addColorStop(0, 'rgba(255,249,237,.57)');
        haze.addColorStop(.43, 'rgba(255,250,241,.37)'); haze.addColorStop(1, 'rgba(255,255,255,0)');
        ctx.fillStyle = haze; ctx.fillRect(-r, -r, r*2, r*2); ctx.restore();
      }
    }
  });
  const sky = new Mesh(new SphereGeometry(4500, 48, 24), new MeshBasicMaterial({ map: skyMap, side: BackSide, fog: false, depthWrite: false, toneMapped: false }));
  sky.renderOrder = -5; parent.add(sky);

  // Two irregular ridge silhouettes produce aerial perspective in low side views.
  for (let band = 0; band < 2; band++) {
    const vertices = [], indices = [], tones = [], radius = 1750 - band * 420;
    const foot = new Color(band ? '#a4b6a9' : '#c0cdd0');
    const top = new Color(band ? '#8fa89d' : '#a2bac5');
    for (let i = 0; i <= 360; i++) {
      const a = TAU * i / 360, x = radius * Math.cos(a), z = radius * Math.sin(a);
      const y = (88 - 43 * band) + 20 * Math.sin(3*a + band) + 13 * Math.cos(7*a) + 9 * Math.sin(11*a + band)
        + 4 * Math.cos(31*a) + 2 * Math.sin(54*a + band) + Math.cos(93*a);
      vertices.push(x, -9, z, x, y, z);
      const ridgeTint = top.clone().multiplyScalar(.98 + .04 * Math.sin(13*a) + .025 * Math.cos(37*a));
      tones.push(foot.r, foot.g, foot.b, ridgeTint.r, ridgeTint.g, ridgeTint.b);
      if (i) { const k = i * 2; indices.push(k - 2, k, k + 1, k - 2, k + 1, k - 1); }
    }
    const geo = new BufferGeometry(); geo.setAttribute('position', new Float32BufferAttribute(vertices, 3)); geo.setIndex(indices);
    geo.setAttribute('color', new Float32BufferAttribute(tones,3));
    parent.add(new Mesh(geo, new MeshBasicMaterial({ vertexColors: true, side: DoubleSide, toneMapped: false })));
  }

  treeline(parent, random, G);
  return [];
}

function trackRibbon(parent, P3, first, last, inside, outside, elevation, map, turf) {
  const xyz = [], uv = [], colors = [], index = [];
  const count = Math.ceil((last - first) / 9);
  const width = P3(first, inside).distanceTo(P3(first, outside));
  const across = P3(first, outside).sub(P3(first, inside));
  const forward = P3(first + 1, inside).sub(P3(first, inside));
  const facingUp = across.cross(forward).y > 0;
  for (let i = 0; i <= count; i++) {
    const u = first + (last - first) * i / count;
    const p = P3(u, inside), q = P3(u, outside);
    const mow = turf ? 0.95 + 0.055 * Math.tanh(5 * Math.sin(TAU * (u - first) / 110)) : 1;
    xyz.push(p.x, elevation, p.z, q.x, elevation, q.z);
    uv.push(u / 30, 0, u / 30, width / 30);
    for (let j = 0; j < 6; j++) colors.push(mow);
    if (i) {
      const a = i * 2 - 2;
      if (facingUp) index.push(a, a+1, a+2, a+1, a+3, a+2);
      else index.push(a, a+2, a+1, a+1, a+2, a+3);
    }
  }
  const geo = new BufferGeometry();
  geo.setAttribute('position', new Float32BufferAttribute(xyz, 3));
  geo.setAttribute('uv', new Float32BufferAttribute(uv, 2));
  geo.setAttribute('color', new Float32BufferAttribute(colors, 3));
  geo.setIndex(index); geo.computeVertexNormals();
  const mesh = new Mesh(geo, new MeshStandardMaterial({map, vertexColors: true, roughness: 0.97}));
  mesh.receiveShadow = true;
  parent.add(mesh);
}

// Align the long local X dimension of a box between two points on the ground.
function span(boxes, a, b, y, height, depth, color) {
  boxes.push([(a.x + b.x) / 2, y, (a.z + b.z) / 2, a.distanceTo(b) + 0.04, height, depth,
    -Math.atan2(b.z - a.z, b.x - a.x), color]);
}

function rail(boxes, P3, start, end, lane, inner) {
  const steps = Math.ceil((end - start) / 19);
  let last = P3(start, lane);
  for (let i = 1; i <= steps; i++) {
    const p = P3(start + (end - start) * i / steps, lane);
    span(boxes, last, p, inner ? 6.3 : 5.5, 0.78, 0.84, inner ? '#f0f1e1' : '#d5dacf');
    boxes.push([p.x, 2.9, p.z, 0.75, 6, 0.75, 0, inner ? '#3e7966' : '#818e82']);
    last = p;
  }
}

function finish(boxes, P3, G) {
  span(boxes, P3(G.Dpx, -0.6), P3(G.Dpx, G.lanes + 0.6), 0.055, 0.10, 0.63, '#e8e4cf');
  for (const side of [-0.9, G.lanes + 0.9]) {
    const p = P3(G.Dpx, side);
    boxes.push([p.x, 9.5, p.z, 2.6, 19, 2.6, 0, '#f3eddd']);
    boxes.push([p.x, 15.6, p.z, 2.7, 2.7, 2.7, 0, '#b15345']);
    boxes.push([p.x, 19.3, p.z, 3.8, 1.6, 3.8, 0, '#497060']);
  }
}

// A fictional low spectator stand. Only color/geometry represents seats and roof.
function spectatorStand(boxes, P3, G, random) {
  const p = P3(G.Dpx, G.lanes), a = P3(G.Dpx - 6, G.lanes), inside = P3(G.Dpx, G.lanes - 1);
  const dx = p.clone().sub(a).normalize(), out = p.clone().sub(inside).normalize();
  const yaw = -Math.atan2(dx.z, dx.x);
  function part(along, offset, y, length, h, depth, color) {
    boxes.push([p.x + dx.x * along + out.x * offset, y, p.z + dx.z * along + out.z * offset,
      length, h, depth, yaw, color]);
  }
  // Keep the structure back from trackside cameras on both turns.
  for (let tier = 0; tier < 5; tier++) {
    const height = 3 + tier * 1.7;
    part(-26, 118 + tier * 5, height / 2, 185, height, 5.0, tier % 2 ? '#828e91' : '#adb3ad');
    const colors = ['#626b70', '#82939b', '#918c7e', '#9c7773', '#c0b297', '#768680'];
    for (let seat = 0; seat < 70; seat++) {
      if (random() < .35) continue;
      const along = -115 + seat * 2.55;
      part(along, 118 + tier * 5, height + .85, 1.7, 1.7, 1.4, colors[Math.floor(random() * colors.length)]);
    }
  }
  for (let t = -112; t < 72; t += 22) part(t, 143, 11, 1.1, 22, 1.6, '#758483');
  part(-26, 132, 23, 193, 1.35, 31, '#9baaaa');
  part(-26, 117, 22.3, 194, 1.4, 1.1, '#57716c');
}

function stalls(parent, P3, G, count) {
  const gate = new Group(), boxes = [], spacing = 7.3 / G.laneW, center = G.lanes / 2;
  for (let i = 0; i <= count; i++) {
    const lane = center + (i - count / 2) * spacing;
    const back = P3(-23, lane), front = P3(1.9, lane);
    span(boxes, back, front, 7.8, 1.4, 0.48, '#516960');
    span(boxes, back, front, 13.1, 0.6, 0.6, '#b4bdb4');
    for (const p of [back, front]) boxes.push([p.x, 8.4, p.z, 0.65, 16.8, 0.65, 0, '#6b7e70']);
  }
  for (const u of [-23, 1.9]) span(boxes, P3(u, center - count * spacing / 2), P3(u, center + count * spacing / 2), 17.2, 1.5, 1.4, '#557966');
  solidBatch(gate, new BoxGeometry(1, 1, 1), boxes); parent.add(gate);
  return gate;
}

function contactShadows(parent, count) {
  const texture = canvasMap(64, (ctx, size) => {
    const mid = size / 2, g = ctx.createRadialGradient(mid, mid, 0, mid, mid, mid);
    g.addColorStop(0, 'rgba(24,23,19,.52)'); g.addColorStop(.38, 'rgba(24,23,19,.41)');
    g.addColorStop(.72, 'rgba(24,23,19,.15)'); g.addColorStop(1, 'rgba(24,23,19,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, size, size);
  });
  const plane = new PlaneGeometry(1, 1); plane.rotateX(-Math.PI / 2);
  const shadows = new InstancedMesh(plane, new MeshBasicMaterial({ map: texture, transparent: true, depthWrite: false }), count);
  shadows.instanceMatrix.setUsage(DynamicDrawUsage); shadows.frustumCulled = false; shadows.renderOrder = 1;
  parent.add(shadows);
  return shadows;
}

// One dynamic draw for the whole field. Positions are integrated on the GPU;
// data is uploaded only when a hoof throws a fresh particle.
function kickback(parent, turf, wet, random) {
  const capacity = 128, positions = new Float32Array(3 * capacity), velocities = new Float32Array(3 * capacity);
  const details = new Float32Array(3 * capacity);
  for (let i = 0; i < capacity; i++) details[i * 3] = -1000;
  const geo = new BufferGeometry();
  function attribute(name, values) {
    geo.setAttribute(name, new Float32BufferAttribute(values, 3).setUsage(DynamicDrawUsage));
  }
  attribute('position', positions); attribute('velocity', velocities); attribute('birth', details);
  const uniforms = {
    clock: { value: 0 }, pixels: { value: 200 }, turf: { value: turf ? 1 : 0 },
    tint: { value: new Color(turf ? '#66583a' : wet > 1 ? '#8e7259' : '#c3a480') }
  };
  const mat = new ShaderMaterial({
    uniforms, transparent: true, depthWrite: false,
    vertexShader: `
      attribute vec3 velocity, birth;
      uniform float clock, pixels, turf;
      varying float strength;
      void main(){
        float age=clock-birth.x, f=age/birth.y;
        if(age<0. || age>birth.y || birth.y<=0.) {
          strength=0.; gl_Position=vec4(2.,2.,2.,1.); gl_PointSize=1.; return;
        }
        vec3 p=position+age*velocity; p.y-=age*age*mix(7.,23.,turf);
        vec4 view= modelViewMatrix * vec4(p,1.);
        gl_Position=projectionMatrix*view;
        strength=max(0.,1.-f)*clamp(p.y*2.,0.,1.);
        gl_PointSize=clamp(birth.z*mix(1.+1.5*f,1.,turf)*pixels/max(1.,-view.z),1.,33.);
      }`,
    fragmentShader: `
      uniform vec3 tint; uniform float turf;
      varying float strength;
      void main(){
        vec2 q=2.*gl_PointCoord-1.;
        float dust=1.-smoothstep(.08,1.,dot(q,q));
        float soil=1.-smoothstep(.55,.96,abs(q.x)*.92+abs(q.y));
        float a=strength*mix(.25*dust,.9*soil,turf);
        if(a<.01) discard;
        gl_FragColor=vec4(tint,a);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  });
  const points = new Points(geo, mat); points.frustumCulled = false; points.renderOrder = 2; parent.add(points);
  let cursor = 0, dirty = false;
  return {
    reset() {
      for (let i = 0; i < capacity; i++) geo.attributes.birth.setX(i, -1000);
      dirty = true;
    },
    emit(p, yaw, leg, speed) {
      const dx = Math.cos(yaw), dz = -Math.sin(yaw), side = (leg % 2 ? 1 : -1) * 1.8;
      const x = p.x - dx * 5.5 - dz * side, z = p.z - dz * 5.5 + dx * side;
      const fling = (5 + random() * 8) * speed, spread = (random() - 0.5) * 5;
      geo.attributes.position.setXYZ(cursor, x, .46, z);
      geo.attributes.velocity.setXYZ(cursor, -dx * fling - dz * spread, (turf ? 5 : 4) + random() * 5, -dz * fling + dx * spread);
      geo.attributes.birth.setXYZ(cursor, uniforms.clock.value, turf ? .36 + random() * .16 : .51 + random() * .32,
        turf ? .65 + random() * .7 : 1.6 + random() * 1.9);
      cursor = (cursor + 1) % capacity; dirty = true;
    },
    step(dt, camera, renderer) {
      uniforms.clock.value += dt;
      uniforms.pixels.value = renderer.domElement.height / (2 * Math.tan(camera.fov * Math.PI / 360));
      if (dirty) {
        for (const attr of Object.values(geo.attributes)) attr.needsUpdate = true;
        dirty = false;
      }
    }
  };
}

export function createCourse(scene, {G, data, P3, api, quality = 1}) {
  const group = new Group(); scene.add(group);
  const random = api.rng(api.hashStr('unbranded-racecourse'));
  const turf = data.surface === '芝', wet = { '稍重': 1, '重': 2, '不良': 3 }[data.going] || 0;
  const grass = surfaceMap(true, 0, random), track = turf ? grass : surfaceMap(false, wet, random);
  const wood = environment(group, random, G);
  const groundMaterial = new MeshStandardMaterial({ map: surfaceMap(true, 0, random, true), roughness: 1 });
  groundMaterial.map.repeat.set(70, 70);
  const ground = new Mesh(new PlaneGeometry(5200, 5200), groundMaterial);
  ground.rotation.x = -Math.PI / 2; ground.position.y = -0.17; group.add(ground);
  const first = G.straight ? -230 : -G.us, end = G.straight ? G.Dpx + 420 : first + G.P;
  const inside = -0.65, outside = G.lanes + 0.65;
  trackRibbon(group, P3, first, end, inside, outside, 0, track, turf);
  rail(wood, P3, first, end, inside - .1, true);
  rail(wood, P3, first, end, outside + .1, false);
  if (!turf && !G.straight && /^jra_/.test(data.id || '')) {
    const outer = outside + 62 / G.laneW;
    trackRibbon(group, P3, first, end, outside + .2, outer, -.06, grass, true);
    rail(wood, P3, first, end, outer, false);
  }
  finish(wood, P3, G); spectatorStand(wood, P3, G, random);
  solidBatch(group, new BoxGeometry(1, 1, 1), wood);
  const count = data.horses.length, gate = stalls(group, P3, G, count);
  const shadows = contactShadows(group, count), tmp = new Object3D();
  const effects = kickback(group, turf, wet, random), lastPhase = new Array(count).fill(null);
  const hindToeOff = [.205, .333];
  let lastProgress = -1;
  return {
    updateGate(progress) {
      gate.visible = progress < .105;
      if (progress < lastProgress) { effects.reset(); lastPhase.fill(null); }
      lastProgress = progress;
    },
    updateHorse(index, position, yaw, speed, dt, phase) {
      tmp.position.set(position.x + .42, .12, position.z - .38);
      tmp.rotation.set(0, yaw, 0); tmp.scale.set(20, 1, 8.4);
      tmp.updateMatrix(); shadows.setMatrixAt(index, tmp.matrix);
      const previous = lastPhase[index];
      if (dt > 0 && speed > .18 && previous !== null && phase >= previous) {
        for (let leg = 0; leg < hindToeOff.length; leg++) {
          const cycle = Math.floor(phase - hindToeOff[leg]);
          if (cycle > Math.floor(previous - hindToeOff[leg]) &&
              (quality > 0 || (cycle + leg + index) % 3 === 0)) {
            effects.emit(position, yaw, leg, speed);
          }
        }
      }
      lastPhase[index] = phase;
    },
    setQuality(level) { quality = level; },
    step(dt, camera, renderer) {
      shadows.instanceMatrix.needsUpdate = true;
      effects.step(Math.max(0, dt), camera, renderer);
    },
    dispose() {
      group.removeFromParent();
      const resources = new Set([grass, track]);
      group.traverse(o => {
        if (o.isInstancedMesh) o.dispose();
        if (o.geometry) resources.add(o.geometry);
        if (o.material) {
          resources.add(o.material);
          if (o.material.map) resources.add(o.material.map);
        }
      });
      for (const item of resources) item.dispose();
    }
  };
}
