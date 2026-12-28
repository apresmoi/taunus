// The room that people sit in.

import type { Vector3 } from 'three';

/** Between dashboard, floor, roof and rear window, in metres in the car: from the lower corner to the upper one. */
const [LOW, HIGH] = [[-0.72, 0.3, -1.35], [0.72, 1.32, 0.62]];

/** Whether a place in the car is in there. */
export function isInCabin(at: Vector3): boolean {
  return [at.x, at.y, at.z].every((value, i) => value > LOW[i] && value < HIGH[i]);
}
