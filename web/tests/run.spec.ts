// The car while it runs. What the simulation behind it does is checked in sim.spec.ts.

import type { Page } from '@playwright/test';
import { CAR, expect, openCar, test } from './site';

/** What the figure beside the pedal says. */
async function revs(page: Page): Promise<number> {
  return Number((await page.getByText(/^[\d.,]+ rpm$/).innerText()).replace(/\D/g, ''));
}

async function start(page: Page) {
  await page.getByRole('button', { name: 'Start the engine' }).click();
  await runs(page);
}

async function runs(page: Page) {
  await expect(page.getByRole('button', { name: 'Switch the engine off' })).toBeVisible();
  await expect.poll(() => revs(page)).toBeGreaterThan(600);
}

test('one click runs the engine, the pedal makes it rev, and the key stops it', async ({ page }) => {
  await openCar(page);
  await page.getByRole('button', { name: 'Run the engine' }).click();
  await expect(page).toHaveURL(new RegExp(`${CAR}/run/workshop`));
  await runs(page);
  const pedal = page.getByRole('slider', { name: 'Accelerator' });
  await pedal.focus();
  for (let i = 0; i < 6; i++) await page.keyboard.press('ArrowRight');
  await expect.poll(() => revs(page)).toBeGreaterThan(1800);
  await pedal.blur();
  await expect.poll(() => revs(page)).toBeLessThan(1000);
  await page.getByRole('button', { name: 'Switch the engine off' }).click();
  await expect.poll(() => revs(page)).toBe(0);
});

test('what is wrong with it changes how it runs, until it is mended', async ({ page }) => {
  await openCar(page, '/run/engine');
  await start(page);
  await page.getByRole('button', { name: 'Faults', exact: true }).click();
  await page.getByRole('switch', { name: 'A plug lead is off' }).click();
  await expect(page.getByRole('button', { name: 'Faults: 1' })).toBeVisible();
  await expect.poll(() => revs(page)).toBeLessThan(700);
  await page.getByRole('button', { name: 'Mend everything' }).click();
  await expect.poll(() => revs(page)).toBeGreaterThan(700);
});

test('each gear says how often the engine turns for one turn of the wheels', async ({ page }) => {
  await openCar(page, '/run/gearbox');
  await expect(page.getByText(/In neutral these gears turn/)).toBeVisible();
  await page.getByRole('button', { name: '3', exact: true }).click();
  await expect(page.getByText(/The engine turns 1\.37 times/)).toBeVisible();
  await expect.poll(() => revs(page), { timeout: 30_000 }).toBeGreaterThan(1200);
});

test('one can measure it, and look at its systems at work', async ({ page }) => {
  await openCar(page, '/run/workshop');
  await start(page);
  await page.getByRole('button', { name: 'Measure' }).click();
  const readings = page.getByRole('region', { name: 'Measuring' });
  await expect(readings.getByText(/^[1-6]\.\d bar$/)).toBeVisible();
  await expect(readings.getByText(/^1[34]\.\d V$/)).toBeVisible({ timeout: 30_000 });
  await page.getByRole('button', { name: 'Systems at work' }).click();
  await page.getByRole('button', { name: 'Cooling' }).click();
  await expect(page).toHaveURL(new RegExp(`${CAR}/run/water`));
});

/** Kilometres an hour, above the gear that is in. */
async function speed(page: Page): Promise<number> {
  return Number((await page.getByText(/^\d+ km\/h/).innerText()).replace(/\D.*$/s, ''));
}

/** The bars are gone while somebody drives, until they move the mouse. */
async function moveMouse(page: Page) {
  await page.mouse.move(300, 300);
  await page.mouse.move(320, 310);
}

