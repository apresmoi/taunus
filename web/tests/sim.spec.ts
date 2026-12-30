// Run npx playwright test sim. These checks step the same machine as the worker without opening a browser.
// The dynamometer has a speed brake, so its readings are independent of the starter and transmission.

import { expect, test } from '@playwright/test';
import { manoeuvre } from '../src/sim/bench/body';
import { crash, stray, thing } from '../src/sim/bench/crash';
import { dt, pedals, rolling } from '../src/sim/bench/driving';
import { landAt } from '../src/sim/land';
import { places } from '../src/sim/places';
import { along, at, bridge, crossings, ford, gravel, hump, lane, length, nearest, position, profile, route, start, village } from '../src/sim/road';
import { nearby } from '../src/sim/scenery';
import { STATION } from '../src/sim/trial';
import { AT, WIDTH, blend, look } from '../src/sim/sight';
import { Driver } from '../src/running/driver';
import { NO_WISHES } from '../src/running/orders';
import { Rescue } from '../src/running/rescue';
import { succeed } from '../src/sim/succession';
import { crankingPressure, simple, test as measure } from '../src/sim/bench/simple';
import { cars, pressures } from '../src/sim/cars';
import { AIR_OUTSIDE } from '../src/sim/gas';
import { Machine, makeVoices } from '../src/sim/machine';
import { Tyre } from '../src/sim/tyre';

const rate = 24000;
function startCar(start: number | 'warm' = 'warm', version = 'ar-1983-gt-sp5-coupe') {
  const machine = new Machine({ version, rate, start });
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
  return { machine, driver, run, idle };
}
/** One version with each engine. */
const each = ['ar-1983-gt-sp5-coupe', 'ar-1981-gt-coupe', 'ar-1981-l-saloon-4'];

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

test('every engine comes back to idling after a quick push on the pedal', () => {
  for (const version of each) {
    const { driver, run } = startCar('warm', version);
    driver.wishes = { ...NO_WISHES, throttle: 1 };
    run(0.3);
    driver.wishes = NO_WISHES;
    run(3);
    expect(run(1).rpm, version).toBeGreaterThan(600);
  }
});

test('every version pulls away with the pedal on the floor', () => {
  for (const version of each) {
    const { machine, driver, run } = startCar('warm', version);
    machine.controls.handbrake = 0;
    driver.wishes = { ...NO_WISHES, gear: null, throttle: 1 };
    run(6);
    expect(machine.car.speed * 3.6, version).toBeGreaterThan(48);
  }
});

test('another version drives on where the one before was, as fast and with its engine running', () => {
  const { machine, driver, run } = startCar();
  machine.car.road = route;
  machine.car.put(start.x, start.z, start.heading);
  machine.controls.handbrake = 0;
  driver.wishes = { ...NO_WISHES, gear: null, steers: true, pace: 22 };
  run(12);
  const { car } = machine;
  expect(car.speed).toBeGreaterThan(18);
  for (const version of each.slice(1)) {
    const next = succeed(machine, version, {});
    for (const what of ['x', 'z', 'yaw', 'speed'] as const) expect(next.car[what], `${version} ${what}`).toBeCloseTo(car[what], 6);
    expect(next.controls.key).toBe('on');
    const relief = driver.relieve(next);
    const voices = makeVoices(1);
    let [slowest, revs] = [Infinity, Infinity];
    for (let i = 0; i < rate * 3; i++) {
      relief.step(next.dt);
      next.step(voices, 0);
      slowest = Math.min(slowest, next.car.speed);
      revs = Math.min(revs, next.engine.motion.speed);
    }
    expect(slowest, version).toBeGreaterThan(car.speed * 0.9);
    expect((revs * 30) / Math.PI, version).toBeGreaterThan(500);
    expect(Math.abs(along(next.car.x, next.car.z).left - lane), version).toBeLessThan(1.5);
  }
});

