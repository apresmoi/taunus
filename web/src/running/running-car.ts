// A running car for the page: it starts the thread that runs it and the loudspeaker, passes on what the driver does, and
// tells what is to be seen at the very moment at which something is heard.

import type { Spot } from '../sim/road';
import type { Dent } from '../sim/shell';
import { blend, Sight, WIDTH } from '../sim/sight';
import type { Controls, Faults } from '../sim/types';
import { type Bent, type Crash, type Hit, Whereabouts } from '../sim/wreck';
import type { Wishes } from './driver';
import { type Muffle, NOTHING_BETWEEN } from './muffles';
import { type Blow, type Heard, type News, type Order, type Place, PLACE_NAMES, PLACES, RATE, type Start } from './orders';
import { Countryside } from './place';
// oxlint-disable-next-line import/default
import speakerModule from './speaker.worklet.ts?worker&url';

const SOFTER = 0.06; // seconds in which a filter goes to where it should be
const SOUND = 343; // m/s
/** Seconds ahead for which it is laid down how long the sound is under way, and in which it fades for a jump. */
const [AHEAD, HUSH] = [0.07, 0.05];
const FARTHEST = 500; // metres
const MOST = 120; // looks that are kept, in case the page was asleep
/** Sound pressures in pascals become numbers for the loudspeaker: a pascal, as loud as a lorry close by, is this much of the most that it can do. */
const PASCAL = 0.5;
/** Seconds in which the clock of the picture comes back to that of the loudspeaker, and beyond which it jumps there. */
const KEEPS_UP = { slowly: 0.5, atOnce: 0.09 };
/** The ear goes from a whisper to an aeroplane, a small loudspeaker does not: loud becomes less loud. Decibels, seconds. */
const SQUEEZE = { threshold: -34, knee: 22, ratio: 3.2, attack: 0.004, release: 0.35 };

export interface Film {
  rows: Float32Array;
  why: Extract<News, { about: 'film' }>['why'];
}

export class RunningCar {
  /** Which share of the time this computer needs to keep up. */
  load = 0;
  /** Something beside the road has given way, or for null all of it stands again. */
  onScenery: (blow: Blow | null) => void = () => {};
  /** The same with what has become of it (sim/wreck.ts). */
  onHit: (hit: Hit | null) => void = () => {};
  onCrash: (crash: Crash) => void = () => {};
  onFilm: (film: Film) => void = () => {};
  /** What a crash has bent, as far as one sees it already. */
  dents: Dent[] = [];
  /** The same as a whole. Null while its body is straight. */
  bent: Bent | null = null;
  /** Where the things are that a crash has moved. */
  readonly whereabouts = new Whereabouts();
  /** What has happened that is not to be seen yet, the oldest first. */
  private readonly events: Extract<News, { about: 'hit' | 'bent' | 'crash' }>[] = [];
  private readonly impacts: Extract<News, { about: 'dents' }>[] = [];
  private readonly blows: Extract<News, { about: 'scenery' }>[] = [];
  /** What comes out of the thread, the oldest first. */
  private readonly looks: Extract<News, { about: 'look' }>[] = [];
  private readonly row = new Float32Array(WIDTH);
  private readonly sight = new Sight(this.row);
  private seen = false;
  private heard: Heard | null = null;
  private began = performance.now();
  /** Which frame of sound the picture shows, and when that was, in milliseconds. */
  private shown = { frame: -1, time: 0 };
  /** Since when nothing goes on, if so. */
  private resting: number | null = null;
  private readonly ears: Ears | null;

  private constructor(private readonly worker: Worker, private readonly context: AudioContext | null, node: AudioWorkletNode | null) {
    this.ears = context && node && new Ears(context, node);
    worker.onmessage = ({ data }: MessageEvent<News>) => this.hear(data);
    if (node) node.port.addEventListener('message', ({ data }: MessageEvent<Heard>) => (this.heard = data));
    node?.port.start();
  }

  /** Has to be called while a click is handled, or the browser keeps the loudspeaker silent. */
  static async start(options: Start): Promise<RunningCar> {
    const worker = new Worker(new URL('./car.worker.ts', import.meta.url), { type: 'module' });
    const sound = await openLoudspeaker();
    const car = new RunningCar(worker, sound?.context ?? null, sound?.node ?? null);
    const line = sound && new MessageChannel();
    if (line) sound.node.port.postMessage({ car: line.port1 }, [line.port1]);
    car.tell({ to: 'start', ...options, speaker: line?.port2 ?? null }, line ? [line.port2] : []);
    return car;
  }

  private tell(order: Order, transfer: Transferable[] = []) {
    this.worker.postMessage(order, transfer);
  }

  /** Lets everything stand still, which costs nothing, or go on from there. */
  rest(rests: boolean) {
    if (rests === (this.resting !== null)) return;
    if (!this.context) this.tell({ to: 'rest', rests });
    else if (rests) this.context.suspend();
    else this.context.resume();
    if (!rests) this.began += performance.now() - this.resting!;
    this.resting = rests ? performance.now() : null;
  }

