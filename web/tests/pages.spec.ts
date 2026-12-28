import { CAR, expect, openCar, test } from './site';

const PAGES = ['Parts', 'Diagnose', 'Data', 'Tune-up', 'Models', 'My car'];

test('every page that this copy of the website has opens', async ({ page }) => {
  await openCar(page);
  for (const name of PAGES) {
    const link = page.getByRole('banner').getByRole('navigation', { name: 'Pages' }).getByRole('link', { name });
    if (!(await link.count())) continue; // the public website has nothing about the owner's car
    await link.click();
    await expect(link).toHaveAttribute('aria-current', 'page');
    await expect(page.getByRole('status')).toBeHidden({ timeout: 60_000 });
    const parts = await page.getByRole('navigation', { name, exact: true }).getByRole('link').all();
    for (const part of parts) {
      await part.click();
      await expect(part).toHaveAttribute('aria-current', 'page');
      await expect(page.getByRole('status')).toBeHidden({ timeout: 60_000 });
    }
  }
});

test('addresses of the earlier website still lead somewhere', async ({ page }) => {
  await page.goto('../car.html#plan=brakes');
  await expect(page).toHaveURL(`../${CAR}/plans/brakes`);
  await page.goto('../tune.html');
  await expect(page).toHaveURL(new RegExp(`${CAR}/tune`));
});

test('a page that only the owner has leads to the car elsewhere', async ({ page }) => {
  await openCar(page);
  const own = await page.getByRole('link', { name: 'My car' }).count();
  await page.goto(`${CAR}/compare`);
  if (own) await expect(page.getByRole('region', { name: "Comparison with Ford's car" })).toBeVisible({ timeout: 60_000 });
  else await expect(page).toHaveURL(new RegExp(`${CAR}/?$`), { timeout: 60_000 });
});

test.describe('on a phone', () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });

  test('the pages are at its foot, and nothing is wider than the screen', async ({ page }) => {
    await openCar(page);
    const pages = page.getByRole('navigation', { name: 'Pages' });
    await pages.getByRole('link', { name: 'Diagnose' }).click();
    await expect(page).toHaveURL(new RegExp(`${CAR}/diagnose`));
    await pages.getByRole('button', { name: 'More' }).click();
    await pages.getByRole('link', { name: 'Tune-up' }).click();
    await expect(page).toHaveURL(new RegExp(`${CAR}/tune`));
    for (const path of ['', '/plans', '/diagnose', '/data', '/tune', '/models']) {
      await page.goto(CAR + path);
      await page.waitForTimeout(1500);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    }
  });

  test('the tune-up keeps its own tabs', async ({ page }) => {
    await page.goto(`${CAR}/tune`);
    const tabs = page.getByRole('navigation', { name: 'Engine tuning' });
    await tabs.getByRole('link', { name: 'Mixture' }).click();
    await expect(page).toHaveURL(new RegExp(`${CAR}/tune/mixture`));
    await tabs.getByRole('link', { name: 'Steps' }).click();
    await expect(page.getByRole('heading', { name: 'Engine tune' })).toBeVisible();
  });

  test('a problem can be read on the whole screen', async ({ page }) => {
    await openCar(page);
    await page.goto(`${CAR}/diagnose/runs-hot`);
    const panel = page.getByRole('region', { name: 'Diagnosis' });
    const half = (await panel.boundingBox())!.height;
    await page.getByRole('button', { name: 'Read on the whole screen' }).click();
    expect((await panel.boundingBox())!.height).toBeGreaterThan(half * 1.4);
    await page.getByRole('button', { name: 'Show it on the car' }).click();
    expect((await panel.boundingBox())!.height).toBeCloseTo(half, 0);
  });
});
