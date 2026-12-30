// Repeatable manoeuvres at the audio rate. The kerb and vertical curve are synthetic test fixtures.
import { at, bridge, crossings, route } from '../road';
import { cars, wheelbase } from '../cars';
import { pedals, rolling } from './driving';
import { makeVoices } from '../machine';
import type { Faults } from '../types';

export function manoeuvre(kind: 'circle' | 'limit' | 'change' | 'split' | 'kerb' | 'crest' | 'ditch' | 'wall' | 'post' | 'rail' | 'joint') {
  const car = rolling(cars[9], kind === 'split' ? 0 : kind === 'ditch' ? 40 : kind === 'crest' ? 32 : 16);
  const controls = pedals();
  const faults: Faults = {};
  const voices = makeVoices(1);
  const dt = 1 / 48000;
  controls.gear = 'N';
  if (kind === 'split') {
    controls.gear = '1';
    car.road = (x, _z, ground) => {
      ground.surface = x < 0 ? 'gravel' : 'asphalt';
    };
  }
  if (kind === 'kerb')
    car.road = (x, z, ground) => {
      ground.height = x > 0 && z >= 8 ? 0.14 : 0;
    };
  if (kind === 'crest')
    car.road = (_x, z, ground) => {
      const phase = Math.max(0, Math.min(2 * Math.PI, ((z - 5) * Math.PI) / 16));
      ground.height = 0.85 * (1 - Math.cos(phase));
      ground.nz = ((-0.85 * Math.PI) / 16) * Math.sin(phase);
      ground.ny = Math.sqrt(1 - ground.nz ** 2);
    };
  if (kind === 'ditch' || kind === 'wall' || kind === 'post' || kind === 'rail' || kind === 'joint') {
    const spot = at(kind === 'ditch' ? 103 : kind === 'wall' ? bridge[0] + 15 : kind === 'post' ? 131 : kind === 'rail' ? crossings[0] - 7 : bridge[0] - 7, 0);
    const speed = car.speed;
    car.road = route;
    car.put(spot.x, spot.z, spot.heading + (kind === 'ditch' ? -0.5 : kind === 'wall' ? Math.PI / 2 : kind === 'post' ? -Math.PI / 2 : 0));
    car.speed = speed;
    for (const wheel of car.wheels) wheel.speed = speed / wheel.radius;
    car.drive.carrier = car.wheels[2].speed;
    car.drive.pinion = car.drive.output = car.drive.carrier * car.spec.axle;
  }
  let air = 0,
    roll = 0,
    load = 0,
    spin = 0,
    sound = 0,
    lateral = 0,
    gradient = 0;
  const seconds = kind === 'ditch' ? 9 : kind === 'split' ? 1 : 3;
  for (let i = 0; i < seconds / dt; i++) {
    const time = i * dt;
    if (kind === 'circle' || kind === 'limit') {
      // A tow through the centre of gravity holds the skidpad speed without adding yaw torque.
      car.speed = 16;
      controls.steering = -Math.min(1, time) * (kind === 'circle' ? 0.09 : 0.22);
    }
    if (kind === 'change') controls.steering = time < 2 ? -0.095 * Math.sin(Math.PI * time) : 0;
    if (kind === 'split') controls.clutch = Math.max(0, 1 - time * 2);
    const previous = car.lateral;
    car.step(dt, kind === 'split' ? 220 : 0, controls, faults, voices);
    const [one, two, three, four] = car.wheels;
    if (one.load + two.load + three.load + four.load === 0) air += dt;
    roll = Math.max(roll, Math.abs(car.roll));
    load = Math.max(load, one.load);
    spin = Math.max(spin, four.speed - three.speed);
    sound = Math.max(sound, Math.abs(voices.body[0]));
    if (time > 2.5 && (kind === 'circle' || kind === 'limit')) {
      const acceleration = (car.speed * car.yawRate + (car.lateral - previous) / dt) / 9.81;
      lateral += acceleration * dt * 2;
      gradient += (car.rack - Math.atan((wheelbase * car.yawRate) / car.speed)) * dt * 2;
    }
  }
  return { car, faults, air, roll, load, spin, sound, lateral, gradient: lateral ? (gradient * 180) / Math.PI / lateral : 0 };
}

if (process.argv[1].endsWith('/body.ts')) {
  console.log('Test, g, deg/g, x, unloaded s, roll rad, left N, spin rad/s, peak Pa, up, speed, crush m, broken');
  for (const kind of ['circle', 'limit', 'change', 'split', 'kerb', 'crest', 'ditch', 'wall', 'post', 'rail', 'joint'] as const) {
    const { car, air, roll, load, spin, sound, lateral, gradient } = manoeuvre(kind);
    console.log(
      kind,
      ...[lateral, gradient, car.x, air, roll, load, spin, sound, car.yy, car.speed, car.crushed.front, car.wreckage.struck.filter(({ how }) => how !== 'shaken').length].map((value) =>
        value.toFixed(3),
      ),
    );
  }
}
