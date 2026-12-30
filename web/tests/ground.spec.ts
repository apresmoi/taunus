// Read the same two levels of the height map that the ground and blades sample in the shader.
import { expect, test } from '@playwright/test';
import { places } from '../src/sim/places';
import { at } from '../src/sim/road';
import { AT, Sight, WIDTH } from '../src/sim/sight';
import { SURFACES } from '../src/sim/tyre';
import { Traces } from '../src/viewer/car/traces';
import { Prints } from '../src/viewer/world/prints';
import type { World } from '../src/viewer/world/world';

for (const phone of [false, true]) {
  test(`the two sides of a rut meet across a page and survive a return on ${phone ? 'phone' : 'desktop'}`, () => {
    const prints = new Prints(phone);
    const { width, data } = prints.map.image;
    const pixels = data as Uint8Array;
    const stride = width * width * 4;
    prints.move(0, 0);
    prints.add({ x: -0.34, z: 0, endX: 0.34, endZ: 0, width: 0.145, depth: 0.045, travel: 0, slip: 0 });
    const first = pixels.slice();
    for (const layer of [0, 81]) {
      const tile = first.subarray(layer * stride, (layer + 1) * stride);
      // On the phone the distant footprint straddles two rows of twelve-centimetre texels.
      const minimum = phone && layer ? 22 : 45;
      expect(tile.some((value, i) => i % 4 === 0 && value >= minimum)).toBe(true);
      // The gutter of the next page is an exact copy of the last column, even for dislodged clods.
      for (let row = 0; row < width; row++) {
        const edge = row * width * 4;
        const west = (layer + 8) * stride + edge + (width - 2) * 4;
        expect(first.slice(west, west + 8)).toEqual(tile.slice(edge, edge + 8));
      }
    }
    expect(first.some((value, i) => i % 4 === 1 && value > 0)).toBe(true);
    prints.move(-8400, 9100);
    expect(pixels.some(Boolean)).toBe(false);
    prints.move(0, 0);
    expect(Buffer.compare(first, pixels)).toBe(0);
    prints.reset();
    prints.move(1200, 350);
    prints.move(0, 0);
    expect(pixels.some(Boolean)).toBe(false);
  });
}

test('a locked wheel erases the tread and piles up soil ahead of it', () => {
  const prints = new Prints(false);
  const { width, data } = prints.map.image;
  const pixels = data as Uint8Array;
  prints.move(0, 0);
  const stroke = { x: 0.4, z: 0.2, endX: 0.4, endZ: 0.7, width: 0.145, depth: 0.045, travel: 0, slip: 0 };
  const middle = (z: number) => 4 * (width * (z + 1) + 41);
  prints.add(stroke);
  const tread = Array.from({ length: 40 }, (_, i) => pixels[middle(24 + i) + 2]);
  expect(Math.max(...tread) - Math.min(...tread)).toBeGreaterThan(70);
  expect(pixels[middle(76) + 1]).toBe(0);
  prints.add({ ...stroke, slip: 1, locked: true });
  expect(tread.every((_, i) => pixels[middle(24 + i) + 2] === 255)).toBe(true);
  expect(pixels[middle(76) + 1]).toBeGreaterThan(30);
});

test('only the loaded wheel presses the sand, the body can plough it and replacement clears both', () => {
  const prints = new Prints(true);
  const traces = new Traces({ prints, phone: true, restoreGrass() {} } as unknown as World);
  const road = at(places.find((place) => place.id === 'gravel')!.at);
  const row = new Float32Array(WIDTH);
  row[AT.x] = road.x;
  row[AT.z] = road.z;
  row[AT.yaw] = road.heading;
  row[AT.soil] = SURFACES.indexOf('sand');
  row[AT.sink] = 0.045;
  const pixels = prints.map.image.data as Uint8Array;
  const sight = new Sight(row);
  traces.follow(sight);
  expect(pixels.some(Boolean)).toBe(false);
  row[AT.time] = 0.02;
  row[AT.wheelLoad] = 3000;
  traces.follow(sight);
  expect(pixels.some((value, i) => i % 4 === 0 && value === 45)).toBe(true);
  const [ahead, aside] = [0.24 * Math.cos(road.heading), 0.24 * Math.sin(road.heading)];
  traces.dig(Float32Array.of(road.x - aside, road.z - ahead, road.x + aside, road.z + ahead, 0.55, 0.072));
  expect(pixels.some((value, i) => i % 4 === 0 && value >= 60 && value <= 72)).toBe(true);
  row[AT.placed]++;
  row[AT.wheelLoad] = 0;
  traces.follow(sight);
  expect(pixels.some(Boolean)).toBe(false);
  traces.dispose();
});

test('a rolling tyre stays clean on asphalt, carries soil out of a rut and leaves rubber under braking', () => {
  const prints = new Prints(true);
  const traces = new Traces({ prints, phone: true, restoreGrass() {} } as unknown as World);
  const pixels = prints.map.image.data as Uint8Array;
  const row = new Float32Array(WIDTH);
  const sight = new Sight(row);
  const road = at(places.find((place) => place.id === 'ruta')!.at);
  row[AT.wheelLoad] = 3000;
  row[AT.roadSpeed] = 10;
  row[AT.wheelSpeed] = 34;
  row[AT.yaw] = road.heading;
  function roll(surface: 'asphalt' | 'mud', offset: number) {
    row[AT.time] += 0.05;
    row[AT.x] = road.x + Math.sin(road.heading) * offset;
    row[AT.z] = road.z + Math.cos(road.heading) * offset;
    row[AT.soil] = SURFACES.indexOf(surface);
    row[AT.sink] = surface === 'mud' ? 0.055 : 0;
    traces.follow(sight);
  }
  roll('asphalt', 0);
  roll('asphalt', 0.5);
  expect(pixels.some(Boolean)).toBe(false);
  roll('mud', 1);
  roll('mud', 1.5);
  expect(traces.group.children[0].visible).toBe(false);
  prints.reset();
  roll('asphalt', 2);
  expect(pixels.some((value, i) => i % 4 === 3 && value !== 0)).toBe(true);
  expect(pixels.some((value, i) => i % 4 !== 3 && value !== 0)).toBe(false);
  row[AT.wheelSpeed] = 0;
  row[AT.tyreSlip] = 1;
  roll('asphalt', 2.5);
  roll('asphalt', 3);
  expect(pixels.some((value, i) => i % 4 === 2 && value === 255)).toBe(true);
  expect(traces.group.children[0].visible).toBe(true);
  traces.reset();
  expect(traces.group.children[0].visible).toBe(false);
  traces.dispose();
});
