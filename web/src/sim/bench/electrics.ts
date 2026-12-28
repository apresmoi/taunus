// Check cranking, regulation and lighting against the Ford electrical ratings.
// Run node run.mjs src/sim/bench/electrics.ts [trace folder]

import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Electrics, type Switches } from '../electrics';
import type { Faults } from '../types';

const controls: Switches = {
  key: 'start',
  throttle: 0,
  choke: 0,
  clutch: 1,
  gear: 'N',
  brake: 0,
  handbrake: 1,
  steering: 0,
  headlamps: 'dipped',
  heatedWindow: false,
  heaterFan: 0,
  wipers: false,
  horn: false,
  indicators: 'off',
  compressor: false,
};
const folder = process.argv[2];
const rows = ['s,rpm,battery_V,bus_V,starter_A,starter_Nm,solenoid,lamp_V'];
const dt = 1 / 48000;
console.log('Fault, minimum battery V, peak A, mean cranking V / A / rpm after 0.5 s, engagements');
function crank(faults: Faults, trace = false) {
  const car = new Electrics(faults);
  let speed = 0;
  let angle = 0;
  let minimum = 20;
  let peak = 0;
  let volts = 0;
  let amps = 0;
  let rpm = 0;
  let clicks = 0;
  for (let k = 0; k < 48000; k++) {
    const engaged = car.bridged;
    car.step(dt, speed, controls, car.bridged ? 3 : 2);
    if (!engaged && car.bridged) clicks++;
    // Estimate 0.23 kg m², friction and two compression strokes per revolution.
    const resistance = 26 + 0.73 * speed + 50 * Math.sin(2 * angle);
    speed = Math.max(0, speed + (dt * (car.starterMoment - resistance)) / 0.23);
    angle += dt * speed;
    minimum = Math.min(minimum, car.batteryVoltage);
    peak = Math.max(peak, car.starterCurrent);
    if (k >= 24000) {
      volts += car.batteryVoltage / 24000;
      amps += car.starterCurrent / 24000;
      rpm += (speed * 30) / Math.PI / 24000;
    }
    if (trace && (folder || k % 1200 === 0))
      rows.push(
        [k * dt, (speed * 30) / Math.PI, car.batteryVoltage, car.voltage, car.starterCurrent, car.starterMoment, car.solenoid, car.lampVoltage]
          .map((x) => x.toFixed(4))
          .join(','),
      );
  }
  console.log(JSON.stringify(faults), ...[minimum, peak, volts, amps, rpm, clicks].map((x) => x.toFixed(1)));
}
crank({}, true);
for (const fault of [{ battery: 0.15 }, { battery: 0 }, { badEarth: 0.5 }, { wornStarter: 0.6 }]) crank(fault);
controls.key = 'on';
controls.heatedWindow = controls.wipers = controls.compressor = controls.radio = true;
controls.heaterFan = 1;
controls.brake = 1;
console.log('Ford A, crank rpm, loaded A, bus V, field A, crank Nm, slip');
for (const heavy of [false, true]) {
  for (const rpm of [0, 500, 700, 1000, 1500, 2000, 3000, 5000]) {
    const car = new Electrics({ battery: 0.55 }, heavy);
    const sum = [0, 0, 0, 0, 0];
    for (let k = 0; k < 48000; k++) {
      car.step(dt, (rpm * Math.PI) / 30, controls, 3);
      if (k >= 36000) {
        sum[0] += car.alternatorCurrent / 12000;
        sum[1] += car.voltage / 12000;
        sum[2] += car.fieldCurrent / 12000;
        sum[3] += car.alternatorMoment / 12000;
        sum[4] += car.slip / 12000;
      }
    }
    console.log(car.rating, rpm, ...sum.map((x) => x.toFixed(2)));
  }
}
controls.heatedWindow = controls.wipers = controls.compressor = controls.radio = false;
controls.heaterFan = controls.brake = 0;
controls.headlamps = 'off';
console.log('2000 rpm, Ford 14.2 V, measured V, charge lamp, slip');
for (const fault of [{}, { deadAlternator: true }, { fanBelt: 0.1 }, { fanBelt: 0 }]) {
  const car = new Electrics(fault);
  let volts = 0;
  for (let k = 0; k < 96000; k++) {
    car.step(dt, (2000 * Math.PI) / 30, controls, 2);
    if (k >= 48000) volts += car.voltage / 48000;
  }
  console.log(JSON.stringify(fault), volts.toFixed(2), car.chargeLamp.toFixed(2), car.slip.toFixed(2));
}
controls.headlamps = 'dipped';
controls.key = 'off';
controls.brake = 0;
for (const heavy of [false, true]) {
  const car = new Electrics({}, heavy);
  let seconds = 0;
  while (car.batteryVoltage > 10.5 && seconds < 36000) {
    car.step(0.01, 0, controls);
    seconds += 0.01;
  }
  console.log(car.capacity, 'Ah, dipped lamps to 10.5 V under load, hours', (seconds / 3600).toFixed(2));
}
if (folder) {
  mkdirSync(folder, { recursive: true });
  writeFileSync(join(folder, 'electrics.csv'), rows.join('\n'));
} else console.log(rows.join('\n'));
