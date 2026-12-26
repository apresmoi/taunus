// Small names that stay attached to spots on the model.

import { type PerspectiveCamera, Vector3 } from 'three';
import type { Surface } from './camera';
import { make } from './dom';

const BURIED = 0.03; // how far behind the surface a spot must be to count as hidden

export type TagKind = 'part' | 'suspect' | 'mic';

interface Tag {
  element: HTMLElement;
  spot: Vector3;
}

export class Tags {
  private tags: Tag[] = [];

  constructor(
    private readonly layer: HTMLElement,
    private readonly camera: PerspectiveCamera,
    private readonly surface: Pick<Surface, 'pickAlong'>,
  ) {}

  /** Shows these names, instead of those from before. */
  show(names: { name: string; spot: Vector3; kind: TagKind }[]) {
    this.tags = names.map(({ name, spot, kind }) => ({ element: make('span', kind, name), spot }));
    this.layer.replaceChildren(...this.tags.map(({ element }) => element));
    this.update();
  }

  /** Call this whenever the picture has changed. */
  update() {
    for (const tag of this.tags) this.place(tag);
  }

  private place({ element, spot }: Tag) {
    const { clientWidth, clientHeight } = this.layer;
    const seen = spot.clone().project(this.camera);
    const inView = Math.abs(seen.x) < 1 && Math.abs(seen.y) < 1 && Math.abs(seen.z) < 1;
    element.hidden = !inView;
    if (!inView) return;
    const x = ((seen.x + 1) / 2) * clientWidth;
    const y = ((1 - seen.y) / 2) * clientHeight;
    element.style.translate = `${x.toFixed(1)}px ${y.toFixed(1)}px`;
    // Names near the right edge go on the left of their spot.
    element.classList.toggle('flipped', x > clientWidth - 140);

    const { position } = this.camera;
    const away = spot.clone().sub(position);
    const hit = this.surface.pickAlong(position.clone(), away.clone().normalize());
    element.classList.toggle('buried', !!hit && hit.distanceTo(position) < away.length() - BURIED);
  }
}
