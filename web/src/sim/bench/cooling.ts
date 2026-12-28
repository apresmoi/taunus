// Compare warm-up and coolant loss against the Ford thermostat range.
// Run node run.mjs src/sim/bench/cooling.ts

import { Cooling } from '../cooling';

console.log('Ford 86–91 C, 8.6 L. At 2000 rpm, 54 km/h, 18 kW to metal, 3 kW friction. Minutes to open, water, head, oil C, litres lost');
for (const faults of [
  {},
  { thermostat: 'stuck shut' as const },
  { thermostat: 'stuck open' as const },
  { radiator: 0.15 },
  { coolant: 0.2 },
  { fanBelt: 0 },
]) {
  const cooling = new Cooling(faults);
  let open = 0;
  for (let i = 1; i <= 360000; i++) {
    cooling.step(0.005, 209.44, 15, 18000, 293.15, 3000);
    if (cooling.thermostat > 0.01 && !open) open = i / 12000;
  }
  console.log(faults, open.toFixed(2), ...[cooling.water, cooling.head, cooling.oil].map((x) => (x - 273.15).toFixed(1)), cooling.lost.toFixed(2));
}
