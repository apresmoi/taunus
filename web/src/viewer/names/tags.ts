// Small names that stay attached to spots on the model.

import { type PerspectiveCamera, Vector3 } from 'three';
import type { Surface } from '../bay/bay-camera';
import { make, makeButton } from './elements';
import styles from './names.module.css';

const BURIED = 0.03; // how far behind the surface a spot must be to count as hidden

export type TagKind = 'part' | 'suspect' | 'mic' | 'off' | 'fine' | 'ford' | 'unit' | 'piece' | 'plan';

/** These stand over their spots without a dot. */
const TITLES: TagKind[] = ['unit', 'piece', 'plan'];

interface Tag {
  element: HTMLElement;
  kind: TagKind;
  spot: Vector3;
  /** Of its name in pixels, once that has been measured. */
  size?: { width: number; height: number };
}

type Box = [left: number, top: number, right: number, bottom: number];

export class Tags {
  private tags: Tag[] = [];

  constructor(
    private readonly layer: HTMLElement,
    private readonly camera: PerspectiveCamera,
    /** What can hide a spot. Without it all of them count as seen. */
    private readonly surface?: Pick<Surface, 'pickAlong'>,
  ) {}

  /** Shows these names, instead of those from before. An empty one is not shown. */
  show(names: { name: string; spot: Vector3; kind: TagKind; onChoose?: () => void }[]) {
    this.tags = names.map(({ name, spot, kind, onChoose }) => {
      const className = [TITLES.includes(kind) ? styles.title : styles.tag, styles[kind]].filter(Boolean).join(' ');
      return { element: onChoose ? makeButton(className, onChoose, name) : make('span', className, name), kind, spot };
    });
    this.layer.replaceChildren(...this.tags.map(({ element }) => element));
    this.update();
  }

  /** Puts them at other spots, in the same order. */
  move(spots: Vector3[]) {
    this.tags.forEach((tag, index) => (tag.spot = spots[index]));
    this.update();
  }

  /** Call this whenever the picture has changed. A name that would cover another shrinks to a dot. */
  update() {
    const taken: Box[] = [];
    // All at once and before anything moves, or the browser would lay out the page for each of them.
    const { clientWidth, clientHeight } = this.layer;
    for (const tag of this.tags) tag.size ??= { width: tag.element.offsetWidth, height: tag.element.offsetHeight };
    for (const tag of this.tags) {
      const box = this.place(tag, clientWidth, clientHeight);
      const covers = box !== null && taken.some(([left, top, right, bottom]) => box[0] < right && box[2] > left && box[1] < bottom && box[3] > top);
      tag.element.classList.toggle(styles.small, covers);
      if (box && !covers) taken.push(box);
    }
  }

  /** Returns the room that its name takes, or null if it is not in view. */
  private place({ element, kind, spot, size }: Tag, clientWidth: number, clientHeight: number): Box | null {
    const seen = spot.clone().project(this.camera);
    const inView = Math.abs(seen.x) < 1 && Math.abs(seen.y) < 1 && Math.abs(seen.z) < 1;
    const shown = inView && element.textContent !== '';
    element.style.visibility = shown ? '' : 'hidden';
    if (!shown) return null;
    const x = ((seen.x + 1) / 2) * clientWidth;
    const y = ((1 - seen.y) / 2) * clientHeight;
    element.style.translate = `${x.toFixed(1)}px ${y.toFixed(1)}px`;
    const { width, height } = size!;
    if (kind === 'unit' || kind === 'piece') return [x - width / 2, y - height, x + width / 2, y]; // a title over its spot
    if (kind === 'plan') return [x, y - height, x + width, y]; // a title that begins there
    // Names near the right edge go on the left of their spot.
    const flipped = x + width > clientWidth;
    element.classList.toggle(styles.flipped, flipped);
    const left = flipped ? x - width : x;

    if (this.surface) {
      const { position } = this.camera;
      const away = spot.clone().sub(position);
      const hit = this.surface.pickAlong(position.clone(), away.clone().normalize());
      element.classList.toggle(styles.buried, !!hit && hit.distanceTo(position) < away.length() - BURIED);
    }
    return [left, y - height / 2, left + width, y + height / 2];
  }
}
