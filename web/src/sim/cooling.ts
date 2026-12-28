// The head, liners, intake, oil and coolant exchange heat through estimated thermal conductances.
// Ford's coolant capacities set the heat storage available before the cap vents steam.

import type { Faults } from './types';

const RESERVE = 0.55; // L, estimated
const BOILING = 391.15; // K under the cap, estimated
const LATENT_HEAT = 2.2e6; // J/kg, estimated
const OPENING = 358.15; // K, estimated start of thermostat travel

export class Cooling {
  /** Cylinder head temperature in K. */
  head: number;
  /** Cylinder liner temperature in K. */
  walls: number;
  /** Inlet wall temperature in K. */
  manifold: number;
  /** Sump temperature in K. */
  oil: number;
  /** Coolant temperature in K. */
  water: number;
  /** Fraction of full radiator opening. */
  thermostat = 0;
  /** Gauge travel from zero to one. */
  needle = 0;
  /** Litres remaining in the expansion tank. */
  reserve: number;
  /** Litres lost after exhausting the reserve. */
  lost = 0;

  constructor(
    readonly faults: Faults = {},
    readonly ambient = 293.15,
    readonly litres = 8.6,
  ) {
    this.head = this.walls = this.manifold = this.oil = this.water = ambient;
    this.reserve = RESERVE * (faults.coolant ?? 1);
  }

  /** With this share of the coolant that belongs in it. */
  fill(share: number) {
    this.reserve = RESERVE * share;
    this.lost = 0;
  }
  // Heat is watts transferred from gas to metal, not fuel power. Capacities are estimated
  // from iron at 460 J/kg K, 4.3 L of oil and Ford's 8.6 L (8.4 for the two litre).
  step(dt: number, speed: number, roadSpeed: number, heat: number, ambient = this.ambient, friction = 0) {
    const pump = Math.abs(speed) * (this.faults.fanBelt ?? 1);
    const water = Math.max(0, this.litres * (this.faults.coolant ?? 1) - this.lost);
    const fill = Math.min(1, water / (0.7 * this.litres));
    const circulation = (0.04 + Math.sqrt(pump / 200)) * fill * fill;
    // Estimated conductances in W/K. The wax motor takes seconds to follow the outlet.
    const stuck = this.faults.thermostat;
    const target = stuck === 'stuck shut' ? 0 : stuck === 'stuck open' ? 1 : Math.min(1, Math.max(0, (this.water - OPENING) / 7));
    this.thermostat += (target - this.thermostat) * (1 - Math.exp(-dt / 4));
    const air = 15 + Math.sqrt(roadSpeed * roadSpeed + 0.0016 * pump * pump) * 29;
    const radiator = (this.thermostat * (this.faults.radiator ?? 1) * air * circulation) / (circulation + air / 1800);
    const jacket = circulation * 1150 * (this.head - this.water);
    const liner = circulation * 950 * (this.walls - this.water);
    const block = 350 * (this.head - this.walls);
    const sump = 140 * (this.walls - this.oil);
    const intake = 45 * (this.head - this.manifold);
    this.head += (dt * (0.6 * heat - jacket - block - intake - 12 * (this.head - ambient))) / 18500;
    this.walls += (dt * (0.4 * heat + block - liner - sump - 14 * (this.walls - ambient))) / 42000;
    this.manifold += (dt * (intake - 22 * (this.manifold - ambient))) / 4200;
    this.oil += (dt * (sump + friction - 18 * (this.oil - ambient))) / (1400 + 6900 * (this.faults.oilLevel ?? 1));
    if (water > 0) {
      const capacity = water * 3800;
      const energy = dt * (jacket + liner - radiator * (this.water - ambient));
      // Estimate 118 C under the cap and 2.2 MJ/kg lost to steam.
      const excess = Math.max(0, energy + (this.water - BOILING) * capacity);
      this.water += (energy - excess) / capacity;
      const steam = excess / LATENT_HEAT;
      this.lost += Math.max(0, steam - this.reserve);
      this.reserve = Math.max(0, this.reserve - steam);
    }
    this.needle += (Math.max(0, Math.min(1, (this.head - 323.15) / 100)) - this.needle) * (1 - Math.exp(-dt / 12));
  }
}
