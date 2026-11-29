import {
  AnimationMixer, Group, Matrix4, Quaternion, DataTexture, Float32BufferAttribute,
  SRGBColorSpace, LinearFilter, LinearMipmapLinearFilter
} from 'three';
import { clone } from 'three/addons/utils/SkeletonUtils.js';

const SCALE = 8.2;
const TAU = 2 * Math.PI;
// Cycles start on the trailing hind leg. The fore pair land after the hind pair,
// then all four legs fold underneath the body during suspension.
const FEET = [['hindHoofR', .02], ['hindHoofL', .18],
  ['foreHoofR', .43], ['foreHoofL', .52]];
const CLIPS = ['Idle', 'Canter_InPlace', 'Gallop_InPlace', 'Drive_InPlace'];
const clamp = x => Math.max(0, Math.min(1, x));
const smooth = x => { const t = clamp(x); return t*t*(3-2*t); };

// Two skinned flaps share one small linen texture across the entire field.
// Project in bind space so the binding follows the cloth when the body flexes.
const clothCache = new WeakMap();
function fitSaddleCloth(mesh) {
  const source = mesh.geometry;
  let cloth = clothCache.get(source);
  if (!cloth) {
    const size = 64, pixels = new Uint8Array(size * size * 4);
    for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
      const edge = Math.min(x, size-1-x, y, size-1-y);
      const corner = Math.min(x, size-1-x) + y; // chamfer the two bottom tips
      const offset = 4 * (y * size + x);
      const thread = ((x%2)*2 - (y%3)) * 2;
      const hem = Math.min(edge, corner-5) < 3;
      pixels[offset] = (hem ? 134 : 195) + thread;
      pixels[offset+1] = (hem ? 105 : 182) + thread;
      pixels[offset+2] = (hem ? 77 : 159) + thread;
      pixels[offset+3] = corner < 5 ? 0 : 255;
    }
    const map = new DataTexture(pixels, size, size);
    map.colorSpace = SRGBColorSpace;
    map.generateMipmaps = true;
    map.minFilter = LinearMipmapLinearFilter;
    map.magFilter = LinearFilter;
    map.needsUpdate = true;
    const geometry = source.clone();
    geometry.computeBoundingBox();
    const { min, max } = geometry.boundingBox;
    const pos = geometry.attributes.position;
    const uv = [];
    for (let i=0; i<pos.count; i++) uv.push((pos.getX(i)-min.x)/(max.x-min.x),
      (pos.getY(i)-min.y)/(max.y-min.y));
    geometry.setAttribute('uv', new Float32BufferAttribute(uv, 2));
    const material = mesh.material.clone();
    material.color.setHex(0xffffff);
    material.map = map;
    material.alphaTest = .5;
    material.roughness = .96;
    cloth = { geometry, material, map, users: 0 };
    clothCache.set(source, cloth);
  }
  mesh.geometry = cloth.geometry;
  mesh.material = cloth.material;
  cloth.users++;
  return () => {
    if (--cloth.users) return;
    cloth.geometry.dispose(); cloth.map.dispose(); cloth.material.dispose();
    clothCache.delete(source);
  };
}

// The oval sole rolls from heel to toe. Both samples are relative to the
// hoof pivot (8.5 cm above the track in the planted key of the bundled GLB).
function soleHeight(chain, matrix) {
  matrix.identity();
  for (const joint of chain) {
    joint.updateMatrix();
    matrix.multiply(joint.matrix);
  }
  const e = matrix.elements;
  return e[13] - .085 * e[5] + Math.min(-.038 * e[1], .068 * e[1]);
}

