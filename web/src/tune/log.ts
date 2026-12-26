import { make } from '../dom';
import { slots, units, type Step, type Tool } from './program';

export type Result = 'Good' | 'Needs work' | 'Skipped' | 'To do';
export interface Attempt {
  step: string;
  date: string;
  // Preserve the exact reading in the book's unit when changing the displayed scale.
  fields: Record<string, { values: string[]; unit: string; original?: (number | null)[] }>;
  outcomes: string[];
  notes: string;
  result: Result;
}

interface Book {
  version: 1;
  owned: string[];
  drafts: Record<string, Attempt>;
  history: Attempt[];
}

const key = 'taunus.tuning.1';
const warning = document.querySelector<HTMLElement>('#storage')!;
const temporary = 'Storage unavailable. Save a file under Readings before leaving.';

export function blank(step: Step): Attempt {
  const fields = Object.fromEntries(step.readings.map(r => [r.id, {
    values: Array<string>(slots(r)).fill(''), unit: Object.keys(units(r))[0],
  }]));
  return { step: step.id, date: '', fields, notes: '', outcomes: [], result: 'To do' };
}

export class Log {
  data: Book = { version: 1, owned: ['basic', 'vacuum-gauge', 'multimeter'], drafts: {}, history: [] };
  private writable = true;

  constructor(readonly steps: Step[], readonly tools: Tool[]) {
    try {
      const raw = localStorage.getItem(key);
      if (raw) this.data = this.parse(raw);
      this.save();
    } catch {
      this.writable = false;
      warning.textContent = 'Could not open stored readings. ' + temporary;
    }
  }

  private parse(raw: string): Book {
    const data: Book = JSON.parse(raw);
    const valid = (a: Attempt) => {
      const step = this.steps.find(s => s.id === a.step);
      return step && typeof a.date === 'string' && Number.isFinite(Date.parse(a.date))
        && ['To do', 'Good', 'Needs work', 'Skipped'].includes(a.result) && typeof a.notes === 'string'
        && Array.isArray(a.outcomes) && a.outcomes.every(id => step.outcomes.some(o => o.id === id))
        && step.readings.every(r => {
          const field = a.fields[r.id];
          return typeof field.unit === 'string' && Object.hasOwn(units(r), field.unit) && Array.isArray(field.values)
            && (field.original === undefined || (Array.isArray(field.original) && field.original.length === slots(r)
              && field.original.every(n => n === null || Number.isFinite(n))))
            && field.values.length === slots(r) && field.values.every(v =>
              typeof v === 'string' && (!v || !r.options || r.options.some(o => o.id === v)));
        });
    };
    if (data.version !== 1 || !Array.isArray(data.owned) || !data.owned.every(id => this.tools.some(t => t.id === id))
      || !Array.isArray(data.history) || !data.history.every(valid) || typeof data.drafts !== 'object'
      || Array.isArray(data.drafts) || !Object.entries(data.drafts).every(([id, a]) => id === a.step && valid(a))) {
      throw new Error('Unknown readings file');
    }
    return data;
  }

  save() {
    if (!this.writable) return;
    try {
      localStorage.setItem(key, JSON.stringify(this.data));
      warning.textContent = '';
    } catch {
      warning.textContent = temporary;
    }
  }

  download() {
    const file = new Blob([JSON.stringify(this.data, null, 2)], { type: 'application/json' });
    const anchor = make('a');
    anchor.download = 'taunus-' + new Date().toISOString().slice(0, 10) + '.json';
    anchor.href = URL.createObjectURL(file);
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(anchor.href), 1000);
  }

  // Keep local attempts, even if the other device has a draft for the same step.
  restore(raw: string) {
    const incoming = this.parse(raw);
    const all = [...this.data.history, ...incoming.history];
    for (const [id, draft] of Object.entries(incoming.drafts)) {
      const existing = this.data.drafts[id];
      if (existing && JSON.stringify(existing) !== JSON.stringify(draft)) all.push(existing);
      this.data.drafts[id] = draft;
    }
    this.data.history = [...new Map(all.map(a => [JSON.stringify(a), a])).values()]
      .sort((a, b) => Date.parse(b.date) - Date.parse(a.date));
    this.data.owned = incoming.owned;
    this.writable = true;
    this.save();
  }

  record(a: Attempt, result?: Result) {
    a.date = new Date().toISOString();
    if (result) {
      a.result = result;
      this.data.history.unshift(a);
      delete this.data.drafts[a.step];
    } else {
      this.data.drafts[a.step] = a;
    }
    this.save();
  }

  missing(step: Step) {
    return step.tools.filter(id => !this.data.owned.includes(id));
  }

  stopped(step: Step) {
    const draft = this.data.drafts[step.id];
    const stops = step.outcomes.filter(o => o.stop);
    if (!stops.length) return;
    const last = this.data.history.find(a => a.step === step.id &&
      (a.result === 'Good' || stops.some(o => a.outcomes.includes(o.id))));
    return stops.find(o => draft?.outcomes.includes(o.id) || last?.outcomes.includes(o.id));
  }

  state(step: Step) {
    if (this.stopped(step)) return 'Needs work';
    const last = this.data.history.find(a => a.step === step.id);
    if (last && last.result !== 'To do') return last.result;
    return this.missing(step).length ? "Can’t yet" : 'To do';
  }

  pending(step: Step) {
    const required = new Set(step.requires);
    for (let i = this.steps.indexOf(step) - 1; i >= 0; i--) {
      const earlier = this.steps[i];
      if (required.has(earlier.id)) earlier.requires.forEach(id => required.add(id));
    }
    return this.steps.filter(s => required.has(s.id) && this.state(s) !== 'Good');
  }

  next() {
    const stop = this.steps.find(s => this.stopped(s));
    if (stop) return stop;
    const ready = this.steps.filter(s => !this.missing(s).length && !this.pending(s).length
      && ['To do', 'Needs work'].includes(this.state(s)));
    return ready.find(s => !s.optional) ?? ready[0];
  }
}

export function entry(step: Step, a: Attempt, draft = false) {
  const date = new Date(a.date).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short' });
  const item = make('div', 'entry', make('strong', '', date + ' · ' + (draft ? 'Draft' : a.result)));
  for (const r of step.readings) {
    const { values, unit } = a.fields[r.id];
    if (!values.some(Boolean)) continue;
    const text = values.map(v => r.options?.find(o => o.id === v)?.label ?? (v || '—')).join(' / ');
    item.append(make('p', '', r.name + ' · ' + text + ' ' + unit));
  }
  for (const o of step.outcomes) if (a.outcomes.includes(o.id)) item.append(make('p', '', o.when));
  if (a.notes) item.append(make('p', 'notes', a.notes));
  return item;
}
