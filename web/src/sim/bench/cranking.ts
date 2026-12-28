// Compare gauge pressure at 180 rpm with the Ford workshop ranges.
// Run node run.mjs src/sim/bench/cranking.ts

import { crankingPressure, variants } from './simple';

for (const variant of variants) {
  console.log(variant, crankingPressure(variant), 'bar gauge', variant === '2.0' ? 'Ford 8.3 ±1' : variant === '2.3' ? 'Ford 10 ±1' : 'no separate SP figure');
}
