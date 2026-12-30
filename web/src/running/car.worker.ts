// The thread that runs the car, always a little ahead of what is heard.

import { Machine, makeVoices } from '../sim/machine';
import type { Spot } from '../sim/road';
import { AT, Film, look, WIDTH } from '../sim/sight';
import { stage } from '../sim/stage';
import { succeed } from '../sim/succession';
import { APPROACH, coasts, REACTS, type Trial } from '../sim/trial';
import type { Faults, Voices } from '../sim/types';
import { Driver } from './driver';
import { type Hunger, type News, NO_WISHES, type Order, PLACE_NAMES, PLACES, RATE, type Sound, type Start } from './orders';
import { Rescue } from './rescue';

const CHUNK = 480; // frames that are worked out at a time
const PICTURES = 60; // a second
const WITHOUT_SOUND = 8; // milliseconds from one look at the clock to the next, if there is no loudspeaker
const BANG = 500; // joules of a burn in the pipes from which on one hears it over the engine (bench/bangs.ts)
const AFTER_A_BANG = 0.7; // turns of the engine that the film goes on after one
const TRIAL = 4800; // steps that tell how fast this computer is, after as many to warm up
const COMFORT = 0.55; // of the time may go into the car, or it is worked out in longer steps

const post = (news: News, transfer: Transferable[] = []) => (self as unknown as Worker).postMessage(news, transfer);

let machine: Machine | null = null;
let driver: Driver | null = null;
let rescue: Rescue;
let voices: Voices;
let film: Film;
/** What was strongest since the last look and is over too soon to be met by one: sparks, flames, knocks. */
const PEAKS = [AT.spark, AT.knock].flatMap((first) => [0, 1, 2, 3].map((i) => first + i));
const strongest = new Float32Array(PEAKS.length);
let speaker: MessagePort | null = null;
/** Steps of the car for one frame of sound, in real time. */
let steps = 1;
let pace = 1;
/** What the page has made wrong with it. A crash adds to that. */
let chosen: Faults = {};
/** What is to happen to it once the sound has faded: another version takes its place, or it is put down somewhere. */
let next: { version?: string; spot?: Spot | null; trial?: { trial: Trial; station: number } } | null = null;
/** The crash test that goes on: where the car was let go and how far it is to the blow, when the driver brakes, and when it first touched something. */
let trying: { x: number; z: number; metres: number; brakes: number | null; touched: number | null } | null = null;
/** How much slower the blow of a crash test is shown, for so many of its seconds, and in how many more it comes back to life. */
const SLOWED = { by: 1 / 14, seconds: 0.36, eases: 1.1 };
let hold: number | null = null;
/** How far the pedal is down for that. */
let pressed = 0;
let frame = 0;
let sinceLook = 0;
let sinceKept = 0;
/** Sound of the last two steps, between which a frame lies, and how far it is from the first to the second. */
let [before, after] = [new Float32Array(PLACE_NAMES.length), new Float32Array(PLACE_NAMES.length)];
let between = 0;
let isBanging = false;
/** Whether it has been put down somewhere since the last sound. */
let hasArrived = false;
let developing: { why: 'backfire' | 'afterfire'; left: number } | null = null;
let busy = { worked: 0, played: 0 };
let timer = 0;

self.onmessage = ({ data }: MessageEvent<Order>) => {
  switch (data.to) {
    case 'start':
      start(data);
      speaker = data.speaker;
      if (speaker) speaker.onmessage = ({ data: { room } }: MessageEvent<Hunger>) => feed(room);
      else keepTime();
      break;
    case 'set':
      if (machine) Object.assign(machine.controls, data.controls);
      break;
    case 'startUp':
      driver?.startUp();
      break;
    case 'drive':
      if (driver) driver.wishes = { ...data.wishes };
      break;
    case 'go':
      next = { ...next, spot: data.spot, trial: undefined };
      break;
    case 'try':
      next = { ...next, spot: undefined, trial: data };
      break;
    case 'become':
      next = { ...next, version: data.version };
      break;
    case 'hold':
      hold = data.rpm;
      pressed = 0.02;
      break;
    case 'break':
      chosen = data.faults;
      machine?.change({ ...chosen });
      break;
    case 'pace':
      pace = Math.min(1, Math.max(0.0005, data.pace));
      break;
    case 'film': {
      const rows = film?.develop(data.cycles);
      if (rows) post({ about: 'film', rows, why: 'asked' }, [rows.buffer]);
      break;
    }
    case 'rest':
      clearInterval(timer);
      if (!data.rests) keepTime();
      break;
    case 'stop':
      clearInterval(timer);
      speaker?.close();
      self.close();
  }
};

