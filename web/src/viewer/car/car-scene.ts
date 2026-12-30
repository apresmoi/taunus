// The whole car as separate parts, which can be lit up, looked through and moved apart. The models
// are described in cars/<id>/models/FORMAT.md and put together by tools/models.py.

import { Box3, type BufferGeometry, Color, MathUtils, Matrix4, Mesh, Object3D, PerspectiveCamera, Plane, Quaternion, Ray, Raycaster, Scene, Sphere, Vector2, Vector3, Vector4, type WebGLRenderer } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import type { Road } from '../../sim/car';
import type { Bent, Hit } from '../../sim/wreck';
import { halfTrack, wheelbase } from '../../sim/cars';
import type { Sight as Moment } from '../../sim/sight';
import { beltRunner } from './motion.mjs';
import type { Change, Piece as Crooked } from '../../data/alignment';
import { loadJson, loadNamed } from '../../data/json';
import type { Trim } from '../../data/family';
import { type Borrowed, borrows } from '../../data/parts';
import { easeInOut } from '../camera/flying';
import { beforeRust, finishOf } from '../look/finishes';
import { Floor } from '../look/floor';
import { evenly } from '../look/lamps';
import { Light } from '../look/light';
import { Outdoors, outdoorUniforms } from '../look/outdoors';
import { SAWN, Sections } from '../look/sections';
import { lay, type LayingOptions } from '../look/laying';
import { type Arches, KINDS, type PhotoSkin, Skin } from '../look/skin';
import { asNew, type Extra, type Look, lookOf, PLAIN } from '../look/surface';
import { Apart, keyOf } from './apart';
import { ASSEMBLIES, type Assembly } from './assemblies';
import { isInCabin } from './cabin';
import { type Connection, Connections } from './connections';
import { Crowd } from './crowd';
import { Breakage } from './breakage';
import { Shards } from './shards';
import { Mounts, wheelOf, yields } from './crush';
import { DAMAGE } from '../look/folds';
import { Drive, type DriveFile, type Gear, type Ratios } from './drive';
import { inView } from './in-view';
import { EDGES, makeFords, MARKERS, VEILS } from './markers';
import { type Hinge, type Opening, OPENINGS, type Path } from './openings';
import type { Shot } from './match';
import { type Paint, Paintwork, type Zone } from './paintwork';
import { Trimwork } from './trimwork';
import type { Photos } from './photos';
import { type Batch, FAR, FIRST, LATER, MID, type NodeEntry, Pack, type Shape, type Share, type Shelf } from './pack';
import { Rays } from './rays';
import { GLASS_OF, type Hanging, Seat } from './seat';
import type { Stage } from './stage';
import type { System } from './systems';
import { flex, jointOf } from './joints';
import { type EngineMotion, type Lamp, LAMPS, type NeedleMove, WHEELS, Works } from './works';
import type { World } from '../world/world';

const { clamp, degToRad } = MathUtils;

const BACKGROUND = 0x9aa0a6; // light enough for a black car
const SWING = 0.7; // seconds for something to open, or to come off
const GLIDE = 1; // seconds for the parts to go where they are laid out
const FAR_ENOUGH = [0.15, 0.3]; // metres that a part, or an assembly, moves at least when it comes off
const LINES = 300; // of the small picture that tells which parts are in view
/** The name of the car as it stands, among the versions of its body that Ford sold. */
const OWN = 'own';
const PHONE = window.matchMedia('(pointer: coarse)').matches;

interface Models {
  /** `paint` is the picture of what photos show of a group's surfaces. */
  groups: { id: string; title: string; paint?: string }[];
  parts: PartEntry[];
  /** How the engine runs: that entry of cars/<id>/models/engine/engine.json. */
  motion?: EngineMotion;
  /** How everything behind it turns, and the wheels. */
  drive?: DriveFile;
  /** The same for versions with another gearbox. */
  drives?: { versions: string[]; drive: DriveFile }[];
  /** What Ford fitted where this car has something else. `change` is what was changed, as in alignment.ts. */
  fords?: { file: string; parts: FordPart[] };
  /** Another car that it shares parts with, and patterns for group/part that tell which of them. */
  base?: Borrowed & { versions: Record<string, string[]>; looks: VersionLook[] };
  /** The cabins that Ford fitted to the versions of this car, which has its own things in there. They are in a folder of their own. */
  sold?: { folder: string; looks: VersionLook[] };
  /** Painted bands and panels that some versions of it have. */
  stripes?: Zone[];
}

/** How some versions have a part that they share with others: `parts` is a pattern for group/part. */
interface VersionLook {
  versions: string[];
  parts: string;
  material: string;
  finish?: string;
  color?: string;
  /** They have the part without what is of this material. */
  gone?: true;
}

/** From which of many directions each part of the shut car can be seen, as bits in base 16, from tools/sight.py. */
interface Sight {
  ways: number;
  parts: Record<string, string>;
}

/** Something that Ford fitted, and what its size and place rest on. */
export interface FordPart {
  node: string;
  name: string;
  /** In the other language. */
  other: string;
  change: string;
  exact: string;
  source: string;
}

interface PartEntry {
  node: string;
  group: string;
  id: string;
  name: string;
  /** In the other language. */
  other: string;
  catalogue?: { page: number; fig: string }[];
  exact?: string;
  source?: string;
  explode?: [number, number, number];
  step?: number;
  /** What colour it has in the photos, or each of its materials if it has several. */
  color?: string;
  colors?: Record<string, string>;
  /** The part of the measured car that it stands in for, where its name doesn't tell that. */
  like?: string;
  /** Whether the photos are not shown on it. */
  plain?: boolean;
  /** For its materials, or for all of them under a star, another finish or colour, or no photos on them, from cars/<id>/paint/looks.json. */
  looks?: Record<string, { finish?: string; color?: string; bare?: boolean; indoors?: boolean }>;
  /** Shown only with its group on its own. Another group has the part in full. */
  standIn?: boolean;
  /** Which versions of the car have it, if not all of them do. */
  versions?: string[];
  /** Metres to move something thin off what it lies on, or the two would show through each other. */
  lift?: [number, number, number];
  /** What moves by itself in it, such as the needles of the instruments: by the mark behind the @ of its material. */
  moves?: Record<string, NeedleMove>;
}

export interface CarPart extends PartEntry {
  /** The part of the measured car that it stands in for, if some version has another one: "gearbox-case" for "gearbox-case-four". Else its own name. */
  like: string;
  /** A ball around the part, when everything is in its place. */
  ball: Sphere;
}

export interface Group {
  id: string;
  title: string;
  parts: CarPart[];
}

/** How somebody's own car has aged, from 0 to 1, and whether its seats and door panels have covers of their own. */
export interface Owned {
  tired: number;
  dust: number;
  seats: boolean;
  doors: boolean;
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

/** What is of one part and one material: the smallest thing that is drawn. */
interface Patch {
  /** Its number in the crowd. */
  number: number;
  shape: Shape;
  damage: number;
  material: string;
  /** Which of the things in its part that move by themselves it is. */
  mark?: string;
  own: Look;
  /** How it is drawn now, if it is. */
  shown?: { pass: 'solid' | 'clear'; look: Look };
  /** How it looked when it left the factory: neither the photos nor the years tell anything about that. */
  fresh: Look;
  /** Some move within their part, such as the glass of a window: that hinge is in the part's frame. */
  swinging?: Swinging;
  /** Where it is in the resting car, where it is with what stands open or lies beside the car, and where it is now, while that runs. */
  rest: Matrix4;
  still: Matrix4;
  home: Matrix4;
}

interface Piece {
  part: CarPart;
  object: Object3D;
  /** What the model file says about it. */
  entry: NodeEntry;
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
  patches: Patch[];
  /** The same with those of everything that hangs on it. */
  family: Patch[];
  /** Whether it is to be seen, as far as that is up to itself. */
  shown: boolean;
}

const CLUTTER = 0.12; // radius in metres; mechanical parts below it are too small to be a hint
/** What can have another cover on somebody's own car. */
const SEATS = /^(front|rear)-(seat-(cushion|backrest)|headrest)(-|$)/;
const PANELS = /^((rear-)?door-trim|(rear-)?door-armrest|rear-side-trim)-/;
/** What hides the cabin as the roof does, though it isn't part of the bodywork. */
const LINING = 'headliner';
const LANDMARKS = ['engine', 'drivetrain']; // groups that always show where in the car something is
const NOWHERE: Place = { shift: new Vector3() };
const FLOOR = new Plane(new Vector3(0, 1, 0));
const DENSE = 6000; // ends of edges; more of them, such as those of cooling fins, would only be a dark patch

/** What to show of the running car, by patterns for group/part. Everything else is away. */
export interface Opened {
  /** Castings and covers that a plane cuts open, what is shown whole, what is as clear as glass, and what is only a hint of where all this is. */
  cut: RegExp;
  whole: RegExp;
  glass: RegExp;
  faint?: RegExp;
  /** The plane, by a spot on it. What lies on the side that it faces is away. */
  plane: { facing: Vector3; at: Vector3 };
  /** Whether what carries the engine's power in this gear is lit up. */
  power?: boolean;
}

/** What is seen at some place. */
export interface Seen {
  point: Vector3;
  /** The way out of the surface there. */
  facing: Vector3;
  part: CarPart;
}

export class CarScene {
  readonly camera = new PerspectiveCamera(45, 1, 0.02, 60);
  readonly groups: Group[] = [];
  /** What can be opened. */
  readonly openings: Opening[] = [];

