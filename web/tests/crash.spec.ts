// Run npx playwright test crash. The same crash tests as in src/sim/bench/crash.ts, against what laboratories and accident
// reports say about cars of that time and size. No browser is needed.

import { expect, test } from '@playwright/test';
import { crash, fence, gate, rail, type Run, stray, thing } from '../src/sim/bench/crash';
import { level, type Road } from '../src/sim/car';
import { STROKE } from '../src/sim/furrows';
import { rubbedAt } from '../src/sim/wreck';

const wall = (across = 0, width = 8) => thing('wall', 6, across, 1, width, 2.5);
const cow = (turn = Math.PI / 2) => thing('cow', 6, 0, 1.88, 0.82, 1.39, turn);
const degrees = Math.PI / 180;

/** Nothing comes from nowhere: no energy, no height, no spin. */
function isCalm({ gained, rose, before }: Run, height = 0.15) {
  expect(gained).toBeLessThan(Math.max(1500, 0.02 * 600 * before ** 2));
  expect(rose).toBeLessThan(height);
}

test('a wall at 48 km/h pushes the nose in by half a metre, and the car bounces back a little', () => {
  const run = crash(48, [wall()]);
  expect(run.car.crushed.front).toBeGreaterThan(0.5);
  expect(run.car.crushed.front).toBeLessThan(0.68);
  expect(run.crash!.peak).toBeGreaterThan(20);
  expect(run.crash!.peak).toBeLessThan(40);
  // A tenth of its speed at most comes back
  expect(run.crash!.lost).toBeGreaterThan(run.before);
  expect(run.crash!.lost).toBeLessThan(1.15 * run.before);
  expect(Math.abs(run.yaw)).toBeLessThan(2 * degrees);
  isCalm(run);
});

test('at walking pace only the bumper gives way', () => {
  const run = crash(5, [wall()], { z: 3 });
  expect(run.car.crushed.front).toBeLessThan(0.06);
  expect(run.car.skin.deepest('hood', 'windscreen', 'roof')).toBe(0);
  isCalm(run, 0.02);
});

test('a wall that meets four tenths of the nose turns the car', () => {
  const run = crash(56, [wall(-3.67, 7)]);
  expect(run.car.crushed.front).toBeGreaterThan(0.65);
  expect(run.yaw).toBeLessThan(-15 * degrees);
  // The wheel of that corner has gone back and rubs, the other one still turns.
  const [left, right] = run.car.knocked;
  expect(right.back).toBeGreaterThan(0.08);
  expect(right.back).toBeGreaterThan(2 * left.back);
  isCalm(run);
});

test('a pole cuts deeper into the side than into the nose holds against it', () => {
  const nose = crash(48, [thing('wall', 6, 0, 0.28, 0.28, 8)]);
  expect(nose.car.crushed.front).toBeGreaterThan(0.6);
  expect(nose.car.crushed.front).toBeLessThan(0.95);
  const side = crash(29, [thing('wall', 6, 0, 0.25, 0.25, 8)], { turn: 90 * degrees, sideways: -90 * degrees, z: 4.9 });
  expect(side.car.crushed.right).toBeGreaterThan(0.33);
  expect(side.car.crushed.right).toBeLessThan(0.6);
  isCalm(nose);
  isCalm(side);
});

test('a thin tree breaks, and a thick one stops the car', () => {
  const thin = crash(80, [thing('tree', 6, 0, 0.15, 0.15, 7)]);
  expect(thin.car.wreckage.struck[0].how).toBe('broken');
  expect(thin.after).toBeGreaterThan(0.8 * thin.before);
  // The trunk comes down although the car is far away by then.
  expect(thin.car.wreckage.struck[0].pieces[0].solid.y).toBeLessThan(0.8);
  const thick = crash(60, [thing('tree', 6, 0, 0.4, 0.4, 13)]);
  expect(thick.car.wreckage.struck[0].how).toBe('shaken');
  expect(thick.crash!.lost).toBeGreaterThan(thick.before);
  expect(Math.abs(thick.after)).toBeLessThan(1);
  isCalm(thin);
  isCalm(thick);
});

test('the body draws furrows through earth, which stays on it, and tarmac scratches it', () => {
  const slide = (surface: 'grass' | 'asphalt') => {
    const road: Road = (x, z, ground) => {
      level(x, z, ground);
      ground.surface = surface;
    };
    const { car } = crash(50, [], { road, seconds: 3, tumbles: 8 });
    const { dug = new Float32Array(), bent } = car.tell(3);
    return { car, dug, roof: rubbedAt(bent!, 0.45, 1.35, 0.1) };
  };
  const { car, dug, roof } = slide('grass');
  expect(dug.length).toBeGreaterThan(20 * STROKE);
  let farthest = 0;
  for (let i = 0; i < dug.length; i += STROKE) {
    const [x, z, endX, endZ, width, depth] = dug.subarray(i, i + STROKE);
    expect(Math.hypot(endX - x, endZ - z)).toBeLessThan(0.7);
    expect(width).toBeLessThan(0.35);
    expect(depth).toBeLessThan(0.3);
    farthest = Math.max(farthest, endZ);
  }
  // It has dug up to where it lies now.
  expect(Math.abs(farthest - car.z)).toBeLessThan(2.8);
  expect(roof[0]).toBeGreaterThan(0.2);
  expect(roof[1]).toBe(0);
  const hard = slide('asphalt');
  expect(hard.dug).toHaveLength(0);
  expect(hard.roof[0]).toBe(0);
  expect(hard.roof[1]).toBeGreaterThan(0.2);
});

