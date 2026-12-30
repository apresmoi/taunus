// The body of the car when it touches anything but the road under its wheels: a wall, a tree, a cow, the bank of a ditch,
// or the ground with its roof. Each point of its skin (skin.ts) pushes back as far as it holds, and is crushed beyond that.
// All pushes of a step are worked out together (solid.ts), eight hundred times a second.

import type { Ground, Road } from './car';
import { Clatter } from './clatter';
import { Furrows } from './furrows';
import { nearest } from './road';
import { Rigid } from './rigid';
import type { Obstacle } from './scenery';
import { type PartName, Skin } from './skin';
import { Contact, Push, Solid } from './solid';
import { Parked, Railing, type Shape, type Struck, Wires } from './struck';
import type { Surface } from './tyre';
import type { Faults } from './types';
import { type Bent, type Crash, type Hit, type Kind, type Moves } from './wreck';
import { Wreckage } from './wreckage';

const ROUNDS = 10; // times that all pushes of a step are gone through
const OFTEN = 8; // steps from one look around to the next
/** Newtons for each square metre that the ground bears before it gives way under a blow. Estimated for dry firm soil from cone tests, less for what is loose. */
const BEARS: Partial<Record<Surface, number>> = { earth: 700000, gravel: 800000, grass: 450000, sand: 250000, mud: 120000, tilled: 300000 };
/** Sheet metal on tarmac, and on earth, where it digs in. */
const RUBS = { hard: 0.42, soft: 0.48 };
const FOOTPRINT = 0.05; // square metres of a point's share of the skin
const DEEPEST = 0.06; // metres that a point gives way in a step
/** m/s and radians a second below which it comes to rest within about so many seconds, once its body lies on something. */
const SETTLES = { speed: 0.6, spin: 0.9, seconds: 0.12 };
const CRACKS = 0.016; // pascals that a joule of folding sheet makes, times its root, tried out by ear
const FLAT = 1.4; // metres from which on there is nothing left of it to be crushed
const TOUCHES = 0.004; // metres from which on something is as good as touched
const STANDS = 0.8; // cosine of how far the ground may lean from the car's own way up for a wheel to stand on it
/** m/s² that a passenger feels as a crash, and as a blow of something that it runs into, and seconds of quiet after which it is over. */
const CRASH = { from: 3 * 9.81, blow: 0.4 * 9.81, quiet: 0.25, longest: 6 };
const FRONT: PartName[] = ['bumper', 'valance', 'grille', 'lip'];
const REAR: PartName[] = ['tail', 'apron', 'panel'];
const SIDES: PartName[] = ['sill', 'wheel', 'door', 'belt'];
/** The four corners of the car over which it looks for the ground, in metres of its models. */
const CORNERS = [[0.72, 1.95], [-0.72, 1.95], [0.72, -2.2], [-0.72, -2.2]];

/** A point of the skin that touches something in this step. */
interface Touch {
  point: number;
  /** The next one, if it is between two of them, and how much of the push that gets. */
  next: number;
  share: number;
  contact: Contact;
  /** What it touches: a thing that moves or has given way, something that stands fast, or the ground. */
  struck: Struck | null;
  shape: Shape | null;
  /** Newtons that the other side holds. */
  other: number;
  /** The way of the push in the axes of the car. */
  nx: number;
  ny: number;
  nz: number;
  isGround: boolean;
}

