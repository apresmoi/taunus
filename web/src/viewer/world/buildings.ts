import { bridge, rails, profile } from '../../sim/road';
import { tree } from './plants';
import { Tile, type Point } from './tile';

export function village(tile: Tile) {
  const random = tile.random;
  for (const side of [-1, 1]) {
    for (let i = 0; i < 8; i++) {
      const station = tile.begin + 6.25 + i * 12.5;
      const height = 3.6 + random() * 1.55;
      const color = [0xd6b693, 0xe6dbc3, 0xba835f, 0x9aa999, 0xc8c1aa, 0xdaa456][Math.floor(random() * 6)];
      const wood = [0x254a43, 0x362b23, 0x593329][i % 3];
      if (i === 7) continue;
      const stationShop = side === -1 && station === 4106.25;
      const wall = stationShop ? 13 : 7.4;
      const corner = i === 6 ? 1 : i === 0 && !stationShop ? -1 : 0;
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
        for (const edge of [-1, 1])
          tile.box(x + edge * 0.784, side * (wall - 0.238), base, 0.13, 0.106, 3 - base, 0xe9dcc4);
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
        } else if (random() < 0.23) {
          for (let slat = 0; slat < 20; slat++)
            tile.box(x, side * (wall - 0.189), 1 + slat * 0.098, 1.41, 0.09, 0.071, 0x45544b);
        } else {
          tile.box(x, side * (wall - 0.083), 1.1, 1.27, 0.04, 1.2, 0x18262b);
          for (let k = -4; k <= 4; k++)
            tile.rod(
              [x + k * 0.154, side * (wall - 0.265), base],
              [x + k * 0.154, side * (wall - 0.265), 3],
              0.014,
              0x222624,
            );
          for (const rise of [1.22, 2.31, 2.75]) tile.box(x, side * (wall - 0.26), rise, 1.43, 0.046, 0.042, 0x232923);
        }
        if (!door) tile.box(station + j, side * (wall - 0.23), base - 0.08, 1.9, 0.52, 0.11, 0xdbcdb5);
      }
      plaster(last, finish, 0, height);
      for (let j = 0; j < 10; j++)
        tile.box(station - 5.625 + j * 1.25, side * 4.09, -0.034, 1.233, 0.18, 0.15, 0xbcae94);
      for (let j = 0; j < 5; j++) {
        const wire = (fraction: number): Point => [
          station - 6.25 + 12.5 * fraction,
          side * 6.89,
          4.12 - 0.96 * fraction * (1 - fraction),
        ];
        tile.beam(wire(j / 5), wire((j + 1) / 5), 0.024, 0x272724);
      }
      if (i === 4) tile.card(station, side * (wall - 0.49), 2.57, side * 4, 0.68, 0, 12);
      if (i % 3 === 0)
        tile.card(station, side * (wall - 0.42), height - 0.96, side * 4, 0.82, 0, 11 + ((i + tile.begin / 100) % 5));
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
        for (let i = 0; i < 3; i++) ring(tile, station + 4, -6, 0.22 + i * 0.19, 0.35, 0.094, true);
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
      } else tree(tile, station + 3.5, side * 4.86, true);
      if (i === 6) {
        tile.box(station + 4, side * 5.9, 0.1, 0.095, 0.095, 3.85, 0x282921);
        tile.box(station + 4, side * 5.9, 3.87, 0.41, 0.41, 0.51, 0xe5d6b6);
        tile.box(station + 4, side * 5.9, 4.36, 0.54, 0.54, 0.11, 0x2c2c27);
        for (const end of [-1, 1]) tile.box(station + 4 + end * 0.2, side * 5.69, 3.86, 0.036, 0.036, 0.53, 0x282921);
      }
    }
  }
}
function ring(tile: Tile, x: number, z: number, y: number, radius: number, width: number, flat = false) {
  const point = (i: number): Point => {
    const angle = (i * Math.PI) / 12;
    const offset = radius * Math.sin(angle);
    return [x + radius * Math.cos(angle), z + (flat ? offset : 0), y + (flat ? 0 : offset)];
  };
  for (let i = 0; i < 24; i++) tile.beam(point(i), point(i + 1), width, 0x222523);
}

