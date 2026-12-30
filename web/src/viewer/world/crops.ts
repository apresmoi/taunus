// What grows in the fields beyond the fence. Farther off, every four metres are one group of cards. Around the eye pieces of
// the rows take their place, so that one can leave the road and drive into a crop.
import { BufferGeometry, Float32BufferAttribute, Group, InstancedMesh, Matrix4, Vector3, type ShaderMaterial } from 'three';
import { landAt, type Cover } from '../../sim/land';
import { wrap } from '../../sim/land/alignment';
import { approach } from '../../sim/land/streets';
import { length, position, profile } from '../../sim/road';
import { randomSource } from './light';
import { Surface } from './surfaces';

interface Crop {
  /** The strip of the grass picture that it is drawn from (tools/world/pack_meadow.py), and how many metres that is high. */
  strip: number;
  height: number;
  /** Metres from one row to the next, and how far a piece may be out of line. */
  rows: number;
  turn: number;
  /** How many pieces stand on a square metre. */
  pieces: number;
}

// The heights and distances between rows are estimates.
const CROPS: { [cover in Cover]?: Crop } = {
  maize: { strip: 14, height: 2.3, rows: 0.7, turn: 0.22, pieces: 4 },
  soy: { strip: 16, height: 0.64, rows: 0.42, turn: 0.2, pieces: 4 },
  wheat: { strip: 15, height: 0.92, rows: 0.1, turn: 1.57, pieces: 6 },
  stubble: { strip: 13, height: 0.28, rows: 0.35, turn: 0.1, pieces: 4 },
  tall: { strip: 12, height: 0.88, rows: 0.1, turn: 1.57, pieces: 5 },
  grazed: { strip: 12, height: 0.42, rows: 0.1, turn: 1.57, pieces: 5 },
};

const PIECE = 1.15; // metres
const PATCH = 4;
/** So many metres around the eye single pieces stand. */
const REACH = 18;
const PIECES = 6;
/** What the shader takes for a pair of plants, plus the square of the first in the grass picture. A piece of a row comes after those. */
const SINGLE = 20;

/** Cards on their feet, one metre high. Each is so long, turned so far, and has its middle there. */
function stand(cards: [wide: number, turn: number, x: number, z: number, from: number][]) {
  const [positions, coordinates, details, tints, indices]: number[][] = [[], [], [], [], []];
  for (const [wide, turn, x, z, from] of cards) {
    const base = positions.length / 3;
    for (const [end, high] of [[-0.5, 0], [0.5, 0], [0.5, 1], [-0.5, 1]]) {
      positions.push(x + Math.sin(turn) * end * wide, high, z + Math.cos(turn) * end * wide);
      coordinates.push(from + (end + 0.5) * wide, 0.25 * (1 - high));
      // The shader thins a card out towards both ends, so that none of them shows a straight cut.
      details.push(2 * end, 0, Surface.TUFT);
      tints.push(1, 1, 1);
    }
    indices.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }
  const geometry = new BufferGeometry();
  for (const [name, values, size] of [['position', positions, 3], ['uv', coordinates, 2], ['detail', details, 3], ['tint', tints, 3]] as const)
    geometry.setAttribute(name, new Float32BufferAttribute(values, size));
  geometry.setIndex(indices);
  return geometry;
}

/** The crop that stands there, unless a track goes through it. */
function growing(station: number, left: number): Crop | undefined {
  const land = landAt(station);
  const { field, fence } = left > 0 ? land.left : land.right;
  if (!fence || Math.abs(left) < fence + 0.35) return undefined;
  const track = approach(station, left);
  if (track?.field && Math.abs(station - track.centre) < 2.1) return undefined;
  return CROPS[field];
}

