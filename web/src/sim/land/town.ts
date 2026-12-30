import { profile } from '../road';
import { type Tile, type Point, randomSource, scenerySurface, within } from '../scenery';
import { endWall, garden, roof, rooftop } from './yards';
import { pavements } from './pavements';
import { backyard } from './blocks';
import { buildable, property } from './streets';
import { saloon } from './saloon';

// Buildings stand level on their own foundations, even on the downhill approach.
function above(street: Tile, level: number, random: () => number): Tile {
  const up = ([x, z, y]: Point): Point => [x, z, y + level];
  return {
    begin: street.begin, random, phone: street.phone, trees: street.trees,
    box: (x, z, y, ...sizes) => street.box(x, z, y + level, ...sizes),
    face: (points, ...finish) => street.face(points.map(up), ...finish),
    rod: (a, b, ...finish) => street.rod(up(a), up(b), ...finish),
    beam: (a, b, ...finish) => street.beam(up(a), up(b), ...finish),
    shadow: (...values) => street.shadow(...values),
    part: (...values) => street.part?.(...values),
    card: (x, z, y, ...sizes) => street.card(x, z, y + level, ...sizes),
  };
}

function cottage(tile: Tile, station: number, side: number, wall: number, color: number, wood: number, workshop: boolean) {
  const top = (workshop ? 3.99 : 2.77) + tile.random() * .57;
  tile.box(station, side * (wall + 5), -.41, 10.5, 10, top + .41, color, tile.random() < .22 ? scenerySurface.BRICK : scenerySurface.PLASTER);
  const centre = side * (wall + 5);
  roof(tile, station, centre, top, workshop || tile.random() < .51);
  rooftop(tile, station + 3.4, centre - 1.48, top + 1.03, tile.random() < .43);
  for (const sign of [-1, 1]) endWall(tile, station + 5.25 * sign, sign, centre, 0, top, wood);
  if (workshop) {
    tile.box(station, side * wall, .05, 6.8, .2, 3.85, wood, scenerySurface.SHEET);
    for (let i = 0; i < 26; i++) tile.box(station, side * (wall - .1), .14 + i * .14, 6.7, .06, .037, 0x544c42);
    if (tile.random() < .44) tile.card(station, side * (wall - .34), 3.76, side * 5.3, .8, 0, 15);
  } else {
    tile.box(station, side * wall, .07, 1.13, .1, 2.24, wood);
    for (const offset of [-3, 3]) {
      tile.box(station + offset, side * wall, .83, 2.13, .22, 1.45, 0xf3dcba);
      tile.box(station + offset, side * (wall - .13), .89, 1.92, .12, 1.33, 0x2e3837);
      const drop = tile.random() * 1.13;
      tile.box(station + offset, side * (wall - .215), 2.19 - drop, 1.94, .052, drop + .04, wood);
      for (let i = 0; i < drop / .084; i++)
        tile.box(station + offset, side * (wall - .251), 2.19 - i * .084, 1.94, .029, .021, 0x514933);
      for (let i = -3; i <= 3; i++) tile.box(station + offset + i * .27, side * (wall - .198), .93, .024, .034, 1.28, 0x807364);
    }
    garden(tile, station, side, wall, color);
  }
}

