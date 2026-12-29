// What lies over a 3D view: panels that the model keeps clear of, and buttons that no name should hide behind.

import type { Rect } from './camera/flying';

/** The side of the window that something takes for itself. */
export type Edge = 'top' | 'left' | 'bottom';

export class Covers {
  /** They have changed, or their sizes. */
  onChange: () => void = () => {};

  private readonly elements = new Map<Element, Edge | undefined>();
  private readonly sizes = new ResizeObserver(() => this.onChange());

  /** Something without an edge takes no room of its own. Returns what takes the element off again. */
  add(element: Element, edge?: Edge): () => void {
    this.elements.set(element, edge);
    this.sizes.observe(element);
    this.onChange(); // the observer only tells after the next picture
    return () => {
      this.elements.delete(element);
      this.sizes.unobserve(element);
      this.onChange();
    };
  }

  /** Where they are in the window. */
  get boxes(): DOMRect[] {
    return [...this.elements.keys()].map((element) => element.getBoundingClientRect()).filter(({ width }) => width > 0);
  }

  /** What they leave free of a part of the window, counted from its corner. */
  freeOf({ x, y, width, height }: Rect): Rect {
    let [left, top, bottom] = [x, y, y + height];
    for (const [element, edge] of this.elements) {
      const box = element.getBoundingClientRect();
      const isBeside = box.left >= x + width || box.right <= x || box.top >= y + height || box.bottom <= y;
      if (!edge || !box.width || isBeside) continue;
      if (edge === 'top') top = Math.max(top, box.bottom);
      // On a narrow window what is on the left elsewhere comes up from below.
      else if (edge === 'bottom' || box.width > innerWidth / 2) bottom = Math.min(bottom, box.top);
      else left = Math.max(left, box.right);
    }
    return { x: left - x, y: top - y, width: x + width - left, height: Math.max(bottom - top, 1) };
  }
}
