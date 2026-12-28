import { CAR, expect, openCar, test } from './site';

// What is about the owner's own car is only on the owner's computer.

test('the public website says nothing about the owner’s car', async ({ page }) => {
  await openCar(page);
  test.skip((await page.getByRole('link', { name: 'My car' }).count()) > 0, 'This is the website on the owner’s computer.');
  for (const path of ['', '/diagnose', '/diagnose/rough-idle', '/tune', '/data', '/models']) {
    await page.goto(CAR + path);
    await page.waitForTimeout(1500);
    await expect(page.getByText(/your (photos|recordings|car as)/i)).toHaveCount(0);
    await expect(page.getByRole('complementary', { name: 'Your car' })).toHaveCount(0);
  }
  for (const path of ['/mine', '/compare', '/engine', '/inside']) {
    await page.goto(CAR + path);
    await page.waitForTimeout(500);
    await expect(page.getByRole('link', { name: 'My car' })).toHaveCount(0);
  }
});

test('the owner finds everything about the car in one place', async ({ page }) => {
  await page.goto(`${CAR}/mine`);
  const heading = page.getByRole('heading', { name: 'My car' });
  test.skip(!(await heading.waitFor({ timeout: 5000 }).then(() => true, () => false)), 'The public website has nothing about the owner’s car.');
  await expect(page.locator('audio').first()).toHaveAttribute('src', /private\/noise/);
  await page.getByRole('link', { name: 'The front bumper hangs crooked' }).click();
  await expect(page.getByRole('heading', { name: 'What it means' })).toBeVisible({ timeout: 60_000 });
  await page.getByRole('button', { name: 'The whole car' }).click();
  await page.getByRole('button', { name: /Not as Ford fitted it/ }).click();
  await page.getByRole('button', { name: /^Driveshaft in one piece/ }).first().click();
  await expect(page).toHaveURL(`${CAR}/compare/driveshaft`);
  await expect(page.getByText('Front propeller shaft', { exact: true })).toBeVisible({ timeout: 20_000 }); // on the car
  await page.goto(`${CAR}/diagnose/seen/starter-lets-go-late`);
  await page.getByRole('link', { name: 'Show where it comes from' }).click();
  await expect(page).toHaveURL(/engine\/noises\/start-clatter/);
  await page.goto(`${CAR}/diagnose/starter-dead`);
  await page.getByRole('button', { name: /Battery clamps/ }).first().click();
  await expect(page.getByRole('complementary', { name: 'Your car' }).first()).toBeVisible();
});
