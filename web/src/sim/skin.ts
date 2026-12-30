// The skin of the car and what is behind it, for crashes: a few hundred points, each of which holds so much and then gives
// way for good. Measured on the models by tools/skin.py, in metres in their axes: x to the left, y up, z ahead.
//
// How much force a body takes to be crushed is what those who reconstruct accidents work with: it grows in a straight line
// with how far it has been pushed in (McHenry's CRASH3 of 1981 for the American road safety agency). For a small car it
// was 45 kN and 300 kN more per metre, for each metre of its width in front. These are set a little lower, so that a wall
// at 50 km/h pushes the nose in by 0.6 m, as it did in cars of the seventies.

import type { Bent } from './wreck';
import { KNOTS } from './wreck';
import measured from './skin.json' with { type: 'json' };

/** Newtons that a point holds at first, and how much more for each metre that it is pushed in. */
type Holds = readonly [first: number, more: number];
interface Part {
  /** Metres of the little balls under the skin that touch things. */
  radius: number;
  /** Which way the skin faces there. */
  faces: readonly [number, number, number];
  /** What a point holds along the car, up and across. */
  along: Holds;
  up: Holds;
  across: Holds;
  /** From which depth on something hard is behind it, and what that holds more for each metre. */
  hard: Holds;
  /** How much less its neighbours are pushed in for each metre that they are away: a hood folds, a longitudinal does not take the next one along. */
  slope: number;
}
export type PartName = keyof typeof measured.coupe;

const kilo = ([first, more]: Holds): Holds => [first * 1000, more * 1000];
const part = (radius: number, faces: Part['faces'], along: Holds, up: Holds, across: Holds, hard: Holds, slope: number): Part => ({
  radius, faces, along: kilo(along), up: kilo(up), across: kilo(across), hard: [hard[0], hard[1] * 1000], slope,
});
// Along the nose the longitudinals behind the bumper bear most, and the engine comes up against the wall after 0.6 m. Those
// of the roof are from the 1.5 times the weight that a corner had to bear in 1973 (FMVSS 216). All others are estimates, in
// kN, kN/m and m.
const parts: Record<PartName, Part> = {
  bumper: part(0.09, [0, 0, 1], [7, 8], [5, 40], [3, 60], [0.6, 30], 0.6),
  valance: part(0.1, [0, 0, 1], [1.2, 2.5], [3, 30], [2, 30], [0.5, 20], 0.6),
  grille: part(0.12, [0, 0, 1], [2.5, 5], [2, 20], [2, 30], [0.55, 25], 0.6),
  lip: part(0.08, [0, 0, 1], [1.2, 2.5], [0.8, 8], [1.5, 25], [0.75, 10], 0.7),
  tail: part(0.1, [0, 0, -1], [6, 9], [5, 40], [3, 60], [0.8, 30], 0.7),
  apron: part(0.1, [0, 0, -1], [2, 5], [3, 30], [2, 30], [0.8, 20], 0.7),
  panel: part(0.1, [0, 0, -1], [2.5, 5], [1.5, 15], [2, 30], [0.8, 20], 0.7),
  sill: part(0.1, [1, 0, 0], [12, 200], [8, 150], [2.4, 32], [0.5, 200], 1),
  wheel: part(0.12, [1, 0, 0], [6, 60], [14, 200], [7, 120], [0.3, 300], 1),
  door: part(0.13, [1, 0, 0], [1.2, 5], [1.5, 15], [1.3, 18], [0.5, 100], 1),
  belt: part(0.1, [1, 0, 0], [1.5, 6], [1.5, 15], [0.7, 10], [0.5, 60], 1),
  window: part(0.09, [0.92, 0.39, 0], [2, 20], [2.5, 25], [1.2, 14], [0.4, 40], 0.7),
  hood: part(0.09, [0, 1, 0], [0.5, 2], [0.5, 5], [1.2, 10], [0.16, 90], 0.45),
  windscreen: part(0.09, [0, 0.84, 0.55], [1.2, 3], [1.2, 3], [1.2, 8], [0.38, 60], 0.6),
  roof: part(0.1, [0, 1, 0], [2.5, 25], [1, 11], [2, 20], [0.45, 60], 0.45),
  deck: part(0.09, [0, 0.96, -0.28], [1.5, 12], [0.8, 8], [1.5, 15], [0.4, 40], 0.45),
  floor: part(0.08, [0, -1, 0], [2, 8], [5, 80], [4, 40], [0.12, 300], 0.8),
};
// Over the width the longitudinals bear more than the middle and the ends do.
const columns: Record<number, number> = { 10: 0.9, 30: 1.1, 50: 1.15, 70: 0.6, 80: 0.25 };
const SPREAD: PartName[] = ['bumper', 'valance', 'grille', 'lip', 'tail', 'apron', 'panel'];
/** The sump hangs lower than anything else. */
const SUMP = [0, 0.14, 1.3];
/** Metres that a point springs back when it is let go, which makes a car bounce off a wall with a tenth of its speed. */
const SPRINGS = 0.011;
/** From so many metres on a point has nothing left that could give way. */
const FARTHEST = 1.35;
const REACH = 0.36; // metres from a point to the knots that go along with it
/** After so many metres on soft ground or on a hard one a point is all earth, or all scratches, and a blow of so many newton seconds does the same. */
const STAINS = { soft: 0.9, hard: 1.4, blow: 700 };

