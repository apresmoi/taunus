import { CAR, expect, openCar, test } from './site';

test('a sister of the car opens in 3D, in the colours that Ford sold', async ({ page }) => {
  await page.goto(`${CAR}/models`);
  await expect(page.getByRole('heading', { name: /Taunus GT SP5/ })).toBeVisible();
  await page.getByRole('button', { name: 'GT 1975–80', exact: true }).click();
  await expect(page).toHaveURL(/1975-gt-coupe\/models\?as=ar-1975-gt-coupe/);
  await expect(page.getByText('Naranja Estival (L)')).toBeVisible({ timeout: 60_000 });
  await page.getByRole('link', { name: 'Look at it' }).click();
  await page.getByRole('button', { name: 'Colours' }).click();
  await page.getByRole('group', { name: 'Colours of the GT', exact: true }).getByRole('button', { name: /^Verde Jungla/ }).click();
  await expect(page).toHaveURL(/colour=ar-N-1974/);
  await page.keyboard.press('Escape');
  await page.getByRole('button', { name: 'Open', exact: true }).click();
  await page.getByRole('button', { name: /^Hood/ }).click();
  await page.keyboard.press('Escape');
  // The version and the paint stay from page to page.
  await page.getByRole('banner').getByRole('link', { name: 'Diagnose' }).click();
  await expect(page).toHaveURL(/1975-gt-coupe\/diagnose\?as=ar-1975-gt-coupe&colour=ar-N-1974/);
  await expect(page.getByRole('button', { name: /^Taunus GT, 1975–80/ })).toBeVisible();
});

test('a visitor’s own Taunus greets them the next time', async ({ page }) => {
  await page.goto(`${CAR}/models`);
  const own = page.getByRole('button', { name: 'This is mine' });
  await page.getByRole('button', { name: 'L 1981–84', exact: true }).click();
  await page.getByRole('heading', { name: /Taunus L/ }).waitFor();
  test.skip(!(await own.count()), 'On the owner’s computer that is known.');
  await own.click();
  await page.waitForTimeout(500); // until it is kept
  await page.goto('./');
  await expect(page).toHaveURL(/1981-ghia-saloon\?as=ar-1981-l-saloon-4/);
});

test('the car shows how it left the factory', async ({ page }) => {
  await openCar(page);
  await page.getByRole('button', { name: 'Colours' }).click();
  await page.getByRole('group', { name: 'Colours of the GT SP5' }).getByRole('button', { name: /^Gris Albatros/ }).click();
  await page.keyboard.press('Escape');
  await expect(page.getByText('GT SP5, 1983')).toBeVisible();
  await page.getByRole('button', { name: /^Back to (yours|black)/ }).click();
  await expect(page.getByText('GT SP5, 1983', { exact: true })).toBeHidden();
  await expect(page).not.toHaveURL(/as=/);
});

test('nothing is drawn while nothing moves', async ({ page }) => {
  await page.addInitScript(() => {
    const drawn = { count: 0 };
    Object.assign(window, { drawn });
    const { drawElements } = WebGL2RenderingContext.prototype;
    WebGL2RenderingContext.prototype.drawElements = function (...what) {
      drawn.count++;
      drawElements.apply(this, what);
    };
  });
  const drawnBy = () => page.evaluate(() => (window as unknown as { drawn: { count: number } }).drawn.count);
  await openCar(page);
  // Until everything has loaded and the light has settled
  let before = -1;
  await expect.poll(async () => {
    const now = await drawnBy();
    const isStill = now === before;
    before = now;
    return isStill;
  }, { intervals: [2000], timeout: 40_000 }).toBe(true);
  expect(before).toBeGreaterThan(0);
  await page.mouse.move(600, 420);
  await page.mouse.wheel(0, -200);
  await page.waitForTimeout(300);
  expect(await drawnBy()).toBeGreaterThan(before);
});

test('the name at the top left changes the model, and the page stays', async ({ page }) => {
  await openCar(page);
  await page.goto(`${CAR}/diagnose`);
  const name = page.getByRole('button', { name: /Change the model/ });
  await name.click();
  await page.getByRole('link', { name: /^Ghia 1981/ }).click();
  await expect(page).toHaveURL(/1981-ghia-saloon\/diagnose\?as=ar-1981-ghia-saloon-4/);
  await expect(name).toContainText('Ghia');
  await name.click();
  await page.getByRole('link', { name: /^(GT SP5, black|My car Taunus)/ }).click();
  await expect(page).toHaveURL(new RegExp(`${CAR}/diagnose$`));
});

