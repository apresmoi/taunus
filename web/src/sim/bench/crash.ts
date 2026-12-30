// Crash tests, as a laboratory does them: a car is let go at a speed in front of something, and one looks at what becomes of
// both. Run with node run.mjs src/sim/bench/crash.ts [name of a test], or with `drives` for a few hundred blind ones.

import { Car, level, type Road } from '../car';
import { cars } from '../cars';
import { length, position, route } from '../road';
import { type Obstacle, randomSource } from '../scenery';
import { Standing } from '../struck';
import type { Faults } from '../types';
import { type Crash, type Kind, nameOf } from '../wreck';
import { pedals } from './driving';

const dt = 1 / 4800; // the body itself goes on eight hundred times a second

/** Something on level ground: metres along and across the way of the car. */
export function thing(kind: Kind, along: number, across: number, depth: number, width: number, height: number, turn = 0, bottom = 0): Obstacle {
  return {
    name: nameOf(kind, along, across), kind, station: along, left: across, x: across, z: along, bottom, top: bottom + height,
    sine: Math.sin(turn), cosine: Math.cos(turn), width: width / 2, depth: depth / 2, foot: 0,
  };
}

export interface Run {
  car: Car;
  crash: Crash | null;
  /** Of all bodies together, joules at most above what it was at any time before. */
  gained: number;
  /** Metres that the middle of the car rose, radians that it turned about its ways up and ahead, and its fastest spin. */
  rose: number;
  yaw: number;
  roll: number;
  spin: number;
  /** Radians a second that a post or a trunk turned about its own length at most. */
  whirl: number;
  /** m/s along its first way, before and after. */
  before: number;
  after: number;
  sideways: number;
  frames: { time: number; speed: number; x: number; z: number; g: number }[];
}

/** Lets a car go at so many km/h, turned by so many radians, with nobody at the pedals. One that tumbles flies a metre above the ground, and rolls by so many radians a second. */
export function crash(kmh: number, things: Obstacle[], { turn = 0, x = 0, z = 0, seconds = 3, road = level, sideways = 0, version = 9, brake = 0, tumbles = 0 }: { turn?: number; x?: number; z?: number; seconds?: number; road?: Road; sideways?: number; version?: number; brake?: number; tumbles?: number } = {}): Run {
  const spec = cars[version];
  const car = new Car(spec, road, 95);
  car.put(x, z, turn);
  const speed = kmh / 3.6;
  car.speed = speed * Math.cos(sideways);
  car.lateral = speed * Math.sin(sideways);
  for (const wheel of car.wheels) wheel.speed = car.speed / wheel.radius;
  car.drive.goAlong(car.speed / car.wheels[2].radius, 0);
  if (tumbles) {
    car.y += 1;
    car.rollRate = tumbles;
  }
  car.wreckage.extra.push(...things);
  const controls = { ...pedals(), throttle: 0, gear: 'N' as const, brake };
  const faults: Faults = {};
  // How high each thing was when it was first hit
  const heights = new Map<object, number>();
  const total = () => {
    let sum = energyOf(car);
    for (const { pieces } of car.wreckage.struck)
      for (const { solid } of pieces) {
        if (solid.ease && !heights.has(solid)) heights.set(solid, solid.y);
        sum += solid.energy + (solid.ease ? (9.81 * (solid.y - heights.get(solid)!)) / solid.ease : 0);
      }
    return sum;
  };
  const [ux, uz] = [Math.sin(turn + sideways), Math.cos(turn + sideways)];
  let least = Infinity;
  const run: Run = { car, crash: null, gained: 0, rose: 0, yaw: 0, roll: 0, spin: 0, whirl: 0, before: speed, after: 0, sideways: 0, frames: [] };
  const height = car.y;
  let last = speed;
  const every = Math.round(0.001 / dt);
  for (let i = 0; i < seconds / dt; i++) {
    car.step(dt, 0, controls, faults);
    if (car.crash) {
      run.crash ??= car.crash;
      car.crash = null;
    }
    if (i % every) continue;
    const now = car.vx * ux + car.vz * uz;
    const energy = total();
    if (i < 3 * every) continue; // it settles onto its springs
    run.gained = Math.max(run.gained, energy - least);
    least = Math.min(least, energy);
    run.rose = Math.max(run.rose, car.y - height);
    run.yaw = Math.abs(car.yaw - turn) > Math.abs(run.yaw) ? car.yaw - turn : run.yaw;
    run.roll = Math.max(run.roll, Math.abs(car.roll));
    run.spin = Math.max(run.spin, Math.abs(car.yawRate), Math.abs(car.rollRate), Math.abs(car.pitchRate));
    for (const one of car.wreckage.struck) {
      if (!(one instanceof Standing)) continue; // wires have no body
      const { wx, wy, wz, yx, yy, yz } = one.shapes[0].solid;
      run.whirl = Math.max(run.whirl, Math.abs(wx * yx + wy * yy + wz * yz));
    }
    run.frames.push({ time: i * dt, speed: now, x: car.x, z: car.z, g: (last - now) / 0.001 / 9.81 });
    last = now;
  }
  run.after = car.vx * ux + car.vz * uz;
  run.sideways = car.vx * uz - car.vz * ux;
  if (!Number.isFinite(car.x + car.y + car.z + car.yaw)) throw Error('The car is nowhere');
  return run;
}

