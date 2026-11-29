import { strict as assert } from 'node:assert';
import test from 'node:test';
import { createQuality } from '../site/3d/quality.mjs';

test('the viewport and device select the initial tier', () => {
  const device = {deviceMemory: 8, hardwareConcurrency: 8};
  assert.equal(createQuality(960, device).level, 2);
  assert.equal(createQuality(393, device).level, 1);
  assert.equal(createQuality(960, {...device, deviceMemory: 2}).level, 0);
});

test('sustained low fps lowers quality; one slow frame or a hidden-tab gap does not', () => {
  const quality = createQuality(960, {});
  for (const frame of [6, 0.2, ...Array(9).fill(1 / 60)]) quality.observe(frame);
  assert.equal(quality.level, 2);
  for (let i = 0; i < 20; i++) quality.observe(1 / 26);
  assert.equal(quality.level, 1);
  for (let i = 0; i < 10; i++) quality.observe(0.10);
  assert.equal(quality.level, 0);
  assert.equal(quality.pixelRatio(3), 0.75);
});

test('the explicit high-quality preview keeps its requested level', () => {
  const quality = createQuality(393, {hardwareConcurrency: 2}, true);
  for (let i = 0; i < 30; i++) quality.observe(1 / 8);
  assert.equal(quality.level, 2);
});
