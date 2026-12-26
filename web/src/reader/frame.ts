// What the books have in common: the contents, a page of the scan, and beside it what is known about
// that page. On a narrow screen the contents and the page take turns.

import { make, makeButton } from '../dom';
import { Divider } from './divider';
import { Drawing } from './drawing';
import './reader.css';

const COVERED = 50; // how far the buttons over a page reach down, in pixels

export class Frame {
  /** The way back to the contents on a narrow screen. */
  onBack: () => void = () => {};

  readonly drawing = new Drawing();
  readonly divider: Divider;

  private readonly root: HTMLElement;
  private readonly layout = make('div', 'layout');
  private readonly heading = make('h2');
  private readonly subheading = make('p', 'quiet');
  private readonly buttons = make('div', 'pages');
  private readonly note = make('p', 'note');
  private readonly reset = makeButton('reset', () => this.drawing.reset(), 'Reset view');
  private readonly side = make('div', 'side');

  /** `kind` is the class that the styles of this book use, and `back` what its contents are called. */
  constructor(element: HTMLElement, kind: string, contents: HTMLElement, back: string) {
    this.root = make('div', `book ${kind}`, this.layout);
    const header = make('header', '', makeButton('back', () => this.onBack(), `‹ ${back}`), make('div', '', this.heading, this.subheading));
    const stage = make('div', 'stage', this.drawing.element, this.buttons, this.reset, this.note);
    this.divider = new Divider(this.layout, stage);
    this.layout.append(contents, header, stage, this.divider.element, this.side);
    element.append(this.root);
    this.reset.hidden = true;
    this.drawing.onStray = (strayed) => (this.reset.hidden = !strayed);
  }

  /** What a narrow screen has room for. */
  show(what: 'contents' | 'page') {
    this.layout.dataset.show = what;
  }

  title(heading: string, subheading: string) {
    this.heading.textContent = heading;
    this.subheading.textContent = subheading;
  }

  /** What stands beside the page. */
  putBeside(element: HTMLElement) {
    this.side.replaceChildren(element);
  }

  /** The buttons that lie over the page. */
  putOver(buttons: HTMLElement[]) {
    this.buttons.replaceChildren(...buttons);
    this.buttons.hidden = !buttons.length;
    this.drawing.covered = buttons.length ? COVERED : 0;
  }

  /** A remark over the page, until the next one. */
  say(text: string) {
    this.note.textContent = text;
  }

  get isVisible(): boolean {
    return this.root.offsetParent !== null;
  }

  destroy() {
    this.drawing.destroy();
    this.root.remove();
  }
}
