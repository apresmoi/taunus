// Whether the car goes straight on when nobody steers, on a road that slopes to its edges, and after a push of the wheel.
// node run.mjs src/sim/bench/straight.ts [version]

import { Driver } from '../../running/driver';
import { NO_WISHES } from '../../running/orders';
import { Machine, makeVoices } from '../machine';
import { along, route, start } from '../road';

const RATE = 24000;
const machine = new Machine({ version: process.argv[2] ?? 'ar-1983-gt-sp5-coupe', rate: RATE, road: route });
const driver = new Driver(machine);
const voices = makeVoices(1);
const { car, controls } = machine;
car.put(start.x, start.z, start.heading);
controls.handbrake = 0;
driver.startUp();
for (let i = 0; i < 36 * RATE; i++) {
  const time = i / RATE;
  const steering = time > 20 && time < 20.3 ? 1 : time > 22 && time < 22.35 ? -1 : 0;
  driver.wishes = { ...NO_WISHES, gear: null, throttle: time < 3 ? 0 : 0.45, steering };
  driver.step(machine.dt);
  machine.step(voices, 0);
  if (i % (2 * RATE)) continue;
  const { metres, left } = along(car.x, car.z);
  console.log(`${time.toFixed(0).padStart(3)} s  ${(car.speed * 3.6).toFixed(0).padStart(3)} km/h  station ${metres.toFixed(0).padStart(4)}  ${left.toFixed(2)} m left of the middle, heading ${((car.yaw * 180) / Math.PI).toFixed(2)}°, wheel ${(controls.steering * 100).toFixed(1)} %`);
}
