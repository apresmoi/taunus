// With the dev server running, run node tools/pictures.mjs [site].
import { mkdir, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';

const { chromium } = createRequire(new URL('../web/package.json', import.meta.url))('playwright');
const folder = new URL('../web/public/pictures/tune/', import.meta.url);
await mkdir(folder, { recursive: true });
const fuel = 'fuel-(pump|delivery|inlet|filter)';
const intake = 'intake-manifold|pcv-|brake-vacuum|distributor-vacuum-hose';
const solex = 'carburettor|throttle-(linkage|valves)|automatic-choke';
const spark = 'spark-plug|distributor';
const charging = 'battery|starter-|alternator-';
const engine = 'cylinder-|valve-cover|oil-pan|oil-filler|timing-cover|crankshaft-pulley|water-pump|fan-belt|flywheel';
const views = [
  ['engine', [0, .52, 1.31], 1.39, 48, 62, '', [engine, spark, fuel, solex, 'intake-manifold|alternator-|exhaust-manifold|oil-filter|dipstick|idler-|pcv-']],
  ['safe-to-run', [.17, .56, 1.38], 1.22, 54, 63, fuel, [engine, fuel, solex, 'intake-manifold']],
  ['engine-health', [0, .55, 1.32], .94, 72, 80, 'piston-\\d|valve-(intake|exhaust)', ['piston|valve-(?!cover)|camshaft$|connecting-rod|crankshaft$', 'cam-follower']],
  ['electrics', [-.26, .52, 1.41], 1.24, -108, 84, 'battery$|starter-motor|alternator-housing', [charging, 'fan-belt|crankshaft-pulley|water-pump-pulley']],
  ['ignition', [.07, .65, 1.32], .98, 12, 28, 'spark-plug|distributor-(cap|housing)', [spark]],
  ['air-and-cylinders', [.25, .65, 1.3], .9, 55, 34, intake, [intake, solex, 'distributor-']],
  ['fuel-supply', [.23, .54, 1.41], 1.04, 72, 80, fuel, [fuel, solex]],
  ['carburettor-idle', [.2, .73, 1.31], .39, 57, 48, 'carburettor-(body|cover|throttle-body)', [solex]],
  ['road-and-verification', [-.12, .51, 1.27], 1.26, -66, 66, 'exhaust-manifold', [engine, 'exhaust-manifold|spark-plug']],
];

const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu'] });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 960 } });
  await page.goto(new URL('1983-gt-coupe/', process.argv[2] ?? 'http://localhost:5173/').href);
  await page.waitForFunction(() => window.viewer?.scene);
  // Wait for the opening camera move and for the light on the metal to settle.
  const settled = () => page.waitForFunction(() => !viewer.due.picture && !viewer.refining && performance.now() - viewer.moved > 500);
  await settled();
  for (const [name, center, distance, azimuth, polar, highlight, include] of views) {
    await page.evaluate(({ center, distance, azimuth, polar, highlight, include }) => {
      const { scene, camera } = viewer;
      const visible = new RegExp('^(' + include.join('|') + ')');
      const chosen = new RegExp('^(' + highlight + ')');
      const parts = scene.groups.flatMap(group => group.parts).filter(part => visible.test(part.node) && !part.standIn);
      const shift = scene.camera.position.clone().set(0, 0, 0);
      scene.scene.background.set('#232528');
      scene.layOut(part => parts.includes(part) ? { shift } : null, { atOnce: true });
      viewer.choose(highlight ? viewer.markOf(parts.filter(part => chosen.test(part.node)), '') : null);
      camera.resize(1440, 960, { x: 0, y: 0, width: 1440, height: 960 });
      camera.standBeside({
        target: shift.clone().fromArray(center),
        distance,
        azimuth: azimuth * Math.PI / 180,
        polar: polar * Math.PI / 180,
      }, Math.PI / 4);
      viewer.redraw();
    }, { center, distance, azimuth, polar, highlight, include });
    await settled();
    const encoded = await page.evaluate(width => {
      const { renderer, scene, camera } = viewer.scene;
      renderer.render(scene, camera);
      const canvas = document.createElement('canvas');
      canvas.width = width;
      canvas.height = width * 2 / 3;
      const context = canvas.getContext('2d');
      context.imageSmoothingQuality = 'high';
      context.drawImage(renderer.domElement, 0, 0, width, canvas.height);
      for (let quality = 94; quality > 0; quality -= 3) {
        const data = canvas.toDataURL('image/webp', quality / 100).split(',')[1];
        if (data.length <= 80000) return data;
      }
      throw new Error('Picture too large');
    }, name === 'engine' ? 960 : 336);
    await writeFile(new URL(name + '.webp', folder), Buffer.from(encoded, 'base64'));
  }
} finally {
  await browser.close();
}
