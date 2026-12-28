// What is about the owner's own car and not about any Taunus: what its photos and recordings showed, and remarks beside
// the general texts. Only the website on the owner's computer has it. tools/guide.py puts it together from cars/<id>/mine.

import { fileOf, perCar } from '../cars/car';
import { loadTexts } from './json';

/** Something that caught the eye in the owner's photos, or the ear in recordings of the engine. */
export interface Finding {
  id: string;
  /** Missing if it was the photos. */
  from?: 'recordings';
  title: string;
  seen: string;
  matters: string;
  check: string;
  sure: 'certain' | 'likely' | 'unsure';
  level: 'urgent' | 'soon' | 'note';
  /** Missing for the engine bay. */
  area?: 'outside' | 'underneath' | 'inside';
  picture: string;
  /** The recorded noise that it is about. */
  noise?: string;
  spot?: [number, number, number];
  place?: [number, number, number];
}

/** Remarks about the owner's car, by the ids of what they stand beside. cars/<id>/mine/FORMAT.md describes them. */
export interface Notes {
  parts: Record<string, string[]>;
  problems: Record<string, { first?: string[]; checks?: Record<string, string[]> }>;
  circuits: Record<string, { notes?: string[]; steps?: Record<string, string[]> }>;
  search: Record<string, string[]>;
  shop: Record<string, string[]>;
  tuning: { intro?: string[]; steps?: Record<string, string[]>; tools?: Record<string, string[]>; findings?: Record<string, string> };
}

export interface Mine {
  findings: Finding[];
  notes: Notes;
}

const NOTHING: Mine = { findings: [], notes: { parts: {}, problems: {}, circuits: {}, search: {}, shop: {}, tuning: {} } };

export const loadMine = perCar(async (car) => (car.has.mine ? loadTexts<Mine>(fileOf(car, 'private/guide/mine.json')) : NOTHING));
