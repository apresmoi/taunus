// Read the same two levels of the height map that the ground and blades sample in the shader.
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { expect, test } from '@playwright/test';
import { BufferAttribute, Vector3 } from 'three';
import { places } from '../src/sim/places';
import { at, length, nearest, position, profile, relief, village } from '../src/sim/road';
import { landAt, surfaceAt } from '../src/sim/land';
import { rearHouses } from '../src/sim/land/delegation';
import { exits } from '../src/sim/land/corners';
import { approach, crossings, tracks } from '../src/sim/land/streets';
import { countryside, nearby } from '../src/sim/scenery';
import { nameOf } from '../src/sim/wreck';
import { interruptions } from '../src/viewer/world/roadmap';
import { AT, Sight, WIDTH } from '../src/sim/sight';
import { SURFACES } from '../src/sim/tyre';
import { Traces } from '../src/viewer/car/traces';
import { landmarks } from '../src/viewer/world/buildings';
import { backRow, hidden } from '../src/viewer/world/land/frontages';
import { unpackRidges } from '../src/viewer/world/land/horizon';
import { Prints } from '../src/viewer/world/prints';
import { Surface } from '../src/viewer/world/surfaces';
import { Material, surface, Tile } from '../src/viewer/world/tile';
import type { World } from '../src/viewer/world/world';

