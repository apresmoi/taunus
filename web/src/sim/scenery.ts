// The same seeded layout feeds the drawing tile and a collision index. All scenery dimensions are estimates in metres.
import { bridge, rails, profile, position, length } from './road';
import { type Kind, nameOf } from './wreck';

// Surface codes shared with the drawing tile. The collision index ignores them.
export const scenerySurface = { RAIL: 1.25, ROCK: 4, TIMBER: 11, BANK: 12 };

type Point = [number, number, number];
interface Tile {
  begin: number;
  phone: boolean;
  random: () => number;
  trees: { name?: string; x: number; y: number; z: number; height: number; variety: number; angle: number }[];
  face(points: Point[], color: number, brightness?: number, kind?: number, card?: number): void;
  box(...values: number[]): void;
  rod(from: Point, to: Point, radius: number, color: number): void;
  beam(from: Point, to: Point, width: number, color: number): void;
  card(...values: number[]): void;
  shadow(...values: number[]): void;
  animal?(station: number, left: number, index: number): void;
  /** What is drawn from now on belongs to the thing of that name, which stands at `station` and `left`, and reaches from there over a span of so many metres. */
  part?(kind?: Kind, station?: number, left?: number, span?: number): void;
  /** Something that a car can run into: metres along the road, across it and up. Trees and poles are as thick as `depth`. What hangs between two posts has the name of the first, which stands at `from`. */
  thing?(
    kind: Kind,
    station: number,
    left: number,
    base: number,
    depth: number,
    width: number,
    height: number,
    turn?: number,
    from?: number,
  ): void;
}

export function randomSource(seed: number) {
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
}
const gums = [4, 5, 6, 7, 10, 11, 12, 13];

export function tree(tile: Tile, station: number, left: number, village = false) {
  const random = tile.random;
  const height = village ? 6 + random() * 3 : 7 + random() * 11;
  const base = profile(station, left) - 0.1;
  const point = position(station, left);
  const shelter = !village && random() < 0.24;
  const choice = random();
  const variety = village ? (choice < 0.8 ? 0 : 3) : shelter ? [3, 8, 9][Math.floor(choice * 3)] : gums[Math.floor(choice * 8)];
  tile.thing?.('tree', station, left, base, height * 0.032, height * 0.032, height);
  tile.trees.push({ name: nameOf('tree', station, left), x: point.x, y: base, z: point.z, height, variety, angle: random() * 6.28 });
  tile.shadow(station, left, height * 0.64, 0.35);
  for (let i = 0; i < 9; i++)
    tile.shadow(station + random() * 4 - 2, left + random() * 4 - 2, height * (0.55 + 0.4 * random()), 0.08, 3, 0.21);
}

export function fences(tile: Tile) {
  for (const side of [-1, 1]) {
    for (let i = tile.begin; i < tile.begin + 100; i += 5) {
      const station = i + 2.5;
      if ((station > 3999 && station < 4301) || (station > 3549 && station < 3601)) continue;
      const left = side * 13;
      const base = profile(station, left) - 0.06;
      tile.part?.('post', station, left);
      tile.box(station, left, base, 0.125, 0.13, 1.36, 0x77624c, scenerySurface.TIMBER);
      tile.part?.('wires', station, left, 5);
      if (!tile.phone) {
        const foot = (base + profile(station + 5, left) - 0.06) / 2 - 0.04;
        tile.beam([station + 2.5, left, foot + 0.2], [station + 2.5, left, foot + 1.23], 0.026, 0x746659);
      }
      for (const rise of tile.phone ? [0.45, 1.1] : [0.28, 0.6, 0.89, 1.16]) {
        const end = profile(station + 5, left) + rise - 0.06;
        const middle: Point = [station + 2.5, left, (base + rise + end) / 2 - 0.04];
        tile.beam([station, left, base + rise], middle, 0.014, 0x514737);
        tile.beam(middle, [station + 5, left, end], 0.014, 0x514737);
      }
      tile.part?.();
    }
  }
}

