import { profile } from '../road';
import { type Tile, type Point, within, scenerySurface } from '../scenery';
import { cornerPlot } from './blocks';
import { corners } from './alignment';
import { crossings } from './streets';

// Estimated sizes for the municipal fittings. Keep the suspension wire
// above the traffic, with the lamp hanging from the lowest point.
function lamp(tile: Tile, x: number) {
  const base = profile(x, 0);
  const point = (z: number): Point => [x, z, base + 6.45 + .032 * z * z];
  for (const side of [-1, 1]) {
    const z = side * 6;
    tile.part?.('pole', x, z);
    tile.box(x, z, base - .21, .143, .143, 7.97, 0x57584f);
    tile.box(x, z, base + 7.43, .19, .19, .22, 0x393e38);
    tile.part?.();
  }
  for (let d = -6; d < 6; d++) tile.beam(point(d), point(d + 1), .028, 0x24231e);
  tile.rod(point(0), [x, 0, base + 6.18], .059, 0x4c514b);
  tile.rod([x, 0, base + 5.94], [x, 0, base + 6.1], .116, 0xffe5ae);
  for (let i = 0; i < 12; i++) {
    const hood = (j: number, radius: number, h: number): Point =>
      [x + radius * Math.sin(j * Math.PI / 6), radius * Math.cos(j * Math.PI / 6), base + h];
    tile.face([hood(i, .09, 6.26), hood(i + 1, .09, 6.26), hood(i + 1, .33, 6.07), hood(i, .33, 6.07)],
      0x58695b, .9 + .16 * Math.cos(i * Math.PI / 6));
    tile.face([hood(i, .33, 6.07), hood(i + 1, .33, 6.07), hood(i + 1, .08, 6.1), hood(i, .08, 6.1)], 0xdbd7c8);
  }
}

function bench(tile: Tile, x: number, z: number) {
  const y = profile(x, z), side = Math.sign(z);
  for (const a of [-.78, .78]) {
    tile.box(x + a, z, y - .09, .115, .54, .53, 0x41453b);
    tile.beam([x + a, z, y + .22], [x + a, z + side * .35, y + .97], .072, 0x424539);
  }
  for (let k = 0; k < 4; k++) {
    tile.box(x, z + side * (.22 + k * .023), y + .57 + k * .096, 2.04, .071, .079, 0x785038);
    tile.box(x, z - .2 + k * .125, y + .44, 2.04, .113, .05, 0x986844);
  }
}

function shelter(tile: Tile, x: number, z: number) {
  const base = profile(x, z), green = 0x3e5b4c;
  const back = z - .62;
  tile.box(x, back, base - .25, 4.84, .23, 2.93, 0xd4c9ac, scenerySurface.PLASTER);
  tile.box(x, back, base + .04, 4.87, .26, .47, green);
  tile.box(x, z, base - .23, 5.16, 1.83, .32, 0xa79f92);
  for (const sign of [-1, 1]) {
    tile.box(x + sign * 2.34, z + .51, base, .13, .13, 2.76, green);
    tile.box(x + sign * 2.36, z - .1, base, .18, 1.25, .88, 0xb9ab8e, scenerySurface.BRICK);
    tile.beam([x + sign * 2.34, z + .51, base + 2.01], [x + sign * 1.77, z + .51, base + 2.66], .063, green);
  }
  tile.box(x, z, base + 2.66, 5.46, 2.26, .14, 0x858276, scenerySurface.TIN);
  tile.box(x, z + 1.12, base + 2.47, 5.5, .14, .34, green);
  tile.card(x, z + 1.2, base + 2.5, -2.03, .26, 0, 16);
  tile.card(x + .23, back + .124, base + 1.19, -3.98, 1.03, 0, 33);
  bench(tile, x - .54, z);
  tile.box(x + 1.64, z, base + .09, .64, .48, .39, 0x784a2f);
  for (const h of [.1, .39]) tile.box(x + 1.64, z, base + h, .67, .51, .064, 0xb88958);
  tile.shadow(x, z, 2.7, 2.26, 5.46);
}

function basket(tile: Tile, x: number, z: number) {
  const y = profile(x, z);
  const iron = 0x49564a;
  tile.part?.('sign', x, z);
  tile.box(x, z, y - .08, .067, .067, .94, iron);
  tile.box(x, z, y + .82, .61, .41, .053, iron);
  for (const side of [-1, 1]) {
    for (let i = -3; i <= 3; i++)
      tile.beam([x + i * .096, z + side * .18, y + .86], [x + i * .119, z + side * .26, y + 1.18], .021, iron);
    tile.box(x, z + side * .26, y + 1.18, .77, .028, .035, iron);
    tile.box(x + side * .37, z, y + 1.18, .03, .51, .035, iron);
  }
  tile.part?.();
}

export function pavements(tile: Tile) {
  if (within(tile, 6058)) shelter(tile, 6058, -6.54);
  if (within(tile, 6409)) bench(tile, 6409, -6.14);
  if (within(tile, 8240)) bench(tile, 8240, 5.39);
  for (const [i, [station, , left, right]] of crossings.entries()) {
    if (corners.includes(station) || station > 9000 || station === 7997) continue;
    if (within(tile, station + 6.43) && (station < 6800 || station === 8109 || station === 8569)) lamp(tile, station + 6.43);
    const x = station - 6.65;
    if (!within(tile, x)) continue;
    for (const sign of [-1, 1]) {
      if (left) cornerPlot(tile, station, 1, sign);
      if (right) cornerPlot(tile, station, -1, sign);
    }
    const side = left && (!right || i % 2) ? 1 : -1;
    const z = side * 5.72, base = profile(x, z);
    tile.part?.('sign', x, z);
    tile.box(x, z, base - .08, .072, .07, 2.85, 0x39433e);
    tile.box(x, z, base + 2.42, .069, 1.59, .266, 0x83847a);
    tile.card(x - .041, z, base + 2.43, -1.57, .248, Math.PI / 2, 40 + i);
    tile.card(x + .041, z, base + 2.43, 1.57, .248, Math.PI / 2, 40 + i);
    tile.part?.();

  }
  for (const [station, z] of [[6212, -5.01], [6296, 5.46], [6319, -5.29], [6375, -5.67],
    [6503, 5.38], [6621, -5.19], [7036, 5.57], [7629, -5.63], [8142, 5.06], [8358, -5.17], [8482, 5.45]])
    if (within(tile, station)) basket(tile, station, z);
}
