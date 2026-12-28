// Compare pressure and free delivery with Ford's pump test.
// Run node run.mjs src/sim/bench/petrol.ts

import { DEPTH, Petrol, PETROL } from '../petrol';
import type { Faults } from '../types';

const dt = 1 / 48000;
function run(label: string, demand: number, faults: Faults = {}, temperature = 310, open = false) {
  const feed = new Petrol(faults);
  let volume = 0;
  let start = feed.tank;
  const levels = [];
  for (let i = 0; i < 15 * 48000; i++) {
    if (i === 6 * 48000) start = feed.tank;
    feed.step(dt, (i * 0.25) % 720, temperature, feed.level >= DEPTH ? 0 : demand, open);
    volume += (feed.delivery * dt) / PETROL;
    if ((i + 1) % 240000 === 0) levels.push((feed.level * 1000).toFixed(2));
  }
  console.log(
    label,
    (feed.pressure / 1000).toFixed(1),
    (volume * 1e6).toFixed(1),
    levels.join(' '),
    (((start - feed.tank) * 3.6e6) / 9).toFixed(2),
    ((demand * 3.6e6) / PETROL).toFixed(2),
  );
}
console.log('Ford 2000 rpm, 25–37 kPa, open hose ≥350 ml/15 s. Gauge kPa, ml pumped, mm below datum at 5/10/15 s, last 9 s tank and requested L/h');
run('open', 0, {}, 310, true);
run('closed', 0);
run('cruise', 0.002);
run('load', 0.007);
run('weak', 0.007, { weakFuelPump: 0.2 });
run('filter', 0.007, { cloggedFuelFilter: 0.97 });
run('hot', 0.007, {}, 350);
