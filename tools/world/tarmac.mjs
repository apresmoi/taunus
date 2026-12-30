// Draws the tarmac for asphalt.py, which packs it: node tarmac.mjs <folder>. Keeps the original seeded asphalt, including
// the random draws used for the grain texture.
import { runnerImport } from '../../web/node_modules/vite/dist/node/index.js';
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const web = new URL('../../web/', import.meta.url);
const read = async (path) => (await runnerImport(fileURLToPath(new URL(path, web)))).module;
const { randomSource } = await read('src/sim/scenery.ts');
const { stones, cracks } = await read('src/viewer/world/tarmac.ts');
for (const phone of [false, true]) {
  const random = randomSource(511);
  for (let i = 0; i < 256 * 256 * 4; i++) random();
  const planes = [[stones, [0, 1, 2, 3]], [cracks, [0, 1]]].flatMap(([draw, channels]) => {
    const { data } = draw(phone, random).image;
    return channels.map((channel) => data.filter((_, i) => i % 4 === channel));
  });
  writeFileSync(join(process.argv[2], `asphalt-${phone ? 256 : 512}.raw`), Buffer.concat(planes));
}