export class Shell extends Rigid {
  readonly skin: Skin;
  wreckage = new Wreckage();
  private furrows: Furrows;
  private readonly clatter = new Clatter();
  sumpSplit = false;
  /** Whether the windscreen has burst. */
  glassBroken = false;
  /** Metres that each side has been pushed in at most. */
  readonly crushed = { front: 0, rear: 0, left: 0, right: 0 };
  /** Metres that the place of each wheel has been pushed back and in, front left, front right, rear left and rear right. */
  readonly knocked = [0, 1, 2, 3].map(() => ({ back: 0, in: 0 }));
  touching = false;
  /** Whether the wires of a fence hold it. */
  private isCaught = false;
  crashed = false;
  /** The last crash, once it is over. */
  crash: Crash | null = null;
  /** How much the pushes of the last step have changed its speed along its own way up. */
  protected knock = 0;
  private readonly self = new Solid();
  private readonly ground: Ground = { height: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' };
  private readonly heights = [0, 0, 0, 0];
  /** Where the middle of each ball under the skin is in the world. */
  private readonly places: Float64Array;
  private readonly pool: Touch[] = [];
  private readonly touches: Touch[] = [];
  private readonly solving: { solve(): void }[] = [];
  /** Newtons that each point bears that touches something. */
  private readonly bearing = new Float64Array(2048);
  private steps = 0;
  private turn = 0;
  /** What the running crash is like so far. */
  private record: (Crash & { quiet: number; vx: number; vz: number; felt: number[]; turned: number }) | null = null;
  private scrape = 0;
  private impact = 0;
  private previous = 0;
  private thud = 0;
  private panel = 0;
  private glass = 0;
  /** Joules that have gone into folding sheets lately. */
  private folding = 0;
  private low = 0;
  private middle = 0;
  private high = 0;

  constructor(body: 'coupe' | 'saloon', private readonly heightAboveRoad: number, private readonly ahead: number) {
    super();
    this.skin = new Skin(body, heightAboveRoad, ahead);
    this.places = new Float64Array(3 * this.skin.count);
    this.furrows = new Furrows(this.skin.count);
  }

  // Estimated damped panel modes at 68, 420 and 3100 Hz. Excite them with changes in load and sliding work.
  protected metal(dt: number, noise: number) {
    const drive = this.impact - this.previous;
    this.previous = this.impact;
    this.low += dt * (427 * (drive - this.thud) - 36 * this.low) + drive;
    this.thud += dt * 427 * this.low;
    this.middle += dt * (2640 * (noise * this.scrape - this.panel) - 92 * this.middle) + drive;
    this.panel += dt * 2640 * this.middle;
    // Sheets that fold crack some thousand times a second, the louder the more of them do.
    this.folding *= 1 - dt / 0.018;
    const crack = Math.abs(noise) > 0.95 ? noise * Math.sqrt(this.folding) * CRACKS : 0;
    this.low += 0.35 * crack;
    this.middle += 1.3 * crack;
    this.high += dt * (19478 * (noise * Math.max(0, this.impact - 0.6) - this.glass) - 230 * this.high) + 6 * crack;
    this.glass += dt * 19478 * this.high;
    return this.thud + 0.35 * this.panel + 0.035 * this.glass + this.clatter.step(dt, noise);
  }

  /** Works out all that it touches, and what that does to its speed. */
  protected collide(road: Road, isRoute: boolean, faults: Faults, dt: number, bump: number) {
    const { self, solving, touches, wreckage } = this;
    this.enter();
    this.impact = bump;
    this.scrape = 0;
    this.touching = this.isCaught = false;
    solving.length = touches.length = 0;
    this.turn = 0;
    const [vx, vy, vz] = [self.vx, self.vy, self.vz];
    this.reachGround(road);
    const isOutside = isRoute || wreckage.extra.length > 0;
    const onGround = touches.length;
    if (isOutside) this.reachThings(road, isRoute, dt);
    const meets = touches.length > onGround || this.isCaught;
    if (touches.length || solving.length) {
      this.bear(dt);
      for (const { contact } of touches) solving.push(contact);
      for (let round = 0; round < ROUNDS; round++) for (let i = 0; i < solving.length; i++) solving[i].solve();
      this.giveWay(dt);
    }
    // What it has thrown into the air falls down even if the car touches nothing any more.
    if (isOutside && wreckage.struck.length) {
      wreckage.after(dt);
      this.listen();
    }
    if (this.touching) this.settle(dt);
    this.knock = (self.vx - vx) * this.yx + (self.vy - vy) * this.yy + (self.vz - vz) * this.yz;
    this.leave();
    this.write(Math.hypot(self.vx - vx, self.vy - vy, self.vz - vz) / dt, meets, vx, vz, dt);
    this.drain(faults, dt);
    this.steps++;
  }

  /** The stiff body for the pushes, as the car is now. */
  private enter() {
    const { self } = this;
    self.x = this.x;
    self.y = this.y + this.heightAboveRoad;
    self.z = this.z;
    self.xx = this.xx;
    self.xy = this.xy;
    self.xz = this.xz;
    self.yx = this.yx;
    self.yy = this.yy;
    self.yz = this.yz;
    self.zx = this.zx;
    self.zy = this.zy;
    self.zz = this.zz;
    self.vx = this.vx;
    self.vy = this.vertical;
    self.vz = this.vz;
    const x = -this.pitchRate,
      y = this.yawRate,
      z = this.rollRate;
    self.wx = x * this.xx + y * this.yx + z * this.zx;
    self.wy = x * this.xy + y * this.yy + z * this.zy;
    self.wz = x * this.xz + y * this.yz + z * this.zz;
    // The wheels hang on their springs, so that the body goes up and down without them.
    self.ease = 1 / this.weight;
    self.easeUp = 1 / this.sprung - 1 / this.weight;
    self.spinX = 1 / this.pitchInertia;
    self.spinY = 1 / this.yawInertia;
    self.spinZ = 1 / this.rollInertia;
  }

  /** Kilograms of the body without the wheels. */
  protected sprung = 1;

  private leave() {
    const { self } = this;
    this.vx = self.vx;
    this.vertical = self.vy;
    this.vz = self.vz;
    this.pitchRate = -(self.wx * this.xx + self.wy * this.xy + self.wz * this.xz);
    this.yawRate = self.wx * this.yx + self.wy * this.yy + self.wz * this.yz;
    this.rollRate = self.wx * this.zx + self.wy * this.zy + self.wz * this.zz;
  }

  private touch(point: number, struck: Struck | null, shape: Shape | null, isGround: boolean): Touch {
    let one = this.pool[this.turn];
    if (!one) this.pool.push((one = { point: 0, next: 0, share: 0, contact: new Contact(), struck: null, shape: null, other: 0, nx: 0, ny: 0, nz: 0, isGround: false }));
    this.turn++;
    one.point = one.next = point;
    one.share = 0;
    one.struck = struck;
    one.shape = shape;
    one.isGround = isGround;
    one.other = Infinity;
    this.touches.push(one);
    return one;
  }

  /** Where the points of the skin are in the world. */
  private spread() {
    const { places, self, skin: { rest, pushed, count } } = this;
    for (let i = 0; i < 3 * count; i += 3) {
      const x = rest[i] + pushed[i],
        y = rest[i + 1] + pushed[i + 1],
        z = rest[i + 2] + pushed[i + 2];
      places[i] = self.x + x * self.xx + y * self.yx + z * self.zx;
      places[i + 1] = self.y + x * self.xy + y * self.yy + z * self.zy;
      places[i + 2] = self.z + x * self.xz + y * self.yz + z * self.zz;
    }
  }

  /** Metres that a point may come closer to something within a step. */
  private get margin(): number {
    const { self } = this;
    return TOUCHES + (Math.abs(self.vx) + Math.abs(self.vy) + Math.abs(self.vz) + 2.4 * (Math.abs(self.wx) + Math.abs(self.wy) + Math.abs(self.wz))) / 800;
  }

  // The ground

  private reachGround(road: Road) {
    const { self, skin, heights, ground, steps } = this;
    const { rest, pushed, radius, sunk, count } = skin;
    for (let i = 0; i < 4; i++) {
      const x = CORNERS[i][0],
        z = CORNERS[i][1] - this.ahead;
      road(self.x + x * self.xx + z * self.zx, self.z + x * self.xz + z * self.zz, ground);
      heights[i] = ground.height;
    }
    const upright = self.yy > 0.9;
    const top = Math.max(...heights) + 0.35;
    // What lies between the corners is hardly higher than what lies between their heights.
    const slack = this.margin + 0.03;
    for (let i = 0; i < count; i++) {
      const at = 3 * i;
      const x = rest[at] + pushed[at],
        y = rest[at + 1] + pushed[at + 1],
        z = rest[at + 2] + pushed[at + 2];
      const wy = self.y + x * self.xy + y * self.yy + z * self.zy;
      let floor = top;
      if (upright) {
        const left = (x / 0.72 + 1) / 2,
          front = (z + this.ahead + 2.2) / 4.15;
        floor = front * (left * heights[0] + (1 - left) * heights[1]) + (1 - front) * (left * heights[2] + (1 - left) * heights[3]) + slack;
      }
      // Some are looked at in turn whatever the corners say, and the sump always: it hangs the lowest.
      if (wy - radius[i] > floor && i !== skin.sump && (y > -0.1 || (i + steps) % 23)) {
        sunk[i] = 0;
        continue;
      }
      const wx = self.x + x * self.xx + y * self.yx + z * self.zx,
        wz = self.z + x * self.xz + y * self.yz + z * self.zz;
      road(wx, wz, ground);
      // What pushes a wheel up is the business of its tyre, however flat that is.
      if (skin.part[i] === 'wheel' && ground.nx * self.yx + ground.ny * self.yy + ground.nz * self.yz > STANDS) continue;
      const bears = BEARS[ground.surface];
      const depth = (ground.height - sunk[i] - wy) * ground.ny + radius[i];
      if (depth < -this.margin) {
        if (depth < -0.06) sunk[i] = 0;
        continue;
      }
      const one = this.touch(i, null, null, true);
      const { nx, ny, nz } = ground;
      // Earth holds more the deeper something is in it, as more of that touches it.
      one.other = bears ? bears * Math.min(FOOTPRINT, 6.3 * radius[i] * (0.012 + sunk[i] + Math.max(0, depth))) : Infinity;
      const digs = bears ? RUBS.soft + 0.9 * Math.min(0.2, sunk[i]) : RUBS.hard;
      one.contact.set(self, null, wx - radius[i] * nx, wy - radius[i] * ny, wz - radius[i] * nz, nx, ny, nz, depth, digs);
    }
  }

  // Things beside the road

  private reachThings(road: Road, isRoute: boolean, dt: number) {
    const { self, wreckage, steps } = this;
    if (steps % OFTEN === 0) {
      wreckage.look(isRoute ? nearest(self.x, self.z) : null, self.x, self.z);
      if (steps % 800 === 0) wreckage.tidy(self.x, self.z);
    }
    wreckage.wake(self.x, self.z, Math.hypot(self.vx, self.vz));
    wreckage.before(dt, road, this.solving);
    if (!wreckage.fixed.length && !wreckage.struck.length) return;
    this.spread();
    for (const thing of wreckage.fixed) this.meetWall(thing);
    for (const struck of wreckage.struck) {
      if (struck instanceof Wires) this.meetWires(struck, dt);
      else if (struck instanceof Railing) this.meetRail(struck, dt);
      else for (const shape of struck.shapes) if (shape.box) this.meetBox(struck, shape, dt);
        else this.meetRod(struck, shape, dt);
    }
  }

  private meetWall(thing: Obstacle) {
    const { self, places, skin: { radius, count }, margin } = this;
    const { x, z, sine, cosine, width, depth, bottom, top } = thing;
    // Whoever has been put down inside of something gets out without a crash.
    const [mx, mz] = [self.x - x, self.z - z];
    if (Math.abs(mx * cosine - mz * sine) < width && Math.abs(mz * cosine + mx * sine) < depth && self.y < top) return;
    for (let i = 0; i < count; i++) {
      const px = places[3 * i],
        py = places[3 * i + 1],
        pz = places[3 * i + 2];
      const reach = radius[i] + margin;
      if (py > top + reach || py < bottom - reach) continue;
      const dx = px - x,
        dz = pz - z;
      const across = dx * cosine - dz * sine;
      if (Math.abs(across) > width + reach) continue;
      const along = dz * cosine + dx * sine;
      if (Math.abs(along) > depth + reach) continue;
      const cx = Math.max(-width, Math.min(width, across)),
        cz = Math.max(-depth, Math.min(depth, along)),
        cy = Math.max(bottom, Math.min(top, py));
      let nx = across - cx,
        ny = py - cy,
        nz = along - cz;
      let away = Math.sqrt(nx * nx + ny * ny + nz * nz);
      if (away > reach) continue;
      if (away > 1e-5) {
        nx /= away;
        ny /= away;
        nz /= away;
      } else {
        // It has got inside. The nearest way out is the one that it came.
        const sideways = width - Math.abs(across),
          endways = depth - Math.abs(along);
        nx = ny = nz = 0;
        if (sideways < endways) nx = Math.sign(across) || 1;
        else nz = Math.sign(along) || 1;
        away = -Math.min(sideways, endways);
      }
      const wx = nx * cosine + nz * sine,
        wz = nz * cosine - nx * sine;
      const one = this.touch(i, null, null, false);
      one.contact.set(self, null, px - radius[i] * wx, py - radius[i] * ny, pz - radius[i] * wz, wx, ny, wz, radius[i] - away, 0.4);
    }
  }

  private meetRod(struck: Struck, shape: Shape, dt: number) {
    const { self, places, skin: { radius, links } } = this;
    const { solid, from, to } = shape;
    const margin = this.margin + (Math.abs(solid.vx) + Math.abs(solid.vy) + Math.abs(solid.vz)) * dt;
    const ax = solid.x + from[0] * solid.xx + from[1] * solid.yx + from[2] * solid.zx,
      ay = solid.y + from[0] * solid.xy + from[1] * solid.yy + from[2] * solid.zy,
      az = solid.z + from[0] * solid.xz + from[1] * solid.yz + from[2] * solid.zz;
    const bx = solid.x + to[0] * solid.xx + to[1] * solid.yx + to[2] * solid.zx - ax,
      by = solid.y + to[0] * solid.xy + to[1] * solid.yy + to[2] * solid.zy - ay,
      bz = solid.z + to[0] * solid.xz + to[1] * solid.yz + to[2] * solid.zz - az;
    const long = bx * bx + by * by + bz * bz;
    // Far from all of the car?
    const mx = self.x - ax,
      my = self.y - ay,
      mz = self.z - az;
    const near = long ? Math.max(0, Math.min(1, (mx * bx + my * by + mz * bz) / long)) : 0;
    if (Math.hypot(mx - near * bx, my - near * by, mz - near * bz) > 2.6 + shape.radius + margin) return;
    // Each rod between two points of the skin, and where the two rods are closest to each other
    for (let k = 0; k < links.length; k++) {
      const { one, two, goesOn } = links[k];
      const px = places[3 * one] - ax,
        py = places[3 * one + 1] - ay,
        pz = places[3 * one + 2] - az;
      const dx = places[3 * two] - ax - px,
        dy = places[3 * two + 1] - ay - py,
        dz = places[3 * two + 2] - az - pz;
      const own = dx * dx + dy * dy + dz * dz;
      const reach = Math.max(radius[one], radius[two]) + shape.radius + margin;
      // Its middle is too far away?
      const hx = px + dx / 2,
        hy = py + dy / 2,
        hz = pz + dz / 2;
      const over = long ? Math.max(0, Math.min(1, (hx * bx + hy * by + hz * bz) / long)) : 0;
      if ((hx - over * bx) ** 2 + (hy - over * by) ** 2 + (hz - over * bz) ** 2 > (reach + Math.sqrt(own) / 2) ** 2) continue;
      const between = dx * bx + dy * by + dz * bz;
      const ahead = px * dx + py * dy + pz * dz,
        along = px * bx + py * by + pz * bz;
      const spread = own * long - between * between;
      let share = own < 1e-9 ? 0 : spread > 1e-9 ? Math.max(0, Math.min(1, (between * along - ahead * long) / spread)) : 0.5;
      let where = long ? (along + share * between) / long : 0;
      if (where < 0 || where > 1 || !long) {
        where = Math.max(0, Math.min(1, where));
        if (own > 1e-9) share = Math.max(0, Math.min(1, (where * between - ahead) / own));
      }
      if (share > 0.999 && goesOn) continue; // the next one begins there
      let nx = px + share * dx - where * bx,
        ny = py + share * dy - where * by,
        nz = pz + share * dz - where * bz;
      const thick = radius[one] + share * (radius[two] - radius[one]);
      const away = Math.sqrt(nx * nx + ny * ny + nz * nz) || 1e-6;
      if (away > thick + shape.radius + margin) continue;
      nx /= away;
      ny /= away;
      nz /= away;
      const touch = this.meet(one, struck, shape, ax + px + share * dx - thick * nx, ay + py + share * dy - thick * ny, az + pz + share * dz - thick * nz, nx, ny, nz, thick + shape.radius - away);
      touch.next = two;
      touch.share = share;
    }
  }

  private meetBox(struck: Struck, shape: Shape, dt: number) {
    const { self, places, skin: { radius, count } } = this;
    const { solid, from: half, to } = shape;
    const margin = this.margin + (Math.abs(solid.vx) + Math.abs(solid.vz)) * dt;
    const ox = solid.x + to[0] * solid.xx + to[1] * solid.yx + to[2] * solid.zx,
      oy = solid.y + to[0] * solid.xy + to[1] * solid.yy + to[2] * solid.zy,
      oz = solid.z + to[0] * solid.xz + to[1] * solid.yz + to[2] * solid.zz;
    if (Math.hypot(self.x - ox, self.z - oz) > 2.6 + Math.hypot(...half) + margin) return;
    for (let i = 0; i < count; i++) {
      const dx = places[3 * i] - ox,
        dy = places[3 * i + 1] - oy,
        dz = places[3 * i + 2] - oz;
      const reach = radius[i] + margin;
      const x = dx * solid.xx + dy * solid.xy + dz * solid.xz;
      if (Math.abs(x) > half[0] + reach) continue;
      const y = dx * solid.yx + dy * solid.yy + dz * solid.yz;
      if (Math.abs(y) > half[1] + reach) continue;
      const z = dx * solid.zx + dy * solid.zy + dz * solid.zz;
      if (Math.abs(z) > half[2] + reach) continue;
      const cx = Math.max(-half[0], Math.min(half[0], x)),
        cy = Math.max(-half[1], Math.min(half[1], y)),
        cz = Math.max(-half[2], Math.min(half[2], z));
      let nx = x - cx,
        ny = y - cy,
        nz = z - cz;
      let away = Math.sqrt(nx * nx + ny * ny + nz * nz);
      if (away > reach) continue;
      if (away > 1e-5) {
        nx /= away;
        ny /= away;
        nz /= away;
      } else {
        const sideways = half[0] - Math.abs(x),
          endways = half[2] - Math.abs(z);
        nx = ny = nz = 0;
        if (sideways < endways) nx = Math.sign(x) || 1;
        else nz = Math.sign(z) || 1;
        away = -Math.min(sideways, endways);
      }
      const wx = nx * solid.xx + ny * solid.yx + nz * solid.zx,
        wy = nx * solid.xy + ny * solid.yy + nz * solid.zy,
        wz = nx * solid.xz + ny * solid.yz + nz * solid.zz;
      this.meet(i, struck, shape, places[3 * i] - radius[i] * wx, places[3 * i + 1] - radius[i] * wy, places[3 * i + 2] - radius[i] * wz, wx, wy, wz, radius[i] - away);
    }
  }

  /** A guard rail runs on without an end, however its posts have given way. */
  private meetRail(struck: Railing, dt: number) {
    const { places, skin: { radius, count }, self } = this;
    const [shape] = struck.shapes;
    const { solid, from: [half, thick, tall] } = shape;
    const margin = this.margin + Math.hypot(solid.vx, solid.vz) * dt;
    if (Math.hypot(self.x - solid.x, self.z - solid.z) > 2.6 + half + margin) return;
    const [before, behind] = this.wreckage.besideRail(struck);
    const side = (struck.side ||= Math.sign((self.x - solid.x) * solid.yx + (self.z - solid.z) * solid.yz) || 1);
    for (let i = 0; i < count; i++) {
      const dx = places[3 * i] - solid.x,
        dz = places[3 * i + 2] - solid.z;
      const along = dx * solid.xx + dz * solid.xz;
      if (Math.abs(along) > half) continue;
      const over = Math.max(0, Math.abs(places[3 * i + 1] - solid.y) - tall);
      if (over >= radius[i]) continue;
      const bow = along > 0 ? ((behind - struck.away) / 2) * (along / half) : ((before - struck.away) / 2) * (-along / half);
      const across = dx * solid.yx + dz * solid.yz - bow;
      const depth = Math.sqrt(radius[i] * radius[i] - over * over) + thick - side * across;
      if (depth < -margin || depth > 0.6) continue;
      const nx = side * solid.yx,
        nz = side * solid.yz;
      this.meet(i, struck, shape, places[3 * i] - radius[i] * nx, places[3 * i + 1], places[3 * i + 2] - radius[i] * nz, nx, 0, nz, depth);
    }
  }

  private meet(i: number, struck: Struck, shape: Shape, x: number, y: number, z: number, nx: number, ny: number, nz: number, depth: number) {
    const one = this.touch(i, struck, shape, false);
    one.other = shape.holds;
    one.contact.set(this.self, shape.solid, x, y, z, nx, ny, nz, depth, shape.grip);
    return one;
  }

  /** Each wire of a fence holds the point that has pushed it the farthest. */
  private meetWires(fence: Wires, dt: number) {
    const { places, self, skin: { radius, count } } = this;
    const { thing: { x, z, sine, cosine, depth: half }, heights, torn } = fence;
    const across = (px: number, pz: number) => (px - x) * cosine - (pz - z) * sine;
    fence.side ||= Math.sign(across(self.x, self.z)) || 1;
    const { side } = fence;
    const [one, two] = this.wreckage.postsOf(fence);
    const foot = this.wreckage.footOf(fence);
    for (let strand = 0; strand < heights.length; strand++) {
      if (torn[strand]) continue;
      const y = foot + heights[strand];
      let deepest = 0,
        point = -1,
        where = 0;
      for (let i = 0; i < count; i++) {
        if (Math.abs(places[3 * i + 1] - y) > radius[i] + 0.05) continue;
        const along = (places[3 * i] - x) * sine + (places[3 * i + 2] - z) * cosine;
        if (Math.abs(along) > half) continue;
        const beyond = radius[i] - side * across(places[3 * i], places[3 * i + 2]);
        if (beyond <= deepest) continue;
        deepest = beyond;
        point = i;
        where = along;
      }
      if (point < 0) continue;
      const pull = fence.pull(deepest, half + where + one, half - where + two);
      if (pull < 0) {
        fence.tear(strand);
        continue;
      }
      const nx = side * cosine,
        nz = -side * sine;
      const px = places[3 * point] - radius[point] * nx,
        pz = places[3 * point + 2] - radius[point] * nz;
      const hold = new Push();
      hold.at(self, null, px, places[3 * point + 1], pz, nx, 0, nz);
      hold.most = pull * dt;
      this.solving.push(hold);
      fence.drag(strand, px, y, pz);
      if (!fence.push[0]) fence.hit(px, y, pz, -nx, 0, -nz);
      this.touching = this.isCaught = true;
      this.scrape += 0.4;
    }
  }

  // What gives way

  /** How much each point bears at most before it is crushed. */
  private bear(dt: number) {
    const { touches, bearing, skin } = this;
    touches.forEach((one, p) => {
      const { contact, point, next, share, other, shape } = one;
      one.nx = contact.nx * this.xx + contact.ny * this.xy + contact.nz * this.xz;
      one.ny = contact.nx * this.yx + contact.ny * this.yy + contact.nz * this.yz;
      one.nz = contact.nx * this.zx + contact.ny * this.zy + contact.nz * this.zz;
      let holds = skin.holds(point, one.nx, one.ny, one.nz);
      // Halfway between two points both of them have to go along as far.
      if (share) holds = ((1 - share) * holds + share * skin.holds(next, one.nx, one.ny, one.nz)) / ((1 - share) ** 2 + share ** 2);
      bearing[p] = holds * skin.factor[share > 0.5 ? next : point];
      const most = Math.min(bearing[p], other);
      const stiffness = skin.stiffness(most);
      const soft = shape?.soft;
      if (soft) contact.bear(dt, (soft[0] * stiffness) / (soft[0] + stiffness), soft[1], most);
      else contact.bear(dt, stiffness, 0, most);
    });
  }

  private giveWay(dt: number) {
    const { touches, bearing, skin } = this;
    for (let p = 0; p < touches.length; p++) {
      const { point, next, share, contact, struck, shape, other, nx, ny, nz, isGround } = touches[p];
      const force = contact.force(dt);
      if (isGround && other < Infinity && skin.sunk[point] > 0) {
        // It climbs out of the furrow that it draws as far as nothing keeps it down.
        skin.sunk[point] = Math.max(0, skin.sunk[point] - 0.25 * contact.slip * dt * (1 - Math.min(1, force / other)));
      }
      if (force <= 0) continue;
      if (isGround) {
        const isSoft = other < Infinity;
        skin.rub(point, isSoft, contact.slip * dt, force * dt);
        if (isSoft) this.furrows.dig(point, contact.x, contact.z, skin.radius[point], skin.sunk[point], this.steps);
      }
      this.touching = true;
      if (force > 25000 || (this.record && force > 6000)) this.crashed = true;
      this.impact += force / 110000;
      this.scrape += Math.sqrt((contact.rub / dt) * contact.slip) / 150;
      if (struck) {
        const { normal } = contact;
        struck.hit(contact.x, contact.y, contact.z, -normal.sum * contact.nx, -normal.sum * contact.ny, -normal.sum * contact.nz);
      }
      // What has got deep into something at once, such as over the edge of a bank, comes out of it bit by bit.
      const flow = Math.min(DEEPEST, contact.flow(dt));
      if (flow <= 0 || skin.crush[point] > FLAT) continue;
      if (bearing[p] <= other) {
        const both = (1 - share) ** 2 + share ** 2;
        let work = share < 1 ? skin.yield(point, nx, ny, nz, ((1 - share) * flow) / both) : 0;
        if (share) work += skin.yield(next, nx, ny, nz, (share * flow) / both);
        skin.pay(share > 0.5 ? next : point, work, force * flow);
        this.folding += force * flow;
        const part = skin.part[point];
        if (part === 'windscreen' && skin.crush[point] > 0.012 && !this.glassBroken) {
          this.glassBroken = true;
          this.clatter.burst();
        }
        if (point === skin.sump && skin.crush[point] > 0.025) this.sumpSplit = true;
      } else if (isGround) skin.sunk[point] += flow;
      else if (struck instanceof Parked && shape) {
        const { solid } = shape;
        const x = contact.x - solid.x,
          y = contact.y - solid.y,
          z = contact.z - solid.z;
        struck.dent(x * solid.xx + y * solid.xy + z * solid.xz, x * solid.zx + y * solid.zy + z * solid.zz, flow);
      }
    }
    if (skin.hasChanged) {
      skin.settle();
      this.measure();
    }
  }

  /** What breaks beside the road is heard, too. */
  private listen() {
    for (const one of this.wreckage.struck) {
      const { heard, how, strands, thing } = one;
      if (heard === how + strands) continue;
      const isFirst = !heard;
      if (how === 'cut') this.clatter.snap();
      else if (how === 'broken') this.clatter.splinter(2 * Math.min(thing.width, thing.depth));
      else if (thing.kind === 'cow') {
        if (Math.hypot(...one.push) < 250) continue; // until she lands on it
        if (isFirst) this.clatter.thud(Math.hypot(this.vx, this.vz) * 160);
      }
      one.heard = how + strands;
    }
  }

  /** Bent sheets rub on each other, so that a wreck does not rock for long. */
  private settle(dt: number) {
    const { self } = this;
    if (Math.abs(self.vx) + Math.abs(self.vy) + Math.abs(self.vz) > SETTLES.speed || Math.abs(self.wx) + Math.abs(self.wy) + Math.abs(self.wz) > SETTLES.spin) return;
    const stays = Math.exp(-dt / SETTLES.seconds);
    self.wx *= stays;
    self.wy *= stays;
    self.wz *= stays;
    self.vx *= stays;
    self.vy *= stays;
    self.vz *= stays;
  }

  private measure() {
    const { skin, crushed } = this;
    crushed.front = skin.deepest(...FRONT);
    crushed.rear = skin.deepest(...REAR);
    crushed.left = crushed.right = 0;
    for (const one of this.knocked) one.back = one.in = 0;
    for (let i = 0; i < skin.count; i++) {
      if (!SIDES.includes(skin.part[i])) continue;
      const isLeft = skin.rest[3 * i] > 0;
      const side = isLeft ? 'left' : 'right';
      crushed[side] = Math.max(crushed[side], Math.abs(skin.pushed[3 * i]));
      if (skin.part[i] !== 'wheel') continue;
      // Three points stand around each of them.
      const one = this.knocked[(skin.rest[3 * i + 2] > 0 ? 0 : 2) + (isLeft ? 0 : 1)];
      one.back -= skin.pushed[3 * i + 2] / 3;
      one.in += ((isLeft ? -1 : 1) * skin.pushed[3 * i]) / 3;
    }
  }

  /** What leaks out of it. */
  private drain(faults: Faults, dt: number) {
    // Estimated time to drain through a torn pan.
    if (this.sumpSplit) faults.oilLevel = Math.max(0, (faults.oilLevel ?? 1) - dt / 32);
    // Estimated radiator setback and drain time after rupture.
    if (this.crushed.front > 0.23) {
      faults.coolant = Math.max(0, (faults.coolant ?? 1) - dt / 18);
      faults.fanBelt = 0;
    }
    // The coil sits beside the engine, which has come up against what was in front of it by then.
    if (this.crushed.front > 0.55) faults.weakCoil = 0;
  }

  // What it was like

  /** Keeps a record of a crash from the first blow until nothing more happens. `vx` and `vz` are how fast it was before this step, and `meets` whether anything but the ground was in its way. */
  private write(felt: number, meets: boolean, vx: number, vz: number, dt: number) {
    let { record } = this;
    if (!record) {
      if (felt < (meets ? CRASH.blow : CRASH.from) || Math.hypot(vx, vz) < 1.5) return;
      record = this.record = { into: this.into, speed: Math.hypot(vx, vz), lost: 0, lasted: 0, peak: 0, crush: 0, roof: 0, glass: false, rolled: 0, time: 0, quiet: 0, vx, vz, felt: [0, 0, 0], turned: this.roll };
    }
    record.felt[this.steps % 3] = felt;
    record.peak = Math.max(record.peak, Math.min(...record.felt) / 9.81);
    record.time += dt;
    // After a hard blow it doesn't matter any more how something drags along.
    const isBlow = felt > (record.peak * 9.81 > CRASH.from ? 9.81 : CRASH.blow);
    record.quiet = isBlow ? 0 : record.quiet + dt;
    if (isBlow) {
      record.lasted = record.time;
      record.lost = record.speed - (this.vx * record.vx + this.vz * record.vz) / record.speed;
    }
    record.rolled = Math.max(record.rolled, Math.abs(this.roll - record.turned));
    if (record.quiet < CRASH.quiet && record.time < CRASH.longest) return;
    const { into, speed, lost, lasted, peak, rolled, time } = record;
    const { front, rear, left, right } = this.crushed;
    this.crash = { into, speed, lost, lasted, peak, crush: Math.max(front, rear, left, right), roof: this.skin.deepest('roof'), glass: this.glassBroken, rolled, time };
    this.record = null;
  }

  /** What it pushes the hardest. */
  private get into(): Kind | 'ground' {
    let most = 0;
    let into: Kind | 'ground' = this.isCaught ? 'wires' : 'ground';
    for (const { contact, struck, isGround } of this.touches) {
      if (contact.normal.sum <= most || (isGround && this.isCaught)) continue;
      most = contact.normal.sum;
      into = struck ? struck.thing.kind : isGround ? 'ground' : 'wall';
    }
    return into;
  }

  /** Whether a crash is going on. */
  get isCrashing(): boolean {
    return this.record !== null;
  }

  // For the picture

  /** What has happened to things since this was asked last, where those are that move, how the body is bent now, and what it has dug (furrows.ts). */
  tell(time: number): { hits: Hit[]; moves?: Moves; bent?: Bent; dug?: Float32Array<ArrayBuffer>; crash: Crash | null } {
    const { crash, skin } = this;
    this.crash = null;
    return { hits: this.wreckage.news(time), moves: this.wreckage.moves(), bent: skin.hasChanged ? skin.bend() : undefined, dug: this.furrows.news(), crash: crash && { ...crash, time } };
  }

  /** Goes on where another car has left all this behind. */
  takeOver(wreckage: Wreckage) {
    this.wreckage = wreckage;
    this.skin.hasChanged = true; // the picture shows how the one before was bent
  }

  /** Straightens what a crash has bent, and sets up again what it has knocked over. */
  repair() {
    this.skin.repair();
    this.wreckage.clear();
    this.clatter.hush();
    this.furrows = new Furrows(this.skin.count);
    this.sumpSplit = this.glassBroken = this.crashed = false;
    this.record = this.crash = null;
    Object.assign(this.crushed, { front: 0, rear: 0, left: 0, right: 0 });
    for (const one of this.knocked) one.back = one.in = 0;
    this.steps = 0;
  }
}