test('one click leads to the road, one drives with the keys, and sees speed and gear', async ({ page }) => {
  await openCar(page);
  await page.getByRole('navigation').getByRole('link', { name: 'Running' }).first().click();
  const instruments = page.getByRole('group', { name: 'Speed, gear and revs' });
  await expect(instruments).toBeVisible({ timeout: 60_000 });
  await expect(page.getByRole('button', { name: 'Switch the engine off' })).toBeVisible();
  await page.keyboard.down('ArrowUp');
  await expect.poll(() => speed(page)).toBeGreaterThan(40);
  await expect(instruments.getByRole('button', { name: 'Gear' })).toHaveText(/^[23]$/);
  await expect(page.getByRole('button', { name: 'Drives by itself' })).toBeHidden();
  await page.keyboard.up('ArrowUp');
  await page.keyboard.down('ArrowDown');
  await expect.poll(() => speed(page)).toBeLessThan(8);
  await page.keyboard.up('ArrowDown');
  await moveMouse(page);
  await page.getByRole('button', { name: 'Drives by itself' }).click();
  await page.getByRole('button', { name: 'At the wheel' }).click();
  await expect.poll(() => speed(page)).toBeGreaterThan(30);
  await moveMouse(page);
  await page.getByRole('button', { name: 'Look inside' }).click();
  await page.getByRole('button', { name: 'Gearbox' }).click();
  await expect(page.getByText('It is out on the road, and drives by itself.')).toBeVisible();
  await page.getByRole('button', { name: 'Back to the workshop' }).click();
  await expect(page.getByText('It is out on the road, and drives by itself.')).toBeHidden();
});

test('the car changes under whoever drives it, on the same road and as fast', async ({ page }) => {
  await openCar(page, '/run');
  const instruments = page.getByRole('group', { name: 'Speed, gear and revs' });
  await expect(instruments).toBeVisible({ timeout: 60_000 });
  await page.evaluate(() => Object.assign(window, { isSame: true }));
  await page.keyboard.press('ArrowUp'); // which starts it, too
  await expect(page.getByRole('button', { name: 'Switch the engine off' })).toBeVisible();
  await moveMouse(page);
  await page.getByRole('button', { name: 'Drives by itself' }).click();
  await expect.poll(() => speed(page), { timeout: 30_000 }).toBeGreaterThan(70);
  await moveMouse(page);
  await page.getByRole('button', { name: /Change the model/ }).click();
  await page.getByRole('link', { name: /^Ghia 1981/ }).click();
  await expect(page).toHaveURL(/1981-ghia-saloon\/run\?as=ar-1981-ghia-saloon-4/);
  await expect(page.getByRole('button', { name: /^Taunus Ghia, 1981–84/ })).toBeVisible({ timeout: 10_000 });
  expect(await speed(page)).toBeGreaterThan(60);
  // And the next one with a key. By then the bar with its name is out of sight, so that comes up over the road.
  await expect(page.locator('html')).toHaveAttribute('data-calm', '', { timeout: 10_000 });
  await page.keyboard.press('n');
  await expect(page).toHaveURL(/run\?as=(?!ar-1981-ghia-saloon-4)/);
  await expect(page.getByRole('status').getByText(/^Taunus/)).toBeVisible({ timeout: 10_000 });
  await page.waitForTimeout(1500);
  expect(await speed(page)).toBeGreaterThan(60);
  await expect(instruments).toBeVisible();
  expect(await page.evaluate(() => 'isSame' in window)).toBe(true);
});

test('the tyres sink as far as the air in them lets the car', async ({ page }) => {
  await openCar(page, '/run/workshop');
  await page.getByRole('button', { name: 'Tyres' }).click();
  await page.getByRole('button', { name: 'Soft' }).click();
  const front = page.getByRole('button', { name: 'Front left tyre' });
  const sinks = async () => Number(/sinks (\d+) mm/.exec(await front.innerText())?.[1]);
  await expect.poll(sinks).toBeGreaterThan(30);
  await page.getByRole('button', { name: 'Hard' }).click();
  await expect.poll(sinks).toBeLessThan(18);
  await front.click();
  await page.getByRole('slider', { name: 'Front left tyre' }).fill('0');
  await expect.poll(sinks).toBeGreaterThan(80);
  await expect(page.getByText(/^A flat one rolls on its sidewalls/)).toBeVisible();
  await expect(page.getByRole('button', { name: 'Front right tyre' })).toHaveText(/^42/);
});

