// Unpacks a file of web/pack.mjs into what the graphics card reads. A worker does it, so that nothing on the page stands
// still meanwhile.

import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

/** Where the places or the corners of each piece are in a file, the first and how many, one piece after the other. */
export type Stretches = Int32Array<ArrayBuffer>;

/** What is in a file, and which pieces are made of it. Equal pieces share a stretch there, and get places of their own. */
export interface Plan {
  /** How many bytes each of its lists has. */
  bytes: number[];
  /** Whole numbers of two bytes for each place. */
  width: number;
  vertices: number;
  corners: number;
  places: Stretches;
  triangles: Stretches;
  /** The corners of what throws shadows, if the file has them. */
  shade?: { corners: number; stretches: Stretches };
}

/** The ends of edges, as places of another file. */
export interface EdgePlan {
  ends: number;
  stretches: Stretches;
  places: Stretches;
}

/** Corners of the triangles of all pieces, or ends of their edges, and where those of each piece begin. One more tells where the last ends. */
export interface Corners {
  corners: Uint32Array<ArrayBuffer>;
  first: Int32Array<ArrayBuffer>;
}

export interface Unpacked extends Corners {
  /** For each place where it is in steps, the number of its piece, which way it faces, and its spot in the photos. */
  values: Int16Array<ArrayBuffer>;
  firstPlace: Int32Array<ArrayBuffer>;
  shade: Corners | null;
}

/** The number of a place that goes to a piece. */
const PIECE = 3;

export async function unpack(packed: ArrayBuffer, plan: Plan): Promise<Unpacked> {
  const [lists] = await Promise.all([inflated(packed), MeshoptDecoder.ready]);
  let from = 0;
  const next = (size: number) => new Uint8Array(lists, (from += size) - size, size);
  const { bytes, width, vertices, corners, places, triangles, shade } = plan;
  const values = new Int16Array(vertices * width);
  MeshoptDecoder.decodeVertexBuffer(bytesOf(values), vertices, width * 2, next(bytes[0]));
  const list = indices(corners, next(bytes[1]));
  const casting = shade && indices(shade.corners, next(bytes[2]));
  const firstPlace = firsts(places);
  const own = new Int16Array(firstPlace.at(-1)! * width);
  for (let piece = 0; piece < places.length / 2; piece++) {
    const [first, count] = [places[piece * 2], places[piece * 2 + 1]];
    const start = firstPlace[piece] * width;
    own.set(values.subarray(first * width, (first + count) * width), start);
    for (let i = start + PIECE; i < start + count * width; i += width) own[i] = piece;
  }
  return { values: own, firstPlace, ...unfold(list, triangles, places, firstPlace), shade: casting ? unfold(casting, shade.stretches, places, firstPlace) : null };
}

export async function unpackEdges(packed: ArrayBuffer, { ends, stretches, places }: EdgePlan): Promise<Corners> {
  const [list] = await Promise.all([inflated(packed), MeshoptDecoder.ready]);
  const all = new Uint32Array(ends);
  MeshoptDecoder.decodeIndexSequence(bytesOf(all), ends, 4, new Uint8Array(list));
  return unfold(all, stretches, places, firsts(places));
}

/** The corners of every piece one after the other, where its places are now. */
function unfold(list: Uint32Array, stretches: Stretches, places: Stretches, firstPlace: Int32Array): Corners {
  const first = firsts(stretches);
  const corners = new Uint32Array(first.at(-1)!);
  for (let piece = 0; piece < stretches.length / 2; piece++) {
    const [from, count] = [stretches[piece * 2], stretches[piece * 2 + 1]];
    const shift = firstPlace[piece] - places[piece * 2];
    for (let i = 0, to = first[piece]; i < count; i++) corners[to + i] = list[from + i] + shift;
  }
  return { corners, first };
}

function firsts(stretches: Stretches): Int32Array<ArrayBuffer> {
  const first = new Int32Array(stretches.length / 2 + 1);
  for (let piece = 0; piece < stretches.length / 2; piece++) first[piece + 1] = first[piece] + stretches[piece * 2 + 1];
  return first;
}

function indices(count: number, packed: Uint8Array): Uint32Array {
  const list = new Uint32Array(count);
  if (count) MeshoptDecoder.decodeIndexBuffer(bytesOf(list), count, 4, packed);
  return list;
}

function inflated(packed: ArrayBuffer): Promise<ArrayBuffer> {
  return new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
}

function bytesOf({ buffer, byteOffset, byteLength }: ArrayBufferView): Uint8Array {
  return new Uint8Array(buffer, byteOffset, byteLength);
}
