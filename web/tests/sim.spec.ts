// Run npx playwright test sim. These checks step the same machine as the worker without opening a browser.
// The dynamometer has a speed brake, so its readings are independent of the starter and transmission.

import { expect, test } from '@playwright/test';
import { manoeuvre } from '../src/sim/bench/body';
import { dt, pedals, rolling } from '../src/sim/bench/driving';
import { route } from '../src/sim/road';
import { nearby } from '../src/sim/scenery';
import { AT, WIDTH, blend, look } from '../src/sim/sight';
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

test('the turn signals flash at a lawful rate, and about twice as fast with a dead bulb', () => {
  function flashes(faults: { deadIndicator?: boolean }) {
    const machine = new Machine({ version: 'ar-1983-gt-sp5-coupe', rate, faults });
    const voices = makeVoices(1);
    Object.assign(machine.controls, { key: 'on', indicators: 'left' });
    let [count, wasClosed] = [0, false];
    for (let i = 0; i < 6 * rate; i++) {
      machine.step(voices, 0);
      const { isClosed } = machine.electrics.flasher;
      if (isClosed && !wasClosed) count++;
      wasClosed = isClosed;
    }
    return count * 10; // a minute
  }
  const sound = flashes({});
  expect(sound).toBeGreaterThanOrEqual(60);
  expect(sound).toBeLessThanOrEqual(120);
  expect(flashes({ deadIndicator: true }) / sound).toBeGreaterThan(1.7);
});

test('halving cold tyre pressure increases deflection under the same load', () => {
  const normal = new Tyre(cars[2]);
  const soft = new Tyre(cars[2], pressures[0][0] / 2);
  normal.contact(3000); // N, the coast bench load.
  soft.contact(3000);
  expect(soft.deflection).toBeGreaterThan(normal.deflection);
});

test('the body flies, lands, crosses a kerb and can roll over in a ditch', () => {
  const crest = manoeuvre('crest');
  expect(crest.air).toBeGreaterThan(0.2);
  expect(crest.car.wheels.some(wheel => wheel.load > 0)).toBeTruthy();
  const kerb = manoeuvre('kerb');
  expect(kerb.load).toBeGreaterThan(10000);
  expect(kerb.sound).toBeGreaterThan(0.1);
  expect(manoeuvre('ditch').roll).toBeGreaterThan(Math.PI);
  expect(manoeuvre('rail').sound).toBeGreaterThan(0.01);
  expect(manoeuvre('joint').sound).toBeGreaterThan(0.005);
});

test('open differential, cornering and a lane change', () => {
  expect(manoeuvre('split').spin).toBeGreaterThan(20);
  const { gradient } = manoeuvre('circle');
  expect(gradient).toBeGreaterThan(1);
  expect(gradient).toBeLessThan(3);
  const { lateral } = manoeuvre('limit');
  expect(lateral).toBeGreaterThan(0.6);
  expect(lateral).toBeLessThan(0.85);
  const { car } = manoeuvre('change');
  expect(car.x).toBeGreaterThan(2);
  expect(Math.abs(car.yawRate)).toBeLessThan(0.05);
});

test('a parapet crushes the nose and ruptures the radiator while a sign snaps', () => {
  const { car, faults, sound } = manoeuvre('wall');
  expect(car.crushed.front).toBeGreaterThan(0.3);
  expect(faults.coolant).toBeLessThan(1);
  expect(faults.fanBelt).toBe(0);
  expect(Math.abs(car.speed)).toBeLessThan(3);
  expect(sound).toBeGreaterThan(1);
  expect(car.dents).toContainEqual(expect.objectContaining({ sharp: false, depth: car.crushed.front }));
  const depth = car.crushed.front;
  car.put(0, 20, 0);
  expect(car.crushed.front).toBe(depth);
  expect(car.dents.length).toBeGreaterThan(0);
  car.repair();
  expect(car.dents).toEqual([]);
  expect(car.crushed.front).toBe(0);
  expect(manoeuvre('post').car.broken.size).toBeGreaterThan(0);
});

