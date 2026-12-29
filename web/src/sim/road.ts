import type { Road } from './car';

// Estimated alignment in metres. Two identical half laps rotated by pi close exactly.
// Integrating a linear curvature ramp gives a clothoid. The last ramp absorbs rounding.
export const length = 6000;
export const village = [4000, 4300];
export const gravel = [4400, 4900];
export const hump = 4190;
const turn = Math.PI - 196 / 250 - 94 / 120 - 47 / 60;
const bends = [
  [2030, 250, 216, 20],
  [2400, 120, 114, 20],
  [2720, 60, 67, 20],
  [2956, 35, 44, 44 - turn * 35],
];
function curvature(distance: number) {
  for (const [begin, radius, span, ramp] of bends) {
    const local = (distance % 3000) - begin;
    if (local >= 0 && local <= span) return Math.min(1, local / ramp, (span - local) / ramp) / radius;
  }
  return 0;
}
const east = new Float64Array(length + 1);
const north = new Float64Array(length + 1);
const angle = new Float64Array(length + 1);
const speed = new Float64Array(length);
for (let i = 0; i < length; i++) {
  const change = curvature(i + 0.5);
  angle[i + 1] = angle[i] + change;
  if (i % 3000 === 2999) angle[i + 1] = Math.PI * ((i + 1) / 3000);
  east[i + 1] = east[i] + Math.sin((angle[i] + angle[i + 1]) / 2);
  north[i + 1] = north[i] + Math.cos((angle[i] + angle[i + 1]) / 2);
  // Estimate comfortable lateral acceleration at 2.4 m/s².
  speed[i] = Math.min(
    Math.sqrt(2.4 / change),
    i < 2000
      ? 35
      : i >= 3900 && i < 3950
        ? 6
        : i >= village[0] && i < village[1]
          ? Math.abs(i - hump) < 6
            ? 4
            : 8
          : i >= gravel[0] && i < gravel[1]
            ? 4.25
            : 22,
  );
}
// Allow 2 m/s² braking and 1 m/s² acceleration, including across the seam.
for (let i = length * 2 - 1; i >= 0; i--)
  speed[i % length] = Math.min(speed[i % length], Math.sqrt(speed[(i + 1) % length] ** 2 + 4));
for (let i = 0; i < length * 2; i++)
  speed[(i + 1) % length] = Math.min(speed[(i + 1) % length], Math.sqrt(speed[i % length] ** 2 + 2));

