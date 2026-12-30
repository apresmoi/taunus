// Cross streets and paving from the same OpenStreetMap ways as the alignment.
// Some of the northern continuations have no paving even at a paved junction.
// The two nodes at 7596 and 7605 are a curve on Rincón, not side streets.
import { angle, corners, ease, village, wrap } from './alignment';
import type { Paving } from '../land';

// The landmark stands diagonally across the corner, on a straight foundation.
export const portalFrame = { station: 7755, left: -16.4, x: -1962.6, z: -2780.5, heading: -.77 };

export const crossings = [
  [6003, 'Mitre', 'asphalt', null],
  [6112, 'J. B. Gil', null, 'asphalt'],
  [6224, 'Donado', 'earth', 'earth'],
  [6343, 'Julio A. Roca', 'asphalt', 'asphalt'],
  [6448, 'La Plata', null, 'asphalt'],
  [6557, 'Mitre', 'asphalt', 'asphalt'],
  [6662, 'Pavón', 'asphalt', null],
  [6772, 'Victoria', 'asphalt', 'asphalt'],
  [6887, 'San Nicolás', 'earth', 'earth'],
  [7004, 'Chile', 'earth', 'earth'],
  [7121, 'Sarmiento', 'earth', 'earth'],
  [7233, 'Montevideo', 'earth', 'earth'],
  [7349, 'B. de Irigoyen', 'earth', 'earth'],
  [7466, 'Brasil', 'earth', null],
  [7665, 'Bella Vista', 'earth', null],
  [7771, 'Av. Corrales', null, 'asphalt'],
  [7879, 'Brasil', 'earth', null],
  [7994, 'B. de Irigoyen', 'earth', null],
  [7997, 'B. de Irigoyen', null, 'earth'],
  [8109, 'Montevideo', 'earth', 'earth'],
  [8222, 'Sarmiento', 'earth', 'earth'],
  [8339, 'Chile', 'earth', null],
  [8455, 'San Nicolás', 'earth', null],
  [8569, 'Victoria', 'asphalt', 'earth'],
  [8685, 'Pavón', 'asphalt', 'earth'],
  [8796, 'Julio A. Roca', 'asphalt', 'earth'],
  [8915, 'Donado', 'earth', 'earth'],
  [9039, 'J. B. Gil', 'asphalt', null],
  [9161, 'Sauce', null, 'earth'],
  [9269, '12 de Enero', null, 'earth'],
] as const;

export const gates = [[680, 1, 18], [1140, -1, 19], [2210, 1, 20], [3440, 1, 21], [4090, -1, 18],
  [4810, 1, 19], [9590, -1, 20], [10020, 1, 21], [11770, -1, 19], [13190, 1, 20], [14510, 1, 18]];

export function postAt(station: number, side: number) {
  return station + Math.sin(wrap(station) * .27 + side) * .97 + 1;
}

// The paired ruts are centred between the actual gateposts, not the
// nominal ten metre stations from which the fence was laid out.
export const tracks = gates.filter(([s]) => s > village[1]).map(([s, side]) =>
  ({ centre: (postAt(s, side) + postAt(s + 10, side)) / 2, side }));

type Entrance = { centre: number; paving: Paving; drive: boolean; field: boolean };
const approaches: Map<number, Entrance>[] = [new Map(), new Map()];
function entrance(centre: number, side: number, paving: Paving, drive: boolean, field = false) {
  const map = approaches[side > 0 ? 1 : 0];
  for (let i = Math.floor(centre) - 13; i <= centre + 13; i++) {
    const other = map.get(i);
    if (!other || Math.abs(i - centre) < Math.abs(i - other.centre)) map.set(i, { centre, paving, drive, field });
  }
}
for (const [station, , left, right] of crossings) {
  if (left) entrance(station, 1, left, false);
  if (right) entrance(station, -1, right, false);
}

for (const { centre, side } of tracks) entrance(centre, side, 'earth', true, true);

export function approach(station: number, left: number) {
  return approaches[left > 0 ? 1 : 0].get(Math.round(station));
}

// Estimated half widths. The return of a kerb opens out towards the gutter.
export function opening(entry: Entrance, side: number) {
  return (entry.drive ? 1.35 : 3.44) + (entry.drive ? .7 : 2.1) * ease((8 - side) / 4);
}

export function kerb(station: number, left: number) {
  const entry = approach(station, left);
  return entry ? ease((Math.abs(station - entry.centre) - opening(entry, Math.abs(left))) / 1.15) : 1;
}

// One seed per property keeps the yard, its entrance and its trees together even
// when a phone omits detail, or when the neighbour gets a different shopfront.
export function property(station: number, side: number) {
  const key = Math.imul(Math.round(station * 4) + side * 17777, 2654435761);
  const seed = Math.imul(key ^ (key >>> 16), 2246822519) >>> 0;
  const empty = station > 6660 && seed % 101 < (station < 7770 ? 44 : 29);
  const drive = empty || (station > 6660 && ((seed >> 9) & 7) === 0);
  return { seed, empty, drive };
}
export function buildable(station: number, side: number) {
  if (station < village[0] + 30 || station > village[1] - 18) return false;
  if (side < 0 && (Math.abs(station - 7755) < 36 || (station > 6340 && station < 6450) || station < 6100)) return false;
  const x = Math.floor(station);
  if (corners.some(s => Math.abs(s - station) < 28) || Math.abs(angle[x - 7] - angle[x + 7]) > .216) return false;
  return !crossings.some(([x, , left, right]) => (side > 0 ? left : right) && Math.abs(x - station) < 11.7);
}

for (let station = 5906.25; station < village[1]; station += 12.5) {
  for (const side of [-1, 1]) {
    if (buildable(station, side) && property(station, side).drive) entrance(station, side, 'earth', true);
  }
}
