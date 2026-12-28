// The shapes of all parts, as web/pack.mjs has packed them: at three levels of detail, each in a file of its own.

import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { loadJson } from '../../data/json';
import { download } from '../camera/download';

type Triple = [number, number, number];

/** Where something is in a list: its first entry, and how many there are. */
type Stretch = [first: number, count: number];

export interface NodeEntry {
  name: string;
  group: string;
  /** The number of the node that it hangs on. */
  parent?: number;
  at?: Triple;
  turn?: [number, number, number, number];
  size?: Triple;
  /** Something that opens. `open` is in degrees. */
  hinge?: { point: Triple; axis: Triple; open: number };
  /** What it opens together with, although it has a hinge of its own. */
  with?: string;
}

export interface MaterialEntry {
  name: string;
  color: Triple;
  opacity: number;
}

export interface Shape {
  /** Of the box around it, in metres in its part. */
  middle: Triple;
  half: Triple;
  /** Metres for one step of the places in the files, which are counted from the middle. */
  step: number;
  /** At each level its places, and the corners of its triangles. */
  levels: [firstPlace: number, places: number, firstCorner: number, corners: number][];
  /** Where the corners of what throws shadows are, and the ends of its edges. */
  shade: Stretch;
  edges: Stretch;
}

/** What web/pack.mjs writes about one folder. */
interface Shapes {
  /** Whether each place has a spot in the pictures that the owner's photos make. */
  painted: boolean;
  /** The coarsest first. `error` is how far it is from the real shape at most, in metres. */
  levels: { file: string; error: number; vertices: number; corners: number; bytes: number[] }[];
  shade: { error: number; corners: number };
  edges: { file: string; ends: number; bytes: number };
  materials: MaterialEntry[];
  nodes: NodeEntry[];
  shapes: Shape[];
  /** What is of one part and one material. Equal parts share a shape. */
  pieces: [node: number, shape: number, material: number][];
}

export interface PieceEntry {
  node: number;
  shape: Shape;
  material: MaterialEntry;
  /** The number of the folder that its shape is in. */
  source: number;
}

export interface Source {
  /** Has shapes.json and the files that it names. */
  folder: string;
  /** Which nodes to take. All of them, if it isn't said. */
  keep?: (node: NodeEntry) => boolean;
}

/** The triangles of all pieces at one level, each piece with places of its own. */
export interface Triangles {
  error: number;
  /** For each place `width` whole numbers: where it is in steps, its piece, which way it faces, and its spot in the photos. */
  values: Int16Array<ArrayBuffer>;
  width: number;
  corners: Uint32Array<ArrayBuffer>;
  /** For each piece the first of its places and of its corners. One more tells where the last ends. */
  firstPlace: Int32Array;
  firstCorner: Int32Array;
}

/** Corners of the triangles of all pieces, or ends of their edges, and where those of each piece begin. */
export interface Corners {
  corners: Uint32Array<ArrayBuffer>;
  first: Int32Array;
}

export const FAR = 0;
export const MID = 1;

/** The number of a place that goes to a piece, seen from where it is in the file. */
const PIECE = 3;

export class Pack {
  private constructor(
    private readonly sources: { folder: string; about: Shapes }[],
    readonly nodes: NodeEntry[],
    readonly pieces: PieceEntry[],
  ) {}

  /** Puts together what several folders have, such as the body of one car and the engine of another. */
  static async open(sources: Source[]): Promise<Pack> {
    const all = await Promise.all(sources.map(async ({ folder, keep = () => true }) => ({ folder, keep, about: await loadJson<Shapes>(`${folder}shapes.json`) })));
    const nodes: NodeEntry[] = [];
    const pieces: PieceEntry[] = [];
    all.forEach(({ about, keep }, source) => {
      const first = nodes.length;
      nodes.push(...about.nodes.map((node) => ({ ...node, ...(node.parent !== undefined && { parent: node.parent + first }) })));
      for (const [node, shape, material] of about.pieces) {
        if (keep(about.nodes[node])) pieces.push({ node: first + node, shape: about.shapes[shape], material: about.materials[material], source });
      }
    });
    return new Pack(all, nodes, pieces);
  }

  get painted(): boolean {
    return this.sources.some(({ about }) => about.painted);
  }

  /** How far each level, and what throws shadows, may be from the real shapes, in metres. */
  get errors(): number[] {
    return this.sources[0].about.levels.map(({ error }) => error);
  }

  get shadeError(): number {
    return this.sources[0].about.shade.error;
  }

