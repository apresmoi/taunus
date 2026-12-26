// GitHub Pages only hands out files. So every address of the website gets one, which is the app's own index.html
// each time. 404.html is the same again, for the few addresses that are not known here.

import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import type { Plugin } from 'vite';
import { MOVED, pagesOf } from '../src/app/pages.ts';
import type { Car } from '../src/cars/types.ts';
import { listCars } from './cars.ts';

export function staticPages(): Plugin {
  let web = '';
  return {
    name: 'taunus:static-pages',
    apply: 'build',
    enforce: 'post',
    configResolved({ root }) {
      web = root;
    },
    generateBundle(_, bundle) {
      const app = bundle['index.html'];
      if (app?.type !== 'asset') throw new Error('The build has no index.html');
      const addresses = listCars(web).flatMap((car) => {
        const pages = pagesOf(car).flatMap(({ path, parts = [] }) => [path, ...parts]);
        return [...pages, ...within(web, car)].map((page) => [car.id, page].filter(Boolean).join('/'));
      });
      for (const fileName of [...addresses.map((address) => `${address}/index.html`), ...Object.keys(MOVED), '404.html']) {
        this.emitFile({ type: 'asset', fileName, source: app.source });
      }
    },
  };
}

type Listed = { id: string }[];

/** What has an address of its own within a page: a plan, a problem, a difference. */
function within(web: string, { id, has }: Car): string[] {
  const read = (file: string) => JSON.parse(readFileSync(join(web, 'public/cars', id, file), 'utf8'));
  const under = (address: string, listed: Listed) => listed.map((thing) => `${address}/${thing.id}`);
  const addresses: string[] = [];
  if (has.models) {
    const { plans, units }: { plans: Listed; units: { id: string; plan: string }[] } = read('models/apart.json');
    addresses.push(...under('plans', plans), ...units.map((unit) => `plans/${unit.plan}/${unit.id}`));
  }
  if (has.guide) {
    const { problems, findings }: Record<string, Listed> = read('guide/guide.json');
    addresses.push(...under('diagnose', problems), ...under('diagnose/seen', findings));
  }
  if (has.alignment) {
    const { lines, changes }: Record<string, Listed> = read('alignment/alignment.json');
    addresses.push(...under('compare', [...lines, ...changes]));
  }
  return addresses;
}
