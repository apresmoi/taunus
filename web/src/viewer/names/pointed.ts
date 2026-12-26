// The name of what the mouse points at, beside the pointer. It tells one hose from the next before a click.

import { make } from './elements';
import styles from './names.module.css';

export class Pointed {
  private readonly label = make('p', styles.pointed);
  /** Where the mouse has moved to since the last picture. */
  private at: [x: number, y: number] | null = null;

  /** The name goes on `layer`. `nameAt` gives the English and the Spanish name of what is seen at a window position. */
  constructor(
    canvas: HTMLElement,
    layer: HTMLElement,
    signal: AbortSignal,
    private readonly nameAt: (x: number, y: number) => [name: string, spanish: string] | null,
  ) {
    this.label.hidden = true;
    this.label.setAttribute('aria-hidden', 'true');
    layer.append(this.label);
    for (const event of ['pointerleave', 'pointerdown', 'wheel']) canvas.addEventListener(event, () => this.clear(), { passive: true, signal });
  }

  moveTo(x: number, y: number) {
    this.at = [x, y];
  }

  clear() {
    this.at = null;
    this.label.hidden = true;
  }

  /** Call this once for every picture: looking takes too long to do it for every movement. */
  update() {
    if (!this.at) return;
    const [x, y] = this.at;
    this.at = null;
    const names = this.nameAt(x, y);
    this.label.hidden = !names;
    if (!names) return;
    const [name, spanish] = names;
    this.label.replaceChildren(name, make('span', '', ` ${spanish}`));
    const right = x > innerWidth / 2;
    this.label.style.translate = `calc(${x}px ${right ? '- 100% - 12px' : '+ 14px'}) ${y + 18}px`;
  }
}