// Shelter belts follow the ditch. Their own seed leaves the farm and the breakable objects in place.
function shelter(tile: Tile, station: number) {
  const avenue = station >= 658 && station < 907;
  const gate = station >= 265 && station < 374;
  const stream = station >= 3480 && station < 3546 || station >= 3606 && station < 3650;
  const windbreak = station >= 1220 && station < 1338;
  if (!avenue && !gate && !stream && !windbreak) return;
  const random = randomSource(5311 * station + 97);
  for (const side of [-1, 1]) {
    if (windbreak && side > 0 || stream && side < 0 || gate && side > 0) continue;
    if (random() < (stream ? 0.28 : 0.09)) continue;
    const distance = station + random() * 2;
    const left = side * (windbreak ? 14.9 : 7.4 + random() * 0.92);
    const point = position(distance, left);
    const height = stream ? 7 + random() * 5 : 13 + random() * 6;
    const variety = stream ? 1 : windbreak ? 8 + Math.floor(random() * 2) : gums[Math.floor(random() * 8)];
    const base = profile(distance, left) - 0.12;
    tile.trees.push({ name: nameOf('tree', distance, left), x: point.x, y: base, z: point.z, height, variety, angle: random() * 6.28 });
    tile.thing?.('tree', distance, left, base, height * 0.032, height * 0.032, height);
    tile.shadow(distance, left, height * 0.64, 0.48);
    for (let i = 0; i < 5; i++)
      tile.shadow(distance + random() * 4 - 2, left, height * (0.52 + 0.37 * random()), 0.14, 3.4, 0.22);
  }
}

