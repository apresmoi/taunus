// Check the route seam, surface roughness and wheel loads along the road.
// Run node run.mjs src/sim/bench/road.ts

import { at, along, length, route, rough } from '../road';
import { Car, type Ground } from '../car';
import { cars } from '../cars';
import { pedals, dt } from './driving';

const ground: Ground = { height: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' };
const points = Array.from({ length: length * 4 }, (_, i) => at(i / 4, -1.8));
for (let pass = 0; pass < 3; pass++) {
  const begin = performance.now();
  for (let i = 0; i < 480000; i++) {
    const point = points[i % points.length];
    route(point.x, point.z, ground);
  }
  console.log('µs/contact', (performance.now() - begin) / 480);
}
let jump = 0;
let tilt = 0;
let error = 0;
for (const point of points) {
  route(point.x, point.z, ground);
  const { height, nx, ny, nz } = ground;
  route(point.x + 1e-5, point.z + 1e-5, ground);
  jump = Math.max(jump, Math.abs(height - ground.height));
  tilt = Math.max(tilt, Math.hypot(nx - ground.nx, ny - ground.ny, nz - ground.nz));
  error = Math.max(error, Math.abs(point.y - height));
}

const begin = at(0);
const end = at(length - 1e-6);
console.log(
  'seam m, rad',
  Math.hypot(end.x - begin.x, end.z - begin.z),
  begin.heading + Math.PI * 2 - end.heading,
  '10 µm step max m, normal change, registration m',
  jump,
  tilt,
  error,
);
if (!(jump < 0.001 && tilt < 0.01 && error < 0.001 && Math.hypot(end.x - begin.x, end.z - begin.z) < 2e-6 && Math.abs(begin.heading + Math.PI * 2 - end.heading) < 1e-6))
  throw Error('Road discontinuity');
// Hann periodograms of 100 m sections at 5 cm spacing.
for (const frequency of [0.05, 0.1, 0.2, 0.5, 1, 2, 4]) {
  let power = 0;
  for (let section = 0; section < Math.floor(length / 100); section++) {
    let real = 0;
    let imaginary = 0;
    for (let i = 0; i < 2000; i++) {
      const value = rough(section * 2000 + i) * (0.5 - 0.5 * Math.cos((Math.PI * i) / 1000));
      real += value * Math.cos((Math.PI * i * frequency) / 10);
      imaginary += value * Math.sin((Math.PI * i * frequency) / 10);
    }
    power += ((real * real + imaginary * imaginary) * 0.1) / 750 / Math.floor(length / 100);
  }
  const reference = power * 1e6 * (frequency / 0.1) ** 2;
  if (!(reference >= 64 && reference <= 256)) throw Error('Asphalt spectrum outside B to C');
  console.log('cycles/m, PSD, ISO B, C (10⁻⁶ m³)', frequency, power * 1e6, 64 * (0.1 / frequency) ** 2, 256 * (0.1 / frequency) ** 2);
}

const car = new Car(cars[9], route);
const controls = pedals();
const faults = {};
const start = at(1, -1.825);
car.put(start.x, start.z, start.heading);
let crank = 200;
let previous = 0;
let elapsed = 0;
let deviation = 0;
let minLoad = Infinity;
let maxLoad = 0;
let roll = 0;
let slip = 0;
console.log('m s km/h advised peak slip m/s roll deg load range N lane error m');
for (let i = 0; i < 1450 / dt; i++) {
  if (i % 120 === 0) {
    const point = along(car.x, car.z);
    if (previous > length - 100 && point.metres >= 1 && point.metres < 100) break;
    const look = Math.max(5, car.speed * 0.57);
    const target = at(point.metres + look, -1.825);
    const bearing = Math.atan2(target.x - car.x, target.z - car.z) - car.yaw;
    controls.steering = Math.max(-1, Math.min(1, (-11 * Math.sin(bearing)) / look));
    const difference = at(point.metres + car.speed * 0.55).speed - car.speed;
    controls.brake = Math.min(0.55, Math.max(0, -difference * 0.16));
    controls.gear = car.speed < 8 ? '1' : car.speed < 15 ? '2' : car.speed < 23 ? '3' : '4';
    controls.clutch = car.drive.gear !== Number(controls.gear) ? 1 : Math.max(0, 1 - car.speed / 5 - i * dt * 0.7);
    controls.throttle = Math.min(car.drive.gear ? Math.min(1, 0.32 + 0.06 * car.speed) : 0, Math.max(0, 0.15 + difference * 0.5));
    deviation = Math.max(deviation, Math.abs(point.left + 1.825));
    roll = Math.max(roll, (Math.abs(car.roll) * 180) / Math.PI);
    for (const wheel of car.wheels) {
      minLoad = Math.min(minLoad, wheel.load);
      maxLoad = Math.max(maxLoad, wheel.load);
      slip = Math.max(slip, Math.abs(wheel.speed * wheel.radius - car.speed));
    }
    if (Math.floor(point.metres / 250) > Math.floor(previous / 250))
      console.log(
        ...[point.metres, elapsed, car.speed * 3.6, point.speed * 3.6, slip, roll, minLoad, maxLoad, deviation].map((value) => value.toFixed(2)),
      );
    if (previous < length - 100 || point.metres > length - 100) previous = point.metres;
  }
  // Estimated torque envelope and inertia as in the driving bench.
  crank +=
    (dt *
      (Math.min(165 * controls.throttle + Math.max(0, 110 - crank) * 3, (600 - crank) * 2) -
        0.05 * crank -
        car.step(dt, crank, controls, faults))) /
    0.16;
  elapsed += dt;
}
console.log(
  'lap seconds, last station, peak slip m/s, roll degrees, load range N, lane error m',
  elapsed,
  previous,
  slip,
  roll,
  minLoad,
  maxLoad,
  deviation,
);
if (!(previous > length - 100 && elapsed < 1449 && deviation < 1.8)) throw Error('Driver left lane or stalled');
