import { profile, village as town } from '../road';
import { type Tile, type Point, junction, within } from '../scenery';
import { endWall, garden, roof, rooftop } from './yards';
import { saloon } from './saloon';

// Buildings stand level on their own foundations, even on the downhill approach.
function above(street: Tile, level: number): Tile {
  const up = ([x, z, y]: Point): Point => [x, z, y + level];
  return {
    begin: street.begin, random: street.random, phone: street.phone, trees: street.trees,
    box: (x, z, y, ...sizes) => street.box(x, z, y + level, ...sizes),
    face: (points, ...finish) => street.face(points.map(up), ...finish),
    rod: (a, b, ...finish) => street.rod(up(a), up(b), ...finish),
    beam: (a, b, ...finish) => street.beam(up(a), up(b), ...finish),
    shadow: (...values) => street.shadow(...values),
    part: (...values) => street.part?.(...values),
    card: (x, z, y, ...sizes) => street.card(x, z, y + level, ...sizes),
  };
}

function cottage(tile: Tile, station: number, side: number, wall: number, color: number, wood: number) {
  const workshop = tile.random() < .32;
  const top = workshop ? 4.3 : 2.9;
  tile.box(station, side * (wall + 5), -.41, 10.5, 10, top + .41, color);
  const centre = side * (wall + 5);
  roof(tile, station, centre, top, workshop || station % 6 < 2);
  rooftop(tile, station + 3.4, centre - 1.48, top + 1.03, station % 8 < 3);
  for (const sign of [-1, 1]) endWall(tile, station + 5.25 * sign, sign, centre, 0, top, wood);
  if (workshop) {
    tile.box(station, side * wall, .05, 6.8, .2, 3.85, wood);
    for (let i = 0; i < 26; i++) tile.box(station, side * (wall - .1), .14 + i * .14, 6.7, .06, .037, 0x544c42);
    tile.card(station, side * (wall - .34), 3.95, side * 5.3, .8, 0, 15);
  } else {
    tile.box(station, side * wall, .07, 1.13, .1, 2.24, wood);
    for (const offset of [-3, 3]) {
      tile.box(station + offset, side * wall, .83, 2.13, .22, 1.45, 0xf3dcba);
      tile.box(station + offset, side * (wall - .13), .89, 1.92, .12, 1.33, 0x2e3837);
      for (let i = -4; i <= 4; i++) tile.box(station + offset + i * .21, side * (wall - .2), .93, .024, .034, 1.28, wood);
    }
    garden(tile, station, side, wall, color);
  }
}

export function village(street: Tile) {
  if (within(street, 6187)) saloon(street, 6187, -5.58, 0x8d4a31);
  if (within(street, 6544)) saloon(street, 6544, 5.6, 0xcdbb8b);
  for (const [x, left, paint] of [[6270, 5.56, 0xa8a8a2], [6390, -5.5, 0x3e5a60], [6720, 5.46, 0x8f402d],
    [7170, -5.54, 0xd4c7ac], [7830, 5.5, 0x4e646a], [8280, 5.57, 0x88793c], [8370, -5.56, 0xb3b6a4], [8520, 5.42, 0x5b767e]])
    if (within(street, x)) saloon(street, x, left, paint);
  const random = street.random;
  for (const side of [-1, 1]) {
    for (let i = 0; i < 8; i++) {
      const station = street.begin + 6.25 + i * 12.5;
      if (station < town[0] + 30 || station > town[1] - 31 || junction(station, 12)) continue;
      if (side < 0 && Math.abs(station - 7755) < 36) continue;
      if (station > 6340 && station < 6450 && side === -1) continue;
      if (station < 6100 && side < 0) continue;
      const tile = above(street, profile(station, 0) - .06);
      const height = 3.1 + random() * 1.55;
      const color = [0xd6b693, 0xe6dbc3, 0xba835f, 0x9aa999, 0xc8c1aa, 0xdaa456][Math.floor(random() * 6)];
      const wood = [0x254a43, 0x362b23, 0x593329][i % 3];
      if (station > 6660 && random() < (station < 7770 ? .52 : .35)) continue;
      const stationShop = side === -1 && station === 6206.25;
      const wall = stationShop ? 13 : 7.5 + (station > 6660 ? random() * 6 : 0);
      const corner = i === 6 ? 1 : i === 0 && !stationShop ? -1 : 0;
      if (station > 6680 && random() < .66) {
        cottage(tile, station, side, wall, color, wood);
        continue;
      }
      if (corner) {
        tile.box(station - corner, side * (wall + 5), 0, 10.48, 10, height, color);
        tile.box(station + corner * 5.24, side * (wall + 6), 0, 2, 8, height, color);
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
      } else tile.box(station, side * (wall + 5), 0, 12.48, 10, height, color);
      for (const sign of [-1, 1]) if (sign !== corner)
        endWall(tile, station + sign * 6.24, sign, side * (wall + 5), 0, height, wood);
      if (i % 3 !== 2) rooftop(tile, station - 2, side * (wall + 3.5), height, i % 2 === 0);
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
        if (to > from) tile.box((from + to) / 2, side * (wall - 0.11), base, to - from, 0.22, top - base, color);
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
        } else if ((i === 2 || i === 5) && station < 6900) {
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
        } else if (random() < 0.23) {
          for (let slat = 0; slat < 20; slat++) tile.box(x, side * (wall - 0.189), 1 + slat * 0.098, 1.41, 0.09, 0.071, 0x45544b);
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
      if ((i === 2 || i === 5) && station < 6900) {
        for (let strip = 0; strip < 16; strip++) {
          const corner = (offset: number, reach: number, rise: number): Point => [
            station - 2.8 + 0.45 * (strip + offset),
            side * (wall - reach),
            rise,
          ];
          const cloth = strip % 2 ? 0xf1dcb2 : i === 2 ? 0x86402c : 0x396052;
          tile.face([corner(0, 0.2, 3.32), corner(1, 0.2, 3.32), corner(1, 1.7, 2.76), corner(0, 1.7, 2.76)], cloth);
          tile.face([corner(0, 1.7, 2.76), corner(1, 1.7, 2.76), corner(1, 1.7, 2.55), corner(0, 1.7, 2.55)], cloth, 0.8);
        }
        for (const offset of [-2.8, 4.4])
          tile.beam([station + offset, side * (wall - 0.22), 2.16], [station + offset, side * (wall - 1.7), 2.73], 0.036, 0x39372e);
      }
      if (i === 4) tile.card(station, side * (wall - 0.49), 2.57, side * 4, 0.68, 0, 12);
      if (i % 3 === 0) tile.card(station, side * (wall - 0.42), height - 0.96, side * 4, 0.82, 0, 11 + ((i + tile.begin / 100) % 5));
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
      if (i === 6) {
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
