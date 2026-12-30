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
}

/** Seconds from where the car is let go to the blow. */
export const APPROACH = 1.6;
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
export function stage({ into, speed, aside }: Trial, station: number): { from: number; things: Obstacle[] } {
  const nose = 2.1; // metres from the middle of the car
  const put = (name: string, kind: Kind, left: number, base: number, depth: number, width: number, height: number, turn: number): Obstacle => {
    const { x, z, heading } = position(station, left);
    const foot = profile(station, left);
    return { name, kind, station, left, x, z, foot, bottom: foot + base, top: foot + base + height, sine: Math.sin(heading + turn), cosine: Math.cos(heading + turn), width: width / 2, depth: depth / 2 };
  };
  const from = (station - speed * APPROACH - nose - (into === 'car' ? 2.18 : 0.5) + length) % length;
  if (into !== 'fence') {
    const [kind, depth, width, height, turn] = SIZES[into];
    return { from, things: [put(`${kind}/trial`, kind, lane - aside, 0, depth, width, height, turn)] };
  }
  const first = lane - aside - ((SPANS - 1) / 2 + 0.5) * SPAN + SPAN / 2;
  return {
    from,
    things: [
      ...Array.from({ length: SPANS + 1 }, (_, i) => put(`post/trial/${i}`, 'post', first + i * SPAN, 0, 0.125, 0.13, 1.3, 0)),
      ...Array.from({ length: SPANS }, (_, i) => ({ ...put(`wires/trial/${i}`, 'wires', first + (i + 0.5) * SPAN, 0.28, SPAN, 0.014, 0.9, Math.PI / 2), posts: [`post/trial/${i}`, `post/trial/${i + 1}`] as [string, string] })),
    ],
  };
}
