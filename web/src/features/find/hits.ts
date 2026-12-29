// Everything on the website that has a name, and how to find it with a few words in English or Spanish.

import { fileOf, perCar } from '../../cars/car';
import type { Car } from '../../cars/types';
import { type Answer, loadAnswers } from '../../data/answers';
import { addressOf as addressOfSold, lineOf, loadFamily } from '../../data/family';
import { loadGuide } from '../../data/guide';
import { loadTexts } from '../../data/json';
import { loadMine } from '../../data/mine';
import { loadParts } from '../../data/parts';
import { loadTuning } from '../../data/tuning';
import { beside, english, t } from '../../lang';
import { ASSEMBLIES } from '../../viewer/car/assemblies';
import { VIEWS } from '../../viewer/car/views';
import { manuals } from '../books/manual';
import { addressOf as addressOfPage } from '../books/places';
import { FILLERS, match, sum, wordsOf } from '../books/words';

/** The kinds of things, in the order in which equally good ones are listed. */
const KINDS = {
  mine: t('Your car'),
  answer: t('Quick answers'),
  symptom: t('What is wrong'),
  job: t('Tune-up'),
  part: t('Parts'),
  unit: t('Taken apart'),
  view: t('Look at'),
  model: t('Models'),
  book: t('In the books'),
} as const;

export type Kind = keyof typeof KINDS;

export interface Hit {
  kind: Kind;
  name: string;
  /** Its name in the other language where that helps, or something else that tells it apart. */
  more?: string;
  /** At the end of its line: the figure that was asked for, or where it is. */
  note?: string;
  /** Its address. */
  to: string;
  /** Its address in the parts diagrams, if it has one there. */
  apart?: string;
  /** The words of each of its names, and others that it is known by. */
  own: string[][];
  also: string[];
  /** Whether many people look for it. */
  often?: boolean;
}

export interface Group {
  kind: Kind;
  title: string;
  hits: Hit[];
}

const LONGEST = 34; // letters of a figure that is shown beside its name
const ENOUGH = 0.6; // of the words that were typed
const IF_FITTED = / \((if fitted|si tiene)\)$/;

/** `other` is its name in the other language, by which it can be found as well. */
type Found = Omit<Hit, 'own' | 'also'> & { other?: string; also?: string[] };

function hit({ other, also = [], more = beside(other), ...found }: Found): Hit {
  return { ...found, more, own: [found.name, other ?? more ?? ''].map(wordsOf), also: wordsOf(also.join(' ')) };
}

/** What there is to find, for one car. */
export const loadHits = perCar(async (car): Promise<Hit[]> => {
  const [answers, guide, parts, family, tuning, mine, books] = await Promise.all([
    loadAnswers(car.has.answers),
    loadGuide(car),
    loadParts(car),
    loadFamily(),
    car.has.tuning ? loadTuning(car) : null,
    aboutMine(car),
    inBooks(car),
  ]);
  const at = `/${car.id}`;
  // What the guide and the assemblies have as a whole comes before the pieces that it consists of.
  const named = guide.parts.map((part) => ({ ...part, name: part.name.replace(IF_FITTED, ''), other: part.other.replace(IF_FITTED, '') }));
  const known = new Set(named.map((part) => english(part).toLowerCase()));
  const plans = `/${parts.laidOut}/plans`;
  const apartOf = new Map(parts.kinds.flatMap(({ id, key, unit }) => (unit ? [[id, `${plans}/${unit.plan}/${unit.id}?kind=${key}`]] : [])));
  const nodes = new Set(parts.kinds.map(({ key }) => key.split(':')[1]));
  const wholes = ASSEMBLIES.filter((whole) => nodes.has(whole.main) && !known.has(english(whole).toLowerCase()));
  for (const whole of wholes) known.add(english(whole).toLowerCase());
  return [
    ...mine,
    ...answers.specs.map((answer) => hit({ kind: 'answer', name: answer.name, other: answer.other, note: figureOf(answer), to: `${at}/data/${answer.id}`, also: answer.also, often: answer.often })),
    ...guide.problems.map(({ id, name, other, area, also = [] }) => hit({ kind: 'symptom', name, other, note: area, to: `${at}/diagnose/${id}`, also })),
    ...(tuning?.program.stages ?? []).flatMap((stage) => stage.steps.map((step) => hit({ kind: 'job', name: step.title, note: stage.title, to: `${at}/tune/${step.id}`, also: [stage.title, step.why] }))),
    ...wholes.map(({ name, other, main }) => hit({ kind: 'part', name, other, note: t('as a whole'), to: `${at}/?whole=${main}`, apart: apartOf.get(main) })),
    ...named.map(({ id, name, other }) => hit({ kind: 'part', name, other, to: `${at}/?part=${id}`, apart: apartOf.get(id) })),
    ...parts.kinds
      .filter((kind) => !known.has(english(kind).toLowerCase()))
      .map(({ key, name, other, unit }) =>
        hit({ kind: 'part', name, other, note: unit?.name, to: `${at}/?kind=${key}`, apart: unit && `${plans}/${unit.plan}/${unit.id}?kind=${key}` }),
      ),
    ...parts.units.map(({ id, name, other, plan }) => hit({ kind: 'unit', name, other, to: `${plans}/${plan}/${id}` })),
    ...VIEWS.filter(({ at: part }) => part).map(({ id, name, other }) => hit({ kind: 'view', name, other, to: `${at}/?look=${id}` })),
    ...family.versions.map((version) => {
      const line = lineOf(family, version);
      const group = family.groups.find((one) => one.id === version.group)!;
      return hit({
        kind: 'model',
        name: version.name,
        more: [line.name, version.market, version.years].filter(Boolean).join(', '),
        note: version.engine.split(',')[0],
        to: version.car ? addressOfSold({ version, colour: version.first! }) : `${at}/models?catalogue=${version.id}`,
        also: [version.engine, line.name, group.title, group.body],
      });
    }),
    ...books,
  ];
});

