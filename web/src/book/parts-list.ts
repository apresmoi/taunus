// The parts of a section. The chosen ones are open and show their numbers, what fits this car first.

import { makeCopyButton } from '../copy';
import { make, makeButton } from '../dom';
import { pageLink } from '../reader/page-link';
import type { Shop } from '../shop';
import { type Book, fitOf, type Line, type Part, placesOf, type Section } from './book';

interface Entry {
  part: Part;
  row: HTMLElement;
  title: HTMLButtonElement;
}

export class PartsList {
  readonly element = make('div', 'parts');

  /** A part in the list was clicked. Null when it was open and is closed now. */
  onChoose: (part: Part | null) => void = () => {};
  /** A link to a page of the catalogue was clicked. */
  onPage: (page: number) => void = () => {};

  private readonly list = make('ol');
  private entries: Entry[] = [];
  private open: Part[] = [];

  constructor(
    private readonly book: Book,
    private readonly shop: Shop,
  ) {}

  show(section: Section) {
    this.open = [];
    this.entries = section.parts.map((part) => {
      const title = makeButton('title', () => this.onChoose(this.open.includes(part) ? null : part), ...summary(part));
      title.setAttribute('aria-expanded', 'false');
      return { part, title, row: make('li', fitOf(part), title) };
    });
    this.list.replaceChildren(...this.entries.map(({ row }) => row));
    const pages = make('p', 'quiet printed', 'The printed list: ', ...separated(section.lists.map((page) => this.pageLink(page, `page ${page}`))));
    this.element.replaceChildren(this.list, ...(section.lists.length ? [pages] : []));
    this.element.scrollTop = 0;
  }

  /** Opens these parts and closes the others. `follow` scrolls the list to them. */
  choose(parts: Part[], follow: boolean) {
    const chosen = this.entries.filter(({ part }) => parts.includes(part));
    const held = chosen[0]?.row;
    const before = held?.getBoundingClientRect().top ?? 0;
    for (const { part, row, title } of this.entries) {
      const open = parts.includes(part);
      if (open === this.open.includes(part)) continue;
      title.setAttribute('aria-expanded', String(open));
      if (open) row.append(this.details(part));
      else row.lastChild!.remove();
    }
    this.open = parts;
    if (!held) return;
    if (follow) this.element.scrollTo({ top: held.offsetTop - this.list.offsetTop, behavior: 'smooth' });
    // Closing a part above the clicked one must not pull that away from under the pointer.
    else this.element.scrollTop += held.getBoundingClientRect().top - before;
  }

  private details(part: Part): HTMLElement {
    const fitting = part.lines.filter(({ fits }) => fits !== 'no');
    const others = part.lines.filter(({ fits }) => fits === 'no');
    const details = make('div', 'details', make('p', 'spanish', part.spanish));
    if (part.figure && this.book.drawingOf(part) === undefined && part.section.drawings.length) {
      details.append(make('p', 'quiet', 'Not shown on the drawing.'));
    }
    if (fitting.length) details.append(make('ul', 'lines', ...fitting.map((line) => this.line(line))));
    else details.append(make('p', 'quiet', others.length === 1 ? 'Not for this car.' : `None of its ${others.length} versions is for this car.`));
    if (fitting.length) details.append(...this.shop.offers({ catalogue: placesOf(part) }));
    if (others.length) {
      const folded = make('details', '', make('summary', '', others.length === 1 ? '1 other version' : `${others.length} other versions`));
      folded.open = !fitting.length;
      folded.append(make('ul', 'lines', ...others.map((line) => this.line(line))));
      details.append(folded);
    }
    return details;
  }

  private line(line: Line): HTMLElement {
    const row = make('li', line.fits);
    if (line.detail) row.append(make('p', 'detail', line.detail));
    if (line.number) row.append(make('span', 'number', line.number));
    if (line.number && !line.number.includes('?')) row.append(makeCopyButton(line.number));
    const supply = { '': '', 'not supplied': 'Ford did not sell it separately', 'firm order': 'only on firm order' }[line.supply];
    const facts = [line.years, inWords(line.quantity), supply].filter(Boolean).join(' · ');
    if (line.fits === 'yes') row.append(make('p', 'facts', make('b', '', 'Fits. '), facts));
    else row.append(make('p', 'facts', facts));
    if (line.reason) row.append(make('p', 'reason', line.fits === 'depends' ? make('b', '', 'Depends. ') : '', line.reason));
    if (line.doubt) row.append(make('p', 'doubt', make('b', '', 'Not certain. '), `${line.doubt}. `, this.pageLink(line.page, `See page ${line.page}`)));
    return row;
  }

  private pageLink(page: number, text: string): HTMLElement {
    return pageLink(`./book.html#${page}`, text, () => this.onPage(page));
  }
}

/** The title of a part: its number on the drawing, its name, and the part number that fits. */
function summary(part: Part): HTMLElement[] {
  const fits = fitOf(part);
  const numbers = [...new Set(part.lines.filter((line) => line.fits === fits && line.number).map(({ number }) => number))];
  const best = fits === 'no' ? 'not for this car' : numbers.length > 1 ? `${numbers[0]} +${numbers.length - 1}` : (numbers[0] ?? '');
  return [make('span', 'figure', part.figure.replace('-', '–')), make('span', 'name', part.name), make('span', `number ${fits}`, best)];
}

/** A bare number is how many a car needs. Others say it themselves: "as needed", "1 litre". */
function inWords(quantity: string): string {
  return /^\d+(?:–\d+)?$/.test(quantity) ? `${quantity} per car` : quantity;
}

function separated(items: HTMLElement[]): (Node | string)[] {
  return items.flatMap((item, index) => (index ? [', ', item] : [item]));
}
