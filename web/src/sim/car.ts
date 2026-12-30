// The car on its four wheels: springs, dampers, a live rear axle and brakes between a body that moves freely in space
// (rigid.ts, shell.ts) and the tyres on the road. Ford's steering and brake dimensions come from the tables used by
// cars.ts. The body advances at 800 Hz, while the wheels turn with the audio clock.

import { cars, type CarSpec, halfTrack, pressures, wheelbase } from './cars';
import { Drivetrain } from './drivetrain';
import { route } from './road';
import { Rolling } from './rolling';
import { nearby } from './scenery';
import { Shell } from './shell';
import { isLoose, type Surface, Tyre } from './tyre';
import type { Controls, Faults, Voices } from './types';

const BODY_INTERVAL = 1 / 800; // s, chosen to resolve wheel hop
const WHEEL_INERTIA = 1.15; // kg m², estimated including hub
const MASTER_RADIUS = 0.0103; // m, half the Ford master cylinder bore
const WHEELS = 158; // kg of all four with their hubs, brakes and the rear axle, estimated

export interface Ground {
  height: number;
  nx: number;
  ny: number;
  nz: number;
  surface: Surface;
}

export type Road = (x: number, z: number, out: Ground) => void;
export const level: Road = (_x, _z, ground) => {
  ground.height = ground.nx = ground.nz = 0;
  ground.ny = 1;
  ground.surface = 'asphalt';
};

class Wheel extends Tyre {
  /** Road height, normal and surface below the hub. */
  ground: Ground = { height: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' };
  /** Tyre deflection at rest in metres. */
  readonly staticSag: number;
  /** Hub displacement above static height in metres. */
  lift = 0;
  acceleration = 0;
  /** Speed along the suspension relative to the shell in m/s. */
  vertical = 0;
  /** Normal force in N. */
  load = 0;
  /** Wheel heading relative to the body in radians. */
  steer = 0;
  /** Available braking torque in Nm. */
  brake = 0;
  /** Brake temperature in K. */
  brakeHeat = 293.15;
  /** Suspension travel from rest in metres. */
  compression = 0;
  /** Squeal phase in radians. */
  tone = 0;
  /** Rolling resistance torque in Nm. */
  resistance = 0;

  constructor(
    spec: CarSpec,
    readonly x: number,
    readonly z: number,
    readonly weight: number,
    readonly mass: number,
  ) {
    super(spec);
    this.staticSag = weight / this.stiffness;
    this.load = weight;
    this.contact(weight);
  }
}

// Heading, lateral velocity and steer are positive to the left. Positive roll lifts the left side,
// positive pitch lifts the nose. Vertical displacements are relative to static ride height.
export class Car extends Shell {
  /** Clutch through rear half shafts. */
  readonly drive: Drivetrain;
  /** Front left, front right, rear left and rear right. */
  readonly wheels: Wheel[] = [];
  /** Steer angle at the front axle centre in radians. */
  rack = 0;
  /** Reaction at the steering wheel in Nm. */
  steeringMoment = 0;
  /** World wind speed along x in m/s. */
  windX = 0;
  /** World wind speed along z in m/s. */
  windZ = 0;
  /** Brake booster depression in Pa. */
  vacuum = 55000;
  /** Hydraulic line pressure in Pa. */
  brakePressure = 0;
  /** Brake sound pressure in Pa. */
  brakes = 0;
  /** How often it has been put down somewhere. */
  placed = 0;

  private elapsed = BODY_INTERVAL;
  private seed = 2731;
  /** m/s against the air. */
  private air = 0;
  private brakeNoise = 0;
  private rackSpeed = 0;
  private readonly mass: number;
  private readonly rolling = new Rolling();
  private readonly onGravel = [false, false, false, false];
  /** Radians that the front wheels can be turned to each side. */
  readonly lock: number;

