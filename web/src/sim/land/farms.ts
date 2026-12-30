import { profile } from '../road';
import { type Point, type Tile, randomSource, within } from '../scenery';

// Estimated dimensions of a stock windpump, its sheet-metal tank and the concrete trough.
function mill(tile: Tile, s: number, d: number) {
  const y = profile(s, d);
  const steel = 0x938e80, iron = 0x514741;
  const axle = (angle: number, r: number, depth: number): Point =>
    [s + depth, d + Math.sin(angle) * r, y + 11.74 + Math.cos(angle) * r];
  for (let j = 0; j < 18; j++) {
    const a = j * Math.PI / 9;
    tile.face([axle(a, .67, -.67), axle(a + .13, .67, -.49), axle(a + .31, 2.43, -.49),
      axle(a + .07, 2.39, -.74)], j % 4 === 1 ? 0xad8667 : 0xb1b0a3, .79 + .21 * Math.sin(a));
    tile.beam(axle(a, 2.06, -.61), axle(a + Math.PI / 9, 2.06, -.61), .056, iron);
    if (j % 3 === 0) tile.beam(axle(a, 0, -.63), axle(a, 2.37, -.63), .062, steel);
  }
  tile.box(s, d, y + 11.49, 1.42, .5, .5, iron);
  tile.face([[s, d, y + 11.62], [s + 3.8, d + .65, y + 10.94], [s + 3.58, d + .6, y + 12.92],
    [s, d, y + 11.99]], 0xa66a4a);
  tile.thing?.('wall', s, d, y, 2.4, 2.4, 12);
  const leg = (index: number, i: number): Point => {
    const width = 1.23 - .14 * i;
    return [s + (index < 2 ? width : -width), d + (index === 0 || index === 3 ? width : -width), y + i * 1.63];
  };
  for (let j = 0; j < 4; j++) {
    const next = (j + 1) % 4;
    tile.beam(leg(j, 0), leg(j, 7), .131, steel);
    for (let i = 0; i < 7; i++) {
      tile.beam(leg(j, i), leg(next, i + 1), .056, iron);
      tile.beam(leg(j, i + 1), leg(next, i), .042, steel);
      tile.beam(leg(j, i + 1), leg(next, i + 1), .069, steel);
    }
  }
  tile.rod([s, d, y], [s, d, y + 11.59], .092, steel);
  tile.box(s, d, y + 9.74, 2.08, 1.96, .11, 0x755d42);
  const x = s + 6, water = profile(x, d) + 1.3;
  const rim = (i: number, h: number, radius = 3.94): Point =>
    [x + radius * Math.cos(i * Math.PI / 16), d + radius * Math.sin(i * Math.PI / 16), water + h];
  for (let j = 0; j < 32; j++) {
    tile.face([rim(j, -2.18), rim(j + 1, -2.18), rim(j + 1, .1), rim(j, .1)], steel, .8 + .2 * Math.sin(j * .196));
    tile.face([rim(j, 0), rim(j + 1, 0), rim(j, 0, 0), rim(j, 0, 0)], 0x566c6a);
    for (const h of [-.9, -.39, .11]) tile.beam(rim(j, h), rim(j + 1, h), .056, iron);
  }
  tile.thing?.('wall', x, d, water - 1.8, 7.8, 7.8, 1.94);
  tile.box(x - 1, d + 6.6, y - .42, 5.23, .88, 1.02, 0xb1a996);
  tile.box(x - 1, d + 6.6, y + .59, 5.04, .69, .031, 0x405756);
}

// A circular end and a strip of curved sheet, also used for tied straw rolls and rubber tyres.
export function roll(tile: Tile, x: number, d: number, y: number, radius: number, width: number, color: number, hollow = false) {
  const point = (i: number, w: number, r = radius): Point =>
    [x + r * Math.cos(i * Math.PI / 8), d + w * width, y + r * Math.sin(i * Math.PI / 8)];
  for (let j = 0; j < 16; j++) {
    tile.face([point(j, -.5), point(j, .5), point(j + 1, .5), point(j + 1, -.5)], color, .77 + .31 * Math.sin(j * .39));
    for (const t of [-.5, .5]) {
      const r = hollow ? radius * .61 : 0;
      tile.face([point(j, t), point(j + 1, t), point(j + 1, t, r), point(j, t, r)], color, t > 0 ? .88 : .67);
    }
  }
}

