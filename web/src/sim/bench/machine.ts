// Starts the whole car, lets it idle, and gives it some throttle: node run.mjs src/sim/bench/machine.ts [version] [warm | degrees Celsius] [choke]

import { Machine, makeVoices } from '../machine';

const [version = 'ar-1983-gt-sp5-coupe', heat = 'warm', choke = '0'] = process.argv.slice(2);
const machine = new Machine({ version, start: heat === 'warm' ? 'warm' : Number(heat) + 273.15 });
const { controls, engine, electrics, ignition, carburettor, petrol, cooling, oil } = machine;
const voices = makeVoices(4800);
const rpm = () => (engine.motion.speed * 30) / Math.PI;
controls.choke = Number(choke);

function show(seconds: number, change: () => void = () => {}) {
  change();
  for (let i = 0; i < seconds * 10; i++) {
    let [low, high, air, fuel, vacuum, peak] = [1e9, 0, 0, 0, 0, 0];
    for (let k = 0; k < 4800; k++) {
      machine.step(voices, k);
      low = Math.min(low, rpm());
      high = Math.max(high, rpm());
      air += carburettor.air / 4800;
      fuel += (carburettor.vapour + engine.film.evaporated) / 4800;
      vacuum += (101325 - engine.pipes.inlet.pressure) / 4800;
      for (const { pressure } of engine.cylinders) peak = Math.max(peak, pressure);
    }
    const loud = (voice: 'tailpipe' | 'intake' | 'engine') =>
      (20 * Math.log10(Math.sqrt(voices[voice].reduce((sum, pressure) => sum + pressure * pressure, 0) / 4800) / 2e-5 + 1e-9)).toFixed(0);
    if (i % 5 === 4)
      console.log(
        [
          machine.time.toFixed(1),
          `${low.toFixed(0)}-${high.toFixed(0)} rpm`,
          `${(vacuum / 1000).toFixed(0)} kPa`,
          `${(air / fuel).toFixed(1)}:1`,
          `${(peak / 1e5).toFixed(0)} bar`,
          `${ignition.advance.toFixed(0)} deg`,
          `${electrics.voltage.toFixed(1)} V`,
          `${electrics.starterCurrent.toFixed(0)} A`,
          `level ${(petrol.level * 1000).toFixed(1)} mm`,
          `oil ${(oil.pressure / 1e5).toFixed(1)} bar`,
          `water ${(cooling.water - 273).toFixed(0)}`,
          `film ${(engine.film.mass * 1000).toFixed(1)} g`,
          `tail ${loud('tailpipe')} intake ${loud('intake')} engine ${loud('engine')} dB`,
        ].join('  '),
      );
  }
}

controls.key = 'start';
let cranked = 0;
while (cranked < 6 && engine.motion.speed < 60) {
  machine.run(480, voices);
  cranked += 0.01;
}
console.log(`started after ${cranked.toFixed(2)} s`);
show(6, () => (controls.key = 'on'));
show(2, () => (controls.throttle = 0.12));
show(2, () => (controls.throttle = 0));
show(1, () => (controls.throttle = 1));
show(3, () => (controls.throttle = 0));
show(2, () => (controls.key = 'off'));
