// The tuning log: owned tools, drafts and recorded checks. Kept in this browser only,
// in the exact storage key and format of the earlier page.

import { figure, t } from '../../lang';
import { create } from 'zustand';
import type { Outcome, Step, Tool } from '../../data/tuning';
import { type Attempt, type Result, slotsOf, unitsOf } from './readings';

export interface Book {
  version: 1;
  owned: string[];
  drafts: Record<string, Attempt>;
  history: Attempt[];
}

export type StepState = Result | 'Can’t yet';

interface TuningLog {
  book: Book;
  writable: boolean;
  warning: string;
  record: (attempt: Attempt, result?: Result) => void;
  setOwned: (owned: string[]) => void;
  restore: (raw: string, steps: Step[], tools: Tool[]) => void;
}

export function stateLabel(state: StepState): string {
  return {
    Good: t('Good'),
    'Needs work': t('Needs work'),
    Skipped: t('Skipped'),
    'To do': t('To do'),
    'Can’t yet': t('Can’t yet'),
  }[state];
}

const STORAGE_KEY = 'taunus.tuning.1';
const TEMPORARY_WARNING = t('Storage unavailable. Save a file under Readings before leaving.');
const VALID_RESULTS: readonly string[] = ['To do', 'Good', 'Needs work', 'Skipped'];

/** Hand tools are taken for granted. The owner has some more. */
function defaultBook(isOwner = false): Book {
  return { version: 1, owned: isOwner ? ['basic', 'vacuum-gauge', 'multimeter'] : ['basic'], drafts: {}, history: [] };
}

export const useTuningLog = create<TuningLog>()((set, get) => ({
  book: defaultBook(),
  writable: true,
  warning: '',
  record: (attempt, result) => {
    const { book } = get();
    const dated: Attempt = {
      step: attempt.step,
      date: new Date().toISOString(),
      fields: attempt.fields,
      notes: attempt.notes,
      outcomes: attempt.outcomes,
      result: result ?? attempt.result,
    };
    let next: Book;
    if (result) {
      const { [attempt.step]: _, ...remainingDrafts } = book.drafts;
      next = { ...book, drafts: remainingDrafts, history: [dated, ...book.history] };
    } else {
      next = { ...book, drafts: { ...book.drafts, [attempt.step]: dated } };
    }
    set({ book: next });
    persist();
  },
  setOwned: (owned) => {
    set({ book: { ...get().book, owned } });
    persist();
  },
  restore: (raw, steps, tools) => {
    const incoming = parseBook(raw, steps, tools);
    const merged = mergeBooks(get().book, incoming);
    set({ book: merged, writable: true });
    persist();
  },
}));

let loadedSteps: Step[] | null = null;

/** Reads and validates stored readings once for a car's tuning steps before the page renders. */
export function openTuningLog(steps: Step[], tools: Tool[], isOwner: boolean): void {
  if (loadedSteps === steps) return;
  loadedSteps = steps;
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    const book = raw ? parseBook(raw, steps, tools) : defaultBook(isOwner);
    useTuningLog.setState({ book, writable: true, warning: '' });
    persist();
  } catch {
    useTuningLog.setState({
      book: defaultBook(isOwner),
      writable: false,
      warning: t('Could not open stored readings. {warning}', { warning: TEMPORARY_WARNING }),
    });
  }
}