test('after a crash the gas puts it back on the road at once, and it drives on', async ({ page }) => {
  await openCar(page);
  await page.getByRole('button', { name: 'Drive it' }).click();
  await expect(page.getByRole('group', { name: 'Speed, gear and revs' })).toBeVisible({ timeout: 60_000 });
  await page.keyboard.down('ArrowUp');
  await expect.poll(() => speed(page)).toBeGreaterThan(60);
  await page.keyboard.down('ArrowRight');
  await expect(page.getByText(/You crashed!|Mend it and go on/)).toBeVisible({ timeout: 30_000 });
  await page.keyboard.up('ArrowRight');
  await page.keyboard.up('ArrowUp');
  // The handbrake stops what still rolls.
  await page.keyboard.down('Space');
  await expect(page.getByText('You crashed!')).toBeVisible({ timeout: 30_000 });
  await page.keyboard.up('Space');
  await page.keyboard.down('ArrowUp');
  await expect(page.getByText('You crashed!')).toBeHidden({ timeout: 2000 });
  await expect.poll(() => speed(page), { timeout: 8000 }).toBeGreaterThan(40);
  await page.waitForTimeout(2000);
  await expect(page.getByText(/You crashed!|Mend it and go on|Back on the road/)).toBeHidden();
});

test('a problem of the guide can be heard on the running car', async ({ page }) => {
  await openCar(page, '/diagnose/rough-idle');
  await page.getByRole('button', { name: 'Air leak at the intake manifold' }).click();
  await expect(page).toHaveURL(new RegExp(`${CAR}/run/mixture`));
  await expect(page.getByRole('button', { name: 'Faults: 1' })).toBeVisible();
  await expect.poll(() => revs(page)).toBeGreaterThan(300);
});

test('a crash test sweeps the cow onto the hood and putting the car back clears the scene', async ({ page }, info) => {
  // Only a development page exposes the viewer. Keep the test controls out of the public build.
  const { createServer } = await import('vite');
  const server = await createServer({
    mode: 'en', cacheDir: info.outputPath('vite'),
    server: { host: '127.0.0.1', port: 0, hmr: false },
  });
  try {
    await server.listen();
    await page.goto(server.resolvedUrls!.local[0] + CAR + '/run');
    type Viewer = typeof window & { viewer: import('../src/viewer/car/car-viewer').CarViewer };
    await page.waitForFunction(() => (window as Viewer).viewer?.running.world != null, null, { timeout: 60_000 });
    await moveMouse(page);
    await page.getByRole('button', { name: 'Crash test' }).click();
    await page.getByRole('button', { name: 'Let it go' }).click();
    await page.waitForFunction(() => {
      const world = (window as Viewer).viewer.running.world!;
      const rump = world.damage.places.get('cow/trial#0');
      const base = world.damage.hits.get('cow/trial')?.base;
      if (!rump || !base || Math.hypot(rump[0] - base[0], rump[2] - base[2]) < 0.5 || !world.damage.places.has('cow/trial#11')) return false;
      // Check what is sent to the graphics card as well as what came from the worker.
      let follows = false;
      world.group.traverse(node => {
        const mesh = node as import('three').InstancedMesh;
        const body = mesh.geometry?.getAttribute('body');
        if (!body || !mesh.visible) return;
        for (let i = 0; i < mesh.count; i++) {
          if (!body.getX(i) || body.getY(i) < 0.5 || Math.abs(mesh.instanceMatrix.array[i * 16 + 14] - rump[2]) >= 0.05) continue;
          // Misreading the half floats of the coat can leave a whole, apparently moving cow attached to just her head.
          const joints = mesh.geometry.getAttribute('joints').array;
          const weights = mesh.geometry.getAttribute('weights').array;
          const skin = new Set<number>();
          for (let j = 0; j < joints.length; j++) if (weights[j] > 0.5) skin.add(joints[j]);
          follows = skin.size === 12;
        }
      });
      return follows;
    });
    await moveMouse(page);
    await page.getByRole('button', { name: 'Back to driving' }).click();
    await page.waitForFunction(() => {
      const { damage } = (window as Viewer).viewer.running.world!;
      return !damage.hits.size && !damage.places.size;
    });
  } finally {
    await page.close();
    await server.close();
  }
});
