import { defineConfig } from '@playwright/test';

const address = process.env.SITE ?? 'http://127.0.0.1:4173/';

// Walks through the built website in Chrome, or through another one: SITE=https://apresmoi.github.io/taunus/ npm test
// The graphics card is needed for the 3D scenes.
export default defineConfig({
  testDir: 'tests',
  timeout: 90_000,
  expect: { timeout: 20_000 }, // while the car is being painted, a busy computer answers slowly
  workers: 1, // each has a 3D scene
  use: {
    baseURL: new URL('en/', address).href, // languages.spec.ts goes to the Spanish pages as well
    channel: 'chrome',
    viewport: { width: 1280, height: 800 },
    launchOptions: { args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] },
  },
  webServer: process.env.SITE ? undefined : { command: 'npx vite preview --port 4173 --strictPort --host 127.0.0.1', url: address, reuseExistingServer: true },
});