function tractor(tile: Tile, s: number, left: number) {
  const y = profile(s, left), red = 0xa8351d;
  tile.part?.('car', s, left);
  tile.thing?.('car', s, left, y, 4.3, 2.4, 2.55);
  tile.box(s, left, y + .67, 3.82, 1.21, .69, red);
  tile.box(s - 1.03, left, y + 1.34, 1.9, 1.26, .41, red);
  tile.box(s - 1.99, left, y + .84, .1, 1.06, .83, 0x292722);
  for (const side of [-1, 1]) {
    for (const [x, radius] of [[s + 1.29, .94], [s - 1.49, .54]]) {
      roll(tile, x, left + side * .95, y + radius, radius, .49, 0x292625);
      roll(tile, x, left + side * 1.207, y + radius, radius * .55, .1, 0xb89663);
    }
    tile.rod([s + 1.53, left + side * .64, y + .91], [s + 1.53, left + side * .64, y + 2.98], .056, 0x382f24);
  }
  tile.rod([s - .64, left + .53, y + 1.72], [s - .64, left + .53, y + 2.84], .063, 0x352e23);
  tile.box(s + .98, left, y + 2.92, 1.95, 1.95, .13, 0xdacda9);
  tile.box(s + 1, left, y + 1.39, .42, .76, .61, 0x382821);
  tile.part?.();
}

export function farms(tile: Tile) {
  const random = randomSource(tile.begin + 30381);
  if (within(tile, 1152)) mill(tile, 1152, -25);
  if (within(tile, 10052)) mill(tile, 10052, 29);
  for (const [station, left] of [[2685, 34], [3462, 43], [10499, -21], [10548, -36]]) {
    if (!within(tile, station)) continue;
    for (let i = 0; i < 12; i++) {
      const s = station + random() * 39, d = left + Math.sign(left) * random() * 33, y = profile(s, d);
      roll(tile, s, d, y + .69, .76, 1.23, i % 3 ? 0xc0934d : 0xe0b965);
      tile.thing?.('wall', s, d, y, 1.47, 1.23, 1.45);
    }
  }
  for (const [s, d] of [[1176, -41], [2888, 34], [10384, -16], [12114, 21]])
    if (within(tile, s)) tractor(tile, s, d);
  for (const [s, d] of [[1210, -71], [3442, 66], [4800, 73], [9638, -61], [13202, 59]]) {
    if (!within(tile, s)) continue;
    const y = profile(s, d);
    tile.box(s, d, y - 2, 29, 16, 7.6, 0xc39c7c);
    for (const side of [-1, 1]) {
      const end = d + side * 8.7;
      tile.face([[s - 15, end, y + 5.6], [s + 15, end, y + 5.6], [s + 15, d, y + 8],
        [s - 15, d, y + 8]], s < 5000 ? 0x796e5f : 0x8a3d2b);
      tile.box(s + 6, end - side * .64, y, 8, .08, 5.3, 0x363031);
      for (let i = -3; i < 1; i++) tile.box(s + 4 * i, end - side * .61, y + 2.9, 2.2, .14, 1.27, 0x374a49);
    }
    if (s !== 3442) continue;
    for (let j = 0; j < 3; j++) {
      const point = (i: number, r: number, h: number): Point =>
        [3412 + j * 9 + r * Math.sin(i * .25 * Math.PI / 3), 39 + r * Math.cos(i * .25 * Math.PI / 3), y + h];
      for (let i = 0; i < 24; i++) {
        const light = .76 + .26 * Math.cos(i * .26);
        tile.face([point(i, 4, -3), point(i + 1, 4, -3), point(i + 1, 4, 11), point(i, 4, 11)], 0xb1aba2, light);
        tile.face([point(i, 4.25, 11), point(i + 1, 4.25, 11), point(i + 1, .6, 13), point(i, .6, 13)], 0xb9b4a7, light);
      }
      tile.thing?.('wall', 3412 + j * 9, 39, y - 3, 8, 8, 16);
    }
  }
  for (const [s, d] of [[3126, 36], [3167, 42], [11724, -26]]) {
    if (!within(tile, s)) continue;
    const point = (x: number, i: number): Point => {
      const r = Math.min(1, x / 2, (54 - x) / 2);
      return [s + x, d + Math.cos(i * Math.PI / 10) * 1.8, profile(s + x, d) - .18 + r * 1.9 * Math.sin(i * Math.PI / 10)];
    };
    for (let i = 0; i < 10; i++) for (let j = 0; j < 54; j += 2)
      tile.face([point(j, i), point(j + 2, i), point(j + 2, i + 1), point(j, i + 1)], 0xddd9cc, .88 + .16 * Math.sin(i * .36));
    tile.thing?.('wall', s + 27, d, profile(s + 27, d), 54, 3.57, 1.61);
  }
  if (within(tile, 3730)) {
    for (let j = 0; j < 6; j++) {
      const x = 3730 + 28 * j;
      const point = (i: number, h: number): Point => [x + i, -55, profile(x + i, -55) + h];
      tile.beam(point(0, 4.1), point(28, 4.1), .27, 0xb5b2a7);
      for (let k = 0; k <= 28; k += 2) tile.beam(point(k, 4.1), point(k, 2.06), .049, 0x564e41);
      for (const dir of [-1, 1]) {
        tile.beam(point(0, 4.1), point(dir * 2, .53), .21, 0xafaa9b);
        roll(tile, x + dir * 2, -55, profile(x + dir * 2, -55) + .58, .62, .52, 0x3f3730);
      }
    }
  }
}
