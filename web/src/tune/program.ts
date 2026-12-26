// The workshop files are described in docs/tuning/FORMAT.md.
export interface Limit {
  label: string;
  source: string;
  min?: number;
  max?: number;
  target?: number;
}

export interface Reading {
  id: string;
  name: string;
  type: 'number' | 'choice';
  unit: string;
  scope: 'single' | 'barrel' | 'cylinder';
  limits: Limit[];
  options?: { id: string; label: string }[];
}

export interface Outcome {
  id: string;
  when: string;
  means: string;
  next: string;
  parts: string[];
  problems: string[];
  stop: boolean;
}

export interface Step {
  id: string;
  title: string;
  why: string;
  engineState: string;
  tools: string[];
  optional: boolean;
  requires: string[];
  instructions: string[];
  care: string;
  readings: Reading[];
  outcomes: Outcome[];
  sources: string[];
}

export interface Mixture {
  title: string;
  notes: { text: string; sources: string[] }[];
  table: { id: string; speed: string; load: string; circuit: string; limits: Limit[]; check: string }[];
  jetSizing: { title: string; instructions: string[]; source: string };
}

export interface Program {
  title: string;
  intro: string[];
  stages: { id: string; title: string; steps: Step[] }[];
  mixture: Mixture;
}

export interface Offer {
  shop: string;
  name: string;
  url: string;
  priceArs: number | null;
  transferArs: number | null;
  stock: string;
  note: string;
}

export interface Tool {
  id: string;
  name: string;
  es: string;
  spec: string;
  value: string;
  avoid: string;
  priority: string;
  offers: Offer[];
  unlocks: string[];
}

export interface Catalogue {
  checkedOn: string;
  tools: Tool[];
  notes: string[];
}

export function slots(r: Reading) {
  return { cylinder: 4, barrel: 2, single: 1 }[r.scope];
}

export function engine(step: Step) {
  const states: Record<string, string> = {
    'off-cold': 'off and cold',
    'off-cool': 'off and cool',
    'off-warm': 'off and warm',
    'off-and-cranking': 'off, then crank',
    'warm-cranking': 'warm, then crank',
    'off-cold-and-idle': 'off and cold, then idle',
    'off-cold-and-warm-idle': 'off and cold, then warm idle',
    'off-cold-and-road-warm': 'off and cold, then warm on the road',
    'warm-varied-rpm': 'warm, at several speeds',
    'road-warm': 'warm, on the road',
  };
  return states[step.engineState] ?? step.engineState.replaceAll('-', ' ').replace('2000', '2,000 rpm');
}

export function link(id: string, label: string) {
  const a = document.createElement('a');
  a.href = '#' + id;
  a.textContent = label;
  return a;
}

// Scale of one original unit on each dial. Compare readings in the book's unit.
const vacuum = { inHg: 1, cmHg: 2.54, mmHg: 25.4, kPa: 3.386389, bar: 0.03386389 };
const pressure = { psi: 1, 'kg/cm²': 0.07030696, bar: 0.06894757 };

export function units(r: Reading): Record<string, number> {
  if (r.unit === 'inHg') return vacuum;
  if (r.unit.startsWith('psi')) return pressure;
  return { [r.unit]: 1 };
}

export function decimal(text: string) {
  const n = text.trim().replace(',', '.');
  return /^[+-]?(?:\d+\.?\d*|\.\d+)$/.test(n) && Number.isFinite(Number(n)) ? Number(n) : NaN;
}

export function rounded(value: number) {
  return String(Number(value.toPrecision(7)));
}

export function compare(value: number, limit: Limit) {
  const min = limit.target ?? limit.min;
  const max = limit.target ?? limit.max;
  if (min === undefined && max === undefined) return '';
  if (min !== undefined && Number(rounded(value)) < min) return 'Low';
  if (max !== undefined && Number(rounded(value)) > max) return 'High';
  return 'In range';
}
