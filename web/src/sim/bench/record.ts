// Records the voices of the whole car as WAV files of 24 bits.
// Run node run.mjs src/sim/bench/record.ts <folder> [version] [case filter]
// Full scale is 20 Pa. Do not commit what it writes.

import { wave } from './wave';
import { mkdirSync, writeFileSync } from 'node:fs';
import { Machine, type MachineOptions, makeVoices } from '../machine';
import type { Voices } from '../types';

const [folder = '.', version = 'ar-1983-gt-sp5-coupe', only = ''] = process.argv.slice(2);
const RATE = 48000;
const FULL = 20;
mkdirSync(folder, { recursive: true });

function wav(name: string, sound: Float32Array) {
  const data = wave(sound.length, RATE, 3);
  sound.forEach((value, i) => data.writeIntLE(Math.round(Math.max(-1, Math.min(1, value / FULL)) * 8388607), 44 + i * 3, 3));
  writeFileSync(`${folder}/${name}.wav`, data);
}

/** `play` moves the controls, by the seconds since the engine runs. */
function record(name: string, seconds: number, play: (machine: Machine, time: number) => void, options: Partial<MachineOptions> = {}, settle = 6) {
  if (only && !name.includes(only)) return;
  const machine = new Machine({ version, ...options });
  const block = makeVoices(480);
  machine.controls.key = 'start';
  for (let i = 0; i < 250 && machine.engine.motion.speed < 62; i++) machine.run(480, block);
  machine.controls.key = 'on';
  for (let i = 0; i < settle * 100; i++) machine.run(480, block);
  const all: Voices = makeVoices(seconds * RATE);
  for (let i = 0; i < seconds * 100; i++) {
    play(machine, i / 100);
    machine.run(480, block);
    for (const voice of ['tailpipe', 'intake', 'engine', 'belt', 'exhaust', 'gearbox'] as const) all[voice].set(block[voice], i * 480);
  }
  for (const voice of ['tailpipe', 'intake', 'engine', 'belt'] as const) wav(`${name}-${voice}`, all[voice]);
  console.log(
    name,
    ((machine.engine.motion.speed * 30) / Math.PI).toFixed(0),
    'rpm at the end',
    machine.engine.pipes.backfires.count,
    'bangs in the manifold',
    machine.engine.pipes.afterfires.count,
    'in the exhaust',
  );
}

const idle = () => {};
/** Holds the engine at so many revs with the pedal. */
const hold =
  (rpm: number) =>
  ({ controls, engine }: Machine) => {
    const error = rpm - (engine.motion.speed * 30) / Math.PI;
    controls.throttle = Math.max(0, Math.min(1, controls.throttle + error * 0.000004 * (1 + rpm / 1000)));
  };
record('idle', 10, idle);
record('3000', 6, hold(3000), {}, 1);
record('blip', 8, ({ controls }, time) => (controls.throttle = time % 2 > 0.4 && time % 2 < 0.8 ? 0.5 : 0));
record('dead-plug', 8, idle, { faults: { deadPlug: [false, true, false, false] } });
record('two-teeth', 8, idle, { faults: { beltTeeth: 2 } });
record('loose-belt', 8, idle, { faults: { beltTension: 0.1 } });
record('late', 8, hold(2500), { faults: { advance: -45 } });