  private hear(news: News) {
    if (news.about === 'look') {
      if (this.looks.push(news) === 1) this.reach();
      while (this.looks.length > MOST) this.pass();
    } else if (news.about === 'dents') this.impacts.push(news);
    else if (news.about === 'film') this.onFilm(news);
    else if (news.about === 'scenery') this.blows.push(news);
    else if (news.about === 'load') this.load = news.load;
    else this.events.push(news);
  }

  /** The oldest look has gone by, and it is the turn of the next one. */
  private pass() {
    this.looks.shift();
    this.reach();
  }

  private reach() {
    const { moves } = this.looks[0];
    if (moves) this.whereabouts.pass(moves);
  }

  private happen(news: Extract<News, { about: 'hit' | 'bent' | 'crash' }>) {
    if (news.about === 'bent') this.bent = news.bent;
    else if (news.about === 'crash') this.onCrash(news.crash);
    else {
      if (!news.hit) this.whereabouts.clear();
      this.onHit(news.hit);
    }
  }

  /** Whether it can be heard at all. */
  get hasSound(): boolean {
    return this.ears !== null;
  }

  set(controls: Partial<Controls>) {
    this.tell({ to: 'set', controls });
  }

  startUp() {
    this.tell({ to: 'startUp' });
  }

  drive(wishes: Wishes) {
    this.tell({ to: 'drive', wishes });
  }

  /** Puts it down on the road, or back into the workshop. */
  go(spot: Spot | null) {
    this.tell({ to: 'go', spot });
  }

  /** Is another version from now on, whose id that is, where it is and while it runs. */
  become(version: string) {
    this.tell({ to: 'become', version });
  }

  hold(rpm: number | null) {
    this.tell({ to: 'hold', rpm });
  }

  setFaults(faults: Faults) {
    this.tell({ to: 'break', faults });
  }

  setPace(pace: number) {
    this.tell({ to: 'pace', pace });
  }

  /** Asks for the last so many times four strokes, which `onFilm` gets. */
  askForFilm(cycles: number) {
    this.tell({ to: 'film', cycles });
  }

  /** How loud, from 0 to 1. */
  setVolume(volume: number) {
    this.ears?.setVolume(volume);
  }

  /** Where on the road the car is, for what else one hears there. Null is the workshop. */
  surroundings(station: number | null, left = 0, speed = 0, cabin = false) {
    this.ears?.place.hear(station, left, speed, cabin);
  }

  /** Where the ears are in the car, and which way they face. */
  listenFrom(at: Triple, forwards: Triple, up: Triple) {
    this.ears?.listenFrom(at, forwards, up);
  }

  /** How many metres the sound has to go to ears that don't go along with the car, and by how many more in a second. Null is for those that do. */
  listenFromAfar(way: { metres: number; faster: number } | null) {
    this.ears?.listenFromAfar(way);
  }

  muffle(place: Place, muffle: Muffle) {
    this.ears?.muffle(place, muffle);
  }

  /** What is to be seen at the time of a picture, in milliseconds. Null until something is. The same object each time. */
  now(time: number): Sight | null {
    const { looks } = this;
    const frame = this.keepUp(time);
    while (this.impacts.length && this.impacts[0].frame <= frame) this.dents = this.impacts.shift()!.dents;
    while (this.blows.length && this.blows[0].frame <= frame) this.onScenery(this.blows.shift()!.blow);
    // The things have to stand again before they are moved anew.
    while (this.events.length && this.events[0].frame <= frame) {
      while (looks.length > 1 && looks[1].frame <= this.events[0].frame) this.pass();
      this.happen(this.events.shift()!);
    }
    while (looks.length > 1 && looks[1].frame <= frame) this.pass();
    const [one, two] = looks;
    if (one && one.frame <= frame) {
      const share = two ? (frame - one.frame) / (two.frame - one.frame) : 0;
      if (two) blend(one.row, two.row, share, this.row);
      else this.row.set(one.row);
      if (two?.moves) this.whereabouts.near(two.moves, share);
      this.seen = true;
    }
    return this.seen ? this.sight : null;
  }

  /** The loudspeaker says in steps how far it is, and a car that drives in steps trembles. So the picture has a clock of its own, which keeps close to that. */
  private keepUp(time: number): number {
    const { frame: heard, shown } = this;
    const passed = ((time - shown.time) / 1000) * RATE;
    const off = heard - (shown.frame + passed);
    const isLost = heard < 0 || Math.abs(off) > KEEPS_UP.atOnce * RATE;
    const frame = isLost ? heard : shown.frame + passed + off * (1 - Math.exp(-passed / (KEEPS_UP.slowly * RATE)));
    this.shown = { frame, time };
    return frame;
  }

  /** Which frame comes out of the loudspeaker at this moment. */
  private get frame(): number {
    const { context, heard } = this;
    if (!context) return ((performance.now() - this.began) / 1000) * RATE;
    if (!heard) return -1;
    return heard.frame + (context.currentTime - (context.outputLatency || context.baseLatency || 0) - heard.time) * RATE;
  }

