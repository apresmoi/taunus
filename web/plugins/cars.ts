// Tells the app which cars there are, and what there is to show of each. What is about the owner's own car, the photos
// and the scanned books are only on the owner's computer: anywhere else the app is built without them, and does not
// miss them.

import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Plugin } from 'vite';
import { type Car, CONTENTS, type Content, LENT } from '../src/cars/types.ts';
import type { Lang } from './words.ts';

const MODULE = 'virtual:cars';

/** `web` is the folder of the website. The cars are described in the folder beside it. The one that greets people comes first. */
export function listCars(web: string, lang: Lang): Car[] {
  const folder = join(web, '../cars');
  const read = (id: string, file: string) => (existsSync(join(folder, id, file)) ? JSON.parse(readFileSync(join(folder, id, file), 'utf8')) : null);
  const has = (id: string, what: Content) => existsSync(join(web, 'public/cars', id, CONTENTS[what]));
  return readdirSync(folder)
    .filter((id) => existsSync(join(folder, id, 'car.json')))
    .map((id) => {
      const { es, ...about } = read(id, 'car.json');
      if (lang === 'es') about.name = es;
      const there = Object.keys(CONTENTS).map((name) => {
        const what = name as Content;
        return [what, has(id, what) || Boolean(about.base && LENT.includes(what) && has(about.base, what))];
      });
      return { ...about, factory: read(id, 'mine/car.json')?.factory, id, has: Object.fromEntries(there) as Record<Content, boolean> };
    })
    .filter(({ has }) => has.models)
    .sort((one, other) => Number(other.first ?? false) - Number(one.first ?? false));
}

export function cars(lang: Lang): Plugin {
  let found: Car[] = [];
  return {
    name: 'taunus:cars',
    configResolved({ root }) {
      found = listCars(root, lang);
    },
    resolveId: (id) => (id === MODULE ? `\0${MODULE}` : undefined),
    load: (id) => (id === `\0${MODULE}` ? `export const cars = ${JSON.stringify(found)};` : undefined),
  };
}
