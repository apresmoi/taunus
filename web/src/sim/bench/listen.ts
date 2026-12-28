// Compare firing harmonics and exhaust burns on the fixed speed engine bench.
// Run node run.mjs src/sim/bench/listen.ts <output folder>

import { wave } from './wave';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { dt, simple } from './simple';

const folder = process.argv[2];
if (!folder) throw new Error('Supply an output folder');
mkdirSync(folder, { recursive: true });
function save(name: string, samples: Float32Array) {
  const bytes = wave(samples.length, 48000, 2);
  let peak = 0;
  for (const x of samples) peak = Math.max(peak, Math.abs(x));
  if (!Number.isFinite(peak) || !peak) throw new Error(name);
  for (let i = 0; i < samples.length; i++) bytes.writeInt16LE(Math.round((samples[i] * 30000) / peak), 44 + 2 * i);
  writeFileSync(join(folder, name + '.wav'), bytes);
  // Project onto half orders over one second, with a Hann window.
  const levels = [];
  for (let order = 1; order <= 16; order++) {
    let real = 0;
    let imaginary = 0;
    for (let i = 0; i < 48000; i++) {
      const angle = 2 * Math.PI * i * dt;
      const x = samples[i] * (1 - Math.cos(angle));
      real += x * Math.cos(angle * 6.25 * order);
      imaginary += x * Math.sin(angle * 6.25 * order);
    }
    levels.push((20 * Math.log10(Math.hypot(real, imaginary) / 48000 / 2e-5)).toFixed());
  }
  if (name.startsWith('idle') || name.startsWith('dead'))
    console.log(name, 'dB re 20 µPa at 6.25 Hz intervals (firing at 25 Hz)', levels.join(' '));
}
for (const name of ['idle', 'blip', 'run', 'dead', 'late']) {
  const engine = simple('2.3', 750, name === 'dead' ? { deadPlug: [true] } : {});
  engine.carbNow.throttle = 0;
  for (let i = 0; i < 48000; i++) engine.step(dt);
  const tail = new Float32Array(144000);
  const intake = new Float32Array(tail.length);
  for (let i = 0; i < tail.length; i++) {
    const seconds = i * dt;
    if (name === 'run') {
      engine.motion.speed = ((750 + (4750 * seconds) / 3) * Math.PI) / 30;
      engine.carbNow.throttle = 1;
    }
    if (name === 'blip') {
      engine.fixed = false;
      engine.carbNow.throttle = seconds > 0.4 && seconds < 0.93 ? 0.55 : 0;
    }
    if (name === 'late') {
      engine.motion.speed = (2200 * Math.PI) / 30;
      engine.carbNow.throttle = 0.45;
      engine.faults.advance = seconds > 0.5 && seconds < 2.5 ? -75 : 0;
    }
    engine.step(dt);
    tail[i] = engine.tailpipe;
    intake[i] = engine.intake;
  }
  console.log(name, 'backfires', engine.pipes.backfires.count, 'afterfires', engine.pipes.afterfires.count);
  save(name + '-tailpipe', tail);
  save(name + '-intake', intake);
}
