// How far the car has moved away from what Ford built, as tools/alignment.py put it together from
// cars/<id>/alignment: what is out of line, and what was changed.

import { fileOf, perCar } from '../cars/car';
import { loadTexts } from './json';

type Triple = [number, number, number];

/** Something measured on the car, beside what it should be. */
export interface Reading {
  what: string;
  now: string;
  /** Empty where Ford gives no figure. */
  should: string;
  source: string[];
  /** How it was measured, and how it is known what it should be. */
  measured: string;
  known: string;
  ruler?: Ruler | null;
}

/** Where to draw a measurement on the car, in metres. */
export interface Ruler {
  label: string;
  /** The words alone go here, when there is no line to draw. */
  spot?: Triple;
  /** From end to end: as the car is, by how far each end is off, and as Ford had it. */
  is?: [Triple, Triple];
  by?: [Triple, Triple];
  should?: [Triple, Triple];
  /** Half of the short stroke across each end of a length. */
  stroke?: Triple;
}

export interface Line {
  id: string;
  /** What it is about, in a word or two. */
  short: string;
  title: string;
  /** How far, in short: "2.3°". */
  far: string;
  /** What has moved, if it moved in one piece. */
  piece?: string;
  /** Otherwise the nodes of the 3D models that it is about. */
  nodes?: string[];
  readings: Reading[];
  rulers: Ruler[];
  level: 'note' | 'soon' | 'urgent';
  means: string;
  check: string;
  /** From where to look at it, in degrees, and how many metres of it, if that is not all of it. */
  look?: { azimuth: number; polar: number; radius?: number };
}

/** Parts that moved together, and how: from where they should be to where they are. */
export interface Piece {
  id: string;
  name: string;
  /** The parts, by keyOf in viewer/car/apart.ts: a gauge on the dashboard has the name of its sender on the engine. */
  nodes: string[];
  /** Which of the two places the 3D models show. */
  modelled: 'is' | 'should';
  /** Whether it stays where it is, and only its double is moved: the bodywork carries nearly everything. */
  still?: boolean;
  /** Metres in the car. */
  pivot: Triple;
  /** A turn about this axis through the pivot, by its length in degrees. */
  turn: Triple;
  shift: Triple;
}

/** Something that is not as Ford fitted it. */
export interface Change {
  id: string;
  name: string;
  nodes: string[];
  now: string;
  ford: string;
  effect: string;
  verdict: 'fine' | 'watch' | 'put right';
  sure: 'certain' | 'likely';
  catalogue: { page: number; fig: string }[];
  picture?: string;
  /** The same place on an original car. */
  reference?: string;
  /** Shown by the whole car in the colours that it had at first. */
  asNew?: boolean;
}

export interface Alignment {
  /** How it was measured, and how sure that is. */
  note: string;
  pieces: Piece[];
  lines: Line[];
  /** What is as it should be. */
  straight: Reading[];
  /** What the photos cannot tell, and how to measure it. */
  gaps: { what: string; how: string }[];
  changes: Change[];
  /** What looks changed but is Ford's own, and why. */
  unchanged: { name: string; why: string; nodes: string[] }[];
}

/** Null when nothing has been measured yet. */
export const loadAlignment = perCar(async (car) => (car.has.alignment ? loadTexts<Alignment>(fileOf(car, 'private/alignment/alignment.json')) : null));
