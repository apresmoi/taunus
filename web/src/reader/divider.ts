// The bar between the drawing and the list on a narrow screen. Dragging it divides the height. A click
// gives the drawing nearly all of it, or brings the list back.

import { makeButton } from '../dom';

const LARGE = 0.92; // the largest share of the drawing
const SMALL = 0.15;

export class Divider {
  readonly element: HTMLButtonElement;

  /** What the drawing has of the height. 0 leaves that to the stylesheet. */
  private share = 0;
  private dragged = false;

  /** `layout` is the grid whose rows it changes, and `stage` the element above the bar. */
  constructor(
    private readonly layout: HTMLElement,
    stage: HTMLElement,
  ) {
    this.element = makeButton('divider', () => {
      if (!this.dragged) this.divide(this.share > 0.8 ? 0 : LARGE);
    });
    this.element.setAttribute('aria-label', 'Make the drawing larger or smaller');
    let start = 0;
    this.element.addEventListener('pointerdown', (event) => {
      this.element.setPointerCapture(event.pointerId);
      this.dragged = false;
      start = event.clientY;
    });
    this.element.addEventListener('pointermove', (event) => {
      if (!this.element.hasPointerCapture(event.pointerId)) return;
      if (Math.abs(event.clientY - start) > 4) this.dragged = true;
      if (!this.dragged) return;
      const { top } = stage.getBoundingClientRect();
      const share = (event.clientY - top) / (layout.getBoundingClientRect().bottom - top);
      this.divide(Math.min(Math.max(share, SMALL), LARGE));
    });
  }

  /** Brings the list back if there is hardly any left of it. */
  makeRoom() {
    if (this.share > 0.75) this.divide(0);
  }

  private divide(share: number) {
    this.share = share;
    this.layout.style.setProperty('--drawing', share ? `${share / (1 - share)}fr` : '');
  }
}
