// The car in 3D, and what can be done with it. The page around it shows `state`, calls the methods, and does
// what the viewer requests when something on the car was clicked.

import { MathUtils, Sphere, Vector3 } from 'three';
import { createStore } from 'zustand/vanilla';
import { fileOf } from '../../cars/car';
import type { Car } from '../../cars/types';
import { type Alignment, loadAlignment } from '../../data/alignment';
import { type Family, loadFamily, type Sold, trimOf } from '../../data/family';
import { Failing } from '../../data/failing';
import { MINE, type OwnTaunus, useOwn } from '../../data/own-taunus';
import { modelsOf } from '../../data/parts';
import { beside, t } from '../../lang';
import { listen } from '../camera/input';
import { Orbit, type Side } from '../camera/orbit';
import { addCanvas } from '../canvas';
import type { Covers } from '../covers';
import { addLayer } from '../names/elements';
import { Labels } from '../names/labels';
import { type Mark, Marks } from '../names/marks';
import { Pointed } from '../names/pointed';
import { Tags } from '../names/tags';
import type { Plan, Unit } from './apart';
import type { Assembly } from './assemblies';
import { type CarPart, CarScene, type Group } from './car-scene';
import { Comparison } from './comparison';
import { Diagnosis, HIDDEN_PART } from './diagnosis';
import type { Gear } from './drive';
import { shortName } from './kinds';
import { Microphones } from './microphones';
import { OwnCar } from './own-car';
import { Plans } from './plans';
import { RunningEngine } from './running-engine';
import { SYSTEMS } from './systems';
import type { View } from './views';
import { Workbench } from './workbench';

const { degToRad } = MathUtils;

// The opening view: from the front, on the driver's side.
const HOME = { center: new Vector3(0, 0.6, 0), radius: { wide: 1.75, tall: 2.25 }, azimuth: degToRad(38), polar: degToRad(74) };
const GROUP_SIZE = 1.1; // how much of the view the ball around a whole group fills; the ball is a loose fit
const CALM = 220; // milliseconds without a movement, after which the names are put in place anew

export interface CarState {
  /** Whether the bodywork is see-through. */
  glass: boolean;
  /** The ids of what stands open. */
  open: string[];
  /** And of the systems that are lit up. */
  systems: string[];
  /** Whether everything in view has its name beside it. */
  named: boolean;
  /** What has been taken off the car, by its names, the last at the end. */
  off: string[];
  /** Whether that is out of sight. */
  aside: boolean;
  running: boolean;
  /** Whether it runs without the car around it. */
  bare: boolean;
  /** Null until one is chosen. */
  gear: Gear | null;
  /** The version and the paint that it is shown in. Null for the one that greets people. */
  sold: Sold | null;
}

const AT_REST: CarState = { glass: false, open: [], systems: [], named: false, off: [], aside: false, running: false, bare: false, gear: null, sold: null };

/** What only the page can do. */
export interface Requests {
  /** A part was clicked, or nothing. */
  onPart: (part: CarPart | null) => void;
  /** A plan or an assembly in it is to be opened, or the sheet with all plans. */
  onPlan: (plan: Plan | null, unit: Unit | null) => void;
  /** Something that is out of line or not Ford's was clicked, by its id. */
  onCompared: (id: string) => void;
}

export interface CarViewerOptions {
  /** Gets the canvas and the names. */
  host: HTMLElement;
  car: Car;
  /** Whether it is shown as Ford sold one of its versions, and not as it stands. */
  asSold: boolean;
  covers: Covers;
  /** Gets a share from 0 to 1. */
  onProgress: (share: number) => void;
  /** Takes everything down again. */
  signal: AbortSignal;
}

export class CarViewer {
  readonly state = createStore<CarState>()(() => AT_REST);
  requests: Requests = { onPart: () => {}, onPlan: () => {}, onCompared: () => {} };

  readonly camera: Orbit;
  readonly marks: Marks<CarPart>;
  readonly plans: Plans;
  readonly comparison: Comparison | null;
  readonly diagnosis: Diagnosis;
  readonly microphones: Microphones;
  readonly workbench: Workbench;
  readonly engine: RunningEngine;
  readonly own: OwnCar;

