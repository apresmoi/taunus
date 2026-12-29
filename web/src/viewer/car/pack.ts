// The shapes of all parts, as web/pack.mjs has packed them: at three levels of detail, and for each what one sees at once
// apart from what can come later. A car has them from several folders, such as the body of one and the engine of another.

import { BufferAttribute, InterleavedBuffer, InterleavedBufferAttribute } from 'three';
import { fetchLater } from '../../data/files';
import { loadJson } from '../../data/json';
import { download } from '../camera/download';
import type { Corners, EdgePlan, Plan, Stretches, Unpacked } from './unpack';
import type { Done, Job } from './unpack.worker';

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

/** What one sees at once, or what can come later. */
export type Share = 0 | 1;
export const [FIRST, LATER]: Share[] = [0, 1];

export interface Shape {
  /** Of the box around it, in metres in its part. */
  middle: Triple;
  half: Triple;
  /** Metres for one step of the places in the files, which are counted from the middle. */
  step: number;
  /** Which of the two files of each level it is in. */
  share: Share;
  /** At each level its places, and the corners of its triangles. */
  levels: [firstPlace: number, places: number, firstCorner: number, corners: number][];
  /** Where the corners of what throws shadows are, and the ends of its edges. */
  shade: Stretch;
  edges: Stretch;
}

interface PackedFile {
  file: string;
  /** Bytes as it is loaded, and those of its lists once that is unpacked. */
  size: number;
  bytes: number[];
}

/** What web/pack.mjs writes about one folder. */
export interface Shapes {
  /** Whether each place has a spot in the pictures that the owner's photos make. */
  painted: boolean;
  /** The coarsest first. `error` is how far it is from the real shape at most, in metres. */
  levels: { error: number; files: (PackedFile & { vertices: number; corners: number })[] }[];
  shade: { error: number; corners: number[] };
  edges: (PackedFile & { ends: number })[];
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
  /** Whether this car has it. */
  kept: boolean;
}

export interface Source {
  /** Has shapes.json and the files that it names. */
  folder: string;
  /** Which nodes to take. All of them, if it isn't said. */
  keep?: (node: NodeEntry) => boolean;
}

/** The triangles of some pieces of a folder at one level, as they are on the graphics card. All cars that have them share these. */
export class Batch {
  readonly width: number;
  /** Where each place is, its piece, which way it faces, and its spot in the photos. */
  readonly attributes: Record<string, InterleavedBufferAttribute>;
  readonly index: BufferAttribute;
  /** The corners of what throws shadows. */
  readonly shade: { index: BufferAttribute; first: Int32Array } | null;
  /** The places of pieces that have been bent, as they were before that. */
  readonly unbent = new Map<number, Int16Array>();
  readonly data: InterleavedBuffer;

  constructor(readonly level: number, readonly share: Share, readonly painted: boolean, readonly triangles: Unpacked) {
    this.width = widthOf(painted);
    this.data = new InterleavedBuffer(triangles.values, this.width);
    const attribute = (size: number, offset: number, normalized = false) => new InterleavedBufferAttribute(this.data, size, offset, normalized);
    this.attributes = { position: attribute(3, 0), piece: attribute(1, 3), way: attribute(2, 4, true), ...(painted && { spot: attribute(2, 6, true) }) };
    this.index = new BufferAttribute(triangles.corners, 1);
    this.shade = triangles.shade && { index: new BufferAttribute(triangles.shade.corners, 1), first: triangles.shade.first };
  }

  has(piece: number): boolean {
    return this.triangles.firstPlace[piece + 1] > this.triangles.firstPlace[piece];
  }

  get size(): number {
    const { values, corners } = this.triangles;
    return values.byteLength + corners.byteLength;
  }
}

const widthOf = (painted: boolean) => (painted ? 8 : 6);

export const FAR = 0;
export const MID = 1;

/** One of the folders that a car has its shapes from. Its pieces are numbered from `start` on in that car. */
export interface Shelf {
  folder: string;
  about: Shapes;
  start: number;
}

export class Pack {
  private constructor(
    readonly shelves: Shelf[],
    readonly nodes: NodeEntry[],
    readonly pieces: PieceEntry[],
  ) {}

  /** Puts together what several folders have. */
  static async open(sources: Source[]): Promise<Pack> {
    const all = await Promise.all(sources.map(async ({ folder, keep = () => true }) => ({ folder, keep, about: await shapesIn(folder) })));
    const nodes: NodeEntry[] = [];
    const pieces: PieceEntry[] = [];
    const shelves = all.map(({ folder, about, keep }) => {
      const [first, start] = [nodes.length, pieces.length];
      nodes.push(...about.nodes.map((node) => ({ ...node, ...(node.parent !== undefined && { parent: node.parent + first }) })));
      for (const [node, shape, material] of about.pieces) pieces.push({ node: first + node, shape: about.shapes[shape], material: about.materials[material], kept: keep(about.nodes[node]) });
      return { folder, about, start };
    });
    return new Pack(shelves, nodes, pieces);
  }

  /** How far each level, and what throws shadows, may be from the real shapes, in metres. */
  get errors(): number[] {
    return this.shelves[0].about.levels.map(({ error }) => error);
  }

  get shadeError(): number {
    return this.shelves[0].about.shade.error;
  }
}

const lists = new Map<string, Promise<Shapes>>();

