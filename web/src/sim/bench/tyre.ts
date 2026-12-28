// Compare rolling loss with coast measurements at the same tyre pressure.
// Run node run.mjs src/sim/bench/tyre.ts

import { Tyre } from '../tyre';
import { cars } from '../cars';

// https://ecovarna.org/pdf/2025Eko20.pdf pp. 3–5. Rolling coefficients inferred from measured
// 175/70 R13 coast distances. The paper's 170 kN/m nominal stiffness is an approximation.
const measured: Record<number, number> = { 150: 0.015489, 200: 0.014317, 250: 0.013409 };
console.log('At 3 kN on asphalt, kPa, psi, deflection mm, patch mm, mean kPa, kN/m, rolling / published, peak N, cornering N/rad');
for (const pressure of [30, 60, 100, 150, 165, 180, 190, 200, 220, 250, 300]) {
  const tyre = new Tyre(cars[2], pressure * 1000);
  tyre.contact(3000);
  console.log(
    pressure,
    (pressure / 6.89476).toFixed(1),
    (1000 * tyre.deflection).toFixed(1),
    Math.round(1000 * tyre.length) + 'x' + Math.round(1000 * tyre.width),
    Math.round(tyre.patchPressure / 1000),
    tyre.stiffness / 1000,
    tyre.rolling.toFixed(5),
    measured[pressure] ?? '-',
    Math.round(tyre.grip),
    Math.round(tyre.cornering),
  );
  if (tyre.inward(0) !== tyre.deflection || tyre.outward(0) !== tyre.bulge || tyre.inward(Math.PI) !== 0) throw Error('Footprint geometry');
}