  /** How many bytes a level has. */
  sizeOf(level: number): number {
    return this.sources.reduce((sum, { about }) => sum + about.levels[level].bytes.reduce((a, b) => a + b, 0), 0);
  }

  /** What throws shadows comes with the coarsest level, as corners of that. */
  async load(level: number, signal: AbortSignal, onProgress: (loaded: number) => void = () => {}): Promise<{ triangles: Triangles; shade: Corners }> {
    const loaded = this.sources.map(() => 0);
    const files = await Promise.all(this.sources.map(async ({ folder, about }, i) => {
      const packed = await download(folder + about.levels[level].file, signal, (bytes) => {
        loaded[i] = bytes;
        onProgress(loaded.reduce((a, b) => a + b, 0));
      });
      return { about, packed };
    }));
    await MeshoptDecoder.ready;
    signal.throwIfAborted();
    const width = this.painted ? 8 : 6;
    const lists = files.map(({ about, packed }) => {
      const { vertices, corners, bytes } = about.levels[level];
      const own = about.painted ? 8 : 6;
      const values = new Int16Array(vertices * own);
      const [list, casting] = [new Uint32Array(corners), new Uint32Array(level === FAR ? about.shade.corners : 0)];
      let from = 0;
      const next = (size: number) => new Uint8Array(packed, (from += size) - size, size);
      MeshoptDecoder.decodeVertexBuffer(bytesOf(values), vertices, own * 2, next(bytes[0]));
      MeshoptDecoder.decodeIndexBuffer(bytesOf(list), corners, 4, next(bytes[1]));
      if (casting.length) MeshoptDecoder.decodeIndexBuffer(bytesOf(casting), casting.length, 4, next(bytes[2]));
      return { values, own, list, casting };
    });

    const firstPlace = this.firsts(({ levels }) => levels[level][1]);
    const placed = new Int16Array(firstPlace.at(-1)! * width);
    this.pieces.forEach(({ shape, source }, piece) => {
      const [first, count] = shape.levels[level];
      const { values, own } = lists[source];
      const start = firstPlace[piece] * width;
      if (own === width) placed.set(values.subarray(first * own, (first + count) * own), start);
      else for (let i = 0; i < count; i++) placed.set(values.subarray((first + i) * own, (first + i) * own + own), start + i * width);
      for (let i = start + PIECE; i < start + count * width; i += width) placed[i] = piece;
    });
    const all = this.unfold(lists.map(({ list }) => list), level, firstPlace, ({ levels }) => [levels[level][2], levels[level][3]]);
    const shade = this.unfold(lists.map(({ casting }) => casting), level, firstPlace, ({ shade: stretch }) => (level === FAR ? stretch : [0, 0]));
    return { triangles: { error: this.errors[level], values: placed, width, corners: all.corners, firstPlace, firstCorner: all.first }, shade };
  }

  /** The ends of all edges, as corners of the middle level. */
  async loadEdges(signal: AbortSignal, firstPlace: Int32Array): Promise<Corners> {
    const lists = await Promise.all(this.sources.map(async ({ folder, about: { edges: { file, ends } } }) => {
      const [packed] = await Promise.all([download(folder + file, signal, () => {}), MeshoptDecoder.ready]);
      const list = new Uint32Array(ends);
      MeshoptDecoder.decodeIndexSequence(bytesOf(list), ends, 4, new Uint8Array(packed));
      return list;
    }));
    return this.unfold(lists, MID, firstPlace, ({ edges }) => edges);
  }

  /** The corners of every piece one after the other, where its places are now. There is a list for each folder. */
  private unfold(lists: Uint32Array[], level: number, firstPlace: Int32Array, stretchOf: (shape: Shape) => Stretch): Corners {
    const first = this.firsts((shape) => stretchOf(shape)[1]);
    const corners = new Uint32Array(first.at(-1)!);
    this.pieces.forEach(({ shape, source }, piece) => {
      const [from, count] = stretchOf(shape);
      const list = lists[source];
      const shift = firstPlace[piece] - shape.levels[level][0];
      for (let i = 0, to = first[piece]; i < count; i++) corners[to + i] = list[from + i] + shift;
    });
    return { corners, first };
  }

  private firsts(countOf: (shape: Shape) => number): Int32Array {
    const first = new Int32Array(this.pieces.length + 1);
    this.pieces.forEach(({ shape }, piece) => (first[piece + 1] = first[piece] + countOf(shape)));
    return first;
  }
}

function bytesOf({ buffer, byteOffset, byteLength }: ArrayBufferView): Uint8Array {
  return new Uint8Array(buffer, byteOffset, byteLength);
}
