// The way in: a search field, and below it the chapters of the manual or what was found.

import { make, makeButton } from '../dom';
import { type Chapter, type Fault, type Illustration, type Manual, nameOf, type Page, type Procedure, type Section, type Value } from './manual';
import { type Found, isEmpty, type Passage, Search } from './search';
import { amounts, remarks, valuesHeading } from './value-view';

const VALUES = 6; // how many to show at first
const OTHERS = 4;

/** What was chosen: a page, and perhaps a value, a procedure or a picture on it. */
export interface Choice {
  page: Page;
  item?: Value | Procedure | Fault;
  figure?: string;
}

export class Contents {
  readonly element = make('div', 'contents');

  onChoose: (choice: Choice) => void = () => {};

  private readonly search: Search;
  private readonly field = make('input');
  private readonly list = make('div', 'list');
  private readonly rows = new Map<Section, HTMLButtonElement>();
  private readonly folds: { title: HTMLButtonElement; body: HTMLElement; chapter?: Chapter }[] = [];
  private readonly chapters: HTMLElement[];
  /** The row of a value or a result that is on the screen. */
  private chosen: HTMLElement | undefined;

  constructor(private readonly manual: Manual) {
    this.search = new Search(manual);
    this.field.type = 'search';
    this.field.placeholder = manual.book.search;
    this.field.enterKeyHint = 'search';
    this.field.autocomplete = 'off';
    this.field.spellcheck = false;
    this.field.setAttribute('aria-label', 'Search the manual in English or Spanish');
    this.field.addEventListener('input', () => this.fill());
    this.field.addEventListener('keydown', (event) => {
      if (event.key !== 'Enter') return;
      this.field.blur(); // puts the keyboard of a phone away
      this.list.querySelector<HTMLElement>(':scope > :is(.value, .found)')?.click(); // the first result
    });
    const often = make('div', '', ...this.valueRows(manual.often));
    this.chapters = [
      ...this.fold('Often needed', often),
      ...manual.chapters.flatMap((chapter) => this.fold(chapter.name, make('div', '', ...chapter.sections.map((section) => this.sectionRow(section))), chapter)),
    ];
    this.element.append(this.field, this.list);
    this.fill();
  }

  /** Marks what is on the screen, and opens its chapter. */
  mark(page: Page | undefined) {
    this.chosen?.removeAttribute('aria-current');
    for (const [section, row] of this.rows) row.toggleAttribute('aria-current', page?.sections.includes(section));
    const section = page?.sections.at(-1);
    const fold = section && this.folds.find(({ chapter }) => chapter?.sections.includes(section));
    if (fold) this.unfold(fold.title);
    const row = section && this.rows.get(section);
    if (row?.isConnected) row.scrollIntoView({ block: 'nearest' });
  }

  private fold(name: string, body: HTMLElement, chapter?: Chapter): HTMLElement[] {
    const title = makeButton('title', () => this.unfold(body.hidden ? title : null), make('span', '', name), make('small', '', chapter ? String(chapter.page) : ''));
    this.folds.push({ title, body, chapter });
    body.hidden = true;
    title.setAttribute('aria-expanded', 'false');
    return [title, body];
  }

  /** Opens one chapter and closes the others. */
  private unfold(chosen: HTMLButtonElement | null) {
    for (const { title, body } of this.folds) {
      body.hidden = title !== chosen;
      title.setAttribute('aria-expanded', String(!body.hidden));
    }
    chosen?.scrollIntoView({ block: 'nearest' });
  }

  // Results

  private fill() {
    const query = this.field.value;
    if (!query.trim()) {
      this.list.replaceChildren(...this.chapters);
      return;
    }
    const found = this.search.find(query);
    const { values, elsewhere, procedures, faults, pages, illustrations, passages } = found;
    this.list.replaceChildren(
      ...inWords(found),
      ...group(valuesHeading(values), this.valueRows(values), VALUES),
      ...this.other(elsewhere),
      ...group('Procedures', procedures.map((procedure) => this.row(procedure.page, procedure.name, procedure)), OTHERS),
      ...group('What you may notice', faults.map((fault) => this.row(fault.page, fault.notice, fault, fault.cause)), OTHERS),
      ...group('Pages', pages.map((page) => this.row(page, page.sections.map(({ name }) => name).join(', '), undefined, page.summary)), OTHERS),
      ...group('Pictures', illustrations.map((illustration) => this.pictureRow(illustration)), OTHERS),
      ...group('In the Spanish text', passages.map((passage) => this.passageRow(passage)), OTHERS),
    );
    this.list.scrollTop = 0;
  }

