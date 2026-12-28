// The flasher of the turn signals: a can with a hot wire in it. As long as its contact is open, the current of the lamps goes
// through the wire, too weak to light them. The wire gets longer until the contact closes: the lamps burn, the wire cools,
// and pulls it open again. A coil that carries the current of the lamps holds the contact, the longer the stronger that is.
// So with one bulb burnt out it lets go early, and flashes twice as fast: Ford's sign of a dead bulb (owner's manual, p. 34).

const SLOWLY = 0.72; // seconds that the wire takes, estimated for 90 flashes a minute
const HEAT = 2.2; // how far the wire would get at the voltage of a running engine, where 1 closes the contact
const RUNNING = 13.8; // V
const HOLDS = 0.45; // of that way, by which the wire has to cool with both bulbs
const BOTH = 3.6; // A of two hot bulbs of 21 W

export class Flasher {
  /** Whether the lamps get their current. */
  isClosed = false;
  private wire = 0;

  /** `volts` are 0 while nobody signals, and `amperes` what the lamps would draw. */
  step(dt: number, volts: number, amperes: number) {
    const heat = this.isClosed || amperes < 0.1 ? 0 : HEAT * (volts / RUNNING) ** 2;
    this.wire += ((heat - this.wire) * dt) / SLOWLY;
    if (volts < 1 || this.wire < 1 - HOLDS * Math.min(1, amperes / BOTH)) this.isClosed = false;
    else if (this.wire > 1) this.isClosed = true;
  }
}