export class Skin {
  readonly count: number;
  /** Three numbers for each point: where the middle of its ball is while nothing is bent, from the centre of gravity, and how far it has been pushed. */
  readonly rest: Float64Array;
  readonly pushed: Float64Array;
  readonly radius: Float64Array;
  /** Metres that each has been pushed in. */
  readonly crush: Float64Array;
  /** Metres that the ground has given way under each. */
  readonly sunk: Float64Array;
  /** Two numbers for each: how much earth has stuck to it, and how much it has been scratched by tarmac, from 0 to 1. */
  readonly rubbed: Float64Array;
  /**
   * What presses on a point takes along what is around it, and has to do the work for that, too. This says how much harder
   * the point pushes back for that: as much as lets the work that is done be the work that it takes.
   */
  readonly factor: Float64Array;
  private readonly needed: Float64Array;
  private readonly done: Float64Array;
  readonly part: PartName[] = [];
  /** The number of the point at the sump. */
  readonly sump: number;
  /** Whether any has moved since the shape was looked at last. */
  hasChanged = false;
  private readonly parts: Part[] = [];
  private readonly share: Float64Array;
  private readonly height: number;
  private readonly ahead: number;

  constructor(body: keyof typeof measured, height: number, ahead: number) {
    this.height = height;
    this.ahead = ahead;
    const rest: number[] = [];
    const share: number[] = [];
    const radius: number[] = [];
    let sump = 0;
    for (const [name, points] of Object.entries(measured[body]) as [PartName, number[][]][]) {
      const about = parts[name];
      for (const [x, y, z] of points)
        for (const side of x ? [1, -1] : [1]) {
          const [nx, ny, nz] = about.faces;
          if (name === 'floor' && !x) sump = radius.length;
          rest.push(side * (x / 100 - nx * about.radius), y / 100 - ny * about.radius - height, z / 100 - nz * about.radius - ahead);
          radius.push(about.radius);
          // The edges of the roof stand on its pillars.
          share.push(SPREAD.includes(name) ? columns[x] : name === 'roof' && x > 45 ? 2.2 : 1);
          this.part.push(name);
          this.parts.push(about);
        }
    }
    this.sump = sump;
    this.links = this.chains(rest);
    this.count = radius.length;
    this.rest = Float64Array.from(rest);
    this.radius = Float64Array.from(radius);
    this.share = Float64Array.from(share);
    this.pushed = new Float64Array(3 * this.count);
    this.crush = new Float64Array(this.count);
    this.sunk = new Float64Array(this.count);
    this.rubbed = new Float64Array(2 * this.count);
    this.factor = new Float64Array(this.count).fill(1);
    this.needed = new Float64Array(this.count);
    this.done = new Float64Array(this.count);
    this.near = this.neighbours();
  }

