// With which words to look for a part in shops and on the web, and the sizes of what is sold by them. They come
// from cars/<id>/search, through tools/search.py.

import { fileOf, perCar } from '../cars/car';
import { inShops, type Named } from '../lang';
import { loadTexts } from './json';

export interface Size {
  mm: number;
  sure: 'measured' | 'book' | 'usual' | 'guess';
  how: string;
}

/** What is sold by its size, such as a hose. */
export interface Sizes {
  what: string;
  carries?: string;
  inside?: Size;
  outside?: Size;
  length?: Size;
  ends?: string;
  /** What to say at the counter. */
  ask?: string;
  compare?: string;
}

export interface SearchEntry {
  /** What it is called in cars/<id>/search, for remarks about it. */
  key?: string;
  /** Searches in the words of Argentine sellers, the most exact first, and others for what is found abroad. */
  shops: string[];
  web?: string[];
  numbers?: { number: string; page?: number; fig?: string }[];
  compare?: string;
  size?: Sizes;
}

export interface SearchWords {
  entries: SearchEntry[];
  /** Which entry each part has. */
  parts: Record<string, number>;
}

export const loadSearchWords = perCar(async (car): Promise<SearchWords> => (car.has.search ? loadTexts(fileOf(car, 'search/search.json')) : { entries: [], parts: {} }), { isShared: true });

/** `node` is the part's in the 3D models, if it has one. A part without words is searched by its Spanish name. */
export function wordsFor({ entries, parts }: SearchWords, { group, node, id, ...named }: { group?: string; node?: string; id: string } & Named): SearchEntry {
  const known = [`${group}:${node}`, node, id].find((name) => name && name in parts);
  return known ? entries[parts[known]] : { shops: [`${inShops(named).split(/[,(]/)[0].trim()} Ford Taunus`] };
}
