// Pure calculations for tuning readings, units, limits and cylinder spread.

import type { Limit, Reading, Step } from '../../data/tuning';

export type Result = 'Good' | 'Needs work' | 'Skipped' | 'To do';

export interface FieldValue {
  values: string[];
  unit: string;
  /** Preserves the exact reading in the book's unit when changing the displayed scale. */
  original?: (number | null)[];
}

export interface Attempt {
  step: string;
  date: string;
  fields: Record<string, FieldValue>;
  outcomes: string[];
  notes: string;
  result: Result;
}

const ENGINE_STATES: Record<string, string> = {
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

// Scale of one original unit on each dial. Compare readings in the book's unit.
const VACUUM_UNITS: Record<string, number> = {
  inHg: 1,
  cmHg: 2.54,
  mmHg: 25.4,
  kPa: 3.386389,
  bar: 0.03386389,
};

const PRESSURE_UNITS: Record<string, number> = {
  psi: 1,
  'kg/cm²': 0.07030696,
  bar: 0.06894757,
};

export function slotsOf(reading: Reading): number {
  return { cylinder: 4, barrel: 2, single: 1 }[reading.scope];
}

export function engineState(step: Step): string {
  return ENGINE_STATES[step.engineState] ?? step.engineState.replaceAll('-', ' ').replace('2000', '2,000 rpm');
}

export function unitsOf(reading: Reading): Record<string, number> {
  if (reading.unit === 'inHg') return VACUUM_UNITS;
  if (reading.unit.startsWith('psi')) return PRESSURE_UNITS;
  return { [reading.unit]: 1 };
}

export function parseDecimal(text: string): number {
  const normalized = text.trim().replace(',', '.');
  return /^[+-]?(?:\d+\.?\d*|\.\d+)$/.test(normalized) && Number.isFinite(Number(normalized)) ? Number(normalized) : NaN;
}

export function roundValue(value: number): string {
  return String(Number(value.toPrecision(7)));
}

export function compareToLimit(value: number, limit: Limit): string {
  const min = limit.target ?? limit.min;
  const max = limit.target ?? limit.max;
  if (min === undefined && max === undefined) return '';
  if (min !== undefined && Number(roundValue(value)) < min) return 'Low';
  if (max !== undefined && Number(roundValue(value)) > max) return 'High';
  return 'In range';
}

export function stepNumber(steps: Step[], step: Step): string {
  return String(steps.indexOf(step) + 1).padStart(2, '0');
}

export function blankAttempt(step: Step): Attempt {
  const fields: Record<string, FieldValue> = Object.fromEntries(
    step.readings.map((reading) => [
      reading.id,
      {
        values: Array<string>(slotsOf(reading)).fill(''),
        unit: Object.keys(unitsOf(reading))[0],
      },
    ]),
  );
  return { step: step.id, date: '', fields, notes: '', outcomes: [], result: 'To do' };
}

export function orderedReadings(step: Step): Reading[] {
  return step.readings.slice().sort((first, second) => Number(second.id === 'window') - Number(first.id === 'window'));
}

export function updateNumberField(field: FieldValue, index: number, value: string): FieldValue {
  const values = field.values.map((current, slot) => (slot === index ? value : current));
  if (!field.original) return { ...field, values };
  const original = field.original.map((current, slot) => (slot === index ? null : current));
  return { ...field, values, original };
}

export function convertFieldUnit(reading: Reading, field: FieldValue, nextUnit: string): FieldValue {
  const scale = unitsOf(reading);
  const original = field.original ? [...field.original] : field.values.map(() => null);
  const values = field.values.map((text, index) => {
    const parsed = parseDecimal(text);
    if (!Number.isFinite(parsed)) return text;
    const base = original[index] ?? parsed / scale[field.unit];
    original[index] = base;
    return roundValue(base * scale[nextUnit]);
  });
  return { values, unit: nextUnit, original };
}

export function isSpreadComputed(step: Step, attempt: Attempt): boolean {
  const cylinders = step.readings.find((reading) => reading.scope === 'cylinder');
  if (!cylinders) return false;
  return attempt.fields[cylinders.id].values.map(parseDecimal).every(Number.isFinite);
}

/** The difference between the cylinders follows from their readings once all four are filled. */
export function syncSpread(step: Step, attempt: Attempt): Attempt {
  const spreadReading = step.readings.find((reading) => reading.id === 'spread');
  const cylinders = step.readings.find((reading) => reading.scope === 'cylinder');
  if (!spreadReading || !cylinders) return attempt;
  const cylinderField = attempt.fields[cylinders.id];
  const all = cylinderField.values.map(parseDecimal);
  if (!all.every(Number.isFinite)) return attempt;
  const spreadField = attempt.fields.spread;
  const spread = (Math.max(...all) - Math.min(...all)) / unitsOf(cylinders)[cylinderField.unit];
  const nextValue = roundValue(spread * unitsOf(spreadReading)[spreadField.unit]);
  const nextField: FieldValue = spreadField.original
    ? { ...spreadField, values: [nextValue], original: [spread] }
    : { ...spreadField, values: [nextValue] };
  return { ...attempt, fields: { ...attempt.fields, spread: nextField } };
}
