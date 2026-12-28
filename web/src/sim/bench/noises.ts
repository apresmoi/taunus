// Compare third octave levels and firing orders with those of a real engine.

// node run.mjs src/sim/bench/noises.ts [wav directory] [idle]
import { wave } from './wave';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Machine, makeVoices } from '../machine';
import type { Faults } from '../types';

const folder = process.argv[2];
const rate = 48000;
const version = 'ar-1983-gt-sp5-coupe';
if (folder) mkdirSync(folder, { recursive: true });
// Use the same 128 Pa peak scale in every file so the differences survive playback.
function wav(name: string, data: Float32Array) {
  const count = data.length;
  const file = wave(count, rate, 3);
  for (let i = 0; i < count; i++) file.writeIntLE(Math.round(Math.max(-8388608, Math.min(8388607, data[i] * 65536))), 44 + i * 3, 3);
  writeFileSync(join(folder, name + '.wav'), file);
}

// Third octaves of a real engine at idle, in dB, and how pointed each is, where its owner has recorded one.
const measured = '../cars/1983-gt-coupe/mine/noise/idle-bands.json';
const { levels: reference, pointed }: { levels: number[]; pointed: number[] } = existsSync(measured) ? JSON.parse(readFileSync(measured, 'utf8')) : { levels: [], pointed: [] };

// Fourth order Butterworth prototype, transformed to a bandpass by solving
// s² - bandwidth * pole * s + centre² = 0. Filter both ways as in pulses.py.
function band(data: Float32Array, hz: number) {
  const low = Math.tan((Math.PI * hz * 2 ** (-1 / 6)) / rate);
  const high = Math.tan((Math.PI * hz * 2 ** (1 / 6)) / rate);
  const centre = Math.sqrt(low * high);
  const width = (high - low) / 2;
  const samples = Float64Array.from(data);
  for (const angle of [(5 * Math.PI) / 8, (7 * Math.PI) / 8]) {
    const real = width * Math.cos(angle);
    const imaginary = width * Math.sin(angle);
    const x = real * real - imaginary * imaginary - centre * centre;
    const y = 2 * real * imaginary;
    const root = Math.sqrt((Math.hypot(x, y) - x) / 2);
    for (const sign of [-1, 1]) {
      const decay = real - (sign * y) / (2 * root);
      const frequency = imaginary - sign * root;
      const square = decay * decay + frequency * frequency;
      const divisor = 1 - 2 * decay + square;
      const first = (2 * (1 - square)) / divisor;
      const second = (1 + 2 * decay + square) / divisor;
      const gain = Math.hypot(square - centre * centre, 2 * decay * centre) / (centre * divisor);
      for (let pass = 0; pass < 2; pass++) {
        let recent = 0;
        let previous = 0;
        for (let i = 0; i < samples.length; i++) {
          const next = samples[i] * gain + first * recent - second * previous;
          samples[i] = next - previous;
          previous = recent;
          recent = next;
        }
        samples.reverse();
      }
    }
  }
  return samples;
}

// IEC A-weighting, four high-pass and two low-pass poles with a bilinear transform.
function loudness(sound: Float32Array) {
  const samples = Float64Array.from(sound);
  for (const hz of [20.6, 20.6, 107.7, 737.9, 12200, 12200]) {
    const pole = (Math.PI * hz) / rate;
    let previous = 0;
    let output = 0;
    for (let i = 0; i < samples.length; i++) {
      const input = samples[i];
      const difference = hz === 12200 ? pole * (input + previous) : input - previous;
      output = (difference + (1 - pole) * output) / (1 + pole);
      samples[i] = output;
      previous = input;
    }
  }
  return 2 + 10 * Math.log10(samples.reduce((sum, value) => sum + value * value, 0) / sound.length / 4e-10);
}

