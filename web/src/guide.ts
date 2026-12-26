// The diagnosis guide: problems, the checks that find their cause, and what is known about the
// parts. The files are described in docs/guide/FORMAT.md and put together by tools/guide.py.

export interface GuidePart {
  id: string;
  name: string;
  /** What Argentine shops call it. */
  es: string;
  does: string;
  where: string;
  /** What its 3D models are called, if not by its own id. */
  model?: string[];
  /** A place on the scan of the engine bay, for parts that are not marked on it themselves. */
  spot?: [number, number, number];
  /** The same place on the model of the whole car. */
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

/** Something that caught the eye in the owner's photos. */
export interface Finding {
  id: string;
  title: string;
  seen: string;
  matters: string;
  check: string;
  sure: 'certain' | 'likely' | 'unsure';
  level: 'urgent' | 'soon' | 'note';
  /** Missing for the engine bay. */
  area?: 'outside' | 'underneath' | 'inside';
  picture: string;
  spot?: [number, number, number];
  place?: [number, number, number];
}

export class Guide {
  private readonly byId: Map<string, GuidePart>;

  private constructor(
    /** What to know about the state of the guide. */
    readonly note: string,
    readonly parts: GuidePart[],
    readonly problems: Problem[],
    readonly findings: Finding[],
    /** Where the pictures are. */
    readonly folder: string,
  ) {
    this.byId = new Map(parts.map((part) => [part.id, part]));
  }

  static async load(folder: string): Promise<Guide> {
    const response = await fetch(`${folder}guide.json`);
    if (!response.ok) throw new Error(`${folder}guide.json: ${response.status}`);
    const { note, parts, problems, findings } = await response.json();
    return new Guide(note, parts, problems, findings, folder);
  }

  part(id: string): GuidePart {
    return this.byId.get(id)!;
  }

  problemsWith(part: { id: string }): Problem[] {
    return this.problems.filter(({ checks }) => checks.some((check) => check.part === part.id));
  }

  /** The problems that have all of these words in their name, in either language, or in a nickname. */
  search(words: string): Problem[] {
    const wanted = plain(words).split(/\s+/);
    return this.problems.filter(({ area, name, es, also = [] }) => {
      const text = plain([area, name, es, ...also].join(' '));
      return wanted.every((word) => text.includes(word));
    });
  }
}

/** Without capitals and accents. */
export function plain(text: string): string {
  return text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '');
}

export type Verdict = 'good' | 'bad';

export interface Result {
  verdict: Verdict;
  /** The day, as 2026-12-24. */
  on: string;
}

/** What came out of the checks so far. Kept in this browser only. */
export class Results {
  private static readonly KEY = 'taunus-results';
  private all: Record<string, Record<string, Result>> = {};

  constructor() {
    try {
      this.all = JSON.parse(localStorage.getItem(Results.KEY) ?? '{}');
    } catch {
      // Without storage the results last until the page is closed.
    }
  }

  of(problem: Problem, check: Check): Result | undefined {
    return this.all[problem.id]?.[check.id];
  }

  count(problem: Problem): number {
    return problem.checks.filter((check) => this.of(problem, check)).length;
  }

  set(problem: Problem, check: Check, verdict: Verdict) {
    const now = new Date();
    const on = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map((n) => String(n).padStart(2, '0')).join('-');
    (this.all[problem.id] ??= {})[check.id] = { verdict, on };
    this.save();
  }

  clear(problem: Problem) {
    delete this.all[problem.id];
    this.save();
  }

  private save() {
    try {
      localStorage.setItem(Results.KEY, JSON.stringify(this.all));
    } catch {
      // See above.
    }
  }
}
