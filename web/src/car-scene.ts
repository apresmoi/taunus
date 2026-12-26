// The whole car as separate parts, which can be lit up, looked through and moved apart. The models
// are described in models/FORMAT.md and put together by tools/models.py.

import {
  Box3,
  type BufferAttribute,
  type BufferGeometry,
  Color,
  DataTexture,
  DoubleSide,
  EdgesGeometry,
  type Intersection,
  LineBasicMaterial,
  LineSegments,
  type Material,
  MathUtils,
  Matrix4,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  NeutralToneMapping,
  NoBlending,
  Object3D,
  PerspectiveCamera,
  Plane,
  Quaternion,
  Raycaster,
  Scene,
  ShaderMaterial,
  Sphere,
  SRGBColorSpace,
  Texture,
  TextureLoader,
  Vector2,
  Vector3,
  WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { acceleratedRaycast, MeshBVH } from 'three-mesh-bvh';
import { beltRunner, place } from '../../models/engine/motion.mjs';
import type { Change, Piece as Crooked } from './alignment';
import { Apart, keyOf } from './apart';
import { ASSEMBLIES, type Assembly } from './assemblies';
import { type Connection, Connections } from './connections';
import { Drive, type DriveFile, type Gear } from './drive';
import { firstLook, prepareFirstLook } from './first-look';
import { easeInOut } from './flying';
import { Dome } from './look/dome';
import { finishOf } from './look/finishes';
import { Floor } from './look/floor';
import { Still } from './look/still';
import { Surfaces } from './look/surface';
import { type Hinge, type Opening, OPENINGS, type Path } from './openings';
import type { System } from './systems';

const { clamp, degToRad } = MathUtils;

const BACKGROUND = 0x9aa0a6; // light enough for a black car
const SETTLED = 120; // milliseconds without a movement, after which the shadows are taken anew
const NO_PAINT = new DataTexture(new Uint8Array(4), 1, 1); // clear, until the photos are there
NO_PAINT.needsUpdate = true;
const SWING = 0.7; // seconds for something to open, or to come off
const GLIDE = 1; // seconds for the parts to go where they are laid out
const FAR_ENOUGH = [0.15, 0.3]; // metres that a part, or an assembly, moves at least when it comes off

interface Models {
  /** `paint` is the picture of what photos show of a group's surfaces. */
  groups: { id: string; title: string; file: string; bytes: number; paint?: string }[];
  parts: PartEntry[];
  /** How the engine runs: that entry of models/engine/engine.json. */
  motion?: { nodes: Record<string, { move: string; cylinder?: number }>; fires_at: Record<number, number> };
  /** How everything behind it turns, and the wheels. */
  drive?: DriveFile;
  /** What Ford fitted where this car has something else. `change` is what was changed, as in alignment.ts. */
  fords?: { file: string; parts: FordPart[] };
}

/** Something that Ford fitted, and what its size and place rest on. */
export interface FordPart {
  node: string;
  name: string;
  change: string;
  exact: string;
  source: string;
}

interface PartEntry {
  node: string;
  group: string;
  id: string;
  name: string;
  es: string;
  catalogue?: { page: number; fig: string }[];
  exact?: string;
  source?: string;
  explode?: [number, number, number];
  step?: number;
  /** What colour it has in the photos, or each of its materials if it has several. */
  color?: string;
  colors?: Record<string, string>;
  /** Shown only with its group on its own. Another group has the part in full. */
  standIn?: boolean;
}

export interface CarPart extends PartEntry {
  /** A ball around the part, when everything is in its place. */
  ball: Sphere;
}

export interface Group {
  id: string;
  title: string;
  parts: CarPart[];
}

/** How to show the bodywork: as it is, see-through, or not at all. */
export type BodyLook = 'solid' | 'glass' | 'off';

/** Turns with something that opens. */
interface Swinging {
  opening: string;
  hinge: Hinge;
  path?: Path;
}

/** How far from its place in the car a part is laid out, and how many times its size, about which spot at home. */
export interface Place {
  shift: Vector3;
  scale?: number;
  about?: Vector3;
}

/** Says where parts are laid out. Null for one that is not shown. */
export type Places = (part: CarPart) => Place | null;

/** How a piece is laid out now: moved, enlarged, and moved by growing away from the middle of what it belongs to. */
interface Laid {
  shift: Vector3;
  scale: number;
  grown: Vector3;
}

/** On its way between shut and open, or between its place and beside the car: from 0 to 1. */
interface Move {
  now: number;
  goal: number;
}

interface Piece {
  part: CarPart;
  object: Object3D;
  home: Vector3;
  /** Its rotation in place. */
  facing: Quaternion;
  /** Which way it comes off by itself. */
  away: Vector3;
  /** How it is laid out, and how it was before that changed. */
  laid: Laid;
  before: Laid;
  swinging?: Swinging;
  /** What it comes off the car together with. */
  assembly?: Assembly;
  /** What it hangs on, if that is another part: it goes along with that. */
  holder?: Piece;
  /** From where it is in the car, before anything moved, to its own frame. */
  back: Matrix4;
  /** The room that it takes there. */
  room: Box3;
  /**
   * `rest` is where a mesh is in the car at rest, `first` what it looked like when the car was new, if that
   * was different. Some move within their part, such as the glass of a window: that hinge is in the part's frame.
   */
  meshes: { mesh: Mesh; own: Material; first: Material | null; rest: Matrix4; edges?: LineSegments; swinging?: Swinging }[];
}

const LIT = new MeshStandardMaterial({ color: 0xff7f45, roughness: 0.8, emissive: 0x7a2c0c });
const SUSPECT = new MeshStandardMaterial({ color: 0xd08a66, roughness: 0.85, emissive: 0x4a2010, transparent: true, opacity: 0.6, depthWrite: false });
// Beside the one that is being checked, which the others must not hide.
const SUSPECT_ASIDE = new MeshStandardMaterial({ color: 0xd08a66, roughness: 0.85, emissive: 0x4a2010, transparent: true, opacity: 0.22, depthWrite: false });
/** Carries the engine's power in the chosen gear. */
const POWERED = new MeshStandardMaterial({ color: 0xc98a6b, roughness: 0.85, emissive: 0x33170b });
const GLASS = new MeshBasicMaterial({ color: 0x1c1d1f, transparent: true, opacity: 0.07, depthWrite: false });
const EDGES = new LineBasicMaterial({ color: 0x1c1d1f, transparent: true, opacity: 0.3 });
// Around what is lit up inside it, the bodywork takes a step back.
const FAINT_EDGES = new LineBasicMaterial({ color: 0x1c1d1f, transparent: true, opacity: 0.13 });
// Around something that is shown on its own, the rest of the car is only a hint.
const HINT = new MeshBasicMaterial({ color: 0x1c1d1f, transparent: true, opacity: 0.02, depthWrite: false });
const HINT_EDGES = new LineBasicMaterial({ color: 0x1c1d1f, transparent: true, opacity: 0.09 });
const CLUTTER = 0.12; // radius in metres; mechanical parts below it are too small to be a hint
const LANDMARKS = ['engine', 'drivetrain']; // groups that always show where in the car something is
const NOWHERE: Place = { shift: new Vector3() };
const FLOOR = new Plane(new Vector3(0, 1, 0));
const DENSE = 6000; // ends of edges; more of them, such as those of cooling fins, would only be a dark patch

/** As Ford built it: where something out of line should be, or what was there instead of something else. */
const FORDS = new MeshStandardMaterial({ color: 0x3d8fd1, roughness: 0.85, emissive: 0x123a5c, transparent: true, opacity: 0.45, depthWrite: false });

const MARKERS = [LIT, SUSPECT, SUSPECT_ASIDE, POWERED, FORDS];

/** Draws every mesh in a colour that stands for its number. */
const NUMBERS = new ShaderMaterial({
  uniforms: { number: { value: new Vector3() } },
  vertexShader: 'void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: 'uniform vec3 number; void main() { gl_FragColor = vec4(number, 1.0); }',
  side: DoubleSide,
  blending: NoBlending,
});
const COUNTED = 300; // lines of the picture in which the visible parts are counted
const SOLID = 1; // the layer of what is counted

/** What is seen at some place. */
export interface Seen {
  point: Vector3;
  part: CarPart;
}

// The pistons of the running engine, by what their cylinder does, in order from when it fires.
// The same colours are in style.css.
const STROKES = [0xe4572e, 0x5f646b, 0x3d8fd1, 0xf0b93a].map((color) => new MeshStandardMaterial({ color, roughness: 0.8 }));
MARKERS.push(...STROKES);

export class CarScene {
  readonly camera = new PerspectiveCamera(45, 1, 0.02, 60);
  readonly groups: Group[] = [];
  /** What can be opened. */
  readonly openings: Opening[] = [];

  private readonly renderer: WebGLRenderer;
  private readonly scene = new Scene();
  private readonly raycaster = new Raycaster();
  private readonly pieces = new Map<CarPart, Piece>();
  private body: BodyLook = 'solid';
  private focus: Group | null = null;
  private onlyLit = false;
  private asNew = false;
  private lit: CarPart[] = [];
  private suspects: CarPart[] = [];
  /** The colours of the systems that are lit up. */
  private tints = new Map<CarPart, Material>();
  private readonly dyes = new Map<System, Material>();
  /** Where the parts are while the car is laid out: how far from their places in it, or null for what is hidden. */
  private places: Places | null = null;
  /** How far they are on their way there. */
  private arrived = 1;
  layout!: Apart;
  private readonly connections = new Connections();
  private byKey = new Map<string, Piece>();
  private readonly open = new Map<string, Move>();
  /** What has been taken off by itself: parts, and assemblies as a whole. */
  private readonly loose = new Map<CarPart | Assembly, Move>();
  private looseHidden = false;
  /** Where each assembly goes when it comes off. */
  private readonly ways = new Map<Assembly, Vector3>();
  /** For finding out what can be seen, every mesh has a number. */
  private numbers = 0;
  private readonly numbered = new Map<number, { part: CarPart; mesh: Mesh }>();
  private readonly counter = new WebGLRenderTarget(1, 1);
  private readonly paints: { picture: { value: Texture }; url: string }[] = [];
  private motion: Models['motion'];
  private drive: Drive | null = null;
  /** Runs the timing belt, whose mesh bends as it goes round. */
  private runBelt: ((angle: number) => void) | null = null;
  /** What is out of line with a part. */
  private readonly crooked = new Map<CarPart, Crooked>();
  private crookedness = 1;
  /** Where each piece that is out of line goes, seen from where the models have it. */
  private displaced = new Map<Crooked, Matrix4>();
  /** What Ford built, over what is there now. `along` goes wherever that piece goes. */
  private readonly over = new Object3D();
  private doubles: { mesh: Mesh; rest: Matrix4; piece?: Crooked; along: boolean }[] = [];
  private fords: { url: string; parts: FordPart[]; model?: Object3D } | null = null;
  /** Degrees the crankshaft has turned, while the engine runs. */
  private angle: number | null = null;
  private readonly dome: Dome;
  private readonly surfaces: Surfaces;
  private readonly floor: Floor;
  private readonly still: Still;
  /** When something last moved or changed its look, while the shadows don't show that yet. */
  private changed: number | null = null;

  constructor(canvas: HTMLCanvasElement) {
    // Sharp screens hide the steps in the edges while something moves.
    this.renderer = new WebGLRenderer({ canvas, antialias: window.devicePixelRatio < 2 });
    this.raycaster.firstHitOnly = true;
    this.renderer.toneMapping = NeutralToneMapping;
    this.scene.background = new Color(BACKGROUND);
    this.dome = new Dome(this.renderer, this.scene);
    this.surfaces = new Surfaces(this.dome);
    for (const material of MARKERS) this.surfaces.light(material);
    this.floor = new Floor(this.renderer, this.dome);
    this.still = new Still(this.renderer);
    this.scene.add(this.camera, this.over, this.connections.group, this.floor.mesh);
  }

  /** `list` names the parts and the files with their models, which are all in `folder`. */
  async load(folder: string, list: string, onProgress: (loaded: number, total: number) => void) {
    const response = await fetch(`${folder}${list}`);
    if (!response.ok) throw new Error(`${folder}${list}: ${response.status}`);
    const { groups, parts, motion, drive, fords }: Models = await response.json();
    this.motion = motion;
    if (drive) this.drive = new Drive(drive);
    if (fords) this.fords = { url: `${folder}${fords.file}`, parts: fords.parts };
    const total = groups.reduce((sum, { bytes }) => sum + bytes, 0);
    const loaded = new Map<string, number>();
    [this.layout] = await Promise.all([
      Apart.load(`${folder}models/apart.json`),
      ...groups.map(async ({ id, title, file, paint }) => {
        const group: Group = { id, title, parts: [] };
        this.groups.push(group);
        const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(`${folder}${file}`, (event) => {
          loaded.set(id, event.loaded);
          onProgress([...loaded.values()].reduce((a, b) => a + b, 0), total);
        });
        gltf.scene.updateMatrixWorld(true);
        const entries = parts.filter((entry) => entry.group === id);
        const names = new Set(entries.map(({ node }) => node));
        const picture = { value: NO_PAINT };
        if (paint) this.paints.push({ picture, url: `${folder}${paint}` });
        for (const entry of entries) {
          const object = gltf.scene.getObjectByName(entry.node);
          if (object) this.addPiece(group, entry, object, names, picture);
        }
        this.scene.add(gltf.scene);
      }),
    ]);
    this.byKey = new Map([...this.pieces.values()].map((piece) => [keyOf(piece.part), piece]));
    this.findOpenings();
    this.findAssemblies();
    const belt = [...this.pieces.values()].find(({ part }) => motion?.nodes[part.node]?.move === 'belt');
    if (belt) this.runBelt = this.prepareBelt(belt.meshes[0].mesh.geometry);
    this.dress();
  }

  private prepareBelt({ attributes }: BufferGeometry): (angle: number) => void {
    const [position, normal] = [attributes.position, attributes.normal] as BufferAttribute[];
    const run = beltRunner({ motion: this.motion }, position.array.slice(), normal.array.slice());
    return (angle) => {
      run(angle, position.array as Float32Array, normal.array as Float32Array);
      position.needsUpdate = normal.needsUpdate = true;
    };
  }

  /** Loads what the photos show of the surfaces, one group after the other. */
  async loadPaint(onLoaded: () => void) {
    for (const { picture, url } of this.paints) {
      const paint = await new TextureLoader().loadAsync(url);
      paint.flipY = false; // as the models count
      paint.colorSpace = SRGBColorSpace;
      paint.anisotropy = 8;
      picture.value = paint;
      this.still.restart();
      onLoaded();
    }
  }

  /** `names` are the nodes of all parts of the group. */
  private addPiece(group: Group, entry: PartEntry, object: Object3D, names: Set<string>, picture: { value: Texture }) {
    const part: CarPart = { ...entry, ball: ballAround(object) };
    const meshes: Piece['meshes'] = [];
    const collect = (child: Object3D) => {
      // Some parts hang on others, such as the mirror on the door. They are pieces of their own.
      if (child !== object && names.has(child.name)) return;
      const mesh = child as Mesh;
      if (mesh.isMesh) {
        const geometry = mesh.geometry as BufferGeometry;
        geometry.boundsTree ??= new MeshBVH(geometry);
        mesh.raycast = acceleratedRaycast;
        const material = mesh.material as MeshStandardMaterial;
        const color = entry.colors?.[material.name] ?? entry.color;
        const number = ++this.numbers;
        this.numbered.set(number, { part, mesh });
        mesh.onBeforeRender = (_renderer, _scene, _camera, _geometry, material) => {
          if (material !== NUMBERS) return;
          NUMBERS.uniforms.number.value.set((number & 255) / 255, ((number >> 8) & 255) / 255, ((number >> 16) & 255) / 255);
          NUMBERS.uniformsNeedUpdate = true;
        };
        meshes.push({ mesh, own: this.surfaces.make(material, finishOf(material.name), geometry.hasAttribute('uv') || color ? { picture, color } : undefined), first: this.firstLook(entry.node, material.name), rest: mesh.matrixWorld.clone() });
      }
      child.children.forEach(collect);
    };
    collect(object);
    this.pieces.set(part, {
      part,
      object,
      home: object.position.clone(),
      facing: object.quaternion.clone(),
      away: atLeast(new Vector3(...(entry.explode ?? [0, 0, 0])), FAR_ENOUGH[0]),
      laid: { shift: new Vector3(), scale: 1, grown: new Vector3() },
      before: { shift: new Vector3(), scale: 1, grown: new Vector3() },
      back: object.matrixWorld.clone().invert(),
      room: new Box3().setFromObject(object),
      meshes,
    });
    group.parts.push(part);
  }

  /** Finds what moves when something is opened. */
  private findOpenings() {
    const pieces = [...this.pieces.values()];
    // The hinge of a part in the model file, and what it opens with, such as the hood's rod with the hood
    const filed = new Map(pieces.flatMap((piece) => {
      const { hinge, with: other } = piece.object.userData as { hinge?: { point: number[]; axis: number[]; open: number }; with?: string };
      if (!hinge) return [];
      const line = `${hinge.point} ${hinge.axis}`;
      return [[piece, { line, other, hinge: { point: new Vector3(...hinge.point), axis: new Vector3(...hinge.axis).normalize(), open: degToRad(hinge.open) } }]] as const;
    }));
    for (const { id, name, es, like, path, partner, moves = [] } of OPENINGS) {
      let found = false;
      const line = like && [...filed].find(([{ part }]) => part.node === like)?.[1].line;
      for (const [piece, { line: own, other, hinge }] of filed) {
        if (!line || (other ? other !== like : own !== line)) continue;
        piece.swinging = { opening: id, hinge, path: other ? partner : path };
        found = true;
      }
      for (const { nodes, material, hinge } of moves) {
        for (const piece of pieces.filter(({ part }) => nodes.test(part.node))) {
          found = true;
          const pieces = piece.meshes.filter(({ own }) => !material || material.test(own.name));
          if (pieces.length === piece.meshes.length) {
            piece.swinging = { opening: id, hinge };
            continue;
          }
          const inPart = piece.object.matrixWorld.clone().invert();
          const own = { point: hinge.point.clone().applyMatrix4(inPart), axis: hinge.axis.clone().transformDirection(inPart), open: hinge.open };
          for (const mesh of pieces) mesh.swinging = { opening: id, hinge: own };
        }
      }
      if (found) this.openings.push({ id, name, es });
    }
  }

  private findAssemblies() {
    const pieces = [...this.pieces.values()];
    const holders = new Map(pieces.map((piece) => [piece.object, piece]));
    for (const piece of pieces) {
      const { part, object, swinging } = piece;
      piece.holder = holders.get(object.parent!);
      piece.assembly = ASSEMBLIES.find(
        ({ nodes, group, opensLike }) => (nodes.test(part.node) && (!group || group === part.group)) || (opensLike && swinging?.opening === opensLike),
      );
    }
    for (const assembly of ASSEMBLIES) {
      this.ways.set(assembly, atLeast(pieces.find(({ part }) => part.node === assembly.main)?.away ?? new Vector3(), FAR_ENOUGH[1]));
    }
  }

  private readonly firstLooks = new Map<Material, Material>();

  private firstLook(node: string, material: string): Material | null {
    const look = firstLook(node, material);
    if (look && !this.firstLooks.has(look)) this.firstLooks.set(look, this.surfaces.light(look));
    return look;
  }

  /** Puts something else into the picture. */
  add(object: Object3D) {
    this.scene.add(object);
  }

  // How it looks

  setBody(look: BodyLook) {
    this.body = look;
    this.dress();
  }

  /** Shows one group on its own, with the rest of the car as glass. */
  setFocus(group: Group | null) {
    this.focus = group;
    this.dress();
    this.arrange();
  }

  /** Whether to fade everything under the bodywork that is not lit up. */
  setOnlyLit(only: boolean) {
    this.onlyLit = only;
    this.dress();
  }

  /** Shows the bodywork in the colours that it had at first. */
  setAsNew(asNew: boolean) {
    this.asNew = asNew;
    for (const { meshes } of this.pieces.values()) for (const { mesh, first, rest } of meshes) if (first) prepareFirstLook(mesh, rest);
    this.dress();
  }

  /** Lights up parts, wherever they are hidden. */
  light(lit: CarPart[], suspects: CarPart[] = []) {
    this.lit = lit;
    this.suspects = suspects;
    this.dress();
    this.connect();
  }

  /** Lights up everything that belongs to these systems, each in its colour. */
  setSystems(systems: System[]) {
    const parts = systems.map((system) => ({ system, parts: [...this.pieces.keys()].filter(({ node }) => system.nodes.test(node)) }));
    // What is in several counts for the smallest, which says the most about it.
    parts.sort((one, other) => other.parts.length - one.parts.length);
    this.tints = new Map(parts.flatMap(({ system, parts }) => parts.map((part) => [part, this.dyeOf(system)] as const)));
    this.dress();
  }

  private dyeOf(system: System): Material {
    if (!this.dyes.has(system)) {
      const color = new Color(system.color);
      this.dyes.set(system, this.surfaces.light(new MeshStandardMaterial({ color, roughness: 0.6, emissive: color.clone().multiplyScalar(0.22) })));
    }
    return this.dyes.get(system)!;
  }

  private dress() {
    const hinting = new Set([...LANDMARKS, ...[...this.lit, ...this.suspects].map(({ group }) => group)]);
    for (const { part, object, meshes, assembly } of this.pieces.values()) {
      const powered = this.angle !== null && this.drive?.carries(part.node);
      const suspect = this.lit.length ? SUSPECT_ASIDE : SUSPECT;
      const special = this.lit.includes(part) ? LIT : this.suspects.includes(part) ? suspect : this.tints.get(part) ?? (powered ? POWERED : null);
      const bodywork = part.group === 'body';
      const foreign = this.focus !== null && this.focus.id !== part.group;
      const aside = foreign || (this.onlyLit && (this.focus !== null || !bodywork));
      // While the engine runs, what moves is seen through the parts that stand still.
      const still = this.angle !== null && !bodywork && !this.moves(part);
      const clear = aside ? HINT : still || (bodywork && this.body === 'glass') ? GLASS : null;
      const glass = !special && clear !== null;
      // Around a group on its own the bodywork is enough of a hint.
      const clutter = aside && !bodywork && (foreign || !hinting.has(part.group) || part.ball.radius < CLUTTER);
      const doubled = part.standIn && this.focus?.id !== part.group;
      const laidAside = this.looseHidden && (this.looseness(part) === 1 || this.looseness(assembly) === 1);
      const absent = this.places !== null && this.places(part) === null;
      object.visible = !doubled && !laidAside && !absent && (Boolean(special) || !((bodywork && this.body === 'off') || clutter));
      for (const piece of meshes) {
        piece.mesh.material = special ?? clear ?? ((this.asNew && piece.first) || piece.own);
        if (glass && !piece.edges) {
          piece.edges = new LineSegments(new EdgesGeometry(piece.mesh.geometry, 28), EDGES);
          piece.mesh.add(piece.edges);
        }
        if (!piece.edges) continue;
        const dense = this.onlyLit && piece.edges.geometry.getAttribute('position').count > DENSE;
        piece.edges.visible = glass && !dense;
        piece.edges.material = clear === HINT ? HINT_EDGES : this.onlyLit ? FAINT_EDGES : EDGES;
      }
    }
    this.floor.mesh.visible = !this.focus && this.onFloor;
    this.changed = performance.now();
  }

  // Straight or crooked

  /** Says which parts are out of line. From now on the car stands as it really does. */
  setPieces(pieces: Crooked[]) {
    const objects = new Set([...this.pieces.values()].map(({ object }) => object));
    for (const piece of pieces.filter(({ still }) => !still)) {
      for (const { part, object } of this.pieces.values()) {
        // What hangs on another part moves with that one.
        if (piece.nodes.includes(part.node) && !objects.has(object.parent!)) this.crooked.set(part, piece);
      }
    }
    this.setCrookedness(1);
  }

  /** 0 shows the car as it should be, 1 as it is, and more exaggerates the difference. */
  setCrookedness(amount: number) {
    this.crookedness = amount;
    this.displaced = new Map([...new Set(this.crooked.values())].map((piece) => {
      const moved = displacement(piece, amount);
      return [piece, piece.modelled === 'is' ? moved.multiply(displacement(piece, 1).invert()) : moved];
    }));
    this.arrange();
    this.placeDoubles();
  }

  /** Loads what Ford fitted where this car has something else, the first time that it is wanted. */
  async loadFords() {
    if (!this.fords || this.fords.model) return;
    const { scene } = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(this.fords.url);
    scene.updateMatrixWorld(true);
    this.fords.model = scene;
  }

  /** What Ford fitted in place of something that was changed. */
  fordsFor({ id }: Change): FordPart[] {
    return this.fords?.parts.filter(({ change }) => change === id) ?? [];
  }

  /** The same as it lies over the car, once it is loaded, with a ball around each part. */
  private fordModels(change: Change): { part: FordPart; object: Object3D; ball: Sphere }[] {
    return this.fordsFor(change).flatMap((part) => {
      const object = this.fords!.model?.getObjectByName(part.node);
      return object ? [{ part, object, ball: ballAround(object) }] : [];
    });
  }

  /**
   * Lays over the car, in blue, where pieces of it should be, and what Ford fitted in place of what was
   * changed. Returns the latter, with a ball around each part.
   */
  setFords(pieces: Crooked[], changes: Change[]): { part: FordPart; ball: Sphere; change: Change }[] {
    this.over.clear();
    this.doubles = [];
    const add = (geometry: BufferGeometry, rest: Matrix4, along: boolean, piece?: Crooked) => {
      const mesh = new Mesh(geometry, FORDS);
      mesh.matrixAutoUpdate = false;
      this.over.add(mesh);
      this.doubles.push({ mesh, rest, piece, along });
    };
    for (const piece of pieces) {
      for (const { part, meshes } of this.pieces.values()) {
        if (piece.still ? !piece.nodes.includes(part.node) : this.crooked.get(part) !== piece) continue;
        for (const { mesh, rest } of meshes) add(mesh.geometry, rest, false, piece);
      }
    }
    for (const change of changes) {
      const piece = this.partsNamed(change.nodes).map((part) => this.crooked.get(part)).find(Boolean);
      for (const { object } of this.fordModels(change)) {
        object.traverse((child) => {
          const mesh = child as Mesh;
          if (mesh.isMesh) add(mesh.geometry, mesh.matrixWorld, true, piece);
        });
      }
    }
    this.placeDoubles();
    return changes.flatMap((change) => this.fordModels(change).map(({ part, ball }) => ({ part, ball, change })));
  }

  private placeDoubles() {
    const amount = this.crookedness;
    for (const { mesh, rest, piece, along } of this.doubles) {
      mesh.matrix.copy(rest);
      if (piece && along) mesh.matrix.premultiply(this.displaced.get(piece)!);
      else if (piece?.still) mesh.matrix.premultiply(displacement(piece, amount).invert());
      else if (piece?.modelled === 'is') mesh.matrix.premultiply(displacement(piece, 1).invert());
      mesh.visible = !piece?.still || amount > 0; // or it would lie on the car itself
    }
    this.over.updateMatrixWorld(true);
  }

  partsNamed(nodes: string[]): CarPart[] {
    return [...this.pieces.keys()].filter(({ node }) => nodes.includes(node));
  }

  // Where the parts are

  /**
   * Lays the parts out somewhere else than in the car, or puts them back for null. They glide there,
   * unless it is `at once`. `onFloor` says that they lie above the floor and throw their shadows on it.
   */
  layOut(places: Places | null, { atOnce = false, onFloor = false } = {}) {
    this.places = places;
    this.onFloor = onFloor || places === null;
    for (const piece of this.pieces.values()) {
      const place = places?.(piece.part);
      // What was not to be seen before appears in its place.
      piece.before = place && !piece.object.visible ? laidOut(piece, place) : piece.laid;
    }
    this.arrived = atOnce ? 1 : 0;
    this.dress();
    this.arrange();
  }

  private onFloor = true;

  /** Opens something, or shuts it. */
  setOpen(id: string, open: boolean) {
    const move = this.open.get(id);
    if (move) move.goal = Number(open);
    else if (open) this.open.set(id, { now: 0, goal: 1 });
  }

  isOpen(id: string): boolean {
    return this.open.get(id)?.goal === 1;
  }

  /** What opens or shuts together with a part. */
  openingOf(part: CarPart): Opening | null {
    const { swinging, meshes } = this.pieces.get(part)!;
    const id = swinging?.opening ?? meshes.find((mesh) => mesh.swinging)?.swinging!.opening;
    return this.openings.find((opening) => opening.id === id) ?? null;
  }

  /**
   * What comes off first when one wants to take this part off: the assembly that it belongs to, or the
   * part itself, if it belongs to none or that is off already.
   */
  nextOff(part: CarPart): CarPart | Assembly {
    const { assembly } = this.pieces.get(part)!;
    return assembly && !this.isLoose(assembly) ? assembly : part;
  }

  isLoose(what: CarPart | Assembly): boolean {
    return this.loose.get(what)?.goal === 1;
  }

  /** Takes a part or an assembly off the car, or puts it back. */
  setLoose(what: CarPart | Assembly, loose: boolean) {
    const move = this.loose.get(what);
    if (move) move.goal = Number(loose);
    else if (loose) this.loose.set(what, { now: 0, goal: 1 });
  }

  /** Hides what has been taken off, to look at what is behind it. */
  hideLoose(hidden: boolean) {
    this.looseHidden = hidden;
    this.dress();
  }

  /** Moves what opens or comes off on by some seconds. Returns whether anything moved. */
  move(seconds: number): boolean {
    let moved = false;
    for (const moves of [this.open, this.loose] as Map<unknown, Move>[]) {
      for (const [what, move] of moves) {
        if (move.now === move.goal) continue;
        const step = seconds / (OPENINGS.find(({ id }) => id === what)?.seconds ?? SWING);
        move.now = move.goal > move.now ? Math.min(move.now + step, 1) : Math.max(move.now - step, 0);
        if (move.now === 0) moves.delete(what);
        moved = true;
      }
    }
    if (this.arrived < 1) {
      this.arrived = Math.min(this.arrived + seconds / GLIDE, 1);
      moved = true;
    }
    if (moved) {
      if (this.looseHidden) this.dress();
      this.arrange();
    }
    return moved;
  }

  /** How far a part is on its way to where it lies when it is off, with its assembly or by itself. */
  private looseness(what: CarPart | Assembly | undefined): number {
    return what ? MathUtils.smoothstep(this.loose.get(what)?.now ?? 0, 0, 1) : 0;
  }

  private turned({ opening, hinge, path }: Swinging): Quaternion {
    const moment = this.open.get(opening)?.now ?? 0;
    return new Quaternion().setFromAxisAngle(hinge.axis, hinge.open * (path ? path(moment) : MathUtils.smoothstep(moment, 0, 1)));
  }

  /** Whether there is an engine that can run. */
  get canRun(): boolean {
    return this.motion !== undefined;
  }

  /** How often the engine turns for one turn of the propeller shaft and of the wheels. Null in neutral. */
  get ratios(): Drive['ratios'] {
    return this.drive?.ratios ?? null;
  }

  setGear(gear: Gear) {
    if (!this.drive) return;
    this.drive.gear = gear;
    this.dress();
    this.arrange();
  }

  /** Turns the crankshaft to an angle, in degrees, and everything that it drives. Null stops the engine. */
  setAngle(angle: number | null) {
    const switched = (angle === null) !== (this.angle === null);
    this.angle = angle;
    if (switched) this.dress();
    this.arrange();
    this.runBelt?.(angle ?? 0);
    if (angle !== null) this.colorPistons(angle);
  }

  private colorPistons(angle: number) {
    if (this.focus && this.focus.id !== 'engine') return;
    const { nodes, fires_at } = this.motion!;
    for (const { part, meshes } of this.pieces.values()) {
      if (part.id !== 'piston' || this.lit.includes(part)) continue;
      const stroke = Math.floor((((angle - fires_at[nodes[part.node].cylinder!]) % 720) + 720) % 720 / 180);
      for (const { mesh } of meshes) mesh.material = STROKES[stroke];
    }
  }

  /** Whether a part belongs to what the engine moves, itself included. */
  private moves({ group, node }: CarPart): boolean {
    if (group === 'engine') return this.motion !== undefined && node in this.motion.nodes;
    return this.drive?.moves(node) ?? false;
  }

  /** Where a spot on a part has gone from its place in the car. */
  private carried({ object, back }: Piece, [x, y, z]: [number, number, number]): Vector3 {
    return new Vector3(x, y, z).applyMatrix4(back).applyMatrix4(object.matrixWorld);
  }

  private pointed: CarPart | null = null;

  /** The mouse is over this part. Returns whether that is new. */
  point(part: CarPart | null): boolean {
    if (part === this.pointed) return false;
    this.pointed = part;
    this.connect();
    return true;
  }

  /** Draws lines from the chosen part to those that it belongs to, and to all that came off the car by hand. */
  private connect() {
    const links = this.places || this.loose.size ? this.layout.links : [];
    this.connections.show(links.flatMap(({ parts, at }): Connection[] => {
      const [one, other] = parts.map((key) => this.byKey.get(key));
      if (!one?.object.visible || !other?.object.visible) return [];
      const chosen = [...this.lit, this.pointed].some((part) => part === one.part || part === other.part);
      if (!chosen && !this.loose.size) return [];
      return [{ from: this.carried(one, at), to: this.carried(other, at), kind: chosen ? 'chosen' : 'part' }];
    }));
  }

  get parts(): CarPart[] {
    return [...this.pieces.keys()];
  }

  /** The room that some parts take when they are laid out like this. */
  roomFor(parts: CarPart[], places: Places): Box3 {
    const room = new Box3();
    for (const part of parts) {
      const place = places(part);
      if (!place) continue;
      const { shift, scale = 1, about = NOWHERE.shift } = place;
      const { min, max } = this.pieces.get(part)!.room;
      const moved = (corner: Vector3) => corner.clone().sub(about).multiplyScalar(scale).add(about).add(shift);
      room.union(new Box3(moved(min), moved(max)));
    }
    return room;
  }

  /** What a part is connected with, the most important first. */
  connectedTo(part: CarPart): CarPart[] {
    const key = keyOf(part);
    const others = this.layout.links.filter(({ parts }) => parts.includes(key)).map(({ parts }) => this.byKey.get(parts[0] === key ? parts[1] : parts[0])?.part);
    return [...new Set(others.filter((other) => other !== undefined))];
  }

  private arrange() {
    const turn = new Quaternion();
    const way = easeInOut(this.arrived);
    for (const piece of this.pieces.values()) {
      const { before } = piece;
      const goal = laidOut(piece, this.places?.(piece.part) ?? NOWHERE);
      piece.laid = {
        shift: goal.shift.lerpVectors(before.shift, goal.shift, way),
        scale: MathUtils.lerp(before.scale, goal.scale, way),
        grown: goal.grown.lerpVectors(before.grown, goal.grown, way),
      };
    }
    for (const group of this.groups) {
      for (const part of group.parts) {
        const piece = this.pieces.get(part)!;
        const { object, home, facing, away, laid, swinging, assembly, holder, meshes } = piece;
        object.position.copy(home);
        object.quaternion.copy(facing);
        object.scale.setScalar(1);
        if (this.moves(part)) {
          const angle = this.angle ?? 0;
          if (part.group === 'engine') {
            const now = place({ motion: this.motion }, part.node, { translation: home.toArray(), rotation: facing.toArray() }, angle);
            object.position.fromArray(now.translation);
            object.quaternion.fromArray(now.rotation);
            object.scale.fromArray(now.scale);
          } else if (this.angle !== null) this.drive!.place(part.node, object, angle / 360);
        }
        if (swinging) {
          turn.copy(this.turned(swinging));
          object.quaternion.copy(turn).multiply(facing);
          object.position.sub(swinging.hinge.point).applyQuaternion(turn).add(swinging.hinge.point);
        }
        for (const { mesh, swinging } of meshes) {
          if (!swinging) continue;
          mesh.quaternion.copy(this.turned(swinging));
          mesh.position.copy(swinging.hinge.point).applyQuaternion(mesh.quaternion).negate().add(swinging.hinge.point);
        }
        const crooked = this.displaced.get(this.crooked.get(part)!);
        if (crooked) {
          object.position.applyMatrix4(crooked);
          object.quaternion.premultiply(turn.setFromRotationMatrix(crooked));
        }
        object.position.add(laid.shift).addScaledVector(away, this.looseness(part));
        // What hangs on another part goes along with that one, and grows with it.
        if (holder) {
          object.position.sub(holder.laid.shift);
          continue;
        }
        object.position.add(laid.grown);
        object.scale.multiplyScalar(laid.scale);
        if (assembly && this.loose.has(assembly)) object.position.addScaledVector(this.ways.get(assembly)!, this.looseness(assembly));
      }
    }
    this.scene.updateMatrixWorld();
    this.connect();
    // The running engine keeps the shadows that it had when it started.
    if (this.angle === null) this.changed = performance.now();
  }

  /** Where a part is now, which depends on how far the car is taken apart. */
  ballOf(part: CarPart): Sphere {
    return ballAround(this.pieces.get(part)!.object);
  }

  // Seeing and pointing

  resize(width: number, height: number) {
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setSize(width, height, false);
  }

  /**
   * Draws the car. `moved` says whether anything has changed since the last time, `seen` is a ball around
   * what is in view. Returns whether to go on although nothing changes, because the picture is still
   * getting better.
   */
  render(moved: boolean, seen: Sphere): boolean {
    if (this.changed !== null && performance.now() - this.changed > SETTLED) {
      this.changed = null;
      this.dome.renew(...this.shown());
    }
    if (!moved && this.changed === null) this.dome.lookAt(seen);
    const lit = this.dome.update();
    if (moved || lit) {
      const { elements } = this.camera.matrixWorld; // its third column points back at the viewer
      this.dome.follow(Math.atan2(elements[8], elements[10]), Math.asin(clamp(elements[9], -1, 1)));
      this.floor.update();
      this.still.sketch(this.scene, this.camera);
      return true;
    }
    if (this.changed !== null) return true;
    return this.still.draw(this.scene, this.camera, (turn) => {
      this.dome.uniforms.domeTurn.value = turn;
      if (!turn) return;
      this.dome.wander(turn);
      this.floor.update();
    });
  }

  /** What throws shadows now, and a ball around it. */
  private shown(): [Sphere, Mesh[]] {
    const box = new Box3();
    const meshes: Mesh[] = [];
    for (const { object, meshes: own } of this.pieces.values()) {
      if (!object.visible) continue;
      for (const { mesh } of own) {
        if ((mesh.material as Material).transparent) continue;
        meshes.push(mesh);
        box.expandByObject(mesh);
      }
    }
    return [box.getBoundingSphere(new Sphere()), meshes];
  }

  /** Which parts can be seen now, how much of the picture each takes, and a spot of each that nothing hides. */
  inView(): { part: CarPart; share: number; spot: Vector3 }[] {
    const { renderer, scene, camera, counter } = this;
    const { clientWidth, clientHeight } = renderer.domElement;
    const [width, height] = [Math.round((COUNTED * clientWidth) / clientHeight), COUNTED];
    counter.setSize(width, height);
    for (const { meshes } of this.pieces.values()) {
      for (const { mesh } of meshes) mesh.layers.set((mesh.material as Material).transparent ? 0 : SOLID);
    }
    const { background } = scene;
    Object.assign(scene, { background: null, overrideMaterial: NUMBERS });
    camera.layers.set(SOLID);
    renderer.setRenderTarget(counter);
    renderer.setClearColor(0x000000, 0);
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
    camera.layers.set(0);
    Object.assign(scene, { background, overrideMaterial: null });
    for (const { meshes } of this.pieces.values()) for (const { mesh } of meshes) mesh.layers.set(0);
    const pixels = new Uint8Array(width * height * 4);
    renderer.readRenderTargetPixels(counter, 0, 0, width, height, pixels);

    // How many pixels show each part, and around where
    const seen = new Map<CarPart, { count: number; x: number; y: number; best: number; at: [number, number]; mesh: Mesh }>();
    const each = (look: (part: CarPart, mesh: Mesh, x: number, y: number) => void) => {
      for (let i = 0; i < width * height; i++) {
        const found = this.numbered.get(pixels[i * 4] | (pixels[i * 4 + 1] << 8) | (pixels[i * 4 + 2] << 16));
        if (found) look(found.part, found.mesh, i % width, Math.floor(i / width));
      }
    };
    each((part, mesh, x, y) => {
      const now = seen.get(part) ?? { count: 0, x: 0, y: 0, best: Infinity, at: [0, 0], mesh };
      seen.set(part, Object.assign(now, { count: now.count + 1, x: now.x + x, y: now.y + y }));
    });
    each((part, mesh, x, y) => {
      const now = seen.get(part)!;
      const far = Math.hypot(x - now.x / now.count, y - now.y / now.count);
      if (far < now.best) Object.assign(now, { best: far, at: [x, y], mesh });
    });
    return [...seen].flatMap(([part, { count, at: [x, y], mesh }]) => {
      this.raycaster.setFromCamera(new Vector2(((x + 0.5) / width) * 2 - 1, ((y + 0.5) / height) * 2 - 1), camera);
      const [hit] = this.raycaster.intersectObject(mesh, false);
      return hit ? [{ part, share: count / (width * height), spot: hit.point }] : [];
    });
  }

  /** Whether anything hides a part from someone at this place. */
  isInSight(part: CarPart, eye: Vector3): boolean {
    const { center, radius } = this.ballOf(part);
    this.raycaster.set(eye, center.clone().sub(eye).normalize());
    const seen = this.firstSeen();
    return !seen || seen.part === part || seen.point.distanceTo(eye) > center.distanceTo(eye) - radius;
  }

  /** The spot on the floor under a window position. Null above the horizon. */
  floorAt(x: number, y: number): Vector3 | null {
    this.aim(x, y);
    return this.raycaster.ray.intersectPlane(FLOOR, new Vector3());
  }

  /** What is seen at a window position. Looks through glass. */
  pick(x: number, y: number): Seen | null {
    this.aim(x, y);
    return this.firstSeen();
  }

  private aim(x: number, y: number) {
    const { clientWidth, clientHeight } = this.renderer.domElement;
    this.raycaster.setFromCamera(new Vector2((x / clientWidth) * 2 - 1, 1 - (y / clientHeight) * 2), this.camera);
  }

  pickAlong(origin: Vector3, direction: Vector3): Vector3 | null {
    this.raycaster.set(origin, direction);
    return this.firstSeen()?.point ?? null;
  }

  private firstSeen(): Seen | null {
    let closest: { hit: Intersection; part: CarPart } | null = null;
    for (const { part, object, meshes } of this.pieces.values()) {
      if (!object.visible) continue;
      for (const { mesh } of meshes) {
        if (mesh.material === GLASS || mesh.material === HINT) continue;
        const [hit] = this.raycaster.intersectObject(mesh, false);
        if (hit && (!closest || hit.distance < closest.hit.distance)) closest = { hit, part };
      }
    }
    return closest && { point: closest.hit.point, part: closest.part };
  }
}

function laidOut({ home }: Piece, { shift, scale = 1, about = home }: Place): Laid {
  return { shift: shift.clone(), scale, grown: home.clone().sub(about).multiplyScalar(scale - 1) };
}

/** Moves a piece from where it should be to where it is, by so much of the way. */
function displacement({ pivot, turn, shift }: Crooked, amount: number): Matrix4 {
  const axis = new Vector3(...turn);
  const angle = degToRad(axis.length() * amount);
  const middle = new Vector3(...pivot);
  const there = new Vector3(...shift).multiplyScalar(amount).add(middle);
  return new Matrix4()
    .makeTranslation(there)
    .multiply(new Matrix4().makeRotationAxis(axis.normalize(), angle))
    .multiply(new Matrix4().makeTranslation(middle.negate()));
}

/** The same way, but not shorter than so many metres. Up, if there is no way. */
function atLeast(way: Vector3, far: number): Vector3 {
  return way.length() ? way.clone().setLength(Math.max(way.length(), far)) : new Vector3(0, far, 0);
}

function ballAround(object: Object3D): Sphere {
  return new Box3().setFromObject(object).getBoundingSphere(new Sphere());
}
