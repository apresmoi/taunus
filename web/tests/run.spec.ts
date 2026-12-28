// The car while it runs. What the simulation behind it does is checked in sim.spec.ts.

import type { Page } from '@playwright/test';
import { CAR, expect, openCar, test } from './site';

/** What the figure beside the pedal says. */
async function revs(page: Page): Promise<number> {
  return Number((await page.getByText(/^[\d.,]+ rpm$/).innerText()).replace(/\D/g, ''));
}

async function start(page: Page) {
  await page.getByRole('button', { name: 'Start the engine' }).click();
  await expect(page.getByRole('button', { name: 'Switch the engine off' })).toBeVisible();
  await expect.poll(() => revs(page)).toBeGreaterThan(600);
}

test('a click starts the engine, the pedal makes it rev, and the key stops it', async ({ page }) => {
  await openCar(page);
  await page.getByRole('button', { name: 'Run the engine' }).click();
  await expect(page).toHaveURL(new RegExp(`${CAR}/run`));
  await start(page);
  const pedal = page.getByRole('slider', { name: 'Accelerator' });
  await pedal.focus();
  for (let i = 0; i < 6; i++) await page.keyboard.press('ArrowRight');
  await expect.poll(() => revs(page)).toBeGreaterThan(1800);
  await pedal.blur();
  await expect.poll(() => revs(page)).toBeLessThan(1000);
  await page.getByRole('button', { name: 'Switch the engine off' }).click();
  await expect.poll(() => revs(page)).toBe(0);
});

test('what is wrong with it changes how it runs, until it is mended', async ({ page }) => {
  await openCar(page, '/run/engine');
  await start(page);
  await page.getByRole('button', { name: 'Faults', exact: true }).click();
  await page.getByRole('switch', { name: 'A plug lead is off' }).click();
  await expect(page.getByRole('button', { name: 'Faults: 1' })).toBeVisible();
  await expect.poll(() => revs(page)).toBeLessThan(700);
  await page.getByRole('button', { name: 'Mend everything' }).click();
  await expect.poll(() => revs(page)).toBeGreaterThan(700);
});

test('each gear says how often the engine turns for one turn of the wheels', async ({ page }) => {
  await openCar(page, '/run/gearbox');
  await expect(page.getByText(/In neutral these gears turn/)).toBeVisible();
  await page.getByRole('button', { name: '3', exact: true }).click();
  await expect(page.getByText(/The engine turns 1\.37 times/)).toBeVisible();
  await expect.poll(() => revs(page), { timeout: 30_000 }).toBeGreaterThan(1200);
});

test('one can measure it, and look at its systems at work', async ({ page }) => {
  await openCar(page, '/run');
  await start(page);
  await page.getByRole('button', { name: 'Measure' }).click();
  const readings = page.getByRole('region', { name: 'Measuring' });
  await expect(readings.getByText(/^[1-6]\.\d bar$/)).toBeVisible();
  await expect(readings.getByText(/^1[34]\.\d V$/)).toBeVisible({ timeout: 30_000 });
  await page.getByRole('button', { name: 'Systems at work' }).click();
  await page.getByRole('button', { name: 'Cooling' }).click();
  await expect(page).toHaveURL(new RegExp(`${CAR}/run/water`));
});
