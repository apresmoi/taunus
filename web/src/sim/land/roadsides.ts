import { bridge, ford, profile } from '../road';
import { burnt } from '../land';
import { type Tile, type Point, randomSource, scenerySurface, within } from '../scenery';
import { approach, gates, opening } from './streets';
import { roll } from './farms';

export function gate(tile: Tile, key: number, s: number, left: number, next: number, far: number) {
  const entry = gates.find(([station, side]) => station === key && side === Math.sign(left));
  if (!entry) return false;
  const sign = Math.sign(left), y = profile(s, left), width = next - s;
  const wood = 0x785338;
  const other = profile(next, far);
  for (const [x, offset, foot] of [[s, left, y], [next, far, other]]) {
    tile.part?.('post', x, offset);
    if (x === s) tile.box(x, offset, foot - .26, .27, .26, 2.3, wood);
    else tile.beam([x, offset, foot], [x, offset, foot + 2.04], .24, wood);
    tile.beam([x, offset, foot + 1.04], [x + (x === s ? -2 : 2), offset, foot], .124, wood);
    // A painted tyre, half in the ground, keeps wheels away from the post.
    const beside = offset - sign * .85;
    tile.part?.('rock', x, beside);
    tile.thing?.('rock', x, beside, foot - .4, 1.08, .25, 1.08);
    roll(tile, x, beside, foot + .14, .54, .25, 0xddd7bf, true);
  }
  tile.part?.();
  tile.part?.('gate', s, left, width);
  tile.thing?.('gate', s + width / 2, left, (y + other) / 2 + .19, width, .13, 1.21, 0, s);
  const point = (t: number, height: number): Point =>
    [s + t * width, left + t * (far - left), y + t * (other - y) + height];
  for (const start of [0, .5]) {
    const end = start + .5;
    for (const h of [.23, .51, .79, 1.07, 1.35]) tile.beam(point(start, h), point(end, h), .094, wood);
    for (const x of [start + .13 / width, end - .13 / width]) tile.beam(point(x, .14), point(x, 1.48), .14, wood);
    tile.beam(point(start, start ? 1.37 : .21), point(end, start ? .21 : 1.37), .11, wood);
  }
  const [at, aside, high] = point(.75, 1.13);
  tile.card(at, aside - sign * .132, high, 3.74 * sign, .73, 0, entry[2]);
  tile.part?.();
  for (let i = 0; i < 17; i++) {
    const d = left - sign * (2 + i * .13);
    tile.beam([s + 2, d, profile(s + 2, d) + .045], [next - 2, d, profile(next - 2, d) + .045], .097, 0x554d43);
  }
  return true;
}

// The diameter at the bumper also goes into the collision index. A pair of
// steel straps holds the crossarm and brace to the cast taper.
function concretePole(tile: Tile, station: number, left: number, y: number, height: number) {
  tile.thing?.('pole', station, left, y - .2, .264, .264, height + .2);
  const steps = tile.phone ? 8 : 14;
  const point = (i: number, rise: number, band: number): Point => {
    const turn = i * 2 * Math.PI / steps, radius = .136 - .0056 * rise + band;
    return [station + Math.sin(turn) * radius, left + Math.cos(turn) * radius, y + rise];
  };
  for (const [low, high, band] of [[-.2, height, 0], [height - 1.73, height - 1.66, .012], [height - .66, height - .59, .012]]) {
    for (let i = 0; i < steps; i++) {
      const shade = .79 + .23 * Math.cos((i + .5) * 2 * Math.PI / steps + station);
      tile.face([point(i, low, band), point(i + 1, low, band), point(i + 1, high, band), point(i, high, band)],
        band ? 0x4c4a43 : 0xbab5a7, shade);
    }
  }
}

function poleStation(s: number, left: number) {
  const entry = approach(s, left);
  if (!entry) return s;
  const clearance = opening(entry, Math.abs(left)) + .83;
  return Math.abs(s - entry.centre) < clearance ? entry.centre + clearance * (s < entry.centre ? -1 : 1) : s;
}

function power(tile: Tile) {
  for (const [first, last, left, span] of [[23, 1947, 16, 52], [1947, 3302, -17, 61], [3310, 3408, -13, 49], [3751, 5780, -13, 49],
    [5925, 6086, 6, 32], [6152, 6416, -6.5, 33], [6702, 7497, 6.4, 36], [7807, 9043, -6.71, 39],
    [9110, 10654, -8, 45], [10736, 13314, 8.18, 66], [13314, 15064, -8.3, 58]]) {
    if (first > tile.begin + 108 || last < tile.begin - 8) continue;
    const concrete = span === 49 || span < 40 || first === 13314;
    const height = concrete ? 9.6 : span < 50 ? 7.83 : 8.84;
    for (let pole = first; pole <= last; pole += span) {
      const s = poleStation(pole, left);
      if (!within(tile, s)) continue;
      const y = profile(s, left);
      tile.part?.('pole', s, left);
      if (concrete) concretePole(tile, s, left, y, height);
      else tile.box(s, left, y - .2, .24, .25, height + .2, 0x78604c, scenerySurface.TIMBER);
      tile.box(s, left, y + height - .78, .19, 2.85, .16, concrete ? 0x918e83 : 0x634e3e);
      for (const sign of [-1, 1])
        tile.beam([s, left, y + height - 1.69], [s, left + sign * .95, y + height - .76], .076, 0x53504b);
      const run = poleStation(pole + span, left) - s;
      const next = profile(s + run, left);
      for (const offset of [-1.22, 0, 1.22]) {
        const top = height + (offset === 0 ? .19 : -.42);
        tile.rod([s, left + offset, y + top - .3], [s, left + offset, y + top], .09, 0x48403b);
        if (pole + span > last) continue;
        const p = (t: number): Point => [s + t * run, left + offset, y + top + (next - y) * t - t * (1 - t) * run * .064];
        tile.part?.('wires', s, left, run, top);
        for (let i = 0; i < 7; i++) tile.beam(p(i / 7), p((i + 1) / 7), .024, 0x332e27);
        tile.part?.('pole', s, left);
      }
      tile.part?.();
    }
  }
}

