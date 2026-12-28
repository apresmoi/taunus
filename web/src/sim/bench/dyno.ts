// Compare torque and power across the rev range with Ford's quoted peaks.
// Run node run.mjs src/sim/bench/dyno.ts [rpm increment]

import { simple, test, row, variants } from './simple';

for (const [i, variant] of variants.entries()) {
  console.log(variant, 'Ford Nm @ rpm / kW @ rpm', ['129 @ 3000 / 54 @ 5000', '167 @ 3500 / 74 @ 5000', '177 @ 3500 / 84 @ 5500'][i]);
  console.log('rpm Nm kW VE% vacuum/kPa exhaust/kPa °C peak/bar TDC/bar l/h SD/Nm knocks');
  for (let rpm = 1000; rpm <= 6000; rpm += Number(process.argv[2] ?? 250)) row(test(simple(variant, rpm)));
}
