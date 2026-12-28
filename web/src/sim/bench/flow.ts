// Check that lowering the outlet pressure stops increasing flow once the opening chokes.
// Run node run.mjs src/sim/bench/flow.ts

import { AIR_OUTSIDE, massFlow, speedOfSound } from '../gas';

console.log('293 K air, expected sound speed about 343 m/s. Compare mass flow at 53 and 30 kPa.');
const air = { pressure: AIR_OUTSIDE, temperature: 293, fuel: 0, burnt: 0 };
console.log(speedOfSound(air).toFixed(1), 'm/s');
for (const low of [100000, 80000, 60000, 53000, 30000])
  console.log(low, massFlow(1e-4, air, { ...air, pressure: low }).toFixed(5), 'kg/s through a square centimetre');
