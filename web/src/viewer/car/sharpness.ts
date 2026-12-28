// How finely the car is drawn while something moves: that has to be quick, so on a slow computer the picture gets
// coarser until it is. As soon as nothing moves any more, it is drawn once more as sharp as the screen can show it.

const SLOW = 26; // milliseconds from one picture to the next
const PATIENCE = 6; // slow pictures in a row before it gets coarser
const STEPS = [1, 0.8, 0.65, 0.5, 0.4]; // shares of the pixels across
const PAUSE = 250; // milliseconds after which it is another movement

export class Sharpness {
  private step = 0;
  private slow = 0;
  private last = 0;

  /** Something moves. Returns the share of the pixels across to draw. */
  moving(): number {
    const now = performance.now();
    const taken = now - this.last;
    this.last = now;
    if (taken < PAUSE) {
      this.slow = taken > SLOW ? this.slow + 1 : Math.max(0, this.slow - 0.5);
      if (this.slow >= PATIENCE && this.step < STEPS.length - 1) {
        this.step++;
        this.slow = 0;
      }
    }
    return STEPS[this.step];
  }
}
