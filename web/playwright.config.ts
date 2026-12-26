import { defineConfig } from '@playwright/test';

const address = process.env.SITE ?? 'http://127.0.0.1:4173/';

// Walks through the built website in Chrome, or through another one: SITE=https://apresmoi.github.io/taunus/ npm test
// The graphics card is needed for the 3D scenes.
export default defineConfig({
  testDir: 'tests',
  timeout: 90_000,
  workers: 1, // each has a 3D scene
  use: {
    baseURL: address,
    channel: 'chrome',
    viewport: { width: 1280, height: 800 },
    launchOptions: { args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] },
  },
  webServer: process.env.SITE ? undefined : { command: 'npx vite preview --port 4173 --strictPort --host 127.0.0.1', url: address, reuseExistingServer: true },
});
