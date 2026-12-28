import { CAR, expect, openCar, test } from './site';

const PAGES = ['Engine', 'Inside', 'Books', 'Tune', 'Models'];

test('every page that this copy of the website has opens', async ({ page }) => {
  await openCar(page);
  for (const name of PAGES) {
    const link = page.getByRole('navigation', { name: 'Pages' }).getByRole('link', { name });
    if (!(await link.count())) continue; // the public website has no scan, no cabin and no books
    await link.click();
    await expect(link).toHaveAttribute('aria-current', 'page');
    await expect(page.getByRole('status')).toBeHidden({ timeout: 60_000 });
  }
});

test('addresses of the earlier website still lead somewhere', async ({ page }) => {
  await page.goto('car.html#plan=brakes');
  await expect(page).toHaveURL(`${CAR}/plans/brakes`);
  await page.goto('tune.html');
  await expect(page).toHaveURL(new RegExp(`${CAR}/tune`));
});

test.describe('on a phone', () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });

  test('the pages wait behind the name of the open one, and nothing is wider than the screen', async ({ page }) => {
    await openCar(page);
    const pages = page.getByRole('navigation', { name: 'Pages' });
    await expect(pages.getByRole('link', { name: 'Tune' })).toBeHidden();
    await pages.getByRole('link', { name: 'Car' }).click();
    await pages.getByRole('link', { name: 'Tune' }).click();
    await expect(page).toHaveURL(new RegExp(`${CAR}/tune`));
    for (const path of ['', '/plans', '/diagnose', '/compare', '/tune', '/models']) {
      await page.goto(CAR + path);
      await page.waitForTimeout(1500);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    }
  });
});
