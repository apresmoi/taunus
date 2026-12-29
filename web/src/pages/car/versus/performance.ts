// How fast each version is, as `node run.mjs src/sim/bench/driving.ts` works it out. The README of the simulation has
// these figures beside the road tests of the time: they are within 8 % of them.

export interface Performance {
  /** Seconds from a standstill to 100 km/h, km/h at most, and metres to stop from 100 km/h. */
  hundred: number;
  top: number;
  stop: number;
}

/** By the ids of docs/family/family.json. */
export const PERFORMANCE: Record<string, Performance> = {
  'ar-1974-l-saloon-4': { hundred: 18.4, top: 149, stop: 58 },
  'ar-1974-gxl-saloon-4': { hundred: 12.9, top: 164, stop: 58 },
  'ar-1975-gt-coupe': { hundred: 12.7, top: 168, stop: 58 },
  'ar-1979-gt-sp-coupe': { hundred: 11.2, top: 174, stop: 55 },
  'ar-1981-l-saloon-4': { hundred: 18.5, top: 146, stop: 50 },
  'ar-1981-ghia-saloon-4': { hundred: 12.8, top: 168, stop: 51 },
  'ar-1981-gt-coupe': { hundred: 12.5, top: 172, stop: 51 },
  'ar-1981-gt-sp-coupe': { hundred: 11.3, top: 174, stop: 46 },
  'ar-1982-ghia-s-saloon-4': { hundred: 12.0, top: 166, stop: 50 },
  'ar-1983-gt-sp5-coupe': { hundred: 11.0, top: 169, stop: 46 },
};
