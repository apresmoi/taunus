import { landmarks as scenery, randomSource } from '../../sim/scenery';
import { profile } from '../../sim/road';
import type { Point, Tile } from './tile';
import { Surface } from './surfaces';

export { village } from '../../sim/scenery';

// Estimated dimensions in metres for a roadster leaning against the shop.
function bicycle(tile: Tile, station: number) {
  const point = (x: number, y: number, z = 0): Point => [station + x, 6.89 + y * 0.19 + z, 0.106 + y];
  const enamel = 0x55332b;
  const steel = 0x989791;
  const tyre = 0x292727;
  const rear = point(-0.54, 0.35);
  const front = point(0.54, 0.35);
  for (const x of [-0.54, 0.54]) {
    for (let i = 0; i < 28; i++) {
      const rim = (step: number, radius: number) => {
        const angle = (i + step) * Math.PI / 14;
        return point(x + radius * Math.cos(angle), 0.35 + radius * Math.sin(angle));
      };
      tile.beam(rim(0, 0.34), rim(1, 0.34), 0.039, tyre);
      tile.beam(rim(0, 0.313), rim(1, 0.313), 0.018, steel);
      if (!tile.phone && i % 2 === 0) tile.beam(point(x, 0.35), rim(0, 0.31), 0.005, steel);
    }
  }
  const crank = point(-0.1, 0.29);
  const saddle = point(-0.24, 0.88);
  const stem = point(0.35, 0.88);
  for (const [from, to] of [[rear, crank], [rear, saddle], [saddle, crank], [saddle, stem], [crank, stem], [stem, front]])
    tile.beam(from, to, 0.032, enamel);
  tile.beam(saddle, point(-0.27, 0.98), 0.026, steel);
  tile.beam(point(-0.39, 0.98), point(-0.15, 0.98), 0.071, tyre);
  tile.beam(stem, point(0.36, 1.07), 0.026, steel);
  tile.beam(point(0.36, 1.07, -0.23), point(0.36, 1.07, 0.23), 0.031, steel);
  tile.shadow(station, 6.89, 0.1, 0.16, 1, 0.4);
}

export function landmarks(tile: Tile) {
  scenery(tile);
  if (tile.begin === 4100) bicycle(tile, 4156.74);
  if (tile.begin < 2000 || tile.begin >= 3000) return;
  // Follow the two faces of the simulated bank without consuming its random stream.
  const random = randomSource(tile.begin + 915);
  for (let i = 0; i < (tile.phone ? 72 : 284); i++) {
    const station = tile.begin + random() * 100;
    if (station < 2030 || station > 2999) continue;
    const left = 9.5 + random() * 9;
    const share = left < 16 ? (left - 9) / 7 : (25 - left) / 9;
    const rise = 6.1 + 2.5 * Math.sin(station * 0.027) + 0.64 * Math.sin(station * 0.071);
    const end = Math.min(1, (station - 2030) / 14, (3000 - station) / 14);
    const base = profile(station, left) + rise * share * end - 0.29;
    const scrub = random() < 0.26;
    const size = scrub ? 0.86 + random() ** 2 * 1.28 : 0.49 + random() * 0.58;
    for (const angle of [0.38, -0.76]) {
      const x = size * Math.cos(angle) * (scrub ? 0.82 : 1.19);
      const z = size * Math.sin(angle) * 0.52;
      tile.face([
        [station - x, left - z, base], [station + x, left + z, base],
        [station + x, left + z, base + size], [station - x, left - z, base + size],
      ], scrub ? 0x96aa80 : 0xe2d59c, 0.91, Surface.TUFT, scrub ? 11 : i % 8);
    }
  }
}
export const buildings = `
void signPaint() { color = texture2D(atlas, coords).rgb * (.94 + .11 * mottling); }
void building() {
  if (kind == RAIL) {
    float scratch = noiseAt(vec2(station * .85, place.y * 163.));
    color -= vec3(.22, .26, .28) * smoothstep(.73, .86, scratch) * smoothstep(.57, .82, mottling);
    color += .055 * (noiseAt(place.xy * 91.) - .5);
  }
  if (kind != RAIL) {
    color *= .76 + .24 * smoothstep(-.2, 1., place.y);
    if (station > 3549. && station < 3601.) {
      float stain = noiseAt(vec2(station * 5., place.y * .78)) + .29 * mottling;
      color *= .77 + .23 * smoothstep(.08, .83, place.y - .28 * stain);
      color -= vec3(.11, .107, .085) * smoothstep(.72, 1., stain);
    }
    if (station >= 4000. && station <= 4300.) {
      vec2 wall = vec2(station + left, place.y);
      vec3 finish = texture2D(masonry, wall * .34).rgb;
      color *= .58 + .84 * finish.g;
      if (side > 7.25 && paint.r < .39) color *= .59 + .88 * finish.r;
      float stain = noiseAt(vec2(station * 4., place.y * 1.2));
      color *= .63 + .37 * smoothstep(.1, 1.04, place.y - .47 * stain);
      color -= .14 * smoothstep(.66, .82, mottling * .4 + stain * .6);
    }
    if (station > 750. && station < 795. && left > 21.)
      color *= .89 + .11 * cos(place.y * 38.) * (1. - smoothstep(.04, .14, fwidth(place.y)));
  }
  color += .086 * (mottling - .5) + .08 * grit.r + .12 * (broad - .5);
}
`;
