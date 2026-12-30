// The driver of the website takes the car out: from standing to 100 km/h, and once round the road by themselves.
// node run.mjs src/sim/bench/driver.ts [version] [seconds]

import { Driver } from '../../running/driver';
import { NO_WISHES } from '../../running/orders';
import { Machine, makeVoices } from '../machine';
import { along, route, start } from '../road';

const [version = 'ar-1983-gt-sp5-coupe', most = '60'] = process.argv.slice(2);
const machine = new Machine({ version, road: route, rate: 24000 });
const driver = new Driver(machine);
const voices = makeVoices(1);
const { car, controls, engine } = machine;
const rpm = () => (engine.motion.speed * 30) / Math.PI;

function drive(seconds: number, say: number, until: () => boolean = () => false) {
  for (let i = 0; i < seconds * 24000; i++) {
    driver.step(machine.dt);
    machine.step(voices, 0);
    if (say && i % (24000 * say) === 0) {
      const { metres, left } = along(car.x, car.z);
      console.log(
        machine.time.toFixed(1),
        's',
        `${(car.speed * 3.6).toFixed(0)} km/h`,
        `${rpm().toFixed(0)} rpm`,
        `gear ${controls.gear}`,
        `clutch ${controls.clutch.toFixed(2)}`,
        `gas ${controls.throttle.toFixed(2)}`,
        `brake ${controls.brake.toFixed(2)}`,
        `${metres.toFixed(0)} m, ${left.toFixed(2)} left`,
        `roll ${((car.roll * 180) / Math.PI).toFixed(1)}`,
        `bowl ${(machine.petrol.level * 1000).toFixed(1)} mm`,
        `${machine.electrics.voltage.toFixed(1)} V`,
        `water ${(machine.cooling.water - 273).toFixed(0)}`,
        `oil ${(machine.oil.pressure / 1e5).toFixed(1)}`,
        `clutch ${(car.drive.temperature - 273).toFixed(0)}`,
      );
    }
    if (until()) return;
  }
}

car.put(start.x, start.z, start.heading);
controls.key = 'start';
drive(4, 0, () => rpm() > 500 && machine.time > 0.5);
controls.key = 'on';
controls.handbrake = 0;
drive(2, 0);
driver.wishes = { ...NO_WISHES, gear: null, steers: true, throttle: 1 };
const from = machine.time;
drive(25, 1, () => car.speed > 100 / 3.6);
console.log(`0 to 100 km/h in ${(machine.time - from).toFixed(1)} s`);
driver.wishes = { ...NO_WISHES, gear: null, steers: true, pace: 25 };
drive(Number(most), 5);
driver.wishes = { ...NO_WISHES, gear: null, brake: 1 };
drive(6, 0.5);