  constructor(
    readonly spec: CarSpec = cars[9],
    public road: Road = level,
    payload = 75,
  ) {
    super(spec.coupe ? 'coupe' : 'saloon', spec.height, (spec.frontShare - 0.5) * wheelbase);
    if (road === route) nearby(0);
    this.mass = spec.mass + payload;
    this.sprung = this.mass - WHEELS;
    this.weigh(this.mass, halfTrack, wheelbase);
    this.drive = new Drivetrain(spec);
    const outer = spec.circle / 2;
    this.lock = Math.atan(wheelbase / (Math.sqrt(outer * outer - wheelbase * wheelbase) - halfTrack));
    for (let i = 0; i < 4; i++) {
      const front = i < 2;
      const share = front ? spec.frontShare : 1 - spec.frontShare;
      this.wheels.push(
        new Wheel(
          spec,
          i % 2 ? -halfTrack : halfTrack,
          wheelbase * ((front ? 1 : 0) - spec.frontShare),
          (this.mass * 9.81 * share) / 2,
          front ? 32 : 47,
        ),
      );
    }
  }

  /** Puts it down somewhere, standing still on its springs. */
  put(x: number, z: number, yaw: number) {
    const { road, wheels } = this;
    if (road === route) nearby(0);
    this.drive.stop();
    this.elapsed = BODY_INTERVAL;
    this.rackSpeed = this.steeringMoment = 0;
    Object.assign(this, { x, z, yaw, speed: 0, lateral: 0, vertical: 0, yawRate: 0, rollRate: 0, pitchRate: 0, rack: 0 });
    const [sine, cosine] = [Math.sin(yaw), Math.cos(yaw)];
    for (const wheel of wheels) {
      road(x + wheel.x * cosine + wheel.z * sine, z + wheel.z * cosine - wheel.x * sine, wheel.ground);
      wheel.release();
      wheel.load = wheel.weight;
      Object.assign(wheel, { lift: wheel.ground.height, vertical: 0, compression: 0, speed: 0 });
    }
    const [one, two, three, four] = wheels.map(({ lift }) => lift);
    this.y = (one + two + three + four) / 4;
    this.roll = (one + three - two - four) / (4 * halfTrack);
    this.pitch = (one + two - three - four) / (2 * wheelbase);
    this.y -= (this.pitch * (wheels[0].z + wheels[2].z)) / 2;
    this.orient();
    this.crashed = this.touching = false;
    this.placed++;
  }

  /** Goes as fast as that at once, straight ahead and out of gear, as in a crash test. */
  launch(speed: number) {
    this.speed = speed;
    for (const wheel of this.wheels) wheel.speed = speed / wheel.radius;
    this.drive.goAlong(speed / this.wheels[2].radius, 0);
  }

  /** Stands where another car is, and moves as that does. Nobody shall see it being put down. */
  takePlaceOf(other: Car) {
    const { wheels, drive } = this;
    const { x, y, z, yaw, pitch, roll, yawRate, pitchRate, rollRate, speed, lateral, vertical, rack, placed } = other;
    Object.assign(this, { x, y, z, yaw, pitch, roll, yawRate, pitchRate, rollRate, speed, lateral, vertical, rack: Math.min(this.lock, Math.max(-this.lock, rack)), placed });
    this.orient();
    this.elapsed = BODY_INTERVAL;
    this.rackSpeed = this.steeringMoment = 0;
    wheels.forEach((wheel, i) => {
      const { radius, speed: turns, angle, lift, compression, vertical: rises, ground, brakeHeat } = other.wheels[i];
      wheel.release();
      wheel.load = wheel.weight;
      Object.assign(wheel, { speed: (turns * radius) / wheel.radius, angle, lift, compression, vertical: rises, ground: { ...ground }, brakeHeat });
    });
    drive.goAlong((wheels[2].speed + wheels[3].speed) / 2, other.drive.gear);
  }

