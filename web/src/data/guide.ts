// The diagnosis guide: problems, the checks that find their cause, and what is known about the
// parts. The files are described in cars/<id>/guide/FORMAT.md and put together by tools/guide.py.

import { fileOf, perCar } from '../cars/car';
import { t } from '../lang';
import { plain, wordsOf } from '../ui/words';
import { loadTexts } from './json';

export interface GuidePart {
  id: string;
  name: string;
  /** In the other language. */
  other: string;
  does: string;
  where: string;
  /** What its 3D models are called, if not by its own id. */
  model?: string[];
  /** Its place on the model of the whole car, if it has no model of its own. */
  place?: [number, number, number];
  values?: { what: string; value: string; source: string }[];
  catalogue?: { page: number; fig: string }[];
  manual?: number[];
  removal?: Removal;
}

/** How a part comes off the car. */
export interface Removal {
  /** What to do before, that isn't taking a part off. */
  before: string[];
  /** The nodes of the 3D models that have to come off first, in that order. */
  off: string[];
  /** How the part itself comes off. */
  then: string;
  source: string[];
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
  /** Whether it helps to see what turns in each gear. */
  turns: boolean;
  name: string;
  other: string;
  /** Other words that people search for. */
  also?: string[];
  /** Why the car must not be driven, if so. */
  stop?: string;
  first: string;
  checks: Check[];
}

const AREAS: Record<string, string> = {
  Starting: t('Starting'),
  Running: t('Running'),
  Noises: t('Noises'),
  'Smoke and smell': t('Smoke and smell'),
  'Temperature and oil': t('Temperature and oil'),
  'Battery and charging': t('Battery and charging'),
  'Clutch and gearbox': t('Clutch and gearbox'),
  'Drive to the rear wheels': t('Drive to the rear wheels'),
  Brakes: t('Brakes'),
  Steering: t('Steering'),
  'Suspension and wheels': t('Suspension and wheels'),
  'Lights and instruments': t('Lights and instruments'),
  'Wipers and glass': t('Wipers and glass'),
  'Heating and air conditioning': t('Heating and air conditioning'),
  'Doors, locks and leaks': t('Doors, locks and leaks'),
};
const TURNING = ['Clutch and gearbox', 'Drive to the rear wheels'];

/** As it is in the file, where an area is one of those above. */
interface Written {
  note: string;
  parts: GuidePart[];
  problems: Omit<Problem, 'turns'>[];
}

export class Guide {
  private readonly byId: Map<string, GuidePart>;

  constructor({ note, parts, problems }: Written) {
    this.note = note;
    this.parts = parts;
    this.problems = problems.map((problem) => ({ ...problem, area: AREAS[problem.area] ?? problem.area, turns: TURNING.includes(problem.area) }));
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
    return this.problems.filter(({ area, name, other, also = [] }) => {
      const text = plain([area, name, other, ...also].join(' '));
      return wanted.every((word) => text.includes(word));
    });
  }
}

const NOTHING = { note: '', parts: [], problems: [] };

export const loadGuide = perCar(async (car) => new Guide(car.has.guide ? await loadTexts(fileOf(car, 'guide/guide.json')) : NOTHING), { isShared: true });
