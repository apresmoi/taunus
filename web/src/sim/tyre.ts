// Air pressure and carcass stiffness determine how far the wheel sinks and how much rubber meets the road.
// A brush model after Pacejka converts tread deformation into forces limited by the available grip.

import { pressures, type CarSpec } from './cars';

const REFERENCE_PRESSURE = 200000; // Pa, middle of the coast tests in bench/tyre.ts
const COLD = 293.15; // K, assumed inflation temperature
const HEAT_CAPACITY = 14000; // J/K, estimated

// Estimated dry peak friction, rolling multiplier, relative texture, and metres that a tyre sinks in under 3 kN.
const roads = {
  asphalt: [0.85, 1, 1, 0],
  concrete: [0.89, 1, 1.15, 0],
  cobbles: [0.66, 1.45, 2.5, 0],
  gravel: [0.51, 2.4, 3, 0.006],
  wet: [0.55, 1.08, 1.5, 0],
  earth: [0.6, 1.9, 1.9, 0.004],
  grass: [0.46, 3.6, 2.2, 0.014],
  sand: [0.42, 9, 1.5, 0.045],
  mud: [0.31, 7, 1.7, 0.055],
  tilled: [0.5, 6.5, 2, 0.028],
};
export type Surface = keyof typeof roads;
export const SURFACES = Object.keys(roads) as Surface[];
/** Whether that gives way under a wheel, which then leaves a rut. */
export const isLoose = (surface: Surface) => roads[surface][3] > 0;

export class Tyre {
  /** Wheel speed in rad/s. */
  speed = 0;
  /** Wheel rotation in radians. */
  angle = 0;
  /** Rubber and air temperature in K. */
  temperature = COLD;
  /** Gauge pressure in Pa. */
  pressure = 0;
  /** Vertical spring rate in N/m. */
  stiffness = 0;
  /** Reduction in height under load in metres. */
  deflection = 0;
  /** Contact patch length in metres. */
  length = 0;
  /** Contact patch width in metres. */
  width = 0;
  /** Mean contact pressure in Pa. */
  patchPressure = 0;
  /** Outward movement of the sidewall in metres. */
  bulge = 0;
  /** Effective rolling radius in metres. */
  radius = 0;
  /** Rolling resistance divided by load. */
  rolling = 0;
  /** Lateral stiffness in N/rad. */
  cornering = 0;
  /** Maximum resultant force in N. */
  grip = 0;
  /** Metres that it has pressed the ground down. */
  sink = 0;
  /** Fraction of tread life consumed. */
  wear = 0;
  /** Whether the bead has left the rim. */
  unseated = false;
  /** Longitudinal force in N. */
  forward = 0;
  /** Side force in N. */
  lateral = 0;
  /** Sliding excitation relative to a 3 kN load. */
  squeal = 0;
  /** Texture excitation weighted by speed and load. */
  noise = 0;
  private stretch = 0;
  private shear = 0;

  constructor(
    readonly spec: CarSpec,
    public cold: number = pressures[0][0],
  ) {
    this.inflate();
  }

  /** The patch is no longer stretched after the wheel leaves the ground. */
  release() {
    this.stretch = this.shear = this.forward = this.lateral = 0;
  }

  inflate() {
    // Fixed air mass, ideal gas at nearly constant volume. A displaced bead vents to atmosphere.
    this.pressure = this.unseated ? 0 : Math.max(0, ((101325 + this.cold) * this.temperature) / COLD - 101325);
    // Estimate the carcass intercept and pressure slope around 170 kN/m for a 175/70R13 (see bench/tyre).
    this.stiffness = ((30000 + 0.7 * this.pressure) * this.spec.width) / 0.175;
  }

