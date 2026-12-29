// The parts catalogue as tools/book.py prepared it: sections of drawings with the parts on them.

import { FILES, LANG, type Named } from '../../lang';
import { fileOf, perCar } from '../../cars/car';
import { loadTexts } from '../../data/json';
import type { Callout, Picture } from './drawing';

/** Whether a part number is for this car. */
export type Fit = 'yes' | 'depends' | 'no';

const FITS: Fit[] = ['yes', 'depends', 'no'];

/** One part number, with the cars it is for. */
export interface Line {
  number: string;
  /** The page of the printed list. */
  page: number;
  fits: Fit;
  quantity: string;
  years: string;
  detail: string;
  /** Why it does not fit, or what it depends on. */
  reason: string;
  supply: '' | 'not supplied' | 'firm order';
  /** What could not be read with certainty on the scan. */
  doubt: string;
}

export interface Part {
  section: Section;
  /** Its number on the drawing. "27-29" stands for three of them, and things like oils have none. */
  figure: string;
  /** The numbers to look for on the drawing. */
  numbers: string[];
  name: string;
  /** In the other language. */
  other: string;
  /** What fits this car comes first. */
  lines: Line[];
}

/** One or more drawings and the lists that belong to them. */
export interface Section {
  code: string;
  name: string;
  /** In the other language. */
  other: string;
  drawings: number[];
  lists: number[];
  parts: Part[];
}

export interface Car {
  name: string;
  year: number;
  month: number;
}

type LineEntry = [number: string, page: number, fits: number, quantity: string, years: number, ...texts: number[]];

interface PartEntry {
  figure: string;
  numbers?: string[];
  name: string;
  spanish: string;
  lines: LineEntry[];
}

interface BookFile {
  car: Car;
  chapters: Record<string, string>;
  sections: (Pick<Section, 'code' | 'drawings' | 'lists'> & { name: string; spanish: string; parts: PartEntry[] })[];
  callouts: Record<string, [label: string, x: number, y: number, leadsTo?: number][]>;
  sizes: Record<string, [width: number, height: number]>;
  areas: Record<string, Picture['area']>;
  /** Texts that many lines share. The lines have their places in this list. */
  texts: string[];
}

export class Book {
  readonly car: Car;
  readonly sections: Section[];
  /** Section codes begin with their chapter: "A 4.10" is in A, "4.10" in 4. */
  readonly chapters: { name: string; sections: Section[] }[];

  private readonly byPage = new Map<number, Section>();

  constructor(private readonly file: BookFile) {
    this.car = file.car;
    this.sections = file.sections.map((entry) => {
      const section: Section = { ...entry, ...namesOf(entry), parts: [] };
      section.parts = entry.parts.map((part) => this.readPart(part, section));
      return section;
    });
    for (const section of this.sections) {
      for (const page of [...section.drawings, ...section.lists]) this.byPage.set(page, section);
    }
    this.chapters = [];
    for (const section of this.sections) {
      const name = file.chapters[section.code[0]] ?? (section.code ? this.chapters.at(-1)!.name : section.name);
      if (this.chapters.at(-1)?.name !== name) this.chapters.push({ name, sections: [] });
      this.chapters.at(-1)!.sections.push(section);
    }
  }

  sectionOf(page: number): Section | undefined {
    return this.byPage.get(page);
  }

  calloutsOn(page: number): Callout[] {
    return (this.file.callouts[page] ?? []).map(([label, x, y, leadsTo]) => ({ label, x, y, leadsTo }));
  }

  /** The parts that a number on the drawing stands for. */
  partsAt(section: Section, figure: string): Part[] {
    const wanted = figure.toLowerCase().replace(/[()\s]/g, '');
    const labelled = section.parts.filter((part) => part.figure.toLowerCase() === wanted);
    return labelled.length ? labelled : section.parts.filter(({ numbers }) => numbers.some((number) => number.toLowerCase() === wanted));
  }

  /** The drawing to look at for a part: the one that is open already, if the part is on it. */
  drawingOf(part: Part, open?: number): number | undefined {
    const { drawings } = part.section;
    const shows = (page: number) => (this.file.callouts[page] ?? []).some(([label]) => part.numbers.includes(label));
    return open && drawings.includes(open) && shows(open) ? open : drawings.find(shows);
  }

  hasPage(page: number): boolean {
    return page in this.file.sizes;
  }

  picture(page: number): Picture {
    const [width, height] = this.file.sizes[page];
    return { url: `${FILES}books/parts/${page}.webp`, width, height, area: this.file.areas[page] ?? [0, 0, 1, 1] };
  }

  private readPart(entry: PartEntry, section: Section): Part {
    const { texts } = this.file;
    const lines = entry.lines.map(([number, page, fits, quantity, years, detail = 0, reason = 0, supply = 0, doubt = 0]): Line => ({
      number,
      page,
      fits: FITS[fits],
      quantity,
      years: texts[years ?? 0],
      detail: texts[detail],
      reason: texts[reason],
      supply: texts[supply] as Line['supply'],
      doubt: texts[doubt],
    }));
    return {
      section,
      figure: entry.figure,
      numbers: entry.numbers ?? (entry.figure ? [entry.figure] : []),
      ...namesOf(entry),
      lines,
    };
  }
}

/** The book has the Spanish names itself. */
function namesOf({ name, spanish }: { name: string; spanish: string }): Named {
  return LANG === 'es' && spanish ? { name: spanish, other: name } : { name, other: spanish };
}

/** Where a part is in the catalogue, in the way that the rest of the website says it. */
export function placesOf({ section, figure }: Part): { page: number; fig: string }[] {
  return section.drawings.map((page) => ({ page, fig: figure }));
}

/** Whether any of its numbers is for this car, and how surely. */
export function fitOf({ lines }: Part): Fit {
  return lines[0]?.fits ?? 'no';
}

export function firstPage({ drawings, lists }: Section): number {
  return drawings[0] ?? lists[0];
}

export const loadCatalogue = perCar(async (car) => new Book(await loadTexts(fileOf(car, 'private/books/parts.json'))), { isShared: true });
