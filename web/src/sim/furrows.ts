// What the body digs into soft ground where it lands and slides on it, as short strokes for the picture.

/** Metres from one stroke to the next, and by how much they overlap, as each gets shallower towards its ends. */
const LONG = 0.3;
const OVER = 0.08;
/** Metres from which on one sees it, and how much deeper it has to get where it stays. */
const SHOWS = 0.008;
const DEEPER = 0.015;
/** How much wider the ground is torn up than what goes through it. */
const TORN = 0.05;
/** Steps out of the ground after which a new furrow begins. */
const AWAY = 40;
/** Numbers for each: x and z where it begins, x and z where it ends, how wide and how deep it is, in metres. */
export const STROKE = 6;

export class Furrows {
  /** Where each point of the skin has left its last stroke, how deep that was, and when the point was in the ground last. */
  private readonly last: Float64Array;
  private strokes: number[] = [];

  constructor(points: number) {
    this.last = new Float64Array(4 * points).fill(-Infinity);
  }

  /** A point of the skin with so big a radius is so deep in the ground there. */
  dig(point: number, x: number, z: number, radius: number, depth: number, step: number) {
    const { last } = this;
    const at = 4 * point;
    if (depth < SHOWS) return;
    const isNew = step - last[at + 3] > AWAY;
    last[at + 3] = step;
    let dx = isNew ? 0 : x - last[at],
      dz = isNew ? 0 : z - last[at + 1];
    const long = Math.hypot(dx, dz);
    if (!isNew && long < LONG && depth < last[at + 2] + DEEPER) return;
    if (long > 0.01) {
      dx *= OVER / long;
      dz *= OVER / long;
    } else dz = OVER;
    const width = 2 * Math.sqrt(depth < radius ? depth * (2 * radius - depth) : radius * radius) + TORN;
    this.strokes.push((isNew ? x : last[at]) - dx, (isNew ? z : last[at + 1]) - dz, x + dx, z + dz, width, depth);
    last[at] = x;
    last[at + 1] = z;
    last[at + 2] = depth;
  }

  /** What has been dug since this was asked last. */
  news(): Float32Array<ArrayBuffer> | undefined {
    const { strokes } = this;
    if (!strokes.length) return;
    this.strokes = [];
    return Float32Array.from(strokes);
  }
}
