// The same seeded layout feeds the drawing tile and a collision index. All scenery dimensions are estimates in metres.
import { bridge, crossings, ford, profile, position, length, village as town } from './road';
import { landAt } from './land';
import { corners, streets, wrap } from './land/alignment';
import groves from './land/groves.json' with { type: 'json' };
import { flowers } from './land/flowers';
import { farms } from './land/farms';
import { gate, roadsides } from './land/roadsides';
import { village } from './land/town';
import { type Kind, nameOf } from './wreck';

// Surface codes shared with the drawing tile. The collision index ignores them.
export const scenerySurface = { RAIL: 1.25, ROCK: 4, TIMBER: 11, BANK: 12, TIN: 13, TILES: 14, ENAMEL: 15, WINDOW: 16, LAMP: 17, CHROME: 18, TYRE: 19 };

export type Point = [number, number, number];
export interface Tile {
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
  animal?(station: number, left: number, index: number, size: number): void;
  /** What is drawn from now on belongs to the thing of that name, which stands at `station` and `left`, and reaches from there over a span of so many metres. */
  part?(kind?: Kind, station?: number, left?: number, span?: number, attachment?: number | 'gate'): void;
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

// The tree and cattle lists are light enough to keep for the horizon and for collisions.
export function planting(tile: Tile) {
  const random = randomSource(19231 + tile.begin);
  function tree(station: number, left: number, height: number, variety: number) {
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
    tile.trees.push({ name: nameOf(kind, station, left), x: point.x, y: base, z: point.z, height, variety, angle });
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
  for (let station = tile.begin; within(tile, station); station++) {
    if (station > town[0] && station < town[1]) {
      if (station % 7 === 0 && junction(station, 6)) {
        for (const side of [-1, 1]) {
          const inside = side * (position(station + 1).heading - position(station).heading);
          if (inside < .016 && !(station > 7720 && station < 7800 && side < 0))
            tree(station, side * (14 + random() * 9), 8 + random() * 7, random() < .6 ? 3 : 0);
        }
      }
      if (station % 8 === 3 && station > 6351 && station < 6422) {
        for (const left of [-13, -26, -41]) tree(station, left - random() * 2, 8 + random() * 7, random() < .65 ? 3 : 0);
      }
      if (station % 9 === 6 && !junction(station, 11)) {
        for (const side of [-1, 1]) if (random() < .58)
          tree(station, side * (19 + random() * 7), 7 + random() * 7, random() < .5 ? 3 : 0);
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
  function cow(station: number, left: number, index: number) {
    const here = position(station, left);
    const down = index % 7 === 2;
    const fixed = index === 6 || index === 4;
    let size = fixed ? 1 : 0.96 + 0.07 * Math.sin(station * 3.7);
    // A calf stands beside a grown animal. Both the coat and the mass follow this estimate.
    if (!fixed && !down && adults.some(({ x, z }) => Math.hypot(x - here.x, z - here.z) < 3.8)) size *= 0.69;
    if (!down && size > 0.8) adults.push(here);
    tile.animal?.(station, left, index, size);
    tile.thing?.('cow', station, left, profile(station, left), 1.88 * size, .82 * size, (down ? .89 : 1.39) * size, cattleAngle(index), station, size);
  }
  for (const [begin, sign, count] of [[4000, -1, 13], [4600, 1, 22], [9900, 1, 16], [12700, -1, 9]])
    if (begin === tile.begin) for (let i = 0; i < count; i++) {
      const station = begin + 3 + random() * 92;
      const side = sign > 0 ? landAt(station).left : landAt(station).right;
      cow(station, sign * (side.fence + 3 + random() * 22), i);
    }
  if (within(tile, 12667)) cow(12667, -5.1, 0);
}

/** Estimated heights of the six wires above the ground at the posts, in metres. */
export const WIRES = [.25, .41, .57, .74, .95, 1.17];

export function fences(tile: Tile) {
  for (const sign of [-1, 1]) {
    const fence = (station: number) => (sign > 0 ? landAt(station).left : landAt(station).right).fence;
    const post = (station: number) => station + Math.sin(wrap(station) * .27 + sign) * .97 + 1;
    for (let i = tile.begin; i < tile.begin + 100; i += 10) {
      const station = post(i), next = post(i + 10);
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
      if (!tile.phone && (Math.abs(station - 4050) < 94 || Math.abs(station - 4650) < 117 ||
        Math.abs(station - 9950) < 98 || Math.abs(station - 12750) < 123)) {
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

export function countryside(tile: Tile, grass?: Tile) {
  for (let station = tile.begin; within(tile, station); station++) {
    if (station % 4 !== 1) continue;
    for (const side of [-1, 1]) {
      const random = randomSource(721 + station * 3 + side);
      const margin = side > 0 ? landAt(station).left : landAt(station).right;
      if (!margin.fence || margin.verge === 'bare') continue;
      const d = station + random(), left = side * (margin.shoulder + random() * 2);
      const base = profile(d, left);
      tile.thing?.('tuft', d, left, base, .3, .3, .6);
      grass?.part?.('tuft', d, left);
      if (grass) for (let j = 0; j < (tile.phone ? 4 : 15); j++) {
        const x = d + random() * 3, z = left + side * random() * 3;
        const size = margin.verge === 'weeds' ? .89 : margin.verge === 'grazed' ? .36 : .61;
        grass.card(x, z, profile(x, z) - .06, .52 + random() * .66, size * (.5 + random()), random() * Math.PI, 0, .89);
      }
      if (grass) flowers(grass, d, left);
      grass?.part?.();
    }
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
  if (within(tile, 7755)) tile.thing?.('wall', 7755, -16.4, profile(7755, -16.4), 29, 5, 16, -.79);
  for (const [, , station, left, heading] of groves.lots) {
    if (within(tile, station) && Math.abs(left) < 54)
      tile.thing?.('wall', station, left, profile(station, left), 11, 10, 4, heading - position(station).heading);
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
}
const bins: Obstacle[][] = Array.from({ length: length / 5 }, () => []);
const built = new Uint8Array(Math.ceil(length / 100));
function thing(kind: Kind, station: number, left: number, base: number, depth: number, width: number, height: number, turn = 0, from = station, size?: number) {
  if (Math.abs(left) > 54 + width / 2) return;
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
  if (kind === 'wires') {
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
    item.foot = (profile(from, left) + profile(next, end)) / 2;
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