  private readonly renderer: WebGLRenderer;
  private readonly scene = new Scene();
  /** What of the shapes it has taken, to give back. */
  private readonly taken: { shelf: Shelf; level: number; share: Share }[] = [];
  /** The frames of all parts. Only their places count: the crowd draws them. */
  private readonly car = new Object3D();
  private readonly raycaster = new Raycaster();
  private readonly pieces = new Map<CarPart, Piece>();
  private readonly patches: Patch[] = [];
  private readonly partOf = new Map<Patch, CarPart>();
  private pack!: Pack;
  private crowd!: Crowd;
  /** The coarsest shapes are exact enough for clicks. */
  private readonly rays = new Rays((number) => this.crowd.batchOf(FAR, number), (number) => this.patches[number].shape, (number) => this.patches[number].home);
  private body: BodyLook = 'solid';
  private focus: Group | null = null;
  private onlyLit = false;
  private readonly paintwork = new Paintwork();
  /** The upholstery of a version, and its veneers. */
  private readonly trimwork = new Trimwork(PHONE ? 256 : 512);
  private versionLooks: VersionLook[] = [];
  /** What the version that is shown has otherwise than the models say, by the number of the piece. */
  private readonly otherwise = new Map<Patch, Look>();
  /** And what it doesn't have of its parts. */
  private readonly without = new Set<Patch>();
  /** What lies over the paint of somebody's own car. */
  readonly skin = new Skin();
  private owned: Owned | null = null;
  private stripes: Zone[] = [];
  /** Which version of the car is shown, if there are several, and which one's seats it has. */
  private version: string | null = null;
  private seats: string | null = null;
  private lit: CarPart[] = [];
  private suspects: CarPart[] = [];
  /** The colours of the systems that are lit up. */
  private tints = new Map<CarPart, Look>();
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
  /** How the engine runs. */
  motion: Models['motion'];
  private drive: Drive | null = null;
  /** That of the measured car, and those of versions with another gearbox. */
  private drives: { versions: string[] | null; drive: Drive }[] = [];
  /** Runs the timing belt, whose mesh bends as it goes round. */
  private runBelt: ((angle: number) => void) | null = null;
  /** What is out of line with a part. */
  private readonly crooked = new Map<CarPart, Crooked>();
  private crookedness = 0;
  /** Where each piece that is out of line goes, seen from where the models have it. */
  private displaced = new Map<Crooked, Matrix4>();
  /** What Ford built, over what is there now. `along` goes wherever that piece goes. */
  private readonly over = new Object3D();
  private readonly fordsLook = makeFords();
  private doubles: { mesh: Mesh; rest: Matrix4; piece?: Crooked; along: boolean }[] = [];
  private fords: { url: string; parts: FordPart[]; model?: Object3D } | null = null;
  /** Moves what turns and slides while the car runs, and what there is to be seen of that now. */
  private works: Works | null = null;
  private moment: Moment | null = null;
  /** The pieces that it moves. */
  private moving: { piece: Piece; way: Matrix4; patches: Patch[]; wheel: number }[] = [];
  /** Move what is within a piece, and bend the tyres, for a moment or back to rest. */
  private readonly joints: ((moment: Moment | null) => void)[] = [];
  private readonly tyres: ((moment: Moment | null) => void)[] = [];
  /** The ground under each wheel, as the car sees it. */
  private readonly under = WHEELS.map(() => FLOOR.clone());
  /** How one looks into what runs, if one does. */
  private opened: Opened | null = null;
  /** The plane that cuts castings open: which way it looks, and how far along that it is. Everything lies before the first one. */
  readonly cut = { value: new Vector4(0, 0, 0, 1) };
  private sections!: Sections;
  /** The ground under the wheels, seen from the car: the body rises, leans and nods on its springs. */
  readonly ground = new Object3D();
  /** Carries the camera, beside or behind the car. */
  readonly rig = new Object3D();
  private outside: World | null = null;
  private outdoors: Outdoors | null = null;
  private readonly outdoorLight = outdoorUniforms();
  private seat: Seat | null = null;
  /** What is put in here rocks with the engine in its mounts. */
  readonly onEngine = new Object3D();
  private daylight!: Light;
  private floor!: Floor;
  private readonly eye = { value: new Vector3() };
  /** Whether that is in the cabin: then one looks out through the glass, and is used to the dark. */
  private readonly sitsInside = { value: 0 };
  private photos!: Photos;
  /** Whether something has moved or changed its look since the light was last worked out. */
  private changed = true;
  /** What is loaded or on its way, by the level of detail and the share of it. */
  private readonly loads = new Map<string, Promise<void>>();
  /** Ends whatever is still loading. */
  private readonly lifetime = new AbortController();

  constructor(private readonly stage: Stage) {
    this.renderer = stage.renderer;
    this.scene.background = new Color(BACKGROUND);
    this.scene.matrixWorldAutoUpdate = false;
    this.ground.matrixAutoUpdate = this.rig.matrixAutoUpdate = false;
    this.ground.add(this.rig);
    this.rig.add(this.camera);
    this.onEngine.matrixAutoUpdate = false;
    this.scene.add(this.ground, this.onEngine, this.over, this.connections.group);
  }

