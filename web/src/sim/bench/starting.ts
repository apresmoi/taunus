// Compare starts with and without choke at the same wall temperature.
// Run node run.mjs src/sim/bench/starting.ts

// A check across module boundaries. The starter has an estimated linear torque curve.
// Hold the inlet and cylinder walls cold during this short test.
import { Engine } from '../engine';
import { build } from '../builds';
import { TimingBelt } from '../belt';
import { Distributor } from '../ignition';
import { Carb } from '../carburettor';
import { dt } from './simple';

for (const choke of [0, 1]) {
  const engine = new Engine(build(), new TimingBelt(), new Distributor(), new Carb('solex'));
  engine.wall = engine.carbNow.temperature = engine.pipes.inlet.wall = 288;
  engine.carbNow.choke = choke;
  const speeds = [];
  for (let i = 0; i < 144000; i++) {
    if (i === 48000) engine.carbNow.choke *= 0.75;
    const starter = i < 72000 ? Math.max(0, 130 * (1 - engine.motion.speed / 35)) : 0;
    engine.ignitionNow.bridged = i < 72000;
    engine.ignitionNow.supply = i < 72000 ? 10 : 13.8;
    engine.step(dt, starter);
    if (i % 24000 === 23999) speeds.push(Math.round((engine.motion.speed * 30) / Math.PI));
  }
  console.log('2.3 at 15 °C, initial choke', choke, 'rpm every half second, starter released after 1.5 s', speeds);
}
