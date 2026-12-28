// What one hears from behind the dashboard: the contact of the flasher, and the motor of the wipers with the blades on the glass.

const { PI, sin, exp, abs, min } = Math;

/** What rings in the can of the flasher when its contact strikes: Hz, seconds until it has died away, and pascals. All estimated. */
const RINGS = [
  { pitch: 1870, lasts: 0.005, loud: 0.045 },
  { pitch: 3420, lasts: 0.0028, loud: 0.04 },
  { pitch: 6150, lasts: 0.0012, loud: 0.03 },
];
const OPENS = 0.55; // times as loud when it opens as when it closes
const OVER = 0.05; // seconds after which nothing is left of it
/** The motor turns 45 times a second, its worm wheel has 60 teeth, and rubber rubs over dry glass. */
const MOTOR = { turns: 45, hum: 0.0022, teeth: 60, whine: 0.0007, starts: 0.12 };
const RUBBER = 0.02;
const SWEEPS = 1.5 * PI; // rad/s, estimated for 45 sweeps and returns a minute

export class Dash {
  /** Pascals at one metre. */
  sound = 0;
  /** Where the blades are, from 0 at rest to 1. */
  wiper = 0;
  private wasClosed = false;
  private since = 1;
  private strength = 0;
  private motor = 0;
  private turned = 0;
  private swept = 0;
  private rubbed = 0;
  private slower = 0;
  private seed = 41;

  step(dt: number, isClosed: boolean, wipes: boolean) {
    this.sound = 0;
    if (isClosed !== this.wasClosed) {
      this.wasClosed = isClosed;
      this.since = 0;
      this.strength = isClosed ? 1 : OPENS;
    }
    if (this.since < OVER) {
      this.since += dt;
      for (const { pitch, lasts, loud } of RINGS) this.sound += this.strength * loud * exp(-this.since / lasts) * sin(2 * PI * pitch * this.since);
    }
    // A switch in the motor lets the blades go home first.
    const runs = wipes || this.wiper > 0.002;
    this.motor += (Number(runs) - this.motor) * min(1, dt / MOTOR.starts);
    if (this.motor < 1e-3) return;
    this.swept = runs ? (this.swept + SWEEPS * this.motor * dt) % (2 * PI) : 0;
    this.wiper = runs ? (1 - Math.cos(this.swept)) / 2 : 0;
    this.turned = (this.turned + 2 * PI * MOTOR.turns * this.motor * dt) % (2 * PI);
    this.seed = (Math.imul(this.seed, 1664525) + 1013904223) | 0;
    // Between 700 and 3500 Hz, as loud as the blades are fast.
    this.rubbed += (this.seed / 2147483648 - this.rubbed) * min(1, dt * 22000);
    this.slower += (this.rubbed - this.slower) * min(1, dt * 4400);
    this.sound +=
      this.motor * (MOTOR.hum * (sin(2 * this.turned) + 0.5 * sin(4 * this.turned)) + MOTOR.whine * sin(MOTOR.teeth * this.turned)) +
      RUBBER * abs(sin(this.swept)) * (this.rubbed - this.slower);
  }
}