  /** Returns resisting Nm to subtract from crank torque. Call once per audio sample. */
  step(dt: number, crankSpeed: number, controls: Controls, faults: Faults, voices?: Voices, index = 0) {
    const wheels = this.wheels;
    if (this.elapsed >= BODY_INTERVAL - 1e-10) {
      this.body(this.elapsed, controls, faults);
      this.elapsed = 0;
    }
    this.elapsed += dt;
    const torque = this.drive.step(dt, crankSpeed, (wheels[2].speed + wheels[3].speed) * 0.5, controls, faults);
    this.seed = (Math.imul(1664525, this.seed) + 1013904223) | 0;
    const random = this.seed / 2147483648;
    for (let i = 0; i < 4; i++) {
      const wheel = wheels[i];
      // Estimated rotating inertia of wheel, tyre and hub is 1.15 kg m². Static brakes hold up to
      // the available torque, so a stopped wheel stays locked without reversing every other sample.
      const free = wheel.speed + (dt * ((i >= 2 ? this.drive.wheelTorque : 0) - wheel.forward * wheel.radius)) / WHEEL_INERTIA;
      wheel.speed = Math.sign(free) * Math.max(0, Math.abs(free) - (dt * (wheel.brake + wheel.resistance)) / WHEEL_INERTIA);
      wheel.angle += wheel.speed * dt;
      this.onGravel[i] = isLoose(wheel.ground.surface);
    }
    this.rolling.step(dt, wheels, this.air, this.onGravel);
    this.brakes = this.brakeNoise * (random + 0.6 * Math.sin(wheels[0].tone * 3));
    const body = this.metal(dt, random);
    if (voices) {
      voices.body[index] = body;
      voices.gearbox[index] = this.drive.gearbox;
      voices.axle[index] = this.drive.axle;
      voices.tyres[index] = this.rolling.tyres;
      voices.brakes[index] = this.brakes;
      voices.wind[index] = this.rolling.wind;
    }
    return torque;
  }

