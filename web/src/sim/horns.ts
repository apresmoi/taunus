// The two horns behind the grille. In each a magnet pulls a diaphragm until that opens its own contact, some hundreds of
// times a second. The core strikes the magnet each time, and a disc on the diaphragm rings with it: that is the bright part.

const { PI, exp, cos, max, min } = Math;

/** Strokes a second at 12 V, estimated: a major third apart, as horns are sold in pairs. */
const PITCH = [405, 510];
const RING = [2 * PI * 2950, 2 * PI * 3350]; // of the discs
const DRAG = 1500; // of their swing in a second
const LOUD = 20; // which gives 111 dB at one metre and 12 V. Such horns are sold with 105 to 112 at two
const NARROW = 14; // how short each stroke is
const WORKS = 7; // volts below which the diaphragm hardly moves

export class Horns {
  /** Pascals at one metre. */
  sound = 0;
  private readonly phase = [0, 1.7];
  private readonly ring = [0, 0];
  private readonly swing = [0, 0];
  private strength = 0;

  step(dt: number, isOn: boolean, voltage: number) {
    const wanted = isOn ? max(0, min(1.15, (voltage - WORKS) / (12 - WORKS))) : 0;
    this.strength += (wanted - this.strength) * min(1, dt / (isOn ? 0.012 : 0.02));
    if (this.strength < 1e-4) return void (this.sound = 0);
    let sound = 0;
    for (let i = 0; i < 2; i++) {
      this.phase[i] = (this.phase[i] + 2 * PI * PITCH[i] * (0.94 + 0.06 * this.strength) * dt) % (2 * PI);
      const stroke = exp(NARROW * (cos(this.phase[i]) - 1)) - 0.107; // which is its mean
      this.swing[i] += dt * (RING[i] * (stroke - this.ring[i]) - DRAG * this.swing[i]);
      this.ring[i] += dt * RING[i] * this.swing[i];
      sound += 0.45 * stroke + 0.6 * (this.ring[i] - stroke);
    }
    this.sound = LOUD * this.strength * sound;
  }
}
