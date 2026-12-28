import { Rigid } from './rigid';
import { nearest, route } from './road';
import { nearby, type Obstacle } from './scenery';
import type { Ground, Road } from './car';
import type { Faults } from './types';

// Reduced from body/measurements.py, with estimated sump and exhaust clearances.
const skin = [
  [0, 0.14, 1.3],
  [-0.42, 0.13, -1.4],
  ...[-1, 1].flatMap((side) => [
    [side * 0.735, 0.447, 1.984],
    [side * 0.775, 0.539, -2.252],
    [side * 0.82, 0.22, 0.91],
    [side * 0.82, 0.22, -0.91],
    [side * 0.84, 0.75, -1.63],
    [side * 0.81, 0.75, 1.52],
    [side * 0.61, 1.32, -0.92],
    [side * 0.61, 1.32, 0.36],
  ]),
];
function clamp(value: number, extent: number) {
  return Math.max(-extent, Math.min(extent, value));
}
/** Where a blow has bent the sheets for good: metres in the parked model, with a normal of length one into the car. */
export interface Dent {
  x: number;
  y: number;
  z: number;
  nx: number;
  ny: number;
  nz: number;
  depth: number;
  /** Metres from its middle to where the sheet is straight again. */
  reach: number;
  /** Whether that was a post and not a wall. */
  sharp: boolean;
  /** Or the ground. */
  ground: boolean;
}

export const MAX_DENTS = 12;

/** How far two of them lie apart. Even at a corner those on the same face belong together. */
function separation(one: Dent, two: Dent) {
  const away = (one.x - two.x) ** 2 + (one.y - two.y) ** 2 + (one.z - two.z) ** 2;
  return away + 1 - (one.nx * two.nx + one.ny * two.ny + one.nz * two.nz);
}

export class Shell extends Rigid {
  readonly dents: Dent[] = [];
  /** Whether the page has to hear of them again. */
  dentsChanged = false;
  sumpSplit = false;
  /** Metres from the origin of the models up and back to the centre of gravity. */
  private heightAboveRoad = 0;
  private ahead = 0;

  // Estimated local yield, spread and permanent set. Keep the deepest imprint during unloading.
  private dent(x: number, y: number, z: number, nx: number, ny: number, nz: number, depth: number, item?: Obstacle) {
    if (depth < 0.003) return;
    const sharp = !!item && Math.max(item.width, item.depth) < 0.65;
    const reach = sharp ? 0.38 + depth : item ? 1.15 + depth : 0.38 + 1.6 * depth;
    const hit = { x, y, z, nx, ny, nz, depth, reach, sharp, ground: !item };
    let nearest: Dent | undefined;
    let distance = Infinity;
    for (const mark of this.dents) {
      const apart = separation(mark, hit);
      if (apart < distance) {
        nearest = mark;
        distance = apart;
      }
    }
    if (nearest && distance < 0.09) {
      if (nearest.depth >= depth) return;
      nearest.depth = depth;
      nearest.reach = Math.max(nearest.reach, reach);
    } else {
      this.dents.push(hit);
      if (this.dents.length > MAX_DENTS) {
        // Combine the nearest pair, retaining the deeper centre. A later blow on
        // the opposite face must not deepen an unrelated old dent.
        let keep = hit;
        let lose = nearest!;
        for (const one of this.dents) {
          for (const two of this.dents) {
            if (one === two || separation(one, two) >= distance) continue;
            distance = separation(one, two);
            keep = one;
            lose = two;
          }
        }
        if (lose.depth > keep.depth) [keep, lose] = [lose, keep];
        keep.reach = Math.max(keep.reach, lose.reach);
        this.dents.splice(this.dents.indexOf(lose), 1);
      }
    }
    this.dentsChanged = true;
  }