export function countryside(tile: Tile, grass?: Tile) {
  const random = tile.random;

  for (let i = 0; i < 100; i++) {
    const station = tile.begin + i;
    if ((station >= 4000 && station < 4300) || (station >= 3550 && station <= 3600)) continue;
    for (const side of [-1, 1]) {
      if ((i % 7 === 0 && station > 655 && station < 920 && side === 1) || random() < 0.033)
        tree(tile, station, side * (10 + random() * 7.9));
      {
        const random = randomSource(721 + station * 3 + side);
        if (i % 4 === 1) {
          const x = station + random(),
            left = side * (5.32 + random() * 1.6);
          const base = profile(x, left);
          tile.thing?.('tuft', x, left, base, 0.3, 0.3, 0.6);
          grass?.part?.('tuft', x, left);
          if (grass && tile.phone) grass.card(x, left, base - 0.03, 0.71, 0.76, 0.66, 0);
          if (grass && !tile.phone)
            for (let stem = 0; stem < 4; stem++) {
              const tip: Point = [x + random() * 0.36, left + random() * 0.27, base + 0.42 + random() * 0.42];
              grass.beam([x, left, base - 0.03], tip, 0.009, 0x797937);
              for (let j = 0; j < 6; j++) {
                const end: Point = [tip[0] + Math.cos(j) * 0.053, tip[1] + Math.sin(j) * 0.053, tip[2] + 0.054];
                grass.beam(tip, end, 0.006, 0x8f8b43);
                grass.beam(end, [end[0], end[1], end[2] + 0.022], 0.038, i % 3 ? 0xd2b453 : 0x9c7192);
              }
            }
          grass?.part?.();
        }
        if (grass)
          for (let j = 0; j < (tile.phone ? 3 : 9); j++) {
            const x = station + random(),
              left = side * (5.45 + random() ** 2 * 6.5);
            grass.card(
              x,
              left,
              profile(x, left) - 0.075,
              0.52 + random() * 0.48,
              0.26 + random() ** 2 * 0.48,
              random() * Math.PI,
              0,
              0.62 + random() * 0.35,
            );
          }
      }
    }
    if (station % 8 === 0) shelter(tile, station);
    if (station % 23 === 0 && station < 1800 && station > 80) {
      const brush = randomSource(station * 977);
      if (brush() < .37) {
        const side = brush() < .5 ? -1 : 1;
        for (let j = 0; j < 3; j++) {
          const distance = station + j * 1.48;
          const left = side * (9.4 + brush() * 1.3);
          const point = position(distance, left);
          const base = profile(distance, left) - .21;
          const height = 1.4 + brush() * 2.1;
          tile.trees.push({ name: nameOf('bush', distance, left), x: point.x, y: base, z: point.z, height, variety: j % 2 ? 2 : 0, angle: brush() * 6.28 });
          tile.thing?.('bush', distance, left, base, height * .032, height * .032, height);
          tile.shadow(distance, left, height * .55, .31);
        }
      }
    }
    if (i === 0) {
      const grove = randomSource(191 * station + 71);
      const side = grove() > 0.5 ? 1 : -1;
      const offset = 86 + grove() * 231;
      const belt = grove() < .46;
      const count = belt ? 36 : 19;
      const variety = grove() < .32 ? 8 : 4;
      if (grove() < .59 && station < 2000) {
        for (let j = 0; j < count; j++) {
          const distance = station + (belt ? j * 3.7 : grove() * 51);
          const left = side * (offset + (belt ? j * .89 + grove() * 5 : grove() * 38));
          const point = position(distance, left);
          // Unpruned growth fills the bottom of some belts between the tall trunks.
          if (j % 4 !== 0) {
            const scrub = position(distance - 1, left - side * 3);
            tile.trees.push({
              x: scrub.x, y: -.32, z: scrub.z, height: 3 + grove() * 5,
              variety: j % 3 ? 2 : 1, angle: grove() * 6.28,
            });
          }
          tile.trees.push({
            x: point.x, y: -.18, z: point.z,
            height: 7 + grove() * 14,
            variety: belt ? variety + Math.floor(grove() * 2) : gums[Math.floor(grove() * 8)],
            angle: grove() * 6.28,
          });
        }
      }
      if (station === 300 || station === 4900) {
        const left = station === 300 ? -26 : 22;
        const point = position(station, left);
        const base = profile(station, left) - .12;
        tile.trees.push({ name: nameOf('tree', station, left), x: point.x, y: base, z: point.z, height: 11, variety: 2, angle: 0 });
        tile.thing?.('tree', station, left, base, .352, .352, 11);
        tile.shadow(station, left, 7, .37);
      }
    }
    if (station % 40 === 0) {
      const base = profile(station, -10);
      tile.part?.('pole', station, -10);
      tile.box(station, -10, base, 0.24, 0.24, 9, 0x775840, scenerySurface.TIMBER);
      tile.box(station, -10, base + 8.55, 0.15, 2.3, 0.15, 0x79583b);
      tile.part?.();
      if (station === 3520 || station === 3960) continue;
      for (const left of [-11, -10, -9]) {
        tile.part?.('pole', station, -10);
        tile.box(station, left, base + 8.7, 0.072, 0.072, 0.25, 0x526364);
        for (const rise of [8.77, 8.84, 8.91]) tile.box(station, left, base + rise, 0.156, 0.156, 0.038, 0xabbab1);
        tile.part?.('wires', station, -10, 40);
        const wire = (fraction: number): [number, number, number] => [
          station + 40 * fraction,
          left,
          8.94 + base + (profile(station + 40, -10) - base) * fraction - 4 * fraction * (1 - fraction),
        ];
        for (let j = 0; j < 8; j++) tile.beam(wire(j / 8), wire((j + 1) / 8), 0.033, 0x332e28);
        tile.part?.();
      }
    }
    if (station >= 2030 && station < 3000) {
      if (i % 4 === 0) {
        const base = profile(station, -4.6);
        tile.part?.('rail', station, -4.6);
        tile.box(station, -4.6, base, 0.13, 0.16, 0.81, 0x797c79);
        tile.part?.();
        // The folded edges return behind the two raised ribs of the galvanised sheet.
        const fold = [
          [0.39, 0.085],
          [0.425, 0.15],
          [0.465, 0.18],
          [0.51, 0.18],
          [0.576, 0.097],
          [0.642, 0.18],
          [0.688, 0.18],
          [0.728, 0.15],
          [0.761, 0.085],
        ];
        const corner = (offset: number, index: number): Point => [
          station + offset,
          -4.6 + fold[index][1],
          profile(station + offset, -4.6) + fold[index][0],
        ];
        tile.thing?.('rail', station + 2, -4.47, (base + profile(station + 4, -4.6)) / 2 + 0.39, 4, 0.11, 0.37, 0, station);
        for (let j = 1; j < fold.length; j++)
          tile.face(
            [corner(0, j - 1), corner(4, j - 1), corner(4, j), corner(0, j)],
            0xa7aaa6,
            [0.82, 0.9, 0.95, 0.99, 1.1, 0.88, 1, 1.08, 1.15][j],
            scenerySurface.RAIL,
          );
        for (const rise of [0.485, 0.66]) {
          tile.box(station, -4.408, base + rise, 0.05, 0.03, 0.044, 0x575754);
          tile.box(station, -4.389, base + rise + 0.007, 0.031, 0.013, 0.031, 0xb6afa1);
        }
        if (station % 16 === 0) {
          tile.box(station, -4.465, base + 0.73, 0.048, 0.17, 0.109, 0x6e706b);
          tile.box(station - 0.03, -4.45, base + 0.754, 0.018, 0.108, 0.063, 0xf5d6a1);
        }
        tile.shadow(station, -4.6, 0.81, 0.15);
      }
      if (i % 2 === 0) {
        const height = 2 + 5 * (0.5 + 0.5 * Math.sin(station * 0.027));
        const base = profile(station, 9);
        // A continuous grassy shoulder behind the broken stone. Its crest follows the road grade.
        const ridge = (x: number, left: number, share: number): Point => {
          const rise = 4.5 + 2.5 * Math.sin(x * 0.027);
          const end = Math.min(1, (x - 2030) / 14, (3000 - x) / 14);
          return [x, left, profile(x, left) + end * share * (rise + 1.6 + 0.64 * Math.sin(x * 0.071))];
        };
        const crest = ridge(station, 16, 1);
        const other = ridge(station + 2, 16, 1);
        tile.face([ridge(station, 9, 0), ridge(station + 2, 9, 0), other, crest], 0x888148, 0.76, scenerySurface.BANK);
        tile.face([crest, other, ridge(station + 2, 25, 0), ridge(station, 25, 0)], 0x97914f, 1, scenerySurface.BANK);
        if (crest[2] > base + 0.35) tile.thing?.('wall', station + 1, 16, base, 2, 9, crest[2] - base);
        // Fractured shelves with tapered ends and loose stone below the cut.
        for (let j = 0; j < 12; j++) {
          const loose = j > 5;
          const rock = loose ? 5.8 + random() * 1.8 : 8.6 + random() * 4;
          const size = loose ? 0.11 + random() * 0.53 : 1.55 + random() * 1.6;
          const x = station + random() * 2;
          const floor = loose ? profile(x, rock) - size * 0.22 : base - 1;
          const top = loose ? floor + size * 0.71 : floor + height * (0.51 + random() * 0.6) + 0.97;
          if (top - floor > 0.35) tile.thing?.(loose ? 'rock' : 'wall', x, rock, floor, size * 1.7, size, top - floor);
          let last: Point[] = [];
          const tone = 0.64 + random() * 0.39;
          for (let layer = 0; layer <= (loose ? 1 : 3); layer++) {
            const fraction = layer / (loose ? 1 : 3);
            const ring: Point[] = [];
            for (let k = 0; k < 6; k++) {
              const angle = (k * Math.PI) / 3;
              const radius = size * (0.78 + 0.36 * random() - 0.38 * fraction ** 3);
              ring.push([
                x + Math.cos(angle) * radius,
                rock + Math.sin(angle) * radius * 0.66 + fraction * size * 0.62,
                floor + (top - floor) * fraction + size * (0.13 * Math.sin(angle) + 0.16 * random()),
              ]);
            }
            if (layer)
              for (let k = tile.phone && !loose ? 2 : 0; k < 6; k++)
                tile.face(
                  [last[k], last[(k + 1) % 6], ring[(k + 1) % 6], ring[k]],
                  0x89776a,
                  tone * (0.89 + 0.19 * Math.sin(k + layer)),
                  scenerySurface.ROCK,
                );
            last = ring;
          }
          if (!loose && j % 2 === 0) {
            // A broken ledge on the sunward face, with tufts in the joints.
            const ledge = last[4];
            const rise = ledge[2] - 0.13;
            const lip: Point = [ledge[0], ledge[1] - 0.34, rise];
            tile.face([last[3], lip, last[5], ledge], 0xb09979, tone, scenerySurface.ROCK);
            tile.face([last[3], lip, last[5], [ledge[0], ledge[1] + 0.08, rise - 0.58]], 0x786352, tone, scenerySurface.ROCK);
            if (station % 6 === 0) tile.card(lip[0], lip[1] + 0.06, rise - 0.12, 1.22, 0.69, 0.6, 0);
          }
          tile.face([last[0], last[1], last[2], last[3]], 0xa6927a, tone, scenerySurface.ROCK);
          tile.face([last[3], last[4], last[5], last[0]], 0xa6927a, tone, scenerySurface.ROCK);
        }
      }
    }
  }
}

