import { hedge } from '../../../sim/land/hedges';
import { boundaries, steps, tower, wings } from '../../../sim/land/delegation';
import { profile } from '../../../sim/road';
import { Surface } from '../surfaces';
import type { Point, Tile } from '../tile';

// The centre faces the diagonal of the junction. Each wing turns its
// windows onto a different street, with a common sill and stone plinth.
export function delegation(tile: Tile) {
  const base = profile(tower.station, tower.left) + .11;
  const lime = 0xeee9d7, chalk = 0xf5f2e5, stone = 0x514939, steel = 0x373932, glass = 0x293743;
  const box = (x: number, z: number, y: number, span: number, width: number, height: number, paint = lime, kind = Surface.WALL) =>
    tile.box(x, z, base + y, span, width, height, paint, kind);
  for (const wing of wings) {
    tile.frame = wing;
    const { span, width, height } = wing;
    const edge = width / 2;
    box(0, 0, -.69, span, width, height + .69, lime, Surface.PLASTER);
    box(0, edge, -.71, span + .19, .23, 1.71, stone);
    box(0, 0, height - .09, span + .21, width + .2, .13, chalk);
    for (const side of [-1, 1]) {
      box(side * span / 2, edge, -.68, .22, .43, height + 1.02, chalk);
      box(side * (span / 2 - .07), 0, -.65, .23, width + .2, 1.65, stone);
    }
    const verticals = Math.floor(span / .325);
    for (let i = 1; i < verticals; i++)
      box(span * (i / verticals - .5), edge + .012, 1, .08, .058, height - 1.04, chalk);
    for (let i = -2; i <= 2; i++) {
      const x = span / 5.3 * i;
      box(x, edge + .055, 1.52, 1.4, .098, 1.79, 0x777668);
      box(x, edge + .119, 1.56, 1.29, .065, 1.65, 0xcccabe);
      box(x, edge + .143, 1.44, 1.51, .19, .105, chalk);
      if (!tile.phone) for (let j = 1; j < 14; j++)
        box(x, edge + .155, 1.56 + j * .116, 1.29, .017, .012, 0xa09c8e);
    }
  }
  tile.frame = tower;
  const front = tower.width / 2;
  box(0, 0, -.62, tower.span, tower.width, 5.22, lime, Surface.PLASTER);
  box(0, front, -.65, tower.span, .12, 1.64, stone);
  box(0, front + .08, .47, 1.88, .18, 2.88, steel);
  box(0, front + .21, .49, 1.71, .112, 2.77, chalk);
  box(0, front + .28, 2.94, 1.55, .044, .256, glass);
  box(0, front + .17, 3.36, 2.09, .57, .086, chalk);
  tile.card(0, front + .087, base + 3.5, -1.29, .84, 0, 34);
  for (const side of [-1, 1]) {
    box(side * .405, front + .28, .94, .71, .058, 1.84, glass);
    box(side * .076, front + .34, 1.32, .036, .12, .26, stone);
    box(side * 1.68, front + .1, 1.88, .067, .19, .38, steel);
    box(side * 2.54, front, -.64, .26, .46, 5.46, chalk);
    box(side * 2.21, .42, 4.46, .67, 4.04, 1.37);
    box(side * 1.13, .84, 4.52, .61, 3.94, 6.97);
    box(side * .51, 1.03, 4.52, .56, 4.15, 7.29, chalk);
    box(side * .36, 3.17, 4.48, .17, .39, 1.21, chalk);
    const rail = (d: number, high: number): Point => [side * 3.21, front + d, base + high];
    tile.beam(rail(.14, 1.47), rail(1.97, .99), .051, steel);
    for (const d of [.15, 1.01, 1.94]) tile.beam(rail(d, .48 - .25 * d), rail(d, 1.51 - .26 * d), .046, steel);
  }
  box(0, .83, 4.47, 1.87, 3.73, tower.height - 4.47);
  box(0, 2.71, 8.16, .51, .134, 3.87, 0x1b262c);
  for (const y of [9.42, 10.68, 11.94]) box(0, 2.82, y, .48, .17, .049, chalk);
  const clock = 12.64;
  box(0, 2.95, clock - .59, 1.14, .84, 1.16, stone);
  box(0, 3.4, clock - .487, .98, .08, .98, 0xefe1b1);
  const hand = (turn: number, length: number): Point =>
    [length * Math.sin(turn), 3.478, base + clock + length * Math.cos(turn)];
  for (let i = 0; i < 12; i++) {
    const turn = i * Math.PI / 6;
    tile.beam(hand(turn, .31), hand(turn, .45), .042, steel);
  }
  for (const a of [-1.06, 1.05]) tile.beam(hand(a, -.049), hand(a, a > 0 ? .28 : .4), .053, steel);
  for (let i = -1; i <= 1; i++) box(i * .19, 2.82 - .046 * Math.abs(i), clock + .61, .131, .38, 2.77, chalk);
  tile.frame = steps;
  for (let i = 0; i < 4; i++) box(0, -.2 * i, -.66, steps.span, steps.width - .4 * i, .78 + .13 * i, stone);
  for (const fence of boundaries) {
    tile.frame = fence;
    const y = profile(fence.station, fence.left);
    const brick = fence.height < 1;
    tile.box(0, 0, y - .65, fence.span, fence.width, fence.height + .65,
      brick ? 0x9c593f : 0xb6a18c, brick ? Surface.BRICK : Surface.PLASTER);
    tile.box(0, 0, y + fence.height, fence.span + .04, .29, .081, 0xa0907b);
    const count = Math.ceil(fence.span / 3.05);
    for (let i = 0; i <= count; i++)
      tile.box((i / count - .5) * fence.span, 0, y - .44, .37, .39, fence.height + .62, 0xb7aa90);
    if (brick) hedge(tile, 0, -.37, y + fence.height - .31, fence.span - .27, .98, true);
  }
  tile.frame = undefined;
}
