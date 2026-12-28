// Compare advance with the distributor tables and check firing voltage under load.
// Run node run.mjs src/sim/bench/ignition.ts [trace folder]

import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Distributor, breakdown, plugVoltage, inductance } from '../ignition';
import type { Faults } from '../types';

const dt = 1 / 48000;
const gas = { pressure: 1e6, temperature: 600, fuel: 0.06, burnt: 0 };
const now = { dt, speed: 0, distributor: 0, vacuum: 0, supply: 14, bridged: false, cylinders: [gas, gas, gas, gas] };
const unit = new Distributor({}, 10);
console.log('Distributor rpm, Ford degrees, measured (manual 262–264)');
function settle(rpm: number, vacuum = 0) {
  now.speed = (rpm * Math.PI) / 30;
  now.vacuum = vacuum * 1000;
  for (let i = 0; i < 30000; i++) unit.step(now);
}
for (const [rpm, range] of [
  [375, '0'],
  [500, '0.5–1.5'],
  [750, '2.5–4'],
  [1000, '5–7'],
  [1500, '8.5–10.5'],
  [2000, '12–14.5'],
  [2250, '13.5–16'],
  [2500, '13.5–16'],
  [3000, '13.5–16'],
] as const) {
  settle(2 * rpm);
  console.log(rpm, range, (unit.centrifugal / 2).toFixed(2));
}
settle(2500);
console.log('Early strobe, 2500 crank rpm, manual 266 says 16.5–19° total. Bench curve plus 10° gives', unit.advance.toFixed(2));
console.log('Vacuum kPa, Ford degrees, measured (manual 265)');
for (const [kpa, range] of [
  [17, '0–1.25'],
  [34, '4.25–7.25'],
  [51, '9–12'],
  [68, '10.75–13.25'],
] as const) {
  settle(2000, kpa);
  console.log(kpa, range, (unit.vacuumAdvance / 2).toFixed(2));
}

const folder = process.argv[2];
const rows = ['s,crank,primary_A,points_V,secondary_V,plug_J,terminal'];
function test(rpm: number, faults: Faults = {}, trace = false) {
  const coil = new Distributor(faults);
  now.speed = (rpm * Math.PI) / 30;
  now.vacuum = 0;
  now.bridged = rpm <= 300;
  now.supply = now.bridged ? 9.5 : 14;
  const period = 30 / rpm / dt;
  let energy = 0;
  let duration = 0;
  let peak = 0;
  let volts = 0;
  for (let k = 0; k < 6 * period; k++) {
    now.distributor = (k * dt * rpm * 6 + 60) % 720;
    coil.step(now);
    if (k < 2 * period) continue;
    const spark = coil.spark[0] + coil.spark[1] + coil.spark[2] + coil.spark[3];
    energy += spark;
    if (spark > 0) duration += dt;
    peak = Math.max(peak, coil.current);
    volts = Math.max(volts, coil.secondaryVoltage);
    if (trace && (folder || k % 24 === 0 || coil.secondaryVoltage > 4000))
      rows.push(
        [k * dt, now.distributor, coil.current, coil.primaryVoltage, coil.secondaryVoltage, spark, coil.terminal]
          .map((x) => x.toPrecision(5))
          .join(','),
      );
  }
  return { peak, volts, energy: energy * 250, duration: duration * 250, coil };
}

const speeds = [50, 150, 300, 700, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 4500, 5000, 5500, 6000];
console.log('rpm A stored_mJ plug_mJ ms open_kV required_kV (10 bar absolute, 600 K)');
for (const rpm of speeds) {
  const reading = test(rpm, {}, rpm === 3000);
  const open = test(rpm, { deadPlug: [true, true, true, true] });
  console.log(
    rpm,
    ...[
      reading.peak,
      500 * inductance * reading.peak * reading.peak,
      reading.energy,
      reading.duration,
      open.volts / 1000,
      reading.coil.lastBreakdown[0] / 1000,
    ].map((x) => x.toFixed(2)),
  );
}
console.log('bar absolute at 600 K, kV including rotor for 0.81/0.91/1.3 mm');
for (const bar of [1, 5, 10, 15, 20])
  console.log(bar, ...[0.81, 0.91, 1.3].map((mm) => ((plugVoltage(mm / 1000, bar * 1e5, 600) + breakdown(0.0004, 101325, 293)) / 1000).toFixed(2)));
console.log('Fault, dwell, sampled rpm with no discharge on plug 1 at 10 bar');
for (const fault of [
  {},
  { pointsGap: 0 },
  { pointsGap: 0.00075 },
  { burntPoints: 0.5 },
  { deadCondenser: true },
  { weakCoil: 0.7 },
  { plugGap: [0.0013] },
  { fouledPlug: [0.7] },
  { deadPlug: [true] },
]) {
  const misses = speeds.filter((rpm) => !test(rpm, fault).coil.lastBreakdown[0]);
  console.log(JSON.stringify(fault), test(3000, fault).coil.dwell.toFixed(1), misses.join(',') || 'none');
}
console.log('Plug numbers at consecutive discharges, 1500 rpm');
for (const fault of [{}, { leads: [1, 2, 4, 3] }, { advance: 180 }, { stuckAdvance: true }, { leakyVacuumCapsule: true }] as Faults[]) {
  const coil = new Distributor(fault);
  now.speed = (1500 * Math.PI) / 30;
  now.vacuum = 34000;
  now.supply = 14;
  now.bridged = false;
  const sequence: number[] = [];
  for (let k = 0; k < 32640; k++) {
    now.distributor = (k * dt * 1500 * 6 + 60) % 720;
    coil.step(now);
    if (k >= 28800 && coil.secondaryVoltage > 4000) {
      const plug = coil.spark.findIndex((energy) => energy > 0);
      if (plug >= 0) sequence.push(plug + 1);
    }
  }
  console.log(JSON.stringify(fault), sequence.join('-'), coil.advance.toFixed(1), 'degrees');
}

const start = performance.now();
for (let i = 0; i < 1e6; i++) {
  now.distributor = (i * 0.625) % 720;
  now.speed = (5000 * Math.PI) / 30;
  unit.step(now);
}
console.log('µs/step', ((performance.now() - start) / 1000).toFixed(3));
if (folder) {
  mkdirSync(folder, { recursive: true });
  writeFileSync(join(folder, 'ignition.csv'), rows.join('\n'));
} else console.log(rows.join('\n'));
