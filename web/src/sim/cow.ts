// A cow that is hit by a car. At walking pace she is pushed aside and stays on her legs. When it is faster they are swept
// from under her, and from then on she is twelve pieces that hang together by their joints, five hundred kilograms in all
// (COW in wreck.ts). Weights, reach and stiffness of the joints are estimates.

import type { Road } from './car';
import type { Obstacle } from './scenery';
import { Push, Solid } from './solid';
import { type Shape, Struck } from './struck';
import { COW } from './wreck';

const WEIGHT = 9.81;
/** m/s from which on her legs are swept away. */
const FALLS = 2.4;
const GRIP = 0.6;
/** Flesh gives way by some centimetres, and gives little of that back. */
const FLESH: Pick<Shape, 'box' | 'holds' | 'soft' | 'grip'> = { box: false, holds: Infinity, soft: [190000, 6000], grip: 0.35 };
const STANDS = 0.98; // metres of her middle above the ground

/** How far a joint turns, in radians about the ways ahead, up and to the right, from how she stands, and how stiff it is, in newton metres. */
interface Joint {
  least: [number, number, number];
  most: [number, number, number];
  stiff: number;
}
const joint = (least: Joint['least'], most: Joint['most'], stiff: number): Joint => ({ least, most, stiff });
const spine = joint([-0.35, -0.45, -0.4], [0.35, 0.45, 0.4], 900);
const joints: Record<string, Joint> = {
  chest: spine,
  neck: joint([-0.5, -1, -1.3], [0.5, 1, 0.8], 110),
  head: joint([-0.5, -0.7, -0.8], [0.5, 0.7, 0.6], 35),
  foreleg: joint([-0.6, -0.4, -1.1], [0.6, 0.4, 1.2], 80),
  shin: joint([-0.12, -0.15, -2.1], [0.12, 0.15, 0.05], 20),
  thigh: joint([-0.6, -0.35, -0.9], [0.6, 0.35, 1.4], 110),
  shank: joint([-0.12, -0.15, -0.15], [0.12, 0.15, 1.9], 20),
};

class Link {
  private readonly holds = [new Push(), new Push(), new Push()];
  private readonly turns = [new Push(), new Push(), new Push()];
  private readonly ends = [new Push(), new Push(), new Push()];

  /** `from` is where the joint is on the one before, `to` where on its own limb. */
  constructor(private readonly before: Solid, private readonly limb: Solid, private readonly from: number[], private readonly to: number[], private readonly joint: Joint) {}

  prepare(dt: number, contacts: { solve(): void }[]) {
    const { before, limb, from, to, joint, holds, turns, ends } = this;
    const px = before.x + from[0] * before.xx + from[1] * before.yx + from[2] * before.zx,
      py = before.y + from[0] * before.xy + from[1] * before.yy + from[2] * before.zy,
      pz = before.z + from[0] * before.xz + from[1] * before.yz + from[2] * before.zz;
    const qx = limb.x + to[0] * limb.xx + to[1] * limb.yx + to[2] * limb.zx,
      qy = limb.y + to[0] * limb.xy + to[1] * limb.yy + to[2] * limb.zy,
      qz = limb.z + to[0] * limb.xz + to[1] * limb.yz + to[2] * limb.zz;
    const [x, y, z] = [(px + qx) / 2, (py + qy) / 2, (pz + qz) / 2];
    // Comes together again in some hundredths of a second, and never so fast that this could throw anything.
    const back = (way: number) => Math.max(-1.5, Math.min(1.5, (0.12 * way) / dt));
    holds[0].at(limb, before, x, y, z, 1, 0, 0);
    holds[1].at(limb, before, x, y, z, 0, 1, 0);
    holds[2].at(limb, before, x, y, z, 0, 0, 1);
    holds[0].aim = back(px - qx);
    holds[1].aim = back(py - qy);
    holds[2].aim = back(pz - qz);
    for (const hold of holds) {
      hold.least = -Infinity;
      contacts.push(hold);
    }
    // How the limb is turned against the one before: a quaternion in the axes of that
    const { real: a, i: b, j: c, k: d } = before;
    const { real: e, i: f, j: g, k: h } = limb;
    let r = a * e + b * f + c * g + d * h;
    const sign = r < 0 ? -1 : 1;
    r *= sign;
    const turned = [sign * (a * f - b * e - c * h + d * g), sign * (a * g - c * e - d * f + b * h), sign * (a * h - d * e - b * g + c * f)];
    const half = Math.sqrt(Math.max(0, 1 - r * r));
    const scale = half < 1e-5 ? 2 : (2 * Math.atan2(half, r)) / half;
    const most = joint.stiff * dt;
    for (let axis = 0; axis < 3; axis++) {
      const ax = axis === 0 ? before.xx : axis === 1 ? before.yx : before.zx,
        ay = axis === 0 ? before.xy : axis === 1 ? before.yy : before.zy,
        az = axis === 0 ? before.xz : axis === 1 ? before.yz : before.zz;
      const turn = turns[axis];
      turn.about(limb, before, ax, ay, az);
      turn.least = -most;
      turn.most = most;
      contacts.push(turn);
      const angle = turned[axis] * scale;
      const under = joint.least[axis] - angle,
        over = angle - joint.most[axis];
      if (under < 0 && over < 0) continue;
      const end = ends[axis];
      const way = under > 0 ? 1 : -1;
      end.about(limb, before, way * ax, way * ay, way * az);
      end.aim = Math.min(4, 0.1 * Math.max(under, over) / dt);
      contacts.push(end);
    }
  }
}

