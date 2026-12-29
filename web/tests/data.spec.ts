import { CAR, expect, test } from './site';

test('the first result gives the workshop figure in either language', async ({ page }) => {
  await page.goto(CAR + '/data');
  const field = page.locator('main input');
  const first = page.locator('main section button').first();
  for (const [query, expected] of [
    ['bujias', /0[.,]81–0[.,]91 mm/],
    ['bujais', /0[.,]81–0[.,]91 mm/],
    ['spark plug', /0[.,]81–0[.,]91 mm/],
    ['0,81', /0[.,]81–0[.,]91 mm/],
    ['13 mm', /13 mm/],
    ['¿Cuánta agua lleva?', /8[.,]6 L/],
    ['aceite', /4[.,]3 L/],
    ['torque tapa', /68–81 Nm → 113–122 Nm/],
  ] as const) {
    await field.fill(query);
    await expect(first).toHaveText(expected);
  }
  await field.press('Enter');
  await expect(page.locator('#head-bolts svg')).toBeVisible();
  await page.goBack();
  await expect(page.locator('#head-bolts')).toHaveCount(0);
  await field.press('Escape');
  await expect(field).toHaveValue('');
});

test('the selected engine, years and gearbox decide which values are shown', async ({ page }) => {
  await page.goto(CAR + '/data');
  const version = page.locator('main select').first();
  const often = page.locator('#group-often');
  await expect(often).toContainText('75–102 Nm');
  await expect(often).toContainText('14°');
  await version.selectOption('ar-1974-l-saloon-4');
  await expect(often).toContainText('49–69 Nm');
  await expect(often).toContainText(/8[.,]4 L/);
  await expect(often).toContainText('10 ± 2°');
  await version.selectOption('ar-1981-ghia-saloon-4');
  await page.locator('main select').last().selectOption('automatic');
  await expect(often).toContainText('16°');
  await expect(often).not.toContainText('12°');
  await page.setViewportSize({ width: 390, height: 844 });
  await often.getByText(/68–81 Nm/).click();
  await expect(often.locator('#head-bolts')).toBeInViewport();
});

test('the search shortcut, keyboard and alternate values work on a direct link', async ({ page }) => {
  await page.goto(CAR + '/data/nuts?as=ar-1979-gt-sp-coupe');
  const detail = page.locator('#nuts');
  await expect(detail.getByText(/49–69 Nm/)).toBeVisible();
  await expect(detail.getByText(/75–102 Nm/)).toBeHidden();
  await detail.locator('summary').click();
  await expect(detail.getByText(/75–102 Nm/)).toBeVisible();
  await page.keyboard.press('/');
  const field = page.locator('main input');
  await expect(field).toBeFocused();
  await field.fill('bujias');
  await field.press('ArrowDown');
  await expect(page.locator('main section button').nth(1)).toHaveAttribute('data-active', 'true');
  await field.press('ArrowUp');
  await field.press('Enter');
  await expect(page.locator('#spark-plugs')).toContainText('R-AGF-22');
  await field.fill('zzzzzz');
  await page.locator('main button').last().click();
  await expect(page.locator('header input')).toBeFocused();
});
