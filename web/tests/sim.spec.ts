// Run npx playwright test sim. These checks step the same machine as the worker without opening a browser.
// The dynamometer has a speed brake, so its readings are independent of the starter and transmission.

import { expect, test } from '@playwright/test';
import { Driver } from '../src/running/driver';
import { crankingPressure, simple, test as measure } from '../src/sim/bench/simple';
import { cars, pressures } from '../src/sim/cars';
import { AIR_OUTSIDE } from '../src/sim/gas';
import { Machine, makeVoices } from '../src/sim/machine';
import { Tyre } from '../src/sim/tyre';

const rate = 24000;
function startCar(start: number | 'warm' = 'warm') {
  const machine = new Machine({ version: 'ar-1983-gt-sp5-coupe', rate, start });
  const driver = new Driver(machine);
  const voices = makeVoices(1);
  const { motion, pipes } = machine.engine;
  // Average whole seconds so a reading cannot depend on which inlet valve happens to be open.
  function run(seconds: number) {
    const samples = rate * seconds;
    let speed = 0;
    let vacuum = 0;
    for (let i = 0; i < samples; i++) {
      driver.step(machine.dt);
      machine.step(voices, 0);
      speed += motion.speed;
      vacuum += AIR_OUTSIDE - pipes.inlet.pressure;
    }
    return { rpm: (speed * 30) / Math.PI / samples, vacuum: vacuum / samples / 1000 };
  }
  driver.startUp();
  run(2);
  const idle = run(1);
  expect(machine.controls.key).toBe('on');
  expect(idle.rpm).toBeGreaterThan(480); // The driver lets go of the starter at this speed.
  return { machine, run, idle };
}

test('a warm engine settles to a steady idle with manifold vacuum', () => {
  const { idle } = startCar();
  expect(idle.rpm).toBeGreaterThanOrEqual(650);
  expect(idle.rpm).toBeLessThanOrEqual(850);
  expect(idle.vacuum).toBeGreaterThanOrEqual(45);
  expect(idle.vacuum).toBeLessThanOrEqual(60);
});

test('at 10 °C the automatic choke holds a fast idle after starting', () => {
  const { machine, idle } = startCar(283);
  expect(machine.carburettor.choke).toBeGreaterThan(0);
  expect(idle.rpm).toBeGreaterThan(1000);
});

// Baseline readings in src/sim/README.md. Ford gives no separate SP cranking pressure.
const engines = [
  ['2.0', 8.95, 5000, 55.24],
  ['2.3', 10.58, 5000, 75.12],
  ['2.3 SP', 10.14, 5500, 78.64],
] as const;

test('all three engines hold compression at starter speed', () => {
  for (const [variant, bar] of engines) expect(Math.abs(crankingPressure(variant) / bar - 1), variant).toBeLessThan(0.05);
});

test('all three engines deliver their measured power at rated speed', () => {
  for (const [variant, , rpm, power] of engines) {
    expect(Math.abs(measure(simple(variant, rpm)).kW / power - 1), variant).toBeLessThan(0.05);
  }
});

test('a dead plug reduces vacuum while the engine keeps turning', () => {
  const { machine, idle, run } = startCar();
  machine.change({ deadPlug: [true] });
  run(1);
  const missing = run(1);
  expect(missing.rpm).toBeGreaterThan(0);
  expect(missing.vacuum).toBeLessThan(idle.vacuum - 1);
});

test('a torn timing belt stops the crank', () => {
  const { machine, run } = startCar();
  run(1); // Until then the driver would turn the key again.
  machine.change({ beltTorn: true });
  run(2);
  expect(machine.engine.motion.speed).toBe(0);
});

test('retarding the spark by 50 crank degrees ignites petrol in the exhaust', () => {
  const { machine, run } = startCar();
  const { afterfires } = machine.engine.pipes;
  const before = afterfires.count;
  machine.change({ advance: -50 });
  run(1);
  expect(afterfires.count - before).toBeGreaterThan(1);
});

test('halving cold tyre pressure increases deflection under the same load', () => {
  const normal = new Tyre(cars[2]);
  const soft = new Tyre(cars[2], pressures[0][0] / 2);
  normal.contact(3000); // N, the coast bench load.
  soft.contact(3000);
  expect(soft.deflection).toBeGreaterThan(normal.deflection);
});
