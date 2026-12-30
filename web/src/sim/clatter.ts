// What one hears once when something breaks: a pane that falls into hundreds of pieces, wood that splinters, a wire that
// tears, a heavy soft body against the sheets. Pascals at one metre. Pitches, times and loudness are estimates by ear.

const MOST = 40; // pieces that ring at a time

/** Something that has been struck and rings until it has faded. */
interface Ring {
  phase: number;
  /** Radians a second, and how much of that is lost in a second. */
  pitch: number;
  falls: number;
  loud: number;
  /** One over the seconds in which it fades. */
  fades: number;
  /** How much of it is noise and not a tone. */
  rough: number;
}

export class Clatter {
  private readonly rings: Ring[] = [];
  /** Pieces of glass that have still to fall, and seconds since the pane burst. */
  private glass = { left: 0, since: 0, next: 0 };
  private seed = 9176;

  private chance(): number {
    this.seed = (Math.imul(1664525, this.seed) + 1013904223) | 0;
    return this.seed / 4294967296 + 0.5;
  }

  private strike(hertz: number, loud: number, seconds: number, rough = 0, falls = 0) {
    const ring = { phase: this.chance() * 6.28, pitch: hertz * 2 * Math.PI, falls, loud, fades: 1 / seconds, rough };
    if (this.rings.length < MOST) this.rings.push(ring);
    else this.rings[Math.floor(this.chance() * MOST)] = ring;
  }

  /** A pane bursts, `size` 1 for a windscreen. */
  burst(size = 1) {
    this.strike(1800, 3.2 * size, 0.012, 1);
    this.strike(5200, 1.6 * size, 0.03, 1);
    this.glass = { left: Math.round(260 * size), since: 0, next: 0.004 };
  }

  /** A trunk or a post breaks, so many metres thick. */
  splinter(thick: number) {
    const loud = Math.min(4, 0.6 + 12 * thick);
    this.strike(60 + 9 / Math.max(0.08, thick), loud, 0.09);
    for (let i = 0; i < 5; i++) this.strike(500 + 1900 * this.chance(), loud * (0.3 + 0.5 * this.chance()), 0.006 + 0.022 * this.chance(), 0.85);
  }

  /** A wire tears, and whips back. */
  snap() {
    this.strike(2600, 0.9, 0.006, 1);
    this.strike(330 + 420 * this.chance(), 0.5, 0.35, 0, 1.1);
  }

  /** Something heavy and soft lands on the sheets, with so many newton seconds. */
  thud(push: number) {
    const loud = Math.min(5, push / 900);
    this.strike(48, loud, 0.11);
    this.strike(93, 0.55 * loud, 0.07);
    this.strike(240, 0.25 * loud, 0.03, 0.7);
  }

  step(dt: number, noise: number): number {
    const { rings, glass } = this;
    if (glass.left) {
      glass.since += dt;
      if (glass.since > glass.next) {
        glass.left--;
        // Most of them fall at once, the last ones a second later.
        glass.next = glass.since + (0.0012 + 0.012 * glass.since) * (0.3 + 1.4 * this.chance());
        this.strike(2100 + 6400 * this.chance(), 0.05 + 0.3 * this.chance() ** 3, 0.004 + 0.03 * this.chance());
      }
    }
    let sum = 0;
    for (let i = rings.length - 1; i >= 0; i--) {
      const ring = rings[i];
      ring.phase += ring.pitch * dt;
      ring.pitch *= 1 - ring.falls * dt;
      ring.loud *= 1 - ring.fades * dt;
      sum += ring.loud * (ring.rough * noise * (0.5 + 0.5 * Math.sin(ring.phase)) + (1 - ring.rough) * Math.sin(ring.phase));
      if (ring.loud < 0.002) rings.splice(i, 1);
    }
    return sum;
  }

  hush() {
    this.rings.length = 0;
    this.glass.left = 0;
  }
}