  private body(dt: number, controls: Controls, faults: Faults) {
    const spec = this.spec;
    const sine = Math.sin(this.yaw);
    const cosine = Math.cos(this.yaw);
    const forwardAirSpeed = this.speed - this.windX * sine - this.windZ * cosine;
    const lateralAirSpeed = this.lateral - this.windX * cosine + this.windZ * sine;
    // Dynamic pressure at sea level, with an estimated 2.2 m² side drag area.
    const forward = -0.6125 * spec.dragArea * forwardAirSpeed * Math.abs(forwardAirSpeed);
    const left = -1.35 * lateralAirSpeed * Math.abs(lateralAirSpeed);
    this.air = Math.hypot(forwardAirSpeed, lateralAirSpeed);
    let align = 0;
    // Estimated driver hand stiffness and damping referred to the rack.
    this.rackSpeed +=
      dt * ((-controls.steering * this.lock - this.rack) * 1600 - this.rackSpeed * 70 + this.steeringMoment * spec.steeringRatio * 0.06);
    this.rack = Math.min(this.lock, Math.max(-this.lock, this.rack + dt * this.rackSpeed));
    const curvature = Math.tan(this.rack) / wheelbase;
    // Ford 20.6 mm master, estimated 220 N foot, 4:1 pedal and vacuum boost.
    const target =
      (controls.brake * 220 * 4 * (1 + 1.8 * Math.min(1, Math.max(0, this.vacuum / 55000))) * (1 - 0.85 * (faults.brakes ?? 0))) /
      (Math.PI * MASTER_RADIUS ** 2);
    this.brakePressure += (target - this.brakePressure) * Math.min(1, dt / 0.065);
    this.brakeNoise = 0;
    this.vx = this.lateral * cosine + this.speed * sine;
    this.vz = this.speed * cosine - this.lateral * sine;
    this.fx = left * cosine + forward * sine;
    this.fz = forward * cosine - left * sine;
    this.fy = this.tx = this.ty = this.tz = 0;
    const { sprung } = this;
    const rearLeft = this.wheels[2],
      rearRight = this.wheels[3];
    // The heavier rear axle puts the sprung centre slightly ahead of the whole car's.
    // At full droop the two spring preloads must leave no steady pitching moment in free fall.
    const sprungCentre = (-2 * (this.wheels[0].mass * this.wheels[0].z + rearLeft.mass * rearLeft.z)) / sprung;
    const axleRoll = (rearLeft.compression - rearRight.compression) / (2 * halfTrack);
    const reaction = this.drive.propellerTorque;
    this.tz += reaction;
    let bump = 0;
    let transfer = 0;
    for (let i = 0; i < 4; i++) {
      const wheel = this.wheels[i];
      const front = i < 2;
      const ground = wheel.ground;
      const travel = wheel.compression;
      // Circular paths of the two ball joints about their pivots (front/measurements.py).
      const lower = Math.sqrt(Math.max(0, 0.301 ** 2 + 0.0315 ** 2 - (travel - 0.0315) ** 2)) - 0.301;
      const upper = Math.sqrt(Math.max(0, 0.227 ** 2 + 0.0197 ** 2 - (travel - 0.0197) ** 2)) - 0.227;
      const lean = front ? (Math.sign(wheel.x) * (lower - upper)) / 0.2208 : axleRoll;
      const x = wheel.x + (front ? Math.sign(wheel.x) * lower : 0);
      const z = wheel.z;
      const y = travel - spec.height;
      this.road(this.x + x * this.xx + y * this.yx + z * this.zx, this.z + x * this.xz + y * this.yz + z * this.zz, ground);
      wheel.cold = faults.tyrePressure?.[i] ?? pressures[0][front ? 0 : 1];
      wheel.inflate();
      const pair = this.wheels[i ^ 1];
      const spring = (front ? spec.frontRate : spec.rearRate) * travel + (front ? 6100 : -2200) * (travel - pair.compression);
      const stop = Math.sign(travel) * Math.max(0, Math.abs(travel) - 0.085) * 140000;
      const suspension = spring + stop + spec.damping * (1 - 0.92 * (faults.wornDampers ?? 0)) * wheel.vertical;
      wheel.lift = this.y + spec.height + x * this.xy + y * this.yy + z * this.zy;
      const gap = wheel.staticSag + (ground.height - wheel.sink - wheel.lift) * ground.ny;
      const across = this.yawRate * z - this.rollRate * y;
      const rise = wheel.vertical + this.rollRate * x + this.pitchRate * z;
      const along = -this.pitchRate * y - this.yawRate * x;
      const vx = this.vx + this.xx * across + this.yx * rise + this.zx * along;
      const vy = this.vertical + this.xy * across + this.yy * rise + this.zy * along;
      const vz = this.vz + this.xz * across + this.yz * rise + this.zz * along;
      const { nx, ny, nz } = ground;
      const normalSpeed = vx * nx + vy * ny + vz * nz;
      const load = wheel.load;
      wheel.load =
        gap <= 0 || this.yy < 0.1
          ? 0
          : Math.max(0, gap * wheel.stiffness + Math.max(0, gap - spec.sidewall * 0.85) * 800000 - 190 * normalSpeed);
      bump += Math.abs(wheel.load - load) / 65000 + Math.abs(stop) / 90000;
      const { back, in: inwards } = this.knocked[i];
      wheel.steer = front ? Math.atan((wheelbase * curvature) / (1 - wheel.x * curvature)) : 0;
      // A corner that has been hit turns its wheel out, on bent arms.
      if (back || inwards) wheel.steer += Math.sign(wheel.x) * Math.max(-0.5, Math.min(0.5, (front ? 1.9 : 0.5) * back - 0.8 * inwards));
      const steerCosine = Math.cos(wheel.steer),
        steerSine = Math.sin(wheel.steer);
      // The rolling direction is the intersection of the wheel plane with the road.
      const hx = this.xx * steerCosine - this.zx * steerSine + lean * this.yx;
      const hy = this.xy * steerCosine - this.zy * steerSine + lean * this.yy;
      const hz = this.xz * steerCosine - this.zz * steerSine + lean * this.yz;
      const dx = hy * nz - hz * ny,
        dy = hz * nx - hx * nz,
        dz = hx * ny - hy * nx;
      const scale = 1 / Math.sqrt(Math.max(0.001, dx * dx + dy * dy + dz * dz));
      const ux = dx * scale,
        uy = dy * scale,
        uz = dz * scale;
      const sx = ny * uz - nz * uy,
        sy = nz * ux - nx * uz,
        sz = nx * uy - ny * ux;
      const rolling = vx * ux + vy * uy + vz * uz;
      const camber = hx * nx + hy * ny + hz * nz;
      // Estimate 0.34 degrees of compliance steer per kN in the front links and steering.
      const compliance = front ? wheel.lateral * 0.000006 : 0;
      wheel.step(dt, rolling, vx * sx + vy * sy + vz * sz + (camber * 0.065 + compliance) * Math.abs(rolling), wheel.load, ground.surface);
      wheel.resistance = wheel.rolling * wheel.load * wheel.radius;
      const fx = wheel.lateral * sx + wheel.forward * ux + wheel.load * nx;
      const fy = wheel.lateral * sy + wheel.forward * uy + wheel.load * ny;
      const fz = wheel.lateral * sz + wheel.forward * uz + wheel.load * nz;
      const sideForce = fx * this.xx + fy * this.xy + fz * this.xz;
      const forwardForce = fx * this.zx + fy * this.zy + fz * this.zz;
      const normal = fx * this.yx + fy * this.yy + fz * this.yz;
      // Estimated roll centres from the wishbone slopes and rear link convergence. Jacking
      // acts in opposite directions at the two ends. Positive shaft torque lifts the right hub.
      transfer += sideForce * (front ? 0.08 : 0.27);
      if (i % 2) {
        const jacking = transfer / (2 * halfTrack * wheel.mass);
        pair.acceleration -= jacking;
        wheel.acceleration = jacking;
        transfer = 0;
      } else wheel.acceleration = 0;
      const drive = front ? 0 : reaction / (2 * wheel.x);
      const support = suspension + wheel.weight - wheel.mass * 9.81;
      wheel.acceleration += (normal - support - drive) / wheel.mass;
      const correction = support - normal;
      this.fx += fx + correction * this.yx;
      this.fy += fy + correction * this.yy;
      this.fz += fz + correction * this.yz;
      this.tx += y * forwardForce - (z - sprungCentre) * suspension;
      this.ty += z * sideForce - x * forwardForce;
      this.tz += x * suspension - (y + (front ? 0.08 : 0.27)) * sideForce;
      this.applyBrake(wheel, front, i, rolling, dt, controls, faults);
      if (front)
        align -= wheel.lateral * (wheel.radius * Math.tan(Math.PI / 60) + 0.13 * wheel.length) + wheel.forward * Math.sign(wheel.x) * 0.035;
    }
    this.steeringMoment = align / spec.steeringRatio;
    // Only the sprung mass follows motion along the struts. The live beam carries two hubs
    // and a central differential, estimated roll inertia 60% of two equal end masses.
    const verticalForce = this.fx * this.yx + this.fy * this.yy + this.fz * this.yz;
    const extra = verticalForce * (this.mass / sprung - 1);
    this.fx += extra * this.yx;
    this.fy += extra * this.yy;
    this.fz += extra * this.yz;
    const oldRoll = this.rollRate,
      oldPitch = this.pitchRate;
    this.accelerate(dt);
    this.collide(this.road, this.road === route, faults, dt, bump);
    this.move(dt);
    const bounce = (rearLeft.acceleration + rearRight.acceleration) / 2;
    const rotation = (rearLeft.acceleration - rearRight.acceleration) / 1.2;
    rearLeft.acceleration = bounce + rotation;
    rearRight.acceleration = bounce - rotation;
    for (let i = 0; i < 4; i++) {
      const wheel = this.wheels[i];
      wheel.vertical +=
        dt * (wheel.acceleration - verticalForce / sprung) - this.knock - (this.rollRate - oldRoll) * wheel.x - (this.pitchRate - oldPitch) * wheel.z;
      wheel.compression += dt * wheel.vertical;
    }
  }

