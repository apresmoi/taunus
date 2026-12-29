// Two cars beside each other, seen from the same place.

import { CAR, expect, openCar, test } from './site';

test('two versions stand side by side, and each can be changed', async ({ page }) => {
  await openCar(page, '/versus?with=ar-1981-ghia-saloon-4');
  const names = page.getByRole('main').getByRole('button', { name: /Change the model/ });
  await expect(names).toHaveCount(2, { timeout: 60_000 });
  await expect(names.first()).toContainText('Taunus GT SP5');
  await expect(names.last()).toContainText('Taunus Ghia');
  await expect(page.locator('[data-stage]')).toHaveCount(2);
  const differences = page.getByRole('table');
  await expect(differences.getByRole('row', { name: /Taunus Ghia/ })).toContainText('12.8 s');
  await names.last().click();
  await page.getByRole('button', { name: /^GXL/ }).click();
  await expect(page).toHaveURL(/with=ar-1974-gxl-saloon-4/);
  await expect(differences.getByRole('row', { name: /Taunus GXL/ })).toBeVisible({ timeout: 60_000 });
  await page.getByRole('button', { name: 'Swap sides' }).click();
  await expect(page).toHaveURL(/1974-gxl-saloon\/versus\?as=ar-1974-gxl-saloon-4.*with=ar-1983-gt-sp5-coupe/);
});

test('one over the other, with a curtain between them', async ({ page }) => {
  await openCar(page, '/versus');
  await page.getByRole('button', { name: 'One over the other' }).click();
  const curtain = page.getByRole('slider', { name: 'How much of each car to show' });
  await expect(curtain).toHaveAttribute('aria-valuenow', '50');
  await curtain.press('ArrowRight');
  await expect(curtain).toHaveAttribute('aria-valuenow', '52');
  // Whoever leaves finds the one car again.
  await page.getByRole('navigation').getByRole('link', { name: '3D car' }).first().click();
  await expect(page).toHaveURL(new RegExp(`${CAR}/?$`));
  await expect(page.locator('[data-stage]')).toHaveCount(1);
});
