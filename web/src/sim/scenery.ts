// The same seeded layout feeds the drawing tile and a collision index. All scenery dimensions are estimates in metres.
import { bridge, crossings, ford, profile, position, length, village as town } from './road';
import { landAt } from './land';
import { corners, nearest, offset, streets, wrap } from './land/alignment';
import groves from './land/groves.json' with { type: 'json' };
import { foundations, insideCorner, rearHouses } from './land/delegation';
import { atCorner, exits } from './land/corners';
import { flowers, plants, type Plant } from './land/flowers';
import { farms } from './land/farms';
import { gate, roadsides } from './land/roadsides';
import { village } from './land/town';
import { approach, buildable, crossings as sideStreets, opening, portalFrame, postAt, property } from './land/streets';
import { type Kind, nameOf } from './wreck';

// Surface codes shared with the drawing tile. The collision index ignores them.
export const scenerySurface = {
  RAIL: 1.25, LEAF: 3, ROCK: 4, TIMBER: 11, BANK: 12, TIN: 13, TILES: 14, ENAMEL: 15, WINDOW: 16, LAMP: 17, CHROME: 18,
  TYRE: 19, BRICK: 20, PLASTER: 21, SHRUB: 22, SHEET: 23, HERB: 24,
};

export type Point = [number, number, number];
export interface Tile {
  begin: number;
  phone: boolean;
  random: () => number;
  trees: { name?: string; x: number; y: number; z: number; height: number; variety: number; angle: number; town?: boolean }[];
  face(points: Point[], color: number, brightness?: number, kind?: number, card?: number): void;
  box(...values: number[]): void;
  rod(from: Point, to: Point, radius: number, color: number): void;
  beam(from: Point, to: Point, width: number, color: number): void;
  card(...values: number[]): void;
  shadow(...values: number[]): void;
  animal?(station: number, left: number, index: number, size: number, breed: number): void;
  /** What is drawn from now on belongs to the thing of that name, which stands at `station` and `left`, and reaches from there over a span of so many metres. */
  part?(kind?: Kind, station?: number, left?: number, span?: number, attachment?: number): void;
  /** Something that a car can run into: metres along the road, across it and up. Trees and poles are as thick as `depth`. */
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
    size?: number,
  ): void;
}

export function randomSource(seed: number) {
  return () => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  };
}
export function treeSpread(angle: number) {
  return 1 + .16 * Math.sin(angle * 7);
}

const gums = [4, 5, 6, 7, 10, 11, 12, 13];
const mapped: number[][][] = Array.from({ length: Math.ceil(length / 100) }, () => []);
for (const tree of groves.trees) mapped[Math.floor(tree[0] / 100)].push(tree);

export function within(tile: Tile, station: number) {
  return station >= tile.begin && station < tile.begin + 100 && station < length;
}
export function junction(station: number, distance: number) {
  return corners.some(x => Math.abs(x - station) < distance + 17) ||
    streets.some(x => Math.abs(x - station) < distance);
}

/**
 * Where cattle graze, on which side, how many and of which breeds: black Angus 0, careta 1, red Angus 2,
 * Hereford 3, pied red 4, Holando 5. Behind these fences the survey has pasture or stubble (land.ts).
 */
const herds: [number, -1 | 1, number, number[]][] = [
  [1500, -1, 13, [0, 0, 1, 0, 0, 0, 1]], [2900, 1, 12, [3, 3, 1, 3, 3]], [5500, 1, 22, [2, 0, 2, 1, 2, 0]],
  [9900, -1, 16, [5, 5, 5, 4, 5, 5]], [12600, -1, 9, [0, 2, 0, 0, 3]],
];

