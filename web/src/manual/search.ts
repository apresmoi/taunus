// Finds what the manual says about something, asked in English or Spanish: first the values, then the
// procedures, the faults, the pages about it, and where the Spanish text has the words.

import { FILLERS, match, plain, ranked, sum, wordsOf } from '../reader/words';
import type { Fault, Illustration, Manual, Page, Procedure, Value } from './manual';
import { inEnglish, inSpanish } from './spanish';

export interface Found {
  values: Value[];
  /** For the 2.0 engine and other things that this car does not have. */
  elsewhere: Value[];
  procedures: Procedure[];
  faults: Fault[];
  pages: Page[];
  /** Only if one was asked for by its number. */
  illustrations: Illustration[];
  passages: Passage[];
  /** Nothing has all of the words, so all this only comes close. */
  partial: boolean;
  /** Words that are nowhere in the book. */
  unknown: string[];
}

/** Some of the Spanish text, with a word that was found. */
export interface Passage {
  page: Page;
  before: string;
  words: string;
  after: string;
}

interface Entry<Item> {
  item: Item;
  /** The words of its name. */
  own: string[];
  /** What it is also known as. */
  names: string[];
  /** The parts it is about, and all else that is around it. */
  parts: string[];
  around: string[];
}

const PAGE = /^(?:p(?:[aá]g(?:e|ina)?)?\.? *)?(\d{1,3})$/i; // "114", "page 114", "pág. 114"
const FIGURE = /^fig(?:ure|ura)?\.? *(\d{1,3})$/i;
const LENGTH = 110; // letters of a passage
const CLOSE = 5; // how many things of a kind to show if none has all of the words

export class Search {
  private readonly values: Entry<Value>[];
  private readonly procedures: Entry<Procedure>[];
  private readonly faults: Entry<Fault>[];
  private readonly pages: Entry<Page>[];
  /** The text of the pages without accents and capitals, letter for letter. */
  private texts: { page: Page; text: string; letters: string }[] | null = null;

  constructor(private readonly manual: Manual) {
    const { pages } = manual;
    const about = ({ sections, headings }: Page) => `${sections.map(({ name, chapter }) => `${name} ${chapter}`).join(' ')} ${headings.flat().join(' ')}`;
    const entry = <Item>(item: Item, own: string, around: string, names = '', parts = ''): Entry<Item> => ({
      item,
      own: wordsOf(own),
      around: wordsOf(around),
      names: names.split(',').map((name) => meaningful(wordsOf(name)).join(' ')),
      parts: wordsOf(parts),
    });
    this.values = pages.flatMap((page) =>
      page.values.map((value) => {
        const numbers = value.printed.filter((text) => /[A-Z]{2}|\bM\d/.test(text)); // of parts, threads and oils
        return entry(value, `${value.name} ${numbers.join(' ')}`, `${about(page)} ${value.also}`, value.also);
      }),
    );
    // A procedure that goes on over several pages is found at its beginning.
    this.procedures = pages.flatMap((page) =>
      page.procedures
        .filter(({ before }) => !before)
        .map((procedure) => {
          const parts = this.partsOf(procedure);
          return entry(procedure, parts.map(({ name }) => name).join(' '), `${about(page)} ${parts.flatMap(({ steps }) => steps).join(' ')}`);
        }),
    );
    this.faults = pages.flatMap((page) =>
      page.faults.map((fault) => entry(fault, `${fault.notice} ${fault.cause}`, `${about(page)} ${fault.remedy} ${fault.spanish}`)),
    );
    this.pages = pages.map((page) => {
      const starting = page.sections.filter((section) => section.page === page.number);
      return entry(page, `${page.headings.flat().join(' ')} ${starting.map(({ name }) => name).join(' ')}`, page.summary, '', page.parts.join(' '));
    });
  }

  find(query: string): Found {
    const found: Found = { values: [], elsewhere: [], procedures: [], faults: [], pages: [], illustrations: [], passages: [], partial: false, unknown: [] };
    const asked = PAGE.exec(query.trim())?.[1];
    const figure = FIGURE.exec(query.trim())?.[1];
    if (asked) found.pages = this.manual.pages.filter(({ number, printed }) => asked === String(number) || asked === printed);
    if (figure) found.illustrations = this.manual.pages.flatMap(({ illustrations }) => illustrations.filter(({ number }) => number === figure));
    if (found.pages.length || found.illustrations.length) return found;

    const typed = meaningful(wordsOf(query));
    if (!typed.length) return found;
    const readings = [typed, inEnglish(typed)].filter((words) => words !== null);
    found.passages = this.passages([typed, inSpanish(typed)].filter((words) => words !== null));
    // Everything that was asked has to be there. If nothing has all of it, one word may be missing.
    for (const missing of typed.length > 1 ? [0, 1] : [0]) {
      const search = <Item>(entries: Entry<Item>[]) => find(entries, readings, missing).slice(0, missing ? CLOSE : undefined);
      const values = search(this.values);
      found.values = values.filter(({ elsewhere }) => !elsewhere);
      found.elsewhere = values.filter(({ elsewhere }) => elsewhere);
      found.procedures = search(this.procedures);
      found.faults = search(this.faults);
      found.pages = search(this.pages);
      found.partial = missing > 0;
      if (values.length || found.procedures.length || found.faults.length || found.pages.length) break;
    }
    if (found.partial || isEmpty(found)) found.unknown = typed.filter((word) => !this.knows(word));
    return found;
  }

