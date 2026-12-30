import type { Page } from '@playwright/test';
import { CAR, expect, test } from './site';

// The other tests read the English website, which is in a folder of the Spanish one.
const SPANISH = `../${CAR}`;
const ENGLISH = /(?<!\p{L})(the|and|with|from|your|is|are|of|to|for|not|this|that|by|it)(?!\p{L})/iu;

/** Everything that can be read on a page, or that is said about it, whether it is unfolded or not. */
const textsOn = (page: Page) =>
  page.evaluate(() => {
    const texts = [document.title];
    const walk = document.createTreeWalker(document.querySelector('#app')!, NodeFilter.SHOW_TEXT);
    while (walk.nextNode()) texts.push(walk.currentNode.textContent!);
    for (const name of ['aria-label', 'title', 'alt', 'placeholder']) {
      for (const element of document.querySelectorAll(`[${name}]:not([lang])`)) texts.push(element.getAttribute(name)!);
    }
    return texts;
  });

test('the website greets in Argentine Spanish, and says every page in both languages', async ({ page }) => {
  await page.goto('../');
  await expect(page).toHaveURL(SPANISH);
  await expect(page.locator('html')).toHaveAttribute('lang', 'es-AR');
  await page.goto(`${SPANISH}/diagnose/runs-hot`);
  await expect(page.getByRole('heading', { name: 'Levanta temperatura' })).toBeVisible({ timeout: 60_000 });
  await page.getByRole('link', { name: 'This page in English' }).click();
  await expect(page).toHaveURL(`${CAR}/diagnose/runs-hot/`);
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(page.getByRole('heading', { name: 'Runs hot' })).toBeVisible({ timeout: 60_000 });
  await page.getByRole('link', { name: 'Esta página en castellano' }).click();
  await expect(page).toHaveURL(`${SPANISH}/diagnose/runs-hot/`);
});

test('an address without a file of its own keeps its language', async ({ page }) => {
  for (const [path, lang, says] of [[`${CAR}/run/workshop`, 'en', 'Running'], [`${SPANISH}/run/workshop`, 'es-AR', 'En marcha']]) {
    expect((await page.goto(path))!.status()).toBe(404);
    await expect(page.locator('html')).toHaveAttribute('lang', lang);
    await expect(page.getByRole('banner').getByRole('link', { name: says, exact: true })).toHaveAttribute('aria-current', 'page', { timeout: 60_000 });
  }
});

test('no English is left on the Spanish pages', async ({ page }) => {
  test.setTimeout(180_000);
  const left: string[] = [];
  for (const path of ['', '?part=water-pump', '?whole=distributor-housing', '/plans/engine', '/diagnose', '/diagnose/starter-slow', '/diagnose/battery-flat', '/diagnose/rough-idle', '/data', '/tune', '/tune/compression', '/tune/mixture', '/tune/tools', '/models']) {
    await page.goto(SPANISH + path);
    await expect(page.getByRole('banner')).toBeVisible({ timeout: 60_000 });
    await page.waitForTimeout(1500);
    left.push(...(await textsOn(page)).filter((text) => ENGLISH.test(text)).map((text) => `${path}: ${text}`));
  }
  expect(left).toEqual([]);
});

test('a search in Spanish finds what one means', async ({ page }) => {
  await page.goto(`${SPANISH}/data`);
  const field = page.getByRole('banner').getByRole('searchbox');
  const first = page.locator('section[aria-label] button[data-chosen]');
  for (const [words, found] of [
    ['torque tuercas de rueda', /^Torque de las tuercas de rueda.*75–102 Nm/],
    ['orden de encendido', /^Orden de encendido.*1–3–4–2/],
    ['no arranca', /arranca/],
    ['burro', /^Burro de arranque/],
    ['water pump', /^Bomba de agua/],
    ['levanta temperatura', /^Levanta temperatura/],
    ['tablero', /^Tablero/],
  ] as const) {
    await field.fill(words);
    await expect(first).toHaveText(found);
  }
});
