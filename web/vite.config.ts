import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';
import { cars } from './plugins/cars.ts';
import { marks } from './plugins/marks.ts';
import { staticPages } from './plugins/static-pages.ts';
import { tables } from './plugins/tables.ts';
import { words } from './plugins/words.ts';

// The website is built once for each language: Argentine Spanish, and with --mode en English into the folder en beside it.
// BASE is where it will stand, such as /taunus/ on GitHub Pages.
export default defineConfig(({ mode }) => {
  const lang = mode === 'en' ? 'en' : 'es';
  return {
    base: process.env.BASE ?? '/',
    plugins: [react(), words(lang), cars(lang), marks(), staticPages(lang), tables('page')],
    worker: { plugins: () => [tables('thread')] },
    // three.js alone is larger than Vite's default warning limit.
    build: { chunkSizeWarningLimit: 900 },
  };
});