function guards(tile: Tile) {
  for (const [start, end, sign] of [[bridge[0] - 33, bridge[0], 0], [bridge[1], bridge[1] + 42, 0],
    [1832, 1964, -1], [5391, 5466, 1], [15264, 15321, -1]]) {
    for (let s = start; s < end; s += 3) {
      if (!within(tile, s)) continue;
      for (const side of sign ? [sign] : [-1, 1]) {
        const left = side * 4.62, base = profile(s, left);
        tile.part?.('rail', s, left, 3);
        tile.thing?.('rail', s + 1.5, left, profile(s + 1.5, left) + .49, 3, .21, .36, 0, s);
        tile.beam([s, left + .09 * side, base - .21], [s, left + .09 * side, base + .81], .19, 0x675847);
        const edge = (x: number, i: number): Point => [x, left - (i % 2) * .081 * side, profile(x, left) + .5 + .08 * i];
        // Enough sections to follow the bend between the posts.
        for (let i = 0; i < 4; i++) for (let x = s; x < s + 3; x += .5)
          tile.face([edge(x, i), edge(x + .5, i), edge(x + .5, i + 1), edge(x, i + 1)],
            i % 2 ? 0xbcb6a8 : 0x87847b, 1, scenerySurface.RAIL);
        if ((s - start) % 9 === 0) tile.box(s, left, base + .81, .08, .08, .1, 0xe1c686);
        tile.part?.();
      }
    }
  }
}

function shrine(tile: Tile, x: number, left: number) {
  const y = profile(x, left), paint = 0xb71c10;
  tile.box(x, left, y - .42, 2.81, 1.78, .81, 0xa38467);
  tile.box(x, left, y + .38, 1.43, 1.01, 1.29, paint);
  tile.box(x, left + .51, y + .49, 1.06, .08, .97, 0x422119);
  tile.box(x, left + .61, y + .56, .116, .12, .81, 0xc58741);
  tile.box(x, left + .61, y + 1.09, .59, .13, .11, 0xc58741);
  for (const side of [-1, 1]) {
    tile.face([[x, left - .76, y + 2.29], [x, left + .76, y + 2.29], [x + side, left + .76, y + 1.59],
      [x + side, left - .76, y + 1.59]], 0x972018);
    for (let j = 0; j < 4; j++) {
      const s = x + side * (1.25 + j * .56), top = y + 2.36 + .56 * j;
      tile.rod([s, left, y - .5], [s, left, top], .035, 0x684837);
      const point = (t: number, h: number): Point => [s + t * .76, left + Math.sin(7 * t + j) * .15, top - t * .39 - h];
      for (let i = 0; i < 6; i++) tile.face([point(i / 6, 0), point((i + 1) / 6, 0), point((i + 1) / 6, .53),
        point(i / 6, .53)], j % 2 ? 0xd92a19 : paint, i % 2 ? 1 : .82);
    }
  }
}

// The large outcrops are fixed. Smaller blocks of the same stone can roll free.
// Dimensions and the shallow seating of each loose block are estimated in metres.
function looseStone(tile: Tile, station: number, left: number) {
  const ground = profile(station, left);
  const size = .19 + .044 * Math.sin(station);
  const corner = (i: number, high: boolean): Point => {
    const angle = i * Math.PI / 4;
    const r = size * (1 + .18 * Math.cos(angle * 3)) * (high ? .75 : 1);
    return [station + r * Math.cos(angle), left + r * Math.sin(angle),
      ground + size * (high ? 1.31 + .25 * Math.sin(angle * 2) : -.18)];
  };
  tile.part?.('rock', station, left);
  tile.thing?.('rock', station, left, ground - .18 * size, 2 * size, 2 * size, 1.94 * size);
  for (let i = 0; i < 8; i++) {
    const a = corner(i, false), b = corner(i + 1, false), c = corner(i + 1, true), d = corner(i, true);
    const top: Point = [station, left, ground + size * 1.76], bottom: Point = [station, left, ground - .28 * size];
    tile.face([a, b, c, d], 0x917a63, .85 + .14 * Math.sin(i), scenerySurface.ROCK);
    tile.face([d, c, top, top], 0xa68f73, 1, scenerySurface.ROCK);
    tile.face([a, b, bottom, bottom], 0x695541, .82, scenerySurface.ROCK);
  }
  tile.part?.();
}

