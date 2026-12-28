// Runs a TypeScript file of the website in Node, bundled first, as fast as in the browser:
//   node run.mjs src/sim/bench/dyno.ts [arguments]

import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { rolldown } from 'rolldown';

const [input, ...rest] = process.argv.slice(2);
const folder = await mkdtemp(join(tmpdir(), 'taunus-'));
const file = join(folder, 'bundle.mjs');
const bundle = await rolldown({ input, platform: 'node' });
await bundle.write({ file, format: 'esm', codeSplitting: false });
process.argv = [process.argv[0], input, ...rest];
try {
  await import(pathToFileURL(file).href);
} finally {
  await rm(folder, { recursive: true, force: true });
}
