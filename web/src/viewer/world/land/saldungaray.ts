import { crossings, portalFrame, tracks } from '../../../sim/land/streets';
import { Surface } from '../surfaces';
import { type Arm, exits } from '../../../sim/land/corners';
import { elevation, nearest, offset } from '../../../sim/land/alignment';
import { endWall, roof, rooftop } from '../../../sim/land/yards';
import { position, profile } from '../../../sim/road';
import { randomSource, within } from '../../../sim/scenery';
import { rearHouses } from '../../../sim/land/delegation';
import { delegation } from './delegation';
import type { Point, Tile } from '../tile';

// Estimated proportions of Salamone's portal, with the front on the diagonal of the mapped corner.
function portal(tile: Tile) {
  const { station, left } = portalFrame;
  tile.frame = portalFrame;
  const base = profile(station, left) - .18;
  const limestone = 0xd7cbb2, granite = 0x826e57, plaster = 0xb3a995;
  const block = (x: number, z: number, y: number, width: number, depth: number, height: number, color = limestone) =>
    tile.box(x, z, y + base, width, depth, height, color);
  for (const side of [-1, 1]) {
    block(side * 8.2, -2, -1.2, 13.7, 4, 6.2, plaster);
    block(side * 9.4, -1.4, 4.91, 4.8, 3.3, 2.17);
    block(side * 10, .2, 0, .87, .86, 7.54);
    block(side * 8.6, .31, 1.16, .82, .26, 3.61, 0x3e4243);
    for (let bar = -1; bar <= 1; bar++) block(side * 8.6 + bar * .21, .47, 1.16, .042, .07, 3.61);
    block(side * 8.21, .18, -.9, 13.7, .85, 2.19, granite);
    block(side * 3, 1.1, 0, 3.14, 1.9, 4.84, granite);
    block(side * 2.4, 2.11, 3, 2.25, .45, .58);
    block(side * 1.97, 1.82, -.1, .81, .94, 6.44, plaster);
    for (let i = 1; i <= 6; i++) block(side * .21 * i, .6, 0, .06, .11, 3.5, 0x2c302e);
  }
  const point = (i: number, r: number, z: number): Point =>
    [Math.cos(i * Math.PI / 36) * r, z, base + 8.45 + Math.sin(i * Math.PI / 36) * r];
  const moulding = [[0, 0], [5.19, 0], [5.28, .91], [5.46, 1], [5.61, .61], [6.6, .61],
    [6.7, .92], [7.1, .92], [7.25, .61], [7.49, 1.22], [7.82, 1.22], [7.9, -1.3]];
  for (let j = 1; j < moulding.length; j++) {
    const [a, z] = moulding[j - 1], [b, w] = moulding[j];
    for (let i = 0; i < 72; i++) {
      const light = .83 - .17 * Math.sign(w - z) * Math.sin(i * Math.PI / 36);
      tile.face([point(i, a, z), point(i, b, w), point(i + 1, b, w), point(i + 1, a, z)],
        j === 1 ? 0x394269 : limestone, light);
    }
  }
  for (let i = 0; i < 72; i += 6) tile.beam(point(i, 0, .23), point(i, 5.43, .23), .21, limestone);
  block(0, 1.43, 3.4, 2.21, 2.55, 10.22);
  block(0, 1.43, 9.35, 6.83, 2.58, 2.12);
  for (const [y, width, size, depth] of [[10.66, .92, .45, 3.04], [10.11, .76, .57, 3.18],
    [9.85, .52, .32, 3.11], [10.35, .2, .3, 3.37]]) block(0, depth, y, width, .65, size, 0xb49a72);
}

function station(tile: Tile) {
  const y = profile(6040, -26);
  tile.box(6040, -27, y - .85, 68, 16, 1.16, 0xa49077);
  tile.box(6040, -27, y + .3, 35, 9, 4.45, 0xbc8760);
  for (const side of [-1, 1]) {
    const edge = -27 + side * 7;
    tile.face([[6021, edge, y + 4.36], [6059, edge, y + 4.36], [6055, -27, y + 6.2], [6025, -27, y + 6.2]], 0x77685b);
    const x = 6040 + side * 19;
    tile.face([[x, -34, y + 4.36], [x, -20, y + 4.36], [x - side * 4, -27, y + 6.2],
      [x - side * 4, -27, y + 6.2]], 0x695446);
    tile.box(6040 + side * 11, -28, y + 4.9, .84, .84, 2.6, 0x9f6241);
  }
  for (let i = -4; i <= 4; i++) {
    const x = 6040 + i * 4;
    tile.box(x, -22.42, y + .32, 1.82, .27, 2.97, 0xefe0bc);
    tile.box(x, -22.24, y + .34, 1.52, .18, 2.73, 0x26392f);
    tile.box(x, -20.27, y + .32, .18, .18, 4.17, 0x474537);
    for (const side of [-1, 1]) tile.beam([x, -20.27, y + 3.26], [x + side, -20.27, y + 4.4], .116, 0x474537);
  }
  tile.card(6040, -20.12, y + 3.25, -8.6, 1.12, 0, 16);
}

