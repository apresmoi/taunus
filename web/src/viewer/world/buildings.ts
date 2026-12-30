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
  if (tile.begin === 6200) bicycle(tile, 6256.74);
  if (tile.begin === 6300) bicycle(tile, 6320.4, -1);
  if (tile.begin === 8300) bicycle(tile, 8316.2);
  // The mapped houses come last so the front row can hide them as one batch.
  publicBuildings(tile);
}
export const buildings = `
void signPaint() {
  if (gl_FrontFacing) color = texture2D(atlas, coords).rgb * (.94 + .11 * mottling);
  else color = vec3(.49, .505, .501) + .066 * (mottling - .5) + .05 * grit.r;
}
// A course of common brick with half-brick bond. Fade the mortar before
// the joints become narrower than one sample on the screen.
void brickwork(vec2 wall, float sand) {
  vec2 bond = wall / vec2(.277, .076);
  vec2 blur = min(vec2(.48), .54 * fwidth(bond));
  bond.x += .5 * mod(floor(bond.y), 2.);
  vec2 edge = abs(fract(bond) - .5);
  vec2 seam = smoothstep(vec2(.48, .432) - blur, vec2(.484, .449) + blur, edge);
  float mortar = max(seam.x, seam.y) * (1. - smoothstep(.12, .64, blur.y));
  float fired = textureLod(grain, (floor(bond) + .5) / 256., 0.).r;
  color *= .78 + .37 * fired + .32 * (sand - .5);
  color = mix(color, vec3(.53, .484, .405) * (.8 + .32 * sand), mortar);
  bump *= 1. - .23 * mortar;
}

void house() {
  vec3 normal = normalize(cross(dFdx(place), dFdy(place)));
  vec2 wall = vec2(abs(normal.x) > abs(normal.z) ? place.z : place.x, place.y);
  float sand = texture2D(masonry, wall * 1.47).g;
  if (kind == SHEET) {
    float rib = wall.x * 11.4;
    float light = sin(6.283 * rib) * (1. - smoothstep(.15, .53, fwidth(rib)));
    float rust = smoothstep(.72, .96, noiseAt(wall * vec2(7., .93)) + .22 * (sand - .5));
    color *= 1. + .23 * light + .11 * (sand - .5);
    color = mix(color, vec3(.482, .244, .12), rust * .42);
    return;
  }
  float rain = noiseAt(wall * vec2(3.8, 1.2));
  float wet = .52 * rain + .28 * noiseAt(wall * .78) + .2 * mottling;
  float splash = 1. - smoothstep(.09, .6, coords.x - .42 * wet);
  color *= vec3(1.04, 1.035, 1.016) + .17 * (sand - .5) + .057 * (rain - .5);
  if (kind == BRICK) brickwork(wall, sand);
  if (kind == PLASTER) {
    float water = noiseAt(wall * vec2(17., .63));
    float drip = smoothstep(.61, .91, .46 * water + .43 * rain + .24 * sand);
    float chips = .43 * wet + .38 * noiseAt(wall * 8.) + .19 * sand + .071 * grit.r;
    float flaked = smoothstep(.757, .804, chips + .114 * splash);
    color *= 1. - .136 * drip - .102 * smoothstep(.59, .78, wet);
    color = mix(color, vec3(.601, .533, .419) * (.84 + .29 * sand), flaked * .83);
    // Whitewash over an older plinth, worn back by rain and street dust.
    float plinth = 1. - smoothstep(.49, .51, coords.x + .095 * (chips - .5));
    color *= 1. - .123 * plinth;
    color += .037 * grit.g;
  }
  color *= 1. - vec3(.181, .209, .244) * splash;
}
void building() {
  if (kind == SHRUB) {
    color *= .72 + .51 * noiseAt(ground * 11.) + .47 * (mottling - .5) + .34 * grit.r;
    return;
  }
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
      house();
      return;
    }
    if (station > 3400. && station < 3500. && left > 21.)
      color *= .89 + .11 * cos(place.y * 38.) * (1. - smoothstep(.04, .14, fwidth(place.y)));
  }
  color += .086 * (mottling - .5) + .08 * grit.r + .12 * (broad - .5);
}
`;
