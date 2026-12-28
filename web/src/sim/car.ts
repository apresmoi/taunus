// The four contact patches load a sprung body with small roll and pitch angles. Ford's steering and brake
// dimensions come from the tables used by cars.ts. The body advances at 800 Hz while wheel rotation follows the audio clock.

import { pressures, cars, halfTrack, wheelbase, type CarSpec } from './cars';
import { Drivetrain } from './drivetrain';
import { Tyre, type Surface } from './tyre';
import type { Controls, Faults, Voices } from './types';

const BODY_INTERVAL = 1 / 800; // s, chosen to resolve wheel hop
const WHEEL_INERTIA = 1.15; // kg m², estimated including hub
const MASTER_RADIUS = 0.0103; // m, half the Ford master cylinder bore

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
  /** Vertical speed in m/s. */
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
export class Car {
  /** Clutch through rear half shafts. */
  readonly drive: Drivetrain;
  /** Front left, front right, rear left and rear right. */
  readonly wheels: Wheel[] = [];
  /** World position across the road at zero heading in metres. */
  x = 0;
  /** World position along the road at zero heading in metres. */
  z = 0;
  /** Height above static ride height in metres. */
  y = 0;
  /** Heading in radians. */
  yaw = 0;
  /** Body roll in radians. */
  roll = 0;
  /** Body pitch in radians. */
  pitch = 0;
  /** Forward speed in m/s. */
  speed = 0;
  /** Speed to the left in m/s. */
  lateral = 0;
  /** Vertical speed in m/s. */
  vertical = 0;
  /** Heading rate in rad/s. */
  yawRate = 0;
  /** Roll rate in rad/s. */
  rollRate = 0;
  /** Pitch rate in rad/s. */
  pitchRate = 0;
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
  /** Tyre sound pressure in Pa. */
  tyres = 0;
  /** Airflow sound pressure in Pa. */
  wind = 0;
  /** Brake sound pressure in Pa. */
  brakes = 0;
  private axleDifference = 0;
  private elapsed = BODY_INTERVAL;
  private seed = 2731;
  private air = 0;
  private brakeNoise = 0;
  private rackSpeed = 0;
  private hiss = 0;
  private rumble = 0;
  private readonly mass: number;
  /** Radians that the front wheels can be turned to each side. */
  readonly lock: number;

