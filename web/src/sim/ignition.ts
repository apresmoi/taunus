// Ford's distributor curves on pp. 262–265 set the instant the points separate. The coil and condenser
// then exchange energy until the voltage can bridge a gap, with breakdown estimated from Paschen's law.

import { AIR_OUTSIDE } from './gas';
import type { Faults, Ignition, IgnitionNow } from './types';

// Ford, owner's manual p. 100 and workshop manual p. 9. Angles here are crank degrees.
export const initialTiming = { early: 10, manual: 12, sp: 14, automatic: 16 };
// Lead numbers are the stamped cylinder numbers, 1 through 4.
const order = [1, 3, 4, 2];
const normalGap = 0.000475; // m, nominal breaker setting
const plugGap = 0.00086; // m, midpoint of the 0.81 to 0.91 mm range

// Midpoints on the distributor machine, workshop pp. 262–265. Both speed and angle are half the crank's.
const weights = [375, 0, 500, 1, 750, 3.25, 1000, 6, 1500, 9.5, 2000, 13.25, 2250, 14.75];
const capsule = [0, 0, 17, 0.625, 34, 5.75, 51, 10.5, 68, 12];

function travel(table: number[], x: number): number {
  if (x <= table[0]) return table[1];
  for (let i = 2; i < table.length; i += 2) {
    if (x <= table[i]) return table[i - 1] + ((table[i + 1] - table[i - 1]) * (x - table[i - 2])) / (table[i] - table[i - 2]);
  }
  return table[table.length - 1];
}

// Paschen's law for air, A = 112.5 and B = 2737.5 in kPa cm, with estimated emission coefficient
// 0.01. Replace pressure by density relative to 293 K. Below the minimum this fit ceases to apply.
export function breakdown(gap: number, pressure: number, temperature: number): number {
  if (gap <= 0) return 0;
  const product = Math.max(0.112, (gap * pressure * 29.3) / temperature);
  return (2737.5 * product) / Math.log((112.5 * product) / Math.log(101));
}

export function plugVoltage(gap: number, pressure: number, temperature: number): number {
  return 0.75 * breakdown(gap, pressure, temperature);
}

// The resistance wire is 1.3–1.4 ohm in circuits.json, ignition. The rest are estimates for a
// ballasted coil, not measurements of R-DG-12. Compare Haynes, Pinto/Bobcat, ignition (1–2 ohm),
// and Denton, Automobile Electrical and Electronic Systems, 3rd ed., ch. 8 (30 mJ stored at 6000).
const ballast = 1.35;
const primary = 1.55;
export const inductance = 0.007;
const turns = 90;
const secondary = 9000;
// Comparable breaker condensers measure 0.228–0.235 µF (Change the Condenser, Santa Anita A's,
// 2023). Estimate another 75 pF of winding capacitance referred back through the transformer.
const condenser = 0.23e-6;
const stray = 75e-12 * turns * turns;

// Approximate each of the four rounded cam lobes by a cosine, with an estimated 52° dwell.
// Shifting the fixed point moves both crossings, so a wider gap also advances the spark.
const halfWidth = 38;
const lift = (2 * normalGap) / (1 - Math.cos((halfWidth * Math.PI) / 90));

export class Distributor implements Ignition {
  /** Joules delivered to each plug this step. */
  readonly spark = new Float64Array(4);
  /** Last firing voltage in V by cylinder. */
  readonly lastBreakdown = new Float64Array(4);
  /** Current drawn at the switch in A. */
  current = 0;
  /** Current in the primary circuit in A. */
  primaryCurrent = 0;
  primaryVoltage = 0; // Volts at the breaker relative to the block.
  /** Voltage at the coil tower in V. */
  secondaryVoltage = 0;
  dwell = 52; // Distributor degrees.
  /** Crank degrees before top dead centre. */
  advance = 0;
  /** Advance from the weights in crank degrees. */
  centrifugal = 0;
  /** Advance from the diaphragm in crank degrees. */
  vacuumAdvance = 0;
  terminal = 0; // Index into the cap in firing order, starting at zero.
  rotorOffset = 0; // Crank degrees of misalignment between rotor and breaker cam.
  /** Whether the breaker contacts touch. */
  closed = false;
  /** Whether current is arcing across the contacts. */
  pointsArc = false;
  private gap = normalGap;
  private magneticCurrent = 0;
  private voltage = 0;
  private burning = -1;
  private bounce = 0;
  private wasOnCam = false;
  private elapsed = 0;
  /** Where the rotor is, in degrees of the distributor's shaft from the terminal of the first cylinder. */
  rotor = 0;
  /** Whether a spark burns at the plug of this cylinder. */
  sparking(cylinder: number): number {
    return Number(this.burning === cylinder);
  }