export function createHorseRig(gltf, number, paint) {
  const root = new Group();
  const model = clone(gltf.scene);
  model.scale.setScalar(SCALE);
  root.add(model);
  const materials = [], skeletons = new Set(), releaseCloth = [];
  const colors = { Coat: paint.body, Points: paint.legs, ManeTail: paint.points,
    Silks: paint.silk, Sleeves: paint.silk, Cap: paint.cap };
  model.traverse(node => {
    if (!node.isMesh) return;
    node.castShadow = true;
    node.frustumCulled = false; // The director culls complete animated horses.
    if (node.skeleton) skeletons.add(node.skeleton);
    const name = node.material.name;
    if (name === 'SaddleCloth') {
      releaseCloth.push(fitSaddleCloth(node));
      return;
    }
    if (!colors[name]) return; // Borrow shared tack, eyes and hoof materials.
    const mat = node.material = node.material.clone();
    materials.push(mat);
    mat.color.set(colors[name]);
    if (name === 'Coat') {
      // Keep the GLB's fibre normal and roughness atlases. The wider highlight
      // follows the shoulder and haunch without giving them a plastic finish.
      mat.normalScale.setScalar(.93);
      mat.roughness = .85;
    }
  });
  const mixer = new AnimationMixer(model);
  const actions = CLIPS.map(name =>
    mixer.clipAction(gltf.animations.find(clip => clip.name === name)).play());
  function clipAt(index, weight, cycle) {
    const action = actions[index];
    action.enabled = weight > 0;
    action.time = cycle * action.getClip().duration;
    action.setEffectiveWeight(weight);
  }
  const feet = FEET.map(([name, touchdown]) => {
    const chain = [];
    for (let node = model.getObjectByName(name); node && node !== root; node = node.parent)
      chain.unshift(node);
    return { chain, touchdown };
  });
  const matrix = new Matrix4();
  // Save the sampled pose before adding small secondary motions. Restoring it
  // on entry also makes a repeated frame or backwards seek deterministic.
  const overlays = ['neckUpper', 'jockeyTorso', 'jockeyHead', 'jockeyArmL', 'jockeyArmR']
    .map(name => ({ bone: model.getObjectByName(name), sampled: new Quaternion() }));
  for (const layer of overlays) layer.sampled.copy(layer.bone.quaternion);
  const effortScale = 1 + .07 * Math.sin(number * 1.73);
  function pitch(index, radians) {
    const { bone, sampled } = overlays[index];
    sampled.copy(bone.quaternion);
    bone.rotateZ(radians);
  }

  return {
    root,
    update(phase, speed, lean, drive) {
      const cycle = phase - Math.floor(phase);
      const fast = smooth((speed - .32) / .43), run = smooth(speed / .35);
      const finish = clamp(drive);
      for (const layer of overlays) layer.bone.quaternion.copy(layer.sampled);
      clipAt(0, 1-run, cycle);
      clipAt(1, run*(1-fast), cycle);
      clipAt(2, run*fast*(1-finish), cycle);
      clipAt(3, run*fast*finish, cycle);
      mixer.update(0);
      const nod = Math.sin(TAU * (cycle - .18)) * run;
      const driveBeat = Math.sin(TAU * (cycle - .34)) * finish * run * effortScale;
      pitch(0, .037 * nod);
      pitch(1, -.061 * driveBeat);
      pitch(2, .041 * driveBeat - .018 * nod);
      pitch(3, .078 * driveBeat);
      pitch(4, .078 * driveBeat);

      model.rotation.x = lean;
      model.position.y = 0;
      let clearance = Infinity, support = 0;
      for (const { chain, touchdown } of feet) {
        clearance = Math.min(clearance, soleHeight(chain, matrix));
        const t = (cycle - touchdown + 1.02) % 1;
        support = Math.max(support, smooth(t/.024) * smooth((.19-t)/.055));
      }
      // Correct a banked hoof in stance, leave the baked flight arc intact.
      const correction = clearance < 0 ? -clearance : -clearance * support * fast;
      model.position.y = Math.max(-.40, Math.min(.95, correction));
    },
    dispose() {
      root.removeFromParent();
      mixer.stopAllAction();
      mixer.uncacheRoot(model);
      for (const skeleton of skeletons) skeleton.dispose();
      for (const material of materials) material.dispose();
      for (const release of releaseCloth) release();
    }
  };
}
