// Tells the app which cars there are, and what there is to show of each. The owner's photos and the scanned
// books are only on the owner's computer: anywhere else the app is built without them, and does not miss them.

import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Plugin } from 'vite';
import { type Car, CONTENTS, type Content } from '../src/cars/types.ts';

const MODULE = 'virtual:cars';

/** `web` is the folder of the website. The cars are described in the folder beside it. The owner's comes first. */
export function listCars(web: string): Car[] {
  const folder = join(web, '../cars');
  return readdirSync(folder)
    .filter((id) => existsSync(join(folder, id, 'car.json')))
    .map((id) => {
      const about = JSON.parse(readFileSync(join(folder, id, 'car.json'), 'utf8'));
      const has = Object.fromEntries(Object.entries(CONTENTS).map(([what, file]) => [what, existsSync(join(web, 'public/cars', id, file))]));
      return { ...about, id, has: has as Record<Content, boolean> };
    })
    .filter(({ has }) => has.models)
    .sort((one, other) => Number(other.mine ?? false) - Number(one.mine ?? false));
}

export function cars(): Plugin {
  let found: Car[] = [];
  return {
    name: 'taunus:cars',
    configResolved({ root }) {
      found = listCars(root);
    },
    resolveId: (id) => (id === MODULE ? `\0${MODULE}` : undefined),
    load: (id) => (id === `\0${MODULE}` ? `export const cars = ${JSON.stringify(found)};` : undefined),
  };
}
