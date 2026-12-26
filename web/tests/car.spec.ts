import { CAR, expect, openCar, test } from './site';

test('the whole car opens, lights up its systems and comes apart', async ({ page }) => {
  await openCar(page);
  await page.getByRole('button', { name: 'Open', exact: true }).click();
  await page.getByRole('button', { name: /^Hood/ }).click();
  await expect(page.getByRole('button', { name: /^Hood/ })).toHaveAttribute('aria-pressed', 'true');
  await page.keyboard.press('Escape');

  await page.getByRole('button', { name: 'Systems', exact: true }).click();
  await page.getByRole('button', { name: /^Brakes/ }).click();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'See through' })).toHaveAttribute('aria-pressed', 'true');
  await page.getByTitle('Take it away').click();
  await expect(page.getByRole('button', { name: 'See through' })).toHaveAttribute('aria-pressed', 'false');

  await openCar(page, '?part=body:hood');
  const card = page.getByRole('region', { name: 'About this part' });
  await card.getByRole('button', { name: 'Take off: Hood' }).click();
  await expect(page.getByText('Hood is off.')).toBeVisible();
  await page.getByRole('button', { name: 'Put it back' }).click();
  await expect(page.getByText('Hood is off.')).toBeHidden();
});

test('a click on the car says what is there, and the address keeps it', async ({ page }) => {
  await openCar(page);
  await page.waitForTimeout(1500); // the car has come to rest
  await page.mouse.click(600, 420);
  await expect(page).toHaveURL(/part=/);
  const name = await page.getByRole('region', { name: 'About this part' }).getByRole('heading', { level: 2 }).innerText();
  await page.reload();
  await expect(page.getByRole('heading', { level: 2, name })).toBeVisible({ timeout: 60_000 });
  await page.getByRole('button', { name: 'Close' }).click();
  await expect(page).not.toHaveURL(/part=/);
});

test('parts are found by their Spanish names', async ({ page }) => {
  await openCar(page);
  await page.getByLabel('Find a part or a hose').fill('servofreno');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { name: /Brake servo/ })).toBeVisible();
  await expect(page.getByRole('link', { name: 'MercadoLibre' })).toHaveAttribute('href', /mercadolibre\.com\.ar/);
});

test('the engine runs, and shows what each gear turns', async ({ page }) => {
  await openCar(page);
  await page.getByRole('button', { name: 'Run the engine' }).click();
  await expect(page.getByText('Compression')).toBeVisible();
  await page.getByRole('button', { name: '3', exact: true }).click();
  await expect(page.getByText(/The engine turns 1\.\d+ times/)).toBeVisible();
  await page.getByRole('button', { name: 'Stop' }).click();
  await expect(page.getByText(/The engine turns/)).toBeHidden();
});

test('floor plans lead from the sheet to a part and back', async ({ page }) => {
  await openCar(page, '/plans');
  await page.getByRole('button', { name: 'Engine', exact: true }).click();
  await expect(page).toHaveURL(`${CAR}/plans/engine`);
  await page.getByRole('button', { name: 'Pistons and rods' }).click();
  await page.getByRole('button', { name: 'Piston', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Piston, cylinder 1' })).toBeVisible();
  await page.getByRole('button', { name: 'Show it in the car' }).click();
  await expect(page).toHaveURL(/1983-gt-coupe\/\?part=engine/);
  await page.goBack();
  await page.goBack();
  await expect(page).toHaveURL(`${CAR}/plans/engine`);
  await page.getByRole('link', { name: 'Floor plans' }).first().click();
  await expect(page.getByText('Click a plan to open it.')).toBeVisible();
});

test('a diagnosis remembers what came out of the checks', async ({ page }) => {
  await openCar(page, '/diagnose/rough-idle');
  const first = page.getByRole('listitem').first();
  await first.getByRole('button').first().click();
  await page.getByRole('button', { name: /^Fine\./ }).click();
  await page.reload();
  await expect(page.getByRole('button', { name: 'Start over' })).toBeVisible({ timeout: 60_000 });
  await page.getByRole('button', { name: 'All problems' }).click();
  await expect(page.getByRole('searchbox', { name: 'Search the problems' })).toBeVisible();
});

test('the comparison shows what is not as Ford built it', async ({ page }) => {
  await openCar(page, '/compare');
  await page.getByRole('button', { name: 'The front bumper hangs crooked' }).click();
  await expect(page.getByRole('heading', { name: 'What it means' })).toBeVisible();
  await page.goBack();
  await page.getByRole('button', { name: /Not as Ford fitted it/ }).click();
  await page.getByRole('button', { name: /^Driveshaft in one piece/ }).first().click();
  await expect(page).toHaveURL(`${CAR}/compare/driveshaft`);
  await expect(page.getByText('Front propeller shaft', { exact: true })).toBeVisible({ timeout: 20_000 }); // on the car
});