// A short-haired dog lying in the shade beside the bench, head up.
function dog(tile: Tile, x: number, d: number, coat: number) {
  const base = profile(x, d) + .058;
  const bib = 0xe1cbaa, ears = 0x63391d;
  function shape(s: number, z: number, y: number, length: number, width: number, height: number, colour: number) {
    const point = (i: number, j: number): Point => {
      const a = i * Math.PI / 4, b = j * Math.PI / 6;
      return [x + s + length * Math.cos(a) * Math.cos(b), d + z + width * Math.sin(a) * Math.cos(b),
        base + y + height * Math.sin(b)];
    };
    for (let j = -3; j < 3; j++) for (let i = 0; i < 8; i++)
      tile.face([point(i, j), point(i + 1, j), point(i + 1, j + 1), point(i, j + 1)], colour, .79 + .073 * j + .11 * Math.sin(i));
  }
  shape(0, 0, .15, .42, .19, .176, coat);
  shape(.29, .02, .233, .142, .155, .223, bib);
  shape(.323, .052, .436, .122, .124, .151, coat);
  shape(.354, .181, .412, .073, .115, .061, bib);
  shape(.358, .279, .441, .043, .029, .03, 0x241f1b);
  for (const side of [-1, 1]) {
    shape(.324 + side * .116, .041, .435, .059, .083, .126, ears);
    shape(.346 + side * .061, .151, .482, .016, .014, .017, 0x30251e);
    shape(.455, side * .106, .05, .233, .046, .047, bib);
    shape(-.25, side * .124, .106, .155, .099, .106, coat);
  }
  shape(-.503, -.072, .045, .199, .039, .044, ears);
}

function square(tile: Tile) {
  dog(tile, 6382.9, -9.55, 0xb47941);
  for (let x = 6353; x < 6424; x += 2) {
    const point = (s: number, z: number): Point => [s, z, profile(s, z) + .05];
    for (const [a, b, colour] of [[-7, -11, 0xaaa18c], [-11, -29, 0x68713b], [-29, -33, 0xb29270], [-33, -51, 0x748141]])
      tile.face([point(x, a), point(x, b), point(x + 2, b), point(x + 2, a)], Math.abs(x - 6389) < 3 ? 0xbba07f : colour);
  }
  const y = profile(6389, -23);
  for (let i = 0; i < 4; i++) tile.box(6389, -23, y + i * .23, 5 - i, 5 - i, .25, 0xbcb19d);
  tile.rod([6389, -23, y + .92], [6389, -23, y + 14], .086, 0xe0d5be);
  for (let i = 0; i < 3; i++) {
    const point = (s: number, t: number): Point => [6389 + s, -23 + Math.sin(s * 4) * .19, y + 13.9 - t * .63 - s * .25];
    for (let j = 0; j < 6; j++) {
      const x = .54 * j;
      tile.face([point(x, i), point(x + .54, i), point(x + .54, i + 1), point(x, i + 1)], i === 1 ? 0xfff7ec : 0x73a9d6);
    }
  }
  for (const s of [6362, 6381, 6402, 6418]) {
    const base = profile(s, -9);
    for (const dx of [-.78, .78]) tile.box(s + dx, -9, base, .14, .51, .5, 0x484a43);
    for (let k = 0; k < 4; k++) {
      tile.box(s, -9.3, base + .66 + k * .094, 2.06, .09, .07, 0x845f35);
      tile.box(s, -9.2 + k * .12, base + .5, 2.06, .09, .07, 0x845f35);
    }
  }
}

function continuation(tile: Tile, s: number, sign: number, arm?: Arm) {
  // Continue across the coarser terrain to the next block. At the five
  // rounded junctions take each arm from its original survey point.
  const start = arm ? 13 : 27;
  const origin = arm ? { x: arm.x, z: arm.z, heading: Math.atan2(-sign * arm.dz, sign * arm.dx) } : position(s);
  tile.frame = { ...origin, station: s, left: arm ? 9 * sign : 0, paving: arm?.paving };
  const end = s === 7771 ? 83 : 150;
  for (let d = start; d < end; d += 6) {
    const point = (x: number, z: number): Point => {
      const sink = .32 * Math.max(0, Math.abs(x) - 5) + .08 * Math.max(0, z - end + 7);
      const west = origin.x + x * Math.sin(origin.heading) + sign * z * Math.cos(origin.heading);
      const north = origin.z + x * Math.cos(origin.heading) - sign * z * Math.sin(origin.heading);
      return [x, sign * z, elevation(west, north) + .104 - sink];
    };
    for (const [a, b] of [[-7, -5], [-5, -3], [-3, 0], [0, 3], [3, 5], [5, 7]])
      tile.face([point(a, d), point(b, d), point(b, d + 6), point(a, d + 6)], 0xffffff, 1, Surface.GROUND);
  }
  tile.frame = undefined;
}

