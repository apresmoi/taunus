// The pump feeds the bearings and hydraulic followers against a pressure relief valve.
// ASTM D341 gives the viscosity used to scale leakage from Ford's warm pressure test.

import type { Faults } from './types';

const relief = 480000; // Pa, estimated from Ford's warm test
const warningPressure = 45000; // Pa, estimated
const drainTime = 15000; // s, estimated follower drain time

// Approximate SAE 40 multigrade at 40 and 100 C (cSt). ASTM D341 double logarithm.
export function viscosity(kelvin: number, grade = 40) {
  const slope = Math.log(Math.log(121) / Math.log(14.7)) / Math.log(373.15 / 313.15);
  return ((Math.exp(Math.log(14.7) * (373.15 / Math.max(240, kelvin)) ** slope) - 0.7) * grade) / 40;
}

export class Oil {
  /** Gallery gauge pressure in Pa. */
  pressure = 0;
  /** Whether the low pressure warning is lit. */
  lamp = true;
  /** Pump load in Nm at the auxiliary shaft. */
  moment = 0;
  /** Air fraction at the pump inlet. */
  air = 0;
  /** Lost lift in metres by cylinder. */
  readonly play = new Float64Array(4);
  private empty = new Float64Array(4);

  constructor(
    readonly faults: Faults = {},
    readonly grade = 40,
    restSeconds = 43200,
  ) {
    for (let i = 0; i < 4; i++)
      this.play[i] =
        0.00038 * (this.empty[i] = (1 - Math.exp(-restSeconds / drainTime)) * (i === 0 ? 1 : 0.22)) + 0.001 * (faults.lifterPlay?.[i] ?? 0);
  }

  step(dt: number, auxiliarySpeed: number, temperature: number) {
    const viscosityRatio = viscosity(temperature, this.grade) / 14;
    const speed = Math.max(0, auxiliarySpeed);
    // Estimated 12 cc per turn. Pickup uncovers as more of the 4.3 L charge stays upstairs.
    const displacement = 12e-6 / (2 * Math.PI);
    const supply = Math.min(1, Math.max(0, ((this.faults.oilLevel ?? 1) - 0.00055 * speed) / 0.32));
    this.air += (1 - supply - this.air) * (1 - Math.exp(-dt / 0.15));
    const flow = displacement * speed * supply * (1 - this.air);
    // Journal leakage scales with clearance cubed. Set conductance by Ford's warm 2000 rpm test.
    const leakage = (3.8e-10 * (1 + 0.86 * (this.faults.wornBearings ?? 0)) ** 3) / viscosityRatio;

    const target = flow > leakage * relief ? relief + (flow - leakage * relief) / 6e-9 : flow / leakage;
    this.pressure += (target - this.pressure) * (1 - Math.exp(-dt / (0.075 + 0.36 * this.air)));
    this.lamp = this.pressure < warningPressure;
    this.moment = (this.pressure * displacement) / 0.8 + 0.001 * speed * Math.min(5, viscosityRatio);
    for (let i = 0; i < 4; i++) {
      // Estimated leak and refill rates per second. A stationary loaded follower slowly collapses.
      const leak = (1 / drainTime + Math.min(1, speed / 30) * 0.18) / viscosityRatio;
      const fill = this.pressure / 75000 / Math.sqrt(viscosityRatio);
      this.empty[i] += ((leak - (leak + fill) * this.empty[i]) * dt) / (1 + dt * (leak + fill));
      this.play[i] = 0.00038 * this.empty[i] + 0.001 * (this.faults.lifterPlay?.[i] ?? 0);
    }
  }
}
