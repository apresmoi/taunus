// Where the microphones sat while the engine was recorded: as the videos show it, and as the owner says.

import { createStore } from 'zustand/vanilla';
import { fileOf, perCar } from '../cars/car';
import { loadJson, loadTexts } from './json';

/** A spot on the car in metres, and the way out of the surface there. */
export interface Spot {
  at: [number, number, number];
  facing: [number, number, number];
}

/** A place that a microphone had for a while, as far as the videos show it. */
export interface MicPlace extends Spot {
  id: string;
  name: string;
  /** When that was. */
  when: string;
  note: string;
  /** Whether the microphone is in the picture. */
  seen: boolean;
  picture?: string;
  /** Where to look at it from, in degrees, and how much around it, in metres. */
  look: { azimuth: number; polar: number; radius: number };
}

interface Placed {
  /** What the owner has placed, by the ids of the places. */
  spots: Record<string, Spot & { saved: string }>;
  failed: boolean;
}

/** Only tools/serve.py takes what is placed, on the owner's computer. */
const PLACED = 'private/noise/placed.json';

export const loadMicrophones = perCar(async (car) => {
  if (!car.has.microphones) return null;
  const [{ places }, { places: spots }] = await Promise.all([
    loadTexts<{ places: MicPlace[] }>(fileOf(car, 'private/noise/mics.json')),
    loadJson<{ places: Placed['spots'] }>(fileOf(car, PLACED)),
  ]);
  const placed = createStore<Placed>()(() => ({ spots, failed: false }));
  /** Puts a microphone somewhere, or for null back to where the videos have it. */
  const place = async (id: string, spot: Spot | null) => {
    const { [id]: _, ...others } = placed.getState().spots;
    const now = spot ? { ...others, [id]: { ...spot, saved: new Date().toISOString() } } : others;
    placed.setState({ spots: now });
    const response = await fetch(fileOf(car, PLACED), { method: 'PUT', body: JSON.stringify({ places: now }) }).catch(() => null);
    placed.setState({ failed: !response?.ok });
  };
  return { places, placed, place };
});

export type Microphones = NonNullable<Awaited<ReturnType<typeof loadMicrophones>>>;
