// Compare idle speed, vacuum and mixture across model years with the stock throttle stop.
// Run node run.mjs src/sim/bench/idle-stop.ts

import { cars } from '../cars';
import { Machine, makeVoices } from '../machine';

console.log('Warm idle target 750 rpm, vacuum ranges in README.md');
const voices = makeVoices(4800);
for (const id of [
  'ar-1974-l-saloon-4',
  'ar-1981-l-saloon-4',
  'ar-1974-gxl-saloon-4',
  'ar-1981-ghia-saloon-4',
  'ar-1979-gt-sp-coupe',
  'ar-1983-gt-sp5-coupe',
]) {
  const idleStop = 1;
  const machine = new Machine({ version: id, faults: { idleStop } });
  const { controls, engine, carburettor } = machine;
  controls.key = 'start';
  let seconds = 0;
  while (seconds < 4 && (seconds < 0.4 || engine.motion.speed < 60)) {
    machine.run(4800, voices);
    seconds += 0.1;
  }
  controls.key = 'on';
  for (let i = 0; i < 80; i++) machine.run(4800, voices);
  let [low, high, sum, vacuum, air, fuel] = [1e9, 0, 0, 0, 0, 0];
  for (let i = 0; i < 96000; i++) {
    machine.step(voices, i % 4800);
    const rpm = (engine.motion.speed * 30) / Math.PI;
    low = Math.min(low, rpm);
    high = Math.max(high, rpm);
    sum += rpm / 96000;
    vacuum += (101325 - engine.pipes.inlet.pressure) / 96000;
    air += carburettor.air;
    fuel += carburettor.vapour + engine.film.evaporated;
  }
  console.log(
    id,
    cars.find((car) => car.id === id)!.variant,
    'stop',
    idleStop,
    `started in ${seconds.toFixed(1)} s, ${sum.toFixed(0)} rpm (${low.toFixed(0)}-${high.toFixed(0)}), ${(vacuum / 1000).toFixed(1)} kPa, ${(air / fuel).toFixed(1)}:1, ${machine.ignition.advance.toFixed(0)} deg`,
  );
}