test('each version has the cabin that Ford fitted, in the upholsteries that it came in', async ({ page }) => {
  await page.goto('1975-gt-coupe?as=ar-1975-gt-coupe&colour=ar-L-1974');
  await expect(page.getByText('Upholstery: Tostado (C6)')).toBeVisible({ timeout: 60_000 }); // which goes with that paint
  await page.getByRole('button', { name: 'Colours' }).click();
  await page.getByRole('group', { name: 'Upholstery' }).getByRole('button', { name: /^Azul \(C1\)/ }).click();
  await expect(page).toHaveURL(/trim=C1/);
  await page.keyboard.press('Escape');
  await expect(page.getByText('Upholstery: Azul (C1)')).toBeVisible();
  // A part that only another version has leads to that one.
  await page.goto('1975-gt-coupe?as=ar-1975-gt-coupe&part=inside:steering-wheel-sp79');
  await expect(page).toHaveURL(/as=ar-1979-gt-sp-coupe/, { timeout: 60_000 });
  await expect(page.getByRole('heading', { name: /^Steering wheel/ })).toBeVisible();
});

test('each version has its own engine bay and gearbox', async ({ page }) => {
  // The early cars breathe through an oil bath beside the engine.
  await page.goto('1975-gt-coupe?as=ar-1975-gt-coupe&part=accessories:air-filter-housing-bath');
  await expect(page.getByRole('heading', { name: 'Oil bath sump' })).toBeVisible({ timeout: 60_000 });
  await page.goto('1975-gt-coupe/run/gearbox?as=ar-1975-gt-coupe');
  await expect(page.getByRole('button', { name: '4', exact: true })).toBeVisible({ timeout: 60_000 });
  await expect(page.getByRole('button', { name: '5', exact: true })).toBeHidden();
});

test('the car that greets people keeps its own cabin', async ({ page }) => {
  await openCar(page, '?part=inside:front-seat-backrest-left');
  await expect(page.getByRole('heading', { name: /^Backrest of the driver/ })).toBeVisible();
  await expect(page).not.toHaveURL(/as=/);
});

test('the showroom follows the range, timeline and finish in the address', async ({ page }) => {
  await page.goto(`${CAR}/models`);
  await expect(page).toHaveURL(/models\?as=ar-1983-gt-sp5-coupe&colour=ar-7A/);
  await page.keyboard.press('ArrowRight');
  await expect(page).toHaveURL(/as=ar-1981-gt-sp-coupe/);
  await page.getByRole('searchbox', { name: 'Find a model' }).fill('ghia');
  await expect(page.locator('aside section button')).toHaveCount(2);
  await page.getByRole('button', { name: 'Timeline' }).click();
  await page.getByRole('button', { name: 'GT 1975–80', exact: true }).click();
  await page.getByRole('button', { name: /^Verde Jungla/ }).click();
  await page.getByRole('button', { name: /^Azul \(C1\)/ }).click();
  await expect(page.getByRole('link', { name: 'Drive it' })).toHaveAttribute('href', /run\?as=ar-1975-gt-coupe&colour=ar-N-1974&trim=C1/);
  await expect(page.getByRole('link', { name: 'Compare', exact: true })).toHaveAttribute('href', /versus\?with=ar-1975-gt-coupe/);
});

test('on a phone the sheet opens and an unmodelled version has no driving link', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(`${CAR}/models`);
  const handle = page.getByRole('button', { name: 'Expand or lower' });
  await handle.click();
  await expect(handle).toHaveAttribute('aria-expanded', 'true');
  await page.getByRole('button', { name: /Otosan/ }).click();
  await expect(page).toHaveURL(/catalogue=tr-otosan/);
  await page.getByRole('button', { name: 'Details', exact: true }).click();
  await expect(page.getByRole('link', { name: 'Drive it' })).toHaveCount(0);
  await expect(page.getByRole('link', { name: 'Sources' })).toBeVisible();
});