  contact(load: number, surface: Surface = 'asphalt') {
    const pressureRatio = this.pressure / REFERENCE_PRESSURE;
    const sectionWidth = this.spec.width;
    const freeRadius = this.spec.radius;
    const road = roads[surface];
    this.deflection = Math.min(this.spec.sidewall * 0.85, load / this.stiffness);
    // Approximate the footprint as a rounded rectangle, shorter than the chord of a rigid circle.
    this.length = 1.55 * Math.sqrt(this.deflection * (2 * freeRadius - this.deflection));
    this.width =
      (sectionWidth * Math.min(0.92, 0.78 + (0.25 * this.deflection) / this.spec.sidewall)) / (1 + 0.18 * Math.max(0, pressureRatio - 1));
    this.patchPressure = load / Math.max(0.00001, 0.88 * this.width * this.length);
    this.bulge = 0.37 * this.deflection;
    this.radius = freeRadius - 0.5 * this.deflection;
    // Fit to the run-out series in bench/tyre, with extra flex loss near collapse.
    this.rolling = road[1] * (0.0098 + 0.0045 / Math.max(0.1, pressureRatio) + 0.09 * Math.max(0, 0.52 - pressureRatio) ** 2);
    const support = Math.min(1, 0.08 + pressureRatio * 1.1);
    // Relative friction of early casings and HR compounds is estimated from Corsa stopping distances.
    this.grip =
      (road[0] *
        (this.spec.year < 1981 ? (this.spec.width === 0.185 ? 0.96 : 0.92) : this.spec.width === 0.185 ? 1.09 : 1) *
        load *
        (0.46 + 0.54 * support) *
        (1 - 0.11 * Math.max(0, pressureRatio - 1))) /
      (1 + 0.4 * this.wear);
    // Estimated diminishing return with load about the 3 kN coast-test reference.
    const sensitivity = Math.max(0.65, 1 - 0.09 * (load / 3000 - 1));
    this.grip *= 0.75 + 0.25 * sensitivity;
    this.cornering = load * 13 * sensitivity * support * Math.min(1, this.width / (0.8 * sectionWidth));
  }
  // Angle is measured from the bottom in radians. Both displacements are positive metres on either side.
  inward(angle: number) {
    return Math.max(0, this.deflection - this.spec.radius * (1 - Math.cos(angle)));
  }

  outward(angle: number) {
    return this.bulge * Math.max(0, 1 - (this.spec.radius * (1 - Math.cos(angle))) / Math.max(0.00001, 2 * this.deflection));
  }

  step(dt: number, longitudinal: number, sideways: number, load: number, surface: Surface) {
    this.inflate();
    this.contact(load, surface);
    const speed = Math.abs(longitudinal);
    const slip = this.speed * this.radius - longitudinal;
    // A lumped brush (Pacejka, Tyre and Vehicle Dynamics). Replace deflected bristles as rubber leaves
    // the patch. The longer lateral relaxation includes the sidewall. At rest the bristles can hold a slope.
    const travel = Math.max(speed, Math.abs(this.speed * this.radius));
    const relax = 0.1 + this.length;
    this.stretch = (this.stretch + dt * slip) / (1 + (dt * travel) / relax);
    this.shear = (this.shear - dt * sideways) / (1 + (dt * travel) / (1.5 * relax));
    const x = (load * 15 * this.stretch) / relax;
    const y = (this.cornering * this.shear) / (1.5 * relax);
    // Estimated lateral peak relative to straight braking, fitted to the period skidpad comparison.
    const demand = Math.sqrt(x * x + (y / 0.8) ** 2);
    const sliding = Math.sqrt(slip * slip + sideways * sideways);
    const scale = Math.min(1, this.grip / Math.max(0.01, demand));
    this.stretch *= scale;
    this.shear *= scale;
    // Sliding loss fitted separately from peak traction against the locked-wheel road tests.
    const loss = this.spec.year < 1981 ? 0.18 + 0.1 * Math.min(1, sliding / 12) : 0.195;
    const friction = scale * (1 - ((1 - scale) * loss * sliding) / (1 + sliding));
    this.forward = x * friction;
    this.lateral = y * friction;
    // Estimate bead retention from inflation force over a strip of the rim seat.
    if (this.pressure < 35000 && Math.abs(this.lateral) > 150 + this.pressure * 0.026) this.unseated = true;
    const heat = Math.max(0, this.forward * slip - this.lateral * sideways) + load * this.rolling * travel;
    // Estimated effective rubber heat capacity in J/K, convection in W/K and wear energy in J.
    this.temperature += (dt * (heat * 0.67 - (12 + travel * 1.7) * (this.temperature - COLD))) / HEAT_CAPACITY;
    this.wear = Math.min(1, this.wear + (dt * heat * (1 + 3 * Math.max(0, this.pressure / REFERENCE_PRESSURE - 1))) / 2e9);
    this.squeal = ((1 - scale) * Math.min(1, sliding / 4) * load) / 3000;
    this.noise = (roads[surface][2] * travel * load) / 3000;
    // A wheel that spins or slides digs itself in. Estimated, over a third of a metre of way or half a second.
    const deep = roads[surface][3] * Math.min(2.2, load / 3000) * (1 + 1.6 * Math.min(1, sliding / 3));
    this.sink += (deep - this.sink) * Math.min(1, dt * (travel / 0.33 + 2));
  }
}
