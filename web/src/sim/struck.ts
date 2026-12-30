// What becomes of the things beside the road when a car runs into them: a post turns about its foot until that breaks, a
// stone rolls, a guard rail gives way, wires tear. Each of them is one or several stiff bodies (solid.ts) and what holds
// them. Metres, kilograms, seconds and newtons.
//
// All strengths are estimated from the size of the things and the usual figures for their material: green wood breaks at
// 50 MPa, a dry pole at 40, soil lets go of a fence post at 9 kNm.

import type { Ground, Road } from './car';
import type { Obstacle } from './scenery';
import { Contact, Push, Solid } from './solid';
import type { Hit } from './wreck';

const WEIGHT = 9.81;
const SLOW = 0.12; // m/s below which something comes to rest
const RESTS = 0.6; // seconds after which that is so

/** What the car can touch: a rod between two places on a body, thick as its radius, or a box about its middle. */
export interface Shape {
  solid: Solid;
  box: boolean;
  /** Of the rod in the axes of its body, or half of what the box measures along each of them. */
  from: [number, number, number];
  to: [number, number, number];
  radius: number;
  /** Newtons that it bears before it gives way itself. */
  holds: number;
  /** Newtons a metre and newton seconds a metre of what is soft. */
  soft?: [stiffness: number, damping: number];
  grip: number;
}

const rod = (solid: Solid, from: Shape['from'], to: Shape['to'], radius: number, more: Partial<Shape> = {}): Shape => ({
  solid, box: false, from, to, radius, holds: Infinity, grip: 0.4, ...more,
});

export abstract class Struck {
  readonly shapes: Shape[] = [];
  /** What each of its moving pieces is called, and where on that its place is measured, in its own axes. */
  readonly pieces: { name: string; solid: Solid; at: [number, number, number] }[] = [];
  /** Whether it has moved since that was told last. */
  moved = false;
  how: Hit['how'] = 'shaken';
  /** Whether what has become of it has to be told. */
  news = false;
  strands = 0;
  /** What of that has been heard. */
  heard = '';
  readonly at: [number, number, number] = [0, 0, 0];
  readonly push: [number, number, number] = [0, 0, 0];
  private still = 0;
  protected readonly ground: Ground = { height: 0, nx: 0, ny: 1, nz: 0, surface: 'grass' };
  private readonly footing: Contact[] = [];

  constructor(readonly thing: Obstacle) {}

  get name(): string {
    return this.thing.name;
  }

  /** Whether nothing of it moves. */
  get rests(): boolean {
    return this.still > RESTS;
  }

  /** Something pushes it, with so many newton seconds at a place. */
  hit(x: number, y: number, z: number, jx: number, jy: number, jz: number) {
    if (!this.push[0] && !this.push[1] && !this.push[2]) this.news = true;
    this.at[0] = x;
    this.at[1] = y;
    this.at[2] = z;
    this.push[0] += jx;
    this.push[1] += jy;
    this.push[2] += jz;
    this.still = 0;
  }

  protected become(how: Hit['how']) {
    this.how = how;
    this.news = true;
  }

  /** Gravity and what holds it, before all pushes of a step are worked out. Adds what else has to be solved. */
  abstract before(dt: number, road: Road, contacts: { solve(): void }[]): void;
  /** Moves on by a step. */
  abstract after(dt: number): void;

  /** Lets a body lie on the ground with one of the places on it. */
  protected lie(solid: Solid, number: number, lx: number, ly: number, lz: number, radius: number, dt: number, road: Road, grip: number, contacts: { solve(): void }[]) {
    const x = solid.x + lx * solid.xx + ly * solid.yx + lz * solid.zx,
      y = solid.y + lx * solid.xy + ly * solid.yy + lz * solid.zy,
      z = solid.z + lx * solid.xz + ly * solid.yz + lz * solid.zz;
    const { ground } = this;
    road(x, z, ground);
    const depth = (ground.height - y) * ground.ny + radius;
    if (depth < -0.02 - Math.max(0, -solid.vy) * dt * 1.5) return;
    const contact = (this.footing[number] ??= new Contact());
    const mass = 1 / Math.max(solid.ease, 1e-6);
    // Earth takes nearly all of a fall.
    contact.set(solid, null, x - radius * ground.nx, y - radius * ground.ny, z - radius * ground.nz, ground.nx, ground.ny, ground.nz, Math.min(depth, 0.02), grip);
    contact.bear(dt, mass * 9000, mass * 260, Infinity);
    contacts.push(contact);
  }

