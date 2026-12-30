// All pieces of the car as a handful of meshes, a few for each level of detail, so that a thousand of them are drawn as
// fast as one. Where each piece is and how it looks are rows in two pictures, which the shaders read.

import {
  BufferAttribute,
  BufferGeometry,
  type Camera,
  Color,
  Data3DTexture,
  DataTexture,
  DataUtils,
  DoubleSide,
  FloatType,
  Frustum,
  HalfFloatType,
  InstancedBufferAttribute,
  type IUniform,
  LinearFilter,
  LineSegments,
  Matrix4,
  Mesh,
  type Object3D,
  type PerspectiveCamera,
  RGBAFormat,
  Scene,
  ShaderMaterial,
  type ShaderMaterialParameters,
  Sphere,
  Vector3,
  type WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import { type Bent, KNOTS } from '../../sim/wreck';
import { CORNERS, fold, unfold } from '../look/corners';
import { DAMAGE, DIVISOR } from '../look/folds';
import type { Mounts } from './crush';
import type { Casters, Light } from '../look/light';
import { type Extra, type Look, makeSurface, NUMBERS, numbersOf, PLAIN } from '../look/surface';
import { type Batch, FAR, MID, type Shape } from './pack';
import type { Corners } from './unpack';

/** Where a piece is drawn: not at all, solid, as clear as glass, or only as a veil. */
export type Pass = 'off' | 'solid' | 'clear' | 'veil';
const PASSES = ['off', 'solid', 'clear', 'veil'] as const;
const [OFF, SOLID, CLEAR, VEIL] = [0, 1, 2, 3];

const STRIDE = 20; // four texels for the placement and a fifth for the dimensions and fracture of the piece
const EXACT = 1.4; // pixels by which a shape may be off on the screen
const BAND = 0.35; // metres of depth within which the order does not matter
const NEAR = 1.5; // metres from the eye within which everything is drawn, also what should be hidden
const BESIDE = Math.cos((28 * Math.PI) / 180); // of the angle between two directions from which one sees much the same
const INK = 'vec3(0.012, 0.0125, 0.0137)'; // of veils and edges

/** Stretches of a list of corners that are drawn in one go. */
class Stretches<Thing extends Mesh<BufferGeometry, ShaderMaterial> | LineSegments<BufferGeometry, ShaderMaterial>> {
  many = 0;
  private readonly counts: Int32Array;
  private readonly bytes: Int32Array;
  private end = -1;

  /** `first` tells where the corners of each piece begin, and one more where the last ends. */
  constructor(readonly object: Thing, private readonly first: Int32Array) {
    this.counts = new Int32Array(first.length);
    this.bytes = new Int32Array(first.length);
    object.frustumCulled = false;
    object.onAfterRender = (renderer) => this.drawRest(renderer as WebGLRenderer);
  }

  clear() {
    this.many = 0;
    this.end = -1;
  }

  add(piece: number) {
    const [from, to] = [this.first[piece], this.first[piece + 1]];
    if (from === to) return;
    if (from === this.end) this.counts[this.many - 1] += to - from;
    else {
      this.bytes[this.many] = from * 4;
      this.counts[this.many++] = to - from;
    }
    this.end = to;
  }

  /** three.js draws the first stretch. */
  finish() {
    this.object.visible = this.many > 0;
    if (this.many) this.object.geometry.setDrawRange(this.bytes[0] / 4, this.counts[0]);
  }

  /** And the others follow while its program and its corners are still in place. */
  private drawRest(renderer: WebGLRenderer) {
    if (this.many < 2) return;
    const gl = renderer.getContext() as WebGL2RenderingContext;
    const mode = this.object instanceof LineSegments ? gl.LINES : gl.TRIANGLES;
    const together = renderer.extensions.get('WEBGL_multi_draw') as WEBGL_multi_draw | null;
    if (together) together.multiDrawElementsWEBGL(mode, this.counts, 1, gl.UNSIGNED_INT, this.bytes, 1, this.many - 1);
    else for (let i = 1; i < this.many; i++) gl.drawElements(mode, this.counts[i], gl.UNSIGNED_INT, this.bytes[i]);
  }
}

type Meshes = Stretches<Mesh<BufferGeometry, ShaderMaterial>>;
type Lines = Stretches<LineSegments<BufferGeometry, ShaderMaterial>>;

/** Pieces of this car that come from one file. */
interface Bunch {
  batch: Batch;
  /** The number of its first piece. The file counts them from 0. */
  start: number;
  /** Its corners for the light, and all of its triangles. What is drawn of them shares these. */
  places: BufferGeometry;
  geometry: BufferGeometry;
  /** The number that the light knows it by. */
  number: number;
  /** In the order of the passes, from solid on. */
  runs: [solid: Meshes, clear: Meshes, veil: Meshes];
  /** What of it throws shadows, and its edges. */
  casting: Meshes | null;
  edges: Lines | null;
}

export interface CrowdOptions {
  /** Of each piece. */
  shapes: Shape[];
  /** How far each level, and what throws shadows, may be from the real shapes, in metres. */
  errors: number[];
  shadeError: number;
  /** Of the lamps, the reliefs and the photos, and the place of the eye. */
  uniforms: Record<string, IUniform>;
}

export class Crowd {
  /** The levels that the last picture would have liked for something in it but that are not there yet, each with the share that it is in. */
  readonly wanted = new Set<string>();
  readonly rows: { homes: { value: DataTexture }; looks: { value: DataTexture }; bend: { value: Data3DTexture } };

  private readonly many: number;
  private readonly homes: DataTexture;
  private readonly looks: DataTexture;
  /** How far each knot has been pushed and how much shorter that makes the sheets, and behind all of them the earth and the scratches there. */
  private readonly crumpled = new Data3DTexture(new Uint16Array(4 * KNOTS.across * KNOTS.up * 2 * KNOTS.along), KNOTS.across, KNOTS.up, 2 * KNOTS.along);
  private readonly low = new Vector3();
  private readonly high = new Vector3();
  private readonly missing: Uint8Array;
  private readonly kinds: Uint8Array;
  private readonly passes: Uint8Array;
  private readonly edged: Uint8Array;
  private readonly sawn: Uint8Array;
  /** From which directions each piece can be seen while nothing is open, if that is known. */
  private sight: { ways: Vector3[]; seen: (Set<number> | null)[] } | null = null;
  /** Whether that counts now. */
  isShut = false;
  /** Which of the solid pieces can be seen by somebody who sits in the car, if one does. All others need not be drawn. */
  fromSeat: Uint8Array | null = null;
  private readonly extras = new Set<Extra>();
  /** Where the middles of the pieces are, and how far they reach. */
  private readonly balls: Float32Array;
  private readonly bunches: Bunch[] = [];
  /** At each level the bunch that a piece is in, once that is loaded. */
  private readonly where: (Bunch | undefined)[][];
  private readonly veil: ShaderMaterial;
  private readonly edge: ShaderMaterial;
  private readonly number: ShaderMaterial;
  /** For the small picture with the numbers of the pieces. */
  private readonly stage = new Scene();
  private readonly picture = new WebGLRenderTarget(1, 1);

  constructor(private readonly light: () => Light, private readonly options: CrowdOptions) {
    this.many = options.shapes.length;
    // Four rows for the tyres, and one that says how far a crash has pushed the engine back.
    const rows = this.many + 4 + 1;
    this.homes = new DataTexture(new Float32Array(rows * STRIDE), STRIDE / 4, rows, RGBAFormat, FloatType);
    this.looks = new DataTexture(new Uint16Array(this.many * NUMBERS * 4), NUMBERS, this.many, RGBAFormat, HalfFloatType);
    Object.assign(this.crumpled, { format: RGBAFormat, type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, needsUpdate: true });
    this.rows = { homes: { value: this.homes }, looks: { value: this.looks }, bend: { value: this.crumpled } };
    this.missing = new Uint8Array(this.many);
    this.kinds = new Uint8Array(this.many);
    this.passes = new Uint8Array(this.many);
    this.edged = new Uint8Array(this.many);
    this.sawn = new Uint8Array(this.many);
    this.balls = new Float32Array(this.many * 4);
    this.where = options.errors.map(() => new Array(this.many));
    for (let piece = 0; piece < this.many; piece++) {
      const { step, half } = this.shapeOf(piece);
      this.homes.image.data![piece * STRIDE + 15] = step;
      this.homes.image.data![piece * STRIDE + 16] = Math.max(half[0], half[2]);
      this.homes.image.data![piece * STRIDE + 17] = half[1];
      this.balls[piece * 4 + 3] = Math.hypot(...half);
      this.dress(piece, 'off', PLAIN);
    }
    const clear = { transparent: true, depthWrite: false, forceSinglePass: true };
    this.veil = this.flat(`vec4(${INK}, vColor.a)`, clear);
    this.edge = this.flat(`vec4(${INK}, vEdge)`, clear);
    this.number = this.flat('vec4((vPiece + 1) & 255, (vPiece + 1) >> 8, 0, 255) / 255.0');
  }

  /** A material that gives everything one colour without any light. */
  private flat(color: string, options: ShaderMaterialParameters = {}): ShaderMaterial {
    const passed = 'flat varying int vPiece;\nflat varying vec4 vColor;\nflat varying float vEdge;';
    return new ShaderMaterial({
      uniforms: this.rows,
      side: DoubleSide,
      vertexShader: /* glsl */ `
        uniform highp sampler2D looks;
        ${passed}
        ${CORNERS}
        void main() {
          vPiece = NUMBER;
          vColor = texelFetch(looks, ivec2(0, vPiece), 0);
          vEdge = texelFetch(looks, ivec2(4, vPiece), 0).w;
          gl_Position = projectionMatrix * viewMatrix * vec4(placeIn(homeOf(vPiece), position), 1.0);
        }`,
      fragmentShader: `${passed}\nvoid main() {\n  gl_FragColor = ${color};\n  ${options.transparent ? '#include <colorspace_fragment>' : ''}\n}`,
      ...options,
    });
  }

  private shapeOf(piece: number): Shape {
    return this.options.shapes[piece];
  }

  /** Takes in some more pieces at a level. `start` is the number of the first one of their file. Returns what the scene has to draw from now on. */
  add(batch: Batch, start: number): Object3D[] {
    const { attributes, triangles: { firstPlace, first }, painted, level } = batch;
    const places = new BufferGeometry();
    Object.entries(attributes).forEach(([name, attribute]) => places.setAttribute(name, attribute));
    // The same for all of its corners
    places.setAttribute('start', new InstancedBufferAttribute(new Float32Array([start]), 1));
    const geometry = sharing(places).setIndex(batch.index);
    const light = this.light();
    const lit = { ...this.options.uniforms, ...this.rows, ...light.add(places, firstPlace.at(-1)!), blend: light.blend };
    const run = (material: ShaderMaterial, renderOrder: number) => new Stretches(Object.assign(new Mesh(sharing(geometry), material), { renderOrder }), first);
    const runs: Bunch['runs'] = [run(makeSurface(lit, { painted }), 0), run(makeSurface(lit, { painted, clear: true }), 1), run(this.veil, 2)];
    const casting = batch.shade && new Stretches(new Mesh(sharing(places).setIndex(batch.shade.index), this.veil), batch.shade.first);
    const bunch: Bunch = { batch, start, places, geometry, number: this.bunches.length, runs, casting, edges: null };
    this.bunches.push(bunch);
    for (let piece = 0; piece < firstPlace.length - 1; piece++) if (batch.has(piece)) this.where[level][start + piece] = bunch;
    this.extras.forEach((extra) => this.define(extra, true, bunch));
    return runs.map(({ object }) => object);
  }

  has(extra: Extra): boolean {
    return this.extras.has(extra);
  }

  /** Whether to read what only some cars have. */
  setExtra(extra: Extra, on: boolean) {
    if (on === this.extras.has(extra)) return;
    if (on) this.extras.add(extra);
    else this.extras.delete(extra);
    for (const bunch of this.bunches) this.define(extra, on, bunch);
  }

  private define(extra: Extra, on: boolean, { runs }: Bunch) {
    for (const { object: { material } } of runs.slice(0, 2)) {
      if (on) material.defines[extra] = '';
      else delete material.defines[extra];
      material.needsUpdate = true;
    }
  }

  /** Takes in the edges of a batch of the middle level, whose ends are corners of that. */
  addEdges(batch: Batch, start: number, { corners, first }: Corners): Object3D {
    const bunch = this.bunches.find((one) => one.batch === batch && one.start === start)!;
    const lines = new LineSegments(sharing(bunch.geometry).setIndex(new BufferAttribute(corners, 1)), this.edge);
    lines.renderOrder = 3;
    bunch.edges = new Stretches(lines, first);
    return lines;
  }

  /** The batch that a piece is in at a level, and its number there. */
  batchOf(level: number, piece: number): { batch: Batch; own: number } | undefined {
    const bunch = this.where[level][piece];
    return bunch && { batch: bunch.batch, own: piece - bunch.start };
  }

  /** The bunch that a piece can be drawn from at a level. Without light only the first one can be shown. */
  private readyAt(level: number, piece: number): Bunch | undefined {
    const bunch = this.where[level][piece];
    return bunch && (level === FAR || this.light().isLit(bunch.number)) ? bunch : undefined;
  }

  /** Bends the body as a crash has left it, and puts the engine so many metres back. Null is straight. */
  setBent(bent: Bent | null, mounts: Mounts) {
    const knots = this.crumpled.image.data as Uint16Array;
    if (bent) fillKnots(knots, bent, this.low, this.high);
    else knots.fill(0);
    this.crumpled.needsUpdate = true;
    const rows = this.homes.image.data as Float32Array;
    rows[rows.length - STRIDE] = mounts.engine;
    rows[rows.length - STRIDE + 1] = mounts.front;
    rows[rows.length - STRIDE + 2] = mounts.rear;
    this.homes.needsUpdate = true;
    this.setExtra('DAMAGED', bent !== null);
  }

  fracture(piece: number, depth: number, time: number, missing: boolean) {
    const rows = this.homes.image.data!;
    rows[piece * STRIDE + 18] = depth;
    rows[piece * STRIDE + 19] = time;
    this.missing[piece] = Number(missing);
    this.homes.needsUpdate = true;
  }

  // Negative fractions leave the tyre row numbers free. As on a tyre the matrix gives the step.
  setDamage(piece: number, kind: number) {
    this.kinds[piece] = kind;
    this.homes.image.data![piece * STRIDE + 15] = kind ? -kind / DIVISOR : this.shapeOf(piece).step;
  }

  /** Says how the tyre of a wheel stands on the road, in 16 numbers that the shaders read. Null is a round one again. */
  setTyre(piece: number, wheel: number, numbers: Float32Array | null) {
    const rows = this.homes.image.data as Float32Array;
    // They are in one of the last four rows. A negative step says in which.
    const row = this.many + wheel;
    rows[piece * STRIDE + 15] = numbers ? -row : this.shapeOf(piece).step;
    if (numbers) rows.set(numbers, row * STRIDE);
    this.homes.needsUpdate = true;
  }

  /** Puts a piece where its part is. */
  place(piece: number, { elements: m }: Matrix4) {
    const { middle: [x, y, z], step } = this.shapeOf(piece);
    const rows = this.homes.image.data as Float32Array;
    const at = piece * STRIDE;
    for (let row = 0; row < 3; row++) {
      rows[at + row * 4] = m[row] * step;
      rows[at + row * 4 + 1] = m[row + 4] * step;
      rows[at + row * 4 + 2] = m[row + 8] * step;
      this.balls[piece * 4 + row] = rows[at + row * 4 + 3] = m[row] * x + m[row + 4] * y + m[row + 8] * z + m[row + 12];
    }
    this.homes.needsUpdate = true;
  }

  /** Says where in the resting car the frame of a piece begins, so that its relief and its stripes know. */
  setRest(piece: number, at: Vector3) {
    const { middle: [x, y, z] } = this.shapeOf(piece);
    (this.homes.image.data as Float32Array).set([x + at.x, y + at.y, z + at.z], piece * STRIDE + 12);
    this.homes.needsUpdate = true;
  }

  /** Says how a piece looks. `edge` is how strongly its edges are drawn, and `sawn` what it is painted where the plane saws it open, from 1. */
  dress(piece: number, pass: Pass, look: Look, edge = 0, sawn = 0) {
    this.sawn[piece] = Number(sawn > 0);
    this.passes[piece] = PASSES.indexOf(pass);
    this.edged[piece] = Number(edge > 0);
    const rows = this.looks.image.data as unknown as Uint16Array;
    numbersOf(look, this.passes[piece], edge, sawn).forEach((value, i) => (rows[piece * NUMBERS * 4 + i] = DataUtils.toHalfFloat(value)));
    this.looks.needsUpdate = true;
  }

  /** `seen` has for each piece the numbers of the directions from which it is seen while nothing is open. Null is all of them. */
  setSight(ways: Vector3[], seen: (Set<number> | null)[]) {
    this.sight = { ways, seen };
  }

  /** Tells whether a piece at some place is hidden behind others from here. */
  private hiding(eye: Vector3): (piece: number, place: Vector3) => boolean {
    if (!this.isShut || !this.sight) return () => false;
    const { ways, seen } = this.sight;
    const towards = eye.clone().normalize(); // from the middle of the car, near enough to sort out most directions
    const near = ways.flatMap((way, i) => (way.dot(towards) > 0.35 ? [i] : []));
    const way = new Vector3();
    return (piece, place) => {
      const from = seen[piece];
      if (!from) return false;
      way.subVectors(eye, place).normalize();
      return !near.some((i) => from.has(i) && ways[i].dot(way) > BESIDE);
    };
  }

  passOf(piece: number): Pass {
    return this.missing[piece] ? 'off' : PASSES[this.passes[piece]];
  }

  private readonly solids: { piece: number; bunch: Bunch; away: number }[] = [];
  private readonly frustum = new Frustum();
  private readonly ball = new Sphere();

  /** Picks what to draw for a camera, and how finely. `high` is how many pixels the picture has from top to bottom. */
  choose(camera: PerspectiveCamera, high: number) {
    const { frustum, ball, balls, passes, bunches, options: { errors, shapes } } = this;
    frustum.setFromProjectionMatrix(new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const eye = camera.matrixWorld.elements;
    const focal = (camera.projectionMatrix.elements[5] * high) / 2;
    const all = bunches.flatMap(({ runs, edges }): (Meshes | Lines)[] => (edges ? [...runs, edges] : runs));
    for (const run of all) run.clear();
    this.wanted.clear();
    const seenThrough: { piece: number; bunch: Bunch; away: number }[] = [];
    const isHidden = this.hiding(new Vector3().setFromMatrixPosition(camera.matrixWorld));
    const damaged = this.has('DAMAGED');
    this.solids.length = 0;
    for (let piece = 0; piece < this.many; piece++) {
      const pass = passes[piece];
      if (this.missing[piece] || pass === OFF || (pass === SOLID && this.fromSeat && !this.fromSeat[piece])) continue;
      const at = piece * 4;
      ball.center.fromArray(balls, at);
      const kind = this.kinds[piece];
      const radius = balls[at + 3];
      // Only open up what a displaced sheet may have uncovered. Keep the other end at its usual detail.
      const near = damaged && balls[at] + radius >= this.low.x && balls[at] - radius <= this.high.x
        && balls[at + 1] + radius >= this.low.y && balls[at + 1] - radius <= this.high.y
        && balls[at + 2] + radius >= this.low.z && balls[at + 2] - radius <= this.high.z;
      const sheet = near && shapes[piece].share === 0 && kind > 0 && kind !== DAMAGE.engine && kind !== DAMAGE.inside;
      ball.radius = radius + (near ? .95 : 0);
      if (!frustum.intersectsSphere(ball)) continue;
      const away = Math.hypot(balls[at] - eye[12], balls[at + 1] - eye[13], balls[at + 2] - eye[14]);
      if (!near && away > NEAR + ball.radius && isHidden(piece, ball.center)) continue;
      const middle = this.readyAt(MID, piece) ?? this.readyAt(FAR, piece);
      if (this.edged[piece]) this.where[MID][piece]?.edges?.add(piece - this.where[MID][piece]!.start);
      const finest = errors.length - 1;
      if (sheet && !this.where[finest][piece]) this.wanted.add(`${finest} ${shapes[piece].share}`);
      if (pass === VEIL) middle?.runs[2].add(piece - middle.start);
      else if (pass === CLEAR) {
        const glass = (sheet && this.readyAt(finest, piece)) || middle;
        if (glass) seenThrough.push({ piece, bunch: glass, away });
      } else {
        const pixel = Math.max(away - radius, camera.near) / focal; // metres
        let level = errors.findIndex((error) => error <= pixel * EXACT);
        if (level < 0 || sheet) level = finest;
        // The paint on its cut has to fit to it, and is found on this one.
        if (this.sawn[piece]) level = MID;
        if (!this.where[level][piece]) this.wanted.add(`${level} ${shapes[piece].share}`);
        let bunch = this.readyAt(level, piece);
        while (!bunch && level > FAR) bunch = this.readyAt(--level, piece);
        if (bunch) this.solids.push({ piece, bunch, away: away - radius });
      }
    }
    // What is nearer hides more, so it comes first: nothing is painted twice. Beside each other they are drawn in one go.
    this.solids.sort((one, other) => Math.floor(one.away / BAND) - Math.floor(other.away / BAND) || one.piece - other.piece);
    for (const { piece, bunch } of this.solids) bunch.runs[0].add(piece - bunch.start);
    // One sees through what is nearer, so it comes last, and the bunch that reaches nearest after the others.
    seenThrough.sort((one, other) => other.away - one.away);
    seenThrough.forEach(({ piece, bunch }, i) => {
      bunch.runs[1].add(piece - bunch.start);
      bunch.runs[1].object.renderOrder = 1 + i / this.many;
    });
    for (const run of all) run.finish();
  }

  /** What throws shadows now: everything that is solid. */
  casters(): Casters {
    const { passes } = this;
    const meshes = this.bunches.flatMap(({ casting, start, batch }) => {
      if (!casting) return [];
      casting.clear();
      for (let own = 0; own < batch.triangles.firstPlace.length - 1; own++) if (!this.missing[start + own] && passes[start + own] === SOLID) casting.add(own);
      casting.finish();
      return casting.many ? [casting.object] : [];
    });
    return { meshes, error: this.options.shadeError };
  }

  /**
   * Lets a piece bend. `prepare` gets its places and directions at one level, in metres in its part, three numbers for
   * each, and gives a function that writes new ones. What comes back does that for an angle, and shows them.
   */
  bend(level: number, piece: number, prepare: (places: Float32Array, ways: Float32Array) => (angle: number, places: Float32Array, ways: Float32Array) => void): (angle: number) => void {
    const { batch, own } = this.batchOf(level, piece)!;
    const { data, width, unbent, triangles: { values, firstPlace } } = batch;
    const { middle, step } = this.shapeOf(piece);
    const [from, many] = [firstPlace[own], firstPlace[own + 1] - firstPlace[own]];
    // Another car may have bent it before.
    const straight = unbent.get(own) ?? values.slice(from * width, (from + many) * width);
    unbent.set(own, straight);
    const [places, ways] = [new Float32Array(many * 3), new Float32Array(many * 3)];
    for (let i = 0; i < many; i++) {
      const at = i * width;
      for (let k = 0; k < 3; k++) places[i * 3 + k] = middle[k] + straight[at + k] * step;
      unfold(straight[at + 4] / 32767, straight[at + 5] / 32767).toArray(ways, i * 3);
    }
    const run = prepare(places.slice(), ways.slice());
    const way = new Vector3();
    return (angle) => {
      run(angle, places, ways);
      for (let i = 0; i < many; i++) {
        const at = (from + i) * width;
        for (let k = 0; k < 3; k++) values[at + k] = Math.round((places[i * 3 + k] - middle[k]) / step);
        const [u, v] = fold(way.fromArray(ways, i * 3));
        values[at + 4] = Math.round(u * 32767);
        values[at + 5] = Math.round(v * 32767);
      }
      // Several joints and the timing belt can share this buffer between uploads.
      if (!data.updateRanges.some(({ start }) => start === from * width)) data.addUpdateRange(from * width, many * width);
      data.needsUpdate = true;
    };
  }

  /** The number of the solid piece that each pixel of a small picture shows, from 1, with 0 for none. The shapes are as exact as in one that is `fine` pixels high. */
  numbersIn(renderer: WebGLRenderer, camera: PerspectiveCamera, width: number, height: number, fine = height): Uint8Array {
    const { picture, stage, number } = this;
    picture.setSize(width, height);
    this.choose(camera, fine);
    const shown = this.bunches.flatMap(({ runs: [solid] }) => (solid.many ? [solid.object] : []));
    const parents = shown.map(({ parent }) => parent!);
    for (const mesh of shown) stage.add(mesh);
    stage.overrideMaterial = number;
    const [color, alpha] = [renderer.getClearColor(new Color()), renderer.getClearAlpha()];
    renderer.setClearColor(0x000000, 0);
    renderer.setRenderTarget(picture);
    renderer.render(stage, camera);
    renderer.setRenderTarget(null);
    renderer.setClearColor(color, alpha);
    shown.forEach((mesh, i) => parents[i].add(mesh));
    const pixels = new Uint8Array(width * height * 4);
    renderer.readRenderTargetPixels(picture, 0, 0, width, height, pixels);
    return pixels;
  }

  /** Draws everything solid with another material into a picture, however far away it is, or only what is sawn open. */
  drawSolid(renderer: WebGLRenderer, camera: Camera, material: ShaderMaterial, target: WebGLRenderTarget, onlySawn = false) {
    const { stage, passes, sawn } = this;
    const drawn = new Set<Bunch>();
    for (const { runs: [solid] } of this.bunches) solid.clear();
    for (let piece = 0; piece < this.many; piece++) {
      const bunch = !this.missing[piece] && passes[piece] === SOLID && (!onlySawn || sawn[piece]) ? (this.readyAt(MID, piece) ?? this.readyAt(FAR, piece)) : undefined;
      if (!bunch) continue;
      bunch.runs[0].add(piece - bunch.start);
      drawn.add(bunch);
    }
    const shown = [...drawn].map(({ runs: [solid] }) => solid);
    for (const run of shown) run.finish();
    const parents = shown.map(({ object }) => object.parent!);
    for (const { object } of shown) stage.add(object);
    stage.overrideMaterial = material;
    const [color, alpha] = [renderer.getClearColor(new Color()), renderer.getClearAlpha()];
    renderer.setClearColor(0x000000, 0);
    renderer.setRenderTarget(target);
    renderer.clear();
    renderer.render(stage, camera);
    renderer.setRenderTarget(null);
    renderer.setClearColor(color, alpha);
    shown.forEach(({ object }, i) => parents[i].add(object));
  }

  dispose() {
    for (const { places, geometry, runs, casting, edges } of this.bunches) {
      for (const one of [places, geometry, ...[...runs, casting, edges].flatMap((run) => (run ? [run.object.geometry] : []))]) giveUp(one);
      for (const run of runs) run.object.material.dispose();
    }
    for (const thing of [this.homes, this.looks, this.crumpled, this.picture, this.veil, this.edge, this.number]) thing.dispose();
  }
}

/** Forgets a geometry, but not its corners: other cars are drawn from these, too. */
function giveUp(geometry: BufferGeometry) {
  geometry.attributes = { start: geometry.attributes.start };
  geometry.setIndex(null);
  geometry.dispose();
}

/** Another geometry with the same corners, for a mesh that draws others of them. */
function sharing({ attributes, index }: BufferGeometry): BufferGeometry {
  const other = new BufferGeometry();
  Object.assign(other.attributes, attributes);
  other.boundingSphere = new Sphere(new Vector3(), Infinity);
  return index ? other.setIndex(index) : other;
}

// The diagonal strains in the material axes pick up a buckle even just outside the contact patch.
// At the edge of the lattice take a one-sided difference. Travel is stored in millimetres.
function fillKnots(knots: Uint16Array, bent: Bent, low: Vector3, high: Vector3) {
  const { across, up, along, step } = KNOTS;
  low.set(across, up, along);
  high.set(0, 0, 0);
  knots.fill(0);
  const row = across * 3, layer = up * row;
  for (let z = 0, at = 0, out = 0; z < along; z++)
    for (let y = 0; y < up; y++)
      for (let x = 0; x < across; x++, at += 3, out += 4) {
        const travel = Math.abs(bent[at]) + Math.abs(bent[at + 1]) + Math.abs(bent[at + 2]);
        if (!travel) continue;
        if (travel > 6) {
          low.set(Math.min(low.x, x), Math.min(low.y, y), Math.min(low.z, z));
          high.set(Math.max(high.x, x), Math.max(high.y, y), Math.max(high.z, z));
        }
        const width = bent[at - (x ? 3 : 0)] - bent[at + (x < across - 1 ? 3 : 0)];
        const height = bent[at + 1 - (y ? row : 0)] - bent[at + 1 + (y < up - 1 ? row : 0)];
        const length = bent[at + 2 - (z ? layer : 0)] - bent[at + 2 + (z < along - 1 ? layer : 0)];
        knots[out] = DataUtils.toHalfFloat(bent[at] * .001);
        knots[out + 1] = DataUtils.toHalfFloat(bent[at + 1] * .001);
        knots[out + 2] = DataUtils.toHalfFloat(bent[at + 2] * .001);
        knots[out + 3] = DataUtils.toHalfFloat(Math.max(0, width, height, length) / (2000 * step));
      }
  const many = across * up * along;
  for (let knot = 0; knot < many; knot++)
    for (const of of [0, 1]) knots[4 * (many + knot) + of] = DataUtils.toHalfFloat(bent[3 * many + 2 * knot + of] / 1000);
  const origin = new Vector3(...KNOTS.from);
  low.multiplyScalar(step).add(origin).addScalar(-step);
  high.multiplyScalar(step).add(origin).addScalar(step);
}