test('after a crash the engine runs on, and the car goes straight on in its lane, either way', () => {
  const machine = new Machine({ version: 'ar-1983-gt-sp5-coupe', rate });
  const { car, controls, engine } = machine;
  const rescue = new Rescue(machine);
  const voices = makeVoices(1);
  let driver = new Driver(machine);
  let least = Infinity;
  function run(seconds: number, isOver = () => false) {
    least = Infinity;
    for (let i = 0; i < seconds * rate && !isOver(); i++) {
      driver.step(machine.dt);
      machine.step(voices, 0);
      if (i % rate === rate - 1) rescue.keep();
      least = Math.min(least, (engine.motion.speed * 30) / Math.PI);
    }
  }
  rescue.put({ metres: 1380, back: false }, {});
  controls.handbrake = 0;
  driver.startUp();
  run(4);
  for (const back of [false, true]) {
    driver.wishes = { ...NO_WISHES, gear: null, throttle: 1 };
    run(5);
    driver.wishes = { ...driver.wishes, steering: 0.9 };
    run(8, () => car.crashed);
    expect(car.crashed).toBe(true);
    driver.wishes = { ...NO_WISHES, gear: null, brake: 1 };
    run(8);
    rescue.put({ metres: along(car.x, car.z).metres, back }, {});
    driver = driver.relieve();
    driver.wishes = { ...NO_WISHES, gear: null, throttle: 1 };
    expect(car.skin.deepest('bumper', 'grille', 'door', 'roof')).toBe(0);
    run(6);
    expect(least).toBeGreaterThan(400);
    expect(car.crashed).toBe(false);
    expect(car.speed * 3.6).toBeGreaterThan(45);
    const { left, heading } = along(car.x, car.z);
    expect(Math.abs(left - (back ? -lane : lane))).toBeLessThan(0.4);
    expect(Math.cos(car.yaw - heading) * (back ? -1 : 1)).toBeGreaterThan(0.999);
  }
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
  // This takes the ditch at 2,267 m at 104 km/h, thirty degrees off the road.
  expect(stray(139).roll).toBeGreaterThan(Math.PI);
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
  expect(car.skin.deepest('bumper')).toBe(car.crushed.front);
  const depth = car.crushed.front;
  car.put(start.x, start.z, start.heading);
  expect(car.crushed.front).toBe(depth);
  expect(car.tell(0).bent!.some(Boolean)).toBe(true);
  car.repair();
  expect(car.tell(0).bent!.some(Boolean)).toBe(false);
  expect(car.crushed.front).toBe(0);
  const { how } = manoeuvre('post').car.wreckage.struck.find(({ thing }) => thing.kind === 'sign')!;
  expect(['bent', 'broken']).toContain(how);
});

test('an offset strike on the same tree reverses spin when mirrored', () => {
  function strike(across: number) {
    const { car, yaw } = crash(50, [thing('tree', 6, across, 0.4, 0.4, 12)], { seconds: 1.5 });
    expect(car.crushed.front).toBeGreaterThan(0.2);
    // Deepest where the tree is, and less at the ends of the bumper
    const bumper = [...car.skin.part.keys()].filter(i => car.skin.part[i] === 'bumper');
    const deepest = bumper.reduce((one, two) => (car.skin.crush[two] > car.skin.crush[one] ? two : one));
    expect(Math.abs(car.skin.rest[3 * deepest] - across)).toBeLessThan(0.21);
    expect(Math.min(...bumper.map(i => car.skin.crush[i]))).toBeLessThan(car.crushed.front - 0.1);
    return yaw;
  }
  expect(Math.abs(strike(0))).toBeLessThan(0.02);
  const [left, right] = [strike(0.4), strike(-0.4)];
  expect(left).toBeGreaterThan(0.3);
  expect(left + right).toBeCloseTo(0, 1);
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
  expect(car.skin.deepest('roof', 'window', 'windscreen')).toBeGreaterThan(0.02);
  // Its roof has not been crushed evenly.
  expect(car.yy).toBeLessThan(-0.9);
  expect(Math.abs(car.rollRate)).toBeLessThan(0.01);
  expect(controls.key).toBe('off');
  car.put(0, 0, 0);
  expect(car.yy).toBe(1);
  const one = new Float32Array(WIDTH), two = new Float32Array(WIDTH), out = new Float32Array(WIDTH);
  look(machine, one);
  look(machine, two);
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
  expect(car.skin.crush[car.skin.sump]).toBeGreaterThan(0.025);
  const remaining = faults.oilLevel;
  car.road = (_x, _z, ground) => { ground.height = 0; };
  for (let i = 0; i < 0.05 / dt; i++) car.step(dt, 0, controls, faults);
  expect(faults.oilLevel).toBeLessThan(remaining);
  car.repair();
  expect(car.sumpSplit).toBe(false);
  expect(car.skin.crush[car.skin.sump]).toBe(0);
});