function persist(): void {
  const { writable, book } = useTuningLog.getState();
  if (!writable) return;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(book));
    if (useTuningLog.getState().warning) useTuningLog.setState({ warning: '' });
  } catch {
    useTuningLog.setState({ warning: TEMPORARY_WARNING });
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isValidAttempt(value: unknown, steps: Step[]): value is Attempt {
  if (!isRecord(value)) return false;
  const step = steps.find((candidate) => candidate.id === value.step);
  if (!step) return false;
  if (typeof value.date !== 'string' || !Number.isFinite(Date.parse(value.date))) return false;
  if (typeof value.result !== 'string' || !VALID_RESULTS.includes(value.result)) return false;
  if (typeof value.notes !== 'string') return false;
  if (!Array.isArray(value.outcomes) || !value.outcomes.every((id) => step.outcomes.some((outcome) => outcome.id === id))) {
    return false;
  }
  const fields = value.fields;
  if (!isRecord(fields)) return false;
  return step.readings.every((reading) => {
    const field = fields[reading.id];
    if (!isRecord(field)) return false;
    if (typeof field.unit !== 'string' || !Object.hasOwn(unitsOf(step, reading), field.unit)) return false;
    if (!Array.isArray(field.values)) return false;
    if (
      field.original !== undefined &&
      (!Array.isArray(field.original) ||
        field.original.length !== slotsOf(reading) ||
        !field.original.every((number) => number === null || Number.isFinite(number)))
    ) {
      return false;
    }
    return (
      field.values.length === slotsOf(reading) &&
      field.values.every(
        (entry) =>
          typeof entry === 'string' &&
          (!entry || !reading.options || reading.options.some((option) => option.id === entry)),
      )
    );
  });
}

function isBook(value: unknown, steps: Step[], tools: Tool[]): value is Book {
  if (!isRecord(value)) return false;
  return (
    value.version === 1 &&
    Array.isArray(value.owned) &&
    value.owned.every((id) => typeof id === 'string' && tools.some((tool) => tool.id === id)) &&
    Array.isArray(value.history) &&
    value.history.every((attempt) => isValidAttempt(attempt, steps)) &&
    isRecord(value.drafts) &&
    Object.entries(value.drafts).every(([id, attempt]) => isValidAttempt(attempt, steps) && id === attempt.step)
  );
}

export function parseBook(raw: string, steps: Step[], tools: Tool[]): Book {
  const parsed: unknown = JSON.parse(raw);
  if (!isBook(parsed, steps, tools)) throw new Error('Unknown readings file');
  return parsed;
}

/** Keeps local attempts even if the other device has a draft for the same step. */
export function mergeBooks(current: Book, incoming: Book): Book {
  const all = [...current.history, ...incoming.history];
  const drafts: Record<string, Attempt> = { ...current.drafts };
  for (const [id, draft] of Object.entries(incoming.drafts)) {
    const existing = drafts[id];
    if (existing && JSON.stringify(existing) !== JSON.stringify(draft)) all.push(existing);
    drafts[id] = draft;
  }
  const history = [...new Map(all.map((attempt) => [JSON.stringify(attempt), attempt])).values()].sort(
    (first, second) => Date.parse(second.date) - Date.parse(first.date),
  );
  return { version: 1, owned: incoming.owned, drafts, history };
}

export function downloadBook(book: Book): void {
  const file = new Blob([JSON.stringify(book, null, 2)], { type: 'application/json' });
  const anchor = document.createElement('a');
  anchor.download = `taunus-${new Date().toISOString().slice(0, 10)}.json`;
  anchor.href = URL.createObjectURL(file);
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
}

export function missingTools(book: Book, step: Step): string[] {
  return step.tools.filter((id) => !book.owned.includes(id));
}

export function stopOutcome(book: Book, step: Step): Outcome | undefined {
  const draft = book.drafts[step.id];
  const stops = step.outcomes.filter((outcome) => outcome.stop);
  if (!stops.length) return undefined;
  const last = book.history.find(
    (attempt) =>
      attempt.step === step.id &&
      (attempt.result === 'Good' || stops.some((outcome) => attempt.outcomes.includes(outcome.id))),
  );
  return stops.find((outcome) => draft?.outcomes.includes(outcome.id) || last?.outcomes.includes(outcome.id));
}

export function stepState(book: Book, step: Step): StepState {
  if (stopOutcome(book, step)) return 'Needs work';
  const last = book.history.find((attempt) => attempt.step === step.id);
  if (last && last.result !== 'To do') return last.result;
  return missingTools(book, step).length ? 'Can’t yet' : 'To do';
}

export function pendingRequirements(book: Book, steps: Step[], step: Step): Step[] {
  const required = new Set(step.requires);
  for (let index = steps.indexOf(step) - 1; index >= 0; index--) {
    const earlier = steps[index];
    if (required.has(earlier.id)) {
      for (const id of earlier.requires) required.add(id);
    }
  }
  return steps.filter((candidate) => required.has(candidate.id) && stepState(book, candidate) !== 'Good');
}

export function readySteps(book: Book, steps: Step[]): Step[] {
  if (steps.some((step) => stopOutcome(book, step))) return [];
  return steps.filter(
    (step) =>
      !missingTools(book, step).length &&
      !pendingRequirements(book, steps, step).length &&
      ['To do', 'Needs work'].includes(stepState(book, step)),
  );
}

export function nextStep(book: Book, steps: Step[]): Step | undefined {
  const stopped = steps.find((step) => stopOutcome(book, step));
  if (stopped) return stopped;
  const ready = readySteps(book, steps);
  return ready.find((step) => !step.optional) ?? ready[0];
}

export function countReadySteps(book: Book, steps: Step[]): string {
  const ready = steps.filter((step) => !missingTools(book, step).length).length;
  return steps.length === 1
    ? t('Tools for {ready} of 1 step', { ready: figure(ready) })
    : t('Tools for {ready} of {all} steps', { ready: figure(ready), all: figure(steps.length) });
}

export function suggestNextTool(book: Book, steps: Step[], tools: Tool[]): { tool: Tool; steps: Step[] } | undefined {
  const ranked = tools
    .filter((tool) => !book.owned.includes(tool.id))
    .map((tool) => {
      const unlocked = steps.filter((step) => {
        const missing = missingTools(book, step);
        return missing.length === 1 && missing[0] === tool.id && !['Good', 'Skipped'].includes(stepState(book, step));
      });
      return { tool, steps: unlocked };
    })
    .sort((first, second) => second.steps.length - first.steps.length);
  return ranked[0]?.steps.length ? ranked[0] : undefined;
}
