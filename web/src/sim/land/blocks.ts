import { profile } from '../road';
import { type Tile, type Point, randomSource, scenerySurface } from '../scenery';
import { hedge, spray } from './hedges';
import { saloon } from './saloon';
import { buildable, property } from './streets';
import { rooftop } from './yards';
import { firewood, hens, lorry } from './yardwork';

// The offsets within a lot and the heights of the outbuildings are estimated.
// All full-height boxes also go through the collision tile, including the
// uprights of open structures such as a trellis or a water tank.
function shed(tile: Tile, x: number, z: number, span: number, depth: number, h: number, red: boolean) {
  const y = profile(x, z), side = Math.sign(z);
  const wall = red ? 0xa25139 : 0x999d93;
  const iron = red ? 0x8b7862 : 0x727774;
  const face = z - side * depth * .5;
  tile.box(x, z, y - .57, span, depth, h + .57, wall, red ? scenerySurface.BRICK : scenerySurface.SHEET);
  const peak = y + h + span * .132;
  for (const end of [-1, 1]) {
    const edge = x + end * (span / 2 + .23), width = depth / 2 + .31;
    const point = (across: number, rise: number, sign: number): Point => [across, z + width * sign, rise];
    tile.face([point(x, peak, 1), point(edge, y + h, 1), point(edge, y + h, -1), point(x, peak, -1)],
      iron, end === 1 ? 1 : .84, scenerySurface.TIN);
    const d = z + end * depth / 2;
    tile.face([[x - span / 2, d, y + h], [x + span / 2, d, y + h], [x, d, peak], [x, d, peak]], wall, .85, scenerySurface.SHEET);
    tile.box(x + end * span * .17, face, y - .12, span * .333, .16, h * .88, red ? 0x55483d : 0x576968, scenerySurface.SHEET);
    tile.beam([x + end * span * .34, face - side * .105, y + .06], [x, face - side * .105, y + h * .78], .084, 0x423e34);
  }
  tile.box(x, face - side * .14, y + h * .87, span * .79, .097, .09, 0x47352a);
  tile.shadow(x, face, h, span, .6);
}

function washing(tile: Tile, x: number, z: number, y: number, random: () => number) {
  const point = (along: number, drop = 0, flap = 0): Point =>
    [x + along, z + flap, y + 1.74 + .039 * along ** 2 - drop];
  for (const end of [-2.66, 2.66]) tile.rod(point(end, 2.43), point(end, -.1), .041, 0x585345);
  for (let i = 0; i < 7; i++) {
    const a = -.38 * 7 + i * .76;
    tile.beam(point(a), point(a + .76), .014, 0x49473d);
    if (random() < .19) continue;
    const tint = [0xf6efe2, 0x397290, 0x9b4e40, 0xdcb157, 0xdedac9][Math.floor(random() * 5)];
    const h = .5 + random() * .66;
    for (let j = 0; j < 3; j++) {
      const b = a + j * .223;
      const hem = (s: number) => point(s + .12, h - .036 * Math.cos(s * 7), .21 + .094 * Math.sin(s * 8));
      tile.face([point(b), point(b + .223), hem(b + .223), hem(b)], tint, j === 1 ? .83 : 1);
    }
  }
}

function vine(tile: Tile, x: number, z: number, y: number, random: () => number) {
  for (const end of [-1, 1]) {
    for (const side of [-1, 1]) tile.box(x + 2 * end, z + side * 1.44, y - .26, .12, .14, 2.62, 0x544834);
    tile.box(x + 2 * end, z, y + 2.19, .17, 3.46, .16, 0x6d553a);
  }
  for (let i = 0; i < 6; i++) {
    const d = z + i * .6 - 1.5;
    tile.beam([x - 2.35, d, y + 2.37], [x + 2.35, d, y + 2.37], .078, 0x67503c);
    for (let j = 0; j < 7; j++)
      spray(tile, x - 2 + j * .66, d, y + 1.86 + random() * .32, 1.28, .64, random() * .83, .87, 1.06, j);
  }
  tile.shadow(x, z, 2.3, 3.1, 4.3, .61);
}

function tank(tile: Tile, x: number, z: number) {
  const y = profile(x, z);
  for (const a of [-.57, .57]) for (const b of [-.57, .57]) {
    tile.box(x + a, z + b, y - .35, .14, .14, 3.61, 0x766557);
    tile.beam([x + a, z + b, y + .23], [x - a, z + b, y + 3.11], .088, 0x655347);
  }
  rooftop(tile, x, z, y + 3.24, true);
  tile.thing?.('wall', x, z, y + 3.24, 1.37, 1.37, 1.62);
}

function gardenRows(tile: Tile, x: number, z: number, random: () => number) {
  for (let row = -1; row <= 1; row++) {
    const d = z + row * .91;
    tile.box(x, d, profile(x, d) - .11, 3.6, .67, .23, 0x684b32);
    for (let i = 0; i < 9; i++) {
      const s = x - 1.55 + i * .39;
      spray(tile, s, d, profile(s, d) + .06, .59, .29 + random() * .42, random() * 2.6, .11, 1.4, i);
    }
  }
}

function partition(tile: Tile, x: number, side: number, begin: number, end: number, height: number, brick: boolean) {
  const z = side * (begin + end) / 2, y = profile(x, z);
  tile.box(x, z, y - .56, .19, end - begin, height + .56, brick ? 0xbb7652 : 0xbab09b,
    brick ? scenerySurface.BRICK : scenerySurface.PLASTER);
  tile.box(x, z, y + height, .24, end - begin, .07, 0x968570);
  for (let offset = begin; offset <= end; offset += 3.24)
    tile.box(x, side * offset, y - .33, .32, .27, height + .42, brick ? 0x9f674a : 0x928370);
}

