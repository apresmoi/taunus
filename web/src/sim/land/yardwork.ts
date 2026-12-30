// Estimated sizes for the loose stacks, laying hens and old stake-bed lorry.
import { profile } from '../road';
import { type Tile, type Point, scenerySurface } from '../scenery';

export function firewood(tile: Tile, x: number, z: number, bricks: boolean) {
  const y = profile(x, z);
  if (bricks) {
    tile.box(x, z, y - .18, 2.52, 1.13, .98, 0xb56541, scenerySurface.BRICK);
    for (let row = 0; row < 5; row++)
      tile.box(x - .31 + .139 * row, z + .19 - row * .12, y + .8 + row * .076, 1.84 - row * .29, .44, .075, 0xaa6243, scenerySurface.BRICK);
    return;
  }
  tile.thing?.('wall', x, z, y, 2.5, 1.08, .94);
  for (let row = 0; row < 5; row++) {
    for (let i = 0; i < 11 - row; i++) {
      const s = x - 1.03 + i * .209 + row * .112;
      const h = y + .104 + row * .175;
      const depth = .51 + .079 * Math.cos(s * 53);
      const p = (k: number, side: number): Point => [s + .105 * Math.cos(k * Math.PI / 3),
        z + side * depth, h + .104 * Math.sin(k * Math.PI / 3)];
      for (let k = 0; k < 3; k++) {
        tile.face([p(k, -1), p(k + 1, -1), p(k + 1, 1), p(k, 1)], 0x695038, .73 + k * .11);
        const a = Math.sign(z);
        tile.face([p(k, -a), p(k + 1, -a), p(5 - k, -a), p(6 - k, -a)], i % 2 ? 0xbf925d : 0x997446);
      }
    }
  }
}

export function hens(tile: Tile, x: number, z: number) {
  for (let i = 0; i < 4; i++) {
    const s = x - 2.44 + 1.07 * i, d = z + Math.sin(3.64 * i + x);
    const foot = profile(s, d), sign = i % 2 ? 1 : -1;
    const feathers = [0xaa5425, 0xe6decd, 0x483329, 0x9c612d][i];
    const p = (a: number, b: number, h: number): Point => [s + a * sign, d + b, foot + h];
    for (const side of [-1, 1]) {
      tile.beam(p(0, side * .04, .18), p(.013, side * .046, .014), .019, 0xbf8c3c);
      tile.face([p(-.21, 0, .27), p(.09, 0, .11), p(.14, side * .083, .23), p(-.09, side * .1, .29)], feathers, .76);
      tile.face([p(-.21, 0, .27), p(.14, 0, .36), p(.14, side * .083, .23), p(-.09, side * .1, .29)], feathers);
      tile.face([p(-.19, 0, .21), p(-.09, side * .061, .3), p(-.26, side * .03, .41), p(-.32, 0, .37)], 0x50372b);
    }
    const head = i === 2 ? .24 : .43;
    tile.beam(p(.097, 0, .24), p(.188, 0, head), .13, feathers);
    tile.rod(p(.19, 0, head - .06), p(.19, 0, head + .036), .06, feathers);
    tile.beam(p(.17, 0, head + .045), p(.232, 0, head + .058), .049, 0xab2a16);
    tile.beam(p(.23, 0, head), p(.297, 0, head - .013), .033, 0xd49238);
  }
}

