import map from '../../../sim/land/groves.json' with { type: 'json' };
import { corners, elevation, streets } from '../../../sim/land/alignment';
import { endWall, roof, rooftop } from '../../../sim/land/yards';
import { profile } from '../../../sim/road';
import { randomSource, within } from '../../../sim/scenery';
import type { Point, Tile } from '../tile';

// Estimated proportions of Salamone's portal, with the front on the diagonal of the mapped corner.
function portal(tile: Tile) {
  const station = 7755, left = -16.4;
  tile.frame = { station, left, x: -1962.6, z: -2780.5, heading: -.77 };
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
function dog(tile: Tile) {
  const x = 6382.9, d = -9.55, base = profile(x, d) + .058;
  const coat = 0xb47941, bib = 0xe1cbaa, ears = 0x63391d;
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
  dog(tile);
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

export function landmarks(tile: Tile) {
  if (tile.begin < 5600 || tile.begin > 9400) return;
  for (const station of [...streets, ...corners]) {
    if (!within(tile, station)) continue;
    for (const sign of [-1, 1]) {
      for (let i = 4; i < 31; i++) {
        const corner = (x: number, d: number): Point => [station + x, sign * d, profile(station + x, sign * d) + .038];
        tile.face([corner(-4, i), corner(-4, i + 1), corner(4, i + 1), corner(4, i)], 0xad9574);
      }
    }
  }
  if (within(tile, 6040)) station(tile);
  if (within(tile, 6389)) square(tile);
  if (within(tile, 7755)) portal(tile);
  const random = randomSource(172 + tile.begin);
  for (const [x, z, station, left, heading] of map.lots) {
    if (!within(tile, station)) continue;
    tile.frame = { x, z, heading, station, left };
    const y = elevation(x, z), height = 2.8 + random() * 1.83;
    tile.box(0, 0, y - 1, 11, 10, height + 1, [0xdac39e, 0xab704f, 0xebdcb9, 0xb2a089][Math.floor(random() * 4)]);
    const style = random();
    if (style < .76) roof(tile, 0, 0, y + height, style > .47, 5.78);
    else tile.box(0, 0, y + height, 11.4, 10.25, .26, 0x856452);
    if (Math.abs(left) < 85) {
      rooftop(tile, -3.3, 1.31, y + height + (style < .76 ? 1 : .26), style < .42);
      for (const sign of [-1, 1]) endWall(tile, 5.5 * sign, sign, 0, y, height, style < .47 ? 0x23463b : 0x68402a);
    }
    for (const sign of [-1, 1]) for (let j = -1; j <= 1; j++)
      tile.box(j * 3, sign * 5, y + .97, 1.6, .3, 1.47, 0x474038);
  }
  tile.frame = undefined;
}
