// The car in 3D, and what can be done with it. The page around it shows `state`, calls the methods, and does
// what the viewer requests when something on the car was clicked.

import { MathUtils, Sphere, Vector3 } from 'three';
import { createStore } from 'zustand/vanilla';
import { fileOf } from '../../cars/car';
import type { Car } from '../../cars/types';
import { type Alignment, loadAlignment } from '../../data/alignment';
import { type Family, loadFamily, type Sold, soldAs, trimOf } from '../../data/family';
import { MINE, type OwnTaunus, useOwn } from '../../data/own-taunus';
import { modelsOf } from '../../data/parts';
import { beside } from '../../lang';
import { listen } from '../camera/input';
import { Orbit, type Side } from '../camera/orbit';
import canvas from '../canvas.module.css';
import { addLayer, make } from '../names/elements';
import { Labels } from '../names/labels';
import { type Mark, Marks } from '../names/marks';
import { Pointed } from '../names/pointed';
import { Tags } from '../names/tags';
import type { Plan, Unit } from './apart';
import type { Assembly } from './assemblies';
import { type CarPart, CarScene, type Group } from './car-scene';
import { Comparison } from './comparison';
import { Diagnosis, HIDDEN_PART } from './diagnosis';
import { shortName } from './kinds';
import { Microphones } from './microphones';
import { OwnCar } from './own-car';
import { Plans } from './plans';
import { Running } from './running';
import type { Act, Stage, Window } from './stage';
import { SYSTEMS } from './systems';
import type { Place } from './views';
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
  /** The version and the paint that it is shown in. Null for the one that greets people. */
  sold: Sold | null;
}

const AT_REST: CarState = { glass: false, open: [], systems: [], named: false, off: [], aside: false, sold: null };

/** What only the page can do. */
export interface Requests {
  /** A part was clicked, or nothing. */
  onPart: (part: CarPart | null) => void;
  /** A plan or an assembly in it is to be opened, or the sheet with all plans. */
  onPlan: (plan: Plan | null, unit: Unit | null) => void;
  /** Something that is out of line or not Ford's was clicked, by its id. */
  onCompared: (id: string) => void;
}

/** What the page with the car is about. */
export type Tab = 'car' | 'plans' | 'diagnose' | 'yours' | 'compare' | 'microphones' | 'run' | 'versus';

export interface CarViewerOptions {
  stage: Stage;
  car: Car;
  /** Whether it is shown as Ford sold one of its versions, and not as it stands. */
  asSold: boolean;
  /** What the address says about its version, its paint and so on. */
  asked: URLSearchParams;
  /** The car whose place it is going to take. */
  before: CarViewer | null;
  /** Gets a share from 0 to 1. */
  onProgress: (share: number) => void;
  /** Takes everything down again. */
  signal: AbortSignal;
}

export class CarViewer implements Act {
  readonly state = createStore<CarState>()(() => AT_REST);
  requests: Requests = { onPart: () => {}, onPlan: () => {}, onCompared: () => {} };

  readonly pane = make('div', canvas.pane);
  readonly camera: Orbit;
  readonly marks: Marks<CarPart>;
  readonly plans: Plans;
  readonly comparison: Comparison | null;
  readonly diagnosis: Diagnosis;
  readonly microphones: Microphones;
  readonly workbench: Workbench;
  /** Stays the same when one car takes the place of another, so that what runs goes on. */
  readonly running: Running;
  readonly own: OwnCar;
  /** Another car that stands on the stage, too, and is seen from the same place. That one has the camera. */
  private lead: CarViewer | null = null;

  private readonly tags: Tags;
  private readonly labels: Labels<CarPart>;
  private readonly pointed: Pointed;
  private tab: Tab | null = null;
  /** What there is to see inside the car. As long as there is something, everything around it is glass. */
  private readonly inside = new Set<'part' | 'systems'>();
  private due = { picture: true, names: false };
  private window: Window = { x: 0, y: 0, width: 1, height: 1 };

  /** Loads the car, until it can be shown. Rejects if the signal stops it on the way. */
  static async load({ stage, car, asSold, asked, before, onProgress, signal }: CarViewerOptions): Promise<CarViewer> {
    const scene = new CarScene(stage);
    signal.addEventListener('abort', () => scene.dispose());
    const [alignment, family] = await Promise.all([
      loadAlignment(car),
      loadFamily(),
      scene.load(fileOf(car, ''), `${modelsOf(car)}/models.json`, { hasPlans: car.has.plans, asSold }, onProgress, signal),
    ]);
    signal.throwIfAborted();
    const viewer = new CarViewer(stage, scene, alignment, family, car, before, signal);
    // Its light is worked out as it will stand there.
    viewer.showAs(soldAs(family, car, asked));
    if (before) viewer.openAs(before);
    await Promise.all([stage.warmUp(scene, signal), scene.learn(before?.running.world ?? null)]);
    signal.throwIfAborted();
    return viewer;
  }

  private constructor(
    private readonly stage: Stage,
    readonly scene: CarScene,
    alignment: Alignment | null,
    readonly family: Family,
    readonly car: Car,
    before: CarViewer | null,
    signal: AbortSignal,
  ) {
    const surface = make('div', canvas.surface);
    surface.dataset.stage = '';
    this.pane.append(surface);
    signal.addEventListener('abort', () => this.pane.remove());
    const layer = () => addLayer(this.pane, signal);
    scene.onFiner = () => this.redraw();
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
    this.running = before?.running ?? new Running(this);
    this.own = new OwnCar(scene, () => this.redraw());
    this.pointed = new Pointed(surface, layer(), signal, (x, y) => {
      const part = this.own.isPainting ? null : (scene.pick(x, y)?.part ?? null);
      if (this.plans.isOpen && scene.point(part)) this.redraw();
      return part ? [part.name, beside(part.other) ?? ''] : null;
    });
    this.own.listen(surface, signal); // before the camera
    this.listen(surface, signal);
    scene.loadPhotos(); // which are large, so the car does not wait for them
  }