// The tree and cattle lists are light enough to keep for the horizon and for collisions.
export function planting(tile: Tile) {
  const random = randomSource(19231 + tile.begin);
  function tree(station: number, left: number, height: number, variety: number) {
    const entry = approach(station, left);
    if (entry && (!entry.drive || Math.abs(left) < 18)) {
      const side = Math.abs(left);
      const corner = exits.has(entry.centre) ? atCorner(entry.centre, station, side, position(station, left)) : undefined;
      const across = Math.abs(station - entry.centre);
      if ((corner?.across ?? across) < opening(entry, side) + .6 || (corner && side < 27 && across < 3.6)) return;
    }
    if (insideCorner(station, left)) return;
    if (left < 0 && left > -9 && Math.abs(station - 6058) < 3.8) return;
    // The station forecourt is covered by a canopy over both pumps.
    if (left < 0 && left > -13 && Math.abs(station - 6206.25) < 6) left = -26;
    const base = profile(station, left) - .13;
    const point = position(station, left);
    const kind = height < 4 ? 'bush' : 'tree';
    const angle = random() * 6.28;
    // The taper in tools/world/trees.py at bumper height, about .63 m above the buried root.
    const diameter = height * .0328 * (.94 + .64 * Math.exp(-.63 * 2.8)) * treeSpread(angle);
    // Keep the three sparsest gums in the shelter belts beyond the fence.
    if (Math.abs(left) < 19 && (variety === 5 || variety === 7 || variety === 12))
      variety = angle < 2 ? 6 : angle < 4 ? 13 : 10;
    tile.trees.push({ name: nameOf(kind, station, left), x: point.x, y: base, z: point.z, height, variety, angle,
      town: station > town[0] && station < town[1] });
    tile.thing?.(kind, station, left, base, diameter, diameter, height);
    if (Math.abs(left) < 25) {
      tile.shadow(station, left, height * .63, height * .035);
      for (let i = 0; i < 4; i++)
        tile.shadow(station + random() * 4 - 2, left, height * (.51 + .43 * random()), .36, 3.3, .25);
    }
  }
  for (const [station, offset, water] of mapped[tile.begin / 100]) {
    const d = wrap(station + random() * 5 - 2);
    const left = offset + random() * 4 - 2;
    const height = 6 + random() * (water ? 10 : 14);
    tree(d, left, height, water ? (random() < .68 ? 1 : 2) : gums[Math.floor(random() * 8)]);
  }
  if (tile.begin + 100 > town[0] && tile.begin < town[1]) {
    for (const [s, , left, right] of sideStreets) {
      if (!within(tile, s)) continue;
      const arms = exits.get(s);
      if (arms) {
        const plant = randomSource(s * 34219);
        for (const arm of arms) {
          for (let i = 0; i < 9; i++) for (const side of [-1, 1]) {
            if (plant() < .32) continue;
            const d = 19 + i * 9 + plant() * 4.1, across = side * (5.67 + 2.1 * plant());
            const x = arm.x + d * arm.dx - across * arm.dz, z = arm.z + d * arm.dz + across * arm.dx;
            const station = nearest(x, z);
            tree(station, offset(x, z, station), 5.81 + plant() * 6.9, s === 7771 ? 9 : plant() < .65 ? 0 : 3);
          }
        }
        continue;
      }
      for (const side of [-1, 1]) {
        if (!(side > 0 ? left : right)) continue;
        const plant = randomSource(s * 34219 + side);
        for (let d = 11; d < 117; d += 12) for (const sign of [-1, 1]) {
          if (plant() < .29) continue;
          const height = 4.9 + 6.1 * plant();
          tree(s + sign * (5.21 + plant() * .72), side * (d + plant() * 6.9), height, plant() < .78 ? 0 : 3);
        }
      }
    }
    for (let s = tile.begin + 6.25; within(tile, s); s += 12.5) for (const side of [-1, 1]) {
      if (!buildable(s, side)) continue;
      const { empty, seed } = property(s, side);
      const plant = randomSource(seed ^ 67291);
      if (plant() < .73) tree(s + 4.67, side * 23.33, 5.4 + plant() * 4.3, plant() < .42 ? 8 : 2);
      if (empty) {
        tree(s - 4.42, side * 13.88, 4.2 + plant() * 2.9, plant() < .64 ? 2 : 0);
        if (plant() < .51) tree(s - 5.79, side * 25.7, 8 + plant() * 5.9, 9);
      }
    }
  }
  for (let station = tile.begin; within(tile, station); station++) {
    if (station > town[0] && station < town[1]) {
      if (station % 7 === 0 && corners.some(s => Math.abs(s - station) < 23)) {
        for (const side of [-1, 1]) {
          const inside = side * (position(station + 1).heading - position(station).heading);
          if (inside < .016 && !(station > 7720 && station < 7800 && side < 0))
            tree(station, side * (14 + random() * 9), 8 + random() * 7, random() < .6 ? 3 : 0);
        }
      }
      if (station % 8 === 3 && station > 6351 && station < 6422) {
        for (const left of [-13, -26, -41]) tree(station, left - random() * 2, 8 + random() * 7, random() < .65 ? 3 : 0);
      }
      if (station % 13 === 0 && !junction(station, 8))
        for (const side of [-1, 1]) if (random() < (station < 6670 ? .89 : .56))
          tree(station, side * (5.2 + random() * .72), 5.2 + random() * 5.2, random() < .77 ? 0 : 3);
      continue;
    }
    if (station % 3 === 0) {
      const side = (station > 415 && station < 506) || (station > 3988 && station < 4077) ||
        (station > 11970 && station < 12105) ? 1 : (station > 1790 && station < 1912) ||
        (station > 4442 && station < 4587) || (station > 12450 && station < 12568) ? -1 : 0;
      if (side && random() > .13) {
        const margin = side === 1 ? landAt(station).left : landAt(station).right;
        const left = side * (margin.shoulder + 3.7 + random() * 1.67);
        tree(station, left, 2.43 + random() * 2.14, random() < .72 ? 3 : 0);
        tree(station + .9, left + side * 1.3, 1.63 + random() * 1.41, 2);
      }
    }
    if (station % 27 === 5 && (station > 4460 && station < 4910 || station > 10900 && station < 11304))
      tree(station, 16 + random() * 8, 2 + random() * 1.89, 2);
    if (station === 100) tree(station, 12, 14, 5);
    if (station % 7) continue;
    for (const sign of [-1, 1]) {
      const side = sign > 0 ? landAt(station).left : landAt(station).right;
      if (sign < 0 && station > 1060 && station < 1158) continue;
      if (!side.fence || side.verge === 'bare') continue;
      const windbreak = sign > 0 ? (station > 328 && station < 466) || (station > 4680 && station < 4825)
        : (station > 1164 && station < 1296) || (station > 5110 && station < 5370) || (station > 9930 && station < 10064);
      const stream = Math.abs(station - 205) < 130 || Math.abs(station - 14316) < 140;
      if (random() > (windbreak ? .93 : stream ? .65 : side.field === 'woods' ? .28 : .036)) continue;
      const offset = windbreak ? side.fence + 1.5 + random() : side.shoulder + 1.4 + random() * 5;
      const height = stream ? 6 + random() * 8 : windbreak ? 14 + random() * 6 : 5 + random() * 12;
      const variety = stream ? 1 : windbreak && station > 5000 ? 8 + Number(random() < .5) : gums[Math.floor(random() * 8)];
      tree(station + random() * 2, sign * offset, height, variety);
      if (random() < .42) tree(station + 2, sign * (offset + 1.5), 1.3 + random() * 2, 2);
    }
  }
  const adults: { x: number; z: number }[] = [];
  function cow(station: number, left: number, index: number, breed: number) {
    const here = position(station, left);
    const down = index % 7 === 2;
    const fixed = index === 6 || index === 4;
    let size = fixed ? 1 : 0.96 + 0.07 * Math.sin(station * 3.7);
    // A calf stands beside a grown animal. Both the coat and the mass follow this estimate.
    if (!fixed && !down && adults.some(({ x, z }) => Math.hypot(x - here.x, z - here.z) < 3.8)) size *= 0.69;
    if (!down && size > 0.8) adults.push(here);
    tile.animal?.(station, left, index, size, breed);
    tile.thing?.('cow', station, left, profile(station, left), 1.88 * size, .82 * size, (down ? .89 : 1.39) * size, cattleAngle(index), station, size);
  }
  for (const [begin, sign, count, breeds] of herds)
    if (begin === tile.begin) for (let i = 0; i < count; i++) {
      const station = begin + 3 + random() * 92;
      const side = sign > 0 ? landAt(station).left : landAt(station).right;
      cow(station, sign * (side.fence + 3 + random() * 22), i, breeds[i % breeds.length]);
    }
  if (within(tile, 12667)) cow(12667, -5.1, 0, 0);
}

