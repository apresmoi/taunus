// Run node run.mjs src/sim/bench/fingerprint.ts twice and compare the lines on the same runtime.
// Each digest covers one tenth of a second of all eleven voices followed by the complete instrument row.
// The bytes retain even signed zero and the low bits lost when printing decimal readings.

import { createHash } from 'node:crypto';
import { Driver } from '../../running/driver';
import { NO_WISHES } from '../../running/orders';
import { Machine, makeVoices } from '../machine';
import { route, start } from '../road';
import { look, WIDTH } from '../sight';
import { type Faults, VOICES } from '../types';

const saloon = 'ar-1974-l-saloon-4';
const coupe = 'ar-1975-gt-coupe';
const sport = 'ar-1983-gt-sp5-coupe';

// Deliberately exaggerated test inputs. Each group is removed again before the run ends.
const cases: [string, string, Faults?][] = [
  ['cold', saloon],
  ['warm', coupe],
  ['blips', sport],
  ['spark', coupe, { deadPlug: [true], weakCoil: 0.8, burntPoints: 0.2, pointsGap: 0.0004, stuckAdvance: true, advance: -50 }],
  ['fuel', saloon, { mainJet: 0.8, idleJet: 1.2, idleMixture: 1, floatHigh: 0.002, deadAcceleratorPump: true, weakFuelPump: 0.5 }],
  ['gas', sport, { airFilter: 0.7, exhaust: 0.6, exhaustLeak: 0.0001, vacuumLeak: 0.000003, wornRings: [0.000001], burntValve: [0.000002] }],
  ['load', sport, { battery: 0.6, deadAlternator: true, badEarth: 0.1, oilLevel: 0.6, wornBearings: 0.3, fanBelt: 0.5 }],
  ['belt', coupe, { beltTorn: true, beltTension: 0, beltTeeth: 1 }],
  ['road', sport, { tyrePressure: [82000, 165000, 165000, 165000], wornClutch: 0.2, wornDampers: 0.4, axlePlay: 0.2 }],
];

for (const [name, version, faults] of cases) {
  const driving = name === 'road';
  for (const rate of driving ? [48000, 24000] : [48000]) {
    const machine = new Machine({ version, rate, start: name === 'cold' ? 283 : 'warm', road: driving ? route : undefined });
    if (driving) machine.car.put(start.x, start.z, start.heading);
    const driver = new Driver(machine);
    driver.startUp();
    const samples = rate / 10;
    const voices = makeVoices(samples);
    const row = new Float32Array(WIDTH);
    for (let tenth = 0; tenth < (driving ? 50 : 30); tenth++) {
      if (driving && tenth === 12) {
        machine.controls.handbrake = 0;
        driver.wishes = { ...NO_WISHES, gear: null, steers: true, throttle: 1 };
      }
      if (name === 'blips') driver.wishes = { ...NO_WISHES, throttle: tenth >= 12 && tenth % 8 < 3 ? 0.6 : 0 };
      if (faults && tenth === 17) machine.change(faults);
      if (faults && tenth === 25) machine.change({});
      for (let i = 0; i < samples; i++) {
        driver.step(machine.dt);
        machine.step(voices, i);
      }
      look(machine, row);
      const hash = createHash('sha256');
      for (const voice of VOICES) hash.update(voices[voice]);
      console.log(name, rate, ((tenth + 1) / 10).toFixed(1), hash.update(row).digest('hex'));
    }
  }
}