  private readonly tags: Tags;
  private readonly labels: Labels<CarPart>;
  private readonly pointed: Pointed;
  /** Whether names on everything are possible: they are for the whole car, the other tabs name what they are about. */
  private wholeCar = true;
  /** What there is to see inside the car. As long as there is something, everything around it is glass. */
  private readonly inside = new Set<'part' | 'systems'>();
  private due = { picture: true, names: false };

  /** Loads the car. Rejects if the signal stops it on the way. */
  static async load({ host, car, asSold, covers, onProgress, signal }: CarViewerOptions): Promise<CarViewer> {
    const canvas = addCanvas(host, t('3D model of the car'), signal);
    const scene = makeScene(canvas);
    signal.addEventListener('abort', () => scene.dispose());
    let viewer: CarViewer | null = null;
    const [alignment, family] = await Promise.all([
      loadAlignment(car),
      loadFamily(),
      scene.load(fileOf(car, ''), `${modelsOf(car)}/models.json`, { hasPlans: car.has.plans, asSold }, onProgress, () => viewer?.redraw(), signal),
    ]);
    signal.throwIfAborted();
    viewer = new CarViewer(scene, canvas, host, covers, alignment, family, car, signal);
    return viewer;
  }

  private constructor(
    readonly scene: CarScene,
    private readonly canvas: HTMLCanvasElement,
    host: HTMLElement,
    private readonly covers: Covers,
    alignment: Alignment | null,
    readonly family: Family,
    private readonly car: Car,
    signal: AbortSignal,
  ) {
    const layer = () => addLayer(host, signal);
    this.camera = new Orbit(scene.camera, (x, y) => scene.pick(x, y)?.point ?? null, HOME);
    this.tags = new Tags(layer(), scene.camera, scene);
    this.marks = new Marks<CarPart>(scene, this.tags, () => this.redraw());
    this.labels = new Labels<CarPart>(layer(), scene.camera);
    this.labels.onChoose = (part) => this.requests.onPart(part);
    this.plans = new Plans(this, layer());
    this.comparison = alignment && new Comparison(this, alignment, layer());
    this.diagnosis = new Diagnosis(this);
    this.microphones = new Microphones(this, layer());
    this.workbench = new Workbench(this);
    this.engine = new RunningEngine(this);
    this.own = new OwnCar(scene, () => this.redraw());
    this.pointed = new Pointed(canvas, layer(), signal, (x, y) => {
      const part = this.own.isPainting ? null : (scene.pick(x, y)?.part ?? null);
      if (this.plans.isOpen && scene.point(part)) this.redraw();
      return part ? [part.name, beside(part.other) ?? ''] : null;
    });
    this.own.listen(canvas, signal); // before the camera
    this.listen(signal);
    this.resize();
    // The pictures are large, so the car does not wait for them.
    scene.loadPhotos().catch((error) => signal.aborted || console.error(error));
  }

  private listen(signal: AbortSignal) {
    const { plans, microphones, scene, canvas, covers } = this;
    listen(canvas, this.camera, {
      onTap: (x, y) => {
        if (plans.isOpen) plans.tap(x, y);
        else if (!microphones.tap(x, y)) this.requests.onPart(scene.pick(x, y)?.part ?? null);
      },
      onDoubleTap: (x, y) => {
        const seen = plans.isOpen ? null : scene.pick(x, y);
        if (seen) this.camera.showBall(...this.ballAround([seen.part]));
      },
      onHover: (x, y) => (plans.isOpen && !plans.showsParts ? plans.point(x, y) : this.pointed.moveTo(x, y)),
    }, signal);
    canvas.addEventListener('webglcontextrestored', () => {
      scene.restore();
      this.redraw();
    }, { signal });
    const size = new ResizeObserver(() => this.resize());
    size.observe(canvas);
    covers.onChange = () => this.resize();
    let frame = 0;
    const draw = (time: number) => {
      this.draw(time);
      frame = requestAnimationFrame(draw);
    };
    draw(performance.now());
    signal.addEventListener('abort', () => {
      cancelAnimationFrame(frame);
      size.disconnect();
      covers.onChange = () => {};
    });
  }

