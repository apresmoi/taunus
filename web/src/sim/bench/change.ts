// Breaks the idling car in every way that the website offers, for some seconds each, and mends it again: whether it still
// runs in the end, and what happened meanwhile. node run.mjs src/sim/bench/change.ts [version]

import { Driver } from '../../running/driver';
import { NO_WISHES } from '../../running/orders';
import type { Faults } from '../types';
import { Machine, makeVoices } from '../machine';

const [version = 'ar-1983-gt-sp5-coupe'] = process.argv.slice(2);
const machine = new Machine({ version, rate: 24000 });
const driver = new Driver(machine);
const voices = makeVoices(1);
const { controls, engine, electrics } = machine;
const rpm = () => (engine.motion.speed * 30) / Math.PI;
const run = (seconds: number) => {
  let [low, high, sum, vacuum] = [1e9, 0, 0, 0];
  const steps = seconds * 24000;
  for (let i = 0; i < steps; i++) {
    driver.step(machine.dt);
    machine.step(voices, 0);
    low = Math.min(low, rpm());
    high = Math.max(high, rpm());
    sum += rpm() / steps;
    vacuum += (101325 - engine.pipes.inlet.pressure) / steps / 1000;
  }
  return `${sum.toFixed(0)} rpm (${low.toFixed(0)}-${high.toFixed(0)}) ${vacuum.toFixed(0)} kPa`;
};
const start = () => {
  driver.startUp();
  let cranked = 0;
  do {
    run(0.02);
    cranked += 0.02;
  } while (controls.key === 'start');
  return cranked;
};
start();
run(2);
console.log('Healthy idle before faults', run(2));
const four = (value: number) => [value, 0, 0, 0] as [number, number, number, number];
const TRIED: [string, Faults][] = [
  ['late', { advance: -20 }],
  ['very late', { advance: -50 }],
  ['early', { advance: 30 }],
  ['lead off', { deadPlug: [true, false, false, false] }],
  ['swapped', { leads: [1, 4, 3, 2] }],
  ['gap', { plugGap: [0.0018, 0.0018, 0.0018, 0.0018] }],
  ['fouled', { fouledPlug: four(0.7) }],
  ['coil', { weakCoil: 0.5 }],
  ['teeth late', { beltTeeth: 2 }],
  ['teeth early', { beltTeeth: -2 }],
  ['slack', { beltTension: 0.15 }],
  ['torn', { beltTorn: true }],
  ['air leak', { vacuumLeak: 18e-6 }],
  ['lean idle', { idleMixture: -1.25 }],
  ['rich idle', { idleMixture: 3 }],
  ['float', { floatHigh: 0.008 }],
  ['choke', { stuckChoke: 0.8 }],
  ['filter', { airFilter: 0.1 }],
  ['water', { waterInFuel: 0.35 }],
  ['rings', { wornRings: four(2.4e-6) }],
  ['valve', { burntValve: four(12e-6) }],
  ['gasket', { headGasket: 6e-6 }],
  ['blocked', { exhaust: 0.05 }],
  ['bearings', { wornBearings: 0.8 }],
];
for (const [name, faults] of TRIED) {
  const { backfires, afterfires } = engine.pipes;
  const [back, after] = [backfires.count, afterfires.count];
  machine.change(faults);
  const bad = run(4);
  driver.wishes = { ...NO_WISHES, throttle: 0.35 };
  const pedal = run(1.2);
  driver.wishes = NO_WISHES;
  run(1.5);
  const bangs = `${backfires.count - back} bangs before, ${afterfires.count - after} behind`;
  machine.change({});
  const again = rpm() < 200 ? `died, started again in ${start().toFixed(1)} s` : 'went on';
  run(2.5);
  console.log(name.padEnd(12), 'idle', bad, '| pedal', pedal, '|', bangs, '|', again, '|', run(1), `${electrics.voltage.toFixed(1)} V`);
}