// Estimated dimensions of an early eighties three-box saloon. The entire shell is one obstacle.
function saloon(tile: Tile, station: number, left: number, paint: number) {
  const base = profile(station, left);
  tile.thing?.('car', station, left, base, 4.36, 1.66, 1.41);
  const panel = (x: number, side: number, height: number): Point => [station + x, left + side, base + height];
  const belt = [
    [-2.14, 0.77, 0.77],
    [-1.94, 0.83, 0.88],
    [-1.28, 0.83, 0.9],
    [1.02, 0.83, 0.86],
    [2.05, 0.78, 0.76],
    [2.14, 0.75, 0.69],
  ];
  for (let i = 1; i < belt.length; i++) {
    const [x, width, y] = belt[i - 1],
      [end, wide, top] = belt[i];
    tile.face([panel(x, -width, y), panel(end, -wide, top), panel(end, wide, top), panel(x, width, y)], paint, 1.08);
    for (const side of [-1, 1]) {
      tile.face(
        [panel(x, side * width, y), panel(end, side * wide, top), panel(end, side * wide, 0.31), panel(x, side * width, 0.31)],
        paint,
        0.78,
      );
      tile.beam(panel(x, side * width, y), panel(end, side * wide, top), 0.022, 0xc4c3af);
      tile.beam(panel(x, side * width, 0.48), panel(end, side * wide, 0.48), 0.033, 0x302b27);
    }
  }
  const roof = [
    [-1.31, 0.79, 0.89],
    [-0.72, 0.66, 1.37],
    [0.43, 0.64, 1.39],
    [1.04, 0.79, 0.85],
  ];
  for (let i = 1; i < roof.length; i++) {
    const [x, width, y] = roof[i - 1],
      [end, wide, top] = roof[i];
    tile.face([panel(x, -width, y), panel(end, -wide, top), panel(end, wide, top), panel(x, width, y)], i === 2 ? paint : 0x405357);
    for (const side of [-1, 1]) {
      const from = panel(x, side * width, y),
        to = panel(end, side * wide, top);
      tile.face([from, to, panel(end, 0.79 * side, 0.85), panel(x, 0.79 * side, 0.85)], 0x293737);
      tile.beam(from, to, i === 1 ? 0.14 : 0.078, paint);
      if (i === 2) tile.beam(panel(-0.23, side * 0.66, 1.38), panel(-0.23, side * 0.8, 0.86), 0.063, 0x302a24);
    }
  }
  for (const side of [-1, 1]) {
    for (const door of [-0.49, 0.54]) {
      tile.beam(panel(door, side * 0.835, 0.32), panel(door, side * 0.835, 0.866), 0.012, 0x271f1a);
      tile.box(station + door + 0.13, left + side * 0.844, base + 0.766, 0.154, 0.028, 0.034, 0xc9c5af);
    }
    const end = station + side * 2.14;
    tile.box(end, left, base + 0.746, 0.064, 1.49, 0.028, 0xb9b4a9);
    tile.box(end, left, base + 0.31, 0.043, 1.53, 0.265, paint);
    tile.box(end, left, base + 0.58, 0.062, 1.53, 0.187, 0x282623);
    tile.box(end + side * 0.04, left, base + 0.347, 0.14, 1.66, 0.119, 0xb6aea0);
    tile.box(end + side * 0.074, left, base + 0.49, 0.023, 0.41, 0.14, 0x191917);
    for (const across of [-1, 1]) {
      tile.box(end + side * 0.04, left + across * 0.566, base + 0.6, 0.074, 0.357, 0.15, side < 0 ? 0x932e1c : 0xe8dfbb);
      tile.box(end + side * 0.046, left + across * 0.714, base + 0.6, 0.08, 0.064, 0.15, 0xe39236);
      tile.box(end + side * 0.093, left + across * 0.46, base + 0.322, 0.069, 0.091, 0.181, 0x292622);
      const x = station + side * 1.31;
      for (let i = 0; i < 6; i++) ring(tile, x, left + across * (0.73 + i * 0.026), base + 0.303, 0.244, 0.136);
      for (let i = 0; i < 16; i++) {
        const angle = (i * Math.PI) / 8;
        const hub = (a: number): Point => [x + 0.17 * Math.cos(a), left + across * 0.866, base + 0.303 + 0.17 * Math.sin(a)];
        const centre: Point = [x, left + across * 0.897, base + 0.303];
        const lip = (a: number): Point => [x + 0.327 * Math.cos(a), left + across * 0.846, base + 0.303 + 0.327 * Math.sin(a)];
        if (i < 8) tile.beam(lip(angle), lip(angle + Math.PI / 8), 0.028, paint);
        tile.face([centre, hub(angle), hub(angle + Math.PI / 8), centre], 0xaea89b, 0.69 + 0.26 * Math.sin(angle));
      }
    }
  }
  tile.shadow(station, left, 1.04, 1.65, 4.2);
}