for (const phone of [false, true]) {
  test(`the two sides of a rut meet across a page and survive a return on ${phone ? 'phone' : 'desktop'}`, () => {
    const prints = new Prints(phone);
    const { width, data } = prints.map.image;
    const pixels = data as Uint8Array;
    const stride = width * width * 4;
    prints.move(0, 0);
    prints.add({ x: -0.34, z: 0, endX: 0.34, endZ: 0, width: 0.145, depth: 0.045, travel: 0, slip: 0 });
    expect(prints.marked).toBe(true);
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
    expect(prints.marked).toBe(false);
    expect(pixels.some(Boolean)).toBe(false);
    prints.move(0, 0);
    expect(prints.marked).toBe(true);
    expect(Buffer.compare(first, pixels)).toBe(0);
    prints.reset();
    expect(prints.marked).toBe(false);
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
  const traces = new Traces({ prints, phone: true } as unknown as World);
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
  const traces = new Traces({ prints, phone: true } as unknown as World);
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

test('each tuft has one root, shared by the collision index and both drawing sizes', () => {
  const names = new Set<string>();
  let count = 0;
  for (let begin = 0; begin < length; begin += 100) {
    const roots: string[] = [];
    const index = Object.assign(new Tile(begin, true), {
      thing(kind: 'tuft', station: number, left: number) {
        roots.push(nameOf(kind, station, left));
        const land = landAt(station);
        const bank = left > 0 ? land.left : land.right;
        const distance = Math.abs(left);
        if (distance <= bank.shoulder || distance >= bank.fence) throw new Error(roots.at(-1));
      },
    });
    countryside(index);
    for (const name of roots) names.add(name);
    count += roots.length;
    if (![0, 500, 3600, 5400, 9200, 10700, 14300].includes(begin)) continue;
    for (const phone of [true, false]) {
      const grass = new Tile(begin, phone);
      countryside(new Tile(begin, phone), grass);
      expect(grass.parts.map(part => part.name)).toEqual(roots);
      expect(grass.parts.every(part => part.end > part.start)).toBe(true);
    }
  }
  expect(names.size).toBe(count);
  expect(count).toBeGreaterThan(0);
});

test('an unbroken stretch of sound tarmac keeps its materials without a patch of soil', () => {
  const tile = new Tile(0, false);
  const columns = [-3.1, -2.55, -1.82, -1.08, 0, 1.08, 1.82, 2.55, 3.1];
  for (const station of [0, 1]) tile.groundRow(station, columns, true, true);
  tile.finishGround(columns.length, false, false);
  const geometry = tile.geometry();
  expect(geometry.groups.map(group => group.materialIndex)).toEqual([Material.MIDDLE, Material.GROUND]);
  geometry.dispose();
});

test('both distances keep the ground separate from the fences and every repair on the full road material', () => {
  for (const phone of [false, true]) {
    for (const begin of [0, 300, 1800, 2700, 3600, 5400, 6100, 10800]) {
      const tile = new Tile(begin, phone);
      surface(tile);
      const mesh = tile.geometry();
      const detail = mesh.getAttribute('detail');
      const indices = mesh.index!.array;
      const near = mesh.drawRange.count;
      const ends = new Set<number>();
      const corners = { near: 0, distant: 0 };
      let end = 0;
      for (const { start, count, materialIndex } of mesh.groups) {
        expect(start).toBe(end);
        end += count;
        if (materialIndex !== Material.SURFACE) corners[start < near ? 'near' : 'distant'] += count;
        for (const vertex of indices.subarray(start, end)) {
          const ground = detail.getZ(vertex) === Surface.GROUND;
          if (ground !== (materialIndex !== Material.SURFACE)) throw new Error(`Wrong surface at ${begin}, vertex ${vertex}`);
          const station = detail.getX(vertex);
          if (start >= near && ground && (station === begin || station === begin + 100)) ends.add(station);
          if (!ground || materialIndex === Material.GROUND) continue;
          const { damaged, crossing, distance } = interruptions(station);
          const land = landAt(station);
          if (materialIndex === Material.VERGE) {
            const side = detail.getY(vertex) > 0 ? land.left : land.right;
            const offset = Math.abs(detail.getY(vertex));
            if (offset < land.half + .15 || offset > 13.01) throw new Error(`Wrong verge at ${station}`);
            const bare = ['bare', 'ploughed', 'stubble', 'yard'];
            if (bare.includes(side.verge) || bare.includes(side.field)) throw new Error(`Missing soil at ${station}`);
          }
          if (damaged || crossing < 32 || distance < 12 || land.paving !== 'asphalt' || approach(station, 1) || approach(station, -1)
            || (materialIndex === Material.MIDDLE && Math.abs(detail.getY(vertex)) > land.half - .54))
            throw new Error(`Wrong tarmac at ${station}`);
        }
      }
      expect(end).toBe(indices.length);
      expect(mesh.groups.some(({ materialIndex }) => materialIndex === Material.MIDDLE)).toBe(begin < 6100);
      expect(corners.distant).toBeLessThan(corners.near);
      expect(ends.size).toBe(2);
      mesh.dispose();
    }
  }
});

test('side streets cut through the kerb and keep their own paving and a clear mouth', () => {
  for (const [station, , left, right] of crossings) {
    for (const sign of [-1, 1]) {
      const paving = sign > 0 ? left : right;
      if (!paving) continue;
      expect(surfaceAt(station, sign * 8)).toBe(paving);
      if (station < village[1])
        expect(Math.abs(profile(station, sign * 4.31) - profile(station, sign * 4))).toBeLessThan(.01);
      // At the five rounded junctions the streets leave the original
      // corner in different directions. Check each lane in world metres.
      const arms = exits.get(station);
      if (arms) {
        for (const arm of arms) for (let d = 0; d < 34; d += .5) {
          const x = arm.x + d * arm.dx, z = arm.z + d * arm.dz;
          const blocked = nearby(nearest(x, z)).filter(item => {
            const dx = item.x - x, dz = item.z - z;
            const a = Math.abs(dx * item.sine + dz * item.cosine) - item.depth;
            const b = Math.abs(dx * item.cosine - dz * item.sine) - item.width;
            return Math.hypot(Math.max(0, a), Math.max(0, b)) < 2.7;
          });
          expect(blocked.map(item => item.name)).toEqual([]);
        }
        continue;
      }
      const blocked = nearby(station).filter(item =>
        item.left * sign > 4 && item.left * sign < 26 && Math.abs(item.station - station) < item.depth + 2.7);
      expect(blocked.map(item => item.name)).toEqual([]);
    }
  }
  expect(profile(6321, 4.31) - profile(6321, 4)).toBeCloseTo(.14);
  expect(surfaceAt(8569, 8)).toBe('asphalt');
  expect(surfaceAt(8569, -8)).toBe('earth');
  // San Pedro and Pavón continue separately outside the rounded corner.
  expect(surfaceAt(6657.6, 21.2)).toBe('earth');
  expect(surfaceAt(6666.8, 21.1)).toBe('asphalt');
  expect(surfaceAt(6662, 21.1)).toBe('grass');
});

test('a yard has solid sides, a rear wall, and one collision body for the parked lorry', () => {
  const x = 7181.25;
  const yard = nearby(x).filter(item => item.left < -7 && Math.abs(item.station - x) <= 6.26);
  const vehicles = yard.filter(item => item.kind === 'car');
  expect(vehicles).toHaveLength(1);
  expect(vehicles[0].depth * 2).toBeCloseTo(7.08);
  expect(yard.some(item => item.kind === 'wall' && item.left === -28 && item.depth > 6)).toBe(true);
  expect(yard.some(item => item.kind === 'wall' && item.width > 8)).toBe(true);
});

test('a field behind its fence is loose soil, a bare verge is earth, and the rest is grass', () => {
  let [tilled, bare, green] = [0, 0, 0];
  for (let station = 1; station < 6000; station += 7) {
    const land = landAt(station);
    for (const sign of [1, -1]) {
      const { fence, field, verge, shoulder } = sign > 0 ? land.left : land.right;
      if (!fence || approach(station, sign) || land.damp > .6) continue;
      const crop = ['wheat', 'maize', 'soy', 'stubble', 'ploughed', 'sunflower'].includes(field);
      expect(surfaceAt(station, sign * (fence + 2))).toBe(crop ? 'tilled' : ['bare', 'rock'].includes(field) ? 'earth' : 'grass');
      expect(surfaceAt(station, sign * (shoulder + 3))).toBe(['bare', 'rock'].includes(verge) ? 'earth' : 'grass');
      if (crop) tilled++;
      if (verge === 'bare') bare++;
      else green++;
    }
  }
  expect(Math.min(tilled, bare, green)).toBeGreaterThan(50);
});

test('the land in the distance stays below the road, its ditches and the banks of the stream', () => {
  for (const name of ['ridges', 'ridges-small']) {
    const file = gunzipSync(readFileSync(new URL(`../public/world/land/${name}.bin`, import.meta.url)));
    const { vertices, faces } = unpackRidges(new Uint8Array(file).buffer);
    // The corners that lie near each spot of the lap, by squares of 40 metres
    const squares = new Map<string, number[]>();
    for (let i = 0; i < faces.length; i += 3) {
      const corners = [0, 1, 2].map(j => 3 * faces[i + j]);
      const [west, east] = [Math.min(...corners.map(c => vertices[c])), Math.max(...corners.map(c => vertices[c]))];
      const [south, north] = [Math.min(...corners.map(c => vertices[c + 2])), Math.max(...corners.map(c => vertices[c + 2]))];
      if (east - west > 200 || north - south > 200) continue;
      for (let a = Math.floor(west / 40); a <= east / 40; a++)
        for (let b = Math.floor(south / 40); b <= north / 40; b++) {
          const square = squares.get(`${a}/${b}`);
          if (square) square.push(i);
          else squares.set(`${a}/${b}`, [i]);
        }
    }
    let checked = 0;
    for (let station = 0; station < length; station += 5)
      for (let left = -19.5; left <= 19.5; left += 1.3) {
        const { x, z } = position(station, left);
        for (const i of squares.get(`${Math.floor(x / 40)}/${Math.floor(z / 40)}`) ?? []) {
          const [a, b, c] = [0, 1, 2].map(j => 3 * faces[i + j]);
          const [bx, bz, cx, cz] = [vertices[b] - vertices[a], vertices[b + 2] - vertices[a + 2], vertices[c] - vertices[a], vertices[c + 2] - vertices[a + 2]];
          const area = bx * cz - cx * bz;
          const s = ((x - vertices[a]) * cz - cx * (z - vertices[a + 2])) / area;
          const t = (bx * (z - vertices[a + 2]) - (x - vertices[a]) * bz) / area;
          if (!(s >= 0 && t >= 0 && s + t <= 1)) continue;
          const y = vertices[a + 1] + s * (vertices[b + 1] - vertices[a + 1]) + t * (vertices[c + 1] - vertices[a + 1]);
          checked++;
          if (y > relief(station, left) - .1) throw new Error(`${name} stands ${(y - relief(station, left)).toFixed(2)} m out of the ground at ${station}, ${left.toFixed(1)}`);
        }
      }
    expect(checked).toBeGreaterThan(90000);
  }
});

test('the farm tracks cross a filled ditch and leave the fence either side of the gate', () => {
  for (const { centre, side } of tracks) {
    const ground = landAt(centre);
    const bank = side > 0 ? ground.left : ground.right;
    expect(bank.fence).toBeGreaterThan(0);
    expect(bank.deep).toBe(0);
    expect(surfaceAt(centre, side * 8)).toBe('earth');
  }
});

test('the houses down a side street stay solid beyond the farm fence distance', () => {
  const row = [...rearHouses(new Tile(7100, false))].filter(house => Math.abs(house.left) > 54);
  expect(row.length).toBeGreaterThan(0);
  for (const { station, left, y, height } of row) {
    const wall = nearby(station).find(item => item.name === nameOf('wall', station, left));
    expect(wall?.bottom).toBeCloseTo(y - 1);
    expect(wall?.top).toBeCloseTo(y + height);
  }
});

test('a facade hides only whole houses beyond it and both levels of detail return above the eaves', () => {
  const eye = new Vector3(0, 1.6, 0), high = new Vector3(0, 6, 0);
  const wall = { ax: -6, az: 8, bx: 6, bz: 8, top: 4 };
  const house = { x: 0, z: 55, top: 5, start: 3, middle: 15 };
  expect(hidden(eye, house, wall)).toBe(true);
  expect(hidden(eye, { ...house, z: -55 }, wall)).toBe(false);
  expect(hidden(eye, { ...house, x: 34 }, wall)).toBe(false);
  expect(hidden(eye, { ...house, top: 23 }, wall)).toBe(false);
  const index = new BufferAttribute(Uint16Array.from({ length: 24 }, (_, i) => i), 1);
  const original = index.array.slice();
  const visible = backRow(index, [house, { ...house, x: 50, start: 9, middle: 21 }], 12, 24)!;
  for (const close of [true, false]) {
    expect(visible(eye, [wall], close)).toBe(6);
    const offset = close ? 0 : 12;
    expect(index.array.slice(offset + 3, offset + 6)).toEqual(original.slice(offset + 9, offset + 12));
  }
  for (const close of [false, true]) expect(visible(high, [wall], close)).toBe(0);
  expect(index.array).toEqual(original);
});

test('each level of the village keeps just its graded strip in the opaque road draw', () => {
  for (const begin of [6300, 7600, 8100]) {
    const tile = new Tile(begin, begin === 7600);
    surface(tile);
    landmarks(tile);
    const geometry = tile.geometry();
    const detail = geometry.getAttribute('detail');
    const indices = geometry.index!.array;
    let end = 0;
    const starts = new Set<number>();
    for (const { start, count, materialIndex } of geometry.groups) {
      expect(start).toBe(end);
      end = start + count;
      if (materialIndex === Material.MIDDLE || materialIndex === Material.VERGE) {
        expect(indices.subarray(start, end).every(i => {
          const station = detail.getX(i);
          return !approach(station, 1) && !approach(station, -1);
        })).toBe(true);
      }
      const ground = materialIndex !== Material.SURFACE;
      if (ground && [0, tile.skip, tile.horizon].includes(start)) starts.add(start);
      expect(indices.subarray(start, end).every(i => (detail.getZ(i) === Surface.GROUND) === ground)).toBe(true);
    }
    expect([...starts]).toEqual([0, tile.skip, tile.horizon]);
    expect(end).toBe(indices.length);
    geometry.dispose();
  }
});
