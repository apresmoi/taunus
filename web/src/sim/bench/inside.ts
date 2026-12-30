// How loud it is for whoever sits at the wheel, in dB(A), and what of it comes from where: idling and at steady speeds in the
// gear that a driver would take. The distances and what the sheets let through are those of the page (viewer/car/running.ts).
// node run.mjs src/sim/bench/inside.ts [version]

import { Driver } from '../../running/driver';
import { NO_WISHES } from '../../running/orders';
import { PLACE_NAMES, PLACES, type Place } from '../../running/orders';
import { SHUT_IN } from '../../running/muffles';
import { Machine, makeVoices } from '../machine';

const RATE = 24000;
const SIZE = 32768;
const EAR = [0.365, 1.115, -0.2];
const version = process.argv[2] ?? 'ar-1983-gt-sp5-coupe';

/** The power of a row of sound pressures by frequency, up to half the rate. */
function spectrum(row: Float64Array): Float64Array {
  const [re, im] = [row.map((value, i) => value * (0.5 - 0.5 * Math.cos((2 * Math.PI * i) / SIZE))), new Float64Array(SIZE)];
  for (let i = 1, j = 0; i < SIZE; i++) {
    let bit = SIZE >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) [re[i], re[j]] = [re[j], re[i]];
  }
  for (let size = 2; size <= SIZE; size <<= 1) {
    const half = size / 2;
    for (let k = 0; k < half; k++) {
      const [c, s] = [Math.cos((-2 * Math.PI * k) / size), Math.sin((-2 * Math.PI * k) / size)];
      for (let i = k; i < SIZE; i += size) {
        const [a, b] = [re[i + half] * c - im[i + half] * s, re[i + half] * s + im[i + half] * c];
        re[i + half] = re[i] - a;
        im[i + half] = im[i] - b;
        re[i] += a;
        im[i] += b;
      }
    }
  }
  // Hann's window lets 3/8 of the power through.
  return Float64Array.from({ length: SIZE / 2 }, (_, i) => (2 * (re[i] ** 2 + im[i] ** 2)) / SIZE ** 2 / 0.375);
}

/** What the ear makes of a frequency (IEC 61672). */
function weight(hz: number): number {
  const square = hz * hz;
  return (1.2589 * 12194 ** 2 * square * square) / ((square + 20.6 ** 2) * Math.sqrt((square + 107.7 ** 2) * (square + 737.9 ** 2)) * (square + 12194 ** 2));
}

const loudness = (power: number) => 10 * Math.log10(Math.max(power, 1e-30) / 4e-10);

for (const kilometres of [0, 50, 80, 100, 120, 140]) {
  const machine = new Machine({ version, rate: RATE });
  const driver = new Driver(machine);
  const voices = makeVoices(1);
  driver.startUp();
  machine.controls.handbrake = 0;
  const run = (seconds: number, heard?: Record<Place, Float64Array>) => {
    for (let i = 0; i < seconds * RATE; i++) {
      driver.step(machine.dt);
      machine.step(voices, 0);
      if (heard && i < SIZE) for (const place of PLACE_NAMES) for (const voice of PLACES[place].voices) heard[place][i] += voices[voice][0];
    }
  };
  run(3);
  driver.wishes = { ...NO_WISHES, gear: null, pace: kilometres / 3.6 || null, steers: false };
  run(kilometres ? 14 + kilometres / 5 : 3);
  const heard = Object.fromEntries(PLACE_NAMES.map((place) => [place, new Float64Array(SIZE)])) as Record<Place, Float64Array>;
  run(SIZE / RATE, heard);
  const parts = PLACE_NAMES.map((place) => {
    const away = Math.max(1, Math.hypot(...PLACES[place].at.map((value, i) => value - EAR[i])));
    const { gain, upTo } = SHUT_IN[place];
    const [outside, inside] = [0, 1].map((shut) => spectrum(heard[place]).reduce((sum, power, i) => {
      const hz = (i * RATE) / SIZE;
      // A low pass of the second order with Q 0.5, as in the loudspeaker's way
      const through = shut ? gain / (1 + (hz / upTo) ** 2) : 1;
      return sum + power * (through * weight(hz) / away) ** 2;
    }, 0));
    return { place, outside, inside };
  });
  const all = (which: 'outside' | 'inside') => loudness(parts.reduce((sum, part) => sum + part[which], 0)).toFixed(1);
  console.log(`${String(kilometres).padStart(3)} km/h, ${(machine.car.speed * 3.6).toFixed(0)} in ${machine.controls.gear} at ${((machine.engine.motion.speed * 30) / Math.PI).toFixed(0)} rpm: ${all('inside')} dB(A) at the wheel   (${all('outside')} without the car around)   `, parts.map(({ place, inside }) => `${place} ${loudness(inside).toFixed(0)}`).join(', '), '  tyres and air at 1 m', parts.slice(-2).map(({ place, outside }) => (loudness(outside) + 20 * Math.log10(Math.max(1, Math.hypot(...PLACES[place].at.map((value, i) => value - EAR[i]))))).toFixed(1)).join(', '));
}
