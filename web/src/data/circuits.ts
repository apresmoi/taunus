// The electrical circuits: the way of the current from the battery to what it works, as cars/<id>/circuits
// describes it. Shown with the problems that they explain.

import { fileOf, perCar } from '../cars/car';
import { loadTexts } from './json';

/** Something that the current passes: a part, a wire, or the car's metal. */
export interface Step {
  /** A part of the guide. */
  part?: string;
  /** Something that the guide does not have, and its node in the 3D model if there is one. */
  name?: string;
  node?: string;
  /** Where on it: a terminal, or the number of a fuse. */
  at?: string;
  /** The colour of a wire in Ford's letters, the base colour first. Empty if it is not known. */
  wire?: string;
  /** The colour that Ford's older cars had, for a wire whose own is not known. */
  book?: string;
  /** What a wire runs in, as nodes of the 3D models: looms, and cables of their own. */
  loom?: string[];
  nodes?: string[];
  sure?: 'certain' | 'likely' | 'unknown';
  source?: string;
  note?: string;
  earth?: string;
}

export interface Circuit {
  id: string;
  name: string;
  /** In the other language. */
  other: string;
  /** The problems of the guide that it explains. */
  problems: string[];
  live: string;
  ways: { name: string; steps: Step[] }[];
  /** Where to put the multimeter first. */
  measure: string;
  notes: string;
  sources: string[];
}

export const loadCircuits = perCar(async (car) => (car.has.circuits ? (await loadTexts<{ circuits: Circuit[] }>(fileOf(car, 'circuits/circuits.json'))).circuits : []), { isShared: true });

/** The nodes of the 3D models that a step names itself. */
export function nodesOf({ node, loom = [], nodes = [] }: Step): string[] {
  return node ? [node] : [...loom, ...nodes];
}
