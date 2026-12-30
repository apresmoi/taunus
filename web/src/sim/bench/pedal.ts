// How far the engine revs without a load, and how rich it runs, for every little way of the pedal: it has to rise without a hole.
// node run.mjs src/sim/bench/pedal.ts [version]

import { Driver } from '../../running/driver';
import { NO_WISHES } from '../../running/orders';
import { Machine, makeVoices } from '../machine';

const RATE = 24000;
const PEDALS = [0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.1, 0.12, 0.15, 0.2, 0.3];
const versions = process.argv[2] ? [process.argv[2]] : ['ar-1974-l-saloon-4', 'ar-1974-gxl-saloon-4', 'ar-1979-gt-sp-coupe', 'ar-1981-ghia-saloon-4', 'ar-1983-gt-sp5-coupe'];

for (const version of versions) {
  const machine = new Machine({ version, rate: RATE });
  const driver = new Driver(machine);
  const voices = makeVoices(1);
  const { engine, carburettor } = machine;
  let [turns, air, petrol, vacuum] = [0, 0, 0, 0];
  function run(seconds: number) {
    [turns, air, petrol, vacuum] = [0, 0, 0, 0];
    for (let i = 0; i < seconds * RATE; i++) {
      driver.step(machine.dt);
      machine.step(voices, 0);
      turns += (engine.motion.speed * machine.dt) / (2 * Math.PI);
      for (const barrel of carburettor.barrels) {
        air += barrel.air;
        petrol += barrel.petrol;
      }
      vacuum += (101325 - engine.pipes.inlet.pressure) / (seconds * RATE);
    }
  }
  driver.startUp();
  run(4);
  const out = PEDALS.map((throttle) => {
    driver.wishes = { ...NO_WISHES, throttle };
    run(2.5);
    run(1);
    return `${throttle}: ${(turns * 60).toFixed(0)} rpm ${(air / petrol).toFixed(1)} ${(vacuum / 1000).toFixed(0)} kPa`;
  });
  console.log(version, '\n  ', out.join('\n   '));
}