/** Joules of the car: how it moves, how high it is, and what its springs and tyres hold. */
export function energyOf(car: Car): number {
  const { spec, wheels } = car;
  const mass = spec.mass + 95;
  const { vx, vz, vertical } = car;
  // As rigid.ts has it
  const [pitch, yaw, roll] = [((mass * 0.86 - 158) * 2.5781 ** 2) / 4, (mass * 0.94 * 2.5781 ** 2) / 4, (mass * 0.65 - 158) * 0.7112 ** 2];
  let sum = (mass * (vx * vx + vz * vz + vertical * vertical) + pitch * car.pitchRate ** 2 + yaw * car.yawRate ** 2 + roll * car.rollRate ** 2) / 2 + mass * 9.81 * car.y;
  wheels.forEach((wheel, i) => {
    sum += 0.575 * wheel.speed ** 2;
    const rate = i < 2 ? spec.frontRate : spec.rearRate;
    sum += (rate * wheel.compression ** 2) / 2;
    sum += wheel.load ** 2 / (2 * wheel.stiffness);
  });
  return sum;
}

const wall = (across = 0, width = 8) => thing('wall', 6, across, 1, width, 2.5);
const round = (kind: Kind, across: number, thick: number, height: number) => thing(kind, 6, across, thick, thick, height);
/** What laboratories and accident reports say about cars of that time and size, to compare with. */
const tests: { name: string; known: string; run: () => Run }[] = [
  { name: 'wall at 5 km/h', known: 'bumper only, a few cm', run: () => crash(5, [wall()], { z: 3 }) },
  { name: 'wall at 15 km/h', known: '0.1 to 0.15 m', run: () => crash(15, [wall()]) },
  { name: 'wall at 48 km/h', known: '0.5 to 0.65 m, 0.09 to 0.12 s, 25 to 35 g, back at 10 %', run: () => crash(48, [wall()]) },
  { name: 'wall at 80 km/h', known: '0.9 to 1.1 m', run: () => crash(80, [wall()]) },
  { name: 'wall at 100 km/h', known: 'nobody survives', run: () => crash(100, [wall()]) },
  { name: '40 % of the nose at 56 km/h', known: 'turns, 0.8 m and more on that side', run: () => crash(56, [wall(-3.67, 7)]) },
  { name: 'concrete pole at 48 km/h', known: '0.7 to 0.9 m', run: () => crash(48, [round('wall', 0, 0.28, 8)]) },
  { name: 'pole into the door at 29 km/h', known: '0.4 to 0.5 m', run: () => crash(29, [round('wall', 0, 0.25, 8)], { turn: Math.PI / 2, sideways: -Math.PI / 2, z: 4.9 }) },
  { name: 'tree of 15 cm at 80 km/h', known: 'breaks', run: () => crash(80, [round('tree', 0, 0.15, 7)]) },
  { name: 'tree of 40 cm at 60 km/h', known: 'stands', run: () => crash(60, [round('tree', 0, 0.4, 13)]) },
  { name: 'tree of 40 cm at 60 km/h, 0.5 m off', known: 'stands, the car turns', run: () => crash(60, [round('tree', 0.5, 0.4, 13)]) },
  { name: 'pole of 24 cm at 70 km/h', known: 'breaks as often as not', run: () => crash(70, [round('pole', 0, 0.24, 9)]) },
  { name: 'cow at 40 km/h', known: '', run: () => crash(40, [thing('cow', 6, 0, 1.88, 0.82, 1.39, Math.PI / 2)]) },
  { name: 'cow at 60 km/h', known: '', run: () => crash(60, [thing('cow', 6, 0, 1.88, 0.82, 1.39, Math.PI / 2)]) },
  { name: 'cow at 100 km/h', known: 'loses a quarter to a third of its speed', run: () => crash(100, [thing('cow', 6, 0, 1.88, 0.82, 1.39, Math.PI / 2)]) },
  { name: 'cow at 100 km/h, from behind', known: '', run: () => crash(100, [thing('cow', 6, 0, 1.88, 0.82, 1.39, 0)]) },
  { name: 'parked car at 50 km/h', known: 'half of the speed', run: () => crash(50, [thing('car', 7, 0, 4.36, 1.66, 1.41)]) },
  { name: 'stone of 0.4 m at 50 km/h', known: '', run: () => crash(50, [thing('rock', 6, 0.3, 0.68, 0.4, 0.4)]) },
  { name: 'fence at 80 km/h', known: 'goes through', run: () => crash(80, fence()) },
  { name: 'fence at 30 km/h', known: 'is held', run: () => crash(30, fence()) },
  { name: 'farm gate at 15 km/h', known: 'swings open', run: () => crash(15, gate()) },
  { name: 'farm gate at 60 km/h', known: 'comes off its hinges', run: () => crash(60, gate()) },
  { name: 'guard rail at 80 km/h and 20°', known: 'led back, 0.4 to 0.8 m', run: () => crash(80, rail(), { turn: (20 * Math.PI) / 180, x: -4.6 }) },
  { name: 'guard rail at 100 km/h and 25°', known: 'led back, 1 m', run: () => crash(100, rail(), { turn: (25 * Math.PI) / 180, x: -4.6 }) },
];