  private knows(word: string): boolean {
    const names = [word, ...(inEnglish([word]) ?? [])];
    const entries: Entry<unknown>[] = [...this.values, ...this.procedures, ...this.faults, ...this.pages];
    return entries.some(({ own, parts }) => names.some((name) => match(own, name) >= 0.8 || match(parts, name) >= 0.8)) || this.passages([[word]]).length > 0;
  }

  /** A procedure and what it goes on with on later pages. */
  private partsOf(procedure: Procedure): Procedure[] {
    const next = procedure.after && this.manual.page(procedure.after)?.procedures.find(({ before }) => before === procedure.page.number);
    return next ? [procedure, ...this.partsOf(next)] : [procedure];
  }

  /** Pages whose Spanish text has all the words of one of the readings. */
  private passages(readings: string[][]): Passage[] {
    this.texts ??= this.manual.pages.map((page) => {
      const text = page.text.normalize('NFC');
      return { page, text, letters: plain(text) };
    });
    const seen = new Set<Page>();
    return ranked(
      this.texts.flatMap(({ page, text, letters }) =>
        readings.map((words) => {
          const places = words.map((word) => [...letters.matchAll(new RegExp(`\\b${word}`, 'g'))].map(({ index }) => index));
          if (places.some(({ length }) => !length)) return { item: null, score: 0 };
          // The place where the first word has the others closest to it.
          const distance = (at: number) => sum(places.slice(1).map((others) => Math.min(400, ...others.map((other) => Math.abs(other - at)))));
          const best = places[0].reduce((one, other) => (distance(other) < distance(one) ? other : one));
          const often = Math.min(...places.map(({ length }) => length), 5);
          return { item: passage(page, text, best, words[0].length), score: often + 4 - distance(best) / 100 };
        }),
      ),
    ).filter((found) => {
      if (!found || seen.has(found.page)) return false;
      seen.add(found.page);
      return true;
    }) as Passage[];
  }
}

export function isEmpty({ values, elsewhere, procedures, faults, pages, illustrations, passages }: Found): boolean {
  return ![values, elsewhere, procedures, faults, pages, illustrations, passages].some(({ length }) => length);
}

function find<Item>(entries: Entry<Item>[], readings: string[][], missing: number): Item[] {
  const scored = entries.map(({ item, own, names, parts, around }) => {
    const scores = readings.map((words) => {
      if (names.includes(words.join(' '))) return 12;
      const each = words.map((word) => Math.max(10 * match(own, word), 7 * match(parts, word), 4 * match(around, word)));
      const known = each.filter((value) => value > 0).length;
      if (words.length - known > missing || Math.max(...each) <= 4) return 0;
      const extra = Math.max(meaningful(own).length - words.length, 0);
      const begins = match(own.slice(0, 1), words[0]) >= 0.9 ? 0.6 : 0;
      return sum(each) / words.length - Math.min(0.25 * extra, 3) + begins;
    });
    return { item, score: Math.max(...scores) };
  });
  const best = Math.max(0, ...scored.map(({ score }) => score));
  return ranked(scored.filter(({ score }) => score > best / 2));
}

/** Without words that say little, unless there are no others. */
function meaningful(words: string[]): string[] {
  const left = words.filter((word) => !FILLERS.has(word));
  return left.length ? left : words;
}

function passage(page: Page, text: string, at: number, length: number): Passage {
  const start = at < LENGTH / 3 ? 0 : text.indexOf(' ', at - LENGTH / 3) + 1;
  const stop = at + length + /^[\p{L}\d]*/u.exec(text.slice(at + length))![0].length; // the whole word
  const after = text.slice(stop, stop + LENGTH);
  return { page, before: (start ? '…' : '') + text.slice(Math.min(start, at), at), words: text.slice(at, stop), after: `${after.replace(/\s\S*$/, '')}…` };
}