  readonly crushed = { front: 0, rear: 0, left: 0, right: 0 };
  /** Called when something beside the road gives way, with the speed in the world of what hit it. */
  onBreak?: (item: Obstacle, vx: number, vz: number) => void;
  readonly broken = new Set<Obstacle>();
  touching = false;
  crashed = false;
  private readonly ground: Ground = { height: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' };
  private scrape = 0;
  private impact = 0;
  private previous = 0;
  private thud = 0;
  private panel = 0;
  private glass = 0;
  private low = 0;
  private middle = 0;
  private high = 0;

  // Estimated damped panel modes at 68, 420 and 3100 Hz. Excite them with changes in load and sliding work.
  protected metal(dt: number, noise: number) {
    const drive = this.impact - this.previous;
    this.previous = this.impact;
    this.low += dt * (427 * (drive - this.thud) - 36 * this.low) + drive;
    this.thud += dt * 427 * this.low;
    this.middle += dt * (2640 * (noise * this.scrape - this.panel) - 92 * this.middle) + drive;
    this.panel += dt * 2640 * this.middle;
    this.high += dt * (19478 * (noise * Math.max(0, this.impact - 0.6) - this.glass) - 230 * this.high);
    this.glass += dt * 19478 * this.high;
    return this.thud + 0.35 * this.panel + 0.035 * this.glass;
  }

  protected contacts(road: Road, height: number, back: number, faults: Faults, dt: number, bump: number) {
    this.heightAboveRoad = height;
    this.ahead = back;
    this.touching = false;
    this.impact = bump;
    this.scrape = 0;
    const ground = this.ground;
    for (let i = 0; i < skin.length; i++) {
      const point = skin[i];
      const x = point[0],
        y = point[1] - height,
        z = point[2] - back;
      const worldY = this.y + height + x * this.xy + y * this.yy + z * this.zy;
      if (road === route && worldY > this.y + 0.32 && this.yy > 0.96) continue;
      road(this.x + x * this.xx + y * this.yx + z * this.zx, this.z + x * this.xz + y * this.yz + z * this.zz, ground);
      if (worldY < ground.height) this.hit(x, y, z, ground.nx, ground.ny, ground.nz, (ground.height - worldY) * ground.ny, dt);
    }
    if (road === route) {
      const objects = nearby(nearest(this.x, this.z));
      for (let i = 0; i < objects.length; i++) {
        const item = objects[i];
        if (this.broken.has(item)) continue;
        const dx = this.x - item.x,
          dz = this.z - item.z;
        const across = dx * item.cosine - dz * item.sine,
          along = dz * item.cosine + dx * item.sine;
        if (Math.abs(across) > item.width + 3 || Math.abs(along) > item.depth + 3) continue;
        const centre = this.y + height;
        if (centre - 0.42 > item.top || centre + 0.85 < item.bottom) continue;
        // Alternate closest points on the upright obstacle and on the shell. The last projection
        // inside the shell gives a signed distance, retaining the moment arm of a narrow post.
        let x = 0,
          y = 0,
          z = 0;
        for (let pass = 0; pass < 3; pass++) {
          const rx = x * this.xx + y * this.yx + z * this.zx,
            rz = x * this.xz + y * this.yz + z * this.zz;
          const side = clamp(across + rx * item.cosine - rz * item.sine, item.width);
          const end = clamp(along + rz * item.cosine + rx * item.sine, item.depth);
          const wx = side * item.cosine + end * item.sine - dx;
          const wz = end * item.cosine - side * item.sine - dz;
          const wy = Math.max(item.bottom - centre, Math.min(item.top - centre, x * this.xy + y * this.yy + z * this.zy));
          x = wx * this.xx + wy * this.xy + wz * this.xz;
          y = wx * this.yx + wy * this.yy + wz * this.yz;
          z = wx * this.zx + wy * this.zy + wz * this.zz;
          if (pass < 2) {
            x = clamp(x, 0.82);
            z = clamp(z + back + 0.15, 2.19) - back - 0.15;
          }
        }
        const station = z + back;
        const width = y > 0.46 ? 0.62 : (station < -1 ? 0.84 : 0.822) - 0.09 * Math.max(0, station - 1.3);
        const side = width - Math.abs(x);
        // The bumper curves back at each corner, especially ahead of the front wheels.
        const end =
          y > 0.46 ? 0.93 - Math.abs(station + 0.28) : station > 0 ? 2.045 - 0.112 * x * x - station : 2.264 - 0.02 * x * x + station;
        if (side <= 0 || end <= 0 || y < 0.18 - height || y > 1.34 - height) continue;
        const sign = side < end ? -Math.sign(x) : -Math.sign(station + 0.15);
        if (side < end) this.hit(x, y, z, sign * this.xx, sign * this.xy, sign * this.xz, side, dt, item);
        else this.hit(x, y, z, sign * this.zx, sign * this.zy, sign * this.zz, end, dt, item);
      }
    }
    // Estimated time to drain through a torn pan.
    if (this.sumpSplit) faults.oilLevel = Math.max(0, (faults.oilLevel ?? 1) - dt / 32);
    // Estimated radiator setback and drain time after rupture.
    if (this.crushed.front > 0.23) {
      faults.coolant = Math.max(0, (faults.coolant ?? 1) - dt / 18);
      faults.fanBelt = 0;
    }
  }

  private hit(x: number, y: number, z: number, nx: number, ny: number, nz: number, depth: number, dt: number, item?: Obstacle) {
    const ax = this.yawRate * z - this.rollRate * y,
      ay = this.rollRate * x + this.pitchRate * z,
      az = -this.pitchRate * y - this.yawRate * x;
    const vx = this.vx + this.xx * ax + this.yx * ay + this.zx * az;
    const vy = this.vertical + this.xy * ax + this.yy * ay + this.zy * az;
    const vz = this.vz + this.xz * ax + this.yz * ay + this.zz * az;
    const closing = -(vx * nx + vy * ny + vz * nz);
    // Estimated steel on earth. CRASH3 loading envelope for obstacles, stiff elastic unloading
    // from permanent set, with a soft initial bumper stroke.
    let force = Math.max(0, depth * 450000 + closing * 13500);
    let set = 0;
    if (item) {
      const face = Math.abs(nx * this.zx + ny * this.zy + nz * this.zz) > 0.5 ? (z > 0 ? 'front' : 'rear') : x > 0 ? 'left' : 'right';
      const limit = 65000 + depth * (face === 'front' ? 1100000 : 850000);
      force = Math.min(limit, Math.max(0, (depth - this.crushed[face]) * 26000000 + closing * 12000));
      if (closing > 0 && 450 * closing * closing > item.energy) {
        force = Math.min(item.energy / (dt * closing), 880000);
        this.broken.add(item);
        set = Math.min(0.08, item.energy / 120000);
        this.onBreak?.(item, vx, vz);
      } else if (force === limit) {
        set = Math.min(face === 'front' || face === 'rear' ? 0.85 : 0.43, depth - limit / 26000000);
        this.crushed[face] = Math.max(this.crushed[face], set);
      }
    }
    if (force <= 0) return;
    const leftward = nx * this.xx + ny * this.xy + nz * this.xz;
    const upward = nx * this.yx + ny * this.yy + nz * this.yz;
    const ahead = nx * this.zx + ny * this.zy + nz * this.zz;
    // The upright box gives a point inside the shell. Project it back to the undamaged skin.
    const inset = item ? depth : 0;
    if (!item) {
      set = Math.min(0.32, depth * 0.7 + (force - 35000) / 950000);
      if (x === 0 && z > 0 && set > 0.025) this.sumpSplit = true;
    }
    this.dent(x - leftward * inset, y + this.heightAboveRoad - upward * inset, z + this.ahead - ahead * inset,
      leftward, upward, ahead, set, item);
    this.touching = true;
    if (force > 35000) this.crashed = true;
    const sx = vx + nx * closing,
      sy = vy + ny * closing,
      sz = vz + nz * closing;
    const slip = Math.sqrt(sx * sx + sy * sy + sz * sz);
    const friction = Math.min((force * 0.48) / Math.max(0.08, slip), 85 / dt);
    const fx = force * nx - friction * sx,
      fy = force * ny - friction * sy,
      fz = force * nz - friction * sz;
    this.fx += fx;
    this.fy += fy;
    this.fz += fz;
    const left = fx * this.xx + fy * this.xy + fz * this.xz;
    const up = fx * this.yx + fy * this.yy + fz * this.yz;
    const forward = fx * this.zx + fy * this.zy + fz * this.zz;
    this.tx += y * forward - z * up;
    this.ty += z * left - x * forward;
    this.tz += x * up - y * left;
    this.impact += force / 110000;
    this.scrape += Math.sqrt(friction * slip * slip) / 150;
  }
}
