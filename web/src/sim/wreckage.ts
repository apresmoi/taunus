// All that the car has run into since it was put on the road: finds what is close to it, turns that into bodies once it is
// hit (struck.ts), and tells the picture what becomes of it.

import type { Road } from './car';
import { Cow } from './cow';
import { length, profile } from './road';
import { nearby, type Obstacle, WIRES } from './scenery';
import type { Solid } from './solid';
import { Gate, Parked, Railing, Standing, Stone, type Struck, Wires } from './struck';
import { type Hit, type Moves, nameOf, PLACE } from './wreck';

const AROUND = 3.4; // metres from the middle of the car within which things are looked for
const HEAVY = 900; // kilograms of a stone from which on it stays where it is
const THIN = 0.3; // metres to each side up to which a pillar is as good as round
/** Metres that one stretch of guard rail gives way more than the next one. */
const BOW = 0.42;

export class Wreckage {
  /** What stands close to the car and doesn't move, and what does or has given way. */
  readonly fixed: Obstacle[] = [];
  readonly struck: Struck[] = [];
  private readonly known = new Map<string, Struck>();
  /** Things that are only here for this car, such as in a crash test. */
  readonly extra: Obstacle[] = [];
  private readonly bodies: Obstacle[] = [];

  /** What stands around the car that could still be hit, at a station of the road or, for null, only what is here for this car. To be asked for every few steps. */
  look(station: number | null, x: number, z: number) {
    this.fixed.length = this.bodies.length = 0;
    const add = (thing: Obstacle) => {
      if (this.known.has(thing.name) || thing.kind === 'tuft') return;
      const dx = x - thing.x,
        dz = z - thing.z;
      const across = Math.abs(dx * thing.cosine - dz * thing.sine) - thing.width,
        along = Math.abs(dz * thing.cosine + dx * thing.sine) - thing.depth;
      if (across > AROUND || along > AROUND) return;
      const isThin = Math.max(thing.width, thing.depth) < THIN;
      if ((thing.kind === 'wall' && !isThin) || (thing.kind === 'rock' && weight(thing) > HEAVY)) this.fixed.push(thing);
      else this.bodies.push(thing);
    };
    if (station !== null) for (const thing of nearby(station)) add(thing);
    for (const thing of this.extra) add(thing);
  }

  /** Those that are so close that they have to be bodies from now on. `closing` is how fast the car comes. */
  wake(x: number, z: number, closing: number) {
    for (let i = this.bodies.length - 1; i >= 0; i--) {
      const thing = this.bodies[i];
      const dx = x - thing.x,
        dz = z - thing.z;
      const across = Math.abs(dx * thing.cosine - dz * thing.sine) - thing.width,
        along = Math.abs(dz * thing.cosine + dx * thing.sine) - thing.depth;
      if (across > 2.7 || along > 2.7) continue;
      this.bodies.splice(i, 1);
      this.add(thing, closing);
    }
  }

  private add(thing: Obstacle, closing: number) {
    const struck = bodyOf(thing, closing);
    this.known.set(thing.name, struck);
    this.struck.push(struck);
  }

  /** How far the stretches of guard rail before and behind one have given way. */
  besideRail({ thing: { station, left, depth, name } }: Railing): [number, number] {
    const from = Number(name.split('/')[1]);
    const away = (by: number) => {
      const other = this.known.get(nameOf('rail', from + by, Number(name.split('/')[2])));
      return other instanceof Railing ? other.away : 0;
    };
    return station === undefined || left === undefined ? [0, 0] : [away(-2 * depth), away(2 * depth)];
  }

  /** Metres that a wire is longer on each side because its post is gone. */
  postsOf({ thing: { depth, name, posts } }: Wires): [number, number] {
    const [, station, left] = name.split('/').map(Number);
    const [one, two] = posts ?? [nameOf('post', station, left), nameOf('post', station + 2 * depth, left)];
    return [this.postAt(one) === 'gone' ? 2 * depth : 0, this.postAt(two) === 'gone' ? 2 * depth : 0];
  }

  /** The body of a post, if it has been touched, or that it is down. */
  private postAt(name: string): Solid | 'gone' | null {
    const known = this.known.get(name);
    if (!(known instanceof Standing)) return null;
    return known.isBroken ? 'gone' : known.shapes[0].solid;
  }