  stop() {
    this.tell({ to: 'stop' });
    this.worker.terminate();
    this.context?.close();
  }
}

type Triple = readonly [number, number, number];

async function openLoudspeaker(): Promise<{ context: AudioContext; node: AudioWorkletNode } | null> {
  if (typeof AudioContext === 'undefined' || typeof AudioWorkletNode === 'undefined') return null;
  const context = new AudioContext({ sampleRate: RATE, latencyHint: 'interactive' });
  try {
    await context.audioWorklet.addModule(speakerModule);
    await context.resume();
    const node = new AudioWorkletNode(context, 'speaker', { numberOfInputs: 0, numberOfOutputs: PLACE_NAMES.length, outputChannelCount: PLACE_NAMES.map(() => 1) });
    return { context, node };
  } catch (error) {
    console.error(error);
    await context.close();
    return null;
  }
}

/** Brings the voices from their places on the car to the two ears. */
class Ears {
  /** What one hears of the place. */
  readonly place: Countryside;
  private readonly volume: GainNode;
  /** The time that the sound needs to somebody beside the road. While that gets shorter, all is heard higher. */
  private readonly underWay: DelayNode;
  private readonly hush: GainNode;
  /** Until when that is laid down. Null while the ears go along with the car. */
  private laidDown: number | null = null;
  private readonly ways: Record<Place, { gain: GainNode; filter: BiquadFilterNode }>;

  constructor(private readonly context: AudioContext, node: AudioWorkletNode) {
    this.volume = new GainNode(context, { gain: 1 });
    const squeeze = new DynamicsCompressorNode(context, SQUEEZE);
    const scale = new GainNode(context, { gain: PASCAL });
    this.underWay = new DelayNode(context, { maxDelayTime: FARTHEST / SOUND, delayTime: 0 });
    this.hush = new GainNode(context, { gain: 1 });
    scale.connect(this.underWay).connect(this.hush).connect(squeeze).connect(this.volume).connect(context.destination);
    this.place = new Countryside(context, this.hush, squeeze);
    this.ways = Object.fromEntries(PLACE_NAMES.map((place, i) => {
      const [positionX, positionY, positionZ] = PLACES[place].at;
      const filter = new BiquadFilterNode(context, { type: 'lowpass', frequency: NOTHING_BETWEEN.upTo, Q: 0.5 });
      const gain = new GainNode(context, { gain: 1 });
      // The pressure falls with the distance, as in the open.
      const from = new PannerNode(context, { panningModel: 'equalpower', distanceModel: 'inverse', refDistance: 1, rolloffFactor: 1, positionX, positionY, positionZ });
      node.connect(filter, i);
      filter.connect(gain).connect(from).connect(scale);
      return [place, { gain, filter }];
    })) as typeof this.ways;
  }

  listenFromAfar(way: { metres: number; faster: number } | null) {
    const { context: { currentTime: now }, underWay: { delayTime }, hush: { gain } } = this;
    const delayAt = (time: number) => Math.min(FARTHEST, Math.max(0, way!.metres + way!.faster * (time - now))) / SOUND;
    const isJump = (way === null) !== (this.laidDown === null) || (way !== null && Math.abs(delayAt(now) - delayTime.value) > 0.08);
    if (isJump) {
      // Somebody listens from another place now. That is no movement, and must not be heard as one.
      gain.cancelScheduledValues(now);
      gain.setValueAtTime(0, now);
      gain.linearRampToValueAtTime(1, now + 3 * HUSH);
      delayTime.cancelScheduledValues(now);
      delayTime.setValueAtTime(way ? delayAt(now + HUSH) : 0, now + HUSH);
      this.laidDown = way && now + HUSH;
    }
    if (!way) return;
    // In straight pieces, one after the other, or the pitch would tremble.
    const end = now + AHEAD;
    if (end - this.laidDown! < 0.008) return;
    delayTime.linearRampToValueAtTime(delayAt(end), end);
    this.laidDown = end;
  }

  setVolume(volume: number) {
    this.volume.gain.setTargetAtTime(volume * volume, this.context.currentTime, SOFTER);
  }

  muffle(place: Place, { gain, upTo }: Muffle) {
    const { currentTime } = this.context;
    this.ways[place].gain.gain.setTargetAtTime(gain, currentTime, SOFTER);
    this.ways[place].filter.frequency.setTargetAtTime(Math.min(upTo, RATE / 2.1), currentTime, SOFTER);
  }

  listenFrom(at: Triple, forwards: Triple, up: Triple) {
    const { listener, currentTime } = this.context;
    if (!listener.positionX) {
      // Firefox
      listener.setPosition(...at);
      listener.setOrientation(...forwards, ...up);
      return;
    }
    const now = [listener.positionX, listener.positionY, listener.positionZ, listener.forwardX, listener.forwardY, listener.forwardZ, listener.upX, listener.upY, listener.upZ];
    [...at, ...forwards, ...up].forEach((value, i) => now[i].setTargetAtTime(value, currentTime, SOFTER / 3));
  }
}
