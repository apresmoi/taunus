// Starts three cars at ten temperatures, and prints their revs and their mixture every two seconds after that.
// node run.mjs src/sim/bench/cold.ts

import { Driver } from '../../running/driver';
import { Machine, makeVoices } from '../machine';

for (const version of ['ar-1983-gt-sp5-coupe', 'ar-1974-l-saloon-4', 'ar-1975-gt-coupe'])
  for (const celsius of [-5, 5, 12, 20, 30, 40, 50, 58, 66, 75]) {
    const machine = new Machine({ version, rate: 24000, start: 273 + celsius });
    const driver = new Driver(machine);
    const voices = makeVoices(1);
    const rpm = () => (machine.engine.motion.speed * 30) / Math.PI;
    driver.startUp();
    let seconds = 0;
    do {
      driver.step(machine.dt);
      machine.step(voices, 0);
      seconds += machine.dt;
    } while (machine.controls.key !== 'on' && seconds < 12);
    if (machine.controls.key !== 'on') throw Error(version + ' failed to start at ' + celsius);
    const caught = rpm() > 480; // The driver also releases the key after an unsuccessful attempt.
    const say: string[] = [];
    for (let k = 0; k < 6; k++) {
      let air = 0;
      let fuel = 0;
      for (let i = 0; i < 24000 * 2; i++) {
        driver.step(machine.dt);
        machine.step(voices, 0);
        air += machine.carburettor.air;
        fuel += machine.carburettor.vapour + machine.engine.film.evaporated;
      }
      say.push(`${rpm().toFixed(0)}@${(air / fuel).toFixed(1)}`);
    }
    console.log(
      version.slice(3),
      celsius,
      'choke',
      machine.engine.carbNow.choke.toFixed(2),
      caught ? `caught ${seconds.toFixed(1)} s` : 'gave up',
      say.join(' '),
      'water',
      (machine.cooling.water - 273).toFixed(0),
    );
  }
