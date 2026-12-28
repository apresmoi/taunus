// Compare shaft lag and impacts as belt tension falls. The final run measures drift after a break.
// Run node run.mjs src/sim/bench/belt.ts

import { TimingBelt, spanFrequency } from '../belt';
import { valves } from '../valves';
import type { Motion } from '../types';

console.log('129 teeth, 19:38. One tooth', 720 / 38, 'crank degrees. Tension N, string Hz, swing pp degrees, blows, jumps');
for (const fraction of [1, 0.5, 0.2, 0.1, 0]) {
  const belt = new TimingBelt({ beltTension: fraction });
  const dt = 1 / 48000;
  const speed = 100 * Math.PI;
  const motion = { speed, lift: new Float64Array(8), valveSpeed: new Float64Array(8) } as Motion;
  const now = { dt, speed, crank: 0, camshaftMoment: 0, auxiliaryMoment: 2 };
  let highest = -Infinity;
  let lowest = Infinity;
  let hits = 0;
  for (let i = 0; i < 96000; i++) {
    belt.step(now);
    motion.camshaft = belt.camshaft;
    now.camshaftMoment = valves(motion, dt, 1, {}) * Number(i > 0);
    if (i > 4800) {
      const lag = ((((now.crank - motion.camshaft - (belt.slipped * 720) / 38) % 720) + 1080) % 720) - 360;
      highest = Math.max(highest, lag);
      lowest = Math.min(lowest, lag);
      if (belt.blow) hits++;
    }
    now.crank = (now.crank + (speed * dt * 180) / Math.PI) % 720;
  }
  console.log(190 * fraction, spanFrequency(190 * fraction).toFixed(1), (highest - lowest).toFixed(2), hits, belt.jumps);
  const start = performance.now();
  for (let i = 0; i < 480000; i++) {
    now.crank = (now.crank + 0.375) % 720;
    belt.step(now);
  }
  console.log((performance.now() - start) / 480, 'us');
}

const faults = { beltTeeth: 1, beltTorn: false, beltTension: 0 };
const test = new TimingBelt(faults);
const input = { dt: 1 / 48000, speed: 120, crank: 90, camshaftMoment: 0, auxiliaryMoment: 1 };
test.step(input);
console.log('Installed lag', 90 - test.camshaft);
for (let i = 0; i < 48000; i++) {
  input.crank = (input.crank + (input.speed * input.dt * 180) / Math.PI) % 720;
  input.camshaftMoment = 18 * Math.sin((2 * input.crank * Math.PI) / 180);
  test.step(input);
}
console.log('Jumps under alternating 18 Nm', test.jumps);
faults.beltTorn = true;
let stopped = 0;
for (let i = 0; i < 144000; i++) {
  input.crank = (input.crank + (input.speed * input.dt * 180) / Math.PI) % 720;
  input.camshaftMoment = 3 * Math.sin((test.camshaft * Math.PI) / 90);
  test.step(input);
  if (i === 120000) stopped = test.camshaft;
}
console.log('Torn, final half second drift', ((test.camshaft - stopped + 1080) % 720) - 360, 'pump rad/s', test.pumpSpeed);
