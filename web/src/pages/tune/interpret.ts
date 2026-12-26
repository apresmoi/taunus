// Rules that turn tuning readings and choices into feedback, warnings and matched outcomes.

import type { Limit, Mixture, MixtureRow, Reading, Step } from '../../data/tuning';
import { type Attempt, compareToLimit, parseDecimal, roundValue, unitsOf } from './readings';

/**
 * Only suggests an outcome when a choice has a direct match. The owner can add other observations,
 * including things the instrument cannot tell us.
 */
export function matchedOutcomes(step: Step, attempt: Attempt): string[] {
  const value = (id: string) => attempt.fields[id]?.values[0] ?? '';
  const pick = (id: string, map: Record<string, string>) => map[value(id)];
  const same = (id: string) => value(id);
  const raw = ((): (string | undefined)[] => {
    switch (step.id) {
      case 'fuel-safety':
        return [pick('fuel-condition', { dry: 'ready', unsafe: 'unsafe' })];
      case 'preflight':
        if (value('fluids-controls') === 'unsafe' || ['no-bulb-test', 'on-running'].includes(value('oil-light'))) {
          return ['unsafe'];
        }
        return value('fluids-controls') === 'ready' && value('oil-light') === 'normal' ? ['ready'] : [];
      case 'warm-up':
        return [same('dash')];
      case 'manifold-vacuum':
        return [value('needle') === 'snap-rebounds' ? 'normal-snap' : same('needle')];
      case 'air-and-exhaust-leaks':
        return [value('leak') === 'none' ? 'clear' : same('leak')];
      case 'float-level':
        return [same('bowl')];
      case 'choke':
        if (value('cold') === 'closed' && value('warm') === 'open') return ['good'];
        return [pick('cold', { open: 'cold-open' }), pick('warm', { 'stays-on': 'warm-closed', sticks: 'warm-closed' })];
      case 'barrels-and-pump':
        if (value('movement') === 'even' && value('shot') === 'clean') return ['good'];
        return [
          pick('movement', { stuck: 'uneven', uneven: 'uneven' }),
          pick('shot', { none: 'weak-shot', drips: 'weak-shot', 'one-weak': 'weak-shot' }),
        ];
      case 'vacuum-idle':
        return [pick('response', { good: 'good', flat: 'unresponsive', hunt: 'hunt' })];
      case 'wideband-install':
        return [pick('sensor', { error: 'invalid', suspect: 'invalid' })];
      case 'road-test':
        if (value('symptom') === 'pinged') return ['load-stop'];
        if (value('symptom') === 'hesitated' && value('window') === 'tip-in') return ['tip-in'];
        return [];
      case 'final-recheck':
        return [same('restart')];
      case 'spark-and-module': {
        const weak = attempt.fields.spark.values.filter((entry) => entry && entry !== 'regular').length;
        return weak ? [weak === 1 ? 'one-weak' : 'all-weak'] : [];
      }
      case 'leak-down':
        return attempt.fields.exit.values.includes('coolant') ? ['leak'] : [];
      default:
        return [];
    }
  })();
  return raw.filter((id): id is string => Boolean(id));
}

export function toggleChoice(
  step: Step,
  attempt: Attempt,
  readingId: string,
  slotIndex: number,
  optionId: string,
): Attempt {
  const previous = matchedOutcomes(step, attempt);
  const field = attempt.fields[readingId];
  const values = field.values.map((current, index) => (index === slotIndex ? (current === optionId ? '' : optionId) : current));
  const updated: Attempt = {
    ...attempt,
    fields: { ...attempt.fields, [readingId]: { ...field, values } },
  };
  const matched = matchedOutcomes(step, updated);
  const outcomes = step.outcomes
    .filter((outcome) => matched.includes(outcome.id) || (attempt.outcomes.includes(outcome.id) && !previous.includes(outcome.id)))
    .map((outcome) => outcome.id);
  return { ...updated, outcomes };
}

export function windowFor(mixture: Mixture, attempt: Attempt): MixtureRow | undefined {
  return mixture.table.find((row) => row.id === attempt.fields.window?.values[0]);
}

export function limitsFor(reading: Reading, attempt: Attempt): Limit[] {
  return reading.id === 'lambda'
    ? reading.limits.filter((limit) => limit.label.startsWith(`${attempt.fields.window.values[0]} — `))
    : reading.limits;
}

