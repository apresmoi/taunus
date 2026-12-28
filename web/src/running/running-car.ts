// A running car for the page: it starts the thread that runs it and the loudspeaker, passes on what the driver does, and
// tells what is to be seen at the very moment at which something is heard.

import { blend, Sight, WIDTH } from '../sim/sight';
import type { Controls, Faults } from '../sim/types';
import type { Wishes } from './driver';
import { type Heard, type News, type Order, type Place, PLACE_NAMES, PLACES, RATE, type Start } from './orders';
// oxlint-disable-next-line import/default
import speakerModule from './speaker.worklet.ts?worker&url';

const SOFTER = 0.06; // seconds in which a filter goes to where it should be
const MOST = 120; // looks that are kept, in case the page was asleep
/** Sound pressures in pascals become numbers for the loudspeaker: a pascal, as loud as a lorry close by, is this much of the most that it can do. */
const PASCAL = 0.5;
/** The ear goes from a whisper to an aeroplane, a small loudspeaker does not: loud becomes less loud. Decibels, seconds. */
const SQUEEZE = { threshold: -34, knee: 22, ratio: 3.2, attack: 0.004, release: 0.35 };

/** What lies between a place on the car and whoever listens: how much gets through, and up to which pitch. */
export interface Muffle {
  gain: number;
  upTo: number;
}
export const NOTHING_BETWEEN: Muffle = { gain: 1, upTo: 20000 };

export interface Film {
  rows: Float32Array;
  why: Extract<News, { about: 'film' }>['why'];
}

export class RunningCar {
  /** Which share of the time this computer needs to keep up. */
  load = 0;
  onFilm: (film: Film) => void = () => {};
  /** What comes out of the thread, the oldest first. */
  private readonly looks: { frame: number; row: Float32Array }[] = [];
  private readonly row = new Float32Array(WIDTH);
  private readonly sight = new Sight(this.row);
  private seen = false;
  private heard: Heard | null = null;
  private began = performance.now();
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
      this.looks.push(news);
      if (this.looks.length > MOST) this.looks.splice(0, this.looks.length - MOST);
    } else if (news.about === 'film') this.onFilm(news);
    else this.load = news.load;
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

  /** Puts it on the road, so many metres along it, or back into the workshop. */
  go(road: number | null) {
    this.tell({ to: 'go', road });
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

  /** Where the ears are in the car, and which way they face. */
  listenFrom(at: Triple, forwards: Triple, up: Triple) {
    this.ears?.listenFrom(at, forwards, up);
  }

  muffle(place: Place, muffle: Muffle) {
    this.ears?.muffle(place, muffle);
  }

  /** What is to be seen now. Null until something is. The same object each time. */
  now(): Sight | null {
    const { looks, frame } = this;
    while (looks.length > 1 && looks[1].frame <= frame) looks.shift();
    const [one, two] = looks;
    if (one && one.frame <= frame) {
      if (two) blend(one.row, two.row, (frame - one.frame) / (two.frame - one.frame), this.row);
      else this.row.set(one.row);
      this.seen = true;
    }
    return this.seen ? this.sight : null;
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
  private readonly volume: GainNode;
  private readonly ways: Record<Place, { gain: GainNode; filter: BiquadFilterNode }>;

  constructor(private readonly context: AudioContext, node: AudioWorkletNode) {
    this.volume = new GainNode(context, { gain: 1 });
    const squeeze = new DynamicsCompressorNode(context, SQUEEZE);
    const scale = new GainNode(context, { gain: PASCAL });
    scale.connect(squeeze).connect(this.volume).connect(context.destination);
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
