import { expect, openCar, test } from './site';

test('the owner says where a microphone sat', async ({ page }) => {
  // Nothing of this gets to the owner's own file.
  let saved: Record<string, { at: number[] }> = {};
  await page.route('**/placed.json', (route) => {
    if (route.request().method() === 'PUT') saved = route.request().postDataJSON().places;
    return route.fulfill({ json: { places: {} } });
  });
  await openCar(page, '/microphones');
  const heading = page.getByRole('heading', { name: 'Where were the microphones?' });
  test.skip(!(await heading.waitFor({ timeout: 10_000 }).then(() => true, () => false)), 'The public website has no recordings.');
  await page.getByRole('button', { name: /^On the crossbar/ }).first().click();
  await page.waitForTimeout(2000);
  const { width, height } = page.viewportSize()!;
  await page.mouse.click(width * 0.62, height * 0.5);
  await expect(page.getByRole('status')).toHaveText(/^Placed by you/);
  expect(saved.crossbar.at).toHaveLength(3);
  await page.getByRole('button', { name: 'Undo' }).click();
  await expect.poll(() => Object.keys(saved)).toEqual([]);
  await page.getByRole('banner').getByRole('link', { name: '3D car' }).click();
  await expect(page.getByRole('button', { name: 'See through' })).toBeVisible();
});
