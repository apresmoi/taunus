import type { Answer, AnswerLine } from '../../data/answers';
import type { Version } from '../../data/family';
import { FILLERS, match, plain, sum } from '../../features/books/words';

export function forCar(version: Version, gearbox: string) {
  const engine = version.engine.split(',')[0];
  const model = version.id.endsWith('coupe') ? (engine === '2.3 SP' ? 'GT SP' : 'GT') : version.name.split(' ')[0];
  const first = Number(version.years.slice(0, 4));
  const last = version.years.includes('–') ? 1900 + Number(version.years.slice(-2)) : first;
  return ({ fits }: AnswerLine) => !fits || (
    (!fits.engines || fits.engines.includes(engine)) &&
    (!fits.models || fits.models.includes(model)) &&
    (!fits.since || last >= fits.since) && (!fits.until || first <= fits.until) &&
    (!fits.gearbox || fits.gearbox === gearbox || (fits.gearbox === 'manual' && gearbox !== 'automatic'))
  );
}

export function valueOf({ value }: AnswerLine) {
  return value.replace(/^(.+ kPa) \((.+ psi)\)$/, '$2 ($1)');
}

export function words(text: string) {
  return plain(text).replace(/(\d),(?=\d)/g, '$1.').match(/\d+(?:\.\d+)?|[a-z]+/g) ?? [];
}

function distance(left: string, right: string) {
  let previous = Array.from({ length: right.length + 1 }, (_, i) => i);
  for (const letter of left) {
    const row = [previous[0] + 1];
    for (let i = 0; i < right.length; i++) {
      row.push(Math.min(previous[i + 1] + 1, row[i] + 1, previous[i] + Number(letter !== right[i])));
    }
    previous = row;
  }
  return previous[right.length];
}

export function score(word: string, term: string) {
  if (/^\d/.test(term)) return Number(word === term);
  const direct = match([word], term);
  if (direct || term.length < 4 || Math.abs(word.length - term.length) > 1) return direct;
  const i = [...word].findIndex((letter, index) => letter !== term[index]);
  const swapped = word.slice(0, i) + word[i + 1] + word[i] + word.slice(i + 2);
  return swapped === term || distance(word, term) === 1 ? 0.7 : 0;
}

const best = (tokens: string[], term: string) => Math.max(0, ...tokens.map((word) => score(word, term)));

export function search(specs: Answer[], query: string, fits: (line: AnswerLine) => boolean) {
  const terms = words(query).filter((word) => !FILLERS.has(word) && !['cuanto', 'cuanta', 'lleva', 'van'].includes(word));
  const results = specs.map((answer) => {
    const labels = [answer.name, answer.other, ...answer.also ?? []];
    const names = words(answer.name + ' ' + answer.other);
    const aliases = words(answer.also?.join(' ') ?? '');
    const exact = labels.some((label) => words(label).join(' ') === terms.join(' '));
    const title = terms.map((term) => Math.max(best(names, term), best(aliases, term) * 0.9));
    const lines = answer.lines.map((line) => {
      const tokens = words([line.what, line.value, line.detail, line.for].join(' '));
      const hits = terms.map((term) => best(tokens, term));
      const weights = hits.map((hit, i) => Math.max(hit, title[i] * 1.3));
      return { line, weight: weights.every(Boolean) ? sum(weights) : 0, relevance: sum(hits) };
    });
    const available = lines.filter(({ line }) => fits(line));
    const ranked = available.sort((left, right) => right.weight - left.weight || right.relevance - left.relevance);
    const weight = Math.max(...lines.map((item) => item.weight), 0);
    const priority = weight + Number(exact) * 0.2 + Number(!!ranked[0]?.weight) + Number(!!answer.often) * 0.3;
    const first = ranked[0];
    const gap = answer.id === 'spark-plugs' && !first?.relevance;
    const line = first?.weight ? (gap ? answer.lines.at(-1) : first.line) : undefined;
    return { answer, weight, priority, line };
  }).filter(({ weight }) => weight).sort((left, right) => right.priority - left.priority);
  const term = terms.join(' ').slice(0, 50);
  const suggestions = results.length ? [] : specs.map((answer) => ({
    answer, difference: Math.min(...words([answer.name, answer.other, ...answer.also ?? []].join(' ')).map((word) => distance(word, term))),
  })).sort((left, right) => left.difference - right.difference);
  return { terms, results, suggestion: suggestions[0]?.answer };
}