  /** Moves bodies on, and lets them come to rest. */
  protected drift(solids: Solid[], dt: number, slack = 1) {
    let fastest = 0;
    for (const solid of solids) {
      fastest = Math.max(fastest, Math.abs(solid.vx) + Math.abs(solid.vy) + Math.abs(solid.vz) + 0.3 * (Math.abs(solid.wx) + Math.abs(solid.wy) + Math.abs(solid.wz)));
      solid.move(dt);
    }
    this.still = fastest < SLOW * slack ? this.still + dt : 0;
    this.moved = true;
    if (this.rests) for (const solid of solids) solid.vx = solid.vy = solid.vz = solid.wx = solid.wy = solid.wz = 0;
  }
}

/** Metres of a trunk or a post, by its kind: newton metres that its foot holds, kilograms, and radians that it leans before it breaks. */
function wood({ kind, width, depth, bottom, top }: Obstacle) {
  const height = top - bottom;
  const thick = 2 * Math.min(width, depth);
  const [bears, density, form] = kind === 'pole' ? [40e6, 750, 1] : kind === 'bush' ? [16e6, 900, 0.7] : [50e6, 1000, 0.55];
  return {
    height, thick,
    foot: (bears * Math.PI * thick ** 3) / 32,
    mass: Math.max(0.4, (Math.PI / 4) * thick * thick * height * density * form * (kind === 'tree' ? 1.25 : 1)),
    breaks: kind === 'bush' ? 1.2 : 0.16,
  };
}

/** How much more a trunk holds against a car, since the part above the blow is too heavy to go along at once. */
const STEADIES = 1.4;

/** What stands on a foot in the ground: a tree, a bush, a pole, a sign or a fence post. */
export class Standing extends Struck {
  private readonly solid = new Solid();
  private readonly hinges = [new Push(), new Push()];
  /** Newton metres that the foot still holds, and radians that it leans. */
  private holds: number;
  private leans = 0;
  private readonly breaks: number;
  private readonly height: number;
  private readonly mass: number;
  private readonly thick: number;
  private isLoose = false;
  /** The crown of a tree keeps its trunk off the ground. */
  private readonly crown: number;
  private readonly foot: [number, number, number];

  constructor(thing: Obstacle, foot: number) {
    super(thing);
    const about = wood(thing);
    const { kind } = thing;
    const height = (this.height = thing.top - foot);
    this.thick = about.thick;
    this.mass = kind === 'post' ? 26 : kind === 'sign' ? 19 : about.mass;
    // Soil lets go of a fence post before that breaks. A sign stands on a thin tube.
    this.holds = kind === 'post' ? 9000 : kind === 'sign' ? 5500 : kind === 'wall' ? Infinity : about.foot;
    if (kind === 'tree' || kind === 'pole') this.holds *= STEADIES;
    this.breaks = kind === 'post' ? 0.45 : kind === 'sign' ? 1.35 : about.breaks;
    this.crown = kind === 'tree' ? Math.min(1.6, height * 0.12) : 0;
    this.foot = [thing.x, foot, thing.z];
    const { solid } = this;
    solid.x = thing.x;
    solid.y = foot;
    solid.z = thing.z;
    // The blow is over before the top hears of it. Only about a metre of a trunk goes along until it breaks.
    solid.spinX = solid.spinZ = 1 / (0.3 * Math.max(8, this.mass / height));
    this.shapes.push(rod(solid, [0, 0, 0], [0, height, 0], about.thick / 2, { grip: kind === 'tree' ? 0.55 : 0.4 }));
    this.pieces.push({ name: this.name, solid, at: [0, 0, 0] });
  }

