// Another car comes, and the page stands still: nothing around it moves, not even for a single picture.

import type { Page } from '@playwright/test';
import { CAR, expect, test } from './site';

/** Versions with short and long names, few and many paints, on all bodies. */
const OTHERS = [/^GXL 1974/, /^Ghia S/, /^Taunus TC coupé/, /^GT SP5 1983/];

/** What has its place on each page, whichever car that is about. */
const PAGES: [path: string, frame: string[]][] = [
  ['', ['[data-tools] > div:first-child > div', '[data-tools] a', '[data-tools] > div:last-child button']],
  ['/models', ['main div:has(> h1) > button', 'main aside', 'main aside + div', 'main aside + div a']],
  ['/versus', ['main table', 'main th', '[data-tools] > div:last-child button']],
  ['/diagnose', ['main section', 'main input', 'main section button']],
  ['/data', ['main input', 'main select', 'main nav button', '#group-often button']],
  ['/tune', ['main', 'main h1', 'main section', 'main a']],
  ['/run', ['[data-tools] > div:last-child button']],
];

interface Moved {
  what: string;
  by: number[];
}

/** Notes at every picture where these things are, and which of them are elsewhere than at the beginning. */
async function watch(page: Page, frame: string[]) {
  await page.evaluate((frame) => {
    const look = () => {
      const all = new Map<string, DOMRect>();
      const add = (name: string, element: Element) => !element.closest('[class*=choices]') && element.checkVisibility({ visibilityProperty: true }) && all.set(name, element.getBoundingClientRect());
      // In the bar at the top there is always as much, and only one of the names changes.
      document.querySelectorAll('header, header button, header nav a, header input').forEach((element, i) => add(`bar ${i}`, element));
      for (const one of frame) {
        document.querySelectorAll<HTMLElement>(one).forEach((element, i) => add(`${one} ${element.matches('a, button, th') ? element.innerText.split('\n')[0] : i}`, element));
      }
      return all;
    };
    const before = look();
    const moved: Record<string, Moved> = {};
    Object.assign(window, { moved, watching: before.size });
    const step = () => {
      for (const [what, now] of look()) {
        const from = before.get(what);
        if (!from) continue;
        const by = [now.x - from.x, now.y - from.y, now.width - from.width, now.height - from.height].map(Math.round);
        if (by.some((one) => one !== 0)) moved[what] ??= { what, by };
      }
      requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }, frame);
}

for (const width of [1280, 900]) {
  for (const [path, frame] of PAGES) {
    test(`nothing jumps on ${CAR}${path} in a window of ${width} pixels when the car changes`, async ({ page }) => {
      await page.setViewportSize({ width, height: 800 });
      await page.goto(CAR + path);
      const name = page.getByRole('banner').getByRole('button', { name: /Change the model/ });
      await expect(name).toBeVisible({ timeout: 60_000 });
      if (path === '/models') await expect(page).toHaveURL(/as=/);
      if (path === '/versus') await expect(page).toHaveURL(/with=/);
      await page.waitForTimeout(1500); // until everything has come that comes by itself
      await watch(page, frame);
      expect(await page.evaluate(() => (window as unknown as { watching: number }).watching)).toBeGreaterThan(8);
      for (const other of OTHERS) {
        const before = await name.getAttribute('aria-label');
        await name.click();
        await page.getByRole('banner').getByRole('link', { name: other }).click();
        await expect(name).not.toHaveAttribute('aria-label', before!, { timeout: 60_000 });
        await page.waitForTimeout(400);
        const moved = await page.evaluate(() => Object.values((window as unknown as { moved: Record<string, Moved> }).moved));
        expect(moved.map(({ what, by }) => `${what} by ${by.join(', ')}`)).toEqual([]);
      }
    });
  }
}

test('the road stands still under a car that changes', async ({ page }) => {
  await page.goto(`${CAR}/run`);
  await expect(page.getByRole('group', { name: 'Speed, gear and revs' })).toBeVisible({ timeout: 60_000 });
  await page.waitForTimeout(2000);
  // How much the landscape beside the road differs from the picture before
  await page.evaluate(() => {
    const canvas = document.querySelector<HTMLCanvasElement>('canvas[role=img]')!;
    const small = Object.assign(document.createElement('canvas'), { width: 64, height: 36 });
    const context = small.getContext('2d', { willReadFrequently: true })!;
    const seen = { brightness: 0, change: 0 };
    Object.assign(window, { seen });
    let before: Uint8ClampedArray | null = null;
    const step = () => {
      requestAnimationFrame(step); // which comes after the car has been drawn
      context.drawImage(canvas, 0, canvas.height * 0.15, canvas.width / 4, canvas.height / 3, 0, 0, 64, 36);
      const now = context.getImageData(0, 0, 64, 36).data;
      const mean = (of: (i: number) => number) => now.reduce((sum, _, i) => sum + of(i), 0) / now.length;
      seen.brightness = mean((i) => now[i]);
      if (before) seen.change = Math.max(seen.change, mean((i) => Math.abs(now[i] - before![i])));
      before = now;
    };
    requestAnimationFrame(step);
  });
  for (const other of [/^GXL 1974/, /^Ghia S/]) {
    await page.getByRole('banner').getByRole('button', { name: /Change the model/ }).click();
    await page.getByRole('banner').getByRole('link', { name: other }).click();
    await page.waitForTimeout(1500);
  }
  const { brightness, change } = await page.evaluate(() => (window as unknown as { seen: { brightness: number; change: number } }).seen);
  expect(brightness).toBeGreaterThan(60);
  expect(change).toBeLessThan(1.5); // of 255. A camera that hops by a hand's breadth makes it 13, and a wind that begins anew 2.
});

test('the other one of two stays when the first changes', async ({ page }) => {
  await page.goto(`${CAR}/versus`);
  const names = page.getByRole('main').getByRole('button', { name: /Change the model/ });
  await expect(names).toHaveCount(2, { timeout: 60_000 });
  const second = await names.last().innerText();
  await names.first().click();
  await page.getByRole('main').getByRole('button', { name: /^Ghia S/ }).click();
  await expect(names.first()).toContainText('Ghia S', { timeout: 60_000 });
  expect(await names.last().innerText()).toBe(second);
});

test('whoever changes their mind gets the last one, and nothing fails', async ({ page }) => {
  await page.goto(CAR);
  const name = page.getByRole('banner').getByRole('button', { name: /Change the model/ });
  await expect(page.locator('[data-stage]')).toBeVisible({ timeout: 60_000 });
  for (const other of [/^GXL 1974/, /^Taunus TC coupé/, /^Ghia S/]) {
    await name.click();
    await page.getByRole('banner').getByRole('link', { name: other }).click();
  }
  await expect(name).toHaveAccessibleName(/^Taunus Ghia S/, { timeout: 60_000 });
  await page.waitForTimeout(1500); // until those before are gone
  await expect(page.locator('[data-stage]')).toHaveCount(1);
});

test('the figures stay where one was reading when the car changes', async ({ page }) => {
  await page.goto(`${CAR}/data/nuts`);
  await expect(page.locator('#nuts')).toContainText('75–102 Nm');
  const last = page.locator('main section').last();
  await last.scrollIntoViewIfNeeded();
  const before = (await last.boundingBox())!.y;
  const name = page.getByRole('banner').getByRole('button', { name: /Change the model/ });
  await name.click();
  await page.getByRole('banner').getByRole('link', { name: /^GXL 1974/ }).click();
  await expect(page.locator('#nuts')).toContainText('49–69 Nm');
  await expect(name).toContainText('GXL');
  expect(Math.abs((await last.boundingBox())!.y - before)).toBeLessThan(20);
});

test('every page names the version that was chosen', async ({ page }) => {
  await page.goto(`${CAR}/tune`);
  const name = page.getByRole('banner').getByRole('button', { name: /Change the model/ });
  await name.click();
  await page.getByRole('banner').getByRole('link', { name: /^Ghia S/ }).click();
  await expect(name).toHaveAccessibleName(/^Taunus Ghia S, 1982–84/);
  // Within the page the address doesn't say it again.
  await page.getByRole('navigation', { name: 'Engine tuning' }).getByRole('link', { name: 'Steps' }).click();
  await expect(page).toHaveURL(/tune\/steps/);
  await expect(name).toHaveAccessibleName(/^Taunus Ghia S, 1982–84/);
  await page.getByRole('banner').getByRole('link', { name: 'Data' }).click();
  await expect(name).toHaveAccessibleName(/^Taunus Ghia S, 1982–84/);
});
