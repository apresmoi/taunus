// Time one simulated second at idle and at 35% throttle in neutral.
// Run node run.mjs src/sim/bench/machine-speed.ts

import { Machine, makeVoices } from '../machine';

const machine = new Machine({ version: 'ar-1983-gt-sp5-coupe' });
const voices = makeVoices(480);
const run = (seconds: number) => {
  const from = performance.now();
  for (let i = 0; i < seconds * 100; i++) machine.run(480, voices);
  return (performance.now() - from) / 1000 / seconds;
};
console.log('Whole car at 48 kHz, budget 0.35 s per simulated second');
machine.controls.key = 'start';
run(1.6);
machine.controls.key = 'on';
run(3);
console.log(`idling at ${((machine.engine.motion.speed * 30) / Math.PI).toFixed(0)} rpm: ${run(4).toFixed(3)} s for a second`);
machine.controls.throttle = 0.35;
run(3);
console.log(`at ${((machine.engine.motion.speed * 30) / Math.PI).toFixed(0)} rpm: ${run(4).toFixed(3)} s for a second`);