function start({ version, start: heat, faults }: Start) {
  steps = quickEnough() ? 1 : 0.5;
  chosen = faults;
  machine = new Machine({ version, start: heat, faults: { ...faults }, rate: RATE * steps });
  driver = new Driver(machine);
  driver.wishes = { ...NO_WISHES };
  rescue = new Rescue(machine);
  voices = makeVoices(1);
  film = new Film();
  [frame, sinceLook, sinceKept, between, hold, developing, next] = [0, 0, 0, 0, null, null, null];
  isBanging = false;
}

/** Puts the car down somewhere, where nothing is left of a crash. */
function go(spot: Spot | null) {
  trying = null;
  rescue.put(spot, { ...chosen });
  driver = driver!.relieve();
  post({ about: 'hit', frame: frame + RATE / PICTURES - sinceLook, hit: null });
}

/** Lets it go in front of something. */
function launch(trial: Trial, station: number) {
  const { from, metres, things } = stage(trial, station);
  go({ metres: from, back: false });
  const { car, time } = machine!;
  car.wreckage.extra.push(...things);
  car.launch(trial.speed + coasts(trial.speed));
  driver!.wishes = { ...NO_WISHES };
  trying = { x: car.x, z: car.z, metres, brakes: trial.sees === null ? null : time + APPROACH + REACTS, touched: null };
}

/** How fast its time runs now. In a crash test it is slowed down for the blow. */
function tempo(): number {
  if (!trying) return pace;
  const { car, time } = machine!;
  if (trying.touched === null) {
    if (car.touching) trying.touched = time;
    const left = trying.metres - Math.hypot(car.x - trying.x, car.z - trying.z);
    return left < 0.1 * Math.abs(car.speed) + 0.15 && car.speed > 1 ? SLOWED.by : pace;
  }
  const since = time - trying.touched;
  if (since > SLOWED.seconds + SLOWED.eases) trying = null;
  return since < SLOWED.seconds ? SLOWED.by : pace * SLOWED.by ** Math.max(0, 1 - (since - SLOWED.seconds) / SLOWED.eases);
}

/** Another version goes on in its place. */
function become(version: string) {
  const { wreckage } = machine!.car;
  machine = succeed(machine!, version, { ...chosen });
  // It is whole, but what the one before it has knocked over still lies there.
  machine.car.takeOver(wreckage);
  driver = driver!.relieve(machine);
  rescue = new Rescue(machine);
  film = new Film();
  developing = null;
}

/** Whether this computer can work the car out for every frame of sound. The car behaves the same in steps twice as long, but loses its highest notes. */
function quickEnough(): boolean {
  const trial = new Machine({ version: '' });
  trial.controls.key = 'start';
  const row = makeVoices(TRIAL);
  trial.run(TRIAL, row);
  const from = performance.now();
  trial.run(TRIAL, row);
  return (performance.now() - from) / 1000 < (COMFORT * TRIAL) / RATE;
}

/** Without a loudspeaker the clock on the wall says how far it has to be. */
function keepTime() {
  let last = performance.now();
  timer = setInterval(() => {
    const now = performance.now();
    const frames = Math.min(RATE / 10, Math.round(((now - last) / 1000) * RATE));
    last = now;
    for (let done = 0; done < frames; done += CHUNK) work(Math.min(CHUNK, frames - done));
  }, WITHOUT_SOUND) as unknown as number;
}

function feed(room: number) {
  for (let left = room; left >= CHUNK; left -= CHUNK) {
    const sound = work(CHUNK);
    speaker!.postMessage({ frames: CHUNK, sound } satisfies Sound, [sound.buffer]);
  }
}