  /** What is for the 2.0 engine or the other carburettor is kept apart, and folded away. */
  private other(values: Value[]): HTMLElement[] {
    if (!values.length) return [];
    const kinds = [...new Set(values.map(({ applies }) => applies.replace(' only', ' engine')))].join(' and the ');
    return [make('details', '', make('summary', '', `Not for this car: ${values.length} for the ${kinds}`), ...this.valueRows(values))];
  }

  private valueRows(values: Value[]): HTMLElement[] {
    return values.map((value, index) => {
      const { page, name, applies } = value;
      const facts = [applies && `For the ${applies}`, `page ${page.number}`].filter(Boolean).join(' · ');
      const said = [values[index - 1]?.note].filter((note) => note !== undefined);
      return this.choice({ page, item: value }, 'value', make('span', 'name', name), amounts(value), make('small', '', facts), ...remarks(value, said));
    });
  }

  private row(page: Page, name: string, item?: Procedure | Fault, more = ''): HTMLElement {
    const facts = make('small', '', `${nameOf(page)}${item && 'steps' in item && item.after ? ` to ${this.endOf(item)}` : ''}`);
    return this.choice({ page, item }, 'found', make('b', '', name), ...(more ? [make('small', 'about', more)] : []), facts);
  }

  private pictureRow({ page, number, shows }: Illustration): HTMLElement {
    return this.choice({ page, figure: number }, 'found', make('b', '', `Fig. ${number}`), make('small', 'about', shows), make('small', '', nameOf(page)));
  }

  private passageRow({ page, before, words, after }: Passage): HTMLElement {
    const text = make('span', '', before, make('mark', '', words), after);
    text.lang = 'es';
    return this.choice({ page }, 'found', text, make('small', '', nameOf(page)));
  }

  private endOf(procedure: Procedure): number {
    const next = procedure.after && this.manual.page(procedure.after)?.procedures.find(({ before }) => before === procedure.page.number);
    return next ? this.endOf(next) : procedure.page.number;
  }

  private sectionRow(section: Section): HTMLButtonElement {
    const row = makeButton('group', () => this.onChoose({ page: this.manual.page(section.page)! }), make('small', '', String(section.page)), make('span', '', section.name));
    this.rows.set(section, row);
    return row;
  }

  private choice(choice: Choice, className: string, ...content: (Node | string)[]): HTMLElement {
    const row = makeButton(
      className,
      () => {
        this.onChoose(choice);
        this.chosen = row;
        row.setAttribute('aria-current', 'true');
      },
      ...content,
    );
    return row;
  }
}

/** A few of the rows, and a button for the others. */
function group(heading: HTMLElement | string, rows: HTMLElement[], few: number): HTMLElement[] {
  if (!rows.length) return [];
  const content = [typeof heading === 'string' ? make('h3', '', heading) : heading, ...rows.slice(0, few)];
  if (rows.length > few) {
    const more = makeButton('more', () => more.replaceWith(...rows.slice(few)), `${rows.length - few} more`);
    content.push(more);
  }
  return content;
}

/** What to say before results that are not quite what was asked, or without any. */
function inWords(found: Found): HTMLElement[] {
  const none = isEmpty(found);
  if (!none && !found.partial) return [];
  const unknown = found.unknown.map((word) => `“${word}”`).join(' and ');
  const what = unknown ? `The book has nothing about ${unknown}.` : 'Nothing in the book has all of these words.';
  return [make('p', 'quiet', what, none ? ' Try another word, in English or Spanish.' : ' This comes closest:')];
}