export class Cow extends Struck {
  private readonly limbs: Solid[] = [];
  private readonly links: Link[] = [];
  /** While she stands she is one piece. */
  private readonly whole = new Solid();
  private readonly feet = [new Push(), new Push(), new Push(), new Push()];
  private stands = true;
  private readonly size: number;
  /** m/s that a push has given her lately. */
  private pushed = 0;
  private readonly foot: number;

  constructor(thing: Obstacle, foot: number, closing: number, size = 1) {
    super(thing);
    this.size = size;
    this.foot = foot;
    this.how = 'knocked';
    const { x, z, sine, cosine } = thing;
    const { whole } = this;
    whole.x = x;
    whole.y = foot + STANDS * size;
    whole.z = z;
    // Her own x points ahead and z to the right.
    whole.xx = sine;
    whole.xz = cosine;
    whole.zx = -cosine;
    whole.zz = sine;
    const angle = Math.atan2(-cosine, sine);
    whole.real = Math.cos(angle / 2);
    whole.j = Math.sin(angle / 2);
    whole.axes();
    whole.ease = 1 / (500 * size ** 3);
    whole.spinY = 1 / (230 * size ** 5);
    for (const { name, at, end, radius, mass, on } of COW) {
      const solid = new Solid();
      const isLeg = !['rump', 'chest', 'neck', 'head'].includes(name);
      const middle = at.map((value, axis) => (value + end[axis]) / 2);
      const long = Math.hypot(end[0] - at[0], end[1] - at[1], end[2] - at[2]) + radius;
      const kilos = mass * size ** 3;
      const thick = 1 / (0.5 * kilos * (radius * size) ** 2 + 0.004);
      const across = 1 / (kilos * size * size * (radius * radius / 4 + (long * long) / 12) + 0.004);
      solid.ease = 1 / kilos;
      solid.spinX = isLeg ? across : thick;
      solid.spinY = isLeg ? thick : across;
      solid.spinZ = across;
      const local = (place: readonly number[]) => place.map((value, axis) => (value - middle[axis]) * size) as [number, number, number];
      this.place(solid, middle);
      this.limbs.push(solid);
      this.pieces.push({ name: `${this.name}#${this.pieces.length}`, solid, at: local(at) });
      if (on !== null) {
        const before = COW[on];
        const centre = before.at.map((value, axis) => (value + before.end[axis]) / 2);
        const from = at.map((value, axis) => (value - centre[axis]) * size);
        this.links.push(new Link(this.limbs[on], solid, from, local(at), joints[name.split(' ')[0]]));
      }
      this.shapes.push({ ...FLESH, solid: whole, from: this.fromWhole(at), to: this.fromWhole(end), radius: radius * size });
    }
    if (Math.abs(closing) > FALLS) this.fall();
  }