// Only the gardening behind an open frontage needs individual vegetables,
// logs and pieces of washing. A closed block still has roofs above its wall.
export function backyard(tile: Tile, x: number, side: number, wall: number) {
  const { empty, seed } = property(x, side);
  const random = randomSource(seed ^ 187);
  const rear = side * 28;
  const height = 1.53 + random() * .82;
  const y = profile(x, rear);
  const brick = random() < .53;
  tile.box(x, rear, y - .47, 12.52, .22, height + .47, brick ? 0xa8694a : 0xaca38a,
    brick ? scenerySurface.BRICK : scenerySurface.PLASTER);
  tile.box(x, rear, y + height, 12.52, .31, .08, 0x9b8a71);
  const neighbour = buildable(x + 12.5, side);
  const open = !neighbour || property(x + 12.5, side).empty;
  if (empty || open || wall > 8) partition(tile, x + 6.16, side, empty || open ? 8.1 : 16.8, 28, height * .84, brick);
  if (!buildable(x - 12.5, side)) partition(tile, x - 6.16, side, 7.8, 28, height, !brick);
  if (random() < .33) tank(tile, x + 4.36, side * 25.42);
  if (!empty) {
    if (wall < 11 && random() < .56) shed(tile, x - 2.02, side * 24.59, 5.87, 5.41, 2.59 + random() * 1.35, brick);
    return;
  }

  const store = random() < .63;
  if (store) shed(tile, x - .83, side * (19.9 + random() * 2.7), 6.2 + random() * 3.34, 8.48, 2.77 + random() * 1.66, brick);
  else if (random() < .58) washing(tile, x - 1.19, side * 16, profile(x, side * 16), random);
  else vine(tile, x - 2.4, side * 17, profile(x, side * 17), random);
  if (!store || random() < .28) gardenRows(tile, x + 3.28, side * 12, random);
  else firewood(tile, x + 4.06, side * 12.61, random() < .48);
  const vehicle = random();
  if (x === 7181.25 && side < 0) lorry(tile, x - 1.08, side * 11.63);
  else if (vehicle < .143) {
    const enamel = [0x8d8c7b, 0x914c32, 0x486353, 0x506476, 0x95824c, 0xd7cbb6];
    saloon(tile, x - random() * 1.51, side * (10.87 + 2.39 * random()), enamel[Math.floor(random() * enamel.length)]);
  } else if (vehicle > .79) hens(tile, x, side * 10.23);

  const clipped = random() < .58;
  for (const sign of [-1, 1]) {
    const s = x + 3.85 * sign, z = side * 7.85, base = profile(s, z);
    const width = 4.44, h = .71 + random() * .86;
    for (const dx of [-2.23, 0, 2.23]) tile.box(s + dx, z, base - .14, .118, .118, 1.43, 0x776650);
    for (let i = 0; i < 5; i++) tile.beam([s - 2.23, z, base + .18 + i * .23], [s + 2.23, z, base + .18 + i * .23], .019, 0x524d40);
    if (clipped || random() < .49) hedge(tile, s, z + .39 * side, base, width, h, !clipped);
    for (let i = 0; i < (tile.phone ? 12 : 39); i++) {
      const a = s + (random() - .5) * width, d = side * (6.81 + random() ** 2 * 4.17);
      tile.card(a, d, profile(a, d) - .044, .55 + random() * .82, .23 + random() * (clipped ? .37 : .83), random() * Math.PI, 0);
    }
  }
}

// A corner plot turns its boundary onto the side street. Where the last
// full frontage did not fit, the remaining strip is an enclosed garden.
export function cornerPlot(tile: Tile, s: number, side: number, sign: number) {
  const first = (Math.floor(s / 12.5) + .5) * 12.5;
  let next = first;
  while ((next - s) * sign < 11.7) next += sign * 12.5;
  if (!buildable(next, side)) return;
  const width = Math.abs(next - s) - 6.25 - 6.69;
  if (width < 1.13) return;
  const random = randomSource(s * 16381 + sign * 691 + side * 15641);
  const x = s + sign * 6.69, d = side * 8.26;
  const red = random() < .49;
  const height = .69 + .92 * random();
  const brick = red ? 0xac6545 : 0xb3a181;
  const kind = red ? scenerySurface.BRICK : scenerySurface.PLASTER;
  partition(tile, x, side, 8.26, 28, height, red);
  for (const [offset, high] of [[d, height], [side * 28, 1.78]]) {
    const middle = x + sign * width / 2;
    const y = profile(middle, offset);
    tile.box(middle, offset, y - .39, width, .21, high + .39, brick, kind);
    tile.box(middle, offset, y + high, width + .08, .29, .073, 0xb4a289);
  }
  if (width > 3.12) {
    const middle = x + sign * width * .5;
    const y = profile(middle, d);
    if (width > 4.4 && height > 1.24 && s === 8109)
      tile.card(middle, d - side * .12, y + .21, side * 4.3, 1.06, 0, 33);
    else hedge(tile, middle, d + side * .53, y + height - .4, width - .55, .84, true);
    if (width > 5 && random() < .57) vine(tile, middle, side * 15.53, profile(middle, side * 15.53), random);
  }
}
