// A manual as tools/manual.py prepared it: pages, and what could be taken from them. There are two, the
// workshop manual and Ford's own for the owner.

import { figure, FILES, t } from '../../lang';
import { fileOf, perCar } from '../../cars/car';
import { loadTexts } from '../../data/json';
import type { Area, Picture } from './drawing';

/** Something that is different on this car. */
export interface Note {
  text: string;
  /** Where the parts catalogue shows it, such as "247/1", or empty. */
  catalogue: string;
}

/** What a mechanic looks up: a size, a torque, a setting. */
export interface Value {
  page: Page;
  name: string;
  /** As the book prints it, sometimes in two units: "6.9–8.3 kgm" and "50–60 lb-ft". */
  printed: string[];
  /** In the unit of today's tools, unless the book has that. */
  converted: string;
  /** "2.3 only", "2.0 and 2.3", "Solex carburettor". */
  applies: string;
  /** It is for something that this car does not have. */
  elsewhere: boolean;
  note?: Note;
  /** What could not be read with certainty, or is wrong in the book. */
  doubt: string;
  /** Other words that people look for. */
  also: string;
  /** Where the page prints it. If that is more than one place, it could not be told apart. */
  places: Area[];
}

export interface Procedure {
  page: Page;
  name: string;
  /** Converted values stand in curly brackets. */
  steps: string[];
  /** The page that it comes from, and the one where it goes on. */
  before?: number;
  after?: number;
}

export interface Fault {
  page: Page;
  notice: string;
  cause: string;
  remedy: string;
  spanish: string;
}

/** A drawing or photo in the book: "Fig. 98". */
export interface Illustration {
  page: Page;
  number: string;
  shows: string;
  area: Area;
}

export interface Section {
  chapter: string;
  name: string;
  page: number;
}

export interface Chapter {
  name: string;
  page: number;
  sections: Section[];
}

export interface Page {
  number: number;
  /** The number on the paper if that is another one, as on the first pages. */
  printed: string;
  /** The sections that it belongs to. */
  sections: Section[];
  headings: [english: string, spanish: string][];
  summary: string;
  values: Value[];
  procedures: Procedure[];
  faults: Fault[];
  illustrations: Illustration[];
  parts: string[];
  notes: Note[];
  doubts: string[];
  /** The Spanish text, as it was recognised. */
  text: string;
}

interface ValueEntry {
  name: string;
  printed: string[];
  converted?: string;
  for?: string;
  elsewhere?: boolean;
  note?: number;
  doubt?: string;
  also?: string;
  places?: Area[];
}

interface PageEntry {
  size: [width: number, height: number];
  area: Area;
  printed?: string;
  headings?: Page['headings'];
  summary?: string;
  values?: ValueEntry[];
  tasks?: { name: string; steps: string[]; before?: number; after?: number }[];
  faults?: [notice: string, cause: string, remedy: string, spanish: string][];
  pictures?: [number: string, shows: string, area: Area][];
  parts?: string[];
  notes?: number[];
  doubts?: string[];
  text?: string;
}

/** How to introduce the book. */
export interface Book {
  title: string;
  subtitle: string;
  about: string;
  /** What to search for, for example. */
  search: string;
  /** A value as the book prints it, and converted. */
  example: [printed: string, converted: string];
  /** What it does not know about this car, with the place in the parts catalogue that shows it. */
  missing: [text: string, catalogue?: string][];
}

interface ManualFile {
  book: Book;
  chapters: [name: string, page: number, sections: [page: number, name: string][]][];
  /** What is needed most: a page, and the place in its values. */
  often: [page: number, value: number][];
  notes: [text: string, catalogue: string][];
  pages: Record<string, PageEntry>;
}

/** "Page 114", or "Page 13 (printed 12)". */
export function nameOf({ number, printed }: Page): string {
  if (!number) return t('Cover');
  return printed ? t('Page {page} (printed {printed})', { page: figure(number), printed }) : t('Page {page}', { page: figure(number) });
}