/** Estimated heights of the six wires above the ground at the posts, in metres. */
export const WIRES = [.25, .41, .57, .74, .95, 1.17];

export function fences(tile: Tile) {
  for (const sign of [-1, 1]) {
    const fence = (station: number) => (sign > 0 ? landAt(station).left : landAt(station).right).fence;
    for (let i = tile.begin; i < tile.begin + 100; i += 10) {
      const station = postAt(i, sign), next = postAt(i + 10, sign);
      if (!within(tile, station) || !fence(station)) continue;
      const left = sign * fence(station), end = sign * fence(next);
      const base = profile(station, left) - .06;
      if (gate(tile, i, station, left, next, end)) continue;
      tile.part?.('post', station, left);
      tile.box(station, left, base, .125, .13, 1.36, 0x77624c, scenerySurface.TIMBER);
      const joined = end && Math.abs(end - left) <= 1 && !(sign < 0 && i === 12660);
      if (joined && (i % 120 === 0 || !fence(station - 10)))
        tile.beam([station, left, base + 1.1], [station + 2.67, left, profile(station + 2.67, left)], .091, 0x76604b);
      tile.part?.();
      if (!joined) continue;
      const other = profile(next, end) - .06;
      const span = next - station;
      tile.part?.('wires', station, left, span);
      tile.thing?.('wires', station + span / 2, left, (base + other) / 2 + .06 + WIRES[0], span, .014,
        WIRES.at(-1)! - WIRES[0], 0, station);
      const point = (t: number, rise: number): Point =>
        [station + t * span, left + t * (end - left), base + .06 + t * (other - base) + rise - .18 * t * (1 - t)];
      for (const t of [.25, .5, .75]) tile.beam(point(t, .2), point(t, 1.23), .037, 0x746659);
      for (const rise of WIRES) {
        tile.beam(point(0, rise), point(.5, rise), .012, 0x514737);
        tile.beam(point(.5, rise), point(1, rise), .012, 0x514737);
      }
      // A barbed strand at the top of the stock paddocks.
      if (!tile.phone && herds.some(([begin, side]) => side === sign && Math.abs(station - begin - 50) < 94)) {
        const top = WIRES.at(-1)!;
        for (let at = .18; at < span; at += .24) {
          const t = at / span, delta = .022 / span;
          tile.beam(point(t - delta, top - .025), point(t + delta, top + .025), .008, 0x423938);
          tile.beam(point(t - delta, top + .025), point(t + delta, top - .025), .008, 0x423938);
        }
      }
      tile.part?.();
    }
  }
}

