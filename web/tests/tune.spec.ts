import { CAR, expect, test } from './site';

test('the tune-up overview follows the tool list, safety stops and saved checks', async ({ page }) => {
  await page.goto(`${CAR}/tune/`);
  const main = page.getByRole('main');
  const home = page.getByRole('navigation', { name: 'Engine tuning' }).getByRole('link', { name: 'Home' });
  const stages = main.getByRole('listitem');
  await expect(stages).toHaveCount(8);
  await expect(main.locator('img')).toHaveCount(9);
  await expect.poll(() => main.locator('img').evaluateAll((images) =>
    images.every((image) => image instanceof HTMLImageElement && image.naturalWidth > 0))).toBe(true);
  const meter = main.getByRole('checkbox', { name: /Digital multimeter/ });
  await meter.check();
  await main.getByRole('link', { name: 'Start', exact: true }).click();
  await expect(page).toHaveURL(/\/tune\/fuel-safety\/?$/);
  await page.getByRole('button', { name: 'Cracked, wet or smells of fuel' }).click();
  await home.click();
  await expect(main.getByText('Clear the safety stop first.')).toBeVisible();
  await main.getByRole('link', { name: /Continue with step 1:/ }).click();
  await page.getByRole('button', { name: 'Sound and dry' }).click();
  await page.getByRole('button', { name: 'Good', exact: true }).click();
  await home.click();
  await page.goto(`${CAR}/tune/`);
  await expect(meter).toBeChecked();
  await expect(main.getByRole('link', { name: /Continue with step 2:/ })).toBeVisible();
  await expect(main.getByText('Clear the safety stop first.')).toHaveCount(0);
  await stages.first().getByRole('link').click();
  await expect(page).toHaveURL(/\/tune\/preflight\/?$/);
});
