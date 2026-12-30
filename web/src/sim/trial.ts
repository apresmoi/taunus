// A crash test: the car is let go in front of something, out of gear and with nobody at the wheel, as in a laboratory. What
// that is and how it goes on is said here, without the road (stage.ts), which the page only loads once somebody goes there.

export const TARGETS = ['cow', 'tree', 'pole', 'fence', 'car', 'wall'] as const;
export type Target = (typeof TARGETS)[number];
export interface Trial {
  into: Target;
  /** Metres a second. */
  speed: number;
  /** Metres that the car goes past the middle of it, to the left. */
  aside: number;
  /** Optional trunk diameter in metres for testing younger trees. */
  diameter?: number;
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
