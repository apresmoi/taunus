// How parts look that are not shown as they are: lit up, under suspicion, see-through, or as Ford had them.

import { LineBasicMaterial, MeshBasicMaterial, MeshStandardMaterial } from 'three';
import type { Surfaces } from '../look/surface';

const ORANGE = 0xff7f45; // --accent in base.css
const BLUE = 0x3d8fd1; // --fords there

/** What the pistons of the running engine are coloured by, in order from when their cylinder fires. */
export const STROKES = [
  { name: 'Power', color: 0xe4572e },
  { name: 'Exhaust', color: 0x5f646b },
  { name: 'Intake', color: 0x3d8fd1 },
  { name: 'Compression', color: 0xf0b93a },
];

export type Markers = ReturnType<typeof makeMarkers>;

/** One set for each scene, because a material belongs to the renderer that has used it. */
export function makeMarkers(surfaces: Surfaces) {
  const lit = new MeshStandardMaterial({ color: ORANGE, roughness: 0.8, emissive: 0x7a2c0c });
  const suspect = new MeshStandardMaterial({ color: 0xd08a66, roughness: 0.85, emissive: 0x4a2010, transparent: true, opacity: 0.6, depthWrite: false });
  /** Beside the one that is being checked, which the others must not hide. */
  const suspectAside = new MeshStandardMaterial({ color: 0xd08a66, roughness: 0.85, emissive: 0x4a2010, transparent: true, opacity: 0.22, depthWrite: false });
  /** Carries the engine's power in the chosen gear. */
  const powered = new MeshStandardMaterial({ color: 0xc98a6b, roughness: 0.85, emissive: 0x33170b });
  /** As Ford built it: where something out of line should be, or what was there instead of something else. */
  const fords = new MeshStandardMaterial({ color: BLUE, roughness: 0.85, emissive: 0x123a5c, transparent: true, opacity: 0.45, depthWrite: false });
  const strokes = STROKES.map(({ color }) => new MeshStandardMaterial({ color, roughness: 0.8 }));
  for (const material of [lit, suspect, suspectAside, powered, fords, ...strokes]) surfaces.light(material);
  return {
    lit,
    suspect,
    suspectAside,
    powered,
    fords,
    strokes,
    glass: new MeshBasicMaterial({ color: 0x1c1d1f, transparent: true, opacity: 0.07, depthWrite: false }),
    edges: new LineBasicMaterial({ color: 0x1c1d1f, transparent: true, opacity: 0.3 }),
    /** Around what is lit up inside it, the bodywork takes a step back. */
    faintEdges: new LineBasicMaterial({ color: 0x1c1d1f, transparent: true, opacity: 0.13 }),
    /** Around something that is shown on its own, the rest of the car is only a hint. */
    hint: new MeshBasicMaterial({ color: 0x1c1d1f, transparent: true, opacity: 0.02, depthWrite: false }),
    hintEdges: new LineBasicMaterial({ color: 0x1c1d1f, transparent: true, opacity: 0.09 }),
  };
}
