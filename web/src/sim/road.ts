import { dirt, surveyBends, unpaved } from './dirt';
import type { Road } from './car';
import { landAt, surfaceAt } from './land';
import survey from './land/survey.json' with { type: 'json' };
import { angle, bridge, crossings, ease, elevation, ford, gravel, hump, length, nearest, offset, position,
  rails, unpack, village, windowAt, wrap } from './land/alignment';

export { bridge, crossings, ford, gravel, hump, length, nearest, position, rails, village };

export const places = [
  { id: 'ruta', name: 'Provincial Route 72', es: 'Ruta Provincial 72', at: 20 },
  { id: 'mill', name: 'Windmill', es: 'Molino', at: 1017 },
  { id: 'hills', name: 'The climb', es: 'La subida', at: 648 },
  { id: 'crest', name: 'The crest', es: 'La lomada', at: 1750 },
  { id: 'bridge', name: 'San Teófilo bridge', es: 'Puente San Teófilo', at: bridge[0] - 48 },
  { id: 'rail', name: 'Railway crossing', es: 'Paso a nivel', at: Math.round(crossings[0]) - 52 },
  { id: 'village', name: 'Saldungaray', es: 'Saldungaray', at: 6205 },
  { id: 'gravel', name: 'Dirt road 106-10', es: 'Camino de tierra 106-10', at: 9550 },
];

// Estimated station, left offset and depth in metres. The shader reads the same repairs.
export const repairs = [
  [93, -2, .006], [427, -1.5, .008], [844, 2, .007], [1521, -2, .006],
  [2462, -1.4, .01], [2610, 2, .009], [3547, -.94, .006], [4650, -2, .008],
  [4691, 1.2, .009], [5359, -2.3, .006], [5654, -1.8, .01], [5831, 2, .008],
];
export const holes = [
  [377, -2.61, -.04], [379, -2.86, -.023], [1220, -.92, -.035], [2245, 2.4, -.026],
  [2246.4, 2.9, -.034], [3193, -3.4, -.029], [3839, -2.58, -.031], [3842, -2.36, -.044],
  [4723, 1.1, -.035], [4728, 1.26, -.026], [5403, -2.85, -.049], [5404.2, -2.56, -.022],
];

const levels = new Int32Array(unpack(survey.heights).buffer);
const height = new Float64Array(length + 1);
const bank = new Float64Array(length + 1);
const speed = new Float64Array(length);
for (let i = 0; i <= length; i++) {
  const index = Math.floor(i / 5) % levels.length, t = (i % 5) / 5;
  const a = levels[(index + levels.length - 1) % levels.length], b = levels[index];
  const c = levels[(index + 1) % levels.length], d = levels[(index + 2) % levels.length];
  height[i] = .001 * (b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a))));
  if (i === length) break;
  const change = angle[i + 1] - angle[i];
  const town = i >= village[0] && i < village[1];
  const dirt = i >= gravel[0] && i < gravel[1];
  // Run the crossfall out before reaching the level kerbs at either end of town.
  const approach = windowAt(i, village[0] - 42, village[1] + 42, 42);
  bank[i] = -.046 * Math.tanh(change * 105) * (1 - approach);
  // Estimated cornering at up to 2.3 m/s², with less grip on loose soil.
  const slow = Math.min(Math.abs(i - crossings[0]), Math.abs(i - crossings[1])) < 7 || (i >= ford[0] && i <= ford[1]);
  speed[i] = Math.min(Math.sqrt((dirt ? 1.45 : 2.3) / Math.abs(change)),
    slow ? 5 : town ? Math.abs(i - hump) < 5 ? 4 : 8.5 : dirt ? 14 : i < 325 ? 21 : 33);
}
bank[length] = bank[0];
surveyBends(angle);
// Allow 2 m/s² braking and 1 m/s² acceleration, including across the seam.
for (let i = length * 2 - 1; i >= 0; i--)
  speed[i % length] = Math.min(speed[i % length], Math.sqrt(speed[(i + 1) % length] ** 2 + 4));
