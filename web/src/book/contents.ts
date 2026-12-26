// The way in: a search field, and below it the groups of the catalogue or what was found.

import { make, makeButton } from '../dom';
import type { Place } from '../reader/address';
import type { Shop } from '../shop';
import { type Book, fitOf, type Part, type Section } from './book';
import { Search } from './search';

const MOST = 60; // results to show; nobody reads further

export class Contents {
  readonly element = make('div', 'contents');

  onChoose: (place: Place) => void = () => {};

  private readonly search: Search;
  private readonly field = make('input');
  private readonly list = make('div', 'list');
  private readonly rows = new Map<Section, HTMLButtonElement>();
  private readonly chapters: { title: HTMLButtonElement; body: HTMLElement; sections: Section[] }[] = [];
  private readonly groups: HTMLElement[];
  private open: Section | undefined;
  /** The best result, and the one that is on the screen. */
  private first: HTMLElement | undefined;
  private chosen: HTMLElement | undefined;

  constructor(
    private readonly book: Book,
    shop: Shop,
  ) {
    this.search = new Search(book, shop);
    this.field.type = 'search';
    this.field.placeholder = 'Thermostat, termostato, 8575…';
    this.field.enterKeyHint = 'search';
    this.field.autocomplete = 'off';
    this.field.spellcheck = false;
    this.field.setAttribute('aria-label', 'Search the parts by name or number');
    this.field.addEventListener('input', () => this.fill());
    this.field.addEventListener('keydown', (event) => {
      if (event.key !== 'Enter') return;
      this.field.blur(); // puts the keyboard of a phone away
      this.first?.click();
    });
    this.groups = book.chapters.flatMap(({ name, sections }) => this.chapter(name, sections));
    this.element.append(this.field, this.list);
    this.fill();
  }

  /** Marks the section that is on the screen, and opens its chapter. */
  mark(section: Section | undefined) {
    this.open = section;
    this.chosen?.removeAttribute('aria-current');
    for (const [other, row] of this.rows) row.toggleAttribute('aria-current', other === section);
    const chapter = section && this.chapters.find(({ sections }) => sections.includes(section));
    if (chapter) this.turnTo(chapter.title);
    const row = section && this.rows.get(section);
    if (row?.isConnected) row.scrollIntoView({ block: 'nearest' });
  }

  /** A title with its sections folded away below it. A chapter with one section is just that. */
  private chapter(name: string, sections: Section[]): HTMLElement[] {
    const rows = sections.map((section) => {
      const row = this.sectionRow(section);
      this.rows.set(section, row);
      return row;
    });
    if (rows.length === 1) {
      rows[0].classList.add('lone');
      return rows;
    }
    const body = make('div', '', ...rows);
    const title = makeButton('title', () => this.turnTo(body.hidden ? title : null), name);
    this.chapters.push({ title, body, sections });
    body.hidden = true;
    title.setAttribute('aria-expanded', 'false');
    return [title, body];
  }

  /** Opens one chapter and closes the others. */
  private turnTo(chosen: HTMLButtonElement | null) {
    for (const { title, body } of this.chapters) {
      body.hidden = title !== chosen;
      title.setAttribute('aria-expanded', String(!body.hidden));
    }
    chosen?.scrollIntoView({ block: 'nearest' });
  }

  private fill() {
    const query = this.field.value;
    this.first = undefined;
    if (!query.trim()) {
      this.list.replaceChildren(...this.groups);
      return;
    }
    const { sections, parts } = this.search.find(query, this.open);
    if (!sections.length && !parts.length) {
      this.list.replaceChildren(make('p', 'quiet', 'Nothing found. Try one word of the name, in English or Spanish, or a piece of the part number.'));
      return;
    }
    const groups = sections.slice(0, 5).map((section) => this.sectionRow(section));
    const found = parts.slice(0, MOST).map((part) => this.partRow(part));
    this.first = found[0] ?? groups[0];
    this.list.replaceChildren(...groups, ...found);
    if (parts.length > MOST) this.list.append(make('p', 'quiet', `And ${parts.length - MOST} more. Another word narrows it down.`));
    this.list.scrollTop = 0;
  }

  private sectionRow(section: Section): HTMLButtonElement {
    const forThisCar = !section.parts.length || section.parts.some((part) => fitOf(part) !== 'no');
    const row = makeButton(
      forThisCar ? 'group' : 'group other',
      () => this.onChoose({ page: firstPage(section) }),
      make('small', '', section.code === 'TAUNUS' ? '' : section.code),
      make('span', '', section.name),
    );
    if (!forThisCar) row.title = 'Not for this car';
    return row;
  }

  private partRow(part: Part): HTMLElement {
    const fits = fitOf(part);
    const number = part.lines.find((line) => line.fits === fits && line.number)?.number ?? '';
    const row = makeButton(
      `found ${fits}`,
      () => {
        this.onChoose(placeOf(this.book, part));
        this.chosen?.removeAttribute('aria-current');
        this.chosen = row;
        row.setAttribute('aria-current', 'true');
      },
      make('b', '', part.name),
      make('span', `number ${fits}`, fits === 'no' ? 'not for this car' : number),
      make('small', '', `${part.spanish} · ${part.section.name}${part.figure && `, ${part.figure.replace('-', '–')}`}`),
    );
    return row;
  }
}

export function firstPage({ drawings, lists }: Section): number {
  return drawings[0] ?? lists[0];
}

export function placeOf(book: Book, part: Part): Place {
  return { page: book.drawingOf(part) ?? firstPage(part.section), figure: part.figure || undefined };
}