/** Its figure, if that is short, or how many there are. */
function figureOf({ lines }: Answer): string {
  const [{ value }] = lines;
  return lines.length < 3 && value.length <= LONGEST ? value : t('{n} figures', { n: lines.length });
}

/** What the owner's photos, recordings and measurements showed. */
async function aboutMine(car: Car): Promise<Hit[]> {
  const at = `/${car.id}`;
  const [{ findings }, noises, alignment] = await Promise.all([
    loadMine(car),
    car.has.noises ? loadTexts<{ noises: { id: string; name: string }[] }>(fileOf(car, 'private/noise/noise.json')) : { noises: [] },
    car.has.alignment ? loadTexts<{ lines: { id: string; title: string; far: string }[]; changes: { id: string; name: string }[] }>(fileOf(car, 'private/alignment/alignment.json')) : { lines: [], changes: [] },
  ]);
  return [
    ...findings.map(({ id, title, from }) => hit({ kind: 'mine', name: title, note: from ? t('heard') : t('seen'), to: `${at}/diagnose/seen/${id}` })),
    ...noises.noises.map(({ id, name }) => hit({ kind: 'mine', name, note: t('recording'), to: `${at}/engine/noises/${id}`, also: ['noise ruido sound listen'] })),
    ...alignment.lines.map(({ id, title, far }) => hit({ kind: 'mine', name: title, note: far, to: `${at}/compare/${id}`, also: ['crooked out of line torcido'] })),
    ...alignment.changes.map(({ id, name }) => hit({ kind: 'mine', name, note: t('changed'), to: `${at}/compare/${id}` })),
  ];
}

/** The chapters of the manuals, and the jobs that they describe. */
async function inBooks(car: Car): Promise<Hit[]> {
  const names = (['workshop', 'owner'] as const).filter((name) => car.has[name === 'workshop' ? 'workshopManual' : 'ownersManual']);
  const books = await Promise.all(names.map((name) => manuals[name](car)));
  return books.flatMap((manual) => {
    const place = (page: number) => ({ note: manual.name === 'owner' ? t("Owner's, p. {page}", { page }) : t('Workshop, p. {page}', { page }), to: addressOfPage(car, manual.name, { page }) });
    return [
      ...manual.pages.flatMap(({ number, procedures }) => procedures.filter(({ before }) => !before).map(({ name }) => hit({ kind: 'book', name, ...place(number) }))),
      ...manual.chapters.flatMap(({ sections }) => sections.map(({ name, page }) => hit({ kind: 'book', name, ...place(page) }))),
    ];
  });
}

/** What fits a few words best, by its kind. The kind with the best hit comes first. */
export function find(hits: Hit[], query: string): Group[] {
  const typed = wordsOf(query);
  const words = typed.filter((word) => !FILLERS.has(word));
  const wanted = words.length ? words : typed;
  if (!wanted.length) return [];
  const found = hits
    .map((one) => ({ one, score: scoreOf(one, wanted) }))
    .filter(({ score }) => score > 0)
    .sort((a, b) => b.score - a.score || a.one.name.length - b.one.name.length);
  const kinds = [...new Set(found.map(({ one }) => one.kind))];
  return kinds.map((kind) => ({ kind, title: KINDS[kind], hits: found.filter(({ one }) => one.kind === kind).map(({ one }) => one) }));
}

/** How well something fits, or 0 if it has too few of the words. Nobody types just those that somebody else chose. */
function scoreOf({ kind, own, also, often }: Hit, wanted: string[]): number {
  const fits = wanted.map((word) => Math.max(...own.map((name) => match(name, word)), match(also, word) * 0.8));
  const there = fits.filter((fit) => fit > 0).length;
  const share = there / wanted.length;
  if (share < ENOUGH) return 0;
  // A short name that is all about these words is meant rather than a long one that has them too.
  const about = own.map((name) => {
    const words = name.filter((word) => !FILLERS.has(word));
    return words.length ? wanted.filter((word) => match(words, word) > 0).length / Math.max(words.length, wanted.length) : 0;
  });
  const isJust = own.some((name) => name.length === wanted.length && share === 1 && about.includes(1)); // it is called that and nothing else
  return (sum(fits) / wanted.length + 0.5 * Math.max(...about) + WEIGHTS[kind] + (often ? OFTEN : 0) + (isJust ? JUST : 0)) * share ** 2;
}

/** What people are after more often than the rest. */
const WEIGHTS: Record<Kind, number> = { mine: 0.06, answer: 0.15, symptom: 0.1, job: 0.05, part: 0.12, unit: 0, view: 0.25, model: 0, book: -0.3 };
const OFTEN = 0.25;
const JUST = 0.3;