  get isBroken(): boolean {
    return this.isLoose;
  }

  before(dt: number, road: Road, contacts: { solve(): void }[]) {
    const { solid, hinges, height } = this;
    if (this.isLoose) {
      solid.vy -= WEIGHT * dt;
      const half = height / 2;
      this.lie(solid, 0, 0, -half, 0, this.thick / 2, dt, road, 0.6, contacts);
      this.lie(solid, 1, 0, half, 0, this.thick / 2 + this.crown * 0.3, dt, road, 0.6, contacts);
      if (this.crown) this.lie(solid, 2, 0, half * 0.45, 0, this.crown * 0.6, dt, road, 0.6, contacts);
      return;
    }
    const most = this.holds * dt;
    hinges[0].about(solid, null, 1, 0, 0);
    hinges[1].about(solid, null, 0, 0, 1);
    for (const hinge of hinges) {
      hinge.least = -most;
      hinge.most = most;
      contacts.push(hinge);
    }
  }

  after(dt: number) {
    const { solid } = this;
    if (this.isLoose) {
      // Leaves and grass brake it.
      const drag = Math.exp(-dt * (this.crown ? 0.5 : 0.1));
      solid.vx *= drag;
      solid.vz *= drag;
      solid.wx *= drag;
      solid.wy *= drag;
      solid.wz *= drag;
      return this.drift([solid], dt);
    }
    const leans = Math.hypot(solid.wx, solid.wz) * dt;
    if (leans < 1e-6) {
      solid.wx = solid.wz = 0;
      return;
    }
    solid.turn(solid.wx * dt, 0, solid.wz * dt);
    this.leans += leans;
    this.moved = true;
    if (this.leans > 0.03 && this.how === 'shaken') this.become('bent');
    if (this.leans > this.breaks) this.breakOff();
  }

  /** From now on it flies, about its middle. */
  private breakOff() {
    const { solid, height, mass, thing: { kind } } = this;
    this.isLoose = true;
    const half = height / 2;
    const rx = half * solid.yx,
      ry = half * solid.yy,
      rz = half * solid.yz;
    solid.x += rx;
    solid.y += ry;
    solid.z += rz;
    solid.wx = solid.wy = solid.wz = 0;
    solid.ease = 1 / mass;
    solid.spinX = solid.spinZ = 12 / (mass * height * height);
    solid.spinY = 1 / (mass * Math.max(0.004, 0.125 * this.thick ** 2 + 0.2 * this.crown ** 2));
    this.shapes[0].from = [0, -half, 0];
    this.shapes[0].to = [0, half, 0];
    this.pieces[0].at = [0, -half, 0];
    this.become(kind === 'post' ? 'uprooted' : 'broken');
  }

  /** Where its foot was. */
  get stood() {
    return this.foot;
  }
}

/** A stone that lies there by its own weight. */
export class Stone extends Struck {
  private readonly solid = new Solid();
  private readonly size: number;
  private readonly wet: number;

  constructor(thing: Obstacle, foot: number) {
    super(thing);
    const { width, depth, bottom, top, x, z } = thing;
    const height = top - bottom;
    const size = (this.size = Math.max(0.05, Math.cbrt(width * depth * height * 0.5)));
    const mass = 2600 * 4.2 * size ** 3 * 0.62;
    // It sits in the ground, which has to let go of it first.
    this.wet = Math.min(1.5, 0.7 + size);
    const { solid } = this;
    solid.x = x;
    solid.y = Math.max(foot, bottom) + Math.min(size, height / 2);
    solid.z = z;
    solid.ease = 1 / mass;
    solid.spinX = solid.spinY = solid.spinZ = 1 / (0.45 * mass * size * size);
    this.shapes.push(rod(solid, [0, 0, 0], [0, 0, 0], size, { grip: 0.45 }));
    this.pieces.push({ name: this.name, solid, at: [0, foot - solid.y, 0] });
    this.how = 'knocked';
  }