test('The road closes in both lanes and the tyres follow the surveyed cross section', () => {
  for (const station of [-.01, 0, .17, ...bridge, ...crossings, hump, ...ford, length - .001, length]) {
    expect(landAt(station)).toBe(landAt(station + length));
    for (const left of [-4.6, lane, 0, -lane, 4.6]) {
      const spot = at(station, left);
      const under = along(spot.x, spot.z);
      expect(under.left).toBeCloseTo(left, 3);
      expect(under.y).toBeCloseTo(spot.y, 3);
      expect(Math.abs(under.metres - spot.metres)).toBeLessThan(.002);
    }
  }
  let worst = 0;
  const crossfall = (s: number) => profile(s, lane) - profile(s, 0);
  for (let i = 0; i < length; i++) worst = Math.max(worst, Math.abs(crossfall(i + 1) - crossfall(i)));
  expect(worst).toBeLessThan(.01);
  for (const station of [...crossings, ...bridge, ...ford]) expect(landAt(station).paving).toBe('concrete');
  expect(landAt(hump).paving).toBe('cobbles');
  for (let station = 0; station < length; station += 131) {
    const { x, z } = position(station, 187 * Math.sin(station));
    const found = position(nearest(x, z));
    const distance = Math.hypot(x - found.x, z - found.z);
    let best = Infinity;
    for (let i = 0; i < length; i += 4) {
      const p = position(i);
      best = Math.min(best, Math.hypot(x - p.x, z - p.z));
    }
    expect(distance).toBeLessThanOrEqual(best + .001);
  }
});

test('The two ends of the road share the collision index, with cattle on both sides of the fence', () => {
  expect(nearby(-.25)).toBe(nearby(length - .25));
  expect(nearby(0)).toBe(nearby(length));
  const kinds = new Set<string>(), fields = new Set<string>();
  let inside = 0, outside = 0;
  for (let station = 0; station < length; station += 5) {
    for (const item of nearby(station)) {
      kinds.add(item.kind);
      if (item.kind !== 'cow' || Math.floor(item.station / 5) !== station / 5) continue;
      const land = landAt(item.station);
      const { fence, field } = item.left > 0 ? land.left : land.right;
      if (Math.abs(item.left) < fence) inside++;
      else {
        outside++;
        fields.add(field);
      }
    }
  }
  expect(inside).toBe(1);
  expect(outside).toBeGreaterThan(40);
  // No farmer lets them into the maize.
  expect([...fields].sort()).toEqual(['grazed', 'stubble', 'tall']);
  expect([...kinds].sort()).toEqual(['bush', 'car', 'cow', 'gate', 'pole', 'post', 'rail', 'rock', 'sign', 'tree', 'tuft', 'wall', 'wires']);
});

test('The places that one can go to are where the survey has them', () => {
  const [bridgeAt, railAt, villageAt, gravelAt] = ['bridge', 'rail', 'village', 'gravel'].map((wanted) => places.find(({ id }) => id === wanted)!.at);
  expect(bridge[0] - bridgeAt).toBeGreaterThan(30);
  expect(bridge[0] - bridgeAt).toBeLessThan(80);
  expect(crossings[0] - railAt).toBeGreaterThan(30);
  expect(crossings[0] - railAt).toBeLessThan(80);
  expect(villageAt).toBeGreaterThan(village[0]);
  expect(villageAt).toBeLessThan(village[1]);
  expect(gravelAt).toBeGreaterThan(gravel[0]);
  expect(gravelAt).toBeLessThan(gravel[1]);
});

test('The fence spans reach their posts and the straight on RP 72 stays open for crash trials', () => {
  const posts = new Set<string>();
  const ends = new Set<string>();
  const obstacles = new Set<string>();
  for (let station = 0; station < length; station += 5) {
    for (const item of nearby(station)) {
      if (item.kind === 'post') posts.add(item.name);
      else if (item.kind === 'wires' || item.kind === 'gate') for (const name of item.posts!) ends.add(name);
      else if (item.kind !== 'tuft' && item.station >= STATION - 200 && item.station <= STATION + 120 && Math.abs(item.left) <= 22)
        obstacles.add(item.name);
    }
  }
  expect(ends.size).toBeGreaterThan(2000);
  expect([...ends].filter(name => !posts.has(name))).toEqual([]);
  expect([...obstacles]).toEqual([]);
  expect(crossings.some(station => station >= STATION - 200 && station <= STATION + 120)).toBe(false);
  for (let station = STATION - 200; station <= STATION + 120; station++) {
    expect(at(station).curvature).toBe(0);
    expect(Math.abs(profile(station + 1, 0) - profile(station, 0))).toBeLessThan(.006);
  }
});
