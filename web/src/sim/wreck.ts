// What the simulation tells the picture about a crash: what has been hit beside the road, where the pieces of it are now,
// and how the body of the car has been bent. Metres, seconds, kilograms and newtons, in the axes of the world or, where it
// says so, in those of the thing itself.

/** What stands beside the road, by how it behaves when something runs into it. */
export type Kind = 'wall' | 'tree' | 'bush' | 'pole' | 'sign' | 'post' | 'wires' | 'gate' | 'rail' | 'rock' | 'cow' | 'car' | 'tuft';

/** The name of something beside the road, by which the simulation and the picture both know it. */
export function nameOf(kind: Kind, station: number, left: number): string {
  return `${kind}/${station.toFixed(1)}/${left.toFixed(1)}`;
}

/** Something has been hit, and what has become of it. */
export interface Hit {
  name: string;
  /**
   * `shaken` stays as it is, `bent` keeps a new shape, `broken` has come off just above the ground or where it was hit,
   * `uprooted` lies down with its foot, `cut` are wires, and `knocked` is whatever stood there by its own weight.
   */
  how: 'shaken' | 'bent' | 'broken' | 'uprooted' | 'cut' | 'knocked';
  /** Where on it, and the push that it has got so far, in newton seconds. */
  at: [x: number, y: number, z: number];
  push: [x: number, y: number, z: number];
  /** Which of its wires are cut, a bit for each from the lowest, or which halves of a gate have come off. */
  strands?: number;
  /** Permanent crush of a parked car in metres, front, rear, left and right. */
  dents?: number[];
  /** Footing, radius and height in metres, including for targets placed off the usual route. */
  base?: [x: number, y: number, z: number, radius: number, height: number];
  /** Of the simulation, in seconds. */
  time: number;
}

/**
 * Where things are that have been moved, for one moment. Those that are not named stay where they were told to be last.
 *
 * A thing of one piece goes by its name. Its foot is `position(station, left)` at the height `profile(station, left)`, and
 * its place is where that foot has come to and how it is turned from how it stood: what was at `p` is at
 * `place + turn * (p - foot)`. What has broken in two goes on by the name and `#1` for what came off, while the rest keeps
 * the name. The limbs of a cow go by its name and their number in COW, as in `cow/210.0/20.0#3`. The wires between two
 * posts go by the name of their first post and their number from below, `wires/210.0/13.0#0`, and their place is where the
 * car has pulled them to, as long as it does. The two halves of a farm gate, `gate/680.0/13.0#0` and `#1`, are measured at
 * the feet of the posts that they hang on. A stretch of guard rail goes by its post, which bends over.
 */
export interface Moves {
  names: string[];
  /** Seven numbers for each: x, y, z, and the quaternion x, y, z, w. */
  places: Float32Array<ArrayBuffer>;
}
export const PLACE = 7;

/** Keeps where all of them are, and shows that between two moments. */
export class Whereabouts {
  private readonly before = new Map<string, Float32Array>();
  /** Seven numbers for each that has been moved, by its name. */
  readonly now = new Map<string, Float32Array>();

  /** That moment has gone by. */
  pass({ names, places }: Moves) {
    names.forEach((name, i) => {
      const place = places.slice(PLACE * i, PLACE * (i + 1));
      this.before.set(name, place);
      this.now.set(name, place.slice());
    });
  }

  /** So much of the way to that moment has gone by. */
  near({ names, places }: Moves, share: number) {
    names.forEach((name, i) => {
      const to = places.subarray(PLACE * i, PLACE * (i + 1));
      const previous = this.before.get(name);
      // A wire that was slack has no contact point yet. Never draw a strand from the world origin.
      const slack = previous && name.startsWith('wires/') && !previous[0] && !previous[1] && !previous[2];
      const from = !previous || slack ? to : previous;
      let out = this.now.get(name);
      if (!out) this.now.set(name, (out = new Float32Array(PLACE)));
      // A quaternion and its opposite are the same turn. The shorter way is meant.
      const sign = from[3] * to[3] + from[4] * to[4] + from[5] * to[5] + from[6] * to[6] < 0 ? -1 : 1;
      for (let k = 0; k < PLACE; k++) out[k] = from[k] + ((k < 3 ? to[k] : sign * to[k]) - from[k]) * share;
      const long = Math.hypot(out[3], out[4], out[5], out[6]) || 1;
      for (let k = 3; k < PLACE; k++) out[k] /= long;
    });
  }

  clear() {
    this.before.clear();
    this.now.clear();
  }
}

/** A piece of a cow that is stiff in itself. */
export interface Limb {
  name: string;
  /** Where it hangs on the one before, and where it ends: metres ahead of the middle of a grown cow that stands, above the ground, and to its right. */
  at: readonly [ahead: number, up: number, right: number];
  end: readonly [ahead: number, up: number, right: number];
  /** Of the flesh around that line. */
  radius: number;
  /** Kilograms. */
  mass: number;
  /** The number of the one that it hangs on. */
  on: number | null;
}

