// The figures that are looked up again and again, from Ford's books. docs/specs.json has them, and docs/specs.md says
// how. They hold for the Argentine Taunus as a whole, so they are the same for every car.

import { FILES } from '../lang';
import { loadTexts } from './json';
import { readable } from './readable';

export interface AnswerLine {
  fits?: { engines?: string[]; models?: string[]; since?: number; until?: number; gearbox?: string };
  what: string;
  value: string;
  /** Which cars or engines it is for, unless it holds for all. */
  for?: string;
  detail?: string;
  /** Such as "manual 248". */
  source: string;
}

export interface Answer {
  id: string;
  group: string;
  name: string;
  /** In the other language. */
  other: string;
  /** Other words that people search for. */
  also?: string[];
  /** Whether it is among those that are needed most. */
  often?: boolean;
  lines: AnswerLine[];
  /** What has to be known with it. */
  say?: string;
  /** What the books don't agree on, or what can't be read for certain. */
  doubt?: string;
  /** What it is about: a part of the guide, or a node of the 3D models. */
  part?: string;
  /** In which order to tighten bolts, as they lie seen from above. */
  order?: { rows: number[][]; front: 'left' | 'right'; caption: string };
}

export interface Answers {
  about: string;
  groups: { id: string; name: string; other: string }[];
  specs: Answer[];
}

const NONE = readable(Promise.resolve<Answers>({ about: '', groups: [], specs: [] }));

let loading: Promise<Answers> | null = null;

export function loadAnswers(there: boolean): Promise<Answers> {
  if (!there) return NONE;
  loading ??= readable(loadTexts<Answers>(`${FILES}specs.json`));
  loading.catch(() => (loading = null));
  return loading;
}

/** Everything that is known about a part, by its name in the guide or in the 3D models. */
export function answersAbout({ specs }: Answers, { id, node }: { id: string; node?: string }): Answer[] {
  return specs.filter(({ part }) => part && (part === id || part === node));
}
