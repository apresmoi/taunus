// Compare mixture and circuit flows against the idle, cruise and full load targets.
// Run node run.mjs src/sim/bench/carburettor.ts

import { Carb, type Model } from '../carburettor';
import { Petrol, WallFilm } from '../petrol';
import type { Faults } from '../types';

const dt = 1 / 48000;
function run(model: Model, name: string, pedal: number, vacuum: number, rpm: number, faults: Faults = {}, choke = 0) {
  const carb = new Carb(model, faults);
  const film = new WallFilm();
  const feed = new Petrol(faults);
  const cold = rpm === 180;
  const reversal = name === 'reversal';
  const snap = name.startsWith('snap');
  const above = { pressure: 101325, temperature: 295, fuel: 0, burnt: 0 };
  const now = { dt, above, below: { ...above }, level: 0, throttle: 0, choke, temperature: cold ? 278 : 335 };
  let spit = 0;
  let air = 0;
  let fuel = 0;
  let idle = 0;
  let progression = 0;
  let main = 0;
  let power = 0;
  let pump = 0;
  let depression = 0;
  const samples = snap ? 4800 : 48000;
  const warmup = cold ? 0 : 96000;
  const start = performance.now();
  for (let i = 0; i < warmup + samples; i++) {
    const angle = i * dt * rpm * 6;
    const before = snap && i < warmup;
    now.throttle = before ? 0 : pedal;
    // Four induction events per two turns. The flow bench holds the downstream pressure fixed.
    now.below.pressure = above.pressure - (before ? 56000 : vacuum * (1 + (reversal ? 1.3 : 0.25) * Math.sin((angle * Math.PI) / 90)));
    now.level = feed.level;
    carb.step(now);
    feed.step(dt, angle % 720, now.temperature, carb.drawn);
    const carried = carb.vapour + film.step(dt, carb.drops + feed.overflow, now.temperature);
    if (i < warmup) continue;
    air += carb.air;
    fuel += carried;
    for (const barrel of carb.barrels) {
      spit += barrel.spit;
      idle += barrel.idle;
      progression += barrel.progression;
      main += barrel.main;
      power += barrel.power;
      pump += barrel.squirt;
    }
    depression += above.pressure - carb.barrels[0].venturi;
  }
  const time = ((performance.now() - start) * 1000) / (warmup + samples);
  console.log(
    model,
    name,
    pedal,
    (air / fuel).toFixed(2),
    ...[air, idle, progression, main, power, pump, spit].map((x) => ((1000 * x) / samples).toFixed(3)),
    (depression / samples).toFixed(),
    time.toFixed(3),
  );
}
console.log(
  'Idle 12.5–13.5, cruise 14.5–16, full 12.5–13. Pedal, delivered AFR, g/s air idle progression main power pump spit, primary Pa, µs/step',
);
for (const model of ['galileo', 'solex', 'sp', 'sp5'] as const) {
  for (const speed of [0, 1]) {
    console.log(speed ? 'Pulsating' : 'Fixed pressure');
    run(model, 'idle', 0, 56000, speed * 750);
    run(model, 'progression', 0.08, 48000, speed * 1500);
    run(model, 'cruise', 0.2, 38000, speed * 2400);
    run(model, 'full', 1, 5000, speed * 5000);
  }

  run(model, 'reversal', 1, 800, 900);
  const size = new Carb(model).barrels[0].jet;
  const increment = 0.025 / Math.sqrt(size / (Math.PI * 0.25e-6));
  run(model, 'smaller', 1, 5000, 5000, { mainJet: 1 - increment });
  run(model, 'larger', 1, 5000, 5000, { mainJet: 1 + increment });
  run(model, 'snap', 0.4, 14000, 2000);
  run(model, 'snap-dead', 0.4, 14000, 2000, { deadAcceleratorPump: true });
  run(model, 'cold', 0, 9000, 180);
  run(model, 'choke', 0, 9000, 180, {}, 1);
  run(model, 'high', 0.2, 38000, 2400, { floatHigh: 0.005 });
  run(model, 'blocked', 0, 56000, 750, { idleJet: 0 });
}
