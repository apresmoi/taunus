import { existsSync } from 'node:fs';
import { defineConfig, type Plugin } from 'vite';

const has = (file: string) => existsSync(`public/${file}`);

/** The pages, and the file that each cannot do without. Those of the owner are not in the public repository. */
const PAGES = {
  'car.html': 'models/models.json',
  'index.html': 'engine-bay.glb',
  'inside.html': 'car/inside.spz',
  'book.html': 'book/book.json',
  'manual.html': 'manual/manual.json',
  'owner.html': 'owner/manual.json',
  'tune.html': 'tuning/program.json',
};
const pages = Object.entries(PAGES).filter(([, file]) => has(file)).map(([page]) => page);
const missing = Object.keys(PAGES).filter((page) => !pages.includes(page));

/** Takes the links to missing pages off the menu, and lets the car take the first page's place. */
const withoutMissing: Plugin = {
  name: 'without-missing-pages',
  enforce: 'post',
  transformIndexHtml: (html) => missing.reduce((rest, page) => rest.replace(new RegExp(`\\s*<a href="./${page}">.*?</a>`), ''), html),
  generateBundle(_, bundle) {
    const car = bundle['car.html'];
    if (missing.includes('index.html') && car?.type === 'asset') this.emitFile({ type: 'asset', fileName: 'index.html', source: car.source });
  },
};

export default defineConfig({
  // Relative paths, so the build also works from a subfolder.
  base: './',
  define: { __HERE__: { books: has(PAGES['book.html']), photos: has('car/photos'), own: has('own/models.json') } },
  plugins: [withoutMissing],
  // three.js alone is larger than Vite's default warning limit.
  build: { chunkSizeWarningLimit: 900, rollupOptions: { input: pages } },
});