  constructor(
    readonly spec: CarSpec = cars[9],
    public road: Road = level,
    payload = 75,
  ) {
    this.mass = spec.mass + payload;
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
    Object.assign(this, { x, z, yaw, speed: 0, lateral: 0, vertical: 0, yawRate: 0, rollRate: 0, pitchRate: 0, rack: 0 });
    const [sine, cosine] = [Math.sin(yaw), Math.cos(yaw)];
    for (const wheel of wheels) {
      road(x + wheel.x * cosine + wheel.z * sine, z + wheel.z * cosine - wheel.x * sine, wheel.ground);
      Object.assign(wheel, { lift: wheel.ground.height, vertical: 0, speed: 0 });
    }
    const [one, two, three, four] = wheels.map(({ lift }) => lift);
    this.y = (one + two + three + four) / 4;
    this.roll = (one + three - two - four) / (4 * halfTrack);
    this.pitch = (one + two - three - four) / (2 * wheelbase);
    this.y -= (this.pitch * (wheels[0].z + wheels[2].z)) / 2;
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
    this.hiss += 0.28 * (random - this.hiss);
    this.rumble += 0.048 * (random - this.rumble);
    let sound = 0;
    for (let i = 0; i < 4; i++) {
      const wheel = wheels[i];
      // Estimated rotating inertia of wheel, tyre and hub is 1.15 kg m². Static brakes hold up to
      // the available torque, so a stopped wheel stays locked without reversing every other sample.
      const free = wheel.speed + (dt * ((i >= 2 ? this.drive.wheelTorque : 0) - wheel.forward * wheel.radius)) / WHEEL_INERTIA;
      wheel.speed = Math.sign(free) * Math.max(0, Math.abs(free) - (dt * (wheel.brake + wheel.resistance)) / WHEEL_INERTIA);
      wheel.angle += wheel.speed * dt;
      wheel.tone += dt * (4800 + 800 * wheel.squeal + 50 * i);
      const flap = Math.max(0, Math.cos(wheel.angle) - 0.96) * wheel.bulge * wheel.bulge * 10;
      sound += wheel.noise * (0.0013 * this.rumble + 0.00012 * Math.sin(57 * wheel.angle) + flap) + 0.15 * wheel.squeal * Math.sin(wheel.tone);
    }
    this.tyres = sound;
    this.wind = this.air * (this.hiss - this.rumble);
    this.brakes = this.brakeNoise * (random + 0.6 * Math.sin(wheels[0].tone * 3));
    if (voices) {
      voices.gearbox[index] = this.drive.gearbox;
      voices.axle[index] = this.drive.axle;
      voices.tyres[index] = sound;
      voices.brakes[index] = this.brakes;
      voices.wind[index] = this.wind;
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
    let forward = -0.6125 * spec.dragArea * forwardAirSpeed * Math.abs(forwardAirSpeed);
    let left = -1.35 * lateralAirSpeed * Math.abs(lateralAirSpeed);
    this.air = 0.00012 * (forwardAirSpeed * forwardAirSpeed + lateralAirSpeed * lateralAirSpeed);
    let up = 0;
    let roll = 0;
    let pitch = 0;
    let yaw = 0;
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
    for (let i = 0; i < 4; i++) {
      const wheel = this.wheels[i];
      wheel.compression = wheel.lift - this.y - this.roll * wheel.x - this.pitch * wheel.z;
    }
    for (let i = 0; i < 4; i++) {
      const wheel = this.wheels[i];
      const front = i < 2;
      const ground = wheel.ground;
      this.road(this.x + wheel.x * cosine + wheel.z * sine, this.z + wheel.z * cosine - wheel.x * sine, ground);
      wheel.cold = faults.tyrePressure?.[i] ?? pressures[0][front ? 0 : 1];
      wheel.inflate();
      const relative = wheel.vertical - this.vertical - this.rollRate * wheel.x - this.pitchRate * wheel.z;
      const pair = this.wheels[i ^ 1];
      // Front anti-roll bar and rear links, in N/m of differential travel. The live axle shares
      // heave and roll inertia, with the springs inboard of the rear contact patches.
      const spring = (front ? spec.frontRate : spec.rearRate) * wheel.compression + (front ? 6100 : -2200) * (wheel.compression - pair.compression);
      const stop = Math.sign(wheel.compression) * Math.max(0, Math.abs(wheel.compression) - 0.085) * 140000;
      const suspension = spring + stop + spec.damping * (1 - 0.92 * (faults.wornDampers ?? 0)) * relative;
      const gap = wheel.staticSag + ground.height - wheel.lift;
      const normalY = Math.max(0.1, ground.ny);
      const slope = (ground.nx * (this.lateral * cosine + this.speed * sine) + ground.nz * (this.speed * cosine - this.lateral * sine)) / normalY;
      wheel.load =
        gap <= 0 ? 0 : Math.max(0, gap * wheel.stiffness + Math.max(0, gap - spec.sidewall * 0.85) * 800000 - 190 * (wheel.vertical + slope));
      wheel.vertical += (dt * (wheel.load - wheel.weight - suspension)) / wheel.mass;
      up += suspension;
      roll += suspension * wheel.x;
      pitch += suspension * wheel.z;
      wheel.steer = front ? Math.atan((wheelbase * curvature) / (1 - wheel.x * curvature)) : 0;
      const steerCosine = Math.cos(wheel.steer);
      const steerSine = Math.sin(wheel.steer);
      const along = this.speed - this.yawRate * wheel.x;
      const across = this.lateral + this.yawRate * wheel.z;
      // The rear hubs share the axle's camber. Estimate half the body roll at the front wishbones.
      const camber = front ? this.roll * 0.5 : (this.wheels[2].lift - this.wheels[3].lift) / (2 * halfTrack);
      wheel.step(
        dt,
        along * steerCosine + across * steerSine,
        across * steerCosine - along * steerSine + camber * 0.065 * Math.abs(along),
        wheel.load,
        ground.surface,
      );
      wheel.resistance = wheel.rolling * wheel.load * wheel.radius;
      const sideForce = wheel.lateral * steerCosine + wheel.forward * steerSine + wheel.load * (ground.nx * cosine - ground.nz * sine);
      const forwardForce = wheel.forward * steerCosine - wheel.lateral * steerSine + wheel.load * (ground.nz * cosine + ground.nx * sine);
      left += sideForce;
      forward += forwardForce;
      yaw += sideForce * wheel.z - forwardForce * wheel.x;
      this.applyBrake(wheel, front, i, along, dt, controls, faults);
      if (front)
        align -= wheel.lateral * (wheel.radius * Math.tan(Math.PI / 60) + 0.13 * wheel.length) + wheel.forward * Math.sign(wheel.x) * 0.035;
    }
    // Approximate the axle as a uniform beam. Its moment of inertia is one third of two end masses.
    const rearLeft = this.wheels[2];
    const rearRight = this.wheels[3];
    const difference = rearLeft.vertical - rearRight.vertical;
    // Couple only changes in velocity, retaining the previous angular velocity.
    const correction = difference - this.axleDifference;
    rearLeft.vertical += correction;
    rearRight.vertical -= correction;
    this.axleDifference = rearLeft.vertical - rearRight.vertical;
    for (let i = 0; i < 4; i++) this.wheels[i].lift += this.wheels[i].vertical * dt;
    this.steeringMoment = align / spec.steeringRatio;
    // Small-angle sprung body, estimated radii of gyration in metres from body dimensions.
    const sprung = this.mass - 158;
    this.vertical += (dt * up) / sprung;
    this.rollRate += (dt * (roll + left * spec.height)) / (sprung * 0.65 ** 2);
    this.pitchRate += (dt * (pitch + forward * spec.height)) / (sprung * 1.19 ** 2);
    this.yawRate += (dt * yaw) / (this.mass * 1.22 ** 2);
    this.roll += dt * this.rollRate;
    this.pitch += dt * this.pitchRate;
    this.yaw += dt * this.yawRate;
    this.y += dt * this.vertical;
    const previousSpeed = this.speed;
    this.speed += dt * (forward / this.mass + this.lateral * this.yawRate);
    this.lateral += dt * (left / this.mass - previousSpeed * this.yawRate);
    this.x += dt * (this.lateral * cosine + this.speed * sine);
    this.z += dt * (this.speed * cosine - this.lateral * sine);
  }

  private applyBrake(wheel: Wheel, front: boolean, i: number, along: number, dt: number, controls: Controls, faults: Faults) {
    // Ford disc, opposed pistons and drum dimensions. Estimate lining friction, shoe leverage
    // and thermal mass. Disc runout modulates pad force through hydraulic compliance.
    const variation = front ? (faults.warpedDiscs ?? 0) * 0.23 * Math.sin(wheel.angle + (i === 0 ? 0 : 1.9)) : 0;
    const leverage = front ? 2 * Math.PI * 0.026985 ** 2 * 0.0969 * 0.36 : 2 * Math.PI * 0.0095 ** 2 * 0.1143 * 0.36 * 3.35;
    const fade = 1 / Math.max(1, 1 + (wheel.brakeHeat - 570) * 0.006);
    wheel.brake = (this.brakePressure * leverage * (1 + variation) + (front ? 0 : controls.handbrake * 900)) * fade;
    const power = Math.abs(wheel.speed) * wheel.brake;
    wheel.brakeHeat += (dt * (power - (wheel.brakeHeat - 293.15) * (10 + Math.abs(along)))) / (front ? 3400 : 4300);
    this.brakeNoise += Math.min(0.025, power * 0.000001);
  }

}
