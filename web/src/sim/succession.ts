// One car takes the place of another: where that is, as fast, with the same things switched on, and with its engine running
// if that of the other one did. Whoever changes the model on the road drives on in the next one.

import { Machine, makeVoices } from './machine';
import type { Faults } from './types';

const RPM = 30 / Math.PI;
const RUNS = 450; // rpm of the slowest engine that runs
const SETTLES = 0.24; // seconds in which gas and petrol are where they belong in an engine that somebody turns
const IDLES = 850; // rpm at which it is turned at least
const TOP = 5200; // and at most

/** Works out what the next car is like after it has run for a moment, which nobody hears. That takes a while. */
export function succeed(before: Machine, version: string, faults: Faults): Machine {
  const { car, controls, engine, cooling, electrics, petrol } = before;
  const next = new Machine({ version, start: 'warm', faults, rate: 1 / before.dt });
  next.car.road = car.road;
  for (const what of ['water', 'oil', 'head', 'walls', 'manifold'] as const) next.cooling[what] = cooling[what];
  next.electrics.charge = Math.min(electrics.charge, next.electrics.capacity);
  next.petrol.tank = petrol.tank;
  next.time = before.time;
  next.car.takePlaceOf(car);
  const { gear } = next.car.drive;
  const isInGear = gear !== 0 && controls.clutch < 0.5;
  const rpm = Math.abs(isInGear ? next.car.drive.input : engine.motion.speed) * RPM;
  if (engine.motion.speed * RPM > RUNS) {
    const speed = Math.min(TOP, Math.max(IDLES, rpm)) / RPM;
    Object.assign(next.controls, { key: 'on', clutch: 1, gear: 'N', throttle: controls.throttle, choke: controls.choke });
    const silence = makeVoices(1);
    for (let i = 0; i < SETTLES / next.dt; i++) {
      next.engine.motion.speed = speed;
      next.step(silence, 0);
    }
  }
  Object.assign(next.controls, controls, { key: controls.key === 'start' ? 'on' : controls.key, gear: gear < 0 ? 'R' : gear ? String(gear) : 'N' });
  next.car.takePlaceOf(car);
  next.time = before.time;
  return next;
}
