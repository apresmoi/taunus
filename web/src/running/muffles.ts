// How the car keeps its noises from the people in it.

import type { Place } from './orders';

/** What lies between a place on the car and whoever listens: how much gets through, and up to which pitch. */
export interface Muffle {
  gain: number;
  upTo: number;
}
export const NOTHING_BETWEEN: Muffle = { gain: 1, upTo: 20000 };

/** What the sheets and linings of a car of that time let through, estimated from tests of such cars: 20 to 25 dB less than outside, and hardly any high notes. */
export const SHUT_IN: Record<Place, Muffle> = {
  tail: { gain: 0.15, upTo: 260 },
  intake: { gain: 0.15, upTo: 480 },
  engine: { gain: 0.12, upTo: 620 },
  front: { gain: 0.08, upTo: 600 },
  grille: { gain: 0.07, upTo: 2600 },
  gearbox: { gain: 0.5, upTo: 1100 },
  axle: { gain: 0.42, upTo: 800 },
  road: { gain: 0.22, upTo: 700 },
  // It comes in round the doors and windows.
  air: { gain: 0.115, upTo: 2500 },
  dash: { gain: 0.75, upTo: 16000 },
};
/** What gets out of a shut car from behind its dashboard. */
export const SHUT_OUT: Muffle = { gain: 0.05, upTo: 900 };