  private applyBrake(wheel: Wheel, front: boolean, i: number, along: number, dt: number, controls: Controls, faults: Faults) {
    // Ford disc, opposed pistons and drum dimensions. Estimate lining friction, shoe leverage
    // and thermal mass. Disc runout modulates pad force through hydraulic compliance.
    const variation = front ? (faults.warpedDiscs ?? 0) * 0.23 * Math.sin(wheel.angle + (i === 0 ? 0 : 1.9)) : 0;
    const leverage = front ? 2 * Math.PI * 0.026985 ** 2 * 0.0969 * 0.36 : 2 * Math.PI * 0.0095 ** 2 * 0.1143 * 0.36 * 3.35;
    const fade = 1 / Math.max(1, 1 + (wheel.brakeHeat - 570) * 0.006);
    wheel.brake = (this.brakePressure * leverage * (1 + variation) + (front ? 0 : controls.handbrake * 900)) * fade;
    // It rubs on the wing that has been bent against it.
    const { back, in: inwards } = this.knocked[i];
    if (back > 0.06 || inwards > 0.05) wheel.brake += 7000 * (Math.max(0, back - 0.06) + Math.max(0, inwards - 0.05));
    const power = Math.abs(wheel.speed) * wheel.brake;
    wheel.brakeHeat += (dt * (power - (wheel.brakeHeat - 293.15) * (10 + Math.abs(along)))) / (front ? 3400 : 4300);
    this.brakeNoise += Math.min(0.025, power * 0.000001);
  }
}
