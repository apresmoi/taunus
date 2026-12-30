// The survey in tools/land has X west and Z north in metres. Heights are relative to 250 m.
import survey from './survey.json' with { type: 'json' };
import terrain from './heights.json' with { type: 'json' };

export const { length, bridge, ford, village, gravel, crossings, corners, streets } = survey;
export const hump = 6302;
export const rails = crossings.flatMap((centre) => [centre - 0.838, centre + 0.838]);

export function wrap(distance: number) {
  const local = distance - length * Math.floor(distance / length);
  return local === length ? 0 : local;
}
export function ease(value: number) {
  return value <= 0 ? 0 : value >= 1 ? 1 : value * value * (3 - 2 * value);
}
export function windowAt(distance: number, begin: number, end: number, fade: number) {
  return ease(Math.min(distance - begin, end - distance) / fade);
}

export function unpack(encoded: string) {
  const bytes = atob(encoded);
  const data = new Uint8Array(bytes.length);
  for (let i = 0; i < bytes.length; i++) data[i] = bytes.charCodeAt(i);
  return data;
}
// Centimetres. Each number in the file is by how much a height differs from the slope of its neighbours, which makes it short.
const grid = new Int32Array(terrain.changes);
for (let i = 0; i < grid.length; i++) {
  const [west, south] = [i % 221 > 0, i >= 221];
  grid[i] += (west ? grid[i - 1] : 0) + (south ? grid[i - 221] : 0) - (west && south ? grid[i - 222] : 0);
}
export function elevation(x: number, z: number) {
  const across = Math.max(0, Math.min(219.9999, (x + 2600) / 20));
  const up = Math.max(0, Math.min(349.9999, (z + 3600) / 20));
  const i = Math.floor(across) + 221 * Math.floor(up);
  const a = across % 1, b = up % 1;
  return ((1 - b) * (grid[i] * (1 - a) + grid[i + 1] * a) + b * (grid[i + 221] * (1 - a) + grid[i + 222] * a)) * .01;
}

const west = new Float64Array(length + 1);
const north = new Float64Array(length + 1);
const sine = new Float64Array(length + 1);
const cosine = new Float64Array(length + 1);
export const angle = new Float64Array(length + 1);
const turns = new Int32Array(unpack(survey.turns).buffer);
[west[0], north[0], angle[0]] = survey.start;
for (let i = 0; i <= length; i++) {
  if (i) angle[i] = i === length ? angle[0] + 2 * Math.PI : angle[i - 1] + turns[i - 1] * 1e-6;
  sine[i] = Math.sin(angle[i]);
  cosine[i] = Math.cos(angle[i]);
  if (i) {
    const middle = (angle[i - 1] + angle[i]) / 2;
    west[i] = west[i - 1] + survey.step * Math.sin(middle);
    north[i] = north[i - 1] + survey.step * Math.cos(middle);
  }
}
// Spread the rounding error over the whole lap, so the last join is exact.
for (let i = 1; i <= length; i++) {
  west[i] -= (west[length] - west[0]) * i / length;
  north[i] -= (north[length] - north[0]) * i / length;
}
export function position(metres: number, left = 0) {
  const distance = wrap(metres);
  const i = Math.floor(distance);
  const fraction = distance - i;
  const bend = angle[i + 1] - angle[i];
  const heading = angle[i] + fraction * bend;
  const correction = left - .5 * fraction * (1 - fraction) * bend;
  return {
    x: west[i] + fraction * (west[i + 1] - west[i]) + correction * Math.cos(heading),
    z: north[i] + fraction * (north[i + 1] - north[i]) - correction * Math.sin(heading),
    heading,
    metres: distance,
  };
}

// Bound the search by the two diagonals from a cell's centre to its corners and back.
// Keep both roads at a hairpin, even when the nearer one changes inside a cell.
const cells = new Map<number, number[]>();
function candidates(column: number, row: number) {
  const x = (column + .5) * 16, z = (row + .5) * 16;
  let best = Infinity;
  for (let i = 0; i < length; i += 10) {
    const square = (x - west[i]) ** 2 + (z - north[i]) ** 2;
    if (square < best) best = square;
  }
  const limit = (Math.sqrt(best) + 28) ** 2;
  const list = [];
  for (let i = 0; i < length; i += 10)
    if ((x - west[i]) ** 2 + (z - north[i]) ** 2 <= limit) list.push(i);
  return list;
}
function project(x: number, z: number, index: number) {
  let distance = index;
  for (let i = 0; i < 5; i++) {
    const dx = x - west[index], dz = z - north[index];
    const forward = dx * sine[index] + dz * cosine[index];
    const segment = forward < 0 ? (index || length) - 1 : index;
    const bend = angle[segment + 1] - angle[segment];
    const step = forward /
      Math.max(.1, survey.step - (dx * cosine[index] - dz * sine[index]) * bend);
    distance = wrap(index + step);
    if (Math.abs(step) < .51) break;
    index = Math.round(distance) % length;
  }
  return distance;
}
export function nearest(x: number, z: number) {
  const column = Math.floor(x / 16), row = Math.floor(z / 16);
  const key = column * 65536 + row;
  let list = cells.get(key);
  if (!list) {
    if (cells.size >= 32768) cells.clear();
    cells.set(key, list = candidates(column, row));
  }
  let best = Infinity, index = 0;
  for (let j = 0; j < list.length; j++) {
    const i = list[j];
    const square = (x - west[i]) ** 2 + (z - north[i]) ** 2;
    if (square < best) {
      best = square;
      index = i;
    }
  }
  if (best < 100) return project(x, z, index);
  // Far from the pavement there may be several local minima. Bracket each before refining.
  let result = index;
  for (const i of list) {
    if ((x - west[i]) ** 2 + (z - north[i]) ** 2 > (Math.sqrt(best) + 5.1) ** 2) continue;
    for (let j = i - 5; j <= i + 5; j++) {
      const at = wrap(j);
      const square = (x - west[at]) ** 2 + (z - north[at]) ** 2;
      if (square > best + 5) continue;
      const normal = survey.step - ((x - west[at]) * cosine[at] - (z - north[at]) * sine[at]) * (angle[at + 1] - angle[at]);
      const along = (x - west[at]) * sine[at] + (z - north[at]) * cosine[at];
      if (Math.abs(along) > Math.max(1, normal)) continue;
      const distance = project(x, z, at);
      const point = position(distance);
      const error = (point.x - x) ** 2 + (point.z - z) ** 2;
      if (error <= best) {
        result = distance;
        best = error;
      }
    }
  }
  return result;
}
export function offset(x: number, z: number, distance: number) {
  const i = Math.round(distance) % length;
  const delta = distance - Math.round(distance);
  const segment = Math.floor(distance);
  return (x - west[i]) * cosine[i] - (z - north[i]) * sine[i] - .5 * delta * delta * (angle[segment + 1] - angle[segment]);
}
