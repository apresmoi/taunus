// Compare gallery pressure and lash with warm, worn and low oil conditions.
// Run node run.mjs src/sim/bench/oil.ts

import { Oil, viscosity } from '../oil';

console.log('Ford warm 2000 rpm 4.48–5.51 bar. rpm, C, cSt, bar, worn bar, quarter sump bar');
for (const rpm of [800, 2000, 4000])
  for (const celsius of [20, 90, 100, 120]) {
    const row = [rpm, celsius, viscosity(celsius + 273.15)];
    for (const faults of [{}, { wornBearings: 1 }, { oilLevel: 0.25 }]) {
      const oil = new Oil(faults);
      for (let i = 0; i < 1500; i++) oil.step(0.005, (rpm * Math.PI) / 60, celsius + 273.15);
      row.push(oil.pressure / 1e5);
    }
    console.log(row.map((x) => x.toFixed(2)).join(' '));
  }
const oil = new Oil();
for (let i = 0; i <= 2000; i++) {
  if (i % 400 === 0) console.log(i * 0.005, 's lash mm', oil.play[0] * 1000, 'lamp', oil.lamp);
  oil.step(0.005, 50, 293);
}