function street(tile: Tile) {
  const station = tile.begin + 93;
  const cable = (left: number): Point => [station, left, 5.62 + left * left * 0.016];
  for (let i = -8; i < 8; i++) tile.beam(cable(i), cable(i + 1), 0.034, 0x2d2b25);
  for (const side of [-1, 1]) tile.box(station, side * 8, 0, 0.135, 0.135, 6.73, 0x544c3e);
  tile.box(station, 0, 5.52, 0.61, 0.61, 0.09, 0x37413d);
  tile.box(station, 0, 5.34, 0.32, 0.32, 0.18, 0xf6e3b8);
  if (tile.begin !== 4100) return;
  for (const side of [-1, 1]) {
    tile.box(4121 + side * 0.71, 5, 0.11, 0.076, 0.42, 0.39, 0x232a27);
    ring(tile, 4123 + side * 0.54, 5.23, 0.45, 0.337, 0.046);
    tile.beam([4123 + side * 0.54, 5.23, 0.45], [4123 + side * 0.29, 5.23, 0.98], 0.039, 0x563629);
    tile.beam([4123 + side * 0.54, 5.23, 0.45], [4123, 5.23, 0.4], 0.036, 0x563629);
    tile.beam([4123 + side * 0.29, 5.23, 0.98], [4123, 5.23, 0.4], 0.035, 0x563629);
  }
  tile.beam([4122.71, 5.23, 0.98], [4123.29, 5.23, 0.98], 0.042, 0x563629);
  tile.box(4122.71, 5.23, 1, 0.24, 0.14, 0.067, 0x24211f);
  tile.box(4123.3, 5.23, 1.06, 0.04, 0.59, 0.039, 0xaba491);
  for (let i = 0; i < 4; i++) {
    tile.box(4121, 4.82 + 0.12 * i, 0.49, 1.87, 0.11, 0.048, 0x84512e);
    tile.box(4121, 5.21, 0.55 + 0.11 * i, 1.87, 0.045, 0.096, 0x84512e);
  }
}
export function landmarks(tile: Tile) {
  if (tile.begin >= 4000 && tile.begin < 4300) {
    village(tile);
    street(tile);
  }
  if (tile.begin === 3500) {
    tile.box(3575, 0, -2.2, 39, 62, 0.12, 0x52706d);
    tile.box(3575, 0, -0.65, 50, 10, 0.55, 0x8c8775);
    for (const side of [-1, 1]) {
      tile.box(3575, 4.45 * side, 0, 50, 0.53, 0.29, 0xc9bba6);
      tile.box(3575, 4.45 * side, 0.96, 50, 0.42, 0.23, 0xd9cdb5);
      for (let i = bridge[0]; i <= bridge[1]; i += 2) {
        tile.box(i, 4.45 * side, 0, 0.32, 0.4, 1.09, 0xada997);
        tile.shadow(i, 4.45 * side, 1.1, 0.34);
      }
    }
  }
  if (tile.begin === 3900) {
    for (const station of rails) {
      tile.box(station, 0, -0.04, 0.075, 61, 0.054, 0xc2b9a5);
      tile.box(station, 0, -0.14, 0.041, 61, 0.104, 0x704833);
      tile.box(station, 0, -0.16, 0.14, 61, 0.032, 0x79503a);
    }
    for (const side of [-1, 1]) {
      tile.box(3919, side * 5, 0, 0.12, 0.12, 3.1, 0xdddace);
      for (const direction of [-1, 1]) {
        const board = (station: number, span: number, width: number, color: number) => {
          const corner = (x: number, y: number): Point => [
            station,
            side * 5 + x * span - y * width * direction * 0.62,
            2.6 + direction * x * span * 0.62 + y * width,
          ];
          tile.face([corner(-1, -1), corner(1, -1), corner(1, 1), corner(-1, 1)], color);
        };
        board(3918.89 + direction * 0.02, 0.95, 0.109, 0xbf392a);
        board(3918.887 + direction * 0.02, 0.79, 0.071, 0xfff8ef);
        tile.box(3918.83, side * 5 + direction * 0.097, 2.58, 0.03, 0.043, 0.043, 0x454337);
      }
      for (let i = 0; i < 400; i++) {
        const x = 3923 + tile.random() * 3.6,
          left = side * (4.4 + tile.random() * 12);
        tile.box(x, left, -0.17, 0.13, 0.12, 0.089 + tile.random() * 0.047, i % 2 ? 0x8b8071 : 0x625e55);
      }
      for (let i = 5; i < 30; i += 0.65) tile.box(3924.84, i * side, -0.19, 2.8, 0.22, 0.12, 0x574535);
    }
  }
  if (tile.begin === 1100) {
    tile.box(1145, 87, -0.2, 29, 13, 5.1, 0xd3c0a4);
    tile.box(1145, 87, 4.91, 30, 14, 0.49, 0x955434);
    for (const side of [-1, 1])
      for (const end of [-1, 1]) tile.box(1167 + side * 1.5, 80 + end * 1.5, -0.2, 0.4, 0.4, 12, 0xb1aca0);
    tile.box(1167, 80, 11.6, 5, 5, 3.6, 0xada694);
  }
  if (tile.begin === 600) {
    for (const side of [-1, 1])
      for (const end of [-1, 1]) {
        tile.beam(
          [662 + side * 1.8, -19 + end * 1.8, -0.2],
          [662 + side * 0.32, -19 + end * 0.32, 13],
          0.145,
          0x625d50,
        );
        for (let i = 0; i < 5; i++)
          tile.beam(
            [662 + side * (1.8 - 0.28 * i), -19 + end * (1.8 - 0.28 * i), 2.4 * i],
            [662 - side * (1.52 - 0.28 * i), -19 + end * (1.52 - 0.28 * i), 2.4 * i + 2.4],
            0.072,
            0x6a6054,
          );
      }
    for (let i = 0; i < 22; i++) {
      const angle = (i * Math.PI) / 11;
      const blade = (radius: number, offset: number): [number, number, number] => [
        662 + offset,
        -19 + Math.sin(angle + offset) * radius,
        13 + Math.cos(angle + offset) * radius,
      ];
      tile.face(
        [blade(0.46, 0), blade(2.6, 0), blade(2.6, 0.22), blade(0.46, 0.09)],
        0xc1bfb4,
        0.7 + 0.4 * Math.cos(angle),
      );
    }
    for (let i = 0; i < 48; i++) {
      const angle = (i * Math.PI) / 24;
      for (const [station, left, radius, height] of [
        [673, -21, 6, 1.36],
        [767, 28, 6, 17],
        [783, 28, 6, 17],
      ]) {
        const point = (angle: number, y: number): [number, number, number] => [
          station + radius * Math.cos(angle),
          left + radius * Math.sin(angle),
          y,
        ];
        tile.face(
          [point(angle, -0.2), point(angle + 0.131, -0.2), point(angle + 0.131, height), point(angle, height)],
          0xb8b6aa,
          0.73 + 0.26 * Math.cos(angle + 1),
        );
        tile.face(
          [
            point(angle, height),
            point(angle + 0.131, height),
            [station, left, height + radius * 0.42],
            [station, left, height + radius * 0.42],
          ],
          0x888781,
        );
      }
    }
  }
  for (const station of [131, 620, 1955, 2380, 2690, 2900, 4970]) {
    if (Math.floor(station / 100) * 100 !== tile.begin) continue;
    const base = profile(station, -5.3);
    tile.box(station, -5.3, base - 0.3, 0.1, 0.11, 2.52, 0x898880);
    tile.card(station - 0.08, -5.3, base + 1.1, -0.91, 1.07, Math.PI / 2, station < 1000 ? 9 : 10);
    tile.shadow(station, -5.3, 2.3, 0.15);
  }
  if (tile.begin === 200 || tile.begin === 1100)
    for (let i = 0; i < 22; i++) {
      const station = tile.begin + tile.random() * 94,
        left = 16 + tile.random() * 35;
      const hide = i % 3 === 0 ? 0x312a23 : 0x743e27;
      tile.box(station, left, 0.58, 1.61, 0.63, 0.72, hide);
      tile.box(station, left, 1.25, 1.43, 0.49, 0.12, hide);
      tile.beam([station - 0.76, left, 1.29], [station - 0.94, left, 0.37], 0.066, hide);
      tile.beam([station + 0.45, left, 1.06], [station + 1, left, 1.31], 0.49, hide);
      tile.box(station + 1.21, left, 0.87, 0.21, 0.36, 0.18, 0x744434);
      for (const side of [-1, 1]) tile.box(station + 0.93, left + side * 0.29, 1.32, 0.18, 0.22, 0.076, hide);
      tile.box(station + 0.91, left, 0.87, 0.58, 0.53, 0.58, 0xe4dbbf);
      for (const side of [-1, 1])
        for (const end of [-1, 1]) tile.box(station + 0.63 * end, left + 0.21 * side, -0.2, 0.13, 0.14, 0.9, hide);
    }
}
