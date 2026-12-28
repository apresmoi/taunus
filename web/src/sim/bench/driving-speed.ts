// Time the chassis alone at audio rate before and after clutch engagement.
// Run node run.mjs src/sim/bench/driving-speed.ts

import { rolling, pedals } from './driving';
import { cars } from '../cars';
import { VOICES, type Voices } from '../types';

console.log('Chassis at 48 kHz, first pass includes clutch engagement');
const controls = pedals();
const faults = { warpedDiscs: 0.2 };
controls.gear = '4';
controls.steering = 0.005;
const car = rolling(cars[9], 35);
const voices = Object.fromEntries(VOICES.map((name) => [name, new Float32Array(1024)])) as Voices;
for (let pass = 0; pass < 4; pass++) {
  const start = performance.now();
  for (let i = 0; i < 96000; i++) {
    controls.clutch = i < 24000 && pass === 0 ? 1 : 0;
    car.step(1 / 48000, 405, controls, faults, voices, i % 1024);
  }
  console.log(((1000 * (performance.now() - start)) / 96000).toFixed(3), 'µs/sample', car.speed.toFixed(2), 'm/s');
}
