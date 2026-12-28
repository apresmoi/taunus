// Compare acceleration, braking and gearing with the period road tests in tests.json.
// Run node run.mjs src/sim/bench/driving.ts [--audio]

import { Car } from '../car';
import { cars, wheelbase, type CarSpec } from '../cars';
import type { Controls, Faults } from '../types';
import tests from './tests.json' with { type: 'json' };

export const pedals = (): Controls => ({
  key: 'on',
  throttle: 1,
  choke: 0,
  clutch: 1,
  gear: '1',
  brake: 0,
  handbrake: 0,
  steering: 0,
  headlamps: 'off',
  heatedWindow: false,
  heaterFan: 0,
  wipers: false,
  horn: false,
  indicators: 'off',
  compressor: false,
});
// Use every fourth sample for the long road tests. The timing bench runs the full audio rate.
export const dt = 1 / (process.argv.includes('--audio') ? 48000 : 12000);
export function rolling(spec: CarSpec, speed: number) {
  // The L test specifies two people. Estimate two for the luxury S and a driver plus equipment elsewhere.
  const car = new Car(spec, undefined, spec.variant === '2.0' || spec.id.includes('ghia-s-') ? 150 : 95);
  car.speed = speed;
  for (const wheel of car.wheels) wheel.speed = speed / wheel.radius;
  car.drive.pinion = car.drive.output = (speed / car.wheels[2].radius) * spec.axle;
  car.drive.carrier = speed / car.wheels[2].radius;
  return car;
}

export function run(spec: CarSpec, faults: Faults = {}, seconds = 90) {
  const car = rolling(spec, 0);
  const controls = pedals();
  const small = spec.variant === '2.0';
  const sp = spec.variant === '2.3 SP';
  // Ford DIN maxima from README. Interpolate torque linearly and estimate the tails and flywheel inertia.
  const peak = small ? 129 : sp ? 177 : 167;
  const best = small ? 3000 : 3500;
  const rated = sp ? 5500 : 5000;
  const high = ((small ? 54000 : sp ? 84000 : 74000) * 30) / Math.PI / rated;
  let crankSpeed = 300;
  let shift = 0;
  let gear = 1;
  let hundred = 0;
  let kilometre = 0;
  let top = 0;
  for (let i = 0; i < seconds / dt; i++) {
    const time = i * dt;
    const rpm = (crankSpeed * 30) / Math.PI;
    if (rpm > rated + (sp ? 800 : 500) && gear < 4 && time - shift > 1) {
      controls.gear = String(++gear) as Controls['gear'];
      shift = time;
    }
    if (car.drive.gear !== gear && time - shift > 0.23) shift = time - 0.23;
    controls.clutch = Math.max(0, 1 - (time - shift - (gear === 1 ? 0.12 : 0.24)) / (gear === 1 ? 0.5 : 0.13));
    const full =
      rpm < best
        ? peak * (0.69 + (0.31 * rpm) / best)
        : rpm < rated
          ? peak + ((high - peak) * (rpm - best)) / (rated - best)
          : high - (rpm - rated) * 0.041;
    // The driver feels the mean speed of the two rear wheels through the open differential.
    const rear = (car.wheels[2].speed * car.wheels[2].radius + car.wheels[3].speed * car.wheels[3].radius) / 2;
    const pedal = gear === 1 ? Math.max(0.3, 1 - 0.08 * Math.max(0, rear - car.speed - 1.5)) : 1;
    const engine = gear === 1 && time < 0.45 ? Math.min(full, (320 - crankSpeed) * 5) : controls.clutch > 0.2 && gear > 1 ? -52 : full * pedal;
    crankSpeed += (dt * (engine - car.step(dt, crankSpeed, controls, faults))) / 0.16;
    const kph = car.speed * 3.6;
    if (!hundred && kph >= 100) hundred = time;
    if (!kilometre && car.z >= 1000) kilometre = time;
    top = Math.max(top, kph);
  }
  return { hundred, kilometre, top, crankSpeed, car };
}

function roadTest(spec: CarSpec) {
  const brake = rolling(spec, 100 / 3.6);
  const bend = rolling(spec, 8);
  const coast = rolling(spec, 100 / 3.6);
  const controls = pedals();
  const faults = {};
  controls.gear = 'N';
  controls.brake = 1;
  for (let i = 0; i < 10 / dt && brake.speed > 0.05; i++) brake.step(dt, 0, controls, faults);
  controls.brake = 0;
  for (let i = 0; i < 10 / dt; i++) coast.step(dt, 0, controls, faults);
  controls.steering = -0.25;
  for (let i = 0; i < 3 / dt; i++) bend.step(dt, 0, controls, faults);
  const lateral = bend.speed * bend.yawRate;
  controls.steering = -1;
  for (let i = 0; i < 1 / dt; i++) bend.step(dt, 0, controls, faults);
  const radius = wheelbase / Math.tan(bend.wheels[1].steer);
  return { stop: brake.z, coast: coast.speed * 3.6, lateral, circle: 2 * Math.hypot(radius, wheelbase) };
}
if (process.argv[1].endsWith('driving.ts')) {
  console.log(
    'Simulated / Corsa. Seconds to 100 and 1 km, top km/h, stop m, circle m / Ford, coast km/h after 10 s, turn m/s², km/h per 1000 rpm / Corsa',
  );
  for (const [i, spec] of cars.entries()) {
    const test = tests.find((measurement) => measurement.index === i);
    const acceleration = run(spec);
    const handling = roadTest(spec);
    const pair = (value: number, ref?: number) => value.toFixed(2) + '/' + (ref ?? '-') + (ref && Math.abs(value / ref - 1) > 0.08 ? '!' : '');
    if (!Number.isFinite(acceleration.top + handling.stop + handling.lateral + handling.circle) || !acceleration.hundred || !acceleration.kilometre)
      throw Error(spec.id);
    console.log(
      spec.id,
      pair(acceleration.hundred, test?.hundred),
      pair(acceleration.kilometre, test?.kilometre),
      pair(acceleration.top, test?.top),
      pair(handling.stop, test?.stop),
      pair(handling.circle, spec.circle),
      handling.coast.toFixed(1),
      handling.lateral.toFixed(2),
      spec.ratios
        .slice(2)
        .map((ratio) => ((1000 * Math.PI * 0.12 * acceleration.car.wheels[2].radius) / (spec.axle * ratio)).toFixed(2))
        .join(','),
      test?.perThousand.join(',') ?? '-',
    );
  }
}
