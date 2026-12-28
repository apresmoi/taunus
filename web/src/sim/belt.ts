// Three elastic runs transmit crank motion to the cam and pump shafts using the pitch radii in engine.json.
// The longest span vibrates like a stretched string and may strike the cover or jump a tooth.

import type { Belt, BeltNow, Faults } from './types';

// Pitch radii and straight runs from engine.json. The fixed idler joins two runs in series.
const radius = 0.05760613;
const tooth = 720 / 38;
const degrees = 360 / (Math.PI * radius);
const drive = 0.14887;
const middle = 0.30422;
const back = 0.1487 + 0.249 + 0.03775;
// Estimates for the 22 mm belt are 220 kN axial rigidity, 85 g/m and 190 N installed tension.
const rigidity = 220000;
const mass = 0.085;
const preload = 190;
const damping = 210; // N s/m, estimated axial damping
const coverGap = 0.004; // m, estimated
const MOVED = 12; // teeth in a second
export function spanFrequency(tension: number, length = middle) {
  return Math.sqrt(tension / mass) / (2 * length);
}

export class TimingBelt implements Belt {
  /** Cam position in crank degrees. */
  camshaft = 0;
  /** Auxiliary shaft position in crank degrees. */
  distributor = 0;
  /** Impact energy in joules this step. */
  blow = 0;
  /** Signed number of tooth jumps. */
  jumps = 0;
  /** Teeth traversed, including a jump in progress. */
  slipped = 0;
  private cam = 0;
  private auxiliary = 0;
  private camSpeed = 0;
  private auxiliarySpeed = 0;
  private displacement = 0;
  private velocity = 0;
  private previous = NaN;
  private lastLoad = 0;
  /** Teeth by which it was put on wrongly. When somebody moves it while the engine runs, that takes a moment. */
  private teeth: number;

  constructor(readonly faults: Faults = {}) {
    this.teeth = faults.beltTeeth ?? 0;
  }

  /** A new one, on its marks. */
  renew() {
    this.cam = this.auxiliary = this.displacement = this.velocity = this.lastLoad = 0;
    this.jumps = this.slipped = 0;
    this.previous = NaN;
  }

  /** Degrees of the crankshaft by which the camshaft now lags behind where its marks say. */
  get swing() {
    return this.cam * degrees;
  }

  get pumpSpeed() {
    return this.auxiliarySpeed / radius;
  }

  step(now: BeltNow) {
    const { dt, crank, speed } = now;
    const torn = this.faults.beltTorn;
    const travel = speed * radius * 0.5;
    if (Number.isNaN(this.previous)) {
      this.previous = crank - (speed * dt * 180) / Math.PI;
      this.camSpeed = this.auxiliarySpeed = torn ? 0 : travel;
    }
    const advance = (((crank - this.previous + 1080) % 720) - 360) / degrees;
    this.previous = crank;
    this.cam += advance - this.camSpeed * dt;
    this.auxiliary += advance - this.auxiliarySpeed * dt;
    this.blow = 0;
    let camForce = 0;
    let auxiliaryForce = 0;
    if (!torn) {
      const fraction = this.faults.beltTension ?? 1;
      // Below the take-up point the teeth have backlash. The cords cannot push.
      const bias = preload * fraction - 600 * Math.max(0, 0.35 - fraction);
      const first = Math.max(0, bias + (rigidity / drive) * this.auxiliary + damping * (travel - this.auxiliarySpeed));
      const second = Math.max(0, bias + (rigidity / middle) * (this.cam - this.auxiliary) + damping * (this.auxiliarySpeed - this.camSpeed));
      const third = Math.max(0, bias - (rigidity / back) * this.cam + damping * (this.camSpeed - travel));
      camForce = second - third;
      auxiliaryForce = first - second;
      // The longest free run bows under the small lateral component of tooth load.
      // The fundamental string mode has half the span mass. Allow 4 mm to the cover.
      const load = 0.016 * camForce;
      const frequencySquared = (Math.PI * Math.PI * (second + 4)) / (mass * middle * middle);
      this.velocity += dt * ((2 * load) / (mass * middle) - frequencySquared * this.displacement - 85 * this.velocity);
      this.displacement += this.velocity * dt;
      if (Math.abs(this.displacement) > coverGap) {
        this.displacement = Math.sign(this.displacement) * coverGap;
        this.blow = 0.22 * mass * middle * this.velocity * this.velocity;
        this.velocity *= -0.32;
      }
      // A lifted tooth loses flank support as torque reverses. Reset the elastic strain on re-engagement.
      if (
        this.lastLoad * load < 0 &&
        this.slipped === this.jumps &&
        Math.abs(this.displacement) > 0.0025 &&
        Math.abs(this.camSpeed - travel) > 0.24 + 12 * fraction
      ) {
        this.jumps += Math.sign(travel - this.camSpeed);
        this.blow += 0.04 * (travel - this.camSpeed) ** 2;
        this.camSpeed = travel;
        this.cam = this.auxiliary;
      }
      // Let one pitch pass before seating. An instantaneous jump implies infinite valve speed.
      const progress = (dt * Math.max(1, Math.abs(travel))) / 0.009525;
      this.slipped += Math.max(-progress, Math.min(progress, this.jumps - this.slipped));
      if (load !== 0) this.lastLoad = load;
    }
    // Effective masses are estimated shaft inertias divided by pitch radius squared.
    this.camSpeed += (dt * (camForce - now.camshaftMoment / radius - (torn ? 4 : 0.25) * this.camSpeed)) / 0.68;
    const pumpDrag = now.auxiliaryMoment / radius;
    if (torn) this.auxiliarySpeed = Math.max(0, this.auxiliarySpeed - (dt * (pumpDrag + 6 * this.auxiliarySpeed)) / 0.38);
    else this.auxiliarySpeed += (dt * (auxiliaryForce - pumpDrag - 0.3 * this.auxiliarySpeed)) / 0.38;
    const teethRemaining = (this.faults.beltTeeth ?? 0) - this.teeth;
    if (teethRemaining) this.teeth += Math.max(-MOVED * dt, Math.min(MOVED * dt, teethRemaining));
    const mark = crank - (this.teeth + this.slipped) * tooth;
    this.camshaft = (((mark - this.cam * degrees) % 720) + 720) % 720;
    this.distributor = (((mark - this.auxiliary * degrees) % 720) + 720) % 720;
  }
}
