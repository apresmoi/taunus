// What one hears of a car that rolls: rubber on the road, and the air that is torn apart around the body. Pascals at one metre.
// The levels are A-weighted and estimated after what tests of the seventies and eighties found beside the road: tyres on
// asphalt pass at 80 km/h with 72 dB at 7.5 m, which is 90 at one metre, and get 9 dB louder with twice the speed (Sandberg
// and Ejsmont, Tyre/Road Noise). The air gets 18 dB louder, and is heard above the tyres from about 120 km/h on.

import type { Tyre } from './tyre';

const { exp, PI, sin, cos, sqrt, abs, max } = Math;

/** For all four tyres at 80 km/h with 3 kN on each, by what of them sounds. Set with bench/inside.ts. */
const TYRES = { chippings: 0.034, thrum: 0.14, cavity: 0.003, blocks: 0.0034 };
const WIND = 2.5e-4; // times the cube of the speed in m/s
const AT = 80 / 3.6; // m/s
/** The air in a tyre rings when one wave fits into its ring, about 0.47 m across. */
const CAVITY = 2 * PI * 232;
const CAVITY_DRAG = 90; // of its swing in a second
const BLOCKS = 57; // round the tread
const COBBLE = 0.17; // m from one to the next
/** Stones that a wheel throws against the body on gravel: how many for each metre, and how the sheet rings. */
const STONES = { each: 3.5, loud: 1.6, ring: 2 * PI * 2300, drag: 950 };
const SQUEAL = 2.4; // Pa of a tyre that slides with 3 kN on it, about 102 dB
const FLAP = 4; // Pa of a flat tyre at 10 m/s, each time that its crease comes round

export interface Rolls extends Tyre {
  /** The phase of its squeal. */
  tone: number;
}

export class Rolling {
  tyres = 0;
  wind = 0;
  private seed = 2731;
  private dt = 0;
  // Shares by which the filters go on in a step
  private quick = 0;
  private middle = 0;
  private slow = 0;
  private lazy = 0;
  private high = 0;
  private mid = 0;
  private low = 0;
  private lower = 0;
  private ring = 0;
  private swing = 0;
  private breath = 0;
  private deep = 0;
  private gust = 0;
  private stone = 0;
  private flight = 0;

  private chance(): number {
    this.seed = (Math.imul(1664525, this.seed) + 1013904223) | 0;
    return this.seed / 2147483648;
  }

  /** `air` is the speed of the car against the air in m/s, `onGravel` whether a wheel is on loose stones. */
  step(dt: number, wheels: readonly Rolls[], air: number, onGravel: readonly boolean[]) {
    if (dt !== this.dt) {
      this.dt = dt;
      [this.quick, this.middle, this.slow, this.lazy] = [2100, 430, 95, 1.3].map((hertz) => 1 - exp(-2 * PI * hertz * dt));
    }
    const grit = this.chance();
    this.high += this.quick * (grit - this.high);
    this.mid += this.middle * (grit - this.mid);
    this.low += this.slow * (grit - this.low);
    this.lower += this.slow * (this.low - this.lower);
    this.swing += dt * (CAVITY * (grit - this.ring) - CAVITY_DRAG * this.swing);
    this.ring += dt * CAVITY * this.swing;
    const noise = TYRES.chippings * (this.high - this.mid) + TYRES.thrum * this.lower + TYRES.cavity * this.ring;
    let sound = 0;
    let thrown = 0;
    for (let i = 0; i < wheels.length; i++) {
      const wheel = wheels[i];
      const speed = abs(wheel.speed) * wheel.radius;
      const way = wheel.angle * wheel.radius;
      // The noise of the tyre has its texture and load in it, and grows with the speed. Beside that it grows once more by half as much.
      const level = wheel.noise * sqrt(speed / AT);
      const cobbles = wheel.noise > speed * 2 && !onGravel[i] ? 1 + 0.8 * cos((2 * PI * way) / COBBLE) : 1;
      sound += level * (noise * cobbles + TYRES.blocks * sin(BLOCKS * wheel.angle + i));
      const crushed = wheel.deflection / 0.089;
      if (crushed > 0.3) sound += FLAP * crushed ** 3 * (speed / 10) * max(0, cos(wheel.angle) - 0.93) * 14 * (0.7 + 0.3 * grit);
      if (wheel.squeal > 0.002) {
        // Rubber sticks and slips: no pure tone, and never quite the same
        wheel.tone += dt * (4700 + 900 * wheel.squeal + 60 * i + 2400 * this.mid);
        sound += SQUEAL * wheel.squeal * (0.72 * sin(wheel.tone) + 0.24 * sin(2 * wheel.tone + 1) + 0.12 * sin(3 * wheel.tone) + 0.5 * (this.high - this.mid));
      }
      if (onGravel[i] && this.chance() * 0.5 + 0.5 < speed * STONES.each * dt) thrown += this.chance() * STONES.loud;
    }
    this.flight += dt * (-STONES.ring * this.stone - STONES.drag * this.flight) + thrown;
    this.stone += dt * STONES.ring * this.flight;
    this.tyres = sound + this.stone;

    const breath = this.chance();
    this.breath += this.middle * (breath - this.breath);
    this.deep += this.slow * (this.breath - this.deep);
    this.gust += this.lazy * (breath * 9 - this.gust);
    this.wind = WIND * abs(air) ** 3 * (this.breath - 0.7 * this.deep + 0.12 * (this.high - this.mid)) * (1 + this.gust);
  }
}