// One seed chooses where a colony grows, another draws the plants. Neither the phone's
// lighter sprays nor the tile worker's level of detail can move a root in the collision index.
export function countryside(tile: Tile, grass?: Tile) {
  const varieties: Plant[] = ['oat', 'thistle', 'echium', 'mustard'];
  const used = new Set<string>();
  const patch: { station: number; left: number; height: number; kind: Plant; seed: number }[] = [];
  for (const side of [-1, 1]) {
    const random = randomSource(Math.imul(tile.begin + 193 * side, 37391));
    const count = 2 + Math.floor(8 * random() ** 1.25);
    for (let i = 0; i < count; i++) {
      const centre = tile.begin + random() * Math.min(100, length - tile.begin);
      const land = landAt(centre);
      const margin = side > 0 ? land.left : land.right;
      if (!margin.fence || margin.verge === 'bare') continue;
      const cut = margin.verge === 'mown' || margin.verge === 'grazed';
      const damp = land.damp > .51;
      const spot = random();
      const wire = (cut && spot < .79) || spot < .21;
      const ditch = !wire && margin.ditch > 0 && (spot < .55 || damp);
      const width = wire ? .51 : ditch ? .83 : .58 + 2.1 * random();
      const offset = wire ? margin.fence - .34 : ditch ? margin.ditch :
        margin.shoulder + 1.36 + random() ** 1.55 * (margin.fence - margin.shoulder - 1.89);
      const reach = 1.1 + 9 * random() ** 2;
      const crowd = margin.verge === 'weeds' || damp ? 1.6 : cut ? .53 : 1;
      const roots = Math.ceil((2 + (4 + reach * 2.4) * random()) * crowd);
      const district = Math.floor((centre + 37 * side) / 271);
      const dominant = Math.floor(randomSource(Math.imul(district + side * 71, 31597))() * 4);
      const species = damp && ditch ? 'plume' : varieties[random() < .72 ? dominant : Math.floor(random() * 4)];
      const vigour = (.79 + .41 * random()) * (cut ? .76 : 1);
      const seed = Math.floor(random() * 4294967296);
      for (let j = 0; j < roots; j++) {
        const station = centre + reach * (random() + random() - 1);
        const distance = offset + width * (random() + random() - 1) + .31 * Math.sin(station * .98);
        if (!within(tile, station)) continue;
        const section = landAt(station);
        const bank = side > 0 ? section.left : section.right;
        if (bank.verge === 'bare' || distance > bank.fence - .08 || distance < bank.shoulder + .68) continue;
        const left = side * distance;
        const name = nameOf('tuft', station, left);
        if (used.has(name)) continue;
        used.add(name);
        const kind = random() < .13 ? 'oat' : species;
        const height = plants[kind].height * vigour * (.55 + .55 * random());
        patch.push({ station, left, height, kind, seed: seed + j * 1531 });
      }
    }
  }
  // Keep neighbouring plants together so the renderer only submits the part within sight.
  for (const { station, left, height, kind, seed } of patch.sort((a, b) => a.station - b.station)) {
    const base = profile(station, left);
    const { span } = plants[kind];
    tile.thing?.('tuft', station, left, base, span, span, height);
    if (!grass) continue;
    grass.part?.('tuft', station, left);
    const draw = randomSource(seed);
    grass.card(station, left, base - .055, span * 1.5, Math.min(.48, height * .44), draw() * Math.PI, 0, .94);
    flowers(grass, [station, left, base], height, kind, draw);
    grass.part?.();
  }
}