  /** The camera that is turned when somebody drags on this car. */
  private get steering(): Orbit {
    return (this.lead ?? this).camera;
  }

  private listen(surface: HTMLElement, signal: AbortSignal) {
    const { plans, microphones, scene, running } = this;
    const camera = {
      grab: (x: number, y: number) => this.steering.grab(x, y),
      turn: (dx: number, dy: number) => this.steering.turn(dx, dy),
      pan: (fromX: number, fromY: number, toX: number, toY: number) => this.steering.pan(fromX, fromY, toX, toY),
      zoom: (scale: number) => this.steering.zoom(scale),
    };
    listen(surface, camera, {
      onTap: (x, y) => {
        if (plans.isOpen) plans.tap(x, y);
        // Whoever drives has no time for a part and its number.
        else if (!running.isOutside && !microphones.tap(x, y)) this.requests.onPart(scene.pick(x, y)?.part ?? null);
      },
      onDoubleTap: (x, y) => {
        const seen = plans.isOpen || running.isOutside ? null : scene.pick(x, y);
        if (seen) this.steering.showBall(...this.ballAround([seen.part]));
      },
      onHover: (x, y) => {
        if (plans.isOpen && !plans.showsParts) plans.point(x, y);
        else if (!running.isOutside) this.pointed.moveTo(x, y);
      },
    }, signal);
  }

  // On the stage

  redraw() {
    this.due.picture = true;
  }

  resize(window: Window, free: Window) {
    this.window = window;
    this.scene.resize(window.width, window.height);
    this.camera.resize(window.width, window.height, free);
    this.plans.turn(free.height > free.width);
    this.redraw();
  }

  /** When the picture last changed. */
  private moved = 0;

  move(seconds: number, time: number): boolean {
    const { scene, camera, comparison, running, due, lead } = this;
    const moves = [scene.move(seconds), comparison?.move(seconds), running.isWith(this) && running.move(seconds, time)];
    if (moves.some(Boolean)) this.marks.follow((part) => scene.ballOf(part).center);
    this.pointed.update();
    // The one that has the camera has been asked before.
    const changed = (lead ? camera.goWith(lead.camera) : camera.update(seconds)) || due.picture;
    due.picture = false;
    return changed;
  }

  settle(changed: boolean, time: number) {
    const { due } = this;
    if (changed) {
      this.tags.update();
      this.comparison?.update();
      this.plans.update();
      this.microphones.update();
      this.labels.follow();
      this.moved = time;
      due.names = this.showsNames;
    } else if (due.names && time - this.moved > CALM) {
      due.names = false;
      const { x, y } = this.window;
      const covers = this.stage.covers!.boxes.map((box) => new DOMRect(box.x - x, box.y - y, box.width, box.height));
      this.labels.show(this.scene.inView().map((seen) => ({ ...seen, name: shortName(seen.part.name) })), covers);
    }
  }

  /** Whether names on everything are possible, and wanted: they are for the whole car, the other tabs name what they are about. */
  private get showsNames(): boolean {
    return (this.tab === 'car' || this.tab === 'versus') && this.state.getState().named;
  }

  /** Has the same things open, and is as clear, as another car. */
  openAs({ state }: CarViewer) {
    const { glass, open, systems, named } = state.getState();
    if (glass !== this.state.getState().glass) this.setGlass(glass);
    for (const { id } of this.scene.openings) if (open.includes(id) !== this.scene.isOpen(id)) this.setOpen(id, open.includes(id));
    this.scene.move(Infinity);
    this.setSystems(systems);
    this.state.setState({ named });
  }

  /** Takes the place of another car on the stage: it is seen from where that was, with the same things open, and on the road if that was there. */
  takeOver(before: CarViewer) {
    this.tab = before.tab;
    this.openAs(before);
    this.camera.take(before.camera);
    this.running.moveTo(this);
    this.redraw();
  }

  /** Is seen from wherever another car is looked at, which stands on the stage as well. Null goes its own way again. */
  goAlong(lead: CarViewer | null) {
    this.lead = lead;
    this.redraw();
  }

  // What the page can ask for

  /** Says what the page does when something on the car was clicked. */
  answer(requests: Requests) {
    this.requests = requests;
  }

  /** Puts the car together as it stands in the yard, seen from where one sees it first. A tab of the page begins with this. */
  start(tab: Tab) {
    if (tab === this.tab) return;
    this.tab = tab;
    this.nameEverything(this.state.getState().named);
    this.diagnosis.end();
    this.comparison?.end();
    this.plans.end();
    this.microphones.end();
    this.own.take(null);
    this.tidyUp();
    this.camera.reset();
  }

  /** Nobody looks at it for a while. It begins anew when somebody comes back. */
  rest() {
    if (this.running.isWith(this)) this.running.stop();
    this.tab = null;
  }

  /** Shuts, puts back and switches off everything. */
  tidyUp() {
    if (this.running.isWith(this)) this.running.stop();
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
    this.due.names = this.showsNames;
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
    if (this.running.isWith(this)) this.running.fit();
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

  lookFrom({ azimuth, polar, at, open }: Place) {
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
