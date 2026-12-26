// A field that finds parts by their English or Spanish names.

import { make, makeButton } from './dom';
import { plain } from './guide';

const MOST = 9; // results at the same time

interface Thing {
  name: string;
  es: string;
  /** Where it belongs, to tell it from others with nearly the same name. */
  where: string;
}

export class Finder {
  /** Something was chosen, by its number in the list. */
  onChoose: (index: number) => void = () => {};

  private readonly field = make('input');
  private readonly results = make('div', 'results');
  private things: (Thing & { words: string })[] = [];

  constructor(place: HTMLElement) {
    this.field.type = 'search';
    this.field.placeholder = 'Find a part or a hose';
    this.field.setAttribute('aria-label', this.field.placeholder);
    this.results.hidden = true;
    place.append(this.field, this.results);
    this.field.addEventListener('input', () => this.find());
    this.field.addEventListener('focus', () => this.find());
    this.field.addEventListener('keydown', (event) => {
      if (event.key === 'Enter') this.results.querySelector('button')?.click();
      if (event.key === 'Escape') this.close();
    });
    document.addEventListener('pointerdown', (event) => {
      if (!place.contains(event.target as Node)) this.close();
    });
  }

  list(things: Thing[]) {
    this.things = things.map((thing) => ({ ...thing, words: plain(`${thing.name} ${thing.es}`) }));
  }

  private find() {
    const words = plain(this.field.value).split(' ').filter(Boolean);
    const found = this.things.flatMap((thing, index) => (words.length && words.every((word) => thing.words.includes(word)) ? [{ thing, index }] : []));
    // First what begins with it, and the shorter names before the longer ones
    const begins = ({ thing: { name, es } }: (typeof found)[number]) => Number(plain(name).startsWith(words[0]) || plain(es).startsWith(words[0]));
    found.sort((one, other) => begins(other) - begins(one) || one.thing.name.length - other.thing.name.length);
    const rows: HTMLElement[] = found.slice(0, MOST).map(({ thing, index }) =>
      makeButton('row', () => {
        this.close();
        this.onChoose(index);
      }, make('span', '', thing.name, make('br'), make('small', 'quiet', thing.es)), make('small', 'quiet', thing.where)),
    );
    if (found.length > MOST) rows.push(make('p', 'quiet', `and ${found.length - MOST} more`));
    if (words.length && !found.length) rows.push(make('p', 'quiet', 'No part has these words in its name.'));
    this.results.replaceChildren(...rows);
    this.results.hidden = !words.length;
  }

  private close() {
    this.results.hidden = true;
    this.field.blur();
  }
}
