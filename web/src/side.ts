// The panels beside the 3D view. One at a time can be open: the diagnosis, the list of parts, or
// what else a page has. A card on the other side describes the chosen part.

import type { Rect } from './flying';
import { make, makeButton } from './dom';
import { plain } from './guide';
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
  /** A group of the list was opened, or the open one was closed. */
  onGroup: (index: number | null) => void = () => {};

  private readonly buttons = [...document.querySelectorAll<HTMLButtonElement>('[data-show]')];
  private readonly parts = find('#parts');
  private names: HTMLButtonElement[] = [];
  /** The same in English and Spanish, for looking them up. */
  private readonly words: string[] = [];
  private groups: { title: HTMLButtonElement; body: HTMLElement }[] = [];

  constructor() {
    for (const button of this.buttons) {
      button.addEventListener('click', () => {
        this.show(button.getAttribute('aria-pressed') === 'true' ? null : (button.dataset.show as Panel));
      });
    }
    this.parts.addEventListener('pointerleave', () => this.onPartHover(null));

    // The title of a card folds the text below it away, which uncovers the model.
    for (const title of document.querySelectorAll<HTMLButtonElement>('.fold')) {
      title.addEventListener('click', () => {
        const open = title.getAttribute('aria-expanded') !== 'true';
        title.setAttribute('aria-expanded', String(open));
        find(`#${title.getAttribute('aria-controls')}`).hidden = !open;
      });
    }
  }

  /** Opens a panel and closes the others. */
  show(panel: Panel | null) {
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
      const panel = element.getBoundingClientRect();
      if (!panel.width) continue; // closed
      if (panel.width > area.width / 2) return { ...area, height: panel.top };
      return { ...area, x: panel.right, width: area.width - panel.right };
    }
    return area;
  }

  /** Fills the list of parts. Groups with a title are closed at first, and their parts can be looked up. */
  listParts(groups: { title: string; names: string[]; spanish?: string[] }[]) {
    if (groups.length > 1) {
      const field = make('input');
      field.type = 'search';
      field.placeholder = 'Find a part or a hose';
      field.setAttribute('aria-label', field.placeholder);
      field.addEventListener('input', () => this.find(field.value));
      this.parts.append(field);
    }
    for (const [number, { title, names, spanish = [] }] of groups.entries()) {
      this.words.push(...names.map((name, i) => plain(`${name} ${spanish[i] ?? ''}`)));
      const first = this.names.length;
      const buttons = names.map((name, i) => {
        const button = makeButton('', () => this.onPart(first + i), name);
        button.addEventListener('pointerenter', (event) => {
          if (event.pointerType === 'mouse') this.onPartHover(first + i);
        });
        return button;
      });
      this.names.push(...buttons);
      if (!title) {
        this.parts.append(...buttons);
        continue;
      }
      const body = make('div', 'group', ...buttons);
      const heading = makeButton('title', () => {
        const chosen = body.hidden ? number : null;
        this.openGroup(chosen);
        this.onGroup(chosen);
      }, title);
      this.groups.push({ title: heading, body });
      this.parts.append(heading, body);
    }
    this.openGroup(null);
  }

  /** Lists the parts that have all these words in their names. Without any, the groups are back. */
  private find(text: string) {
    const words = plain(text).split(' ').filter(Boolean);
    this.names.forEach((button, index) => (button.hidden = !words.every((word) => this.words[index].includes(word))));
    for (const { title, body } of this.groups) {
      title.hidden = words.length > 0;
      body.hidden = words.length ? [...body.children].every((button) => (button as HTMLElement).hidden) : title.getAttribute('aria-expanded') !== 'true';
    }
  }

  /** Opens a group and closes the others. */
  openGroup(index: number | null) {
    for (const [number, { title, body }] of this.groups.entries()) {
      body.hidden = number !== index;
      title.setAttribute('aria-expanded', String(!body.hidden));
    }
  }

  /** Marks a part in the list; -1 marks none. */
  markPart(index: number) {
    mark(this.names, index);
  }
}
