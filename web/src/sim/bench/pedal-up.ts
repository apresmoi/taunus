// Whether an engine comes back to idling when somebody lets go of the pedal, after holding it and after a quick push, in
// neutral and at a hard stop on the road: the least and the last revs.
// node run.mjs src/sim/bench/pedal-up.ts [version]

import { Driver } from '../../running/driver';
import { NO_WISHES } from '../../running/orders';
import { Machine, makeVoices } from '../machine';
import { route, start } from '../road';

const RATE = 24000;
const versions = process.argv[2] ? [process.argv[2]] : ['ar-1974-l-saloon-4', 'ar-1981-gt-coupe', 'ar-1979-gt-sp-coupe', 'ar-1983-gt-sp5-coupe'];
/** So long the pedal is down, and how far. */
const pushes = [[0.3, 0.5], [0.3, 1], [0.7, 1], [3, 0.1], [3, 1]];

for (const version of versions) {
  for (const drives of [false, true]) {
    const row = pushes.map(([seconds, throttle]) => {
      const machine = new Machine({ version, rate: RATE, road: drives ? route : undefined });
      const driver = new Driver(machine);
      const voices = makeVoices(1);
      let least = Infinity;
      const rpm = () => (machine.engine.motion.speed * 30) / Math.PI;
      const run = (time: number) => {
        least = Infinity;
        for (let i = 0; i < time * RATE; i++) {
          driver.step(machine.dt);
          machine.step(voices, 0);
          least = Math.min(least, rpm());
        }
      };
      if (drives) machine.car.put(start.x, start.z, start.heading);
      machine.controls.handbrake = 0;
      driver.startUp();
      run(3);
      const gear = drives ? null : 'N';
      driver.wishes = { ...NO_WISHES, gear, throttle };
      run(seconds);
      const from = rpm();
      driver.wishes = { ...NO_WISHES, gear, brake: 1 };
      run(6);
      return `${from.toFixed(0)}, ${least.toFixed(0)}, ${rpm().toFixed(0)}`;
    });
    console.log(version.padEnd(22), (drives ? 'on the road' : 'in neutral').padEnd(12), row.join(' | '));
  }
}
