import { expect, test } from './site';

const CAR = '1975-gt-coupe';

/** A photo of one colour, as a BMP, which needs no packing. */
function photoOf(red: number, green: number, blue: number, side = 64): Buffer {
  const file = Buffer.alloc(54 + side * side * 3);
  file.write('BM');
  file.writeUInt32LE(file.length, 2);
  file.writeUInt32LE(54, 10);
  file.writeUInt32LE(40, 14);
  file.writeInt32LE(side, 18);
  file.writeInt32LE(side, 22);
  file.writeUInt16LE(1, 26);
  file.writeUInt16LE(24, 28);
  for (let at = 54; at < file.length; at += 3) file.set([blue, green, red], at);
  return file;
}

test('a visitor makes the car look like their own, and it greets them like that', async ({ page }) => {
  await page.goto(`${CAR}/yours`);
  await expect(page.getByRole('heading', { name: 'Your Taunus as it is' })).toBeVisible({ timeout: 60_000 });
  await expect(page).toHaveURL(/colour=mine/);
  await page.getByRole('button', { name: 'A lot of rust' }).click();

  await page.getByRole('button', { name: 'From a photo' }).first().click();
  const dialog = page.getByRole('dialog', { name: 'The colour of your paint' });
  await dialog.locator('input[type=file]').setInputFiles({ name: 'mine.bmp', mimeType: 'image/bmp', buffer: photoOf(120, 170, 210) });
  await dialog.locator('canvas').first().click();
  await dialog.getByRole('button', { name: 'Paint the car with it' }).click();
  await expect(page.getByText('Colour from your photo')).toBeVisible();
  await expect(page.getByText(/^Most like Ford’s Azul/)).toBeVisible();

  await page.waitForTimeout(1000); // until it is kept
  await page.goto('./');
  await expect(page).toHaveURL(new RegExp(`${CAR}\\?as=ar-1975-gt-coupe&colour=mine`));
  await expect(page.getByText('Colour from your photo')).toBeVisible({ timeout: 60_000 });

  await page.goto(`${CAR}/yours`);
  await page.getByRole('link', { name: 'Forget my Taunus' }).click();
  await page.waitForTimeout(1000);
  await page.goto('./');
  await expect(page).toHaveURL(/1983-gt-coupe/);
});
