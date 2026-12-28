// Spots that are easy to find on a car and in a photo of it: the middle of a wheel, a corner of the windscreen.

import { Vector3 } from 'three';
import { t } from '../../lang';
import type { CarScene } from './car-scene';

export interface Landmark {
  name: string;
  at: Vector3;
}

/** On which part it is, and in which direction it is the farthest corner of that. Without one it is its middle, on the outside. */
const SPOTS: { name: string; nodes: string[]; way?: [number, number, number] }[] = [
  { name: t('Middle of the front wheel'), nodes: ['tyre-front'] },
  { name: t('Middle of the rear wheel'), nodes: ['tyre-rear'] },
  { name: t('Lower corner of the windscreen'), nodes: ['windscreen'], way: [1, -0.9, 0.5] },
  { name: t('Upper corner of the windscreen'), nodes: ['windscreen'], way: [1, 1.6, -0.4] },
  { name: t('Middle of the door handle'), nodes: ['driver-door-handle', 'passenger-door-handle'] },
  { name: t('Middle of the tail lamp'), nodes: ['tail-lamp'] },
  { name: t('Middle of the headlamp'), nodes: ['headlamp'] },
  { name: t('Middle of the front indicator'), nodes: ['indicator'] },
  { name: t('Rearmost corner of the side windows'), nodes: ['rear-side-window', 'rear-door-window'], way: [0, -0.3, -1] },
  { name: t('Lower corner of the rear window'), nodes: ['rear-window'], way: [1, -1, -0.5] },
  { name: t('Upper corner of the rear window'), nodes: ['rear-window'], way: [1, 1.6, 0.4] },
  { name: t('Middle of the fuel flap'), nodes: ['fuel-flap'] },
  { name: t('End of the front bumper, at the side'), nodes: ['front-bumper'], way: [0.6, 0, -1] },
  { name: t('End of the rear bumper, at the side'), nodes: ['rear-bumper'], way: [0.6, 0, 1] },
  { name: t('Middle of the number plate'), nodes: ['front-plate', 'rear-plate'] },
];
const COVERED = 0.09; // metres by which something may stand in front of a spot that still counts as seen

/** Those that can be seen from a place, the ones that tell most about the view first. */
export function landmarksFrom(scene: CarScene, eye: Vector3): Landmark[] {
  const seen: Landmark[] = [];
  for (const { name, nodes, way } of SPOTS) {
    for (const part of scene.parts) {
      const side = part.node.match(/-(left|right)$/)?.[1];
      const node = nodes.find((one) => part.node === one || (side && (part.node === `${one}-${side}` || part.node.replace(`-${side}`, '') === one)));
      if (!node || part.group !== 'body' || !scene.isShown(part)) continue;
      const turns = side ? [side === 'left' ? 1 : -1] : way ? [1, -1] : [node.startsWith('driver') ? 1 : node.startsWith('passenger') ? -1 : 0];
      for (const turn of turns) {
        const at = way ? scene.cornerOf(part, new Vector3(way[0] * (turn || 1), way[1], way[2])) : scene.outsideOf(part, eye);
        if (at && scene.sees(eye, at, COVERED)) seen.push({ name, at });
      }
    }
  }
  return spread(seen);
}

/** Each next one is as far as possible from those before it, so that a few are enough. */
function spread(all: Landmark[]): Landmark[] {
  const left = [...all];
  const chosen = left.splice(0, 1);
  while (left.length) {
    const far = left.map(({ at }) => Math.min(...chosen.map((one) => one.at.distanceTo(at))));
    chosen.push(...left.splice(far.indexOf(Math.max(...far)), 1));
  }
  return chosen;
}
