// Torque passes through the clutch, gears and differential as a series of damped torsion springs.
// Ford's clutch dimensions and axle clearance set the contact geometry. Shaft stiffness and damping are estimates.

import type { CarSpec } from './cars';
import type { Controls, Faults } from './types';

const CLAMP_FORCE = 4800; // N, estimated
const MEAN_RADIUS = 0.086; // m, estimated friction radius
const SHIFT_TIME = 0.085; // s, estimated neutral interval

// A spring can push on either flank but cannot pull across the clearance.
class Shaft {
  /** Relative rotation in radians. */
  twist = 0;
  /** Transmitted Nm after taking up backlash. */
  torque = 0;
  /** Decaying torque impulse after contact in Nm. */
  impact = 0;

  constructor(
    readonly rate: number,
    readonly damping: number,
  ) {}
  step(dt: number, speed: number, gap = 0) {
    this.twist += speed * dt;
    const side = Math.sign(this.twist);
    const depth = Math.abs(this.twist) - gap;
    const force = depth > 0 ? side * Math.max(0, this.rate * depth + side * speed * this.damping) : 0;
    this.impact = this.impact * (1 - dt * 450) + (this.torque === 0 && force !== 0 ? force : 0);
    this.torque = force;
    return force;
  }
}

const teeth = [31, 0, 29, 25, 21, 0, 19];
const loss = [0.09, 0, 0.055, 0.045, 0.04, 0.012, 0.045];
export class Drivetrain {
  /** Gearbox input speed in rad/s. */
  input = 0;
  /** Gearbox output speed in rad/s. */
  output = 0;
  /** Final drive pinion speed in rad/s. */
  pinion = 0;
  /** Differential carrier speed in rad/s. */
  carrier = 0;
  /** Engaged ratio index, zero in neutral and negative in reverse. */
  gear = 0;
  /** Torque taken from the crank in Nm. */
  clutch = 0;
  /** Clutch temperature in K. */
  temperature = 293.15;
  /** Gear mesh sound pressure in Pa. */
  gearbox = 0;
  /** Final drive sound pressure in Pa. */
  axle = 0;
  private target = 0;
  private delay = 0;
  private grind = 0;
  private mesh = new Shaft(24000, 9);
  private propellerShaft = new Shaft(10500, 6);
  private crown = new Shaft(58000, 22);
  // An open differential lets the two wheels turn freely relative to one another. The two equal half
  // shafts therefore wind up equally and their parallel stiffness acts on mean wheel speed.
  private halves = new Shaft(5400, 20);
  /** Radians that the shafts behind the clutch and behind the gears have turned. */
  inputAngle = 0;
  /** Gearbox output angle in radians. */
  outputAngle = 0;
  private pinionAngle = 0;

  constructor(readonly spec: CarSpec) {}
  get propellerTorque() {
    return this.propellerShaft.torque;
  }

  /** Unwind the shafts when the car is lifted back onto the road. */
  stop() {
    this.input = this.output = this.pinion = this.carrier = this.clutch = 0;
    for (const shaft of [this.mesh, this.propellerShaft, this.crown, this.halves]) shaft.twist = shaft.torque = shaft.impact = 0;
  }

  /** Turns along with wheels that are turning already, in this gear, or in the highest one if it has not so many. */
  goAlong(wheelSpeed: number, gear: number) {
    const { ratios, axle } = this.spec;
    this.stop();
    this.gear = this.target = Math.min(gear, ratios.length - 2);
    this.delay = 0;
    this.carrier = wheelSpeed;
    this.pinion = this.output = wheelSpeed * axle;
    this.input = this.output * ratios[this.gear + 1];
  }

  get wheelTorque() {
    return this.halves.torque * 0.5;
  }

