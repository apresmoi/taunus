// All pieces of the car as one mesh for each level of detail, so that a thousand of them are drawn as fast as one.
// Where each piece is and how it looks are rows in two pictures, which the shaders read.

import {
  BufferAttribute,
  BufferGeometry,
  type Camera,
  Color,
  DataTexture,
  DataUtils,
  DoubleSide,
  FloatType,
  Frustum,
  HalfFloatType,
  InterleavedBuffer,
  InterleavedBufferAttribute,
  type IUniform,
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
import { MAX_DENTS, type Dent } from '../../sim/shell';
import { CORNERS, fold, unfold } from '../look/corners';
import type { Casters, Light } from '../look/light';
import { type Extra, type Look, makeSurface, NUMBERS, numbersOf, PLAIN } from '../look/surface';
import { type Corners, FAR, MID, type Shape, type Triangles } from './pack';

/** Where a piece is drawn: not at all, solid, as clear as glass, or only as a veil. */
export type Pass = 'off' | 'solid' | 'clear' | 'veil';
const PASSES = ['off', 'solid', 'clear', 'veil'] as const;
const [OFF, SOLID, CLEAR, VEIL] = [0, 1, 2, 3];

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

interface Level {
  triangles: Triangles;
  /** All of its triangles. What is drawn of them shares this. */
  geometry: BufferGeometry;
  /** The number that the light knows it by. */
  number: number;
  /** In the order of the passes, from solid on. */
  runs: [solid: Meshes, clear: Meshes, veil: Meshes];
}

export interface CrowdOptions {
  /** Of each piece. */
  shapes: Shape[];
  painted: boolean;
  /** How far each level, and what throws shadows, may be from the real shapes, in metres. */
  errors: number[];
  shadeError: number;
  /** Of the lamps, the reliefs and the photos, and the place of the eye. */
  uniforms: Record<string, IUniform>;
}

export class Crowd {
  /** The level that the last picture would have liked for something in it, if that is not there yet. */
  wanted: number | null = null;
  readonly rows: { homes: { value: DataTexture }; looks: { value: DataTexture } };

  private readonly many: number;
  private readonly homes: DataTexture;
  private readonly looks: DataTexture;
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
  private readonly levels: (Level | undefined)[] = [];
  private casting: Meshes | null = null;
  private edges: Stretches<LineSegments<BufferGeometry, ShaderMaterial>> | null = null;
  private readonly veil: ShaderMaterial;
  private readonly edge: ShaderMaterial;
  private readonly number: ShaderMaterial;
  /** For the small picture with the numbers of the pieces. */
  private readonly stage = new Scene();
  private readonly picture = new WebGLRenderTarget(1, 1);

  constructor(private readonly light: () => Light, private readonly options: CrowdOptions) {
    this.many = options.shapes.length;
    // Four rows for the tyres, then one per impact and a count at the end.
    const rows = this.many + 4 + MAX_DENTS + 1;
    this.homes = new DataTexture(new Float32Array(rows * 16), 4, rows, RGBAFormat, FloatType);
    this.looks = new DataTexture(new Uint16Array(this.many * NUMBERS * 4), NUMBERS, this.many, RGBAFormat, HalfFloatType);
    this.rows = { homes: { value: this.homes }, looks: { value: this.looks } };
    this.passes = new Uint8Array(this.many);
    this.edged = new Uint8Array(this.many);
    this.sawn = new Uint8Array(this.many);
    this.balls = new Float32Array(this.many * 4);
    for (let piece = 0; piece < this.many; piece++) {
      const { step, half } = this.shapeOf(piece);
      this.homes.image.data![piece * 16 + 15] = step;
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
          vPiece = int(piece);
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

  /** Takes in the triangles of one more level. Returns what the scene has to draw from now on. */
  add(level: number, triangles: Triangles, shade: Corners): Object3D[] {
    const { painted, uniforms } = this.options;
    const { values, width, corners, firstCorner } = triangles;
    const buffer = new InterleavedBuffer(values, width);
    const places = new BufferGeometry();
    places.setAttribute('position', new InterleavedBufferAttribute(buffer, 3, 0));
    places.setAttribute('piece', new InterleavedBufferAttribute(buffer, 1, 3));
    places.setAttribute('way', new InterleavedBufferAttribute(buffer, 2, 4, true));
    if (painted) places.setAttribute('spot', new InterleavedBufferAttribute(buffer, 2, 6, true));
    const geometry = sharing(places).setIndex(new BufferAttribute(corners, 1));
    const light = this.light();
    const lit = { ...uniforms, ...this.rows, ...light.add(places, values.length / width), blend: light.blend };
    const run = (material: ShaderMaterial, renderOrder: number) => new Stretches(Object.assign(new Mesh(sharing(geometry), material), { renderOrder }), firstCorner);
    const runs: Level['runs'] = [run(makeSurface(lit, { painted }), 0), run(makeSurface(lit, { painted, clear: true }), 1), run(this.veil, 2)];
    this.levels[level] = { triangles, geometry, number: this.levels.filter(Boolean).length, runs };
    this.extras.forEach((extra) => this.define(extra, true, this.levels[level]!));
    if (level === FAR) {
      const all = sharing(places).setIndex(new BufferAttribute(shade.corners, 1));
      this.casting = new Stretches(new Mesh(all, this.veil), shade.first);
    }
    return runs.map(({ object }) => object);
  }

  /** Whether to read what only some cars have. */
  setExtra(extra: Extra, on: boolean) {
    if (on === this.extras.has(extra)) return;
    if (on) this.extras.add(extra);
    else this.extras.delete(extra);
    for (const level of this.levels) if (level) this.define(extra, on, level);
  }

  private define(extra: Extra, on: boolean, { runs }: Level) {
    for (const { object: { material } } of runs.slice(0, 2)) {
      if (on) material.defines[extra] = '';
      else delete material.defines[extra];
      material.needsUpdate = true;
    }
  }

  /** Takes in the edges, whose ends are corners of the middle level. */
  addEdges({ corners, first }: Corners): Object3D {
    const lines = new LineSegments(sharing(this.levels[MID]!.geometry).setIndex(new BufferAttribute(corners, 1)), this.edge);
    lines.renderOrder = 3;
    this.edges = new Stretches(lines, first);
    return lines;
  }

  trianglesOf(level: number): Triangles | undefined {
    return this.levels[level]?.triangles;
  }

  /** Whether a level is there, with light on it. */
  has(level: number): boolean {
    const there = this.levels[level];
    return there !== undefined && this.light().isLit(there.number);
  }

  setDents(dents: Dent[], front: number) {
    const rows = this.homes.image.data as Float32Array;
    rows[rows.length - 16] = dents.length;
    // Estimated travel after the radiator has reached the fan and the mounts give.
    rows[rows.length - 15] = Math.max(0, front - .24) * .94;
    dents.forEach(({ x, y, z, nx, ny, nz, depth, reach, sharp, ground }, i) => {
      rows.set([x, y, z, depth, nx, ny, nz, reach, Number(sharp), Number(ground)], rows.length - 16 * (2 + i));
    });
    this.homes.needsUpdate = true;
    this.setExtra('DAMAGED', dents.length > 0);
  }

  // Negative fractions leave the tyre row numbers free. As on a tyre the matrix gives the step.
  setDamage(piece: number, kind: number) {
    this.homes.image.data![piece * 16 + 15] = kind ? -kind / 8 : this.shapeOf(piece).step;
  }

  /** Says how the tyre of a wheel stands on the road, in 16 numbers that the shaders read. Null is a round one again. */
  setTyre(piece: number, wheel: number, numbers: Float32Array | null) {
    const rows = this.homes.image.data as Float32Array;
    // They are in one of the last four rows. A negative step says in which.
    const row = this.many + wheel;
    rows[piece * 16 + 15] = numbers ? -row : this.shapeOf(piece).step;
    if (numbers) rows.set(numbers, row * 16);
    this.homes.needsUpdate = true;
  }

  /** Puts a piece where its part is. */
  place(piece: number, { elements: m }: Matrix4) {
    const { middle: [x, y, z], step } = this.shapeOf(piece);
    const rows = this.homes.image.data as Float32Array;
    const at = piece * 16;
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
    (this.homes.image.data as Float32Array).set([x + at.x, y + at.y, z + at.z], piece * 16 + 12);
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
    return PASSES[this.passes[piece]];
  }

  private readonly solids: { piece: number; level: number; away: number }[] = [];
  private readonly frustum = new Frustum();
  private readonly ball = new Sphere();

  /** Picks what to draw for a camera, and how finely. `high` is how many pixels the picture has from top to bottom. */
  choose(camera: PerspectiveCamera, high: number) {
    const { frustum, ball, balls, passes, levels, edges, options: { errors } } = this;
    frustum.setFromProjectionMatrix(new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const eye = camera.matrixWorld.elements;
    const focal = (camera.projectionMatrix.elements[5] * high) / 2;
    const lists = [...levels.flatMap((level) => level?.runs ?? []), ...(edges ? [edges] : [])];
    for (const list of lists) list.clear();
    this.wanted = null;
    // Without light a level can't be shown, except for the first.
    const there = errors.map((_, level) => level === FAR || this.has(level));
    const [, clear, veil] = levels[there[MID] ? MID : FAR]!.runs;
    const seenThrough: { piece: number; away: number }[] = [];
    const isHidden = this.hiding(new Vector3().setFromMatrixPosition(camera.matrixWorld));
    this.solids.length = 0;
    for (let piece = 0; piece < this.many; piece++) {
      const pass = passes[piece];
      if (pass === OFF || (pass === SOLID && this.fromSeat && !this.fromSeat[piece])) continue;
      const at = piece * 4;
      ball.center.fromArray(balls, at);
      ball.radius = balls[at + 3];
      if (!frustum.intersectsSphere(ball)) continue;
      const away = Math.hypot(balls[at] - eye[12], balls[at + 1] - eye[13], balls[at + 2] - eye[14]);
      if (away > NEAR + ball.radius && isHidden(piece, ball.center)) continue;
      if (this.edged[piece]) edges?.add(piece);
      if (pass === VEIL) veil.add(piece);
      else if (pass === CLEAR) seenThrough.push({ piece, away });
      else {
        const pixel = Math.max(away - ball.radius, camera.near) / focal; // metres
        let level = errors.findIndex((error) => error <= pixel * EXACT);
        if (level < 0) level = errors.length - 1;
        // The paint on its cut has to fit to it, and is found on this one.
        if (this.sawn[piece]) level = MID;
        if (!there[level]) this.wanted = Math.max(this.wanted ?? FAR, level);
        while (!there[level]) level--;
        this.solids.push({ piece, level, away: away - ball.radius });
      }
    }
    // What is nearer hides more, so it comes first: nothing is painted twice. Beside each other they are drawn in one go.
    this.solids.sort((one, other) => Math.floor(one.away / BAND) - Math.floor(other.away / BAND) || one.piece - other.piece);
    for (const { piece, level } of this.solids) levels[level]!.runs[0].add(piece);
    // One sees through what is nearer, so it comes last.
    seenThrough.sort((one, other) => other.away - one.away);
    for (const { piece } of seenThrough) clear.add(piece);
    for (const list of lists) list.finish();
  }

  /** What throws shadows now: everything that is solid. */
  casters(): Casters {
    const { passes, casting } = this;
    casting!.clear();
    for (let piece = 0; piece < this.many; piece++) if (passes[piece] === SOLID) casting!.add(piece);
    casting!.finish();
    return { mesh: casting!.object, error: this.options.shadeError };
  }

  /**
   * Lets a piece bend. `prepare` gets its places and directions at one level, in metres in its part, three numbers for
   * each, and gives a function that writes new ones. What comes back does that for an angle, and shows them.
   */
  bend(level: number, piece: number, prepare: (places: Float32Array, ways: Float32Array) => (angle: number, places: Float32Array, ways: Float32Array) => void): (angle: number) => void {
    const { geometry, triangles: { values, width, firstPlace } } = this.levels[level]!;
    const { middle, step } = this.shapeOf(piece);
    const [from, many] = [firstPlace[piece], firstPlace[piece + 1] - firstPlace[piece]];
    const [places, ways] = [new Float32Array(many * 3), new Float32Array(many * 3)];
    for (let i = 0; i < many; i++) {
      const at = (from + i) * width;
      for (let k = 0; k < 3; k++) places[i * 3 + k] = middle[k] + values[at + k] * step;
      unfold(values[at + 4] / 32767, values[at + 5] / 32767).toArray(ways, i * 3);
    }
    const run = prepare(places.slice(), ways.slice());
    const { data } = geometry.getAttribute('position') as InterleavedBufferAttribute;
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
    const shown = this.levels.flatMap((level) => (level?.runs[0].many ? [level.runs[0].object] : []));
    const parents = shown.map(({ parent }) => parent!);
    stage.add(...shown);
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
    const [solid] = (this.has(MID) ? this.levels[MID] : this.levels[FAR])!.runs;
    solid.clear();
    for (let piece = 0; piece < this.many; piece++) if (passes[piece] === SOLID && (!onlySawn || sawn[piece])) solid.add(piece);
    solid.finish();
    const parent = solid.object.parent!;
    stage.add(solid.object);
    stage.overrideMaterial = material;
    const [color, alpha] = [renderer.getClearColor(new Color()), renderer.getClearAlpha()];
    renderer.setClearColor(0x000000, 0);
    renderer.setRenderTarget(target);
    renderer.clear();
    renderer.render(stage, camera);
    renderer.setRenderTarget(null);
    renderer.setClearColor(color, alpha);
    parent.add(solid.object);
  }

  dispose() {
    for (const level of this.levels) level?.geometry.dispose();
    this.casting?.object.geometry.dispose();
    for (const thing of [this.homes, this.looks, this.picture, this.veil, this.edge, this.number]) thing.dispose();
  }
}

/** Another geometry with the same corners, for a mesh that draws others of them. */
function sharing({ attributes, index }: BufferGeometry): BufferGeometry {
  const other = new BufferGeometry();
  Object.assign(other.attributes, attributes);
  other.boundingSphere = new Sphere(new Vector3(), Infinity);
  return index ? other.setIndex(index) : other;
}
