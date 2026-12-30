import { test as base, expect, type Page } from '@playwright/test';

export { expect };

/** Its address, seen from the front door of the website, wherever that is. */
export const CAR = '1983-gt-coupe';

/** Every test fails when the page reports an error. */
export const test = base.extend<{ errors: string[] }>({
  errors: [
    async ({ page }, use) => {
      const errors: string[] = [];
      // An address without a file of its own gets the website all the same, but as a 404.
      const lost = new Set<string>();
      page.on('response', (response) => response.status() === 404 && response.request().isNavigationRequest() && lost.add(response.url()));
      page.on('pageerror', (error) => errors.push(error.message));
      page.on('console', (message) => message.type() === 'error' && !lost.has(message.location().url) && errors.push(message.text()));
      await use(errors);
      expect(errors).toEqual([]);
    },
    { auto: true },
  ],
});

/** Opens an address of the car page, and waits for the car. */
export async function openCar(page: Page, path = '') {
  await page.goto(CAR + path);
  await expect(page.getByRole('searchbox', { name: 'Search for a part, a figure or a symptom' })).toBeVisible({ timeout: 60_000 });
}
