// Titles that unfold what belongs to them. What was unfolded stays so when the list is made anew.

import { make, makeButton } from './dom';

export class Folds {
  private readonly unfolded: Set<string>;

  /** `open` are the titles that are unfolded at first. */
  constructor(...open: string[]) {
    this.unfolded = new Set(open);
  }

  /** `open` unfolds this one now, whatever was chosen before. */
  group(title: string, rows: HTMLElement[], open = false): HTMLElement {
    const body = make('div', '', ...rows);
    const heading = makeButton('area', () => {
      if (!this.unfolded.delete(title)) this.unfolded.add(title);
      show(this.unfolded.has(title));
    }, make('span', '', title), make('small', '', String(rows.length)));
    const show = (unfolded: boolean) => {
      body.hidden = !unfolded;
      heading.setAttribute('aria-expanded', String(unfolded));
    };
    show(open || this.unfolded.has(title));
    return make('section', '', heading, body);
  }
}