  /** The rods between neighbours, as pairs of points, and whether the next one goes on from there: nothing thin slips through between two points. */
  readonly links: { one: number; two: number; goesOn: boolean }[];
  private chains(rest: number[]) {
    const { part } = this;
    const points = part.map((_, i) => i);
    const x = (i: number) => rest[3 * i],
      y = (i: number) => rest[3 * i + 1],
      z = (i: number) => rest[3 * i + 2];
    const across = (name: PartName) => points.filter((i) => part[i] === name).sort((one, two) => x(two) - x(one));
    const beside = (side: number, ...names: PartName[]) => points.filter((i) => names.includes(part[i]) && Math.sign(x(i)) === side && (part[i] !== 'wheel' || y(i) > -0.3)).sort((one, two) => z(two) - z(one));
    // Around the car at three heights, from the left end of the nose over the right side and the tail back
    const around = (nose: PartName, tail: PartName, ...sides: PartName[]) => {
      const row = [...across(nose), ...beside(-1, ...sides), ...across(tail).reverse(), ...beside(1, ...sides).reverse()];
      return [...row, row[0]];
    };
    const rows = [around('valance', 'apron', 'sill', 'wheel'), around('bumper', 'tail', 'door'), around('grille', 'panel', 'belt'), across('lip')];
    for (const side of [1, -1]) for (const high of [false, true]) rows.push(beside(side, 'window').filter((i) => y(i) > 0.55 === high));
    // The top from side to side
    for (const name of ['hood', 'windscreen', 'roof', 'deck'] as const) {
      const lines = new Map<number, number[]>();
      for (const i of across(name)) lines.set(Math.round(100 * z(i)), [...(lines.get(Math.round(100 * z(i))) ?? []), i]);
      rows.push(...lines.values());
    }
    return rows.flatMap((row) => row.slice(1).map((two, k) => ({ one: row[k], two, goesOn: k < row.length - 2 || row[0] === two })));
  }

  /** For each point the numbers of those that may go along with it, and how far they are away. */
  private readonly near: { points: Uint16Array; away: Float64Array }[];
  private neighbours() {
    const { rest, count } = this;
    return Array.from({ length: count }, (_, i) => {
      const found: [number, number][] = [];
      for (let j = 0; j < count; j++) {
        const away = Math.hypot(rest[3 * j] - rest[3 * i], rest[3 * j + 1] - rest[3 * i + 1], rest[3 * j + 2] - rest[3 * i + 2]);
        if (j !== i && away < 1) found.push([j, away]);
      }
      found.sort((one, two) => one[1] - two[1]);
      return { points: Uint16Array.from(found, ([j]) => j), away: Float64Array.from(found, ([, away]) => away) };
    });
  }

  /** The way in which a point gives when it is pushed along n, in the axes of the car: rather in than aside, whatever pushes it. */
  private readonly way = [0, 0, 0];
  private lead(i: number, nx: number, ny: number, nz: number) {
    const { faces } = this.parts[i];
    const side = this.rest[3 * i] < 0 ? -1 : 1;
    const inwards = 3 * Math.max(0, -(nx * side * faces[0] + ny * faces[1] + nz * faces[2]));
    const x = nx - inwards * side * faces[0],
      y = ny - inwards * faces[1],
      z = nz - inwards * faces[2];
    const long = Math.sqrt(x * x + y * y + z * z);
    this.way[0] = x / long;
    this.way[1] = y / long;
    this.way[2] = z / long;
    return this.way;
  }

  /** Newtons that a point holds against a push along n, in the axes of the car. */
  holds(i: number, nx: number, ny: number, nz: number): number {
    const { along, up, across, hard, faces } = this.parts[i];
    const way = this.lead(i, nx, ny, nz);
    const deep = this.crush[i];
    // What is hard behind it only counts for what comes from the front of it.
    const inwards = (this.rest[3 * i] < 0 ? -1 : 1) * way[0] * faces[0] + way[1] * faces[1] + way[2] * faces[2];
    const extra = (inwards < 0 ? Math.max(0, deep - hard[0]) * hard[1] * inwards * inwards : 0) + Math.max(0, deep - FARTHEST) * 4e6;
    const x = way[0] / (across[0] + across[1] * deep),
      y = way[1] / (up[0] + up[1] * deep),
      z = way[2] / (along[0] + along[1] * deep);
    return (this.share[i] / Math.sqrt(x * x + y * y + z * z) + extra) / (way[0] * nx + way[1] * ny + way[2] * nz);
  }

