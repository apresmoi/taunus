// GitHub Pages only hands out files. So every page of every car gets a file at its address, which is the
// app's own index.html each time, and 404.html is the same for the addresses within a page.

import type { Plugin } from 'vite';
import { pagesOf } from '../src/app/pages.ts';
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
      const addresses = listCars(web).flatMap((car) => pagesOf(car).flatMap(({ path, parts = [] }) => [path, ...parts].map((page) => [car.id, page].filter(Boolean).join('/'))));
      for (const fileName of [...addresses.map((address) => `${address}/index.html`), '404.html']) this.emitFile({ type: 'asset', fileName, source: app.source });
    },
  };
}
