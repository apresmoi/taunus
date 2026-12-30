import { expect, test } from '@playwright/test';
import { roadsides } from '../src/sim/land/roadsides';
import { position, profile } from '../src/sim/road';
import { nameOf, Whereabouts } from '../src/sim/wreck';
import { Damage } from '../src/viewer/world/damage';
import { Tile } from '../src/viewer/world/tile';

test('a returning tile remembers the fallen post until the car is put back', () => {
  const damage = new Damage(() => {});
  const where = new Whereabouts();
  const station = 302.5, left = -13;
  const { x, z } = position(station, left);
  const y = profile(station, left);
  const name = nameOf('post', station, left);
  const tile = new Tile(300, false);
  tile.part('post', station, left);
  tile.box(station, left, y, 0.125, 0.13, 1.36, 0x77624c);
  tile.part();
  const first = tile.geometry();
  const original = first.getAttribute('position').array.slice();
  damage.register(tile, first);
  damage.receive({ name, time: 1, how: 'uprooted', push: [0, 0, 630], at: [x, y + 0.41, z] });
  where.pass({ names: [name], places: new Float32Array([x, y, z + 2, Math.SQRT1_2, 0, 0, Math.SQRT1_2]) });
  damage.follow(where, 3);
  const fallen = first.getAttribute('position').array.slice();
  expect(fallen).not.toEqual(original);
  damage.unregister(first);
  expect(first.getAttribute('position').array).toEqual(original);
  const second = tile.geometry();
  damage.register(tile, second);
  damage.follow(where, 5);
  expect(second.getAttribute('position').array).toEqual(fallen);
  damage.receive(null);
  expect(second.getAttribute('position').array).toEqual(original);
  expect(damage.hits.size).toBe(0);
  damage.clear();
  first.dispose();
  second.dispose();
});

test('a wire starts at the first pull, then interpolates between actual points of contact', () => {
  const where = new Whereabouts();
  const name = 'wires/trial/1#2';
  const moves = (x: number, y: number, z: number) => ({ names: [name], places: new Float32Array([x, y, z, 0, 0, 0, 1]) });
  where.pass(moves(0, 0, 0));
  where.near(moves(2, 1, 301), 0.5);
  expect(where.now.get(name)?.[2]).toBe(301);
  where.pass(moves(2, 1, 301));
  where.near(moves(2, 1, 302), 0.5);
  expect(where.now.get(name)?.[2]).toBe(301.5);
});

test('the three power lines follow the far pole even if its tile is absent', () => {
  const damage = new Damage(() => {});
  const where = new Whereabouts();
  const tile = new Tile(0, false);
  roadsides(tile);
  const lines = tile.parts.filter(part => part.name === nameOf('wires', 75, 16));
  expect(lines).toHaveLength(3);
  const name = nameOf('pole', 127, 16);
  const { x, z } = position(127, 16), y = profile(127, 16);
  damage.receive({ name, time: 1, how: 'broken', at: [x, y + 0.5, z], push: [0, 0, 2800] });
  where.pass({ names: [name], places: new Float32Array([x, y, z, Math.SQRT1_2, 0, 0, Math.SQRT1_2]) });
  damage.follow(where, 2);
  const geometry = tile.geometry();
  const points = geometry.getAttribute('position');
  const before = points.array.slice();
  damage.register(tile, geometry);
  damage.follow(where, 4);
  for (const { start, end } of lines) {
    expect(points.getY(start)).toBeCloseTo(before[start * 3 + 1], 2);
    expect(points.getY(end - 1)).toBeLessThan(before[(end - 1) * 3 + 1] - 5);
  }
  damage.receive(null);
  expect(points.array).toEqual(before);
  damage.clear();
  geometry.dispose();
});

test('a bent rail spans the join and resetting restores the profile, paint and scratches', () => {
  const damage = new Damage(() => {});
  const where = new Whereabouts();
  const tile = new Tile(1800, false);
  roadsides(tile);
  const geometry = tile.geometry();
  const channels = ['position', 'tint', 'uv'].map(key => geometry.getAttribute(key).array);
  const before = channels.map(channel => channel.slice());
  damage.register(tile, geometry);
  const name = nameOf('rail', 1841, -4.62);
  const { x, z, heading } = position(1842.5, -4.62), y = profile(1842.5, -4.62);
  damage.receive({ name, time: 1, how: 'bent', at: [x, y + 0.54, z], push: [100, 0, 1200] }, '#b92215');
  const sine = Math.sin(0.23);
  where.pass({ names: [name], places: new Float32Array([x, y, z, Math.sin(heading) * sine, 0, Math.cos(heading) * sine, Math.cos(0.23)]) });
  damage.follow(where, 2);
  const displaced = channels.map((channel, index) => channel.some((value, i) => value !== before[index][i]));
  expect(displaced).toEqual([true, true, true]);
  const neighbour = tile.parts.find(part => part.name === nameOf('rail', 1844, -4.62))!;
  expect(channels[0].slice(3 * neighbour.start, 3 * neighbour.end)).not.toEqual(before[0].slice(3 * neighbour.start, 3 * neighbour.end));
  damage.receive(null);
  expect(channels.every((channel, index) => channel.every((value, i) => value === before[index][i]))).toBe(true);
  damage.clear();
  geometry.dispose();
});