function analyse(sound: Float32Array, crank: Float64Array) {
  const bands = Array.from({ length: 27 }, (_, i) => {
    const hz = 1000 * 2 ** ((i - 14) / 3);
    const samples = band(sound, hz);
    let power = 0;
    let fourth = 0;
    let amplitude = 0;
    const x = [0, 0, 0];
    const y = [0, 0, 0];
    const offsetX = [0, 0, 0];
    const offsetY = [0, 0, 0];
    for (let i = 0; i < samples.length; i++) {
      const value = Math.abs(samples[i]);
      power += value * value;
      fourth += value ** 4;
      amplitude += value;
      // Synchronous rectified amplitude at cam, crank and firing orders.
      let cosine = Math.cos(crank[i]);
      let sine = Math.sin(crank[i]);
      for (let order = 0; order < 3; order++) {
        offsetX[order] += cosine;
        offsetY[order] += sine;
        x[order] += value * cosine;
        y[order] += value * sine;
        sine *= 2 * cosine;
        cosine = 2 * cosine * cosine - 1;
      }
    }
    return {
      hz: Math.round(hz),
      db: 10 * Math.log10(power / samples.length / 4e-10),
      kurtosis: (fourth * samples.length) / (power * power),
      rhythm: x.map(
        (value, i) => 200 * Math.hypot(value / amplitude - offsetX[i] / samples.length, y[i] / amplitude - offsetY[i] / samples.length),
      ),
    };
  });
  return { level: loudness(sound), bands };
}

function run(name: string, rpm = 0, loaded = false, faults: Faults = {}, cold = false) {
  const machine = new Machine({ version, faults, start: cold ? 293 : 'warm' });
  const { controls, engine, noises, electrics } = machine;
  const motion = engine.motion;
  const starting = name.includes('start');
  const transient = starting || name.includes('lift') || name === 'blip' || name === 'off';
  const voices = makeVoices(1);
  controls.key = 'start';
  controls.choke = cold ? 1 : 0;
  if (!starting) {
    while (motion.speed < 62 && machine.time < 2) machine.step(voices, 0);
    controls.key = 'on';
    controls.choke = 0;
  }
  // A dynamometer holds shaft speed. At no load trim the pedal on net cycle torque.
  if (rpm) {
    engine.fixed = true;
    motion.speed = (rpm * Math.PI) / 30;
    controls.throttle = loaded ? 1 : rpm / 20000;
  }
  if (name === '850') controls.throttle = 0.007;
  const settle = starting ? 0 : rpm ? 2 : 5;
  const count = (transient ? 4 : 2) * rate;
  const sound = new Float32Array(count);
  const crank = new Float64Array(count);
  const tail = new Float32Array(count);
  let speed = 0;
  let torque = 0;
  let peak = 0;
  let net = 0;
  let fastest = 0;
  const cycle = Math.round((rate * 120) / rpm);
  for (let i = -settle * rate; i < count; i++) {
    if (starting && (motion.speed > 62 || i > 2 * rate)) {
      controls.key = 'on';
      controls.choke = 0.8;
      controls.throttle = 0.035;
    }
    if (i >= 0 && name === 'off') controls.key = 'off';
    if (i >= 0 && name === 'blip') controls.throttle = i < rate * 0.45 ? 0.65 : 0;
    if (i >= 0 && name.includes('lift')) {
      engine.fixed = false;
      controls.throttle = 0;
    }
    machine.step(voices, 0);
    const moment = engine.shaft.torque - electrics.alternatorMoment;
    if (rpm && !loaded && i < 0) {
      torque += moment;
      if ((i + settle * rate + 1) % cycle === 0) {
        controls.throttle = Math.max(0, Math.min(1, controls.throttle - (torque / cycle) * 0.0008));
        torque = 0;
      }
    }
    if (i < 0) continue;
    fastest = Math.max(fastest, motion.speed);
    speed += motion.speed;
    net += moment;
    crank[i] = (motion.crank * Math.PI) / 360;
    tail[i] = voices.tailpipe[0] / 3.5;
    sound[i] = voices.engine[0] + voices.belt[0] + voices.intake[0] + tail[i] + voices.starter[0] + voices.exhaust[0];
    peak = Math.max(peak, Math.abs(sound[i]));
  }
  if (transient) console.log('Peak and final rpm', Math.round((fastest * 30) / Math.PI), Math.round((motion.speed * 30) / Math.PI));
  if (!Number.isFinite(peak) || peak > 128) throw new Error(name + ' outside WAV range');
  if (folder) wav(name, sound);
  const result = analyse(sound, crank);
  console.log(name, Math.round(((speed / count) * 30) / Math.PI), (net / count).toFixed(1), result.level.toFixed(1), peak.toFixed(2), 'Pa peak');
  if (name === 'idle' || name === '850') {
    const maximum = Math.max(...result.bands.map((row) => row.db));
    const bass = band(tail, 62.5);
    const power = bass.reduce((sum, value) => sum + value * value, 0) / count;
    console.log('Strongest third octave dB SPL', maximum.toFixed(1), '63 Hz tail alone at 3.5 m', (10 * Math.log10(power / 4e-10)).toFixed(1));
    console.log('Hz  relative target error  kurtosis target  cam/crank/firing %');
    result.bands.slice(2, 24).forEach((row, i) => {
      const relative = row.db - maximum;
      console.log(
        row.hz,
        relative.toFixed(1),
        reference[i] ?? '',
        reference[i] === undefined ? '' : (relative - reference[i]).toFixed(1),
        row.kurtosis.toFixed(2),
        pointed[i] ?? '',
        row.rhythm.map(Math.round).join('/'),
        Math.abs(relative - reference[i]) > 3 || Math.abs(row.kurtosis - pointed[i]) > 1.5 ? '*' : '',
      );
    });
  }
  if (rpm === 5000 && loaded) {
    const start = performance.now();
    for (let i = 0; i < count; i++) {
      motion.crank = (motion.crank + (360 * rpm) / (60 * rate)) % 720;
      noises.step(motion, voices, 0, machine.belt.blow, machine.cooling.walls, machine.oil, false, engine, electrics);
    }
    console.log('Noise ms per second, budget 60', (((performance.now() - start) * rate) / count).toFixed(2));
  }
  return result;
}

