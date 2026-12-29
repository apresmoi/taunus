// The languages of the website. It is built once for each: Argentine Spanish at its root, English under en/. The code has
// its texts in English, and t('Take off') says them in the language of the build. Their Spanish is in lang/es/app.json,
// and the build fails when one has none. The texts of the data come from files of their own (see data/json.ts).

import { createElement, Fragment, type ReactNode } from 'react';
import { LANG, WORDS } from 'virtual:words';

export { LANG };

/** What the browser needs to know about them. */
export const LOCALE = { es: 'es-AR', en: 'en-GB' }[LANG];

/** Where the files of the website are. Both languages have the same ones. */
export const FILES = import.meta.env.BASE_URL.replace(LANG === 'es' ? /$^/ : /en\/$/, '');

/** The address of a page in the other language. */
export function inOther({ pathname, search }: { pathname: string; search: string }): string {
  const path = pathname.replace(/^\/|\/$/g, '');
  return FILES + (LANG === 'es' ? 'en/' : '') + (path && `${path}/`) + search;
}

/**
 * A text in the language of the website. The words in braces are put into it: t('{n} parts', { n }). Where the same English
 * has to be said in two ways, one of them has a remark behind a bar, which nobody sees: t('Parts|the page').
 */
export function t(text: string, values?: Record<string, string | number>): string;
export function t(text: string, values: Record<string, ReactNode>): ReactNode;
export function t(text: string, values?: Record<string, ReactNode>): ReactNode {
  const said = WORDS[text] ?? text.split('|')[0];
  if (!values) return said;
  const pieces = said.split(/\{(\w+)\}/).map((piece, index) => (index % 2 ? values[piece] : piece));
  if (pieces.every((piece) => typeof piece === 'string' || typeof piece === 'number')) return pieces.join('');
  return pieces.map((piece, index) => createElement(Fragment, { key: index }, piece));
}

/** A number, with the point or comma of the language. */
export function figure(number: number, decimals = 0): string {
  return number.toLocaleString(LOCALE, { minimumFractionDigits: decimals, maximumFractionDigits: decimals, useGrouping: 'min2' });
}

/** Something with a name in the language of the website, and the one that it has in the other. */
export interface Named {
  name: string;
  other: string;
}

/** The same as it is written down, in the code and in the data: with its English and its Spanish name. */
export type Both<T> = Omit<T, 'other'> & { es: string };

export function localised<T extends Named>(things: Both<T>[]): T[] {
  return speak(things) as T[];
}

/** Data with names in both languages, however deep they are in it, with those of the website. Other texts may have their Spanish beside them, too: `source_es`. */
export function speak(data: unknown): unknown {
  if (Array.isArray(data)) return typeof data[0] === 'number' ? data : data.map(speak);
  if (!data || typeof data !== 'object' || Object.getPrototypeOf(data) !== Object.prototype) return data;
  const from = data as Record<string, unknown>;
  const thing: Record<string, unknown> = {};
  for (const key in from) thing[key] = speak((LANG === 'es' && from[`${key}_es`]) || from[key]);
  const { es, name } = from;
  if (typeof es !== 'string') return thing;
  delete thing.es;
  return Object.assign(thing, { name: LANG === 'es' ? es.charAt(0).toUpperCase() + es.slice(1) : name, other: LANG === 'es' ? name : es });
}

/** What the code knows something by, whatever the website calls it. */
export function english({ name, other }: Named): string {
  return LANG === 'en' ? name : other;
}

/** What a shop in Argentina calls something. */
export function inShops({ name, other }: Named): string {
  return LANG === 'es' ? name : other;
}

/** The name that goes beside another one: in English the Spanish one, which shops here know. In Spanish there is no need for one. */
export function beside(other: string | undefined): string | undefined {
  return LANG === 'es' ? undefined : other;
}
