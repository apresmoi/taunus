import { make } from '../dom';
import { sources } from '../sources';
import { decimal, link, type Mixture } from './program';

export function mixture(data: Mixture) {
  const table = make('table');
  const labels = ['Speed', 'Load', 'Circuit', 'Aim for λ'];
  table.createTHead().append(make('tr', '', ...labels.map(l => make('th', '', l))));
  const body = table.createTBody();
  for (const row of data.table) {
    const { min, max, label, source } = row.limits[0];
    const target = min && max ? min.toFixed(2) + '–' + max.toFixed(2) : 'No target';
    const cells = [row.speed, row.load, row.circuit].map(t => make('td', '', t));
    const check = make('details', '', make('summary', '', target),
      make('p', '', label), make('p', '', row.check), make('small', '', ...sources([source])));
    cells.push(make('td', '', check));
    cells.forEach((c, i) => c.dataset.label = labels[i]);
    body.append(make('tr', '', ...cells));
  }
  return make('section', 'mixture', make('h1', '', data.title),
    make('p', '', 'Starting ranges only. Open a target for the checks. Full throttle only on a dyno.'),
    make('div', 'related', link('road-test', 'Log a test'), link('jets-and-power', 'Check the jets'), link('calculator', 'Jet calculator ↓')),
    table, make('details', '', make('summary', '', 'This Solex, the original jets and the fuel'),
      ...data.notes.map(n => make('p', '', n.text, ' · ', ...sources(n.sources)))), calculator(data.jetSizing));
}

function calculator(jet: Mixture['jetSizing']) {
  const result = make('output');
  const inputs = ['Old diameter (mm)', 'Measured λ', 'Target λ'].map((name, i) => {
    const input = make('input');
    input.inputMode = 'decimal';
    input.placeholder = ['1.375', '1.05', '0.98'][i];
    input.oninput = () => {
      const [old, measured, target] = inputs.map(l => decimal(l.querySelector('input')!.value));
      if (![old, measured, target].every(n => Number.isFinite(n) && n > 0)) {
        result.textContent = 'Enter three positive numbers.';
        return;
      }
      const factor = measured / target;
      const diameter = old * Math.sqrt(factor);
      const change = (ratio: number) => (ratio > 1 ? '+' : '') + ((ratio - 1) * 100).toFixed(1) + '%';
      result.textContent = `Fuel flow ${change(factor)} · Diameter ${change(Math.sqrt(factor))} → ${diameter.toFixed(3)} mm`;
    };
    return make('label', '', name, input);
  });
  const section = make('section', 'calculator', make('h2', '', jet.title), make('p', '', jet.instructions[0]),
    make('div', 'numbers', ...inputs), result, make('p', '', jet.instructions[3]),
    make('details', '', make('summary', '', 'Formula and example'),
      ...[1, 2, 4].map(i => make('p', '', jet.instructions[i])), make('small', '', ...sources([jet.source]))));
  section.id = 'calculator';
  return section;
}