export function village(street: Tile) {
  pavements(street);
  if (within(street, 6193)) saloon(street, 6193, -5.58, 0x8d4a31);
  if (within(street, 6544)) saloon(street, 6544, 5.6, 0xcdbb8b);
  for (const [x, left, paint] of [[6270, 5.56, 0xa8a8a2], [6390, -5.5, 0x3e5a60], [6720, 5.46, 0x8f402d],
    [7170, -5.54, 0xd4c7ac], [7830, 5.5, 0x4e646a], [8280, 5.57, 0x88793c], [8370, -5.56, 0xb3b6a4], [8520, 5.42, 0x5b767e]])
    if (within(street, x)) saloon(street, x, left, paint);
  const colours = [0xd6b693, 0xe6dbc3, 0xba835f, 0x9aa999, 0xc8c1aa, 0xdaa456, 0xd5bea5, 0xaaafaf,
    0xd6d1bf, 0xb7c3c7, 0xc5937d, 0xbcad84, 0xeee2be, 0xc8ad94, 0xb3b298];
  for (const side of [-1, 1]) {
    for (let i = 0; i < 8; i++) {
      const station = street.begin + 6.25 + i * 12.5;
      if (!buildable(station, side)) continue;
      const { seed, empty, drive } = property(station, side);
      const random = randomSource(seed);
      const tile = above(street, profile(station, side * 7.25) - .089, random);
      const height = 3.24 + random() * 1.27;
      const color = colours[Math.floor(random() * colours.length)];
      const wood = [0x254a43, 0x48362a, 0x753c2a, 0x63715c, 0x364954][Math.floor(random() * 5)];
      const stationShop = side === -1 && station === 6206.25;
      const wall = stationShop ? 13 : 7.5 + (station > 6660 ? random() * 5.51 : 0);
      backyard(street, station, side, wall);
      if (empty) continue;
      const neighbour = (offset: number) => buildable(station + offset, side) && !property(station + offset, side).empty;
      const corner = stationShop ? 0 : !neighbour(12.5) ? 1 : !neighbour(-12.5) ? -1 : 0;
      const shop = !stationShop && station < 6900 && random() < (corner ? .46 : .21);
      if (drive || (!shop && station > 6680 && random() < .67)) {
        cottage(tile, station, side, wall, color, wood, drive);
        continue;
      }
      if (corner) {
        tile.box(station - corner, side * (wall + 5), -.26, 10.48, 10, height + .26, color, scenerySurface.PLASTER);
        tile.box(station + corner * 5.24, side * (wall + 6), -.26, 2, 8, height + .26, color, scenerySurface.PLASTER);
        const diagonal = (start: number, end: number, base: number, top: number, offset: number, tint: number) => {
          const vertex = (fraction: number, rise: number): [number, number, number] => [
            station + corner * (4.24 + 2 * fraction + offset),
            side * (wall + 2 * fraction - offset),
            rise,
          ];
          tile.face([vertex(start, base), vertex(end, base), vertex(end, top), vertex(start, top)], tint, 0.87);
        };
        diagonal(0, 1, 0, height, 0, color);
        diagonal(0.19, 0.81, 0.1, 3.2, 0.03, 0xffebcf);
        diagonal(0.25, 0.75, 0.12, 3.05, 0.06, wood);
        diagonal(0.32, 0.68, 2.34, 2.88, 0.075, 0x172421);
        diagonal(0.48, 0.51, 0.1, 3, 0.09, 0xb6a575);
        diagonal(-0.04, 1.04, height - 0.14, height + 0.16, 0.12, 0xf4e6d2);
        tile.box(station + corner * 5.24, side * (wall + 2), height - 0.14, 2.4, 0.4, 0.28, 0xeee2c6);
      } else tile.box(station, side * (wall + 5), -.26, 12.48, 10, height + .26, color, scenerySurface.PLASTER);
      for (const sign of [-1, 1]) if (sign !== corner && (wall > 8 || !neighbour(sign * 12.5)))
        endWall(tile, station + sign * 6.24, sign, side * (wall + 5), 0, height, wood);
      if (random() < .69) rooftop(tile, station - 2, side * (wall + 3.5), height, random() < .58);
      if (station > 6670 && wall > 9) garden(tile, station, side, wall, color);
      for (let j = -6; j <= 6; j++) tile.shadow(station + j, side * wall, height, 1.1);
      for (const rise of [0.12, height - 0.58, height - 0.27, height]) {
        tile.box(
          station - corner,
          side * wall,
          rise,
          corner ? 10.5 : 12.5,
          rise === height ? 0.54 : 0.29,
          rise === 0.12 ? 0.46 : 0.135,
          0xeddfc4,
        );
      }
      // The outer plaster leaf stops at the jambs, leaving the old wall as the back of the reveal.
      const start = station - 6.24 + (corner < 0 ? 2 : 0);
      const finish = station + 6.24 - (corner > 0 ? 2 : 0);
      const plaster = (from: number, to: number, base: number, top: number) => {
        if (to > from) tile.box((from + to) / 2, side * (wall - 0.11), base, to - from, 0.22, top - base, color, scenerySurface.PLASTER);
      };
      let last = start;
      tile.box(station - corner, side * (wall - 0.18), height - 0.12, corner ? 10.5 : 12.5, 0.51, 0.09, 0xf3e6ce);
      tile.box(finish - 0.18, side * (wall - 0.29), 0.12, 0.093, 0.105, height - 0.17, 0x615e50);
      for (let j = -4; j <= 4; j += 2.7) {
        if (corner * j > 3.3) continue;
        const door = j === -4;
        const x = station + j;
        const base = door ? 0.13 : 1;
        plaster(last, x - 0.72, 0, height);
        plaster(x - 0.72, x + 0.72, 0, base);
        plaster(x - 0.72, x + 0.72, 3, height);
        last = x + 0.72;
        for (const edge of [-1, 1]) tile.box(x + edge * 0.784, side * (wall - 0.238), base, 0.13, 0.106, 3 - base, 0xe9dcc4);
        tile.box(x, side * (wall - 0.244), 3, 1.83, 0.16, 0.16, 0xf1e3c7);
        tile.box(x, side * (wall - 0.032), base, 1.44, 0.06, 3 - base, wood);
        tile.box(x, side * (wall - 0.074), 2.39, 1.2, 0.034, 0.46, 0x162227);
        if (door) {
          tile.box(x, side * (wall - 0.21), 0.107, 1.6, 0.62, 0.068, 0xc2ae92);
          for (const edge of [-1, 1])
            for (const rise of [0.29, 1.19]) {
              tile.box(x + 0.33 * edge, side * (wall - 0.078), rise, 0.54, 0.048, 0.81, 0x271f17);
              tile.box(x + 0.33 * edge, side * (wall - 0.119), rise + 0.045, 0.46, 0.06, 0.72, wood);
            }
          tile.box(x + 0.12, side * (wall - 0.16), 1.17, 0.065, 0.08, 0.15, 0xcd9d54);
        } else if (shop) {
          tile.box(x, side * (wall - 0.074), 1.01, 1.31, 0.04, 1.33, 0x253336);
          for (let shelf = 0; shelf < 2; shelf++) {
            const rise = 1.08 + shelf * 0.61;
            tile.box(x, side * (wall - 0.153), rise, 1.32, 0.134, 0.043, wood);
            for (let tin = 0; tin < 6; tin++)
              tile.box(
                x - 0.49 + tin * 0.194,
                side * (wall - 0.15),
                rise + 0.043,
                0.146,
                0.11,
                0.18 + 0.044 * ((tin + j + 4) % 3),
                [0x996b36, 0xbda473, 0x835444][tin % 3],
              );
          }
          tile.box(x, side * (wall - 0.24), 1.02, 0.061, 0.048, 1.98, wood);
        } else if (random() < .47) {
          const count = 4 + Math.floor(random() * 17);
          tile.box(x, side * (wall - .099), 1.07, 1.33, .048, 1.36, 0x253133);
          for (let slat = 0; slat < count; slat++) tile.box(x, side * (wall - .189), 2.91 - slat * .098, 1.41, .09, .082, wood);
        } else {
          tile.box(x, side * (wall - 0.083), 1.1, 1.27, 0.04, 1.2, 0x18262b);
          for (let k = -4; k <= 4; k++)
            tile.rod([x + k * 0.154, side * (wall - 0.265), base], [x + k * 0.154, side * (wall - 0.265), 3], 0.014, 0x222624);
          for (const rise of [1.22, 2.31, 2.75]) tile.box(x, side * (wall - 0.26), rise, 1.43, 0.046, 0.042, 0x232923);
        }
        if (!door) tile.box(station + j, side * (wall - 0.23), base - 0.08, 1.9, 0.52, 0.11, 0xdbcdb5);
      }
      plaster(last, finish, 0, height);
      for (let j = 0; j < 10; j++) tile.box(station - 5.625 + j * 1.25, side * 4.09, -0.034, 1.233, 0.18, 0.15, 0xbcae94);
      for (let j = 0; j < 5; j++) {
        const wire = (fraction: number): Point => [station - 6.25 + 12.5 * fraction, side * 6.89, 4.12 - 0.96 * fraction * (1 - fraction)];
        tile.beam(wire(j / 5), wire((j + 1) / 5), 0.024, 0x272724);
      }
      if (shop) {
        for (let strip = 0; strip < 16; strip++) {
          const corner = (offset: number, reach: number, rise: number): Point => [
            station - 2.8 + 0.45 * (strip + offset),
            side * (wall - reach),
            rise,
          ];
          const cloth = strip % 2 ? 0xf1dcb2 : seed % 2 ? 0x86402c : 0x396052;
          tile.face([corner(0, 0.2, 3.32), corner(1, 0.2, 3.32), corner(1, 1.7, 2.76), corner(0, 1.7, 2.76)], cloth);
          tile.face([corner(0, 1.7, 2.76), corner(1, 1.7, 2.76), corner(1, 1.7, 2.55), corner(0, 1.7, 2.55)], cloth, 0.8);
        }
        for (const offset of [-2.8, 4.4])
          tile.beam([station + offset, side * (wall - 0.22), 2.16], [station + offset, side * (wall - 1.7), 2.73], 0.036, 0x39372e);
      }

      if (shop) tile.card(station, side * (wall - .43), height - .73, side * 4, .77, 0, 12 + (seed % 3));
      if ((seed % 7 === 1 || station === 6318.75) && !shop) {
        const offset = corner === -1 ? 3.64 : -5.61;
        tile.card(station + offset, side * (wall - .235), .91, side * .68, .96, 0, 31 + seed % 2);
      }
      if (stationShop) {
        tile.face(
          [
            [station - 5.5, -13, 3.75],
            [station + 5.5, -13, 3.75],
            [station + 5.5, -5, 3.75],
            [station - 5.5, -5, 3.75],
          ],
          0x71695d,
        );
        tile.box(station, -9, 3.75, 11, 8, 0.48, 0xc5bda3);
        tile.box(station, -9, 4.04, 11.1, 8.1, 0.16, 0x933f2c);
        tile.card(station, -4.92, 3.75, -6, 0.49, 0, 11);
        for (const x of [-3, 3]) {
          tile.box(station + x, -7, 0.1, 0.26, 0.26, 3.7, 0x726956);
          tile.beam([station + x + 0.32, -6, 1.61], [station + x + 0.63, -6, 0.36], 0.043, 0x211f1c);
          tile.beam([station + x + 0.63, -6, 0.36], [station + x + 0.29, -6, 0.25], 0.043, 0x211f1c);
          tile.box(station + x, -6, 0.1, 0.76, 0.49, 1.72, 0xb64d36);
          tile.box(station + x, -6, 1.16, 0.79, 0.52, 0.59, 0xf4e9cc);
          tile.box(station + x, -5.725, 1.36, 0.6, 0.06, 0.19, 0x25292c);
          for (let i = -2; i <= 2; i++) tile.box(station + x + i * 0.084, -5.69, 1.418, 0.047, 0.012, 0.076, 0xd6cbae);
          tile.box(station + x, -5.73, 1.08, 0.81, 0.06, 0.052, 0x7b7870);
        }
      }
      if (corner && random() < .5) {
        tile.part?.('sign', station + 4, side * 5.9);
        tile.box(station + 4, side * 5.9, 0.1, 0.095, 0.095, 3.85, 0x282921);
        tile.box(station + 4, side * 5.9, 3.87, 0.41, 0.41, 0.51, 0xe5d6b6);
        tile.box(station + 4, side * 5.9, 4.36, 0.54, 0.54, 0.11, 0x2c2c27);
        for (const end of [-1, 1]) tile.box(station + 4 + end * 0.2, side * 5.69, 3.86, 0.036, 0.036, 0.53, 0x282921);
        tile.part?.();
      }
    }
  }
}
