// Observations of the same test fixtures as crash.spec.ts, at the boundary between the car and its drawing.

import { expect, test } from '@playwright/test';
import { Color, Data3DTexture, Matrix4, Vector3 } from 'three';
import { crash, thing } from '../src/sim/bench/crash';
import { level } from '../src/sim/car';
import { AT, Sight, WIDTH } from '../src/sim/sight';
import { Mounts, wheelOf, yields } from '../src/viewer/car/crush';
import { Breakage } from '../src/viewer/car/breakage';
import { Shards } from '../src/viewer/car/shards';
import { DAMAGE } from '../src/viewer/look/folds';

test('the wheel stays round while the arch folds and the radiator stops against the engine', () => {
  expect(wheelOf('front-wheel-house-left')).toBe(-1);
  expect(yields('body', 'front-wheel-house-left', 'inner')).toBe(DAMAGE.wing);
  expect(wheelOf('steel-wheel-front-left')).toBe(0);
  expect(wheelOf('front-hub-right')).toBe(1);
  expect(wheelOf('tyre-rear-left')).toBe(2);
  expect(yields('body', 'headlamp-left', 'chrome')).toBe(DAMAGE.bowl);
  expect(yields('body', 'headlamp-left', 'clear')).toBe(DAMAGE.lens);
  const { car } = crash(60, [thing('tree', 6, -.5, .42, .42, 13)]);
  const bent = car.skin.bend();
  const row = new Float32Array(WIDTH);
  car.knocked.forEach((wheel, i) => {
    row[AT.wheelBack + i] = wheel.back;
    row[AT.wheelIn + i] = wheel.in;
    row[AT.wheelSteer + i] = car.wheels[i].steer;
  });
  const mounts = new Mounts();
  mounts.update(bent);
  mounts.knocked(new Sight(row));
  const left = new Vector3(.711, .28, 1.289).applyMatrix4(mounts.wheels[0]);
  const right = new Vector3(-.711, .28, 1.289).applyMatrix4(mounts.wheels[1]);
  expect(left.z - right.z).toBeGreaterThan(.15);
  expect(right.z).toBeCloseTo(1.289 - car.knocked[1].back);
  expect(right.x).toBeCloseTo(-.711 + car.knocked[1].in);
  expect(Math.abs(row[AT.wheelSteer + 1])).toBeGreaterThan(.4);
  expect(new Vector3(0, 0, 1).transformDirection(mounts.wheels[1]).x).toBe(0);
  expect(mounts.front).toBeLessThan(0);
  expect(mounts.engine).toBeGreaterThan(.1);
  expect(mounts.radiator(bent, new Vector3(.0865,.797,1.737)).z).toBeGreaterThanOrEqual(1.737 - (mounts.engine + .085));
  mounts.update(null);
  expect(mounts.engine).toBe(0);
  expect(mounts.front).toBe(0);
  expect(mounts.wheels[1]).toEqual(new Matrix4());
});

test('glass breaks once when its frame bends and is whole on the next drive', () => {
  const damage = new Breakage();
  const depths = [0, 0];
  const crowd = {
    passOf: () => 'clear' as const,
    fracture: (number: number, depth: number) => { depths[number] = depth; },
  };
  damage.add(0, DAMAGE.screen, 'windscreen', 'glass', new Vector3(0,1.106,.481), [.702,.168,.271]);
  damage.add(1, DAMAGE.lens, 'headlamp-left', 'clear', new Vector3(.532,.639,1.913), [.125,.077,.041]);
  damage.update(crash(5, [thing('wall',6,0,1,8,2.5)], { z: 3 }).car.skin.bend(),crowd);
  expect(damage.bursts).toHaveLength(0);
  const bent = crash(100, [thing('cow',6,0,1.88,.82,1.39,Math.PI/2)]).car.skin.bend();
  damage.update(bent, crowd, false);
  expect(depths[0]).toBe(0);
  damage.update(bent, crowd, true);
  damage.update(bent, crowd, true);
  expect(damage.bursts.map(({ fragment }) => fragment)).toEqual(['lamp', 'screen']);
  damage.reset(crowd);
  expect(damage.bursts).toHaveLength(0);
  expect(depths).toEqual([0,0]);
});

test('broken lamp pieces bounce, stay behind on the road and disappear on repair', () => {
  const bend = new Data3DTexture();
  const shards = new Shards({ sunWay: { value: new Vector3() }, sunLight: { value: new Color() } }, { value: bend });
  const row = new Float32Array(WIDTH);
  const sight = new Sight(row);
  const pose = new Matrix4();
  shards.follow([{ fragment: 'lamp', at: new Vector3(.5, .64, 1.9), tint: 0xffffff }], pose, level, sight);
  const centres = shards.mesh.geometry.getAttribute('centre');
  expect(shards.mesh.geometry.instanceCount).toBeGreaterThan(0);
  expect(centres.getY(0)).toBeCloseTo(.64);
  for (let i = 0; i < 120; i++) {
    row[AT.time] += .025;
    shards.follow([], pose, level, sight);
  }
  expect(centres.getY(0)).toBeCloseTo(.003);
  const resting = centres.getZ(0);
  row[AT.time] += 1;
  shards.follow([], pose.makeTranslation(0, 0, 25), level, sight);
  expect(centres.getZ(0)).toBe(resting);
  shards.clear();
  expect(shards.mesh.geometry.instanceCount).toBe(0);
  expect(shards.mesh.visible).toBe(false);
  shards.dispose();
  bend.dispose();
});
