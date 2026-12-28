// Whether the car behaves the same in steps twice as long, as slow computers need it: node run.mjs src/sim/bench/half-rate.ts

import { Machine, makeVoices } from '../machine';

for (const rate of [48000, 32000, 24000]) {
  const machine = new Machine({ version: 'ar-1983-gt-sp5-coupe', rate });
  const { controls, engine } = machine;
  const voices = makeVoices(rate / 100);
  const rpm = () => (engine.motion.speed * 30) / Math.PI;
  let vacuum = 0;
  const run = (seconds: number) => {
    vacuum = 0;
    const from = performance.now();
    let sum = 0;
    for (let i = 0; i < seconds * 100; i++) {
      machine.run(rate / 100, voices);
      vacuum += (101325 - engine.pipes.inlet.pressure) / seconds / 100000;
      sum += rpm() / seconds / 100;
    }
    return { rpm: sum.toFixed(0), kPa: vacuum.toFixed(1), load: ((performance.now() - from) / 1000 / seconds).toFixed(3) };
  };
  controls.key = 'start';
  let cranked = 0;
  while (cranked < 6 && engine.motion.speed < 60) {
    run(0.01);
    cranked += 0.01;
  }
  controls.key = 'on';
  run(3);
  const idle = run(3);
  controls.throttle = 0.1;
  run(2);
  const faster = run(1);
  controls.throttle = 1;
  const before = engine.motion.speed;
  const from = machine.time;
  while (rpm() < 4500 && machine.time < from + 5) run(0.01);
  console.log(
    rate,
    `caught after ${cranked.toFixed(2)} s, idle`,
    idle,
    'a little throttle',
    faster,
    `to 4500 rpm from ${((before * 30) / Math.PI).toFixed(0)} in ${(machine.time - from).toFixed(2)} s`,
  );
}