  step(dt: number, crankSpeed: number, meanWheelSpeed: number, controls: Controls, faults: Faults) {
    const wear = faults.wornGearbox ?? 0;
    const play = faults.axlePlay ?? 0;
    const request = controls.gear === 'N' ? 0 : controls.gear === 'R' ? -1 : Number(controls.gear);
    const wanted = this.spec.ratios[request + 1] ? request : 0;
    if (wanted !== this.target) {
      this.gear = 0;
      this.target = wanted;
      this.delay = SHIFT_TIME;
      this.mesh.twist = 0;
    }
    const ratio = this.spec.ratios[wanted + 1];
    const mismatch = this.input - this.output * ratio;
    let synchronisingTorque = 0;
    this.grind = 0;
    if (wanted && this.gear === 0) {
      this.delay -= dt;
      synchronisingTorque = Math.max(-1, Math.min(1, mismatch * 0.2)) * 34 * (1 - 0.7 * wear);
      if (this.delay <= 0) {
        if (Math.abs(mismatch) < 5) this.gear = wanted;
        else this.grind = Math.min(1, Math.abs(mismatch) / 100);
      }
    }
    this.engageClutch(dt, crankSpeed, controls, faults);
    const transmitted = this.mesh.step(dt, this.gear ? mismatch / ratio : 0, 0.003 + 0.018 * wear);
    const shaft = this.propellerShaft.step(dt, this.output - this.pinion);
    // Ford gives 0.127 to 0.229 mm backlash, here at an estimated 90 mm pitch radius.
    const axle = this.crown.step(dt, this.pinion / this.spec.axle - this.carrier, 0.001 + 0.019 * play);
    const rear = this.halves.step(dt, this.carrier - meanWheelSpeed);
    // Estimated inertia in kg m², viscous bearing drag in Nm s/rad and mesh losses opposing power flow.
    const efficiency = 1 - loss[wanted + 1] - 0.025 * wear;
    this.input += (dt * (this.clutch - synchronisingTorque - (ratio ? transmitted / ratio : 0) - 0.002 * this.input)) / 0.023;
    this.output +=
      (dt *
        (synchronisingTorque * ratio +
          transmitted * (transmitted * this.output >= 0 ? efficiency : 1 / efficiency) -
          shaft -
          0.003 * this.output)) /
      0.017;
    this.pinion += (dt * (shaft - axle / this.spec.axle - 0.003 * this.pinion)) / 0.012;
    this.carrier += (dt * (axle * (axle * this.carrier >= 0 ? 0.954 : 1 / 0.954) - rear - 0.01 * this.carrier)) / 0.068;
    // The constant pair is 18/34, selected teeth follow the five-speed model (estimated for fours).
    // A 43/13 hypoid pair approximates Ford's 3.31. Acoustic transfer to 1 m is estimated in Pa/Nm.
    this.outputAngle += dt * this.output;
    this.inputAngle += dt * this.input;
    this.pinionAngle += dt * this.pinion;
    this.gearbox =
      Math.min(1, Math.abs(this.input) * 0.05) *
        0.0007 *
        transmitted *
        (1 + 5 * wear) *
        (Math.sin(this.outputAngle * teeth[wanted + 1]) + 0.35 * Math.sin(18 * this.inputAngle)) +
      0.002 * this.mesh.impact +
      0.9 * this.grind * Math.sin(23 * (this.inputAngle - ratio * this.outputAngle));
    this.axle =
      Math.min(1, Math.abs(this.pinion) * 0.05) * 0.0003 * axle * (1 + 4 * play) * Math.sin(this.spec.pinionTeeth * this.pinionAngle) +
      0.001 * this.crown.impact;
    return this.clutch;
  }

  private engageClutch(dt: number, crankSpeed: number, controls: Controls, faults: Faults) {
    // Ford's 216 mm diaphragm, two faces. Estimate 4.8 kN clamp, 0.086 m mean radius and a falling
    // friction coefficient with sliding speed (stick-slip), then fade above 150 C.
    const slip = crankSpeed - this.input;
    const clamp = CLAMP_FORCE * Math.max(0, Math.min(1, (0.78 - controls.clutch) * 1.9)) * (1 - 0.87 * (faults.wornClutch ?? 0));
    const capacity = (2 * MEAN_RADIUS * clamp * (0.32 + 0.07 / (1 + Math.abs(slip) * 0.25))) / Math.max(1, 1 + (this.temperature - 423) * 0.007);
    this.clutch = Math.max(-capacity, Math.min(capacity, slip * 155));
    this.temperature += (dt * (slip * this.clutch - 14 * (this.temperature - 293.15))) / 4200;
  }
}