  /**
   * `folder` has the files of the car, and `list` is the one among them that names its parts. The files with their
   * shapes are beside that, and so are the parts diagrams if it has any. `asSold` also loads the cabins that Ford fitted
   * to its versions, if they are apart. `onProgress` gets a share from 0 to 1. After this one can see the car from outside.
   * All that is under the bodywork comes next, and what is finer once somebody goes closer.
   */
  async load(folder: string, list: string, { hasPlans, asSold }: { hasPlans: boolean; asSold: boolean }, onProgress: (share: number) => void, signal: AbortSignal) {
    const { lamps, reliefs } = this.stage;
    const beside = `${folder}${list.slice(0, list.lastIndexOf('/') + 1)}`;
    const own = await loadNamed<Models>(`${folder}${list}`);
    const { base } = own;
    const sold = asSold ? own.sold : undefined;
    // What it shares with another car comes from there, by the same address as when that one is shown.
    const theirs = folder.replace(/[^/]+\/$/, `${base?.car}/models/`);
    const isLent = base ? borrows(base) : () => false;
    const shared = ({ group, name }: NodeEntry) => isLent(group, name);
    const [pack, layout, other, sight, cabins] = await Promise.all([
      Pack.open([{ folder: beside }, ...(base ? [{ folder: theirs, keep: shared }] : []), ...(sold ? [{ folder: `${folder}${sold.folder}` }] : [])]),
      hasPlans ? Apart.load(`${beside}apart.json`) : Apart.none(),
      base ? loadNamed<Models>(`${theirs}models.json`) : null,
      loadJson<Sight>(`${beside}sight.json`),
      sold ? loadNamed<Pick<Models, 'parts' | 'drives'>>(`${folder}${sold.folder}models.json`) : null,
    ]);
    signal.throwIfAborted();
    const { motion, drive } = other ?? own;
    Object.assign(this, { motion, pack, layout, stripes: own.stripes ?? [], versionLooks: (base ?? sold)?.looks ?? [] });
    this.drives = [...((cabins ?? own).drives ?? []).map((one) => ({ versions: one.versions, drive: new Drive(one.drive) })), ...(drive ? [{ versions: null, drive: new Drive(drive) }] : [])];
    this.drive = this.drives.find(({ versions }) => !versions)?.drive ?? null;
    if (own.fords) this.fords = { url: `${folder}${own.fords.file}`, parts: own.fords.parts };
    this.trimwork.cloths.onMore = this.tellFiner;
    this.photos = this.stage.photosIn(own.groups.flatMap(({ paint }) => (paint ? [`${folder}${paint}`] : [])), this.lifetime.signal);
    this.crowd = new Crowd(() => this.daylight, {
      shapes: pack.pieces.map(({ shape }) => shape),
      errors: pack.errors,
      shadeError: pack.shadeError,
      uniforms: { contacts: this.breakage.contacts, crashClock: this.breakage.clock, ...lamps.uniforms, ...reliefs.uniforms, ...this.photos.uniforms, ...this.paintwork.uniforms, ...this.skin.uniforms, ...this.trimwork.cloths.uniforms, ...this.outdoorLight, sitsInside: this.sitsInside, eye: this.eye, cut: this.cut },
    });
    this.shards = new Shards(this.outdoorLight, this.crowd.rows.bend);
    this.scene.add(this.shards.mesh);
    this.seat = new Seat(this.renderer, this.scene, this.crowd, this.outdoorLight);
    this.daylight = new Light(this.renderer, this.crowd.rows, this.cut, PHONE ? 1 : 2);
    this.floor = new Floor(this.daylight);
    this.sections = new Sections(this.crowd.rows, this.cut, { ...lamps.uniforms, eye: this.eye });
    this.scene.add(this.sections.mesh);
    this.ground.add(this.floor.mesh);
    const ownGroups = new Set(own.groups.map(({ id }) => id));
    // Not every version has all that the other car lends.
    const lent = (other?.parts ?? []).filter(({ group, node }) => isLent(group, node)).map((part) => ({ ...part, versions: base!.versions[`${part.group}/${part.node}`] }));
    const entries = [...own.parts, ...lent, ...(cabins?.parts ?? [])];
    this.addParts([...own.groups, ...(other?.groups ?? []).filter(({ id }) => !ownGroups.has(id))], entries, other?.parts ?? entries);
    this.crowd.setSight(Array.from({ length: sight.ways }, (_, i) => evenly(i, sight.ways)), this.patches.map((patch) => {
      const part = this.partOf.get(patch);
      const seen = part && sight.parts[keyOf(part)];
      return seen === undefined ? null : numbersIn(seen);
    }));
    this.findOpenings();
    this.findAssemblies();
    this.findWorks();
    const loaded = pack.shelves.map(() => 0);
    const all = pack.shelves.reduce((sum, { about }) => sum + about.levels[FAR].files[FIRST].size, 0);
    await this.loadShare(FAR, FIRST, (shelf, bytes) => {
      loaded[shelf] = bytes;
      onProgress(loaded.reduce((sum, one) => sum + one, 0) / all);
    });
    signal.throwIfAborted();
    this.arrange();
    this.dress();
    this.loadShare(FAR, LATER).catch(ignore);
  }

  /** Called when there is more to be seen of it, or finer. */
  onFiner: () => void = () => {};
  private readonly tellFiner = () => this.onFiner();

  /** Loads what is seen at once of the car at a level, or the rest of it, one time. */
  private loadShare(level: number, share: Share, onProgress: (shelf: number, loaded: number) => void = () => {}): Promise<void> {
    const key = `${level} ${share}`;
    let load = this.loads.get(key);
    if (!load) {
      const { pack, stage, taken, lifetime: { signal } } = this;
      load = Promise.all(pack.shelves.map(async (shelf, i) => {
        const batch = await stage.store.take(shelf, level, share, (loaded) => onProgress(i, loaded));
        if (signal.aborted) return stage.store.giveBack(shelf, level, share);
        taken.push({ shelf, level, share });
        this.takeIn(batch, shelf);
      })).then(() => {});
      load.catch(() => this.loads.delete(key));
      this.loads.set(key, load);
    }
    return load;
  }

  /** Puts a batch into the picture. */
  private takeIn(batch: Batch, { start }: Shelf) {
    this.scene.add(...this.crowd.add(batch, start));
    this.changed = true;
    this.onFiner();
  }

  /** Makes a frame for each node, and puts together what the list says about its part with how that looks. `measured` are the parts of the measured car. */
  private addParts(groups: Models['groups'], entries: PartEntry[], measured: PartEntry[]) {
    const { nodes, pieces } = this.pack;
    const objects = nodes.map(({ at = [0, 0, 0], turn = [0, 0, 0, 1], size = [1, 1, 1] }) => {
      const object = new Object3D();
      object.position.set(...at);
      object.quaternion.set(...turn);
      object.scale.set(...size);
      return object;
    });
    nodes.forEach(({ parent }, i) => (parent === undefined ? this.car : objects[parent]).add(objects[i]));
    const described = new Map(entries.map((entry) => [keyOf(entry), entry]));
    nodes.forEach(({ group, name }, i) => objects[i].position.add(new Vector3(...(described.get(keyOf({ group, node: name }))?.lift ?? [0, 0, 0]))));
    this.car.updateMatrixWorld(true);

    // Only the measured car's parts have plain names. What stands in for one has something behind that.
    const plain = new Set([...entries, ...measured].filter(({ versions }) => !versions || versions.includes(OWN) || versions.length === 0).map(({ node }) => node));
    const likenessOf = ({ node, id, like }: PartEntry) => {
      if (like) return like;
      for (let name = node; name.includes('-'); name = name.slice(0, name.lastIndexOf('-'))) if (plain.has(name)) return name;
      return id;
    };

    const made = new Map<number, Piece>();
    for (const { id, title } of groups) this.groups.push({ id, title, parts: [] });
    nodes.forEach((entry, i) => {
      const about = described.get(keyOf({ group: entry.group, node: entry.name }));
      const object = objects[i];
      if (!about) return;
      const part: CarPart = { ...about, like: likenessOf(about), ball: new Sphere() };
      const piece: Piece = {
        part,
        object,
        entry,
        home: object.position.clone(),
        facing: object.quaternion.clone(),
        away: atLeast(new Vector3(...(about.explode ?? [0, 0, 0])), FAR_ENOUGH[0]),
        laid: { shift: new Vector3(), scale: 1, grown: new Vector3() },
        before: { shift: new Vector3(), scale: 1, grown: new Vector3() },
        back: object.matrixWorld.clone().invert(),
        room: new Box3(),
        patches: [],
        family: [],
        shown: true,
      };
      made.set(i, piece);
      this.pieces.set(part, piece);
      this.groups.find(({ id }) => id === entry.group)!.parts.push(part);
    });
    const painted = new Map(groups.filter(({ paint }) => paint).map(({ id }, layer) => [id, layer]));
    pieces.forEach(({ node, shape, material: { name, color, opacity }, kept }, number) => {
      // Some parts hang on others, such as the mirror on the door. They are pieces of their own.
      let owner: number | undefined = kept ? node : undefined;
      while (owner !== undefined && !made.has(owner)) owner = nodes[owner].parent;
      const about = owner === undefined ? undefined : made.get(owner)!.part;
      const [plainName, mark] = name.split(' @');
      const special = { ...about?.looks?.['*'], ...about?.looks?.[plainName] };
      const { matrixWorld } = objects[node];
      const finish = { ...finishOf(special.finish ?? plainName), ...(special.color && { color: special.color }) };
      const plain = { color: new Color(...color), opacity };
      const patch: Patch = {
        number,
        shape,
        damage: about ? yields(about.group, about.group === 'body' ? about.node : about.like, plainName) : DAMAGE.fixed,
        material: plainName,
        mark,
        own: lookOf(finish, plain, { color: special.color ? undefined : (about?.colors?.[plainName] ?? about?.color), layer: about?.plain || special.bare ? undefined : painted.get(nodes[node].group) }, special.indoors),
        fresh: lookOf(asNew(beforeRust(plainName) === plainName ? finish : finishOf(beforeRust(plainName))), plain, {}, special.indoors),
        rest: matrixWorld.clone(),
        still: matrixWorld.clone(),
        home: matrixWorld.clone(),
      };
      this.patches.push(patch);
      this.crowd.setRest(number, new Vector3().setFromMatrixPosition(matrixWorld));
      if (owner === undefined) return;
      const piece = made.get(owner)!;
      piece.patches.push(patch);
      this.partOf.set(patch, piece.part);
      if (piece.part.group === 'body') {
        const middle = new Vector3(...shape.middle).applyMatrix4(matrixWorld);
        this.breakage.add(number, patch.damage, piece.part.node, plainName, middle, shape.half);
      }
      for (let above: number | undefined = owner; above !== undefined; above = nodes[above].parent) made.get(above)?.family.push(patch);
    });
    for (const piece of made.values()) {
      piece.room = this.boxOf(piece.family);
      piece.part.ball = piece.room.getBoundingSphere(new Sphere());
      piece.holder = [...made.values()].find(({ object }) => object === piece.object.parent);
    }
    this.byKey = new Map([...this.pieces.values()].map((piece) => [keyOf(piece.part), piece]));
    const belt = [...this.pieces.values()].find(({ part }) => this.motion?.nodes[part.node]?.move === 'belt');
    if (belt) this.runBelt = this.prepareBelt(belt.patches[0]);
  }

