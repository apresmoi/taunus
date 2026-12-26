import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';
import { cars } from './plugins/cars.ts';
import { staticPages } from './plugins/static-pages.ts';

// Another base, such as /taunus/ on GitHub Pages, is given on the command line: npm run build -- --base=/taunus/
export default defineConfig({
  plugins: [react(), cars(), staticPages()],
  // three.js alone is larger than Vite's default warning limit.
  build: { chunkSizeWarningLimit: 900 },
});