/** What a folder has. That is only read once. */
export function shapesIn(folder: string): Promise<Shapes> {
  let list = lists.get(folder);
  if (!list) {
    list = loadJson<Shapes>(`${folder}shapes.json`);
    list.catch(() => lists.delete(folder));
    lists.set(folder, list);
  }
  return list;
}

/** Has the browser fetch what one sees first of a folder, for whoever may want to see that car next. */
export async function fetchEarly(folder: string) {
  const { levels } = await shapesIn(folder);
  fetchLater([`${folder}${levels[FAR].files[FIRST].file}`]);
}

const KEPT = { wide: 160e6, narrow: 40e6 }; // bytes of batches that no car on the page needs now
const PHONE = window.matchMedia('(pointer: coarse)').matches;

interface Stored {
  batch: Promise<Batch>;
  /** How many cars have it, and when the last one gave it back. */
  users: number;
  left: number;
  size: number;
}

/** Loads batches, once for all cars on the page, and keeps them for a while when nobody needs them: the next car may. */
export class Store {
  private readonly batches = new Map<string, Stored>();
  private readonly edges = new Map<string, Promise<Corners>>();
  private readonly worker = new Worker(new URL('./unpack.worker.ts', import.meta.url), { type: 'module' });
  private readonly waiting = new Map<number, { resolve: (result: never) => void; reject: (error: Error) => void }>();
  private jobs = 0;

  constructor(private readonly forget: (batch: Batch) => void) {
    this.worker.onmessage = ({ data }: MessageEvent<Done>) => {
      const waiting = this.waiting.get(data.number)!;
      this.waiting.delete(data.number);
      if ('failure' in data) waiting.reject(new Error(data.failure));
      else waiting.resolve(data.result as never);
    };
  }

  /** Fetches one more file. What is loaded is of use for other cars, too, so nothing stops it on the way. */
  take({ folder, about }: Shelf, level: number, share: Share, onProgress: (loaded: number) => void = () => {}): Promise<Batch> {
    const key = `${folder} ${level} ${share}`;
    let stored = this.batches.get(key);
    if (!stored) {
      const batch = this.load(folder, about, level, share, onProgress);
      stored = { batch, users: 0, left: 0, size: 0 };
      this.batches.set(key, stored);
      const made = stored;
      batch.then(({ size }) => (made.size = size), () => this.batches.delete(key));
    }
    stored.users++;
    return stored.batch;
  }

  /** A car needs these no more. */
  giveBack({ folder }: Shelf, level: number, share: Share) {
    const stored = this.batches.get(`${folder} ${level} ${share}`);
    if (!stored) return;
    stored.users--;
    stored.left = performance.now();
    this.clearOut();
  }

  private clearOut() {
    const idle = [...this.batches].filter(([, { users, size }]) => !users && size).sort(([, one], [, other]) => other.left - one.left);
    let room = PHONE ? KEPT.narrow : KEPT.wide;
    for (const [key, { batch, size }] of idle) {
      room -= size;
      if (room >= 0) continue;
      this.batches.delete(key);
      batch.then(this.forget);
    }
  }

  private async load(folder: string, about: Shapes, level: number, share: Share, onProgress: (loaded: number) => void): Promise<Batch> {
    const { file, bytes, vertices, corners } = about.levels[level].files[share];
    const packed = await download(folder + file, new AbortController().signal, onProgress);
    const plan: Plan = {
      bytes,
      width: widthOf(about.painted),
      vertices,
      corners,
      places: stretchesOf(about, share, ({ levels }) => [levels[level][0], levels[level][1]]),
      triangles: stretchesOf(about, share, ({ levels }) => [levels[level][2], levels[level][3]]),
      ...(level === FAR && { shade: { corners: about.shade.corners[share], stretches: stretchesOf(about, share, ({ shade }) => shade) } }),
    };
    return new Batch(level, share, about.painted, await this.ask<Unpacked>({ packed, plan }));
  }

  /** The ends of all edges, as corners of the middle level. */
  takeEdges({ folder, about }: Shelf, share: Share): Promise<Corners> {
    const { file, ends } = about.edges[share];
    let edges = this.edges.get(folder + file);
    if (!edges) {
      const plan: EdgePlan = { ends, stretches: stretchesOf(about, share, (shape) => shape.edges), places: stretchesOf(about, share, ({ levels }) => [levels[MID][0], levels[MID][1]]) };
      edges = download(folder + file, new AbortController().signal, () => {}).then((packed) => this.ask<Corners>({ packed, edges: plan }));
      edges.catch(() => this.edges.delete(folder + file));
      this.edges.set(folder + file, edges);
    }
    return edges;
  }

  private ask<Result>(job: { packed: ArrayBuffer } & ({ plan: Plan } | { edges: EdgePlan })): Promise<Result> {
    const number = this.jobs++;
    return new Promise<Result>((resolve, reject) => {
      this.waiting.set(number, { resolve, reject });
      this.worker.postMessage({ number, ...job } satisfies Job, [job.packed]);
    });
  }

  dispose() {
    this.worker.terminate();
  }
}

/** For each piece of a folder where something of it is in a file, and nothing for those that are in the other file. */
function stretchesOf({ pieces, shapes }: Shapes, share: Share, stretchOf: (shape: Shape) => Stretch): Stretches {
  const all = new Int32Array(pieces.length * 2);
  pieces.forEach(([, number], piece) => shapes[number].share === share && all.set(stretchOf(shapes[number]), piece * 2));
  return all;
}
