// A spark starts a flame whose speed follows Metghalchi and Keck with estimated turbulence.
// The Douaud and Eyzat delay accumulates in the unburnt charge until it ignites and excites the chamber.

import type { Volume } from './pipes';

const IGNITION_ENERGY = 0.00035; // J, estimated minimum for a kernel
const END_GAS_EXPONENT = 0.218; // estimated adiabatic temperature exponent

export class Flame {
  /** Radius of the expanding front in metres, zero when extinguished. */
  radius = 0;
  /** Fraction swept by the current or last flame. */
  progress = 0;
  private integral = 0;
  private charge = 0;
  private startPressure = 0;
  private startTemperature = 0;
  private variation = 1;
  private spark = 0;
  /** Pressure rise in Pa due to autoignition this step. */
  knock = 0;
  /** Oscillating pressure in Pa after knock. */
  ring = 0;
  private velocity = 0;

  constructor(private seed: number) {}
  private random() {
    this.seed = (Math.imul(this.seed, 1664525) + 1013904223) >>> 0;
    return this.seed / 4294967296;
  }

  step(gas: Volume, dt: number, joules: number, speed: number, bore: number, octane: number) {
    this.knock = 0;
    this.spark = this.spark * 0.94 + joules;
    if (this.spark > IGNITION_ENERGY && !this.radius) {
      const equivalenceRatio = (14.6 * gas.fuel) / Math.max(0.001, 1 - gas.fuel - gas.burnt) + 0.09 * (this.random() - 0.5);
      this.spark = 0;
      if (equivalenceRatio > 0.56 && equivalenceRatio < 1.9 && gas.burnt < 0.42) {
        this.radius = 0.001;
        this.progress = this.integral = 0;
        this.charge = gas.petrol;
        this.startPressure = gas.pressure;
        this.startTemperature = gas.temperature;
        // Metghalchi and Keck petrol correlation near the reference state. Turbulence varies each cycle.
        this.variation = (0.87 + 0.26 * this.random()) * Math.max(0.04, 0.305 - 0.55 * (equivalenceRatio - 1.21) ** 2) * (1 - 1.85 * gas.burnt);
      }
    }
    if (this.radius) this.advance(gas, dt, speed, bore, octane);
    gas.flame = this.radius;
    this.resonate(gas.temperature, dt, bore);
  }

  private advance(gas: Volume, dt: number, speed: number, bore: number, octane: number) {
    const pressureBar = gas.pressure / 1e5;
    const endTemperature = this.startTemperature * (gas.pressure / this.startPressure) ** END_GAS_EXPONENT;
    const laminar = this.variation * (endTemperature / 298) ** 2 * pressureBar ** -0.16;
    // Mean piston speed feeds eddies. Small kernels see only the smallest scales.
    const turbulent = ((1.4 + 0.014 * speed + 0.000058 * speed * speed) * Math.sqrt(laminar) * this.radius) / (this.radius + 0.002);
    this.radius += dt * (laminar + turbulent);
    // The sphere flattens between the head and piston, then crosses the bore as a disc.
    const radiusFraction = Math.min(1, this.radius / (0.63 * bore));
    const swept = radiusFraction * radiusFraction * (2 - radiusFraction) * Math.min(1, (this.radius * 1.1 * bore * bore) / gas.volume);
    const fraction = Math.max(0, swept - this.progress);
    this.progress += fraction;
    gas.burn(fraction * this.charge);
    // Douaud and Eyzat delay in milliseconds, with adiabatic compression of the unburnt zone.
    if (endTemperature > 600 && this.progress < 0.94)
      this.integral += (dt * 1000 * pressureBar ** 1.7 * Math.exp(-3800 / endTemperature)) / (17.68 * (octane / 100) ** 3.402);
    if (this.integral >= 1) {
      gas.update();
      const before = gas.pressure;
      gas.burn(gas.petrol);
      gas.update();
      this.knock = gas.pressure - before;
      this.ring += this.knock * 0.12;
      this.radius = 0;
    }
    if (this.radius > bore || this.progress >= 1 || gas.petrol < 1e-10 || laminar < 0.015 || gas.temperature < 240) this.radius = 0;
  }

  private resonate(temperature: number, dt: number, bore: number) {
    // First transverse mode of a circular chamber, with an estimated 1 ms decay.
    if (Math.abs(this.ring) + Math.abs(this.velocity) > 1) {
      const phaseStep = ((3.682 * Math.sqrt(370 * temperature)) / bore) * dt;
      this.velocity = (this.velocity - phaseStep * this.ring) * 0.96;
      this.ring += phaseStep * this.velocity;
    }
  }
}