  // Drawing

  redraw() {
    this.due.picture = true;
  }

  private resize() {
    const { clientWidth, clientHeight } = this.canvas;
    if (!clientWidth || !clientHeight) return; // hidden for a moment
    const free = this.covers.freeOf(clientWidth, clientHeight);
    this.scene.resize(clientWidth, clientHeight);
    this.camera.resize(clientWidth, clientHeight, free);
    this.plans.turn(free.height > free.width);
    this.redraw();
  }

  private last = 0;
  /** When the picture last changed. */
  private moved = 0;
  private refining = false;

  private draw(time: number) {
    const { scene, camera, plans, comparison, microphones, engine, due } = this;
    const seconds = Math.min((time - this.last) / 1000, 0.05);
    this.last = time;
    const moves = [scene.move(seconds), comparison?.move(seconds), engine.move(seconds)];
    if (moves.some(Boolean)) this.marks.follow((part) => scene.ballOf(part).center);
    this.pointed.update();
    // Only draw when something changed, to leave the battery alone.
    const changed = camera.update(seconds) || due.picture;
    if (changed || this.refining) {
      due.picture = false;
      this.refining = scene.render(changed, seconds);
    }
    if (changed) {
      this.tags.update();
      comparison?.update();
      plans.update();
      microphones.update();
      this.labels.follow();
      this.moved = time;
      due.names = this.wholeCar && this.state.getState().named;
    } else if (due.names && time - this.moved > CALM) {
      due.names = false;
      this.labels.show(scene.inView().map((seen) => ({ ...seen, name: shortName(seen.part.name) })), this.covers.boxes);
    }
  }

  // What the page can ask for

  /** Says what the page does when something on the car was clicked. */
  answer(requests: Requests) {
    this.requests = requests;
  }

  /** Puts the car together as it stands in the yard, seen from where one sees it first. A tab of the page begins with this. */
  start(tab: 'car' | 'plans' | 'diagnose' | 'yours' | 'compare' | 'microphones') {
    this.wholeCar = tab === 'car';
    this.nameEverything(this.state.getState().named);
    this.diagnosis.end();
    this.comparison?.end();
    this.plans.end();
    this.microphones.end();
    this.own.take(null);
    this.tidyUp();
    this.camera.reset();
  }

  /** Shuts, puts back and switches off everything. */
  tidyUp() {
    this.engine.run(false);
    this.workbench.putBack(true);
    for (const id of this.state.getState().open) this.setOpen(id, false);
    this.setSystems([]);
    this.choose(null);
    this.setGlass(false);
    this.scene.setOnlyLit(false);
  }

  setGlass(glass: boolean) {
    this.state.setState({ glass });
    this.scene.setBody(glass ? 'glass' : 'solid');
    this.redraw();
  }

  setOpen(id: string, open: boolean) {
    const others = this.state.getState().open.filter((other) => other !== id);
    this.state.setState({ open: open ? [...others, id] : others });
    this.scene.setOpen(id, open);
    this.redraw();
  }

  setSystems(ids: string[]) {
    this.state.setState({ systems: ids });
    this.scene.setSystems(SYSTEMS.filter(({ id }) => ids.includes(id)));
    this.lookInside('systems', ids.length > 0);
    this.redraw();
  }

  nameEverything(named: boolean) {
    this.state.setState({ named });
    this.due.names = named && this.wholeCar;
    if (!this.due.names) this.labels.clear();
    this.redraw();
  }

  /** Shows the car as Ford sold one of its versions, in one of the paints. Null shows the one that greets people. */
  showAs(sold: Sold | null) {
    const before = this.state.getState().sold;
    if (sold?.version === before?.version && sold?.colour === before?.colour && sold?.trim === before?.trim) return;
    this.state.setState({ sold });
    this.repaint();
    const isMine = sold?.colour === MINE;
    if (isMine || before?.colour === MINE) this.own.show(isMine ? useOwn.getState().own : null);
  }

