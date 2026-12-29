// Keep the original seeded asphalt, including the random draws used for the grain texture.
import { runnerImport } from '../../web/node_modules/vite/dist/node/index.js';
import { writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { fileURLToPath } from 'node:url';

const web = new URL('../../web/', import.meta.url);
const read = async (path) => (await runnerImport(fileURLToPath(new URL(path, web)))).module;
const { randomSource } = await read('src/sim/scenery.ts');
const { stones, cracks } = await read('src/viewer/world/tarmac.ts');
for (const phone of [false, true]) {
  const random = randomSource(511);
  for (let i = 0; i < 256 * 256 * 4; i++) random();
  const aggregate = stones(phone, random).image.data;
  const chips = cracks(phone, random).image.data;
  const joints = chips.filter((_, i) => i % 4 < 2);
  writeFileSync(new URL('public/world/asphalt-' + (phone ? 256 : 512) + '.bin', web),
    gzipSync(Buffer.concat([aggregate, joints]), { level: 9 }));
}