  /** Newtons a metre of what springs back. */
  stiffness(holds: number): number {
    return Math.max(100000, holds / SPRINGS);
  }

  /** Pushes a point in along n by so much, and takes those around it along. Returns the joules that this takes. */
  yield(i: number, nx: number, ny: number, nz: number, deeper: number): number {
    const [x, y, z] = this.lead(i, nx, ny, nz);
    let work = this.push(i, x, y, z, deeper / (x * nx + y * ny + z * nz));
    const { pushed, crush, parts, near } = this;
    const { slope } = parts[i];
    const { points, away } = near[i];
    const deep = crush[i];
    const ux = pushed[3 * i] / deep,
      uy = pushed[3 * i + 1] / deep,
      uz = pushed[3 * i + 2] / deep;
    for (let k = 0; k < points.length; k++) {
      const wanted = deep - slope * away[k];
      if (wanted <= 0) break;
      const j = points[k];
      const has = pushed[3 * j] * ux + pushed[3 * j + 1] * uy + pushed[3 * j + 2] * uz;
      if (has < wanted) work += this.push(j, ux, uy, uz, wanted - has);
    }
    this.hasChanged = true;
    return work;
  }

  private push(i: number, x: number, y: number, z: number, by: number): number {
    const { pushed, crush } = this;
    const { along, up, across, hard, faces } = this.parts[i];
    const deep = crush[i];
    const inwards = (this.rest[3 * i] < 0 ? -1 : 1) * x * faces[0] + y * faces[1] + z * faces[2];
    const extra = inwards < 0 ? Math.max(0, deep - hard[0]) * hard[1] * inwards * inwards : 0;
    const force = this.share[i] / Math.sqrt((x / (across[0] + across[1] * deep)) ** 2 + (y / (up[0] + up[1] * deep)) ** 2 + (z / (along[0] + along[1] * deep)) ** 2) + extra;
    pushed[3 * i] += x * by;
    pushed[3 * i + 1] += y * by;
    pushed[3 * i + 2] += z * by;
    crush[i] = Math.hypot(pushed[3 * i], pushed[3 * i + 1], pushed[3 * i + 2]);
    return force * by;
  }

  /** A point has been pushed in, which took so many joules, and so many were done. */
  pay(i: number, needed: number, done: number) {
    this.needed[i] += needed;
    this.done[i] += done;
  }

  /** A point has slid so many metres over the ground, on which it pressed with so many newton seconds. */
  rub(i: number, isSoft: boolean, metres: number, push: number) {
    const { rubbed } = this;
    const at = 2 * i + Number(!isSoft);
    const before = rubbed[at];
    rubbed[at] += (1 - before) * Math.min(1, metres / (isSoft ? STAINS.soft : STAINS.hard) + push / STAINS.blow);
    // The picture hears of it now and then.
    if (Math.floor(16 * rubbed[at]) > Math.floor(16 * before)) this.hasChanged = true;
  }

  settle() {
    const { factor, needed, done, count } = this;
    for (let i = 0; i < count; i++) {
      if (!done[i]) continue;
      factor[i] = Math.max(1, Math.min(40, factor[i] * Math.sqrt(needed[i] / done[i])));
      needed[i] = done[i] = 0;
    }
  }

  /** Metres that some parts have been pushed in at most. */
  deepest(...names: PartName[]): number {
    let most = 0;
    for (let i = 0; i < this.count; i++) if (names.includes(this.part[i])) most = Math.max(most, this.crush[i]);
    return most;
  }

  repair() {
    this.pushed.fill(0);
    this.crush.fill(0);
    this.sunk.fill(0);
    this.rubbed.fill(0);
    this.factor.fill(1);
    this.field.fill(0);
    this.hasChanged = true;
  }

