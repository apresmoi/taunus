// Types for motion.mjs, which the website imports.

export interface Place {
  translation: number[];
  /** A quaternion: x, y, z, w. */
  rotation: number[];
}

/** `motion` is that entry of engine.json. */
export function place(engine: { motion: unknown }, name: string, rest: Place, angle: number): Place & { scale: number[] };

/** Prepares the mesh of the timing belt for running: the function it returns writes the points for a crank angle. */
export function beltRunner(
  engine: { motion: unknown },
  positions: ArrayLike<number>,
  normals: ArrayLike<number>,
): (angle: number, position: Float32Array, normal: Float32Array) => void;