function square(tile: Tile) {
  for (const offset of [-14, -7, 0, 7, 14]) {
    const x = 4237.5 + offset;
    if (offset) tree(tile, x, 21, true);
    const height = offset ? 3.94 : 4.95;
    tile.box(x, 29, 0, 7, 5, height, offset ? 0xd1ae82 : 0xf1ddba);
    tile.box(x, 29, height, 7, 5.44, 0.19, 0xe6d9be);
    for (const window of [-2, 0, 2]) {
      const sill = window ? 1.07 : 0.13;
      tile.box(x + window, 26.48, sill, 1.24, 0.07, 3 - sill, 0x36443f);
      tile.box(x + window, 26.44, 3, 1.51, 0.17, 0.12, 0xf0e3c9);
    }
  }
  tile.box(4237.5, 16, -0.08, 37.4, 21, 0.22, 0xb8a886);
  for (const side of [-1, 1]) {
    tile.box(4237.5 + side * 9, 16, 0.14, 14.6, 17.4, 0.092, 0x74763b);
    for (const offset of [5, 13]) tree(tile, 4237.5 + side * offset, 8.4, true);
  }
  for (let i = 0; i < 4; i++) tile.box(4237.5, 13, 0.14 + 0.19 * i, 4 - i * 0.55, 4 - i * 0.55, 0.19, 0xbeb59f);
  tile.box(4237.5, 13, 0.9, 1.34, 1.34, 2.13, 0xe2d4b9);
  tile.box(4237.5, 12.31, 1.5, 0.86, 0.065, 0.59, 0x4a4032);
  tile.box(4237.5, 13, 3.03, 1.58, 1.58, 0.22, 0xc1b095);
  const edge = (i: number, radius: number, y: number): Point => [
    4237.5 + Math.cos((i * Math.PI) / 2 + 0.785) * radius,
    13 + Math.sin((i * Math.PI) / 2 + 0.785) * radius,
    y,
  ];
  for (let i = 0; i < 4; i++) {
    tile.face(
      [edge(i, 0.69, 3.25), edge(i + 1, 0.69, 3.25), edge(i + 1, 0.37, 6.6), edge(i, 0.37, 6.6)],
      0xe3d6bc,
      0.72 + 0.11 * i,
    );
    tile.face([edge(i, 0.37, 6.6), edge(i + 1, 0.37, 6.6), edge(i, 0, 7.17), edge(i, 0, 7.17)], 0xb9a995);
  }
  tile.thing?.('wall', 4237.5, 13, 0.14, 1.44, 1.44, 7);
}

