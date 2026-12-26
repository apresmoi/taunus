// The panels beside the 3D view. One at a time can be open: the diagnosis, the list of parts, or
// what else a page has. A card on the other side describes the chosen part.

import type { Rect } from './flying';
import { makeButton } from './dom';
import { find, mark } from './ui';

/** `Panel` lists the panels of a page, as in the data-show attributes of its buttons. */
export class Side<Panel extends string> {
  /** What the open panel shows, unless it is the list of parts. */
  readonly panel = find('#panel');
  readonly card = find('#part');

  onShow: (panel: Panel | null) => void = () => {};
  /** A name in the list was clicked, or the pointer is over it (or has left the list). */
  onPart: (index: number) => void = () => {};
  onPartHover: (index: number | null) => void = () => {};

  private readonly buttons = [...document.querySelectorAll<HTMLButtonElement>('[data-show]')];
  /** The list of parts, on a page that has one. */
  private readonly parts = document.querySelector<HTMLElement>('#parts');
  private names: HTMLButtonElement[] = [];

  /** `home` is what a page shows when it shows nothing else. */
  constructor(home: Panel | null = null) {
    this.shown = home;
    for (const button of this.buttons) {
      button.addEventListener('click', () => {
        this.show(button.getAttribute('aria-pressed') === 'true' ? home : (button.dataset.show as Panel));
      });
    }
    this.parts?.addEventListener('pointerleave', () => this.onPartHover(null));

    // The title of a card folds the text below it away, which uncovers the model.
    for (const title of document.querySelectorAll<HTMLButtonElement>('.fold')) {
      title.addEventListener('click', () => {
        const open = title.getAttribute('aria-expanded') !== 'true';
        title.setAttribute('aria-expanded', String(open));
        find(`#${title.getAttribute('aria-controls')}`).hidden = !open;
      });
    }
  }

  /** The open panel. */
  shown: Panel | null;

  /** Opens a panel and closes the others. */
  show(panel: Panel | null) {
    this.shown = panel;
    for (const button of this.buttons) {
      const on = button.dataset.show === panel;
      button.setAttribute('aria-pressed', String(on));
      document.body.classList.toggle(`with-${button.dataset.show}`, on);
    }
    this.onShow(panel);
  }

  /** Takes a panel that has nothing to show off the menu. */
  offer(panel: Panel, offered: boolean) {
    this.buttons.find((button) => button.dataset.show === panel)!.hidden = !offered;
  }

  /** What a panel leaves free of an area, so that the model can move out of its way. */
  leftOf(area: Rect): Rect {
    for (const element of [this.panel, this.parts]) {
      const panel = element?.getBoundingClientRect();
      if (!panel?.width) continue; // closed
      if (panel.width > area.width / 2) return { ...area, height: panel.top };
      return { ...area, x: panel.right, width: area.width - panel.right };
    }
    return area;
  }

  /** Fills the list of parts. */
  listParts(names: string[]) {
    this.names = names.map((name, index) => {
      const button = makeButton('', () => this.onPart(index), name);
      button.addEventListener('pointerenter', (event) => {
        if (event.pointerType === 'mouse') this.onPartHover(index);
      });
      return button;
    });
    this.parts!.append(...this.names);
  }

  /** Marks a part in the list; -1 marks none. */
  markPart(index: number) {
    mark(this.names, index);
  }
}
