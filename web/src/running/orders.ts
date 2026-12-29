// What the page, the thread that runs the car and the loudspeaker say to each other.

import type { Spot } from '../sim/road';
import type { Dent } from '../sim/shell';
import type { Controls, Faults, Voice } from '../sim/types';
import type { Bent, Crash, Hit, Moves } from '../sim/wreck';
import type { Wishes } from './driver';

/** The voices that come from about the same place on the car, and that place: metres in the car, as in its models. */
export const PLACES = {
  tail: { voices: ['tailpipe'], at: [0.6, 0.33, -2.2] },
  intake: { voices: ['intake'], at: [0.24, 0.86, 1.3] },
  engine: { voices: ['engine', 'exhaust', 'starter'], at: [0, 0.62, 1.3] },
  front: { voices: ['belt'], at: [0, 0.62, 1.68] },
  gearbox: { voices: ['gearbox'], at: [0, 0.4, 0.55] },
  axle: { voices: ['axle', 'brakes'], at: [0, 0.32, -1.28] },
  road: { voices: ['tyres', 'body'], at: [0, 0.2, 0] },
  grille: { voices: ['horn'], at: [0, 0.49, 1.85] },
  air: { voices: ['wind'], at: [0, 1.15, 0.6] },
  dash: { voices: ['dash'], at: [-0.05, 0.9, 0.62] },
} as const satisfies Record<string, { voices: readonly Voice[]; at: readonly [number, number, number] }>;
export type Place = keyof typeof PLACES;
export const PLACE_NAMES = Object.keys(PLACES) as Place[];

/** Frames of sound a second. */
export const RATE = 48000;

export interface Start {
  /** Its id in docs/family/family.json. */
  version: string;
  /** Kelvins that it has stood in, or warm from driving. */
  start: number | 'warm';
  faults: Faults;
}

/** From the page to the car's thread. */
export type Order =
  | ({ to: 'start'; speaker: MessagePort | null } & Start)
  /** Turns the key, pulls the choke, switches lamps. */
  | { to: 'set'; controls: Partial<Controls> }
  /** The driver turns the key until it runs. */
  | { to: 'startUp' }
  /** What the driver is to do with pedals, wheel and lever. */
  | { to: 'drive'; wishes: Wishes }
  /** Puts it down on the road, or for null in the workshop, whole again and with its engine running if it has run before. */
  | { to: 'go'; spot: Spot | null }
  /** It becomes another version, wherever it is and while it runs. */
  | { to: 'become'; version: string }
  /** Keeps the engine at so many revolutions with the pedal. Null gives that back to the driver. */
  | { to: 'hold'; rpm: number | null }
  | { to: 'break'; faults: Faults }
  /** How fast its time runs: 1 as in life. */
  | { to: 'pace'; pace: number }
  /** Asks for a film of the last turns of the engine. */
  | { to: 'film'; cycles: number }
  /** Lets its time stand still, or go on. A loudspeaker that is silent does that, too. */
  | { to: 'rest'; rests: boolean }
  | { to: 'stop' };

/** What the car has broken beside the road, how fast it went in the world, and when. */
export interface Blow {
  station: number;
  left: number;
  vx: number;
  vz: number;
  time: number;
}

/** From the car's thread to the page. */
export type News =
  /** Something beside the road has given way. Null: all of it stands again by this frame. */
  | { about: 'scenery'; frame: number; blow: Blow | null }
  /** What is to be seen when the loudspeaker has come to this frame, and where the things are by then that a crash has moved, as far as they still move. */
  | { about: 'look'; frame: number; row: Float32Array<ArrayBuffer>; moves?: Moves }
  /** What a crash has bent by then, all of it. */
  | { about: 'dents'; frame: number; dents: Dent[] }
  /** The same as a whole: how far the body has been pushed out of its shape. Null: it is straight again. */
  | { about: 'bent'; frame: number; bent: Bent | null }
  /** Something beside the road has been hit. Null: all of it stands again as it always did. */
  | { about: 'hit'; frame: number; hit: Hit | null }
  /** A crash is over. */
  | { about: 'crash'; frame: number; crash: Crash }
  | { about: 'film'; rows: Float32Array<ArrayBuffer>; why: 'asked' | 'backfire' | 'afterfire' }
  /** Which share of the time it needs to keep up. Above 1 it can't. */
  | { about: 'load'; load: number };

/** From the car's thread to the loudspeaker: sound for each place, one after the other in a row. */
export interface Sound {
  frames: number;
  sound: Float32Array<ArrayBuffer>;
}

/** From the loudspeaker to the car's thread. */
export interface Hunger {
  /** Frames that it could take now. */
  room: number;
}

/** From the loudspeaker to the page: which frame is heard at which time of the audio clock. */
export interface Heard {
  frame: number;
  time: number;
}