  /** Finds what moves while the car runs. What hangs on something else goes along with that. */
  private findWorks() {
    if (!this.motion) return;
    const pieces = [...this.pieces.values()];
    this.works = new Works(pieces.map(({ part, home, facing, holder }) => ({ part, position: home, quaternion: facing, hangs: holder !== undefined })), this.motion, (node) => this.drives.some(({ drive }) => drive.moves(node)), () => this.drive);
    const wayOf = ({ part, holder }: Piece): Matrix4 | undefined => this.works!.ways.get(part) ?? (holder && wayOf(holder));
    this.moving = pieces.flatMap((piece) => {
      const wheel = wheelOf(piece.holder?.part.like ?? piece.part.like);
      const needles = this.works!.needles.get(piece.part) ?? {};
      const [way, others] = [wayOf(piece), piece.patches.filter(({ mark }) => !mark || !(mark in needles))];
      return [...(way ? [{ piece, wheel, way, patches: others }] : []), ...Object.entries(needles).map(([mark, turned]) => ({ piece, wheel, way: turned, patches: piece.patches.filter((patch) => patch.mark === mark) }))];
    });
    this.findJoints();
    this.findTyres();
  }

  /** Finds what moves within a piece: its corners bend with it, at each level of detail that is there. */
  private findJoints() {
    const single = this.partsNamed(['throttle-valves-galileo'])[0];
    const hasOneBarrel = () => single !== undefined && this.isFitted(single);
    for (const piece of this.pieces.values()) {
      for (const { number, rest, material } of piece.patches) {
        const joint = jointOf(piece.part.node, material, hasOneBarrel);
        if (!joint) continue;
        const levels = new Map<number, { last: number; run: (value: number) => void }>();
        this.joints.push((moment) => {
          if (moment && !piece.shown) return;
          const value = moment ? joint.read(moment) : 0;
          for (const level of [0, 1, 2]) {
            let bend = levels.get(level);
            if (!bend && value) {
              const there = this.crowd.batchOf(level, number);
              if (!there) continue;
              bend = { last: 0, run: this.crowd.bend(level, number, (places, ways) => flex(joint, rest, places, ways, there.batch.triangles, there.own)) };
              levels.set(level, bend);
            }
            if (!bend || bend.last === value) continue;
            bend.run(value);
            bend.last = value;
          }
        });
      }
    }
  }

  /** How crashes have bent the body, or null while it is straight. */
  private bent: Bent | null = null;
  private glassBroken?: boolean;

  readonly mounts = new Mounts();
  private readonly breakage = new Breakage();
  private shards!: Shards;

  hit(hit: Hit | null) {
    if (hit) this.breakage.hit(hit, this.pose);
    else if (this.damaged) this.setBent(null);
    else this.breakage.reset(this.crowd);
  }

  get damaged() {
    return this.bent !== null;
  }

  radiator(at: Vector3) {
    return this.mounts.radiator(this.bent, at);
  }

  /** The kind of a part is known before the blow. Only fragile pieces need individual tests. */
  setBent(bent: Bent | null, sight?: Moment) {
    const glass = sight && !!sight.get('glassBroken');
    if (this.bent === bent && (!bent || glass === this.glassBroken)) return;
    this.glassBroken = glass;
    const switched = (this.bent === null) !== (bent === null);
    if (sight) this.breakage.clock.value = sight.get('time');
    this.bent = bent;
    this.mounts.update(bent);
    this.crowd.setBent(bent, this.mounts);
    this.settling = bent !== null;
    this.seat?.forget();
    this.changed = true;
    if (switched) for (const { number, damage } of this.patches) {
      if (damage) this.crowd.setDamage(number, bent ? damage : 0);
    }
    if (bent) this.breakage.update(bent, this.crowd, glass);
    else {
      this.breakage.reset(this.crowd);
      this.shards.clear();
    }
  }

  /** Finds the tyres, which the shaders bend on the road: `loaded` in look/corners.ts reads these numbers. */
  private findTyres() {
    WHEELS.forEach(({ end, side, x, z }, i) => {
      const piece = [...this.pieces.values()].find(({ part, patches }) => patches.length && part.like === `tyre-${end}-${side}`);
      if (!piece) return;
      // Measured on the four body models: the rear rims stand 15 mm farther out.
      const hub = new Vector3(x + Math.sign(x) * (end === 'front' ? 0.008 : 0.023), 0.28, z);
      const row = new Float32Array(16);
      const direction = new Vector3();
      const pushed = new Matrix4();
      this.tyres.push((moment) => {
        if (moment) {
          const moving = this.works!.ways.get(piece.part)!;
          const way = this.damaged ? pushed.multiplyMatrices(this.mounts.wheels[i], moving) : moving;
          const full = moment.get('tyrePressure', i) / 200000; // 1 at 2 bar
          direction.copy(hub).applyMatrix4(way).toArray(row);
          row[3] = full;
          direction.set(1, 0, 0).transformDirection(way).toArray(row, 4);
          // It gives way sideways by the force over an estimated stiffness in N/m, which falls with its air.
          row[7] = moment.get('tyreLateral', i) / (45000 + 55000 * Math.min(1.35, full));
          direction.set(0, -1, 0).transformDirection(way).toArray(row, 8);
          row[11] = moment.get('tyreBulge', i);
          this.under[i].normal.toArray(row, 12);
          row[15] = this.under[i].constant;
        }
        for (const { number } of piece.patches) this.crowd.setTyre(number, i, moment ? row : null);
      });
    });
  }

  /** The room that patches take now. */
  private boxOf(patches: Patch[]): Box3 {
    const box = new Box3();
    for (const { shape: { middle, half }, home } of patches) {
      const { elements: m } = home;
      const center = new Vector3(...middle).applyMatrix4(home);
      const reach = new Vector3(...[0, 1, 2].map((row) => Math.abs(m[row]) * half[0] + Math.abs(m[row + 4]) * half[1] + Math.abs(m[row + 8]) * half[2]));
      box.union(new Box3(center.clone().sub(reach), center.add(reach)));
    }
    return box;
  }

  private prepareBelt({ number }: Patch): (angle: number) => void {
    const running = new Map<number, (angle: number) => void>();
    return (angle) => {
      for (const level of [0, 1, 2]) {
        if (!running.has(level) && this.crowd.batchOf(level, number)) {
          running.set(level, this.crowd.bend(level, number, (places, ways) => beltRunner({ motion: this.motion }, places, ways)));
        }
        running.get(level)?.(angle);
      }
    };
  }

  /** Draws anew what only the graphics card had, after it has forgotten everything. */
  restore() {
    this.loadPhotos();
    this.changed = true;
  }

  /** Loads what the photos show of the surfaces, one group after the other. */
  loadPhotos() {
    const { photos, tellFiner, lifetime: { signal } } = this;
    photos.watchers.add(tellFiner);
    signal.addEventListener('abort', () => photos.watchers.delete(tellFiner));
    photos.load().catch((error) => signal.aborted || console.error(error));
  }