for (let i = 0; i < length * 2; i++)
  speed[(i + 1) % length] = Math.min(speed[(i + 1) % length], Math.sqrt(speed[i % length] ** 2 + 2));

export function profile(metres: number, left: number) {
  const distance = wrap(metres), i = Math.floor(distance), t = distance - i;
  const side = Math.abs(left);
  const level = height[i] + t * (height[i + 1] - height[i]);
  const slope = bank[i] + t * (bank[i + 1] - bank[i]);
  const land = landAt(i), next = landAt(i + 1);
  const half = land.half + t * (next.half - land.half);
  const edge = Math.min(1, side / half);
  const crown = level + slope * Math.sign(left) * edge * half - .044 * ease(edge) * (1 - Math.abs(slope) * 20);
  if (side <= half) return crown;
  const margin = left > 0 ? land.left : land.right;
  const after = left > 0 ? next.left : next.right;
  const shoulder = margin.shoulder + t * (after.shoulder - margin.shoulder);
  const depth = margin.deep + t * (after.deep - margin.deep);
  const bottom = (margin.ditch || shoulder + 2) * (1 - t) + (after.ditch || shoulder + 2) * t;
  const town = windowAt(distance, village[0] - 5, village[1] + 5, 10);
  const water = windowAt(distance, bridge[0] - 7, bridge[1] + 7, 9);
  const top = crown + .14 * town * ease((side - half) / .16) -
    (1 - town) * (.095 * ease((side - half) / (shoulder - half)) + depth * windowAt(side, shoulder, bottom * 2 - shoulder, bottom - shoulder))
    - 3.5 * water * ease((side - 4.95) / 3.3);
  if (side < 9) return top;
  const point = position(distance, left);
  return top + (elevation(point.x, point.z) - top) * ease((side - 9) / (town ? 9 : 16));
}

// ISO 8608, estimated Gd(0.1) = 128e-6 m³ between B and C. Integrating spatial
// white noise divides its one-sided PSD by (2 pi n)². Leak below about 0.02 cycles/m.
const samples = new Float32Array(length * 20);
let seed = 1776;
let rise = 0;
for (let i = -2000; i < samples.length; i++) {
  seed = (Math.imul(seed, 1664525) + 1013904223) | 0;
  rise = 0.994 * rise + (seed / 2147483648) * Math.sqrt((3 * 0.05 * 128e-6 * (2 * Math.PI * 0.1) ** 2) / 2);
  if (i >= 0) samples[i] = rise;
}
export function rough(distance: number) {
  const index = Math.floor(distance);
  const fraction = distance - index;
  const before = samples[(index + samples.length - 1) % samples.length];
  const here = samples[index];
  const next = samples[(index + 1) % samples.length];
  const after = samples[(index + 2) % samples.length];
  return (
    here +
    0.5 *
      fraction *
      (next -
        before +
        fraction * (2 * before - 5 * here + 4 * next - after + fraction * (3 * (here - next) + after - before)))
  );
}
// Index small defects by metre so the tyre's five samples do not search the lap.
const defects: number[][][] = Array.from({ length }, () => []);
for (const spot of [...repairs, ...holes])
  for (let i = Math.floor(spot[0]) - 2; i <= spot[0] + 2; i++) defects[i].push(spot);

