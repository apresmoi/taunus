// Ford model lines, as tools/family.py prepared it.

import type { Car } from '../cars/types';
import { FILES, LANG, t } from '../lang';
import { loadTexts } from './json';
import { readable } from './readable';
import { loadOwn, MINE, type OwnTaunus, paintOf, useOwn } from './own-taunus';

export interface Version {
  id: string;
  /** The group that it is listed in. */
  group: string;
  name: string;
  /** Where it was sold, if that isn't Argentina. */
  market?: string;
  years: string;
  start: number;
  end: number;
  sources?: string[];
  reference?: string;
  gears?: string[];
  built?: number;
  engine: string;
  /** What to know it by. */
  signs: string;
  /** Its 3D body, and which version of that. Without it nobody has modelled it yet. */
  car?: string;
  version?: string;
  /** Whether that is the body of a sister, so that lamps, badges or trim differ a little. */
  like?: true;
  /** The paints that it came in, by their ids, and which to show first. */
  colours: string[];
  first: string | null;
  /** The colour of its stripes on each paint. */
  stripes?: Record<string, string>;
}

export interface Colour {
  /** On the plate of the car, if that is known. */
  code: string | null;
  name: string;
  /** What that means. */
  en: string;
  /** As in CSS, and that of a second paint on the same car. */
  hex: string;
  second?: string;
  kind: 'solid' | 'metallic';
  from: number;
  to: number;
  /** Whether the tone is only estimated from its name. */
  guessed?: true;
}

/** What a surface of the cabin is covered with. */
export interface TrimLook {
  cover: 'vinyl' | 'cloth' | 'leather' | 'plastic' | 'rubber' | 'carpet';
  /** As in CSS. */
  color: string;
  /** The pattern or the seams that it has, by the name in viewer/look/weaves.ts, and the colours of that, if it has several. */
  cloth?: string;
  inks?: string[];
}

/** An upholstery that Ford sold. */
export interface Trim {
  /** On the plate of the car. */
  code: string;
  name: string;
  /** What that means. */
  en: string;
  years: string;
  /** The codes of the paints that it is shown with, unless another one is chosen. */
  paints: string[];
  /** The version of the same body whose seats it has, if they were cut otherwise than its own. */
  seats?: string;
  /** By the names that the materials have in the models of the cabins. */
  looks: Record<string, TrimLook>;
}

/** The side of a car as outlines: areas of glass, tyres and so on, and stripes by their colours. */
export interface Drawing {
  size: [wide: number, high: number];
  areas: Record<string, string>;
}

export interface Family {
  lines: { id: string; name: string; years: string; text: string; text_es: string }[];
  groups: { id: string; line: string; body: string; title: string; text: string }[];
  versions: Version[];
  colours: Record<string, Colour>;
  /** By the car and its version, as "1975-gt-coupe/gt". */
  drawings: Record<string, Drawing>;
  /** The same. */
  trims: Record<string, Trim[]>;
}

let loading: Promise<Family> | null = null;

/** The same for every car. */
export function loadFamily(): Promise<Family> {
  loading ??= readable(Promise.all([loadTexts<Family>(`${FILES}family.json`), loadOwn()]).then(([family, own]) => {
    // The visitor's own paint is among the others, so that everything that names a paint can name it.
    const add = (mine: OwnTaunus | null) => {
      if (mine) family.colours[MINE] = paintOf(mine, family);
    };
    add(own);
    useOwn.subscribe((state) => add(state.own));
    return family;
  }));
  loading.catch(() => (loading = null));
  return loading;
}

/** A version in one of its paints. */
export interface Sold {
  version: Version;
  /** The id of the paint. */
  colour: string;
  /** Its upholstery, if another one was chosen than goes with the paint. */
  trim?: Trim;
}

/** The upholstery of a version, or the one that goes with its paint. */
export function trimOf({ trims, colours }: Family, { version, colour, trim }: Sold): Trim | null {
  const all = trimsOf(trims, version);
  const code = colours[colour]?.code?.split(/[ (]/)[0];
  return trim ?? all.find(({ paints }) => code && paints.includes(code)) ?? all[0] ?? null;
}

export function trimsOf(trims: Family['trims'], { car, version }: Version): Trim[] {
  return trims[`${car}/${version}`] ?? [];
}

/** What the address of a car asks for, or else how it is shown first. Null for the one that greets people, in its own black. */
export function soldAs({ versions, colours, trims }: Family, { id, first }: Car, asked: URLSearchParams): Sold | null {
  const own = versions.filter(({ car }) => car === id);
  const version = own.find((one) => one.id === asked.get('as')) ?? (first ? null : own[0]);
  if (!version) return null;
  const trim = trimsOf(trims, version).find(({ code }) => code === asked.get('trim'));
  if (asked.get('colour') === MINE && colours[MINE]) return { version, colour: MINE, trim };
  const colour = version.colours.find((one) => one === asked.get('colour')) ?? version.first ?? version.colours[0];
  return { version, colour, trim };
}

/** The address of a version in 3D, in one of its paints. */
export function addressOf(sold: Sold): string {
  return `/${sold.version.car}?${new URLSearchParams(askFor(sold))}`;
}

/** What an address has to say for a version to be shown like that. */
export function askFor({ version, colour, trim }: Sold): Record<string, string> {
  return { as: version.id, colour, ...(trim && { trim: trim.code }) };
}

/** "Gris Albatros (7A)" */
export function nameOf({ name, code }: Colour): string {
  return code ? `${name} (${code.replace(' (', ', ').replace(')', '')})` : name;
}

/** "Albatross grey, metallic" */
export function meaningOf({ name, en: meaning, kind, guessed }: Colour): string {
  const known = LANG === 'es' && meaning.toLowerCase() === name.toLowerCase(); // Ford Argentina's own names
  return [!known && meaning, kind === 'metallic' && !/metallic|metalizad/i.test(meaning) && t('metallic'), guessed && t('tone estimated')].filter(Boolean).join(', ');
}

export function lineOf(family: Family, version: Version) {
  const group = family.groups.find(({ id }) => id === version.group)!;
  return family.lines.find(({ id }) => id === group.line)!;
}

export function fullName(family: Family, version: Version) {
  const line = lineOf(family, version);
  return version.name.includes(line.name) ? version.name : `${line.name} ${version.name}`;
}
