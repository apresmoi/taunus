// The diagnosis guide: problems, the checks that find their cause, and what is known about the
// parts. The files are described in cars/<id>/guide/FORMAT.md and put together by tools/guide.py.

import { fileOf, perCar } from '../cars/car';
import { plain, wordsOf } from '../ui/words';
import { loadJson } from './json';

export interface GuidePart {
  id: string;
  name: string;
  /** What Argentine shops call it. */
  es: string;
  does: string;
  where: string;
  /** What its 3D models are called, if not by its own id. */
  model?: string[];
  /** Its place on the model of the whole car, if it has no model of its own. */
  place?: [number, number, number];
  values?: { what: string; value: string; source: string }[];
  catalogue?: { page: number; fig: string }[];
  manual?: number[];
}

export interface Check {
  id: string;
  name: string;
  /** The id of the part it is about. */
  part: string;
  do: string[];
  good: string;
  bad: string;
  fix?: string;
  care?: string;
  source: string[];
}

export interface Problem {
  id: string;
  area: string;
  name: string;
  es: string;
  /** Other words that people search for. */
  also?: string[];
  /** Why the car must not be driven, if so. */
  stop?: string;
  first: string;
  checks: Check[];
}

export class Guide {
  private readonly byId: Map<string, GuidePart>;

  constructor({ note, parts, problems }: Pick<Guide, 'note' | 'parts' | 'problems'>) {
    this.note = note;
    this.parts = parts;
    this.problems = problems;
    this.byId = new Map(parts.map((part) => [part.id, part]));
  }

  /** What to know about the state of the guide. */
  readonly note: string;
  readonly parts: GuidePart[];
  readonly problems: Problem[];

  part(id: string): GuidePart {
    return this.byId.get(id)!;
  }

  problemsWith(part: { id: string }): Problem[] {
    return this.problems.filter(({ checks }) => checks.some((check) => check.part === part.id));
  }

  /** The problems that have all of these words in their name, in either language, or in a nickname. */
  search(words: string): Problem[] {
    const wanted = wordsOf(words);
    return this.problems.filter(({ area, name, es, also = [] }) => {
      const text = plain([area, name, es, ...also].join(' '));
      return wanted.every((word) => text.includes(word));
    });
  }
}

const NOTHING = { note: '', parts: [], problems: [] };

export const loadGuide = perCar(async (car) => new Guide(car.has.guide ? await loadJson(fileOf(car, 'guide/guide.json')) : NOTHING));