  before(dt: number, road: Road, contacts: { solve(): void }[]) {
    const { solid } = this;
    solid.vy -= WEIGHT * dt;
    this.lie(solid, 0, 0, 0, 0, this.size, dt, road, this.wet, contacts);
  }

  after(dt: number) {
    const { solid } = this;
    // It is not round.
    const drag = Math.exp(-dt * 2.2);
    solid.wx *= drag;
    solid.wy *= drag;
    solid.wz *= drag;
    this.drift([solid], dt, 2);
  }
}

/** A car that stands beside the road with its handbrake on. */
export class Parked extends Struck {
  private readonly solid = new Solid();
  private readonly half: [number, number, number];
  /** Metres that each of its sides has been pushed in: front, back, left and right. */
  readonly dented = [0, 0, 0, 0];

  constructor(thing: Obstacle, foot: number) {
    super(thing);
    const { width, depth, top, x, z, sine, cosine } = thing;
    const mass = 1000;
    const height = top - foot;
    this.half = [width, 0.36, depth];
    const { solid } = this;
    solid.x = x;
    solid.y = foot + 0.52;
    solid.z = z;
    solid.real = Math.sqrt((1 + cosine) / 2);
    solid.j = Math.sign(sine || 1) * Math.sqrt((1 - cosine) / 2);
    solid.axes();
    solid.ease = 1 / mass;
    solid.spinX = 1 / (mass * 1.35);
    solid.spinY = 1 / (mass * 1.5);
    solid.spinZ = 1 / (mass * 0.42);
    // What a side of it holds in all, shared by the few points that touch it
    this.shapes.push({ solid, box: true, from: [width, 0.33, depth], to: [0, 0, 0], radius: 0, holds: 9000, grip: 0.35 });
    this.shapes.push({ solid, box: true, from: [width * 0.8, 0.22, depth * 0.42], to: [0, height - 0.74, -0.15], radius: 0, holds: 5000, grip: 0.35 });
    this.pieces.push({ name: this.name, solid, at: [0, foot - solid.y, 0] });
    this.how = 'knocked';
  }

  before(dt: number, road: Road, contacts: { solve(): void }[]) {
    const { solid } = this;
    solid.vy -= WEIGHT * dt;
    // Its tyres, of which only the rear ones are held
    for (let i = 0; i < 4; i++) this.lie(solid, i, i % 2 ? 0.7 : -0.7, -0.32, i < 2 ? 1.28 : -1.28, 0.2, dt, road, i < 2 ? 0.4 : 0.75, contacts);
    if (solid.yy < 0.7) for (let i = 0; i < 4; i++) this.lie(solid, 4 + i, i % 2 ? 0.6 : -0.6, 0.72, i < 2 ? 0.4 : -0.9, 0.08, dt, road, 0.45, contacts);
  }

  after(dt: number) {
    this.drift([this.solid], dt);
  }

  /** One of its sides has given way by so much. */
  dent(lx: number, lz: number, deeper: number) {
    const [width, , depth] = this.half;
    const isEnd = Math.abs(lz) / depth > Math.abs(lx) / width;
    const side = isEnd ? (lz > 0 ? 0 : 1) : lx > 0 ? 2 : 3;
    const before = this.dented[side];
    this.dented[side] = Math.min(isEnd ? 0.7 : 0.45, before + deeper);
    if (this.dented[side] !== before) this.news = true;
    const [front, back, left, right] = this.dented;
    const { from, to } = this.shapes[0];
    from[0] = width - (left + right) / 2;
    to[0] = (right - left) / 2;
    from[2] = depth - (front + back) / 2;
    to[2] = (back - front) / 2;
  }
}

/** A stretch of guard rail with its post, which gives way sideways and takes the next ones along. */
export class Railing extends Struck {
  private readonly solid = new Solid();
  private readonly holding = new Push();
  /** Metres that it has given way. */
  away = 0;
  /** From which side the car came. */
  side = 0;
  private readonly from: [number, number];