export function lorry(tile: Tile, x: number, z: number) {
  const y = profile(x, z);
  tile.part?.('car', x, z);
  tile.thing?.('car', x, z, y, 7.08, 2.32, 2.74);
  const box = (a: number, b: number, h: number, length: number, width: number, rise: number, colour: number, kind?: number) =>
    tile.box(x + a, z + b, y + h, length, width, rise, colour, kind ?? 1);
  const { ENAMEL, WINDOW, CHROME, TYRE, LAMP } = scenerySurface;
  const paint = 0x89432c, steel = 0x45514a;
  box(0, 0, .59, 6.88, 1.46, .32, 0x34332e);
  box(-1.44, 0, 1.06, 4.21, 2.29, .21, 0x66533c);
  box(1.58, 0, .82, 1.74, 2.16, 1.06, paint, ENAMEL);
  box(1.54, 0, 1.82, 1.38, 2.09, .72, 0x293b42, WINDOW);
  box(1.54, 0, 2.51, 1.54, 2.21, .117, 0xc0bba6, ENAMEL);
  box(1.56, 0, 2.5, 1.64, 2.27, .043, 0x877869, CHROME);
  box(2.89, 0, .84, 1.15, 1.55, .86, paint, ENAMEL);
  box(2.87, 0, 1.67, 1.11, 1.45, .084, 0xa04d32, ENAMEL);
  const pane = (side: number, top: number): Point =>
    [x + 2.413 - .18 * top, z + side * (1.059 - .054 * top), y + 1.867 + .646 * top];
  tile.face([pane(-1, 0), pane(1, 0), pane(1, 1), pane(-1, 1)], 0x486574, 1, WINDOW);
  tile.beam(pane(0, 0), pane(0, 1), .034, paint);
  box(3.48, 0, .93, .052, 1.48, .64, 0x2a2e29);
  for (let i = 0; i < 7; i++) box(3.52, 0, .97 + i * .084, .061, 1.48, .034, 0xbfb8a5);
  box(3.47, 0, .65, .16, 2.28, .19, 0x8a8a7e);
  for (const side of [-1, 1]) {
    const edge = (s: number, b: number, h: number): Point => [x + s, z + b * side, y + h];
    box(.89, side * 1.05, 1.83, .137, .11, .78, paint, ENAMEL);
    tile.beam(pane(side, 0), pane(side, 1), .117, paint);
    tile.face([edge(2.21, 1.04, 1.85), pane(side, 0), pane(side, 1), edge(2.21, 1.04, 2.51)], 0x344643, 1, WINDOW);
    box(2.02, side * 1.053, 1.83, .033, .051, .68, 0x9c9a98, CHROME);
    box(1.55, side * 1.09, .884, 1.16, .043, .926, 0x472416);
    box(1.55, side * 1.118, .91, 1.118, .03, .882, 0x964b33, ENAMEL);
    box(1.58, side * 1.134, 1.729, 1.56, .034, .031, 0xb9ac91, CHROME);
    box(1.13, side * 1.145, 1.595, .207, .055, .043, 0xc5b596, CHROME);
    box(1.51, side * 1.043, .708, 1.29, .33, .075, 0x68635a);
    box(1.42, side * .989, .48, .83, .24, .19, 0x403e37);
    for (const h of [1.51, 2.29]) tile.beam(edge(2.17, 1.09, h), edge(2.39, 1.37, 2.09), .029, 0x756f61);
    box(2.42, side * 1.38, 1.964, .074, .17, .334, 0x3b3b32);
    box(2.38, side * 1.38, 1.977, .011, .15, .308, 0xb4b8ae, CHROME);
    for (let j = 0; j < 7; j++) box(2.62 + j * .07, side * .781, 1.419, .031, .024, .174, 0x4e291c);
    box(2.82, side * .94, 1.11, 1.28, .49, .226, paint, ENAMEL);
    box(3.48, side * .94, 1.12, .07, .24, .22, 0xdccda2, LAMP);
    box(-3.51, side * .89, .88, .057, .29, .095, 0x982d13, LAMP);
    for (let i = 0; i < 7; i++) box(-1.44, side * 1.09, 1.29 + i * .142, 4.17, .069, .114, i % 3 ? 0x785134 : 0x8e643c);
    for (let i = 0; i < 5; i++) box(-3.43 + i * .99, side * 1.15, 1.09, .092, .073, 1.36, steel);
    for (const axle of [-2.32, 2.68]) {
      const rim = (i: number, b: number, r: number): Point =>
        [x + axle + r * Math.sin(i * Math.PI / 8), z + side * b, y + .53 + r * Math.cos(i * Math.PI / 8)];
      for (let i = 0; i < 16; i++) {
        tile.face([rim(i, .71, .53), rim(i, 1.13, .53), rim(i + 1, 1.13, .53), rim(i + 1, .71, .53)], 0x302f2c, 1, TYRE);
        tile.face([rim(i, 1.13, .53), rim(i, 1.16, .293), rim(i + 1, 1.16, .293), rim(i + 1, 1.13, .53)], 0x242421, 1, TYRE);
        for (const [outer, inner, front, back, colour] of [[.314, .263, 1.17, 1.19, 0x94836c], [.263, .17, 1.19, 1.13, steel],
          [.17, .096, 1.13, 1.18, 0x726859], [.096, 0, 1.18, 1.228, 0x484238]]) {
          tile.face([rim(i, front, outer), rim(i + 1, front, outer), rim(i + 1, back, inner), rim(i, back, inner)],
            colour, .9 + .21 * Math.cos(i * Math.PI / 8));
        }
        if (i % 2 === 0) tile.beam(rim(i, 1.149, .14), rim(i, 1.19, .14), .038, 0xbfb5a5);
        if (axle > 0 && (i < 4 || i >= 12)) {
          tile.face([rim(i, 1.187, .577), rim(i + 1, 1.187, .577), rim(i + 1, 1.191, .683), rim(i, 1.191, .683)], paint, 1, ENAMEL);
          tile.face([rim(i, .82, .683), rim(i + 1, .82, .683), rim(i + 1, 1.191, .683), rim(i, 1.191, .683)], paint, 1, ENAMEL);
        }
      }
    }
  }
  tile.part?.();
  tile.shadow(x, z, 1.72, 2.32, 6.97);
}