  /** Shows the visitor's own car after something about it has changed. */
  showOwn(own: OwnTaunus) {
    this.repaint();
    this.own.show(own);
  }

  private repaint() {
    const { sold } = this.state.getState();
    const paint = sold && this.family.colours[sold.colour];
    const { own } = useOwn.getState();
    const ofFord = sold?.colour === MINE && typeof own?.paint === 'string' ? own.paint : sold?.colour;
    this.scene.setVersion(
      sold?.version.version ?? null,
      paint && { ...paint, metallic: paint.kind === 'metallic', stripe: sold.version.stripes?.[ofFord!] },
      sold && trimOf(this.family, { ...sold, colour: ofFord! }),
    );
    this.redraw();
  }

  /** The same as it left the factory. */
  get asNew(): Sold | null {
    const { version: id, colour } = this.car.factory ?? {};
    const version = this.family.versions.find((one) => one.id === id);
    return version && colour ? { version, colour } : null;
  }

  lookFrom({ azimuth, polar, at, open }: View) {
    const side: Side = { azimuth: degToRad(azimuth), polar: degToRad(polar) };
    if (!at) return this.camera.lookFrom(side);
    if (!this.inside.size) this.setGlass(false);
    if (open) this.setOpen(open, true);
    this.camera.showBall(new Vector3(...at.center), at.radius, 0.85, side, at.farthest);
  }

  // Parts

  /** Lights up what was chosen, or nothing. */
  choose(mark: Mark<CarPart> | null) {
    this.lookInside('part', false);
    this.marks.set('chosen', mark ? [mark] : []);
  }

  /** Goes to something that was asked for by its name, which can be anywhere in the car. */
  reveal({ parts, spot }: Mark<CarPart>) {
    this.lookInside('part', false);
    if (!parts.length) return this.camera.showBall(spot, HIDDEN_PART);
    this.camera.showBall(...this.ballAround(parts));
    this.lookInside('part', !parts.some((part) => this.scene.isInSight(part, this.camera.eye)));
  }

  /** Takes things off the car, one after the other, and lights them up. The last is what one is after. */
  takeOff(what: (CarPart | Assembly)[]) {
    const each = what.map((one) => ('main' in one ? this.scene.whole(one.main)!.parts : [one]));
    this.lookInside('part', true);
    this.marks.set('chosen', what.map(({ name }, i) => this.markOf(each[i], name)));
    this.camera.showBall(...this.ballAround(each.flat()), 0.6);
    this.workbench.clear(what);
  }

  /** Shows one group of the models alone, with the car around it as a hint unless it is to be `bare`, or the whole car again. */
  showAlone(group: Group | null, bare = false) {
    this.scene.setFocus(group, bare);
    this.requests.onPart(null);
    if (group) this.camera.showBall(...this.ballAround(group.parts), GROUP_SIZE);
    else this.camera.reset();
    this.redraw();
  }

  markOf(parts: CarPart[], name: string): Mark<CarPart> {
    return { name, spot: this.scene.ballOf(parts[0]).center, kind: 'part', parts };
  }

  ballAround(parts: CarPart[]): [center: Vector3, radius: number] {
    const ball = parts.reduce<Sphere | null>((sum, part) => sum?.union(this.scene.ballOf(part)) ?? this.scene.ballOf(part), null)!;
    return [ball.center, ball.radius];
  }

  private lookInside(at: 'part' | 'systems', on: boolean) {
    const before = this.inside.size > 0;
    if (on) this.inside.add(at);
    else this.inside.delete(at);
    const now = this.inside.size > 0;
    if (before === now) return;
    this.setGlass(now);
    this.scene.setOnlyLit(now);
  }
}

function makeScene(canvas: HTMLCanvasElement): CarScene {
  try {
    return new CarScene(canvas);
  } catch (error) {
    throw new Failing(t('This browser could not start 3D graphics (WebGL).'), { cause: error });
  }
}
