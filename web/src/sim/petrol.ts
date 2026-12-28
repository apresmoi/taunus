// The pump lever follows the auxiliary shaft as described on p. 128 of Ford's workshop manual.
// Pressure drives the float valve and return line. Aquino's wall film delays the petrol that reaches the cylinders.

import type { Faults } from './types';

const thermalInterval = 0.005; // s between temperature corrections, estimated
const returnArea = 1.4e-7; // m² effective return restriction, estimated
const needleArea = 2.1e-6; // m² effective needle seat, estimated

export const PETROL = 740; // kg/m³, representative summer petrol.
export const CAPACITY = 0.054; // m³, Ford fuel specifications.
export const DEPTH = 0.024; // m of usable head at the gauge setting, estimated.
const surface = 0.002; // m² clear of the float, estimated inside the SP5 model's 58–90 by 62 mm bowl.
const stroke = 1.62e-6; // m³ swept, inferred from Ford's minimum 350 ml in 15 s at 1,000 cam rpm.
const spring = 33000; // Pa, within Ford's 25–37 kPa dead head range.

/** Volumes in m³, gauge pressures in Pa, flows in kg/s. The line starts primed. */
export class Petrol {
  /** Petrol remaining in m³. */
  tank = CAPACITY / 2;
  /** Gauge pressure at the carburettor. */
  pressure = 0;
  /** Pressure drop on the tank side. */
  suction = 0;
  /** Flow out of the pump. */
  delivery = 0;
  /** Flow drawn from the tank. */
  intake = 0;
  /** Flow back to the tank. */
  returned = 0;
  /** Flow through the filter. */
  filter = 0;
  /** Fraction of full needle opening. */
  needle = 0;
  /** Flow into the bowl. */
  inlet = 0;
  /** Flow over the nozzle lip. */
  overflow = 0;
  /** Metres below the nominal float level. */
  level = 0;
  /** Fraction of a pump stroke held by petrol. */
  diaphragm = 0;
  /** Lift as a fraction of full stroke. */
  cam = 0;
  /** Vapour fraction in the supply line. */
  bubbles = 0;
  private elapsed = 1;
  private vapourPressure = 0;

  constructor(readonly faults: Faults = {}) {
    this.level = -(faults.floatHigh ?? 0);
  }

  /** The auxiliary shaft angle is in crank degrees. Disconnect the hose for Ford's delivery test. */
  step(dt: number, distributor: number, temperature: number, drawn: number, disconnected = false) {
    this.elapsed += dt;
    if (this.elapsed >= thermalInterval) {
      // Clausius–Clapeyron approximation for a blend with 55 kPa vapour pressure at 311 K.
      this.vapourPressure = 55000 * Math.exp(3300 * (1 / 311 - 1 / temperature));
      this.elapsed = 0;
    }
    // The lever only pulls. When the needle shuts, the spring cannot empty the chamber and the lever runs free
    // (Ford workshop p.128). The inlet check valve admits only the difference on the next stroke.
    this.cam = 0.5 - 0.5 * Math.cos((distributor * Math.PI) / 360);
    const pull = Math.max(0, this.cam - this.diaphragm);
    const strength = this.faults.weakFuelPump ?? 1;
    // Estimated 3.5 m of 5/16 inch supply hose (systems model), smoothed over the inlet check valve pulses.
    this.suction += (dt / (0.02 + dt)) * (Math.min(70000, 3000 + (7e7 * pull * stroke) / dt) - this.suction);
    const boiling = Math.min(1, Math.max(0, (this.vapourPressure + this.suction - 90000) / 22000));
    this.bubbles += (dt / (0.15 + dt)) * (boiling - this.bubbles);
    const fill = Math.min(this.tank, pull * stroke * strength * (1 - this.bubbles), dt * 0.00011);
    this.intake = (fill * PETROL) / dt;
    this.diaphragm += fill / stroke;
    // Quadratic losses in the outlet valve and filter. Hose elasticity and trapped air store about 2 ml at 30 kPa.
    const head = Math.max(0, spring * strength - this.pressure);
    const open = 1 - (this.faults.cloggedFuelFilter ?? 0);
    const out = Math.min((Math.max(0, this.diaphragm - this.cam) * stroke) / dt, 7e-7 * open * Math.sqrt(head));
    this.diaphragm -= (out * dt) / stroke;
    this.delivery = this.filter = out * PETROL;
    this.needle = Math.min(1, Math.max(0, (this.level + (this.faults.floatHigh ?? 0)) / 0.002));
    // Torricelli flow through an estimated 2 mm needle seat and a 0.52 mm return restriction.
    const speed = Math.sqrt((2 * this.pressure) / PETROL);
    this.returned = disconnected ? 0 : returnArea * speed * PETROL;
    this.inlet = disconnected ? 0 : needleArea * speed * this.needle * PETROL;
    this.pressure = disconnected ? 0 : Math.max(0, this.pressure + (dt * (this.delivery - this.inlet - this.returned)) / (PETROL * 7e-11));
    this.tank += (this.returned * dt) / PETROL - fill;
    // The main nozzle spills by gravity when the float is set above its lip.
    this.overflow = 2e-6 * PETROL * Math.sqrt(19.62 * Math.max(0, -this.level - 0.006));
    this.level = Math.min(DEPTH, this.level + (dt * (drawn + this.overflow - this.inlet)) / (surface * PETROL));
  }
}

/** First-order wall storage (Aquino's X-tau model). The carburettor already separates the impacting drops. */
export class WallFilm {
  /** Kilograms of liquid on the manifold walls. */
  mass = 0;
  /** Kilograms per second leaving the film. */
  evaporated = 0;
  private rate = 0;
  private elapsed = 1;

  step(dt: number, drops: number, wall: number) {
    this.elapsed += dt;
    if (this.elapsed >= thermalInterval) {
      // Estimated residence time of 3 s at 10 °C, halving every 17 K.
      this.rate = Math.min(100, Math.exp((wall - 283) * 0.041) / 3);
      this.elapsed = 0;
    }
    this.evaporated = (this.mass * this.rate) / (1 + dt * this.rate);
    this.mass += (drops - this.evaporated) * dt;
    return this.evaporated;
  }
}