export function relief(metres: number, left: number) {
  const distance = wrap(metres);
  const side = Math.abs(left);
  let y = profile(distance, left);
  if (side >= 12) return y;
  const land = landAt(distance);
  if (unpaved(land.paving)) y += dirt(distance, left);
  const town = windowAt(distance, village[0], 6690, .5);
  const fordDeck = windowAt(distance, ford[0], ford[1], 2);
  const span = windowAt(distance, bridge[0], bridge[1], 1);
  const crossing = Math.min(Math.abs(distance - crossings[0]), Math.abs(distance - crossings[1]));
  let defectsHere = 0;
  if (distance > bridge[0] - 1 && distance < bridge[1] + 1)
    for (const joint of bridge) defectsHere -= .011 * ease(1 - Math.abs(distance - joint) / .095);
  if (crossing < 5) {
    const skew = distance < village[0] ? .04 : -.203;
    for (const rail of rails) defectsHere += .014 * ease(1 - Math.abs(distance - rail - left * skew) / .115);
  }
  if (town) {
    defectsHere += .005 * Math.cos((distance * Math.PI) / .085) * town;
    if (Math.abs(distance - hump) < 1.75) defectsHere += .04 * (1 + Math.cos(((distance - hump) * Math.PI) / 1.75));
  }
  if (fordDeck) defectsHere += .009 * fordDeck * ease(1 - Math.abs((distance - ford[0]) % 4.5 - 2.25) / .11);
  if (distance < village[0]) {
    for (const [station, offset, rise] of defects[Math.floor(distance)]) {
      const x = distance - station, z = left - offset;
      defectsHere += rise * (rise < 0 ? ease(1 - (x / .38) ** 2 - (z / .26) ** 2)
        : ease((1.7 - Math.abs(x)) * 10) * ease((1 - Math.abs(z)) * 10));
    }
    const settlement = Math.min(Math.abs(distance - 830), Math.abs(distance - 3107), Math.abs(distance - 5036));
    defectsHere -= .023 * ease(1 - settlement / 1.84);
    defectsHere -= .039 * ease((side - 3.25) / .5) * windowAt(distance, 3185, 3204, 4);
    defectsHere += .007 * Math.sin(distance * 12) * windowAt(distance, 5801, 5860, 10);
  }
  y += defectsHere * ease((land.half + .6 - side) / .6);
  return y + rough(wrap(distance + .16 * Math.sin(left)) * 20) * (1 + ease((side - 3.65) / 1.5) - .62 * (fordDeck + span)) *
    (1 - ease((side - 5) / 7));
}
export function at(metres: number, left = 0) {
  const point = position(metres, left);
  return {
    ...point,
    y: relief(point.metres, left),
    curvature: angle[Math.floor(point.metres) + 1] - angle[Math.floor(point.metres)],
    speed: speed[Math.floor(point.metres)],
    left,
  };
}
/** Metres to the left of the middle of the road where one drives: on the right. */
export const lane = -1.825;
/** Metres along the road, and whether somebody comes back along it there, on the other side. */
export interface Spot {
  metres: number;
  back: boolean;
}
/** Where a car stands in its lane at a spot, and which way it faces. */
export function standing({ metres, back }: Spot) {
  const { x, z, heading } = position(metres, back ? -lane : lane);
  return { x, z, heading: back ? heading + Math.PI : heading };
}
export const start = at(places[0].at, lane);
export function along(x: number, z: number, _hint?: number) {
  const distance = nearest(x, z);
  const point = at(distance, offset(x, z, distance));
  point.x = x;
  point.z = z;
  return point;
}
export const route: Road = (x, z, out) => {
  const distance = nearest(x, z);
  const left = offset(x, z, distance);
  const i = Math.floor(distance);
  const bend = angle[i + 1] - angle[i];
  const heading = angle[i] + bend * (distance - i);
  const sin = Math.sin(heading),
    cos = Math.cos(heading);
  out.height = relief(distance, left);
  // Average over the estimated footprint to avoid feeding point slopes into tyre damping.
  const forward =
    (relief(wrap(distance + 0.05), left) - relief(wrap(distance - 0.05), left)) /
    (0.1 * Math.max(0.4, 1 - left * bend));
  const lateral = (relief(distance, left + 0.06) - relief(distance, left - 0.06)) / 0.12;
  out.ny = 1 / Math.sqrt(1 + forward * forward + lateral * lateral);
  out.nx = -(forward * sin + lateral * cos) * out.ny;
  out.nz = -(forward * cos - lateral * sin) * out.ny;
  out.surface = surfaceAt(distance, left);
};