/**
 * A cow, measured in the model that is drawn (public/world/cattle), 1.37 m at the withers. The weights are estimated, for
 * 500 kg in all. A limb is told by where its `at` has come to in the world, and by how it is turned: a point `p` of the
 * standing cow, in its own metres ahead, up and to its right, is at `place + turn * size * (p - at)`.
 */
export const COW: readonly Limb[] = [
  { name: 'rump', at: [-0.1, 1.05, 0], end: [-0.68, 1.02, 0], radius: 0.33, mass: 195, on: null },
  { name: 'chest', at: [-0.1, 1.05, 0], end: [0.72, 0.98, 0], radius: 0.36, mass: 205, on: 0 },
  { name: 'neck', at: [0.82, 1.14, 0], end: [1.26, 1.28, 0], radius: 0.17, mass: 26, on: 1 },
  { name: 'head', at: [1.26, 1.28, 0], end: [1.66, 1.0, 0], radius: 0.12, mass: 20, on: 2 },
  ...([-0.17, 0.17] as const).flatMap((right, i): Limb[] => [
    { name: `foreleg ${i}`, at: [0.62, 0.74, right], end: [0.69, 0.38, right * 1.1], radius: 0.075, mass: 9.5, on: 1 },
    { name: `shin ${i}`, at: [0.69, 0.38, right * 1.1], end: [0.72, 0.03, right * 1.2], radius: 0.045, mass: 4, on: 4 + 4 * i },
    { name: `thigh ${i}`, at: [-0.52, 0.78, right], end: [-0.73, 0.46, right * 1.05], radius: 0.09, mass: 11, on: 0 },
    { name: `shank ${i}`, at: [-0.73, 0.46, right * 1.05], end: [-0.75, 0.03, right * 1.2], radius: 0.045, mass: 4.5, on: 6 + 4 * i },
  ]),
];

/**
 * How far the body of the car has been pushed out of its shape: a grid of knots around it, so many metres apart, in the
 * axes of its models (x to the left, y up from the road, z ahead from midway between the wheels). What lies between knots
 * goes along with them.
 */
export const KNOTS = { across: 13, up: 10, along: 30, step: 0.16, from: [-0.96, 0, -2.4] } as const;

/**
 * Three numbers for each knot, in millimetres: across, up and along. They run across first, then up, then along. After
 * those of all knots there are two more for each, in thousandths: how much earth has stuck there, and how much it has been
 * scratched by the road.
 */
export type Bent = Int16Array<ArrayBuffer>;
const MANY = KNOTS.across * KNOTS.up * KNOTS.along;

/** Metres by which what was at a place in the car has been pushed: across, up and along. */
export function bentAt(bent: Bent, x: number, y: number, z: number): [across: number, up: number, along: number] {
  return between(bent, 0, 3, x, y, z) as [number, number, number];
}

/** How much earth has stuck to a place of the car, and how much the road has scratched it, from 0 to 1. */
export function rubbedAt(bent: Bent, x: number, y: number, z: number): [earth: number, scratches: number] {
  return between(bent, 3 * MANY, 2, x, y, z) as [number, number];
}

/** So many numbers of the knots around a place, by how close those are. */
function between(bent: Bent, first: number, many: number, x: number, y: number, z: number): number[] {
  const { across, up, along, step, from } = KNOTS;
  const clamp = (value: number, most: number) => Math.max(0, Math.min(most - 1.001, value));
  const [i, j, k] = [clamp((x - from[0]) / step, across), clamp((y - from[1]) / step, up), clamp((z - from[2]) / step, along)];
  const [a, b, c] = [Math.floor(i), Math.floor(j), Math.floor(k)];
  const out = Array.from({ length: many }, () => 0);
  for (let corner = 0; corner < 8; corner++) {
    const [one, two, three] = [corner & 1, (corner >> 1) & 1, corner >> 2];
    const share = (one ? i - a : 1 - i + a) * (two ? j - b : 1 - j + b) * (three ? k - c : 1 - k + c);
    const at = first + many * (((c + three) * up + b + two) * across + a + one);
    for (let i = 0; i < many; i++) out[i] += (share * bent[at + i]) / 1000;
  }
  return out;
}

/** What a crash was like, once it is over. */
export interface Crash {
  /** What it ran into first. */
  into: Kind | 'ground';
  /** Metres a second when it touched that, and how many it lost within the time that the crash lasted. */
  speed: number;
  lost: number;
  /** Seconds. */
  lasted: number;
  /** The most that held on for three thousandths of a second, in g. */
  peak: number;
  /** Metres that the body gave way at most, and its roof by itself. */
  crush: number;
  roof: number;
  /** Whether the windscreen has burst. */
  glass: boolean;
  /** Whether it came to lie on its roof or its side, and how often it turned over, in radians. */
  rolled: number;
  time: number;
}