export function landmarks(tile: Tile) {
  for (const { centre, side } of tracks) if (within(tile, centre)) continuation(tile, centre, side);
  if (tile.begin < 5600 || tile.begin > 9400) return;
  for (const [s, , left, right] of crossings) {
    if (!within(tile, s)) continue;
    for (const sign of [-1, 1]) {
      if (!(sign > 0 ? left : right)) continue;
      const scatter = randomSource(25271 * s + sign);
      const arms = exits.get(s);
      if (arms) {
        for (const arm of arms) {
          continuation(tile, s, sign, arm);
          for (let j = 0; j < (tile.phone ? 35 : 92); j++) {
            const d = 6 + 22 * scatter(), across = (j % 2 ? -1 : 1) * (3.67 + 1.05 * scatter());
            const west = arm.x + arm.dx * d - arm.dz * across, north = arm.z + arm.dz * d + arm.dx * across;
            const station = nearest(west, north), left = offset(west, north, station);
            tile.card(station, left, profile(station, left) - .05, .27 + .31 * scatter(), .18 + .25 * scatter(), scatter() * 3.14, 0);
          }
        }
        continue;
      }
      for (let j = 0; j < (tile.phone ? 38 : 95); j++) {
        const z = (5.1 + 24 * scatter()) * sign;
        const verge = 3.55 + scatter() ** 2 * 1.65 + Math.max(0, 8 - Math.abs(z)) * .54;
        const x = s + (j % 2 ? verge : -verge);
        tile.card(x, z, profile(x, z) - .044, .42 + scatter() * .76, .16 + scatter() * .39, scatter() * 3.14, 0);
      }
      continuation(tile, s, sign);
    }
  }
  if (within(tile, 6854)) dog(tile, 6854, -6.77, 0x635044);
  if (within(tile, 8409)) dog(tile, 8409, -6.65, 0xd5c39b);
  if (within(tile, 6040)) station(tile);
  if (within(tile, 6389)) square(tile);
  if (within(tile, 6448)) delegation(tile);
  if (within(tile, 7755)) portal(tile);
  for (const { x, z, station, left, heading, y, height, paint, style } of rearHouses(tile)) {
    tile.frame = { x, z, heading, station, left };
    tile.backHouse(x, z, y + height + (Math.abs(left) < 85 ? 4.31 : 1.38));
    const tone = [0xdac39e, 0xab704f, 0xebdcb9, 0xb2a089, 0x998769, 0xa7b5a7, 0xd0c2a7, 0xb6babb][paint];
    tile.box(0, 0, y - 1, 11, 10, height + 1, tone, tone === 0xab704f ? Surface.BRICK : Surface.PLASTER);
    if (style < .76) roof(tile, 0, 0, y + height, style > .47, 5.78);
    else tile.box(0, 0, y + height, 11.4, 10.25, .26, 0x856452);
    if (Math.abs(left) < 85) {
      rooftop(tile, -3.3, 1.31, y + height + (style < .76 ? 1 : .26), style < .42);
      for (const sign of [-1, 1]) endWall(tile, 5.5 * sign, sign, 0, y, height, style < .47 ? 0x23463b : 0x68402a);
    }
    // Flat reveals use a single quad each and keep the window frames
    // legible down a block, whichever side faces the cross street.
    for (const sign of [-1, 1]) {
      const panel = (a: number, base: number, width: number, high: number, out: number, paint: number) => {
        const vertex = (u: number, v: number): Point => [a + width * u, sign * (5 + out), y + base + v * high];
        tile.face([vertex(-.5, 0), vertex(.5, 0), vertex(.5, 1), vertex(-.5, 1)], paint, .81);
      };
      panel(0, -.26, 11, .73, .034, 0x867465);
      const timber = style < .33 ? 0x5c4830 : style < .61 ? 0x42665b : 0x783b2c;
      const door = style < .45 ? -1 : 0;
      for (let j = -1; j <= 1; j++) {
        const base = j === door ? -.09 : .94, width = j === door ? 1.16 : 1.57;
        panel(j * 3.41, base - .13, width + .31, 2.63 - base, .063, 0xdbcbae);
        panel(j * 3.41, base, width, 2.35 - base, .106, j === door ? timber : 0x334849);
        if (j === door || Math.abs(left) > 88) continue;
        panel(j * 3.41, base, .092, 2.35 - base, .14, 0xe9dcc5);
        if (style < .66) for (const edge of [-1, 1]) panel(j * 3.41 + edge * 1.16, base, .61, 1.45, .12, timber);
      }
      if (style > .54) panel(0, height - .25, 11, .21, .088, 0xead9b6);
    }
  }
  tile.frame = undefined;
}