  private fromWhole([ahead, up, right]: readonly number[]): [number, number, number] {
    return [ahead * this.size, (up - STANDS) * this.size, right * this.size];
  }

  /** Puts a piece of her where that is while she stands. */
  private place(solid: Solid, middle: readonly number[]) {
    const { whole } = this;
    const [x, y, z] = this.fromWhole(middle);
    solid.x = whole.x + x * whole.xx + z * whole.zx;
    solid.y = whole.y + y;
    solid.z = whole.z + x * whole.xz + z * whole.zz;
    solid.real = whole.real;
    solid.i = whole.i;
    solid.j = whole.j;
    solid.k = whole.k;
    solid.axes();
  }

  private fall() {
    this.stands = false;
    const { whole, size, limbs } = this;
    COW.forEach(({ at, end, radius }, i) => {
      const middle = at.map((value, axis) => (value + end[axis]) / 2);
      const solid = limbs[i];
      this.place(solid, middle);
      solid.vx = whole.vx + whole.wy * (solid.z - whole.z);
      solid.vz = whole.vz - whole.wy * (solid.x - whole.x);
      solid.wy = whole.wy;
      const local = (place: readonly number[]) => place.map((value, axis) => (value - middle[axis]) * size) as [number, number, number];
      this.shapes[i] = { ...FLESH, solid, from: local(at), to: local(end), radius: radius * size };
    });
    // A fast approach readies the joints before contact. Only a real blow should alert the picture.
    if (this.pushed) this.news = true;
  }

  before(dt: number, road: Road, contacts: { solve(): void }[]) {
    if (this.stands) {
      const { whole, feet, size } = this;
      // Her hooves hold her with half of her weight each way, at the front and at the back.
      const most = 0.35 * 500 * size ** 3 * WEIGHT * dt;
      feet.forEach((foot, i) => {
        const ahead = i < 2 ? 0.7 * size : -0.7 * size;
        foot.at(whole, null, whole.x + ahead * whole.xx, whole.y, whole.z + ahead * whole.xz, i % 2 ? 1 : 0, 0, i % 2 ? 0 : 1);
        foot.least = -most / 2;
        foot.most = most / 2;
        contacts.push(foot);
      });
      return;
    }
    const { limbs, size } = this;
    for (const solid of limbs) solid.vy -= WEIGHT * dt;
    for (const link of this.links) link.prepare(dt, contacts);
    COW.forEach(({ at, end, radius, name }, i) => {
      const middle = [0, 1, 2].map((axis) => (at[axis] + end[axis]) / 2);
      const thick = radius * size;
      this.lie(limbs[i], 2 * i, (end[0] - middle[0]) * size, (end[1] - middle[1]) * size, (end[2] - middle[2]) * size, thick, dt, road, GRIP, contacts);
      if (name === 'rump' || name === 'chest') this.lie(limbs[i], 2 * i + 1, 0, 0, 0, thick, dt, road, GRIP, contacts);
    });
  }

  after(dt: number) {
    if (!this.stands) {
      for (const { wx, wy, wz } of this.limbs) if (!Number.isFinite(wx + wy + wz)) throw Error('A cow has come apart');
      return this.drift(this.limbs, dt, 1.5);
    }
    const { whole } = this;
    const speed = Math.hypot(whole.vx, whole.vz) + 0.6 * Math.abs(whole.wy);
    this.pushed = Math.max(speed, this.pushed * Math.exp(-dt / 0.4));
    whole.vy = 0;
    this.drift([whole], dt);
    if (this.moved) for (const [i, { at, end }] of COW.entries()) this.place(this.limbs[i], at.map((value, axis) => (value + end[axis]) / 2));
    if (this.pushed > FALLS / 2) this.fall();
  }

  /** Metres that she has been carried away. */
  get stood(): [number, number, number] {
    return [this.thing.x, this.foot, this.thing.z];
  }
}