/** A fence across the way. */
export function fence(): Obstacle[] {
  const things: Obstacle[] = [];
  for (let across = -10; across <= 10; across += 5) {
    things.push(thing('post', 6, across, 0.125, 0.13, 1.3));
    things.push({ ...thing('wires', 6, across + 2.5, 5, 0.014, 0.7, Math.PI / 2, 0.28), name: nameOf('wires', across, 6) });
  }
  return things;
}

/** A farm gate across the way, between its two posts. */
export function gate(): Obstacle[] {
  const one = thing('post', 6, -4.95, 0.26, 0.27, 2.04), two = thing('post', 6, 4.95, 0.125, 0.13, 1.3);
  return [one, two, { ...thing('gate', 6, 0, 9.9, 0.13, 1.21, Math.PI / 2, 0.19), posts: [one.name, two.name] }];
}

/** A guard rail along the way, to the left of it. */
export function rail(): Obstacle[] {
  return Array.from({ length: 20 }, (_, i) => ({ ...thing('rail', 4 * i + 2, 0, 4, 0.11, 0.37, 0, 0.39), name: nameOf('rail', 4 * i, 0) }));
}

/** Somebody drives off the road blindly, as fast as they like, wherever that leads. */
export function stray(seed: number): Run & { from: string } {
  const random = randomSource(9001 * seed + 77);
  const station = random() * length;
  const left = (random() - 0.5) * 3; // or its tail could begin inside a guard rail
  const kmh = 20 + 110 * random();
  const turn = (random() < 0.5 ? -1 : 1) * (0.05 + 1.2 * random() ** 2);
  const { x, z, heading } = position(station, left);
  const from = `${seed}: station ${station.toFixed(0)}, ${left.toFixed(1)} m left, ${kmh.toFixed(0)} km/h, ${degrees(turn)}°`;
  return { ...crash(kmh, [], { x, z, turn: heading + turn, road: route, seconds: 6, brake: random() < 0.4 ? 1 : 0 }), from };
}

const degrees = (radians: number) => Math.round((radians * 180) / Math.PI);
if (process.argv[1].endsWith('/crash.ts') && process.argv[2] === 'drives') {
  const [first = 1, last = 200] = process.argv.slice(3).map(Number);
  let worst = 0;
  for (let seed = first; seed <= last; seed++) {
    const { from, gained, rose, spin, roll, before, car, crash: what } = stray(seed);
    const share = gained / (612 * before * before);
    worst = Math.max(worst, share);
    if (share > 0.04 || spin > 9 || rose > 2 || last - first < 20)
      console.log(from, `gained ${(gained / 1000).toFixed(1)} kJ (${(100 * share).toFixed(0)} %), rose ${rose.toFixed(2)} m, spin ${spin.toFixed(1)}, roll ${degrees(roll)}°, ${what ? `${what.peak.toFixed(0)} g into ${what.into}` : 'no crash'}, crushed ${car.crushed.front.toFixed(2)}`);
  }
  console.log(`The most energy that came from nowhere: ${(100 * worst).toFixed(1)} % of what the car had`);
} else if (process.argv[1].endsWith('/crash.ts')) {
  const wanted = process.argv[2];
  for (const { name, known, run } of tests) {
    if (wanted && !name.includes(wanted)) continue;
    const started = performance.now();
    const { car, crash: what, gained, rose, yaw, roll, spin, before, after, sideways } = run();
    const { crushed, wreckage } = car;
    console.log(`${name}${known ? ` (${known})` : ''}`);
    console.log(`  ${(before * 3.6).toFixed(0)} -> ${(after * 3.6).toFixed(1)} km/h, sideways ${(sideways * 3.6).toFixed(1)}; ${what ? `lost ${(what.lost * 3.6).toFixed(1)} km/h in ${(1000 * what.lasted).toFixed(0)} ms, ${what.peak.toFixed(0)} g, into ${what.into}` : 'no crash'}; crushed ${[crushed.front, crushed.rear, crushed.left, crushed.right].map((metres) => metres.toFixed(2)).join(' ')}${car.glassBroken ? ', glass' : ''}${car.sumpSplit ? ', sump' : ''}`);
    console.log(`  rose ${rose.toFixed(2)} m, yaw ${degrees(yaw)}°, roll ${degrees(roll)}°, spin ${spin.toFixed(1)} rad/s, gained ${(gained / 1000).toFixed(1)} kJ; ${wreckage.struck.filter(({ push }) => push.some(Boolean)).map(({ name, how, push }) => `${name} ${how} ${Math.hypot(...push).toFixed(0)} Ns`).join(', ')}; ${(performance.now() - started).toFixed(0)} ms`);
  }
}