test('an offset strike on the same tree reverses spin when mirrored', () => {
  const tree = nearby(100).find(item => item.top - item.bottom > 7 && item.energy === Infinity)!;
  function strike(offset: number) {
    const car = rolling(cars[9], 0);
    const controls = pedals();
    controls.gear = 'N';
    car.road = route;
    car.put(tree.x + offset, tree.z - 4, 0);
    car.speed = 14;
    const faults = {};
    for (let i = 0; i < 0.5 / dt; i++) car.step(dt, 0, controls, faults);
    expect(car.crushed.front).toBeGreaterThan(0.2);
    const nose = car.dents.find(mark => mark.nz < -0.99)!;
    expect(nose.sharp).toBe(true);
    expect(nose.z).toBeGreaterThan(1.95);
    expect(nose.depth).toBeGreaterThan(0.2);
    return car.yaw;
  }
  expect(Math.abs(strike(0))).toBeLessThan(0.02);
  expect(strike(-0.4) * strike(0.4)).toBeLessThan(-0.01);
});

test('the roof supports the car, the driver cuts ignition and put restores the attitude', () => {
  const machine = new Machine({ version: cars[9].id, rate });
  const { car, controls } = machine;
  const driver = new Driver(machine);
  car.y = 1;
  car.rollRate = 8;
  controls.key = 'on';
  const faults = {};
  for (let i = 0; i < 5 / dt; i++) {
    car.step(dt, 0, controls, faults);
    driver.step(dt);
  }
  expect(car.dents.some(mark => mark.ground && mark.y > 1.2 && mark.ny < 0)).toBe(true);
  expect(car.dents.length).toBeLessThanOrEqual(12);
  expect(car.yy).toBeLessThan(-0.99);
  expect(Math.abs(car.rollRate)).toBeLessThan(0.01);
  expect(controls.key).toBe('off');
  car.put(0, 0, 0);
  expect(car.yy).toBe(1);
  const one = new Float32Array(WIDTH), two = new Float32Array(WIDTH), out = new Float32Array(WIDTH);
  look(machine, one);
  expect(one[AT.z]).toBeCloseTo(-0.103, 3);
  for (const index of [AT.roll, AT.pitch, AT.yaw]) {
    one[index] = Math.PI - 0.1;
    two[index] = -Math.PI + 0.1;
  }
  blend(one, two, 0.5, out);
  for (const index of [AT.roll, AT.pitch, AT.yaw]) expect(out[index]).toBeCloseTo(Math.PI);
});

test('propeller shaft torque unloads the right rear on a level, uniform surface', () => {
  const car = rolling(cars[9], 0);
  const controls = pedals();
  const faults = {};
  for (let i = 0; i < 0.4 / dt; i++) {
    controls.clutch = 1 - 2 * i * dt;
    car.step(dt, 220, controls, faults);
  }
  expect(car.drive.propellerTorque).toBeGreaterThan(0);
  expect(car.wheels[2].load - car.wheels[3].load).toBeGreaterThan(100);
});

test('the nose passes through vertical twice without jumping in heading or roll', () => {
  const car = rolling(cars[9], 0);
  const controls = pedals();
  controls.gear = 'N';
  const faults = {};
  car.y = 50;
  car.pitchRate = 4;
  for (let i = 0; i < 2 / dt; i++) {
    car.step(dt, 0, controls, faults);
    if (Math.abs(car.yaw) > 0.001 || Math.abs(car.roll) > 0.001) throw Error('Attitude jumped');
  }
  expect(car.pitch).toBeCloseTo(8, 2);
  expect(car.zy).toBeCloseTo(Math.sin(car.pitch), 5);
  expect(car.zz).toBeCloseTo(Math.cos(car.pitch), 5);
});

test('a high stone tears the sump and the oil keeps draining until repair', () => {
  const car = rolling(cars[9], 0);
  const controls = pedals();
  const faults = { oilLevel: 1 };
  car.road = (x, _z, ground) => {
    ground.height = Math.abs(x - car.x) < 0.1 ? 0.24 : 0;
    ground.nx = ground.nz = 0;
    ground.ny = 1;
  };
  for (let i = 0; i < 0.05 / dt; i++) car.step(dt, 0, controls, faults);
  expect(car.sumpSplit).toBe(true);
  expect(car.dents.filter(mark => mark.y < 0.15)).toHaveLength(1);
  const remaining = faults.oilLevel;
  car.road = (_x, _z, ground) => { ground.height = 0; };
  for (let i = 0; i < 0.05 / dt; i++) car.step(dt, 0, controls, faults);
  expect(faults.oilLevel).toBeLessThan(remaining);
  car.repair();
  expect(car.sumpSplit).toBe(false);
  expect(car.dents).toEqual([]);
});