function advice(step: Step, reading: Reading, high: boolean): string | undefined {
  const next = (id: string) => step.outcomes.find((outcome) => outcome.id === id)?.next;
  switch (step.id) {
    case 'compression':
      return reading.id === 'spread' ? next('uneven') : 'Repeat and compare all four cylinders.';
    case 'base-timing':
      return reading.id === 'speed' ? 'Set 700 rpm before checking timing.' : next('off');
    case 'alternator-output':
      if (reading.id === 'ripple') return next('ripple');
      break;
    case 'oil-pressure':
      return high ? next('high') : 'Verify the gauge. Stop if pressure falls away or the warning stays on.';
    case 'warm-up':
      return high ? 'Watch the trend. Stop if it keeps climbing.' : next('cold');
    case 'manifold-vacuum':
      return 'Check the port, altitude and needle pattern.';
    case 'vacuum-idle':
      return 'Find the smooth peak and reset speed to 700 rpm.';
    case 'final-recheck':
      return 'Repeat at the same temperature with A/C off.';
    case 'spark-and-module':
      return reading.id === 'gap' ? 'Check the plug type and reset the gap.' : next('all-weak');
    case 'exhaust-pressure':
      return next('restricted');
    case 'wideband-install':
      return next(high ? 'lean' : 'rich');
    case 'exhaust-gases':
      return next(`high-${reading.id}`);
  }
  return next(high ? 'high' : 'low');
}

export function readingFeedback(step: Step, reading: Reading, attempt: Attempt, mixture: Mixture): string[] {
  const { values, unit, original } = attempt.fields[reading.id];
  if (!values.some(Boolean)) return [];
  const scale = unitsOf(reading);
  const numbers = values.map((text, index) => original?.[index] ?? parseDecimal(text) / scale[unit]);
  if (numbers.some((number, index) => values[index] && !Number.isFinite(number))) return ['Enter a number.'];
  const limit = limitsFor(reading, attempt)[0];
  if (!limit) return ['Choose a test window first.'];
  if (reading.id === 'idle-lambda' && attempt.fields.sensor.values[0] !== 'ready') {
    return ['Confirm a steady, warm sensor first.'];
  }
  const notes: string[] = [];
  const results = new Set<string>();
  numbers.forEach((number, index) => {
    if (!Number.isFinite(number)) return;
    let result = compareToLimit(number, limit);
    if (reading.id === 'ripple' && number === limit.max) result = 'Confirm';
    if (!result) return;
    const extra = reading.unit === 'λ' && result !== 'In range' ? (result === 'Low' ? ' · rich' : ' · lean') : '';
    notes.push((numbers.length > 1 ? `#${index + 1} ` : '') + result + extra);
    results.add(result);
  });
  const filled = numbers.filter(Number.isFinite);
  if (filled.length > 1) {
    const spread = Math.max(...filled) - Math.min(...filled);
    notes.push(`Spread ${roundValue(spread * scale[unit])} ${unit}`);
    if (
      reading.id === 'dry-pressure' &&
      compareToLimit(spread, step.readings.find((field) => field.id === 'spread')!.limits[0]) === 'High'
    ) {
      notes.push('Uneven against the older reference. Repeat, then check leak-down.');
      return notes;
    }
  }
  for (const result of results) {
    if (result === 'In range') continue;
    const next = reading.id === 'lambda' ? windowFor(mixture, attempt)?.check : advice(step, reading, result === 'High');
    if (next && !notes.includes(next)) notes.push(next);
  }
  return notes;
}

export function hasOutsideFeedback(notes: string[]): boolean {
  return notes.some((note) => /Low|High|Uneven|Confirm|Enter/.test(note));
}

export function choiceWarning(reading: Reading, attempt: Attempt): string {
  if (reading.id === 'movement' && attempt.fields.movement?.values[0] === 'stuck') {
    return 'Stop. Check throttle return before starting.';
  }
  return '';
}

export interface ActionLocks {
  good: boolean;
  save: boolean;
  skip: boolean;
}

export function actionLocks(step: Step, attempt: Attempt): ActionLocks {
  const found = step.outcomes.filter((outcome) => attempt.outcomes.includes(outcome.id));
  const stop = found.some((outcome) => outcome.stop);
  let good = stop;
  if (attempt.fields.movement?.values[0] === 'stuck') good = true;
  if (step.id === 'fuel-safety' || step.id === 'preflight') {
    good = !found.some((outcome) => outcome.id === 'ready') || stop;
  }
  return { good, save: stop, skip: stop };
}