export const places = [
  { id: 'ruta', name: 'Open road', at: 20 },
  { id: 'mill', name: 'Windmill', at: 605 },
  { id: 'hills', name: 'The climb', at: 1980 },
  { id: 'crest', name: 'Rock cutting', at: 2380 },
  { id: 'bridge', name: 'Stream', at: 3520 },
  { id: 'rail', name: 'Railway crossing', at: 3890 },
  { id: 'village', name: 'Village', at: 4020 },
  { id: 'gravel', name: 'Gravel road', at: 4440 },
];
export const bridge = [3550, 3600];
export const rails = [3924, 3925.676];
// Station, left offset and relief in metres, estimated.
export const repairs = [
  [250, -2, 0.006],
  [805, -1.5, 0.008],
  [1830, -2, 0.006],
  [3870, -2, 0.01],
];
export const holes = [
  [377, -2.91, -0.04],
  [1220, -0.72, -0.035],
  [3903, -2.85, -0.049],
];
function wrap(distance: number) {
  const local = distance - length * Math.floor(distance / length);
  return local === length ? 0 : local;
}
function ease(value: number) {
  return value <= 0 ? 0 : value >= 1 ? 1 : value * value * (3 - 2 * value);
}
function windowAt(distance: number, begin: number, end: number, fade: number) {
  return ease(Math.min(distance - begin, end - distance) / fade);
}
// A cosine vertical curve peaks at 7.3% grade. The bridge spans a shallow channel.
export function profile(distance: number, left: number) {
  const side = Math.abs(left);
  const hill = distance > 1900 && distance < 3100 ? 14 * (1 - Math.cos(((distance - 1900) * Math.PI) / 600)) : 0;
  const street = windowAt(distance, 3990, 4310, 10);
  const stream = windowAt(distance, bridge[0] - 6, bridge[1] + 6, 7) * ease((side - 5) / 3);
  return (
    hill -
    2.9 * stream -
    0.035 * ease(side / 3.65) -
    (1 - street) * (0.11 * ease((side - 3.65) / 2) + (1 - stream) * 0.83 * windowAt(side, 5.5, 11, 2.7)) +
    0.14 * street * ease((side - 4) / 0.15)
  );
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
export function relief(distance: number, left: number) {
  const side = Math.abs(left);
  if (side >= 32) return -0.15;
  let height = profile(distance, left);
  if (distance >= 3549 && distance <= 3601) {
    for (let i = 0; i < bridge.length; i++) height -= 0.011 * ease(1 - Math.abs(distance - bridge[i]) / 0.095);
  }
  if (distance > 3923 && distance < 3927) {
    for (let i = 0; i < rails.length; i++) height += 0.014 * ease(1 - Math.abs(distance - rails[i]) / 0.115);
  }
  if (distance > village[0] && distance < village[1]) {
    height += 0.005 * Math.cos((distance * Math.PI) / 0.085) * windowAt(distance, village[0], village[1], 0.25);
    if (Math.abs(distance - hump) < 1.75) height += 0.04 * (1 + Math.cos(((distance - hump) * Math.PI) / 1.75));
  }
  if (distance > gravel[0] && distance < gravel[1])
    height += 0.012 * Math.sin((distance * Math.PI) / 0.35 + left * 0.4) * windowAt(distance, gravel[0], gravel[1], 3);
  for (let i = 0; i < holes.length; i++) {
    const hole = holes[i];
    if (Math.abs(distance - hole[0]) < 0.4)
      height += hole[2] * ease(1 - ((distance - hole[0]) / 0.38) ** 2 - ((left - hole[1]) / 0.26) ** 2);
  }
  for (let i = 0; i < repairs.length; i++) {
    const patch = repairs[i];
    if (Math.abs(distance - patch[0]) < 2)
      height +=
        patch[2] * ease((1.7 - Math.abs(distance - patch[0])) * 10) * ease((1 - Math.abs(left - patch[1])) * 10);
  }
  // Fade onto a common plain before the inside offsets of the tightest turn converge.
  const plain = ease((side - 18) / 14);
  return (
    -0.15 * plain +
    (1 - plain) *
      (height +
        rough(wrap(distance + 0.16 * Math.sin(left)) * 20) *
          (1 + ease((side - 3.65) / 1.5) + windowAt(distance, 3880, 3940, 15)))
  );
}

export function position(metres: number, left = 0) {
  const distance = wrap(metres);
  const i = Math.floor(distance);
  const fraction = distance - i;
  const heading = angle[i] + fraction * (angle[i + 1] - angle[i]);
  const correction = left - 0.5 * fraction * (1 - fraction) * (angle[i + 1] - angle[i]);
  return {
    x: east[i] + fraction * (east[i + 1] - east[i]) + correction * Math.cos(heading),
    z: north[i] + fraction * (north[i + 1] - north[i]) - correction * Math.sin(heading),
    heading,
    metres: distance,
  };
}
export function at(metres: number, left = 0) {
  const point = position(metres, left);
  return {
    ...point,
    y: relief(point.metres, left),
    curvature: curvature(point.metres),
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

// Seed the closest-point iteration from a sparse grid. Outside it search every eighth metre.
const grid = new Map<number, number>();
const key = (x: number, z: number) => Math.floor(x / 12) * 65536 + Math.floor(z / 12);
for (let i = 0; i < length; i += 4) {
  for (let x = -2; x <= 2; x++)
    for (let z = -2; z <= 2; z++) {
      const centreX = 12 * (Math.floor(east[i] / 12) + x + 0.5);
      const centreZ = 12 * (Math.floor(north[i] / 12) + z + 0.5);
      const cell = key(centreX, centreZ);
      const old = grid.get(cell);
      if (
        old === undefined ||
        (east[i] - centreX) ** 2 + (north[i] - centreZ) ** 2 < (east[old] - centreX) ** 2 + (north[old] - centreZ) ** 2
      )
        grid.set(cell, i);
    }
}
export function nearest(x: number, z: number) {
  let index = grid.get(key(x, z));
  if (index === undefined) {
    let best = Infinity;
    index = 0;
    for (let i = 0; i < length; i += 8) {
      const square = (east[i] - x) ** 2 + (north[i] - z) ** 2;
      if (square < best) {
        best = square;
        index = i;
      }
    }
  }
  let distance = index;
  for (let i = 0; i < 4; i++) {
    const dx = x - east[index],
      dz = z - north[index];
    const sin = Math.sin(angle[index]),
      cos = Math.cos(angle[index]);
    const step = (dx * sin + dz * cos) / Math.max(0.35, 1 - (dx * cos - dz * sin) * (angle[index + 1] - angle[index]));
    distance = wrap(index + step);
    if (Math.abs(step) < 0.51) break;
    index = Math.round(distance) % length;
  }
  return distance;
}
function offset(x: number, z: number, distance: number) {
  const i = Math.round(distance) % length;
  const delta = distance - Math.round(distance);
  return (
    (x - east[i]) * Math.cos(angle[i]) -
    (z - north[i]) * Math.sin(angle[i]) -
    0.5 * delta * delta * (angle[i + 1] - angle[i])
  );
}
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
  out.surface =
    Math.abs(left) > 3.65 || (distance >= gravel[0] && distance < gravel[1])
      ? 'gravel'
      : distance >= village[0] && distance < village[1]
        ? 'cobbles'
        : distance >= bridge[0] && distance <= bridge[1]
          ? 'concrete'
          : 'asphalt';
};