  /** Finds what moves when something is opened. */
  private findOpenings() {
    const pieces = [...this.pieces.values()];
    // The hinge of a part in the model file, and what it opens with, such as the hood's rod with the hood
    const filed = new Map(pieces.flatMap((piece) => {
      const { hinge, with: other } = piece.entry;
      if (!hinge) return [];
      const line = `${hinge.point} ${hinge.axis}`;
      return [[piece, { line, other, hinge: { point: new Vector3(...hinge.point), axis: new Vector3(...hinge.axis).normalize(), open: degToRad(hinge.open) } }]] as const;
    }));
    for (const { id, name, other: also, like, path, partner, moves = [] } of OPENINGS) {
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
          const moving = piece.patches.filter((patch) => !material || material.test(patch.material));
          if (moving.length === piece.patches.length) {
            piece.swinging = { opening: id, hinge };
            continue;
          }
          const inPart = piece.object.matrixWorld.clone().invert();
          const own = { point: hinge.point.clone().applyMatrix4(inPart), axis: hinge.axis.clone().transformDirection(inPart), open: hinge.open };
          for (const patch of moving) patch.swinging = { opening: id, hinge: own };
        }
      }
      if (found) this.openings.push({ id, name, other: also });
    }
  }

  private findAssemblies() {
    const pieces = [...this.pieces.values()];
    for (const piece of pieces) {
      const { part, swinging } = piece;
      piece.assembly = ASSEMBLIES.find(
        ({ nodes, group, opensLike }) => (nodes.test(part.like) && (!group || group === part.group)) || (opensLike && swinging?.opening === opensLike),
      );
    }
    for (const assembly of ASSEMBLIES) {
      this.ways.set(assembly, atLeast(pieces.find(({ part }) => part.like === assembly.main)?.away ?? new Vector3(), FAR_ENOUGH[1]));
    }
  }

  /** Puts something else into the picture. */
  add(object: Object3D) {
    this.scene.add(object);
  }

  /** Gives the graphics card its memory back, and the shapes to the next car. The scene is of no use after that. */
  dispose() {
    if (this.lifetime.signal.aborted) return;
    this.follow(null);
    this.lifetime.abort();
    this.goOut(null);
    for (const thing of [this.shards, this.outdoors, this.seat, this.crowd, this.daylight, this.sections, this.skin, this.trimwork.cloths]) thing?.dispose();
    this.scene.traverse((object) => (object as Partial<Mesh>).geometry?.dispose());
    for (const { shelf, level, share } of this.taken) this.stage.store.giveBack(shelf, level, share);
  }

  // How it looks

  setBody(look: BodyLook) {
    this.body = look;
    this.dress();
  }

  /** Shows one group on its own, with the rest of the car as glass, or without it. */
  setFocus(group: Group | null, bare = false) {
    this.focus = group;
    this.bare = bare;
    this.dress();
    this.arrange();
  }

  /** Whether to fade everything under the bodywork that is not lit up. */
  setOnlyLit(only: boolean) {
    this.onlyLit = only;
    this.dress();
  }

  /** Shows the car as one of its versions, in a paint and with an upholstery that Ford sold. Null is what it has itself. */
  setVersion(version: string | null, paint: Paint | null, trim: Trim | null) {
    this.version = version;
    this.seats = trim?.seats ?? version;
    this.setDrive(this.drives.find(({ versions }) => version && versions?.includes(version)) ?? this.drives.find(({ versions }) => !versions));
    this.paintwork.set(paint, this.stripes.filter(({ versions }) => version && versions.includes(version)));
    this.trimwork.set(trim, new Set(this.patches.filter((patch) => this.isFitted(this.partOf.get(patch))).map(({ material }) => material)));
    this.crowd.setExtra('CLOTHED', trim !== null);
    this.otherwise.clear();
    this.without.clear();
    const looks = this.versionLooks.filter(({ versions }) => version && versions.includes(version)).map((look) => ({ ...look, parts: new RegExp(`^(?:${look.parts})$`) }));
    for (const patch of this.patches) {
      const part = this.partOf.get(patch);
      if (!part || !version) continue;
      const { material, fresh } = patch;
      const { group, node } = part;
      const room = roomOf(patch);
      const other = looks.find((look) => look.material === material && look.parts.test(`${group}/${node}`));
      if (other?.gone) this.without.add(patch);
      const look = this.trimwork.lookOf(node, material, room) ?? (other && lookOf(asNew({ ...finishOf(other.finish ?? material), ...(other.color && { color: other.color }) }), fresh, {}, fresh.indoors));
      const cloth = this.trimwork.patternOf(node, material, room);
      this.otherwise.set(patch, { ...(look ?? fresh), ...(cloth && { cloth }) });
    }
    this.dress();
  }

  /** Whether the version that is shown has a part. */
  isFitted(part?: CarPart): boolean {
    return !part?.versions || part.versions.includes((SEATS.test(part.like) ? this.seats : this.version) ?? OWN);
  }

  /** Shows what lies over the paint of somebody's own car, and what they have on the seats and the doors. Null is a car as new. */
  setOwned(owned: Owned | null) {
    this.owned = owned;
    this.crowd.setExtra('OWNED', owned !== null);
    this.skin.uniforms.tired.value = owned?.tired ?? 0;
    this.dress();
  }

  /** Lays a photo on the bodywork. The car has to be shut, and to be shown as somebody's own. */
  lay(photo: HTMLCanvasElement, shot: Shot, options: Omit<LayingOptions, 'size'>): PhotoSkin {
    const size = PHONE ? { width: 1024, height: 320 } : { width: 2048, height: 640 };
    return lay(this.renderer, this.crowd.rows as never, (camera, material, target) => this.crowd.drawSolid(this.renderer, camera, material, target), photo, shot, { ...options, size });
  }

  /** The middles of the wheels on the driver's side. */
  get arches(): Arches {
    const [front, rear] = ['front', 'rear'].map((end) => this.ballOf(this.partsNamed([`tyre-${end}-left`])[0]).center);
    return { front, rear };
  }

  /** How something looks on somebody's own car. */
  private worn(look: Look, node: string, material: string): Look {
    const { owned } = this;
    if (!owned) return look;
    if (material === 'paint') return { ...look, kind: KINDS.bodywork, dust: 0.75 * owned.dust, wear: Math.max(look.wear, 0.35 * owned.tired) };
    const kind = owned.seats && SEATS.test(node) && /^(black leather|seat (cover|cloth))$/.test(material) ? KINDS.seats : owned.doors && PANELS.test(node) && /^(black vinyl|panel (cover|cloth))$/.test(material) ? KINDS.doors : null;
    return kind === null ? look : { ...look, kind, roughness: 0.86, coat: [0, 0], metalness: 0 };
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
    this.tints = new Map(parts.flatMap(({ system: { color }, parts }) => parts.map((part) => [part, dyed(color)] as const)));
    this.dress();
  }

  private dress() {
    this.seat?.forget();
    const hinting = new Set([...LANDMARKS, ...[...this.lit, ...this.suspects].map(({ group }) => group)]);
    const looks = new Map<Piece, { special: Look | null; veil: keyof typeof VEILS | null; isCut: boolean }>();
    const { opened } = this;
    for (const piece of this.pieces.values()) {
      const { part, assembly } = piece;
      const suspected = this.lit.length ? MARKERS.suspectAside : MARKERS.suspect;
      const carries = opened?.power && this.moment !== null && this.drive?.carries(part.node);
      const special = this.lit.includes(part) ? MARKERS.lit : this.suspects.includes(part) ? suspected : this.tints.get(part) ?? (carries ? MARKERS.powered : null);
      const bodywork = part.group === 'body' || part.id === LINING;
      const foreign = this.focus !== null && this.focus.id !== part.group;
      const name = `${part.group}/${part.like}`;
      const isGlass = opened?.glass.test(name) ?? false;
      const isWhole = opened?.whole.test(name) ?? false;
      const isCut = this.isSawn(part);
      const aside = foreign || (this.onlyLit && (this.focus !== null || !bodywork));
      const isFaint = !isGlass && !isWhole && !isCut && (opened?.faint?.test(name) ?? false);
      const veil = aside || isFaint ? 'hint' : isGlass || (bodywork && this.body === 'glass') ? 'glass' : null;
      // Around a group on its own the bodywork is enough of a hint.
      const clutter = aside && !bodywork && (foreign || !hinting.has(part.group) || part.ball.radius < CLUTTER);
      const doubled = part.standIn && this.focus?.id !== part.group;
      const laidAside = this.looseHidden && (this.looseness(part) === 1 || this.looseness(assembly) === 1);
      // The parts diagrams have the car as it stands, whichever version is shown.
      const absent = this.places !== null ? this.places(part) === null : !this.isFitted(part);
      const isLeftOut = opened !== null && !isGlass && !isWhole && !isFaint && !opened.cut.test(name);
      piece.shown = !doubled && !laidAside && !absent && !isLeftOut && !(foreign && this.bare) && (special !== null || !((bodywork && this.body === 'off') || clutter));
      looks.set(piece, { special, veil, isCut });
    }
    let edged = false;
    for (const [piece, { special, veil, isCut }] of looks) {
      const seen = isSeen(piece);
      for (const patch of piece.patches) {
        const { number, shape, own, material } = patch;
        patch.shown = undefined;
        // What is sawn open is shown as new, or one would only see dirt.
        const look = special ?? this.worn(this.paintwork.lookOf(piece.part, material) ?? this.otherwise.get(patch) ?? (opened ? patch.fresh : own), piece.part.node, material);
        if (!seen || this.without.has(patch)) this.crowd.dress(number, 'off', own);
        else if (veil && !special) {
          const dense = this.onlyLit && shape.edges[1] > DENSE;
          this.crowd.dress(number, 'veil', { ...own, opacity: VEILS[veil] }, dense ? 0 : EDGES[veil === 'hint' ? 'hint' : this.onlyLit ? 'faint' : 'plain']);
          edged = true;
        } else {
          patch.shown = { pass: look.opacity < 1 ? 'clear' : 'solid', look };
          this.crowd.dress(number, patch.shown.pass, look, 0, isCut ? SAWN.findIndex((one) => one.material.test(material)) + 1 : 0);
        }
      }
    }
    if (edged && !this.edged) {
      this.edged = true;
      this.loadEdges().catch(ignore);
    }
    // Everything looks as if nothing burned.
    this.burning.clear();
    this.switchLamps(this.moment);
    this.changed = true;
  }

  private edged = false;
  /** Whether nothing is shown around the group that is on its own. */
  private bare = false;

  /** The edges of see-through things are only loaded once there are any. They hang on the middle level. */
  private async loadEdges() {
    const { crowd, pack, scene, stage: { store }, lifetime: { signal } } = this;
    await Promise.all([FIRST, LATER].map(async (share) => {
      await this.loadShare(MID, share);
      await Promise.all(pack.shelves.map(async (shelf) => {
        const [batch, edges] = await Promise.all([store.take(shelf, MID, share), store.takeEdges(shelf, share)]);
        store.giveBack(shelf, MID, share); // it has that one already
        if (!signal.aborted) scene.add(crowd.addEdges(batch, shelf.start, edges));
      }));
      this.onFiner();
    }));
  }

  // Straight or crooked

  /** Says which parts are out of line. They are shown straight all the same, until somebody wants to see how crooked they are. */
  setPieces(pieces: Crooked[]) {
    const objects = new Set([...this.pieces.values()].map(({ object }) => object));
    for (const piece of pieces.filter(({ still }) => !still)) {
      for (const { part, object } of this.pieces.values()) {
        // What hangs on another part moves with that one.
        if (piece.nodes.includes(keyOf(part)) && !objects.has(object.parent!)) this.crooked.set(part, piece);
      }
    }
    this.setCrookedness(0);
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
    const { scene } = await new GLTFLoader().loadAsync(this.fords.url);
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
      const mesh = new Mesh(geometry, this.fordsLook);
      mesh.matrixAutoUpdate = false;
      this.over.add(mesh);
      this.doubles.push({ mesh, rest, piece, along });
    };
    for (const piece of pieces) {
      for (const { part, patches } of this.pieces.values()) {
        if (piece.still ? !piece.nodes.includes(keyOf(part)) : this.crooked.get(part) !== piece) continue;
        for (const { number, rest } of patches) add(this.rays.geometryOf(number), rest, false, piece);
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
      piece.before = place && !piece.shown ? laidOut(piece, place) : piece.laid;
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
    const { swinging, patches } = this.pieces.get(part)!;
    const id = swinging?.opening ?? patches.find((patch) => patch.swinging)?.swinging!.opening;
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

  /** The assembly with this main part, and everything that belongs to it. The main part comes first. */
  whole(main: string): { assembly: Assembly; parts: CarPart[] } | null {
    const pieces = [...this.pieces.values()];
    const assembly = pieces.find(({ part, assembly: its }) => its?.main === main && part.like === main)?.assembly;
    if (!assembly) return null;
    const parts = pieces.filter((piece) => piece.assembly === assembly && this.isFitted(piece.part)).map(({ part }) => part);
    return { assembly, parts: parts.sort((one, other) => Number(other.like === main) - Number(one.like === main)) };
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

  /** Whether it is known how the car runs. */
  get canRun(): boolean {
    return this.works !== null;
  }

  /** The gears of the version that is shown. */
  get gears(): Gear[] {
    return this.drive?.gears ?? [];
  }

  /** What they turn by. Null in neutral. */
  ratiosIn(gear: Gear): Ratios | null {
    return this.drive?.ratiosIn(gear) ?? null;
  }

  private setDrive(other?: { drive: Drive }) {
    if (!other || other.drive === this.drive) return;
    const gear = this.drive?.gear ?? 'N';
    this.drive = other.drive;
    this.drive.gear = this.drive.gears.includes(gear) ? gear : 'N';
  }

  /** Moves everything to where it is at a moment of the running car. Null puts it to rest. */
  follow(moment: Moment | null) {
    const { works, drive } = this;
    if (!works) return;
    const switched = (moment === null) !== (this.moment === null);
    this.moment = moment;
    if (switched) this.dress();
    for (const joint of this.joints) joint(moment);
    if (!moment) {
      this.switchLamps(null);
      this.ground.matrix.identity();
      for (const tyre of this.tyres) tyre(null);
      this.onEngine.matrix.identity();
      this.onEngine.updateMatrixWorld(true);
      this.runBelt?.(0);
      return this.arrange();
    }
    this.breakage.clock.value = moment.get('time');
    const gear = gearOf(moment.get('gear'));
    if (drive && drive.gear !== gear) {
      drive.gear = gear;
      if (this.opened?.power) this.dress();
    }
    works.follow(moment);
    if (this.damaged) this.mounts.knocked(moment);
    this.moveWorks();
    this.switchLamps(moment);
    this.onEngine.matrix.copy(works.rocking);
    this.onEngine.updateMatrixWorld(true);
    if (this.opened) this.runBelt?.(moment.get('crank'));
    this.stand(moment);
    this.shards.follow(this.breakage.bursts, this.pose, this.road, moment);
    for (const tyre of this.tyres) tyre(moment);
  }

  private readonly burning = new Map<Lamp, number>();

  /** Lamps burn as bright as their current makes them. */
  private switchLamps(moment: Moment | null) {
    for (const lamp of LAMPS) {
      const now = moment ? Math.round(MathUtils.clamp(lamp.burns(moment), 0, 1) * 8) / 8 : 0;
      if (now === (this.burning.get(lamp) ?? 0)) continue;
      this.burning.set(lamp, now);
      for (const { part, patches } of this.pieces.values()) {
        if (!lamp.parts.test(`${part.group}/${part.like}`)) continue;
        for (const { number, material, shown } of patches) {
          if (shown && lamp.material.test(material)) this.crowd.dress(number, shown.pass, now ? { ...shown.look, glow: new Color(lamp.color).multiplyScalar(lamp.strength * now) } : shown.look);
        }
      }
    }
  }

  /** Lays the way that each moving piece has gone over where it stands. */
  private moveWorks() {
    for (const { piece, way, patches, wheel } of this.moving) {
      if (!piece.shown) continue;
      for (const { number, still, home } of patches) {
        home.multiplyMatrices(way, still);
        if (wheel >= 0 && this.damaged) home.premultiply(this.mounts.wheels[wheel]);
        this.crowd.place(number, home);
      }
    }
  }

  /** The ground on which the car stands, from there to the world. */
  readonly standing = new Matrix4();
  /** And the body on its springs. */
  private readonly pose = new Matrix4();
  /** The road that it is on. Null is a flat floor. */
  road: Road | null = null;

  /** The car is drawn where it is, so the ground and whoever looks on move the other way under it. */
  private stand(moment: Moment) {
    const { ground, standing, pose, road, outside, under } = this;
    const [x, y, z, yaw] = [moment.get('x'), moment.get('y'), moment.get('z'), moment.get('yaw')];
    if (road) {
      const [frontLeft, frontRight, rearLeft, rearRight] = CONTACTS.map(([left, ahead], i) => roadAt(road, x + left * Math.cos(yaw) + ahead * Math.sin(yaw), z - left * Math.sin(yaw) + ahead * Math.cos(yaw), under[i]));
      const [front, rear] = [frontLeft + frontRight, rearLeft + rearRight];
      const bank = (frontLeft + rearLeft - frontRight - rearRight) / (4 * HALF_TRACK);
      leaning(standing, x, (front + rear) / 4, z, yaw, (front - rear) / (4 * HALF_BASE), bank);
    } else {
      leaning(standing, x, 0, z, yaw, 0, 0);
      for (const plane of under) plane.copy(FLOOR);
    }
    leaning(pose, x, y, z, yaw, moment.get('pitch'), moment.get('roll'));
    outside?.group.matrix.copy(standing).invert();
    const toCar = ground.matrix.copy(pose).invert();
    for (const plane of under) plane.applyMatrix4(toCar);
    ground.matrix.multiply(standing);
    ground.updateMatrixWorld(true);
  }

  /** Leaves the studio for the world outside, or comes back for null. */
  goOut(world: World | null) {
    if (world === this.outside) return;
    this.outside?.group.removeFromParent();
    this.outside = world;
    this.crowd.setExtra('OUTSIDE', world !== null);
    if (world) {
      this.outdoors ??= new Outdoors(this.renderer, this.outdoorLight, this.crowd.rows, PHONE);
      world.group.matrixAutoUpdate = false;
      this.ground.add(world.group);
    }
    this.changed = true;
  }

  /**
   * Has the graphics card learn how to draw the car, in the studio or in a world outside, and also with what else it may
   * need there. That takes up to a second the first time, and nothing stands still meanwhile.
   */
  async learn(world: World | null, more: Extra[] = []) {
    const { crowd, renderer, scene, camera, outside, lifetime: { signal } } = this;
    const others = more.filter((extra) => !crowd.has(extra));
    crowd.setExtra('OUTSIDE', world !== null);
    for (const extra of others) crowd.setExtra(extra, true);
    const materials = [...renderer.compile(scene, camera), ...(world ? renderer.compile(world.group, camera, scene) : [])];
    const programs = materials.map((material) => (renderer.properties.get(material) as { currentProgram: { isReady: () => boolean } }).currentProgram);
    crowd.setExtra('OUTSIDE', outside !== null);
    for (const extra of others) crowd.setExtra(extra, false);
    while (!signal.aborted && programs.some((program) => !program.isReady())) await new Promise((resolve) => setTimeout(resolve, 10));
  }

  /** Makes a world that this scene can go out into. It has to be loaded. */
  prepareWorld(make: typeof World): World {
    return new make(this.renderer, { phone: PHONE });
  }

  /** Before a picture outside: what somebody sees who sits in the car, if one does. */
  private lookFromSeat() {
    const { seat, camera, eye: { value: eye } } = this;
    if (!this.sitsInside.value) return seat?.leave();
    if (this.isShut && !this.damaged) seat?.lookAround(eye, this.patches);
    else seat?.forget();
    if (!PHONE) seat?.lookInMirrors(eye, camera, this.glasses());
  }

  /** The mirrors that the car has now, for whoever sits in it. */
  private glasses(): Hanging[] {
    return [...this.pieces.values()].flatMap(({ part, shown, patches }) => {
      const name = GLASS_OF[part.node];
      const glass = name && shown && patches.find(({ material }) => material.startsWith('mirror'));
      return glass && this.crowd.passOf(glass.number) !== 'off' ? [{ name, number: glass.number, middle: this.boxOf([glass]).getCenter(new Vector3()) }] : [];
    });
  }

  private readonly toWorld = new Matrix4();
  private readonly view = new Matrix4();
  private readonly plane = new Matrix4();
  private readonly shadowOnRoad = new Matrix4();

  /** Before a picture outside: the shadows of this moment, and what the car mirrors. */
  private lightOutside(world: World, seconds: number) {
    const { outdoors, toWorld, daylight, camera } = this;
    const { group } = world;
    toWorld.copy(group.matrixWorld).invert();
    world.update(this.view.multiplyMatrices(toWorld, camera.matrixWorld), camera.projectionMatrix.elements[0], seconds);
    outdoors!.prepare({ body: toWorld, sun: world.sun, trees: world.treeShade }, AROUND, this.crowd.casters());
    const { map, matrix } = outdoors!.ownShadow;
    this.plane.copy(group.matrix);
    world.shade({ map, matrix: this.shadowOnRoad.multiplyMatrices(matrix, group.matrixWorld), floor: daylight.floor.after.value!, plane: this.plane });
    world.mirrored(() => outdoors!.lookAround(group, AROUND.center, this.sitsInside.value > 0));
  }


  /** Whether the plane cuts a part. What moves stays whole. */
  private isSawn(part: CarPart): boolean {
    const { opened } = this;
    if (!opened) return false;
    const name = `${part.group}/${part.like}`;
    return opened.cut.test(name) && !opened.whole.test(name) && !opened.glass.test(name) && !this.works?.moves(part);
  }

  /** Shows what runs without the car around it, sawn open. Null shows the car again. */
  openUp(opened: Opened | null) {
    this.opened = opened;
    const { facing, at } = opened?.plane ?? { facing: new Vector3(), at: new Vector3() };
    this.cut.value.set(facing.x, facing.y, facing.z, opened ? facing.dot(at) : 1);
    if (opened) this.sections.put(facing, at);
    this.sections.mesh.visible = false;
    this.crowd.setExtra('CUT', opened !== null);
    this.changed = true;
    this.dress();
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
      if (!one || !other || !isSeen(one) || !isSeen(other)) return [];
      const chosen = [...this.lit, this.pointed].some((part) => part === one.part || part === other.part);
      if (!chosen && !this.loose.size) return [];
      return [{ from: this.carried(one, at), to: this.carried(other, at), kind: chosen ? 'chosen' : 'part' }];
    }));
  }

  /** What the version that is shown has. */
  get parts(): CarPart[] {
    return this.allParts.filter((part) => this.isFitted(part));
  }

  /** The same with what only other versions have. */
  get allParts(): CarPart[] {
    return [...this.pieces.keys()];
  }

  /** Whether a part is on the car as it is shown now, which has not everything that its other versions have. */
  isShown(part: CarPart): boolean {
    const piece = this.pieces.get(part)!;
    return piece.patches.length > 0 && isSeen(piece);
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
    this.seat?.forget();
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
        const { object, home, facing, away, laid, swinging, assembly, holder } = piece;
        object.position.copy(home);
        object.quaternion.copy(facing);
        object.scale.setScalar(1);
        if (swinging) {
          turn.copy(this.turned(swinging));
          object.quaternion.copy(turn).multiply(facing);
          object.position.sub(swinging.hinge.point).applyQuaternion(turn).add(swinging.hinge.point);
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
    this.car.updateMatrixWorld();
    for (const { object, patches } of this.pieces.values()) {
      for (const { number, still, home, swinging: own } of patches) {
        still.copy(object.matrixWorld);
        if (own) {
          turn.copy(this.turned(own));
          still.multiply(new Matrix4().compose(own.hinge.point.clone().applyQuaternion(turn).negate().add(own.hinge.point), turn, ONE));
        }
        home.copy(still);
        this.crowd.place(number, home);
      }
    }
    if (this.moment) this.moveWorks();
    this.connect();
    this.changed = true;
  }

  /** Where a part is now, which depends on how far the car is taken apart. */
  ballOf(part: CarPart): Sphere {
    return this.boxOf(this.pieces.get(part)!.family).getBoundingSphere(new Sphere());
  }

  // Seeing and pointing

  private size = { width: 1, height: 1 };

  /** Of the window that it is drawn in, in pixels. */
  get screen(): { width: number; height: number } {
    return this.size;
  }

  resize(width: number, height: number) {
    this.size = { width, height };
  }

  /** Works out for a moment how the light falls on it, if something has moved. Returns whether it looks different now. */
  shine(seconds: number): boolean {
    this.beginLight();
    return !this.daylight.isDone && this.daylight.work(seconds);
  }

  /** The same while nobody sees the car, so many times as quickly. */
  shineBehind(haste: number) {
    this.beginLight();
    if (!this.daylight.isDone) this.daylight.workBehind(haste);
  }

  private settling = false;

  private beginLight() {
    // The sun follows the moving sheet immediately. Collect the sky light only once the new knots have settled.
    if (this.settling) {
      this.settling = false;
      return;
    }
    if (!this.changed || !this.daylight.isDone) return;
    this.changed = false;
    this.daylight.begin(this.roomShown().getBoundingSphere(new Sphere()), this.crowd.casters());
  }

  /** Whether that has been worked out once, to the end. */
  get isLit(): boolean {
    return this.daylight.isLit(0) && this.daylight.isDone;
  }

  /** Draws the car, in as many pixels from top to bottom. So many seconds have gone by. */
  draw(seconds: number, high: number) {
    const { renderer, camera, stage: { lamps } } = this;
    const { elements } = camera.matrixWorld; // its third column points back at the viewer
    lamps.follow(Math.atan2(elements[8], elements[10]), Math.asin(clamp(elements[9], -1, 1)));
    this.eye.value.setFromMatrixPosition(camera.matrixWorld);
    this.sitsInside.value = Number(isInCabin(this.eye.value));
    this.floor.mesh.visible = !this.outside && !this.focus && this.onFloor;
    this.crowd.isShut = this.isShut;
    if (this.opened) this.sections.look(renderer, camera, (material, picture) => this.crowd.drawSolid(renderer, camera, material, picture, true));
    this.scene.updateMatrixWorld();
    if (this.outside) {
      [camera.near, camera.far] = OUTSIDE;
      camera.updateProjectionMatrix();
      this.lightOutside(this.outside, seconds);
      this.lookFromSeat();
    }
    this.crowd.choose(camera, high);
    renderer.render(this.scene, camera);
    // What is coarser and what is in sight comes first.
    const [wanted] = [...this.crowd.wanted].sort();
    if (wanted) {
      const [level, share] = wanted.split(' ').map(Number);
      this.loadShare(level, share as Share).catch(ignore);
    }
  }

  /** Whether the car stands there as a whole, with nothing open or see-through. */
  private get isShut(): boolean {
    return this.body === 'solid' && !this.focus && !this.onlyLit && !this.places && this.arrived === 1 && [...this.open.keys()].every((id) => OPENINGS.find((one) => one.id === id)?.indoors) && !this.loose.size && !this.opened && this.crookedness <= 1;
  }

  /** The room that everything takes which throws shadows. */
  private roomShown(): Box3 {
    return this.boxOf(this.patches.filter(({ number }) => this.crowd.passOf(number) === 'solid'));
  }

  /** Which parts can be seen now, how much of the picture each takes, and a spot of each that nothing hides. */
  inView(): { part: CarPart; share: number; spot: Vector3 }[] {
    const [width, height] = [Math.round((LINES * this.size.width) / this.size.height), LINES];
    const numbers = this.crowd.numbersIn(this.renderer, this.camera, width, height);
    return inView(numbers, width, height, (number) => this.partOf.get(this.patches[number])!).flatMap(({ part, number, share, at }) => {
      this.raycaster.setFromCamera(new Vector2(...at), this.camera);
      const hit = this.rays.first(this.raycaster.ray, [number]);
      return hit ? [{ part, share, spot: hit.point }] : [];
    });
  }

  /** Whether anything hides a part from someone at this place. */
  isInSight(part: CarPart, eye: Vector3): boolean {
    const { center, radius } = this.ballOf(part);
    const seen = this.firstSeen(new Ray(eye, center.clone().sub(eye).normalize()));
    return !seen || seen.part === part || seen.point.distanceTo(eye) > center.distanceTo(eye) - radius;
  }

  /** The corner of a part that lies farthest in a direction. */
  cornerOf(part: CarPart, way: Vector3): Vector3 | null {
    let best: Vector3 | null = null;
    let far = -Infinity;
    const at = new Vector3();
    for (const { number, home } of this.pieces.get(part)!.patches) {
      const places = this.rays.geometryOf(number).getAttribute('position');
      for (let i = 0; i < places.count; i++) {
        const much = at.fromBufferAttribute(places, i).applyMatrix4(home).dot(way);
        if (much > far) [best, far] = [at.clone(), much];
      }
    }
    return best;
  }

  /** The middle of a part on that of its faces which looks most towards a place, straight along the car or across it. */
  outsideOf(part: CarPart, eye: Vector3): Vector3 {
    const room = this.boxOf(this.pieces.get(part)!.patches);
    const middle = room.getCenter(new Vector3());
    const isFlat = room.getSize(new Vector3());
    // A wheel or a handle is seen from the side, a plate from the front.
    if (isFlat.x < isFlat.z) return middle.setX(eye.x > 0 ? room.max.x : room.min.x);
    return middle.setZ(eye.z > 0 ? room.max.z : room.min.z);
  }

  /** Whether a spot on the car can be seen from a place, with no more than so many metres of something before it. */
  sees(eye: Vector3, at: Vector3, slack: number): boolean {
    const first = this.firstSeen(new Ray(eye, at.clone().sub(eye).normalize()));
    return !first || first.point.distanceTo(eye) > at.distanceTo(eye) - slack;
  }

  /** The spot on the floor under a window position. Null above the horizon. */
  floorAt(x: number, y: number): Vector3 | null {
    return this.rayAt(x, y).intersectPlane(FLOOR, new Vector3());
  }

  /** What is seen at a window position. Looks through glass. */
  pick(x: number, y: number): Seen | null {
    return this.firstSeen(this.rayAt(x, y));
  }

  /** The spot on painted bodywork at a window position, in the car as it stands when everything is shut. */
  paintAt(x: number, y: number): { at: Vector3; facing: Vector3 } | null {
    const shown = this.patches.filter(({ number }) => this.crowd.passOf(number) === 'solid');
    const hit = this.rays.first(this.rayAt(x, y), shown.map(({ number }) => number));
    if (!hit) return null;
    const { material, rest, home } = this.patches[hit.piece];
    if (material !== 'paint') return null;
    const back = new Matrix4().copy(home).invert().premultiply(rest);
    return { at: hit.point.applyMatrix4(back), facing: hit.facing.transformDirection(back) };
  }

  private rayAt(x: number, y: number): Ray {
    const { width, height } = this.size;
    this.raycaster.setFromCamera(new Vector2((x / width) * 2 - 1, 1 - (y / height) * 2), this.camera);
    return this.raycaster.ray;
  }

  pickAlong(origin: Vector3, direction: Vector3): Vector3 | null {
    return this.firstSeen(new Ray(origin, direction))?.point ?? null;
  }

  private firstSeen(ray: Ray): Seen | null {
    const shown = this.patches.filter(({ number }) => ['solid', 'clear'].includes(this.crowd.passOf(number)));
    const { value: cut } = this.cut;
    const isAway = (piece: number, { x, y, z }: Vector3) => cut.x * x + cut.y * y + cut.z * z > cut.w && this.isSawn(this.partOf.get(this.patches[piece])!);
    const hit = this.rays.first(ray, shown.map(({ number }) => number), isAway);
    return hit && { point: hit.point, facing: hit.facing, part: this.partOf.get(this.patches[hit.piece])! };
  }
}