  get storedEnergy(): number {
    return 0.5 * inductance * this.magneticCurrent * this.magneticCurrent;
  }

  constructor(
    readonly faults: Faults = {},
    readonly initial: number = initialTiming.manual,
  ) {}

  step(now: IgnitionNow): void {
    const { dt, supply } = now;
    const faults = this.faults;
    this.spark.fill(0);
    const shaft = this.advanceShaft(now);
    const phase = shaft + this.vacuumAdvance + 52 - this.dwell;
    const onCam = phase - 180 * Math.floor(phase / 180) < 180 - 2 * this.dwell;
    const rotor = shaft + this.rotorOffset;
    this.rotor = rotor / 2;
    const nearest = Math.round(rotor / 180);
    this.terminal = nearest & 3;
    const wear = faults.burntPoints ?? 0;
    const closed = this.contacts(onCam, now.speed, wear, dt);
    const resistance = primary + (now.bridged ? 0.04 : ballast);
    const contact = 0.03 + 4 * wear * wear;
    const strength = Math.max(0, faults.weakCoil ?? 1);
    const ratio = turns * strength;
    let coilCurrent = this.magneticCurrent;
    let coilVoltage = this.voltage;
    if (closed) {
      this.burning = -1;
      this.pointsArc = false;
      coilCurrent += ((supply - (resistance + contact) * coilCurrent) * dt) / inductance;
      coilVoltage = contact * coilCurrent - supply;
    } else if (this.burning >= 0 || this.pointsArc) {
      // Secondary current equals primary current divided by the turns ratio. The conducting rotor drops an estimated 180 V,
      // and the ionised plug channel about 0.9 kV/mm plus 150 V at the electrodes.
      const plug = this.burning;
      const burn = plug < 0 ? 0 : 150 + 9e5 * (faults.plugGap?.[plug] ?? plugGap);
      const turnsRatio = Math.max(1, ratio);
      coilVoltage = plug < 0 ? 28 : (180 + burn + (secondary * coilCurrent) / turnsRatio) / turnsRatio;
      const next = Math.max(0, coilCurrent - (dt * coilVoltage) / inductance);
      if (plug >= 0) {
        const leak = faults.fouledPlug?.[plug] ?? 0;
        this.spark[plug] = Math.max(0, (coilCurrent + next) / (2 * turnsRatio) - (burn * leak * leak) / 20000) * burn * dt;
      }
      coilCurrent = next;
      if (coilCurrent === 0) {
        this.burning = -1;
        this.pointsArc = false;
      }
    } else {
      // Integrate L di/dt = -v - Ri, C dv/dt = coilCurrent - Gv by the trapezoidal rule.
      // v is the flyback above supply. Core losses are estimated as 120 ohm in parallel.
      const capacity = stray + (faults.deadCondenser ? 0 : condenser);
      const cylinder = (faults.leads ?? order)[this.terminal] - 1;
      const dirt = faults.fouledPlug?.[cylinder] ?? 0;
      const conductance = 1 / 120 + (ratio * ratio * dirt * dirt) / 20000;
      const inductiveStep = dt / (2 * inductance);
      const capacitiveStep = dt / (2 * capacity);
      const middle =
        (coilVoltage + (capacitiveStep * coilCurrent) / (1 + inductiveStep * resistance)) /
        (1 + capacitiveStep * (conductance + inductiveStep / (1 + inductiveStep * resistance)));
      const next = 2 * middle - coilVoltage;
      const before = coilCurrent;
      const previous = coilVoltage;
      // Fast voltage rise strikes the separating points before their metal vapour clears.
      // Estimate a 30 V/µs withstand rate at the contacts (50 nF local stray) and 28 V arc drop referred to the winding.
      if (this.closed && coilCurrent > 30e6 * ((faults.deadCondenser ? 0 : condenser) + 0.05e-6)) {
        this.pointsArc = true;
        coilVoltage = 28;
      } else {
        coilCurrent = (2 * (coilCurrent - inductiveStep * middle)) / (1 + inductiveStep * resistance) - coilCurrent;
        coilVoltage = next;
        if (coilVoltage * ratio > 1000 && coilCurrent > 0) {
          // The cap moves with the housing. Vacuum moves only the breaker plate. Estimate
          // a 22 mm rotor radius, 14° combined half-width and a 0.4 mm radial gap.
          const offset = rotor - nearest * 180;
          let needed = Infinity;
          let plug = -1;
          for (let neighbour = 0; neighbour < 2; neighbour++) {
            const distance = neighbour ? 180 - Math.abs(offset) : Math.abs(offset);
            const span = (Math.max(0, distance - 28) * Math.PI) / 360;
            if (span > 0.6) continue;
            const terminal = (nearest + (offset < 0 ? -neighbour : neighbour)) & 3;
            const plugIndex = (faults.leads ?? order)[terminal] - 1;
            const gas = now.cylinders[plugIndex];
            const gap = faults.plugGap?.[plugIndex] ?? plugGap;
            if (!gas || faults.deadPlug?.[plugIndex] || gap <= 0) continue;
            // Estimate a 25% reduction from the uniform-field result at the sharp electrodes.
            const required = breakdown(0.0004 + 0.022 * span, AIR_OUTSIDE, 293) + plugVoltage(gap, gas.pressure, gas.temperature);
            if (required < needed) {
              needed = required;
              plug = plugIndex;
            }
          }
          if (coilVoltage * ratio >= needed) {
            this.lastBreakdown[plug] = needed;
            this.burning = plug;
            // Only the cable and winding capacitance discharge directly into the channel.
            const crossing = needed / ratio;
            const fraction = Math.max(0, Math.min(1, (crossing - previous) / (coilVoltage - previous || 1)));
            coilCurrent = before + fraction * (coilCurrent - before);
            this.spark[plug] = 0.5 * stray * crossing * crossing * (1 - dirt);
            coilVoltage = crossing;
          }
        }
      }
    }
    this.closed = closed;
    this.magneticCurrent = coilCurrent;
    this.voltage = coilVoltage;
    this.primaryCurrent = closed || this.pointsArc || this.burning < 0 ? coilCurrent : 0;
    this.current = supply > 0 ? this.primaryCurrent : 0;
    this.primaryVoltage = supply + coilVoltage;
    this.secondaryVoltage = coilVoltage * ratio;
  }

