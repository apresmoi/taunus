// Compare vacuum at a fixed 750 rpm with the Ford workshop ranges.
// Run node run.mjs src/sim/bench/idle.ts

import { simple, test, variants } from './simple';

for (const variant of variants) {
  const engine = simple(variant, 750);
  engine.carbNow.throttle = 0;
  console.log(variant, 'Ford vacuum kPa', variant === '2.0' ? '50.8–57.6' : variant === '2.3' ? '54.2–61' : 'no separate SP figure', test(engine, 10));
}