/** Runs the car on by so many frames, and returns what is heard at each place. */
function work(frames: number): Float32Array<ArrayBuffer> {
  const started = performance.now();
  const sound = new Float32Array(frames * PLACE_NAMES.length);
  const goes = tempo() * steps;
  for (let i = 0; i < frames; i++) {
    between += goes;
    while (between >= 1) {
      between -= 1;
      step();
    }
    for (let k = 0; k < PLACE_NAMES.length; k++) sound[k * frames + i] = before[k] + (after[k] - before[k]) * between;
    frame++;
    if (++sinceLook >= RATE / PICTURES) {
      sinceLook = 0;
      const row = new Float32Array(WIDTH);
      look(machine!, row);
      PEAKS.forEach((at, k) => (row[at] = Math.max(row[at], strongest[k])));
      strongest.fill(0);
      const { hits, moves, bent, dug, crash } = machine!.car.tell(machine!.time);
      for (const hit of hits) post({ about: 'hit', frame, hit });
      if (bent) post({ about: 'bent', frame, bent }, [bent.buffer]);
      if (dug) post({ about: 'dug', frame, dug }, [dug.buffer]);
      if (crash) post({ about: 'crash', frame, crash });
      post({ about: 'look', frame, row, moves }, moves ? [row.buffer, moves.places.buffer] : [row.buffer]);
    }
  }
  if ((sinceKept += frames) >= RATE) {
    sinceKept = 0;
    rescue.keep();
  }
  // Between two places it is silent for a moment, or it would crack.
  if (hasArrived) fade(sound, frames, (i) => i / frames);
  hasArrived = next !== null;
  if (next) {
    fade(sound, frames, (i) => 1 - i / frames);
    const { version, spot, trial } = next;
    if (version !== undefined) become(version);
    if (spot !== undefined) go(spot);
    if (trial) launch(trial.trial, trial.station);
    next = null;
  }
  busy.worked += performance.now() - started;
  busy.played += (frames / RATE) * 1000;
  if (busy.played > 1000) {
    post({ about: 'load', load: busy.worked / busy.played });
    busy = { worked: 0, played: 0 };
  }
  return sound;
}

function fade(sound: Float32Array, frames: number, share: (frame: number) => number) {
  for (let i = 0; i < sound.length; i++) sound[i] *= share(i % frames);
}

function step() {
  const car = machine!;
  if (hold !== null) govern(car, hold);
  if (trying?.brakes && car.time > trying.brakes) driver!.wishes = { ...NO_WISHES, brake: 1 };
  driver!.step(car.dt);
  car.step(voices, 0);
  [before, after] = [after, before];
  for (let k = 0; k < PLACE_NAMES.length; k++) {
    let sum = 0;
    for (const voice of PLACES[PLACE_NAMES[k]].voices) sum += voices[voice][0];
    after[k] = sum;
  }
  for (let i = 0; i < 4; i++) {
    strongest[i] = Math.max(strongest[i], car.ignition.sparking(i));
    strongest[4 + i] = Math.max(strongest[4 + i], Math.abs(car.engine.cylinders[i].fire.ring));
  }
  film.watch(car);
  const { backfires, afterfires } = car.engine.pipes;
  const isLoud = backfires.heat > BANG || afterfires.heat > BANG;
  if (isLoud && !isBanging) developing ??= { why: backfires.heat > BANG ? 'backfire' : 'afterfire', left: AFTER_A_BANG };
  isBanging = isLoud;
  if (developing && (developing.left -= (car.engine.motion.speed * car.dt) / (2 * Math.PI)) <= 0) {
    const rows = film.develop(2);
    if (rows) post({ about: 'film', rows, why: developing.why }, [rows.buffer]);
    developing = null;
  }
}

/** Holds the engine at so many revolutions, as a foot on the pedal would. */
function govern({ engine, dt }: Machine, rpm: number) {
  const error = rpm - (engine.motion.speed * 30) / Math.PI;
  pressed = Math.max(0, Math.min(1, pressed + error * 0.00025 * dt * (0.4 + rpm / 3000)));
  driver!.wishes.throttle = Math.max(0, Math.min(1, pressed + error * 0.0001));
}
