// What came out of the checks of a diagnosis so far. Kept in this browser only.

import { create } from 'zustand';
import type { Check, Problem } from './guide';

export type Verdict = 'good' | 'bad';

export interface Result {
  verdict: Verdict;
  /** The day, as 2026-12-24. */
  on: string;
}

/** By the ids of a problem and of its check. */
type Everything = Record<string, Record<string, Result>>;

interface Results {
  all: Everything;
  set: (problem: Problem, check: Check, verdict: Verdict) => void;
  clear: (problem: Problem) => void;
}

const KEY = 'taunus-results';

export const useResults = create<Results>()((_, get) => ({
  all: read(),
  set: (problem, check, verdict) => {
    const { all } = get();
    keep({ ...all, [problem.id]: { ...all[problem.id], [check.id]: { verdict, on: today() } } });
  },
  clear: ({ id }) => {
    const { [id]: _, ...rest } = get().all;
    keep(rest);
  },
}));

export function resultOf(all: Everything, problem: Problem, check: Check): Result | undefined {
  return all[problem.id]?.[check.id];
}

function read(): Everything {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '{}');
  } catch {
    return {}; // Without storage the results last until the page is closed.
  }
}

function keep(all: Everything) {
  useResults.setState({ all });
  try {
    localStorage.setItem(KEY, JSON.stringify(all));
  } catch {
    // See above.
  }
}

function today(): string {
  const now = new Date();
  return [now.getFullYear(), now.getMonth() + 1, now.getDate()].map((n) => String(n).padStart(2, '0')).join('-');
}