export function roadsides(tile: Tile) {
  power(tile);
  // Scattered paper and a few cans
  for (const [x, d] of [[2548, -5.54], [burnt[0] + 31, -7.2], [5508, -5.43], [9090, 4.86], [11349, -4.31]]) {
    if (!within(tile, x)) continue;
    for (let i = 0; i < 11; i++) {
      const s = x + Math.sin(i * 6.78) * 6, left = d + Math.cos(i * 12) * .48, y = profile(s, left);
      if (i % 3 === 0) tile.rod([s, left, y], [s + .1, left + .09, y + .053], .041, 0x9a3f2b);
      else tile.face([[s, left, y + .014], [s + .13, left + .02, y + .027],
        [s + .2, left + .16, y + .031], [s + .06, left + .144, y + .082]], 0xd7cfb8);
    }
  }
  const fire = (burnt[0] + burnt[1]) / 2;
  if (within(tile, fire)) {
    // All that a fire leaves of the tall grass is a hand's breadth of black stalks where a tussock stood.
    const random = randomSource(fire);
    for (let i = 0; i < (tile.phone ? 24 : 72); i++) {
      const s = burnt[0] + 6 + 78 * random(), left = -6.4 - 11 * random() ** 1.3, size = .05 + .11 * random();
      for (let j = 0; j < 7; j++) {
        const turn = 2 * Math.PI * random(), out = size * Math.sqrt(random());
        const x = s + out * Math.cos(turn), d = left + out * Math.sin(turn), y = profile(x, d);
        const height = .05 + .17 * random() ** 2;
        tile.beam([x, d, y - .02], [x + .5 * height * Math.cos(turn), d + .5 * height * Math.sin(turn), y + height],
          .006 + .007 * random(), 0x2a241e);
      }
    }
  }
  guards(tile);
  if (within(tile, 2532)) shrine(tile, 2532, -6.7);
  if (within(tile, 5523)) {
    const y = profile(5523, -6);
    tile.box(5523, -7, y - 1.06, 5.4, .22, 3.93, 0xb49163);
    tile.box(5523, -6, y + 2.79, 6, 3, .19, 0xb1a485);
    tile.box(5523, -6, y - .61, 5.86, 2.4, .67, 0xaa9e88);
    for (const side of [-1, 1]) tile.box(5523 + side * 2.6, -6, y, .18, 2.14, 2.82, 0xc9b396);
    tile.box(5523, -6.45, y + .41, 4.92, .55, .14, 0x71574a);
    tile.card(5523, -4.47, y + 2.49, -4.8, .52, 0, 16);
  }
  for (const s of [830, 3107, 5036, ...ford]) {
    if (!within(tile, s)) continue;
    for (const sign of [-1, 1]) {
      const wet = s > 14000;
      const d = sign * (wet ? 3.99 : 5.88), y = profile(s, d);
      tile.box(s, d, y - .31, wet ? .32 : 4.63, .36, wet ? 1.75 : .86, 0xe4dfcb);
      if (wet) for (let i = 1; i < 7; i += 2) tile.box(s, d, y + i * .2, .34, .37, .2, 0xb72a19);
    }
  }
  for (const s of [427, 1427, 2427, 3417, 4427, 5427]) {
    if (!within(tile, s)) continue;
    const y = profile(s, -5.02);
    tile.part?.('sign', s, -5.02);
    tile.box(s, -5.02, y - .15, .22, .45, 1.09, 0xe1ddc9);
    tile.box(s, -5.02, y + .72, .23, .46, .23, 0x28594c);
    tile.card(s - .13, -5.02, y + .29, -.42, .58, Math.PI / 2, 24 + Math.floor(s / 1000));
    tile.part?.();
  }
  for (const [s, d] of [[598, 8], [706, -6], [1741, -9], [1939, -11], [2174, 7], [11513, 7], [13841, -6]]) {
    if (!within(tile, s)) continue;
    const y = profile(s, d);
    looseStone(tile, s - 2.6, d - Math.sign(d) * 1.24);
    tile.part?.('rock', s, d);
    tile.thing?.('rock', s, d, y - .45, 2.54, 1.82, 1.61);
    for (let k = 0; k < 9; k++) {
      const point = (i: number, top: boolean): Point => {
        const a = .6981317 * i, r = top ? .56 : 1.08;
        return [s + 1.3 * r * Math.cos(a), d + r * Math.sin(a), y + (top ? .77 + .31 * Math.sin(a * 2) : -1.4)];
      };
      tile.face([point(k, false), point(k + 1, false), point(k + 1, true), point(k, true)], 0x927760, .91, scenerySurface.ROCK);
      tile.face([point(k, true), point(k + 1, true), [s, d, y + 1.21], [s, d, y + 1.21]], 0x897559, 1, scenerySurface.ROCK);
    }
    tile.part?.();
  }
}
