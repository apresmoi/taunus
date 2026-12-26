import type { Attempt } from './log';
import { compare, decimal, rounded, units, type Mixture, type Reading, type Step } from './program';

// Only suggest an outcome when the choice has a direct match. The owner can
// add other observations, including things the instrument cannot tell us.
export function matches(step: Step, a: Attempt) {
  const value = (id: string) => a.fields[id]?.values[0];
  const pick = (id: string, map: Record<string, string>) => map[value(id)];
  const same = (id: string) => value(id);
  switch (step.id) {
    case 'fuel-safety': return [pick('fuel-condition', { dry: 'ready', unsafe: 'unsafe' })];
    case 'preflight':
      if (value('fluids-controls') === 'unsafe' || ['no-bulb-test', 'on-running'].includes(value('oil-light'))) return ['unsafe'];
      return value('fluids-controls') === 'ready' && value('oil-light') === 'normal' ? ['ready'] : [];
    case 'warm-up': return [same('dash')];
    case 'manifold-vacuum': return [value('needle') === 'snap-rebounds' ? 'normal-snap' : same('needle')];
    case 'air-and-exhaust-leaks': return [value('leak') === 'none' ? 'clear' : same('leak')];
    case 'float-level': return [same('bowl')];
    case 'choke':
      if (value('cold') === 'closed' && value('warm') === 'open') return ['good'];
      return [pick('cold', { open: 'cold-open' }), pick('warm', { 'stays-on': 'warm-closed', sticks: 'warm-closed' })];
    case 'barrels-and-pump':
      if (value('movement') === 'even' && value('shot') === 'clean') return ['good'];
      return [pick('movement', { stuck: 'uneven', uneven: 'uneven' }),
        pick('shot', { none: 'weak-shot', drips: 'weak-shot', 'one-weak': 'weak-shot' })];
    case 'vacuum-idle': return [pick('response', { good: 'good', flat: 'unresponsive', hunt: 'hunt' })];
    case 'wideband-install': return [pick('sensor', { error: 'invalid', suspect: 'invalid' })];
    case 'road-test':
      if (value('symptom') === 'pinged') return ['load-stop'];
      if (value('symptom') === 'hesitated' && value('window') === 'tip-in') return ['tip-in'];
      return [];
    case 'final-recheck': return [same('restart')];
    case 'spark-and-module': {
      const weak = a.fields.spark.values.filter(v => v && v !== 'regular').length;
      return weak ? [weak === 1 ? 'one-weak' : 'all-weak'] : [];
    }
    case 'leak-down': return a.fields.exit.values.includes('coolant') ? ['leak'] : [];
    default: return [];
  }
}

export function windowFor(mixture: Mixture, a: Attempt) {
  return mixture.table.find(row => row.id === a.fields.window?.values[0]);
}

export function limitsFor(r: Reading, a: Attempt) {
  return r.id === 'lambda' ? r.limits.filter(l => l.label.startsWith(a.fields.window.values[0] + ' — ')) : r.limits;
}

function advice(step: Step, r: Reading, high: boolean) {
  const next = (id: string) => step.outcomes.find(o => o.id === id)?.next;
  switch (step.id) {
    case 'compression': return r.id === 'spread' ? next('uneven') : 'Repeat and compare all four cylinders.';
    case 'base-timing': return r.id === 'speed' ? 'Set 700 rpm before checking timing.' : next('off');
    case 'alternator-output': if (r.id === 'ripple') return next('ripple'); break;
    case 'oil-pressure': return high ? next('high') : 'Verify the gauge. Stop if pressure falls away or the warning stays on.';
    case 'warm-up': return high ? 'Watch the trend. Stop if it keeps climbing.' : next('cold');
    case 'manifold-vacuum': return 'Check the port, altitude and needle pattern.';
    case 'vacuum-idle': return 'Find the smooth peak and reset speed to 700 rpm.';
    case 'final-recheck': return 'Repeat at the same temperature with A/C off.';
    case 'spark-and-module': return r.id === 'gap' ? 'Check the plug type and reset the gap.' : next('all-weak');
    case 'exhaust-pressure': return next('restricted');
    case 'wideband-install': return next(high ? 'lean' : 'rich');
    case 'exhaust-gases': return next('high-' + r.id);
  }
  return next(high ? 'high' : 'low');
}

export function feedback(step: Step, r: Reading, a: Attempt, mixture: Mixture) {
  const { values, unit, original } = a.fields[r.id];
  if (!values.some(Boolean)) return [];
  const numbers = values.map((v, i) => original?.[i] ?? decimal(v) / units(r)[unit]);
  if (numbers.some((n, i) => values[i] && !Number.isFinite(n))) return ['Enter a number.'];
  const limit = limitsFor(r, a)[0];
  if (!limit) return ['Choose a test window first.'];
  if (r.id === 'idle-lambda' && a.fields.sensor.values[0] !== 'ready') return ['Confirm a steady, warm sensor first.'];
  const notes: string[] = [];
  const results = new Set<string>();
  numbers.forEach((n, i) => {
    if (!Number.isFinite(n)) return;
    let result = compare(n, limit);
    if (r.id === 'ripple' && n === limit.max) result = 'Confirm';
    if (!result) return;
    const extra = r.unit === 'λ' && result !== 'In range' ? (result === 'Low' ? ' · rich' : ' · lean') : '';
    notes.push((numbers.length > 1 ? `#${i + 1} ` : '') + result + extra);
    results.add(result);
  });
  const filled = numbers.filter(Number.isFinite);
  if (filled.length > 1) {
    const spread = Math.max(...filled) - Math.min(...filled);
    notes.push(`Spread ${rounded(spread * units(r)[unit])} ${unit}`);
    if (r.id === 'dry-pressure' && compare(spread, step.readings.find(f => f.id === 'spread')!.limits[0]) === 'High') {
      notes.push('Uneven against the older reference. Repeat, then check leak-down.');
      return notes;
    }
  }
  for (const result of results) {
    if (result === 'In range') continue;
    const next = r.id === 'lambda' ? windowFor(mixture, a)?.check : advice(step, r, result === 'High');
    if (next && !notes.includes(next)) notes.push(next);
  }
  return notes;
}
