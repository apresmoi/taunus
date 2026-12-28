// Compare compression, torque and ignition faults with the standard 2.3 at full throttle.
// Run node run.mjs src/sim/bench/faults.ts

import { simple, test, crankingPressure } from './simple';
import type { Faults } from '../types';

function run(label: string, faults: Faults, rpm = 2000) {
  const engine = simple('2.3', rpm, faults);
  const result = test(engine, 6);

  console.log(
    label,
    crankingPressure('2.3', faults, 1983).toFixed(1),
    result.vacuum.toFixed(1),
    result.Nm.toFixed(1),
    result.celsius.toFixed(),
    result.knocks,
    engine.pipes.backfires.count,
    engine.pipes.afterfires.count,
  );
}
console.log('2.3, 2000 rpm WOT. Cranking bar, kPa vacuum, Nm, °C, knocks (6 cycles), backfires and afterfires (12 cycles)');
for (let i = -3; i <= 3; i++) run('teeth ' + i, { beltTeeth: i });
for (let i = 40; i >= -40; i -= 10) run('advance ' + i, { advance: i });
run('very late', { advance: -80 });
run('exhaust stroke', { advance: -150 });
run('dead', { deadPlug: [true] });
run('lean', { mainJet: 0.67 });
run('rich', { mainJet: 1.48 });
run('rings', { wornRings: [0.000008] });
run('regular', { octane: 84 });

run('premium 3500', { octane: 95 }, 3500);
run('regular 3500', { octane: 84 }, 3500);
