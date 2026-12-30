// A crash test: the car is let go in front of something, out of gear and with nobody at the wheel, as in a laboratory. The
// thread that runs the car and the picture both ask here what stands where.

import { lane, length, position, profile } from './road';
import type { Obstacle } from './scenery';
import type { Kind } from './wreck';

export const TARGETS = ['cow', 'tree', 'pole', 'fence', 'car', 'wall'] as const;
export type Target = (typeof TARGETS)[number];
export interface Trial {
  into: Target;
  /** Metres a second. */
  speed: number;
  /** Metres that the car goes past the middle of it, to the left. */
  aside: number;
  /** From how many metres on the driver sees it, and brakes as hard as they can a second later. Null: nobody brakes. */
  sees: number | null;
}

/** Where on the road these tests are made: straight and open. */
export const STATION = 3620;
/** Seconds from where the car is let go to the blow, or to where the driver sees what is in the way. */
export const APPROACH = 1.2;
/** Seconds from seeing something to the foot on the brake (ANSV, Dossier de investigación 8, 2022). */
export const REACTS = 1;
/** Metres at which a dark animal can be made out by dipped headlamps on a road without lamps (CESVI Argentina in Diario de Cuyo, 25 April 2009). */
export const BY_NIGHT = 35;
/** m/s² of a Taunus GT that stops from 100 km/h in 58.5 m (Corsa 467). */
export const BRAKES = 100 ** 2 / 3.6 ** 2 / 2 / 58.5;

/** m/s that the car loses on the way there, to the air and its tyres. Estimated from how it coasts. */
export const coasts = (speed: number) => (0.15 + 0.00052 * speed * speed) * APPROACH;

/** How fast one still is when one gets to something that one has seen from so many metres, at so many m/s. 0 if one stops before. */
export function arrivesAt(speed: number, sees = BY_NIGHT): number {
  const left = sees - speed * REACTS;
  return left <= 0 ? speed : Math.sqrt(Math.max(0, speed * speed - 2 * BRAKES * left));
}
/** Metres along the way of the car, across it and up: a cow that crosses the road, a grown eucalyptus, a pole of the power line, a stretch of fence, a saloon from behind and a block of concrete. */
const SIZES: Record<Exclude<Target, 'fence'>, [kind: Kind, depth: number, width: number, height: number, turn: number]> = {
  cow: ['cow', 1.88, 0.82, 1.39, Math.PI / 2],
  tree: ['tree', 0.42, 0.42, 13, 0],
  pole: ['pole', 0.24, 0.24, 9, 0],
  car: ['car', 4.36, 1.66, 1.41, 0],
  wall: ['wall', 1.2, 4, 1.5, 0],
};
const [SPAN, SPANS] = [5, 4]; // metres from post to post of the fence, and how many of these

/** What stands in the way at a station of the road, and where the car is let go. */
export function stage({ into, speed, aside, sees }: Trial, station: number): { from: number; metres: number; things: Obstacle[] } {
  const nose = 2.1; // metres from the middle of the car
  const put = (name: string, kind: Kind, left: number, base: number, depth: number, width: number, height: number, turn: number): Obstacle => {
    const { x, z, heading } = position(station, left);
    const foot = profile(station, left);
    return { name, kind, station, left, x, z, foot, bottom: foot + base, top: foot + base + height, sine: Math.sin(heading + turn), cosine: Math.cos(heading + turn), width: width / 2, depth: depth / 2 };
  };
  // To the blow
  const metres = speed * APPROACH + (sees ?? 0);
  const from = (station - metres - nose - (into === 'car' ? 2.18 : into === 'cow' ? 0.4 : 0.2) + length) % length;
  if (into !== 'fence') {
    const [kind, depth, width, height, turn] = SIZES[into];
    return { from, metres, things: [put(`${kind}/trial`, kind, lane - aside, 0, depth, width, height, turn)] };
  }
  const first = lane - aside - ((SPANS - 1) / 2 + 0.5) * SPAN + SPAN / 2;
  return {
    from,
    metres,
    things: [
      ...Array.from({ length: SPANS + 1 }, (_, i) => put(`post/trial/${i}`, 'post', first + i * SPAN, 0, 0.125, 0.13, 1.3, 0)),
      ...Array.from({ length: SPANS }, (_, i) => ({ ...put(`wires/trial/${i}`, 'wires', first + (i + 0.5) * SPAN, 0.28, SPAN, 0.014, 0.9, Math.PI / 2), posts: [`post/trial/${i}`, `post/trial/${i + 1}`] as [string, string] })),
    ],
  };
}
