import { landmarks as scenery } from '../../sim/scenery';
import { mappedLand } from './land/railway';
import { landmarks as publicBuildings } from './land/saldungaray';
import { profile } from '../../sim/road';
import type { Point, Tile } from './tile';
import { village, bridge } from '../../sim/road';

export { village } from '../../sim/land/town';

// Estimated dimensions in metres for a roadster leaning against the shop.
function bicycle(tile: Tile, station: number, side = 1) {
  const point = (x: number, y: number, z = 0): Point => [station + x, side * (6.89 + y * 0.19 + z), profile(station, side * 6.89) + y];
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
  tile.shadow(station, side * 6.89, 0.1, 0.16, 1, 0.4);
}

export function landmarks(tile: Tile) {
  scenery(tile);
  mappedLand(tile);
  publicBuildings(tile);
  if (tile.begin === 6200) bicycle(tile, 6256.74);
  if (tile.begin === 6300) bicycle(tile, 6320.4, -1);
  if (tile.begin === 8300) bicycle(tile, 8316.2);
}
export const buildings = `
void signPaint() {
  if (gl_FrontFacing) color = texture2D(atlas, coords).rgb * (.94 + .11 * mottling);
  else color = vec3(.49, .505, .501) + .066 * (mottling - .5) + .05 * grit.r;
}
void building() {
  if (kind == TIN || kind == TILES) {
    float ridge = station * (kind == TIN ? 12. : 5.2);
    float ridgeLight = sin(ridge * 6.283) * (1. - smoothstep(.13, .56, fwidth(ridge)));
    float overlap = kind == TIN ? 0. : smoothstep(.77, .98, fract(place.y * 12.));
    color *= 1. + .19 * ridgeLight - .16 * overlap + .054 * (mottling - .5);
    return;
  }
  if (kind == RAIL) {
    if (coords.x < 0.) {
      float rub = noiseAt(vec2(station * 1.7, coords.y * 123.));
      float nick = noiseAt(vec2(station * 3.4, coords.y * 258.));
      float contact = smoothstep(.04,.48,-coords.x);
      color = mix(vec3(.65,.67,.66),paint,contact*smoothstep(.46,.74,rub));
      color += contact*(.28*smoothstep(.65,.77,nick)-.22*smoothstep(.71,.84,rub));
    }
    float scratch = noiseAt(vec2(station * .85, place.y * 163.));
    color -= vec3(.22, .26, .28) * smoothstep(.73, .86, scratch) * smoothstep(.57, .82, mottling);
    color += .055 * (noiseAt(place.xy * 91.) - .5);
  }
  if (kind != RAIL) {
    color *= .84 + .16 * smoothstep(-.2, .85, coords.x);
    if (station > ${bridge[0]}. && station < ${bridge[1]}.) {
      float stain = noiseAt(vec2(station * 5., place.y * .78)) + .29 * mottling;
      color *= .77 + .23 * smoothstep(.08, .83, coords.x - .28 * stain);
      color -= vec3(.11, .107, .085) * smoothstep(.72, 1., stain);
    }
    if (station >= ${village[0] - 70}. && station <= ${village[1] + 150}.) {
      vec3 normal = normalize(cross(dFdx(place), dFdy(place)));
      vec2 wall = vec2(abs(normal.x) > abs(normal.z) ? place.z : place.x, place.y);
      float sand = texture2D(masonry, wall * 1.47).g;
      float rain = noiseAt(wall * vec2(3.8, 1.2));
      float splash = 1. - smoothstep(.08, .64, coords.x - .17 * rain);
      color *= vec3(1.04, 1.035, 1.016) + .15 * (sand - .5) + .046 * (rain - .5);
      color *= 1. - vec3(.17, .205, .25) * splash;
      return;
    }
    if (station > 3400. && station < 3500. && left > 21.)
      color *= .89 + .11 * cos(place.y * 38.) * (1. - smoothstep(.04, .14, fwidth(place.y)));
  }
  color += .086 * (mottling - .5) + .08 * grit.r + .12 * (broad - .5);
}
`;
