import { CAR, expect, openCar, test } from './site';

test('a sister of the car opens in 3D, in the colours that Ford sold', async ({ page }) => {
  await page.goto(`${CAR}/models`);
  await expect(page.getByRole('heading', { name: 'Every Taunus of the family' })).toBeVisible();
  await page.getByRole('link', { name: 'GT, 1975–80, in 3D' }).click();
  await expect(page).toHaveURL(/1975-gt-coupe\?as=ar-1975-gt-coupe/);
  await expect(page.getByText('Naranja Estival (L)')).toBeVisible({ timeout: 60_000 });
  await page.getByRole('button', { name: 'Colours' }).click();
  await page.getByRole('group', { name: 'Colours of the GT', exact: true }).getByRole('button', { name: /^Verde Jungla/ }).click();
  await expect(page).toHaveURL(/colour=ar-N-1974/);
  await page.keyboard.press('Escape');
  await page.getByRole('button', { name: 'Open', exact: true }).click();
  await page.getByRole('button', { name: /^Hood/ }).click();
  await page.keyboard.press('Escape');
  await page.getByRole('link', { name: 'Back to yours' }).click();
  await expect(page).toHaveURL(new RegExp(`${CAR}$`));
});

test('the car shows how it left the factory', async ({ page }) => {
  await openCar(page);
  await page.getByRole('button', { name: 'Colours' }).click();
  await page.getByRole('group', { name: 'Colours of the GT SP5' }).getByRole('button', { name: /^Gris Albatros/ }).click();
  await page.keyboard.press('Escape');
  await expect(page.getByText('GT SP5, 1983')).toBeVisible();
  await page.getByRole('button', { name: 'Back to yours' }).click();
  await expect(page.getByText('GT SP5, 1983')).toBeHidden();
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