export function village(tile: Tile) {
  const random = tile.random;
  for (const side of [-1, 1]) {
    for (let i = 0; i < 8; i++) {
      const station = tile.begin + 6.25 + i * 12.5;
      const height = 3.6 + random() * 1.55;
      const color = [0xd6b693, 0xe6dbc3, 0xba835f, 0x9aa999, 0xc8c1aa, 0xdaa456][Math.floor(random() * 6)];
      const wood = [0x254a43, 0x362b23, 0x593329][i % 3];
      if (i === 7) continue;
      if (side === 1 && station > 4218 && station < 4256) continue;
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
        } else if (i === 2 || i === 5) {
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
      if (i === 2 || i === 5) {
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
  tile.part?.('wires', station, -8, 16);
  for (let i = -8; i < 8; i++) tile.beam(cable(i), cable(i + 1), 0.034, 0x2d2b25);
  tile.box(station, 0, 5.52, 0.61, 0.61, 0.09, 0x37413d);
  tile.box(station, 0, 5.34, 0.32, 0.32, 0.18, 0xf6e3b8);
  tile.part?.();
  for (const side of [-1, 1]) {
    tile.part?.('pole', station, side * 8);
    tile.box(station, side * 8, 0, 0.135, 0.135, 6.73, 0x544c3e);
    tile.part?.();
  }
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
    if (tile.begin === 4000) saloon(tile, 4093, -5.52, 0x8d4a31);
    if (tile.begin === 4200) {
      square(tile);
      saloon(tile, 4293, 5.54, 0xcdbb8b);
    }
  }
  if (tile.begin === 3500) {
    tile.box(3575, 0, -2.2, 39, 62, 0.12, 0x52706d);
    tile.box(3575, 0, -0.65, 50, 10, 0.55, 0x8c8775);
    for (const side of [-1, 1]) {
      tile.thing?.('wall', 3575, 4.45 * side, 0, 50, 0.53, 1.19);
      tile.box(3575, 4.45 * side, 0, 50, 0.53, 0.29, 0xc9bba6);
      tile.box(3575, 4.45 * side, 0.96, 50, 0.42, 0.23, 0xd9cdb5);
      for (let joint = 3555; joint < 3600; joint += 10) {
        tile.box(joint, 4.45 * side, 0.959, 0.033, 0.426, 0.232, 0x695f54);
        tile.box(joint, 4.45 * side, 0.01, 0.033, 0.536, 0.28, 0x786e5c);
      }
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
      tile.part?.('sign', 3919, side * 5);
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
      tile.rod([3919, side * 5, 3.04], [3919, side * 5, 3.49], 0.056, 0x585454);
      for (let i = 0; i < 6; i++)
        tile.rod([3919, side * 5, 3.15 + i * 0.042], [3919, side * 5, 3.195 + i * 0.042], 0.158 - i * 0.017, 0x534e46);
      tile.part?.();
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
    for (const side of [-1, 1]) for (const end of [-1, 1]) tile.box(1167 + side * 1.5, 80 + end * 1.5, -0.2, 0.4, 0.4, 12, 0xb1aca0);
    tile.box(1167, 80, 11.6, 5, 5, 3.6, 0xada694);
  }
  if (tile.begin === 600) {
    tile.thing?.('wall', 662, -19, -0.2, 3.6, 3.6, 13);
    for (const side of [-1, 1])
      for (const end of [-1, 1]) {
        tile.beam([662 + side * 1.8, -19 + end * 1.8, -0.2], [662 + side * 0.32, -19 + end * 0.32, 13], 0.145, 0x625d50);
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
      tile.face([blade(0.46, 0), blade(2.6, 0), blade(2.6, 0.22), blade(0.46, 0.09)], 0xc1bfb4, 0.7 + 0.4 * Math.cos(angle));
    }
    for (let i = 0; i < 48; i++) {
      const angle = (i * Math.PI) / 24;
      for (const [station, left, radius, height] of [
        [673, -21, 6, 1.36],
        [767, 28, 6, 17],
        [783, 28, 6, 17],
      ]) {
        if (!i) tile.thing?.('wall', station, left, -0.2, radius * 2, radius * 2, height);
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
    tile.part?.('sign', station, -5.3);
    tile.box(station, -5.3, base - 0.3, 0.1, 0.11, 2.52, 0x898880);
    tile.card(station - 0.08, -5.3, base + 1.1, -0.91, 1.07, Math.PI / 2, station < 1000 ? 9 : 10);
    tile.part?.();
  }
  if (tile.begin === 200 || tile.begin === 1100)
    for (let i = 0; i < 22; i++) {
      const station = tile.begin + tile.random() * 94,
        left = 16 + tile.random() * 35;
      tile.animal?.(station, left, i);
      tile.thing?.('cow', station, left, profile(station, left), 1.88, 0.82, i % 7 === 2 ? 0.89 : 1.39, cattleAngle(i));
    }
}

export function cattleAngle(index: number) {
  return Math.sin(index * 74) * 1.68;
}

// Oriented boxes grouped by five metres of road. Share geometry, keep broken objects local to each car.
export interface Obstacle {
  name: string;
  kind: Kind;
  station: number;
  left: number;
  x: number;
  z: number;
  bottom: number;
  top: number;
  sine: number;
  cosine: number;
  width: number;
  depth: number;
  /** Metres of its foot, if that isn't on the ground beside the road. */
  foot?: number;
  /** The names of the two posts between which wires hang, if those don't tell it themselves. */
  posts?: [string, string];
}
const bins: Obstacle[][] = [];
/** Things between two posts go by the name of the first one, so that `from` is where that stands. */
function thing(kind: Kind, station: number, left: number, base: number, depth: number, width: number, height: number, turn = 0, from = station) {
  if (Math.abs(left) > 54 + width / 2) return;
  const point = position(station, left);
  const item = {
    name: nameOf(kind, from, left),
    kind,
    station,
    left,
    x: point.x,
    z: point.z,
    bottom: base,
    top: base + height,
    sine: Math.sin(point.heading + turn),
    cosine: Math.cos(point.heading + turn),
    width: width / 2,
    depth: depth / 2,
  };
  const reach = depth / 2 + 8;
  for (let i = Math.floor((station - reach) / 5); i <= Math.floor((station + reach) / 5); i++)
    bins[(i + bins.length) % bins.length].push(item);
}
function ignore() {}
export function nearby(station: number) {
  if (!bins.length) {
    for (let i = 0; i < length; i += 5) bins.push([]);
    for (let begin = 0; begin < length; begin += 100) {
      let drawn: Kind | undefined;
      const tile: Tile = {
        part(kind, _station, _left, span) {
          drawn = span ? undefined : kind;
        },
        begin,
        phone: true,
        random: randomSource(1729 + begin),
        trees: [],
        thing,
        face: ignore,
        shadow: ignore,
        card: ignore,
        rod: ignore,
        box(distance, left, base, depth, width, height) {
          // The continuous parapet already includes its individual supports.
          if (distance >= bridge[0] && distance <= bridge[1] && Math.abs(left) === 4.45) return;
          if (height < 0.32 || base > profile(distance, left) + 1.4 || Math.abs(left) < 4) return;
          thing(drawn ?? 'wall', distance, left, base, depth, width, height);
        },
        beam(from, _to, width) {
          if (from[0] % 5 === 2.5 && Math.abs(from[1]) === 13 && width === 0.014 && from[2] < profile(from[0], from[1]) + 0.5)
            thing('wires', from[0] + 2.5, from[1], from[2], 5, width, 0.7, 0, from[0]);
        },
      };
      fences(tile);
      countryside(tile);
      landmarks(tile);
    }
  }
  return bins[Math.floor(station / 5)];
}