export class Manual {
  readonly chapters: Chapter[];
  readonly pages: Page[];
  readonly often: Value[];
  readonly notes: Note[];
  readonly book: Book;

  private readonly byNumber: Map<number, Page>;

  constructor(
    private readonly file: ManualFile,
    readonly name: 'workshop' | 'owner',
  ) {
    this.book = file.book;
    this.notes = file.notes.map(([text, catalogue]) => ({ text, catalogue }));
    this.chapters = file.chapters.map(([chapter, page, sections]) => ({
      name: chapter,
      page,
      sections: sections.map(([start, name]) => ({ chapter, name, page: start })),
    }));
    this.pages = Object.entries(file.pages).map(([number, entry]) => this.readPage(Number(number), entry));
    this.byNumber = new Map(this.pages.map((page) => [page.number, page]));
    this.often = file.often.map(([page, value]) => this.byNumber.get(page)!.values[value]);
  }

  get cover(): Page {
    return this.pages[0];
  }

  /** The page after this one, or with -1 the one before. A few are missing in the scans. */
  beside(page: Page, step: 1 | -1): Page | undefined {
    return this.pages[this.pages.indexOf(page) + step];
  }

  page(number: number): Page | undefined {
    return this.byNumber.get(number);
  }

  picture({ number }: Page): Picture {
    const { size, area } = this.file.pages[number];
    return { url: `${FILES}books/${this.name}/${number}.webp`, width: size[0], height: size[1], area, text: number !== this.cover.number };
  }

  /** The drawing with this number. The book uses a few numbers twice: then it is the one nearest to a page. */
  illustration(number: string, near: number): Illustration | undefined {
    const distance = ({ page }: Illustration) => Math.abs(page.number - near);
    return this.pages
      .flatMap(({ illustrations }) => illustrations.filter((illustration) => illustration.number === number))
      .sort((a, b) => distance(a) - distance(b))[0];
  }

  /** A procedure and what it goes on with on later pages. */
  partsOf(procedure: Procedure): Procedure[] {
    const next = procedure.after && this.page(procedure.after)?.procedures.find(({ before }) => before === procedure.page.number);
    return next ? [procedure, ...this.partsOf(next)] : [procedure];
  }

  private readPage(number: number, entry: PageEntry): Page {
    const sections = this.chapters.flatMap((chapter) => chapter.sections);
    const beginning = sections.filter(({ page }) => page === number);
    const goesOn = !beginning.length || entry.tasks?.[0]?.before;
    const page: Page = {
      number,
      printed: entry.printed ?? '',
      sections: [...(goesOn ? sections.filter((section) => section.page < number).slice(-1) : []), ...beginning],
      headings: entry.headings ?? [],
      summary: entry.summary ?? '',
      values: [],
      procedures: [],
      faults: [],
      illustrations: [],
      parts: entry.parts ?? [],
      notes: (entry.notes ?? []).map((note) => this.notes[note]),
      doubts: entry.doubts ?? [],
      text: entry.text ?? '',
    };
    page.values = (entry.values ?? []).map((value) => ({
      page,
      name: value.name,
      printed: value.printed,
      converted: value.converted ?? '',
      applies: value.for ?? '',
      elsewhere: value.elsewhere ?? false,
      note: value.note === undefined ? undefined : this.notes[value.note],
      doubt: value.doubt ?? '',
      also: value.also ?? '',
      places: value.places ?? [],
    }));
    page.procedures = (entry.tasks ?? []).map((task) => ({ page, ...task }));
    page.faults = (entry.faults ?? []).map(([notice, cause, remedy, spanish]) => ({ page, notice, cause, remedy, spanish }));
    page.illustrations = (entry.pictures ?? []).map(([label, shows, area]) => ({ page, number: label, shows, area }));
    return page;
  }
}

function loadManual(name: Manual['name']) {
  return perCar(async (car) => new Manual(await loadTexts(fileOf(car, `private/books/${name}.json`)), name), { isShared: true });
}

export const manuals = { workshop: loadManual('workshop'), owner: loadManual('owner') };