  footOf({ thing }: Wires): number {
    return thing.foot ?? profile(thing.station, thing.left);
  }

  /** Forgets what has only been close and was never touched. */
  tidy(x: number, z: number) {
    for (let i = this.struck.length - 1; i >= 0; i--) {
      const one = this.struck[i];
      if (one.push[0] || one.push[1] || one.push[2] || Math.hypot(one.thing.x - x, one.thing.z - z) < 9) continue;
      this.struck.splice(i, 1);
      this.known.delete(one.name);
    }
  }

  before(dt: number, road: Road, contacts: { solve(): void }[]) {
    for (const one of this.struck) {
      if (one instanceof Gate) one.hang((one.thing.posts ?? []).map((name) => this.postAt(name)));
      if (!one.rests) one.before(dt, road, contacts);
    }
  }

  after(dt: number) {
    for (const one of this.struck) if (!one.rests) one.after(dt);
    for (const one of this.struck) if (one instanceof Railing && Math.abs(one.away) > BOW) this.bow(one);
  }

  /** A rail that has given way takes those beside it along. */
  private bow(rail: Railing) {
    const { away, thing } = rail;
    const [, from, left] = rail.name.split('/').map(Number);
    for (const by of [-2 * thing.depth, 2 * thing.depth]) {
      const name = nameOf('rail', from + by, left);
      let other = this.known.get(name);
      if (!other) {
        const next = nearby(((from + by) % length + length) % length).find((one) => one.name === name);
        if (!next) continue;
        this.add(next, 0);
        other = this.known.get(name);
      }
      if (!(other instanceof Railing)) continue;
      const lacks = away - Math.sign(away) * BOW - other.away;
      if (lacks * Math.sign(away) > 0) other.shift(lacks);
    }
  }

  /** What has happened to things since this was asked last. */
  news(time: number): Hit[] {
    const hits: Hit[] = [];
    for (const one of this.struck) {
      if (!one.news) continue;
      one.news = false;
      const { x, z, width, depth, top, foot, station, left } = one.thing;
      const ground = foot ?? profile(station, left);
      hits.push({
        name: one.name, how: one.how, at: [...one.at], push: [...one.push], strands: one.strands || undefined, time,
        base: [x, ground, z, Math.min(width, depth), top - ground],
        dents: one instanceof Parked ? [...one.dented] : undefined,
      });
    }
    return hits;
  }

  /** Where all things are that have moved since this was asked last. */
  moves(): Moves | undefined {
    const moved = this.struck.filter((one) => one.moved);
    if (!moved.length) return;
    const names = moved.flatMap(({ pieces }) => pieces.map(({ name }) => name));
    const places = new Float32Array(names.length * PLACE);
    let i = 0;
    for (const one of moved) {
      one.moved = false;
      for (const { solid, at: [x, y, z] } of one.pieces) {
        places.set([
          solid.x + x * solid.xx + y * solid.yx + z * solid.zx,
          solid.y + x * solid.xy + y * solid.yy + z * solid.zy,
          solid.z + x * solid.xz + y * solid.yz + z * solid.zz,
          solid.i, solid.j, solid.k, solid.real,
        ], PLACE * i++);
      }
    }
    return { names, places };
  }

  clear() {
    this.struck.length = this.fixed.length = this.bodies.length = this.extra.length = 0;
    this.known.clear();
  }
}

function weight({ width, depth, bottom, top }: Obstacle): number {
  return 2600 * 4.2 * width * depth * (top - bottom) * 0.5 * 0.62;
}

function bodyOf(thing: Obstacle, closing: number): Struck {
  const foot = thing.foot ?? profile(thing.station, thing.left);
  switch (thing.kind) {
    case 'cow':
      return new Cow(thing, foot, closing, thing.size);
    case 'rock':
      return new Stone(thing, foot);
    case 'car':
      return new Parked(thing, foot);
    case 'rail':
      return new Railing(thing, foot);
    case 'wires':
      return new Wires(thing, WIRES);
    case 'gate':
      return new Gate(thing, foot);
    default:
      return new Standing(thing, foot);
  }
}