test('a cow at 100 km/h is swept off her legs onto the hood and into the windscreen', () => {
  const run = crash(100, [cow()]);
  const { car } = run;
  // Two bodies of 1200 and 500 kg
  expect(run.crash!.lost / run.before).toBeGreaterThan(0.18);
  expect(run.crash!.lost / run.before).toBeLessThan(0.36);
  expect(car.glassBroken).toBe(true);
  expect(car.crushed.front).toBeGreaterThan(0.2);
  expect(car.skin.deepest('hood')).toBeGreaterThan(0.1);
  expect(Math.abs(run.roll)).toBeLessThan(10 * degrees);
  const [herself] = car.wreckage.struck;
  // All of her pieces still hang together, and she lies on the ground
  const { pieces } = herself;
  expect(pieces).toHaveLength(12);
  for (const { solid } of pieces) {
    expect(Math.hypot(solid.x - pieces[0].solid.x, solid.z - pieces[0].solid.z)).toBeLessThan(2.6);
    expect(solid.y).toBeLessThan(1.6);
    expect(solid.y).toBeGreaterThan(0);
  }
  isCalm(run);
});

test('a cow that is nudged stays on her legs', () => {
  const { car } = crash(5, [cow()], { z: 2.6 });
  const [{ pieces }] = car.wreckage.struck;
  expect(pieces[1].solid.y).toBeGreaterThan(0.8);
  expect(car.glassBroken).toBe(false);
});

test('a guard rail leads the car back', () => {
  for (const [kmh, angle] of [[80, 20], [100, 25]]) {
    // Later the wheel that has been knocked aside may lead it into the rail once more.
    const run = crash(kmh, rail(), { turn: angle * degrees, x: -4.6, seconds: 1.15 });
    const { car } = run;
    // Away from it again, at a small angle, and as fast as two thirds of before
    const leaves = Math.atan2(-car.vx, car.vz) / degrees;
    expect(leaves).toBeGreaterThan(0);
    expect(leaves).toBeLessThan(18);
    expect(Math.hypot(car.vx, car.vz)).toBeGreaterThan(0.55 * run.before);
    expect(run.roll).toBeLessThan(15 * degrees);
    isCalm(run);
  }
});

test('wires and posts of a fence hold a slow car, and tear for a fast one', () => {
  expect(Math.abs(crash(30, fence()).after)).toBeLessThan(1);
  const fast = crash(80, fence());
  expect(fast.after).toBeGreaterThan(0.6 * fast.before);
  expect(fast.car.wreckage.struck.some(({ how }) => how === 'cut')).toBe(true);
  expect(fast.car.wreckage.struck.some(({ how }) => how === 'uprooted')).toBe(true);
  // Between two posts the wires hardly slow it down, which is a crash all the same.
  const { crash: through } = crash(90, fence(), { x: 2.5 });
  expect(through!.into).toBe('wires');
  expect(through!.lost).toBeGreaterThan(0.5);
  expect(through!.lost).toBeLessThan(4);
});

test('a farm gate swings open for a slow car and comes off its hinges for a fast one', () => {
  const halves = ({ car }: Run) => car.wreckage.struck.find(({ name }) => name.startsWith('gate/'))!.pieces.map(({ solid }) => solid);
  const slow = crash(15, gate(), { seconds: 4 });
  for (const { y, yy, xz } of halves(slow)) {
    // As high above the ground and as upright as before, but no longer across the way
    expect(y).toBeGreaterThan(0.75);
    expect(y).toBeLessThan(0.85);
    expect(yy).toBeGreaterThan(0.98);
    expect(Math.abs(xz)).toBeLessThan(0.8);
  }
  const fast = crash(60, gate(), { seconds: 6 });
  expect(fast.after).toBeGreaterThan(0.6 * fast.before);
  for (const { y, wx, wy, wz } of halves(fast)) {
    expect(y).toBeLessThan(0.4);
    expect(Math.hypot(wx, wy, wz)).toBeLessThan(0.5);
  }
  isCalm(slow);
  isCalm(fast);
});

test('nothing that is knocked over whirls about itself like a top', () => {
  const round = (kind: 'tree' | 'bush' | 'pole', thick: number, height: number) => [thing(kind, 6, 0, thick, thick, height)];
  for (const x of [0.2, 0.45, 0.7]) {
    // Wires hold posts and poles, and their branches the others.
    expect(crash(90, fence(), { x }).whirl).toBeLessThan(20);
    for (const things of [round('bush', 0.1, 3.5), round('tree', 0.17, 5), round('pole', 0.24, 9)]) expect(crash(90, things, { x }).whirl, things[0].kind).toBeLessThan(8);
  }
});

test('whoever drives off the road blindly gains nothing from it', () => {
  for (let seed = 1; seed <= 24; seed++) {
    const { gained, before, spin, from } = stray(seed);
    expect(gained / (612 * before ** 2 + 5000), from).toBeLessThan(0.05);
    expect(spin, from).toBeLessThan(12);
  }
});
