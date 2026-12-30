// The two wings of Salamone's municipal office follow OpenStreetMap way
// 713189203. Allow for the width of the pavement along La Plata. Heights,
// entrance and stairs are estimated from the national heritage photograph.
import { elevation, nearest, offset, position } from './alignment';
import groves from './groves.json' with { type: 'json' };
import { randomSource, type Tile, within } from '../scenery';
import { profile } from '../road';

function block(u: number, v: number, turn: number, span: number, width: number, height: number) {
  const x = -988.5 - .995 * u - .1 * v, z = -3120.5 - .1 * u + .995 * v;
  const station = nearest(x, z), left = offset(x, z, station);
  return { x, z, heading: -1.671 + turn, station, left, span, width, height };
}
export const wings = [block(19.7, 9.63, Math.PI, 13.2, 7.61, 5.19),
  block(12.69, 20.86, Math.PI / 2, 15.32, 10.1, 5.11)];
export const tower = block(11.44, 10.86, Math.PI * .75, 5.29, 6.8, 14.18);
export const steps = block(8.31, 7.73, Math.PI * .75, 6.8, 2.14, .51);

// Estimated properties across La Plata. This corner is beyond the plaza
// and too far around the bend to belong to either row along the drive.
export const boundaries = [
  block(14, -8.1, 0, 10.5, .24, .92),
  block(25.9, -8.1, 0, 7.3, .24, 1.62),
  block(37.1, -8.1, 0, 10.2, .24, 1.14),
  block(8.74, -16.3, Math.PI / 2, 16.41, .24, .94),
  block(8.74, -32.9, Math.PI / 2, 11.7, .24, 1.37),
  block(25.9, -24.7, Math.PI / 2, 33.2, .24, 1.98),
];
const homes = [block(16.5, -16.54, 0, 11, 10, 4), block(16.1, -33.42, Math.PI / 2, 11, 10, 4),
  block(35.3, -16.71, 0, 11, 10, 4), block(51.4, -15.12, 0, 11, 10, 4)];
const lots = [...groves.lots, ...homes.map(({ x, z, station, left, heading }) => [x, z, station, left, heading])];
const solid = [...wings, tower, steps, ...boundaries, ...homes];

// The side streets reach past the first row. Both the drawing and a
// collision there need the floor and eaves on the survey's straight axes.
export function* rearHouses(tile: Tile) {
  const random = randomSource(172 + tile.begin);
  for (const [x, z, station, left, heading] of lots) {
    if (!within(tile, station)) continue;
    const y = elevation(x, z), height = 2.8 + random() * 1.83;
    yield { x, z, station, left, heading, y, height, paint: Math.floor(random() * 8), style: random() };
  }
}

export function insideCorner(station: number, left: number) {
  if (station < 6430 || station > 6475 || left > -5 || left < -64) return false;
  const point = position(station, left);
  for (const house of solid) {
    const x = point.x - house.x, z = point.z - house.z;
    const sin = Math.sin(house.heading), cos = Math.cos(house.heading);
    if (Math.abs(x * sin + z * cos) < house.span / 2 + .86 &&
      Math.abs(x * cos - z * sin) < house.width / 2 + .86) return true;
  }
  return false;
}

export function foundations(tile: Tile) {
  const base = profile(tower.station, tower.left) + .11;
  for (const { station, left, span, width, height, heading } of [...wings, tower, steps, ...boundaries]) {
    const floor = width < 1 ? profile(station, left) : base;
    tile.thing?.('wall', station, left, floor - .65, span, width, height + .65, heading - position(station).heading);
  }
}