export function crops(phone: boolean, material: ShaderMaterial) {
  const random = randomSource(9173);
  // Half of a patch follows the rows and the rest stands across them, so that from no side it is all edges.
  const patch = stand([
    ...Array.from({ length: phone ? 2 : 4 }, (_, i): [number, number, number, number, number] =>
      [PATCH, 0.16 * (random() - 0.5), (phone ? 2 : 1) * (i - (phone ? 0.5 : 1.5)) + 0.5 * (random() - 0.5), 0, 9 * random()]),
    ...Array.from({ length: phone ? 3 : 11 }, (_, i): [number, number, number, number, number] =>
      [1.9, 0.6 + 1.9 * random(), 3.2 * (random() - 0.5), PATCH * ((i + random()) / (phone ? 3 : 11) - 0.5), 9 * random()]),
  ]);
  const [along, across] = phone ? [30, 6] : [80, 20];
  const far = new InstancedMesh(patch, material, along * 2 * across);
  const near = new InstancedMesh(stand([[PIECE, 0, 0, 0, 0]]), material, (2 * REACH) ** 2 * PIECES);
  const group = new Group();
  for (const pool of [far, near]) {
    pool.frustumCulled = false;
    pool.instanceMatrix.array.fill(0);
    group.add(pool);
  }

  const matrix = new Matrix4();
  const scale = new Vector3();
  function write(pool: InstancedMesh, start: number, end: number, size: number) {
    pool.instanceMatrix.array.fill(0, end * 16, (start + size) * 16);
    pool.instanceMatrix.addUpdateRange(start * 16, size * 16);
    pool.instanceMatrix.needsUpdate = true;
  }

  /** Four metres of both fields. */
  function grow(slot: number, station: number) {
    const start = slot * 2 * across;
    let count = start;
    const scatter = randomSource(station * 273 + 73);
    for (const side of [-1, 1]) {
      const land = landAt(station);
      const { fence } = side > 0 ? land.left : land.right;
      for (let row = 0; row < across; row++) {
        const left = side * (fence + PATCH / 2 + 0.4 + PATCH * row);
        const crop = growing(station, left);
        const shift = [scatter() - 0.5, scatter() - 0.5, scatter()];
        if (!crop) continue;
        const point = position(station + shift[0], left + shift[1]);
        const base = profile(station, left);
        const turn = scatter() < 0.5 ? -1 : 1;
        matrix.makeRotationY(point.heading + (turn < 0 ? Math.PI : 0))
          .scale(scale.set(1, crop.height * (0.93 + 0.14 * shift[2]), 1))
          .setPosition(point.x, base - 0.05, point.z);
        // The feet follow the slope of the ground.
        matrix.elements[1] = turn * (profile(station, left + 2) - profile(station, left - 2)) / 4;
        matrix.elements[9] = turn * (profile(station + 2, left) - profile(station - 2, left)) / 4;
        matrix.elements[7] = crop.strip;
        far.setMatrixAt(count++, matrix);
      }
    }
    write(far, start, count, 2 * across);
  }

  /** One square metre near the eye. */
  function plant(slot: number, station: number, metre: number) {
    const start = slot * PIECES;
    let count = start;
    const local = wrap(station + 0.5);
    const crop = growing(local, metre + 0.5);
    if (crop) {
      const scatter = randomSource(Math.imul(Math.floor(local) * 4099 + metre, 40503));
      const single = crop.strip === 12;
      const first = Math.ceil(metre / crop.rows);
      const rows = Math.floor((metre + 1) / crop.rows) - first + 1;
      for (let i = 0; i < crop.pieces; i++) {
        // One piece closes each row over this metre. What is left over stands across the rows, as their leaves do.
        const crossing = i >= rows;
        const at = local + (crossing || rows > crop.pieces ? scatter() - 0.5 : 0.1 * (scatter() - 0.5));
        const left = rows > crop.pieces ? metre + (i + scatter()) / crop.pieces : crossing ? metre + scatter() : crop.rows * (first + i) + 0.04 * (scatter() - 0.5);
        const point = position(at, left);
        // Cattle leave the odd tussock standing in the short grass.
        const height = crop.height * (single ? 0.3 + 0.95 * scatter() ** 2.2 : 0.9 + 0.2 * scatter());
        matrix.makeRotationY(point.heading + (crossing ? 0.7 + 1.7 * scatter() : 2 * crop.turn * (scatter() - 0.5)))
          .scale(scale.set(1, height, single ? 0.3 + 1.2 * height : 1))
          .setPosition(point.x, profile(at, left) - 0.04, point.z);
        matrix.elements[7] = SINGLE + (single ? (scatter() < 0.12 ? 10 : 2 * Math.floor(scatter() * 4)) : crop.strip);
        near.setMatrixAt(count++, matrix);
      }
    }
    write(near, start, count, PIECES);
  }

  const ring = (n: number, size: number) => ((n % size) + size) % size;
  let previous = Infinity;
  let [station, metre] = [Infinity, 0];
  function update(at: number, left: number) {
    // The road closes on itself. Go on counting past its start.
    const turns = Number.isFinite(station) ? length * Math.round((station - at) / length) : 0;
    const middle = Math.floor((at + turns) / PATCH);
    if (middle !== previous) {
      for (let i = middle - along / 2; i < middle + along / 2; i++) {
        if (i >= previous - along / 2 && i < previous + along / 2) continue;
        grow(ring(i, along), wrap(i * PATCH + PATCH / 2));
      }
      previous = middle;
    }
    const [here, aside] = [Math.floor(at + turns), Math.floor(left)];
    if (here === station && aside === metre) return;
    for (let i = here - REACH; i < here + REACH; i++) {
      const known = i >= station - REACH && i < station + REACH;
      for (let j = aside - REACH; j < aside + REACH; j++) {
        if (known && j >= metre - REACH && j < metre + REACH) continue;
        plant(ring(i, 2 * REACH) * 2 * REACH + ring(j, 2 * REACH), i, j);
      }
    }
    [station, metre] = [here, aside];
  }
  return {
    group,
    update,
    dispose() {
      for (const pool of [far, near]) {
        pool.geometry.dispose();
        pool.dispose();
      }
    },
  };
}
