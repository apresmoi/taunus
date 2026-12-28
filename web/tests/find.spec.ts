import type { Page } from '@playwright/test';
import { CAR, expect, openCar, test } from './site';

const FIELD = 'Search for a part, a figure or a symptom';

/** What one types, and what has to come first. */
const ASKED: [words: string, first: RegExp][] = [
  ['wheel nut torque', /^Wheel nut torque.*75–102 Nm/],
  ['firing order', /^Firing order.*1–3–4–2/],
  ['cranks but wont start', /^Starter turns the engine, but it doesn't fire/],
  ['distribuidor', /^Distributor.*as a whole/],
  ['servofreno', /^Brake (booster|servo)/],
  ['dashboard', /^Dashboard/],
  ['132 hp', /^GT SP/],
];

const results = (page: Page) => page.locator('section[aria-label] button[data-chosen]');

test('one search finds figures, symptoms, parts, places and models', async ({ page }) => {
  await page.goto(`${CAR}/data`);
  const field = page.getByRole('searchbox', { name: FIELD });
  for (const [words, first] of ASKED) {
    await field.fill(words);
    await expect(results(page)).toHaveText(first);
  }
});

test('a part that was found is shown on the car, with its number and where to buy it', async ({ page }) => {
  await openCar(page);
  await page.keyboard.press('/');
  await page.keyboard.type('distribuidor');
  await expect(results(page)).toBeVisible();
  await page.keyboard.press('Enter');
  const card = page.getByRole('region', { name: 'About this part' });
  await expect(card.getByRole('heading', { name: 'Distributor' })).toBeVisible();
  await expect(card.getByText('81BR-12100-D').first()).toBeVisible();
  await card.getByText('Buy it').click();
  await expect(card.getByRole('link', { name: 'MercadoLibre' })).toHaveAttribute('href', /mercadolibre\.com\.ar/);
});

test('a figure that was found is marked among its neighbours, and leads to its part', async ({ page }) => {
  await page.goto(`${CAR}/data/head-bolts`);
  const card = page.locator('#head-bolts');
  await expect(card).toBeInViewport();
  await expect(card.getByRole('img')).toBeVisible();
  await card.getByRole('link', { name: 'Show in 3D' }).click();
  await expect(page.getByRole('region', { name: 'About this part' })).toBeVisible({ timeout: 60_000 });
});