  constructor(thing: Obstacle, foot: number) {
    super(thing);
    const { x, z, width, depth, bottom, top, sine, cosine } = thing;
    const { solid } = this;
    solid.x = x;
    solid.y = (bottom + top) / 2;
    solid.z = z;
    // Its own y points across the road, the only way in which it moves.
    solid.xx = sine;
    solid.xy = 0;
    solid.xz = cosine;
    solid.yx = cosine;
    solid.yy = 0;
    solid.yz = -sine;
    solid.zx = 0;
    solid.zy = 1;
    solid.zz = 0;
    solid.easeUp = 1 / 70;
    this.from = [x, z];
    this.shapes.push({ solid, box: true, from: [depth, width, (top - bottom) / 2], to: [0, 0, 0], radius: 0, holds: Infinity, grip: 0.3 });
    // The post leans over with it, about its foot.
    this.pieces.push({ name: this.name, solid: this.lean, at: [0, 0, 0] });
    this.lean.x = x;
    this.lean.y = foot;
    this.lean.z = z;
  }

  /** How its post stands, for the picture. */
  private readonly lean = new Solid();

  before(dt: number, _road: Road, contacts: { solve(): void }[]) {
    const { solid, holding, away } = this;
    holding.at(solid, null, solid.x, solid.y, solid.z, solid.yx, 0, solid.yz);
    // Its posts first, and then the pull of the whole length of it
    holding.most = (30000 + 70000 * Math.abs(away)) * dt;
    holding.least = -holding.most;
    contacts.push(holding);
  }

  after(dt: number) {
    const { solid, lean } = this;
    const by = (solid.vx * solid.yx + solid.vz * solid.yz) * dt;
    if (Math.abs(by) < 1e-6) return;
    this.shift(by);
    if (Math.abs(this.away) > 0.02 && this.how === 'shaken') this.become('bent');
    solid.vx *= 0.9;
    solid.vz *= 0.9;
    lean.y += 0;
  }

  shift(by: number) {
    const { solid, lean, from: [x, z], thing: { bottom, top } } = this;
    this.away += by;
    solid.x = x + this.away * solid.yx;
    solid.z = z + this.away * solid.yz;
    const angle = Math.atan2(this.away, (top + bottom) / 2 - lean.y);
    // About the way along the road
    const sine = Math.sin(angle / 2);
    lean.real = Math.cos(angle / 2);
    lean.i = solid.yz * sine;
    lean.j = 0;
    lean.k = -solid.yx * sine;
    lean.axes();
    this.moved = true;
  }
}

/** The wires from one post of a fence to the next. They hold a car until they tear, one after the other. */
export class Wires extends Struck {
  readonly heights: number[];
  readonly torn: boolean[];
  /** How far each has been pulled aside, and where. */
  readonly pulled: number[];
  private readonly places: Solid[];
  /** From which side the car came. */
  side = 0;

  constructor(thing: Obstacle, heights: number[]) {
    super(thing);
    this.heights = heights;
    this.torn = heights.map(() => false);
    this.pulled = heights.map(() => 0);
    this.places = heights.map(() => new Solid());
    this.places.forEach((solid, i) => this.pieces.push({ name: `${this.name}#${i}`, solid, at: [0, 0, 0] }));
  }

  before() {}
  after() {}

  /** Newtons with which a wire pulls back when it is pulled aside by so many metres, so far from its two posts. Negative once it has torn. */
  pull(aside: number, before: number, behind: number): number {
    const [one, two] = [Math.hypot(before, aside), Math.hypot(behind, aside)];
    const longer = one - before + two - behind;
    if (longer > TEARS) return -1;
    // It slides through the staples of the posts beside, so that thirty metres of it stretch.
    const tension = Math.min(5200, 1100 + (780000 * longer) / 30);
    return tension * (aside / one + aside / two);
  }

  tear(i: number) {
    this.torn[i] = true;
    this.strands |= 1 << i;
    this.become('cut');
  }

  drag(i: number, x: number, y: number, z: number) {
    const place = this.places[i];
    place.x = x;
    place.y = y;
    place.z = z;
    this.moved = true;
  }
}
const TEARS = 0.95; // metres that thirty of such wire get longer before it tears