  // The shape as a whole, for the picture

  private readonly field = new Float32Array(3 * KNOTS.across * KNOTS.up * KNOTS.along);
  private knots: { points: number[]; weights: number[]; near: number[] }[] | null = null;

  /** How far each knot of the grid (wreck.ts) goes along: with the skin where that is close, and between what is around it elsewhere. */
  bend(): Bent {
    const { across, up, along } = KNOTS;
    const { field, pushed } = this;
    this.knots ??= this.reach();
    const row = across,
      sheet = across * up;
    for (let round = 0; round < 12; round++) {
      for (let k = 0, at = 0; k < along; k++)
        for (let j = 0; j < up; j++)
          for (let i = 0; i < across; i++, at++) {
            const { points, weights } = this.knots[at];
            for (let axis = 0; axis < 3; axis++) {
              let sum = 0;
              if (points.length) {
                if (round) break;
                for (let n = 0; n < points.length; n++) sum += weights[n] * pushed[3 * points[n] + axis];
              } else {
                const here = 3 * at + axis;
                sum += i ? field[here - 3] : 0;
                sum += i < across - 1 ? field[here + 3] : 0;
                sum += j ? field[here - 3 * row] : 0;
                sum += j < up - 1 ? field[here + 3 * row] : 0;
                sum += k ? field[here - 3 * sheet] : 0;
                sum += k < along - 1 ? field[here + 3 * sheet] : 0;
                sum /= 6;
              }
              field[3 * at + axis] = sum;
            }
          }
    }
    this.hasChanged = false;
    const bent = new Int16Array(5 * this.knots.length);
    for (let i = 0; i < field.length; i++) bent[i] = Math.round(1000 * field[i]);
    // Earth and scratches are where the closest point has them, and fade away from there.
    this.knots.forEach(({ points, near }, knot) => {
      for (const of of [0, 1]) {
        let most = 0;
        for (let n = 0; n < points.length; n++) most = Math.max(most, near[n] * this.rubbed[2 * points[n] + of]);
        bent[field.length + 2 * knot + of] = Math.round(1000 * most);
      }
    });
    return bent;
  }

  private reach() {
    const { across, up, along, from, step } = KNOTS;
    const found: { points: number[]; weights: number[]; near: number[] }[] = [];
    for (let k = 0; k < along; k++)
      for (let j = 0; j < up; j++)
        for (let i = 0; i < across; i++) {
          const x = from[0] + i * step,
            y = from[1] + j * step - this.height,
            z = from[2] + k * step - this.ahead;
          const points: number[] = [];
          const weights: number[] = [];
          const near: number[] = [];
          let total = 0,
            nearest = Infinity;
          for (let n = 0; n < this.count; n++) {
            const { faces, radius } = this.parts[n];
            const side = Math.sign(this.rest[3 * n]) || 1;
            const away = Math.hypot(
              this.rest[3 * n] + side * faces[0] * radius - x,
              this.rest[3 * n + 1] + faces[1] * radius - y,
              this.rest[3 * n + 2] + faces[2] * radius - z,
            );
            if (away > REACH) continue;
            nearest = Math.min(nearest, away);
            const weight = Math.exp(-((away / 0.13) ** 2));
            points.push(n);
            weights.push(weight);
            near.push(Math.exp(-((away / 0.19) ** 2)));
            total += weight;
          }
          found.push(nearest < 0.2 ? { points, weights: weights.map((weight) => weight / total), near } : { points: [], weights: [], near: [] });
        }
    return found;
  }

  /** Metres in the axes of the models of a point as it is now, on the skin. */
  place(i: number): [number, number, number] {
    const { faces, radius } = this.parts[i];
    const side = Math.sign(this.rest[3 * i]) || 1;
    return [
      this.rest[3 * i] + this.pushed[3 * i] + side * faces[0] * radius,
      this.rest[3 * i + 1] + this.pushed[3 * i + 1] + faces[1] * radius + this.height,
      this.rest[3 * i + 2] + this.pushed[3 * i + 2] + faces[2] * radius + this.ahead,
    ];
  }
}

export { SUMP };
