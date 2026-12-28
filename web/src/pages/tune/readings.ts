// Pure calculations for tuning readings, units, limits and cylinder spread.

import { figure, t } from '../../lang';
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
  'off': t('off'),
  'warm-idle-and-2000': t('warm idle and 2,000 rpm'),
  'cold-to-warm': t('cold to warm'),
  'cranking-and-warm-2000': t('cranking and warm 2,000 rpm'),
  'warm-2000': t('warm 2,000 rpm'),
  'warm-idle': t('warm idle'),
  'cold-start-idle': t('cold start idle'),
  'cold-to-warm-and-hot-restart': t('cold to warm and hot restart'),
  'off-cold': t('off and cold'),
  'off-cool': t('off and cool'),
  'off-warm': t('off and warm'),
  'off-and-cranking': t('off, then crank'),
  'warm-cranking': t('warm, then crank'),
  'off-cold-and-idle': t('off and cold, then idle'),
  'off-cold-and-warm-idle': t('off and cold, then warm idle'),
  'off-cold-and-road-warm': t('off and cold, then warm on the road'),
  'warm-varied-rpm': t('warm, at several speeds'),
  'road-warm': t('warm, on the road'),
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
  return ENGINE_STATES[step.engineState];
}

export function unitsOf(step: Step, reading: Reading): Record<string, number> {
  if (['test-vacuum', 'idle-vacuum', 'swing', 'held-vacuum', 'vacuum', 'power-vacuum'].includes(reading.id)) return VACUUM_UNITS;
  if (['compression', 'oil-pressure', 'exhaust-pressure', 'fuel-pressure'].includes(step.id)) return PRESSURE_UNITS;
  return { [storedUnit(step, reading)]: 1 };
}

function storedUnit(step: Step, reading: Reading): string {
  switch (step.id) {
    case 'battery-voltage':
    case 'voltage-drop':
      return 'V DC';
    case 'alternator-output':
      return reading.id === 'ripple' ? 'V AC RMS' : 'V DC';
    case 'charging-current':
      return reading.id === 'alternator-amps' ? 'A DC' : 'V DC';
    case 'spark-and-module':
      if (reading.id.includes('supply-') || reading.id === 'earth-drop') return 'V DC';
      break;
    case 'base-timing':
      if (reading.id === 'advance') return '° BTDC';
      break;
    case 'advance-curve':
      return reading.id === 'added' ? '° crank' : '° BTDC';
    case 'vacuum-idle':
      if (reading.id === 'needle-turns') return 'turns';
      break;
    case 'jets-and-power':
      if (['main-jet', 'idle-jet', 'corrector'].includes(reading.id)) return 'stamp';
      break;
  }
  return reading.unit;
}

export function displayUnit(step: Step, reading: Reading, unit: string): string {
  return Object.keys(unitsOf(step, reading)).length > 1 ? unit : reading.unit;
}

export function parseDecimal(text: string): number {
  const normalized = text.trim().replace(',', '.');
  return /^[+-]?(?:\d+\.?\d*|\.\d+)$/.test(normalized) && Number.isFinite(Number(normalized)) ? Number(normalized) : NaN;
}

export function roundValue(value: number): string {
  return String(Number(value.toPrecision(7)));
}

export function displayValue(text: string): string {
  const value = parseDecimal(text);
  return Number.isFinite(value) ? figure(value, Math.min(20, text.split(/[.,]/)[1]?.length ?? 0)) : text;
}

export function compareToLimit(value: number, limit: Limit): 'Low' | 'High' | 'In range' | '' {
  const min = limit.target ?? limit.min;
  const max = limit.target ?? limit.max;
  if (min === undefined && max === undefined) return '';
  if (min !== undefined && Number(roundValue(value)) < min) return 'Low';
  if (max !== undefined && Number(roundValue(value)) > max) return 'High';
  return 'In range';
}

export function stepNumber(steps: Step[], step: Step): string {
  return figure(steps.indexOf(step) + 1).padStart(2, '0');
}

export function blankAttempt(step: Step): Attempt {
  const fields: Record<string, FieldValue> = Object.fromEntries(
    step.readings.map((reading) => [
      reading.id,
      {
        values: Array<string>(slotsOf(reading)).fill(''),
        unit: Object.keys(unitsOf(step, reading))[0],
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

export function convertFieldUnit(step: Step, reading: Reading, field: FieldValue, nextUnit: string): FieldValue {
  const scale = unitsOf(step, reading);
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
  const spread = (Math.max(...all) - Math.min(...all)) / unitsOf(step, cylinders)[cylinderField.unit];
  const nextValue = roundValue(spread * unitsOf(step, spreadReading)[spreadField.unit]);
  const nextField: FieldValue = spreadField.original
    ? { ...spreadField, values: [nextValue], original: [spread] }
    : { ...spreadField, values: [nextValue] };
  return { ...attempt, fields: { ...attempt.fields, spread: nextField } };
}