/** Metres between which things are drawn on the road. */
const OUTSIDE = [0.07, 3200];
/** Everything that throws the shadow of the car. */
const AROUND = new Sphere(new Vector3(0, 0.66, 0), 2.42);
const [HALF_BASE, HALF_TRACK] = [wheelbase / 2, halfTrack];
/** Metres to the left and ahead of the middle between them. */
const CONTACTS = [[HALF_TRACK, HALF_BASE], [-HALF_TRACK, HALF_BASE], [HALF_TRACK, -HALF_BASE], [-HALF_TRACK, -HALF_BASE]];

const spot: Parameters<Road>[2] = { height: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' };
const [upwards, there] = [new Vector3(), new Vector3()];
/** How high the road is at a place, and as which plane it lies there. */
function roadAt(road: Road, x: number, z: number, plane: Plane): number {
  road(x, z, spot);
  plane.setFromNormalAndCoplanarPoint(upwards.set(spot.nx, spot.ny, spot.nz), there.set(x, spot.height, z));
  return spot.height;
}

const turnAcross = new Matrix4();
const turnAhead = new Matrix4();
/** From something that stands at a place and faces some way to the world. The nose rises with the pitch, the left side with the roll. */
function leaning(out: Matrix4, x: number, y: number, z: number, yaw: number, pitch: number, roll: number) {
  out.makeRotationY(yaw).multiply(turnAcross.makeRotationX(-pitch)).multiply(turnAhead.makeRotationZ(roll)).setPosition(x, y, z);
}

/** Where a piece is in the resting car, as the shader knows it. */
function roomOf({ shape: { middle, half }, rest }: Patch): { middle: Vector3; half: Shape['half'] } {
  return { middle: new Vector3().setFromMatrixPosition(rest).add(new Vector3(...middle)), half };
}

const ONE = new Vector3(1, 1, 1);
const ignore = () => {}; // the page has been left, or a finer look at the car could not be loaded

/** Whether neither the part itself nor anything that it hangs on is hidden. */
function isSeen({ shown, holder }: Piece): boolean {
  return shown && (!holder || isSeen(holder));
}

/** The simulation counts them, with reverse as -1. */
function gearOf(number: number): Gear {
  return number === 0 ? 'N' : number < 0 ? 'R' : (String(number) as Gear);
}

/** Which bits of a number in base 16 are set. */
function numbersIn(bits: string): Set<number> {
  const digits = [...bits].reverse().map((digit) => parseInt(digit, 16));
  return new Set(digits.flatMap((digit, i) => [0, 1, 2, 3].filter((bit) => digit & (1 << bit)).map((bit) => i * 4 + bit)));
}

/** Lit up in the colour of a system. */
function dyed(hue: number): Look {
  const color = new Color(hue);
  return { ...PLAIN, color, roughness: 0.6, glow: color.clone().multiplyScalar(0.22) };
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
