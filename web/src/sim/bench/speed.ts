// Time the engine alone against its share of the real-time budget.
// Run node run.mjs src/sim/bench/speed.ts

import { simple, dt, variants } from './simple';

for (const rpm of [800, 5000])
  for (const variant of variants.slice(1)) {
    const engine = simple(variant, rpm);
    if (rpm === 800) engine.carbNow.throttle = 0;
    for (let i = 0; i < 12000; i++) engine.step(dt);
    const start = performance.now();
    for (let i = 0; i < 48000; i++) engine.step(dt);
    console.log(variant, rpm, 'seconds per simulated second', (performance.now() - start) / 1000, 'target 0.2');
  }