export function landmarks(tile: Tile) {
  roadsides(tile);
  farms(tile);
  if (tile.begin < town[1] && tile.begin + 100 > town[0]) village(tile);
  if (within(tile, 6040)) tile.thing?.('wall', 6040, -27, profile(6040, -27), 35, 9, 5);
  if (within(tile, 6389)) {
    tile.thing?.('wall', 6389, -23, profile(6389, -23), 5, 5, 1);
    for (const station of [6362, 6381, 6402, 6418])
      tile.thing?.('wall', station, -9, profile(station, -9), 2, .61, 1);
  }
  if (within(tile, 6448)) foundations(tile);
  if (within(tile, portalFrame.station) && tile.thing) {
    // Project each straight wing, pillar and the iron gate back from the
    // building axes. A single box on the bend reached into the crossing.
    const { x, z, heading, station, left } = portalFrame;
    const sin = Math.sin(heading), cos = Math.cos(heading);
    const base = profile(station, left);
    const wall = (along: number, across: number, depth: number, width: number, height: number) => {
      const west = x + along * sin + across * cos, north = z + along * cos - across * sin;
      const s = nearest(west, north);
      tile.thing?.('wall', s, offset(west, north, s), base - 1, depth, width, height + 1, heading - position(s).heading);
    };
    for (const sign of [-1, 1]) {
      wall(sign * 8.2, -1.7, 13.7, 4.6, 5.1);
      wall(sign * 3, 1.1, 3.14, 1.9, 4.84);
    }
    wall(0, .6, 2.84, .12, 3.5);
  }
  if (tile.thing) for (const { station, left, heading, y, height } of rearHouses(tile)) {
    tile.thing('wall', station, left, y - 1, 11, 10, height + 1, heading - position(station).heading);
  }
  if (within(tile, bridge[0])) {
    for (let station = bridge[0]; station < bridge[1]; station += 3) {
      const base = profile(station + 1.5, 4.45);
      tile.box(station + 1.5, 0, base - .67, 3.02, 9.5, .56, 0x938f83);
      for (const sign of [-1, 1]) {
        const left = sign * 4.45;
        tile.thing?.('wall', station + 1.5, left, base, 3, .53, 1.19);
        tile.box(station + 1.5, left, base, 3, .53, .29, 0xc9bba6);
        tile.box(station + 1.5, left, base + .96, 3, .42, .23, 0xd9cdb5);
        tile.box(station, left, base, .32, .4, 1.09, 0xada997);
      }
    }
    tile.box(209, 0, profile(209, 0) - 2.93, 29, 42, .13, 0x52706d);
  }
  for (const station of crossings) {
    if (!within(tile, station)) continue;
    for (const side of [-1, 1]) {
      const x = station + side * 5.8, z = side * 5.2, base = profile(x, z);
      tile.part?.('sign', x, z);
      tile.box(x, z, base, .12, .12, 3.1, 0xdddace);
      for (const direction of [-1, 1]) {
        const board = (span: number, width: number, offset: number, color: number) => {
          const corner = (a: number, b: number): Point => [
            x + side * offset, z + a * span - b * width * direction * .62,
            base + 2.6 + direction * a * span * .62 + b * width,
          ];
          tile.face([corner(-1, -1), corner(1, -1), corner(1, 1), corner(-1, 1)], color);
        };
        board(.95, .109, .11, 0xbf392a);
        board(.79, .071, .12, 0xfff8ef);
      }
      tile.part?.();
    }
  }
  for (const station of [131, 874, 1855, 2597, 4612, 5463, 5652, 9686, ford[0] - 60, 15072]) {
    if (!within(tile, station)) continue;
    const wide = station === 131 || station === 874 || station === 5652 || station === 15072 || station === ford[0] - 60;
    const base = profile(station, -5.3);
    tile.part?.('sign', station, -5.3);
    tile.box(station, -5.3, base - .3, .1, .11, 2.52, 0x898880);
    tile.card(station - .08, -5.3, base + 1.1, wide ? -2.38 : -.91, wide ? .63 : 1.07, Math.PI / 2, station === 131 || station === 874 ? 17 : station === ford[0] - 60 ? 22 : station === 5652 || station === 15072 ? 23 : 30);
    tile.part?.();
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
  foot?: number;
  size?: number;
  posts?: [string, string];
  /** How high the ground is at both of them. */
  feet?: [number, number];
}
const bins: Obstacle[][] = Array.from({ length: length / 5 }, () => []);
const built = new Uint8Array(Math.ceil(length / 100));
function thing(kind: Kind, station: number, left: number, base: number, depth: number, width: number, height: number, turn = 0, from = station, size?: number) {
  // The mapped village lots reach 190 m on either side, well beyond
  // the farm fences which usually limit the collision index.
  const limit = station >= 5800 && station < 9400 ? 190 : 54;
  if (Math.abs(left) > limit + width / 2) return;
  const point = position(station, left);
  const item: Obstacle = {
    name: nameOf(kind, from, left),
    size,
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
  // The boundary can wander across the road reserve. Join the actual posts, even across the end of the loop.
  if (kind === 'wires' || kind === 'gate') {
    const next = wrap(from + depth);
    const end = left > 0 ? landAt(next).left.fence : -landAt(next).right.fence;
    const a = position(from, left), b = position(next, end);
    const span = Math.hypot(b.x - a.x, b.z - a.z);
    item.posts = [nameOf('post', from, left), nameOf('post', next, end)];
    item.x = (a.x + b.x) / 2;
    item.z = (a.z + b.z) / 2;
    item.sine = (b.x - a.x) / span;
    item.cosine = (b.z - a.z) / span;
    item.depth = span / 2;
    item.feet = [profile(from, left), profile(next, end)];
    item.foot = (item.feet[0] + item.feet[1]) / 2;
  }
  const reach = depth / 2 + 8;
  for (let i = Math.floor((station - reach) / 5); i <= Math.floor((station + reach) / 5); i++)
    bins[(i + bins.length) % bins.length].push(item);
}
function ignore() {}
function index(begin: number) {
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
      // A parked vehicle has one moving body, including its cab and wheels.
      if (drawn === 'car') return;
      // The continuous parapet already includes its individual supports.
      if (distance >= bridge[0] && distance <= bridge[1] && Math.abs(left) === 4.45) return;
      if (height < 0.32 || base > profile(distance, left) + 1.4 || Math.abs(left) < 3.95) return;
      thing(drawn ?? 'wall', distance, left, base, depth, width, height);
    },
    beam: ignore,
  };
  planting(tile);
  fences(tile);
  countryside(tile);
  landmarks(tile);
}

// Leave room for objects spanning a tile boundary, including the short final tile.
let last = -1;
export function nearby(station: number) {
  const local = wrap(station);
  const tile = Math.floor(local / 100);
  if (tile !== last) {
    for (let offset = -2; offset <= 2; offset++) {
      const i = (tile + offset + built.length) % built.length;
      if (built[i]) continue;
      index(i * 100);
      built[i] = 1;
    }
    last = tile;
  }
  return bins[Math.floor(local / 5)];
}
