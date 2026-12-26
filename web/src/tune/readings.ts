import { make, makeButton, makeLink } from '../dom';
import type { Guide } from '../guide';
import { sources } from '../sources';
import { feedback, limitsFor, matches, windowFor } from './interpret';
import { blank, entry, type Log, type Result } from './log';
import { gauge } from './needle';
import { decimal, rounded, units, type Mixture, type Outcome, type Reading, type Step } from './program';

function explanation(o: Outcome, guide: Guide) {
  const links = make('div', 'related');
  for (const id of o.problems) links.append(makeLink('./car.html#problem=' + id,
    guide.problems.find(p => p.id === id)?.name ?? id));
  for (const id of o.parts) links.append(makeLink('./car.html#part=' + id, guide.part(id)?.es ?? id));
  return make('div', o.stop ? 'caution' : 'meaning', make('strong', '', o.stop ? 'Stop. ' + o.next : o.means),
    make('p', '', o.stop ? o.means : o.next), links);
}

export function readings(step: Step, guide: Guide, mixture: Mixture, log: Log, refresh: () => void, saved: () => void) {
  const a = log.data.drafts[step.id] ?? blank(step);
  const panel = make('section', 'readings', make('h2', '', 'Readings'));
  const updates: (() => void)[] = [];
  const selected = make('div', 'selected');
  selected.setAttribute('aria-live', 'polite');
  const other = make('details', '', make('summary', '', 'Compare all outcomes'));
  const good = makeButton('pass', () => finish('Good'), 'Good');
  const save = makeButton('', () => finish('To do'), 'Save pending');
  const skip = makeButton('', () => finish('Skipped'), 'Skip');
  const work = makeButton('repair', () => finish('Needs work'), 'Needs work');
  let previousStop = log.stopped(step);

  function update() {
    updates.forEach(fn => fn());
    const found = step.outcomes.filter(o => a.outcomes.includes(o.id));
    selected.replaceChildren(...found.map(o => explanation(o, guide)));
    const stop = found.some(o => o.stop);
    good.disabled = skip.disabled = save.disabled = stop;
    if (a.fields.movement?.values[0] === 'stuck') good.disabled = true;
    if (step.id === 'fuel-safety' || step.id === 'preflight') good.disabled = !found.some(o => o.id === 'ready') || stop;
  }

  function changed() {
    const first = !log.data.drafts[step.id];
    update();
    log.record(a);
    const stop = log.stopped(step);
    if (first || previousStop !== stop) refresh();
    previousStop = stop;
  }

  function finish(result: Result) {
    log.record(a, result);
    saved();
  }

  function choices(r: Reading, index: number) {
    const field = a.fields[r.id];
    const needle = r.id === 'needle';
    const group = make('div', needle ? 'patterns' : 'choices');
    for (const option of r.options!) {
      const button = makeButton('', () => {
        const previous = matches(step, a);
        field.values[index] = field.values[index] === option.id ? '' : option.id;
        const matched = matches(step, a);
        a.outcomes = step.outcomes.filter(o => matched.includes(o.id)
          || (a.outcomes.includes(o.id) && !previous.includes(o.id))).map(o => o.id);
        changed();
        if (needle && field.values[index]) {
          // Keep the chosen dial on screen along with its explanation. Links can follow below.
          selected.querySelector('p')?.scrollIntoView({ block: 'nearest' });
        }
      }, option.label);
      if (needle) button.prepend(gauge(option.id));
      updates.push(() => button.setAttribute('aria-pressed', String(field.values[index] === option.id)));
      group.append(button);
    }
    return group;
  }

  function fieldFor(r: Reading) {
    const field = a.fields[r.id];
    const scale = units(r);
    const title = make('div', 'field-title', make('strong', '', r.name));
    const inputs: HTMLInputElement[] = [];
    if (Object.keys(scale).length > 1) {
      const select = make('select');
      select.setAttribute('aria-label', r.name + ' unit');
      for (const unit of Object.keys(scale)) select.add(new Option(unit, unit));
      select.value = field.unit;
      select.onchange = () => {
        field.original ??= field.values.map(() => null);
        inputs.forEach((input, i) => {
          const n = decimal(input.value);
          if (!Number.isFinite(n)) return;
          const original = field.original![i] ??= n / scale[field.unit];
          input.value = field.values[i] = rounded(original * scale[select.value]);
        });
        field.unit = select.value;
        changed();
      };
      title.append(select);
    } else if (field.unit) title.append(make('span', 'quiet', field.unit));
    const fields = make('div', r.options ? 'observation' : 'numbers');
    field.values.forEach((v, i) => {
      const label = r.scope === 'single' ? '' : (r.scope === 'cylinder' ? 'Cyl. ' : 'Barrel ') + (i + 1);
      if (r.options) {
        fields.append(make('div', 'slot', label, choices(r, i)));
      } else {
        const input = make('input');
        inputs.push(input);
        input.inputMode = 'decimal';
        input.autocomplete = 'off';
        input.value = v;
        input.setAttribute('aria-label', (r.name + ' ' + label).trim());
        input.oninput = () => {
          field.values[i] = input.value;
          if (field.original) field.original[i] = null;
          changed();
          if (meaning.textContent) meaning.scrollIntoView({ block: 'nearest' });
        };
        fields.append(make('label', '', label, input));
      }
    });
    const limits = make('div', 'reference');
    const meaning = make('div', 'feedback');
    meaning.setAttribute('aria-live', 'polite');
    let previous: string | undefined;
    // The difference between the cylinders follows from their readings.
    const cylinders = r.id === 'spread' && step.readings.find(other => other.scope === 'cylinder');
    if (cylinders) updates.push(() => {
      const { values, unit } = a.fields[cylinders.id];
      const all = values.map(decimal);
      inputs[0].readOnly = all.every(Number.isFinite);
      if (!inputs[0].readOnly) return;
      const spread = (Math.max(...all) - Math.min(...all)) / units(cylinders)[unit];
      inputs[0].value = field.values[0] = rounded(spread * scale[field.unit]);
    });
    updates.push(() => {
      const limitsNow = limitsFor(r, a);
      const row = r.id === 'lambda' ? windowFor(mixture, a) : undefined;
      if (previous !== (row?.id ?? '')) {
        previous = row?.id ?? '';
        limits.replaceChildren(...limitsNow.map(l => make('p', '', l.label, ' · ', ...sources([l.source]))));
        if (row) limits.append(make('p', '', row.speed + ' · ' + row.circuit), make('p', '', row.check));
      }
      if (!r.options) {
        const notes = feedback(step, r, a, mixture);
        meaning.classList.toggle('outside', notes.some(n => /Low|High|Uneven|Confirm|Enter/.test(n)));
        meaning.textContent = notes.join(' · ');
      } else if (r.id === 'movement') {
        meaning.textContent = field.values[0] === 'stuck' ? 'Stop. Check throttle return before starting.' : '';
        meaning.classList.add('outside');
      }
    });
    return make('div', 'field', title, fields, meaning, limits);
  }

  const ordered = step.readings.slice().sort((x, y) => Number(y.id === 'window') - Number(x.id === 'window'));
  for (const r of ordered) panel.append(fieldFor(r));
  for (const o of step.outcomes) {
    const check = make('input');
    check.type = 'checkbox';
    check.onchange = () => {
      a.outcomes = a.outcomes.filter(id => id !== o.id);
      if (check.checked) a.outcomes.push(o.id);
      changed();
    };
    updates.push(() => {
      check.checked = a.outcomes.includes(o.id);
      check.disabled = matches(step, a).includes(o.id);
    });
    other.append(make('label', 'tick', check, o.when), explanation(o, guide));
  }

  const notes = make('textarea');
  notes.rows = 2;
  notes.placeholder = 'Conditions, changes or symptoms';
  notes.value = a.notes;
  notes.oninput = () => {
    const first = !log.data.drafts[step.id];
    a.notes = notes.value;
    log.record(a);
    if (first) refresh();
  };
  panel.append(selected, other, make('label', 'note-label', 'Notes', notes),
    make('h3', '', 'Save this check'), make('div', 'actions', good, work, save, skip));
  const history = log.data.history.filter(item => item.step === step.id);
  if (history.length) panel.append(make('h3', '', 'Earlier checks'), ...history.map(item => entry(step, item)));
  update();
  return panel;
}