  private advanceShaft(now: IgnitionNow) {
    const { dt, distributor, speed } = now;
    const faults = this.faults;
    this.elapsed += dt;
    if (this.elapsed >= 0.001) {
      // Estimate 60 and 35 ms for the damped weights and diaphragm respectively.
      if (!faults.stuckAdvance)
        this.centrifugal += ((2 * travel(weights, (speed * 15) / Math.PI) - this.centrifugal) * this.elapsed) / (0.06 + this.elapsed);
      const target = faults.leakyVacuumCapsule ? 0 : 2 * travel(capsule, now.vacuum / 1000);
      this.vacuumAdvance += ((target - this.vacuumAdvance) * this.elapsed) / (0.035 + this.elapsed);
      this.elapsed = 0;
    }
    const gap = faults.pointsGap ?? normalGap;
    if (gap !== this.gap) {
      this.gap = gap;
      this.dwell = 90 - (Math.acos(Math.max(-1, Math.min(1, 1 - (2 * gap) / lift))) * 90) / Math.PI;
    }
    const shaft = distributor + this.initial + (faults.advance ?? 0) + this.centrifugal;
    this.advance = shaft - distributor + this.vacuumAdvance + 52 - this.dwell;
    return shaft;
  }

  private contacts(onCam: boolean, speed: number, wear: number, dt: number) {
    const gap = this.gap;
    // Ford p. 262 gives 17–21 oz spring force. Estimate 5 g moving mass and 0.25 restitution.
    // The closing velocity and spring acceleration set the time of the first rebound.
    const touching = this.wasOnCam && !onCam;
    if (touching) {
      const impact = Math.abs(speed) * Math.sqrt(Math.max(0, gap * (lift - gap))) * 2;
      this.bounce = Math.max(0, ((0.5 + wear) * impact * 0.005) / 5.28 - 0.00019);
    }
    this.wasOnCam = onCam;
    const closed = !onCam && (touching || this.bounce <= 0);
    if (!touching) this.bounce -= dt;
    return closed;
  }
}