type Result = ReturnType<typeof run>;
function compare(base: Result, changed: Result) {
  console.log('Change dBA', (changed.level - base.level).toFixed(1), 'Hz dB cam/crank/firing change in percentage points');
  console.log(
    changed.bands
      .slice(2, 24)
      .map((row, i) => {
        const before = base.bands[i + 2];
        return [row.hz, (row.db - before.db).toFixed(1), row.rhythm.map((value, order) => Math.round(value - before.rhythm[order])).join('/')].join(
          ' ',
        );
      })
      .join(' | '),
  );
}
console.log('Case, mean rpm, net Nm, approximate dBA, peak');
const idle = run('idle');
run('850');
if (process.argv[3] !== 'idle') {
  for (const rpm of [1500, 3000, 5000]) {
    const free = run('free' + rpm, rpm);
    const load = run('load' + rpm, rpm, true);
    if (rpm === 1500) compare(load, run('poor-fuel', rpm, true, { octane: 70, advance: 12 }));
    if (rpm === 3000) {
      compare(load, run('gasket', rpm, true, { exhaustLeak: 8e-6 }));
      compare(load, run('bearing', rpm, true, { wornBearings: 1 }));
      compare(free, run('slip', rpm, false, { fanBelt: 0.1 }));
      compare(free, run('timing', rpm, false, { beltTension: 0.1 }));
    }
  }

  compare(idle, run('tick', 0, false, { lifterPlay: [0.35] }));
  compare(idle, run('vacuum', 0, false, { vacuumLeak: 2e-6 }));
  compare(run('warm', 1500), run('cold', 1500, false, {}, true));
  compare(run('lift', 3000, true), run('worn-lift', 3000, true, { wornBearings: 1 }));
  compare(run('start', 0, false, {}, true), run('worn-start', 0, false, { wornStarter: 0.6 }, true));
  run('blip');
  run('off');
}
