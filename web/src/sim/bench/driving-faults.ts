// Check how wear changes launch, steering and suspension relative to a sound car.
// Run node run.mjs src/sim/bench/driving-faults.ts

import { cars } from '../cars';
import { dt, pedals, rolling, run } from './driving';
import type { Faults } from '../types';

function test(faults: Faults) {
  const car = rolling(cars[9], 16);
  const controls = pedals();
  controls.gear = 'N';
  car.road = (_x, z, ground) => {
    // Both axles cross a 35 mm raised strip.
    const phase = Math.PI * (z - 6);
    ground.height = phase > 0 && phase < 2 * Math.PI ? 0.0175 * (1 - Math.cos(phase)) : 0;
    ground.nz = phase > 0 && phase < 2 * Math.PI ? -0.0175 * Math.PI * Math.sin(phase) : 0;
  };
  let bounce = 0;
  for (let i = 0; i < 3 / dt; i++) {
    car.step(dt, 0, controls, faults);
    if (i * dt > 0.8) bounce += car.vertical ** 2 * dt;
  }
  const launch = run(cars[9], faults, 4);
  const slip = Math.abs(launch.crankSpeed - launch.car.drive.input);
  const result = {
    pull: car.x,
    bounce: Math.sqrt(bounce / 2.2),
    corner: car.wheels[0].cornering,
    slip,
    speed: launch.car.speed,
  };
  console.log(
    'Drift m, vertical RMS m/s, front left N/rad, slip rad/s, launch m/s',
    Object.values(result)
      .map((value) => value.toFixed(3))
      .join(' '),
  );
  return result;
}

const standard = test({});
const soft = test({ tyrePressure: [60000, 165000, 165000, 165000] });
const worn = test({ wornClutch: 0.95 });
const loose = test({ wornDampers: 0.9 });
if (!(
  soft.pull > standard.pull &&
  soft.corner < standard.corner &&
  loose.bounce > standard.bounce &&
  worn.slip > standard.slip &&
  worn.speed < standard.speed
))
  throw Error('Unexpected fault response');

function disc(warpedDiscs: number) {
  const car = rolling(cars[9], 22);
  const controls = pedals();
  const fault = { warpedDiscs };
  controls.brake = 0.45;
  controls.gear = 'N';
  let shake = 0;
  for (let i = 0; i < 1 / dt; i++) {
    car.step(dt, 0, controls, fault);
    shake += dt * car.steeringMoment ** 2;
  }
  return Math.sqrt(shake);
}

const shake = disc(1);
console.log('Steering RMS with warped discs, Nm', shake.toFixed(3));
if (!(shake > disc(0) + 0.01)) throw Error('No steering feedback');

for (const gear of ['1', 'R'] as const) {
  const car = rolling(cars[9], 0);
  const controls = pedals();
  const fault = {};
  controls.gear = gear;
  for (let i = 0; i < 96000; i++) {
    controls.clutch = Math.min(1, Math.max(0, 1.5 - i / 24000));
    car.step(1 / 48000, 160, controls, fault);
  }
  console.log(gear, car.speed.toFixed(2), 'm/s');
  if (!(car.speed * (gear === '1' ? 1 : -1) > 1)) throw Error('Wrong direction');
}
