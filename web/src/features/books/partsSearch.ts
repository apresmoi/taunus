// Finds parts by their English or Spanish name, by part number and by figure number.

import { type Ware, waresFor } from '../../data/shop';
import { type Book, fitOf, type Part, placesOf, type Section } from './book';
import { FILLERS, match, ranked, sum, wordsOf } from './words';

export interface Found {
  sections: Section[];
  /** The best ones first. */
  parts: Part[];
}

interface Entry {
  part: Part;
  own: string[];
  around: string[];
  /** Its part numbers, and the shop codes, without hyphens. */
  numbers: string[];
}

export class PartsSearch {
  private readonly entries: Entry[];

  constructor(
    private readonly book: Book,
    shop: Ware[],
  ) {
    this.entries = book.sections.flatMap((section) => {
      const around = wordsOf(`${section.name} ${section.spanish}`);
      return section.parts.map((part) => ({
        part,
        own: wordsOf(`${part.name} ${part.spanish}`),
        around: [...around, ...wordsOf([...new Set(part.lines.map(({ detail }) => detail))].join(' '))],
        numbers: [...part.lines.flatMap(({ number, detail }) => [number, ...(detail.match(/[\dA-Z]+-[\dA-Z-]+/g) ?? [])]), ...waresFor(shop, { catalogue: placesOf(part) }).map(({ code }) => code)].map(bare),
      }));
    });
  }

  /** `open` is the section on the screen: a bare figure number is looked up there first. */
  find(query: string, open?: Section): Found {
    const text = query.trim();
    if (!text) return { sections: [], parts: [] };
    return this.byPlace(text, open) ?? this.byNumber(text) ?? this.byName(text);
  }

  /** "12", "4.10", "4.10 12" or "257/12". */
  private byPlace(text: string, open?: Section): Found | null {
    const page = /^#?(\d+)\/(\S+)$/.exec(text);
    const onPage = page && this.book.sectionOf(Number(page[1]));
    if (onPage) return { sections: [onPage], parts: this.book.partsAt(onPage, page[2]) };

    const code = /^([a-z]?) ?(\d+\.\d+)(?:[ /]+(\S+))?$/i.exec(text);
    if (code) {
      const wanted = `${code[1]} ${code[2]}`.trim().toUpperCase();
      const sections = this.book.sections.filter((section) => section.code === wanted || (!code[1] && section.code.endsWith(` ${wanted}`)));
      if (sections.length && !code[3]) return { sections, parts: [] };
      if (sections.length) return { sections: [], parts: sections.flatMap((section) => this.book.partsAt(section, code[3])) };
    }

    if (!/^\d{1,3}[a-z]?$/i.test(text)) return null;
    const sections = open ? [open, ...this.book.sections.filter((section) => section !== open)] : this.book.sections;
    return { sections: [], parts: sections.flatMap((section) => this.book.partsAt(section, text)) };
  }

  /** Part numbers, or a piece of one, with or without hyphens. */
  private byNumber(text: string): Found | null {
    const wanted = bare(text);
    if (wanted.length < 3 || !/\d/.test(wanted)) return null;
    const scored = this.entries.map(({ part, numbers }) => {
      const best = Math.max(0, ...numbers.map((number) => (number === wanted ? 3 : number.startsWith(wanted) ? 2 : number.includes(wanted) ? 1 : 0)));
      return { item: part, score: best && best * 10 + bonus(part) };
    });
    const parts = ranked(scored);
    return parts.length ? { sections: [], parts } : null;
  }

  private byName(text: string): Found {
    const wanted = wordsOf(text).filter((word) => !FILLERS.has(word) || text.length < 5);
    if (!wanted.length) return { sections: [], parts: [] };
    const scored = this.entries.map((entry) => {
      const each = wanted.map((word) => Math.max(10 * match(entry.own, word), 4 * match(entry.around, word)));
      const extra = entry.own.filter((word) => !FILLERS.has(word)).length / 2 - wanted.length;
      return { item: entry.part, each, score: sum(each) - 0.6 * Math.max(0, extra) + bonus(entry.part) };
    });
    // Everything that was typed has to be there. If nothing has all of it, one word may be missing.
    for (const missing of wanted.length > 1 ? [0, 1] : [0]) {
      const parts = ranked(scored.filter(({ each }) => each.filter((value) => !value).length <= missing && Math.max(...each) > 4));
      const sections = this.book.sections.filter((section) => {
        const words = wordsOf(`${section.name} ${section.spanish}`);
        return wanted.filter((word) => match(words, word) >= 0.7).length >= wanted.length - missing;
      });
      if (parts.length || sections.length) return { sections, parts };
    }
    return { sections: [], parts: [] };
  }
}

/** The catalogue's print does not tell O from 0 everywhere. */
function bare(number: string): string {
  return number.toUpperCase().replace(/[^\dA-Z]/g, '').replace(/O/g, '0');
}

/** Among equals, what fits this car comes first. */
function bonus(part: Part): number {
  return { yes: 2, depends: 1.8, no: 0 }[fitOf(part)];
}
