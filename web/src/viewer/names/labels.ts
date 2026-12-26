// Names on everything that can be seen, if the viewer wants them.

import { type PerspectiveCamera, Vector3 } from 'three';
import { makeButton } from './elements';
import styles from './names.module.css';

const MOST = { wide: 34, narrow: 14 }; // names at the same time
const SMALLEST = 0.00012; // share of the picture that a part must take
const LINE = 20; // pixels, height of a name
const GAP = 3;
const SVG = 'http://www.w3.org/2000/svg';

export interface Named<Part> {
  part: Part;
  name: string;
  /** How much of the picture the part takes. */
  share: number;
  spot: Vector3;
}

export class Labels<Part> {
  onChoose: (part: Part) => void = () => {};

  private labels: { element: HTMLElement; line: SVGLineElement; spot: Vector3; dx: number; dy: number; width: number }[] = [];
  private readonly lines = document.createElementNS(SVG, 'svg');

  constructor(private readonly layer: HTMLElement, private readonly camera: PerspectiveCamera) {}

  clear() {
    this.labels = [];
    this.lines.replaceChildren();
    this.layer.replaceChildren(this.lines);
  }

  /** Puts names beside their parts, the largest parts first, as far as there is room for them between `covers`. */
  show(names: Named<Part>[], covers: DOMRect[]) {
    this.clear();
    const { clientWidth, clientHeight } = this.layer;
    const most = clientWidth > 700 ? MOST.wide : MOST.narrow;
    const taken: Pick<DOMRect, 'left' | 'right' | 'top' | 'bottom'>[] = [...covers];
    // The same name only once, on the part that shows best
    const told = new Set<string>();
    for (const { part, name, share, spot } of [...names].sort((a, b) => b.share - a.share)) {
      if (this.labels.length === most || share < SMALLEST) break;
      if (told.has(name)) continue;
      const at = this.onScreen(spot);
      if (!at) continue;
      const element = makeButton(styles.label, () => this.onChoose(part), name);
      this.layer.append(element);
      const width = element.offsetWidth;
      // Right of the spot, left of it, or a line higher or lower
      const places = [0, -1, 1, -2, 2].flatMap((row) => [[10, row], [-width - 10, row]]).map(([dx, row]) => ({ dx, dy: row * (LINE + GAP) - LINE / 2 }));
      const free = places.find(({ dx, dy }) => {
        const box = { left: at.x + dx - GAP, right: at.x + dx + width + GAP, top: at.y + dy - GAP, bottom: at.y + dy + LINE + GAP };
        if (box.left < 0 || box.right > clientWidth || box.top < 0 || box.bottom > clientHeight) return false;
        if (taken.some((other) => box.left < other.right && box.right > other.left && box.top < other.bottom && box.bottom > other.top)) return false;
        taken.push(box);
        return true;
      });
      if (!free) {
        element.remove();
        continue;
      }
      told.add(name);
      const line = document.createElementNS(SVG, 'line');
      this.lines.append(line);
      this.labels.push({ element, line, spot, width, ...free });
    }
    this.follow();
  }

  /** Takes the names along when the picture has moved. */
  follow() {
    for (const { element, line, spot, dx, dy, width } of this.labels) {
      const at = this.onScreen(spot);
      element.hidden = !at;
      line.style.display = at ? '' : 'none';
      if (!at) continue;
      element.style.translate = `${(at.x + dx).toFixed(1)}px ${(at.y + dy).toFixed(1)}px`;
      const edge = at.x + (dx > 0 ? dx : dx + width);
      const ends = { x1: at.x, y1: at.y, x2: edge, y2: at.y + dy + LINE / 2 };
      for (const [name, value] of Object.entries(ends)) line.setAttribute(name, value.toFixed(1));
    }
  }

  private onScreen(spot: Vector3): { x: number; y: number } | null {
    const { clientWidth, clientHeight } = this.layer;
    const { x, y, z } = new Vector3().copy(spot).project(this.camera);
    if (Math.abs(x) > 1 || Math.abs(y) > 1 || Math.abs(z) > 1) return null;
    return { x: ((x + 1) / 2) * clientWidth, y: ((1 - y) / 2) * clientHeight };
  }
}
