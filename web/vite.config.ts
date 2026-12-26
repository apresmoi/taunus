import { existsSync } from 'node:fs';
import { defineConfig } from 'vite';

export default defineConfig({
  // Relative paths, so the build also works from a subfolder.
  base: './',
  // three.js alone is larger than Vite's default warning limit.
  build: {
    chunkSizeWarningLimit: 900,
    rollupOptions: { input: ['index.html', 'inside.html', 'book.html', 'manual.html', 'owner.html', 'tune.html', ...(existsSync('public/models/models.json') ? ['car.html'] : [])] },
  },
});
