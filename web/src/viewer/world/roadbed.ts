// Only unpaved sections need enough triangles to follow wheel paths and washboard.
// Keep the original columns too, so the ditch and shoulder join across tile boundaries.
import { dirt, hollow, path, sandy, unpaved, windrow } from '../../sim/dirt';
import { landAt } from '../../sim/land';
import { length, relief } from '../../sim/road';
import { randomSource } from '../../sim/scenery';
import type { Point, Tile } from './tile';

export function grade(tile: Tile) {
  let width = 0;
  for (let metre = tile.begin; metre < Math.min(length, tile.begin + 100); metre++) {
    const { half, paving } = landAt(metre);
    if (unpaved(paving)) width = Math.max(width, half + 0.7);
  }
  // A survey can change the road width from one row to the next. The number of
  // vertices in each row must stay constant across a whole strip.
  const extra = [];
  const step = tile.phone ? 0.29 : 0.176;
  for (let x = step; x < width; x += step) extra.push(-x, x);
  return { extra, interval: width ? (tile.phone ? 4 : 3) : 0 };
}

// The ground has no vertex paint. Use those channels for the signed distance to the old ruts,
// the grader bank and the hollow. The texture coordinates hold the slope in world space.
export function section(station: number, left: number, heading: number, colors: number[], coordinates: number[]) {
  const { paving, half, loose } = landAt(station);
  if (!unpaved(paving) || Math.abs(left) > half + 0.9) {
    colors.push(1, 1, 0);
    coordinates.push(0, 0);
    return;
  }
  // Negative values mark drifts of sand between the washouts.
  const pit = hollow(station, left, half);
  colors.push(path(station, left, half), windrow(station, left, half), pit || (sandy(station, left, half, loose) ? -1 : 0));
  const across = (dirt(station, left + 0.065) - dirt(station, left - 0.065)) / 0.13;
  const ahead = (dirt((station + 0.075) % length, left) - dirt((station + length - 0.075) % length, left)) / 0.15;
  const sin = Math.sin(heading), cos = Math.cos(heading);
  coordinates.push(cos * across + sin * ahead, cos * ahead - sin * across);
}

// Larger stones and clods break the silhouette of the berm and cast shadows in the local sun map.
// Their estimated radii range from 15 to 90 mm. The smaller gravel is drawn in the material.
export function clods(tile: Tile) {
  const random = randomSource(371 + tile.begin);
  for (let i = 0; i < (tile.phone ? 370 : 1480); i++) {
    const station = tile.begin + random() * Math.min(100, length - tile.begin);
    const { paving, half, loose, damp } = landAt(station);
    if (!unpaved(paving) || random() > 0.32 + loose) continue;
    const bank = random() < 0.46;
    const left = bank ? (i % 2 ? 1 : -1) * (half - random() * 0.63) : (2 * random() - 1) * half;
    if (Math.abs(path(station, left, half)) < 0.26 || hollow(station, left, half) > 0.18) continue;
    const radius = 0.015 + (bank ? 0.075 : 0.038) * random() ** 2;
    const base = relief(station, left);
    const height = radius * (0.17 + 0.42 * random());
    const shade = (0.78 + 0.29 * random()) * (1 - 0.38 * damp);
    const rock = bank && random() < 0.41 ? 0x927853 : random() < 0.56 ? 0xc0afa0 : 0xede1c5;
    const turn = random() * 6.28;
    const crown: Point[] = [], foot: Point[] = [];
    for (let j = 0; j < 4; j++) {
      const direction = turn + j * Math.PI / 2;
      const along = radius * Math.sin(direction), across = radius * Math.cos(direction);
      foot.push([station + along, left + across * 0.81, base - 0.013]);
      crown.push([station + along * 0.57 + radius * 0.17, left + across * 0.43, base + height * (0.51 + random() * 0.58)]);
    }
    tile.face(crown, rock, shade);
    for (let j = 0; j < 4; j++) {
      const next = (j + 1) % 4;
      tile.face([foot[j], foot[next], crown[next], crown[j]], rock, shade * (0.53 + random() * 0.47));
    }
  }
}
