// The car while it runs: somebody turns its key, and what the simulation says then moves on the 3D car, sixty times a
// second, together with its sound. A film of the last turns of the engine shows them slowly while it goes on.

import { MathUtils, type Object3D, Vector3 } from 'three';
import { createStore } from 'zustand/vanilla';
import type { Film } from '../../running/running-car';
import { RunningCar } from '../../running/running-car';
import { type Muffle, NOTHING_BETWEEN, SHUT_IN, SHUT_OUT } from '../../running/muffles';
import { NO_WISHES, type Place, type Wishes } from '../../running/orders';
import { blend, Film as Pictures, KEYS, Sight, WIDTH } from '../../sim/sight';
import { pressures } from '../../sim/cars';
import type { Spot } from '../../sim/road';
import { STATION, type Trial } from '../../sim/trial';
import type { Crash } from '../../sim/wreck';
import { fileOf } from '../../cars/car';
import type { Sold } from '../../data/family';
import { type FaultsChosen, faultsFrom, shownWith } from '../../data/faults';
import type { Controls, Faults } from '../../sim/types';
import type { World } from '../world/world';
import { isInCabin } from './cabin';
import type { CarViewer } from './car-viewer';
import type { Gear } from './drive';
import type { Flows, Kind } from './flows';
import type { Angle, Ride, Seat } from './ride';

const { clamp } = MathUtils;

/** How fast what one sees goes: with the sound, all of it slower, or slowly while the engine runs on, as under a stroboscope. `again` shows once what has just banged. */
export type Pace = 'life' | 'slow' | 'tenth' | 'strobe' | 'again';
/** How much slower than in life. */
export const SLOWLY = 1 / 50;
/** Degrees of the crankshaft a second in the light of the stroboscope. */
const STROBE = { strobe: 110, again: 170 };
/** What the car runs as that greets people, whichever parts its owner has changed. */
const GREETING = 'ar-1983-gt-sp5-coupe';
const PHONE = window.matchMedia('(pointer: coarse)').matches;
const ENGINE = new Vector3(0, 0.6, 0.6); // about where the sound comes from
const VISOR = 'sun-visor'; // in openings.ts
const START = 20; // metres along the road where one begins
/** When a drive has gone wrong: slower than so many m/s for so many seconds after a crash, until somebody really drives off with it, or for how long how many metres from the middle of the road. */
const WRONG = { slower: 0.7, stands: 0.9, drives: 4, away: 1.5, metres: 9 };
const GOES = 3; // m/s from which on the way that it faces is the one that somebody goes
const CRUISE = 22; // m/s of the driver when nobody looks at the road
const BETWEEN_FILMS = 0.25; // seconds
const REST_AFTER = { off: 2.5, on: 25, start: 25 }; // seconds without a movement after which the car's thread may rest, by the key: with that on, needles creep
const SHOWS_GEARS_AT = 1500; // rpm, fast enough for any gear
const TYRE = 0.3; // metres from the middle of a wheel to the road
/** Where one looks to see a tyre bend, in metres from the middle of the car on the road, how far around that, and from where: angles from ahead and from above. */
const HUB = { x: 0.75, y: 0.26, z: 1.289, radius: 0.42, azimuth: 1.1, polar: 1.48 };

export interface RunningState {
  /** Null while nobody has turned the key. */
  life: null | 'waking' | 'awake';
  /** Whether this browser lets it be heard. */
  hasSound: boolean;
  volume: number;
  controls: Pick<Controls, 'key' | 'choke' | 'handbrake' | 'headlamps' | 'wipers' | 'horn' | 'indicators'>;
  /** What the person does with pedals, wheel and lever. A driver who knows the car does the rest. */
  wishes: Wishes;
  /** The revolutions at which the pedal is held, if it is. */
  held: number | null;
  pace: Pace;
  faults: FaultsChosen;
  /** How far the cold tyres are inflated: front left, front right, rear left, rear right, in pascals above the air outside. */
  tyres: Tyres;
  /** What went bang last, to be seen again. */
  bang: Film['why'] | null;
  /** Whether it stands in the workshop or on the road, and which share of the world out there is loaded while one waits for that. */
  place: 'workshop' | 'road';
  loading: number | null;
  seat: Seat;
  /** The crash test that one looks at, and what came of it, once that is known: how many metres were left if it stopped before. */
  trial: { trial: Trial; end: null | Crash | { left: number } } | null;
  /** From where one looks at it. */
  angle: Angle;
  /** What has become of the drive: it has hit something and still goes, or stands or lies there, or it is somewhere in the fields. */
  trouble: null | 'bent' | 'stuck' | 'astray';
}

export type Tyres = [number, number, number, number];
/** What Ford says for a light load. */
export const AS_FORD_SAYS: Tyres = [pressures[0][0], pressures[0][0], pressures[0][1], pressures[0][1]];

const ASLEEP: RunningState = { life: null, hasSound: true, volume: 0.8, controls: { key: 'off', choke: 0, handbrake: 1, headlamps: 'off', wipers: false, horn: false, indicators: 'off' }, wishes: NO_WISHES, held: null, pace: 'life', faults: {}, tyres: AS_FORD_SAYS, bang: null, place: 'workshop', loading: null, seat: 'behind', trial: null, angle: 'side', trouble: null };

/** Something that is drawn over the running car, such as the gas in its cylinders. */
export interface Show {
  readonly group: Object3D;
  /** Shows a moment. So many seconds have gone by for the viewer since the last one, for what drifts or fades. */
  follow(sight: Sight, seconds: number): void;
  dispose(): void;
}

export class Running {
  readonly state = createStore<RunningState>()(() => ASLEEP);
  private car: RunningCar | null = null;
  private readonly watchers = new Set<(sight: Sight) => void>();
  /** What the stroboscope shows, and how far it is in that, in degrees. */
  private strip: { rows: Float32Array; at: number } | null = null;
  /** What it was like when something went bang. */
  private banged: Float32Array | null = null;
  private wantsStrip = false;
  private readonly filmed = new Set<(rows: Float32Array) => void>();
  private sinceFilm = 0;
  private readonly row = new Float32Array(WIDTH);
  private readonly slow = new Sight(this.row);
  private still = 0;
  /** Whether the driver is to start it, and not the hand on the key. */
  private isLeftToDriver = false;
  /** Where the driver has turned the key to. */
  private key: Controls['key'] = 'off';
  /** The world outside, once somebody has been there, and where on the road the car was put last. */
  private ride: Ride | null = null;
  private loads: AbortController | null = null;
  private spot: Spot = { metres: START, back: false };
  /** Seconds that it has stood after a crash, and that it has been off the road. */
  private readonly wrong = { stands: 0, away: 0 };
  /** Whether one sees the world, or only that the car is out there. */
  isOutside = false;
  /** What there is to be seen of a car on the road that nobody has started yet. */
  private parked: Sight | null = null;
  /** How often it had been put down somewhere when it came out here. As long as it says so, its thread hasn't heard of the road yet. */
  private arrives = 0;
  /** What was seen last. */
  last: Sight | null = null;
  private readonly shows = new Set<Show>();
  private endSmoke = () => {};
  /** The id of the version that runs, as docs/family/family.json has it. */
  private version = GREETING;

  constructor(private viewer: CarViewer) {}

  /** Whether that is the car that runs. */
  isWith(viewer: CarViewer): boolean {
    return viewer === this.viewer;
  }

  /** What one sees around the car, if that is not the studio. */
  get world(): World | null {
    return this.isOutside ? this.ride!.world : null;
  }

  /** Goes on with another car, which takes the place of the one before: on the road where that is, as fast, and with its engine running. */
  moveTo(viewer: CarViewer) {
    const { ride, isOutside, last, viewer: before } = this;
    if (viewer === before) return;
    before.scene.goOut(null);
    this.viewer = viewer;
    const { scene, camera } = viewer;
    ride?.moveTo(scene, camera);
    scene.road = this.state.getState().place === 'road' ? ride!.road : null;
    scene.goOut(isOutside ? ride!.world : null);
    if (last) scene.follow(last);
    if (this.car) {
      this.endSmoke();
      this.showSmoke();
    }
  }

  /** The one that is shown may be another version now: with another engine, other gears, another weight. */
  fit() {
    const version = this.shownVersion;
    if (version === this.version) return;
    this.version = version;
    this.awake?.become(version);
  }

  private get shownVersion(): string {
    const { sold } = this.viewer.state.getState();
    return sold?.version.market ? GREETING : (sold?.version.id ?? GREETING);
  }

  /** The gears that it has. */
  get gears(): Gear[] {
    return this.viewer.scene.gears;
  }

  /** Nobody wants to hear it from behind another page. */
  private readonly hide = () => this.car?.rest(document.hidden);

  /** Calls back with what is to be seen in each picture. Returns how to end that. */
  watch(watcher: (sight: Sight) => void): () => void {
    this.watchers.add(watcher);
    return () => this.watchers.delete(watcher);
  }

  /** Calls back with the last four strokes, a few times a second. Returns how to end that. */
  watchFilm(watcher: (rows: Float32Array) => void): () => void {
    this.filmed.add(watcher);
    return () => this.filmed.delete(watcher);
  }

  /** Draws something over the car while it runs: it rocks with the engine, leans with the car, or stays on the ground. Returns how to end that. */
  show(show: Show, on: 'engine' | 'car' | 'ground'): () => void {
    const { scene } = this.viewer;
    if (on === 'car') scene.add(show.group);
    else (on === 'engine' ? scene.onEngine : scene.ground).add(show.group);
    this.shows.add(show);
    return () => {
      show.group.removeFromParent();
      this.shows.delete(show);
      show.dispose();
      this.viewer.redraw();
    };
  }

  /** Shows what is in the cylinders. Returns how to end that. */
  showGas(): () => void {
    const { scene, state } = this.viewer;
    let end: (() => void) | null = () => {};
    import('./gases').then(({ Gases }) => {
      if (!end || !scene.motion) return;
      end = this.show(new Gases({ motion: scene.motion, cut: scene.cut, bore: boreOf(state.getState().sold), phone: PHONE }), 'engine');
    });
    return () => {
      end?.();
      end = null;
    };
  }

  /** Shows what flows through some of its systems. Returns how to end that. */
  showFlows(kinds: Kind[]): () => void {
    const { car, state } = this.viewer;
    const stop = new AbortController();
    let end = () => {};
    import('./flows')
      .then(({ Flows }) => Flows.load(fileOf(car, ''), stop.signal))
      .then((flows) => {
        stop.signal.throwIfAborted();
        flows.setShown(kinds);
        flows.setPlace(this.flowPlace);
        const setCar = () => {
          const { sold } = state.getState();
          flows.setVersion(sold?.version.version ?? null);
          flows.setBore(boreOf(sold));
        };
        const setFaults = () => flows.setFaults(faultsFrom(this.state.getState().faults));
        setCar();
        setFaults();
        const ends = [state.subscribe(setCar), this.state.subscribe(setFaults), this.show(flows, 'car')];
        this.flows = flows;
        end = () => {
          this.flows = null;
          for (const one of ends) one();
        };
      })
      .catch((error) => stop.signal.aborted || console.error(error));
    return () => {
      stop.abort();
      end();
    };
  }

  private flows: Flows | null = null;
  private flowPlace = '';

  /** Says which place along the flow one looks at. */
  setFlowPlace(place: string) {
    this.flowPlace = place;
    this.flows?.setPlace(place);
  }

  /** And what comes out of the car. */
  private async showSmoke() {
    const { Smoke } = await import('./smoke');
    if (this.car) this.endSmoke = this.show(new Smoke({ phone: PHONE, scene: this.viewer.scene }), 'ground');
  }

  // Out on the road

  /** Takes the car out on the road, to so many metres along it, or shows it where it is out there. */
  async goOut(station?: number): Promise<void> {
    const { state, viewer: { scene, camera } } = this;
    if (state.getState().loading !== null) return;
    if (!this.ride) {
      state.setState({ loading: 0 });
      const { signal } = (this.loads = new AbortController());
      try {
        const { Ride } = await import('./ride');
        const ride = await Ride.load(scene, camera, (loading) => signal.aborted || state.setState({ loading }), signal);
        await scene.learn(ride.world);
        signal.throwIfAborted();
        this.ride = ride;
      } catch (error) {
        if (!signal.aborted) throw error;
        return;
      } finally {
        if (!signal.aborted) state.setState({ loading: null });
      }
    }
    const { ride } = this;
    const isThere = state.getState().place === 'road';
    // Another car may have taken its place meanwhile.
    if (scene !== this.viewer.scene) return this.goOut(station);
    if (isThere && this.isOutside && station === undefined) return;
    if (station !== undefined || !isThere) {
      const ready = await ride.world.prepare(station ?? START);
      if (!ready || this.ride !== ride || scene !== this.viewer.scene) return;
    }
    if (!isThere) this.arrives = this.car && this.last ? this.last.get('placed') : 0;
    scene.road = ride.road;
    scene.goOut(ride.world);
    this.isOutside = true;
    ride.sit(state.getState().seat);
    this.foldVisor();
    if (station !== undefined || !isThere) this.put({ metres: station ?? START, back: false });
    state.setState({ place: 'road' });
    this.viewer.redraw();
    scene.learn(ride.world, ['DAMAGED']); // before it hits something
  }

  /** Puts it down on the road, standing still, with nothing left of a crash. An engine that has run before runs on. */
  private put(spot: Spot) {
    this.ride?.stage(null);
    if (this.state.getState().trial) this.state.setState(({ seat }) => ({ trial: null, seat: seat === 'blow' ? 'behind' : seat }));
    this.ride!.sit(this.state.getState().seat);
    this.spot = spot;
    this.parked = this.ride!.parked(spot);
    this.awake?.go(spot);
    this.set({ handbrake: 0 });
    this.viewer.redraw();
  }

  /** Lets it go in front of something on the road (sim/trial.ts), whole again. Has to be called while a click is handled, or it stays silent. */
  async try(trial: Trial) {
    await this.wake();
    if (!this.isOutside) await this.goOut(STATION);
    const ride = this.ride;
    if (!this.car || !ride || !(await ride.world.prepare(STATION)) || this.ride !== ride || !this.isOutside) return;
    this.spot = { metres: STATION, back: false };
    this.parked = null;
    this.drive(NO_WISHES);
    this.set({ handbrake: 0 });
    this.tries = { since: this.last?.get('placed') ?? 0, stands: 0 };
    this.state.setState({ trial: { trial, end: null }, trouble: null });
    this.ride.stage(trial, STATION);
    this.awake!.try(trial, STATION);
    if (this.state.getState().seat !== 'wheel') this.watchBlow(this.state.getState().angle);
  }

  /** Looks at the blow of a crash test from one side. Whoever is at the wheel stays there. */
  watchBlow(angle: Angle) {
    this.state.setState({ angle });
    this.ride?.watchBlow(angle);
    this.sit('blow');
  }

  /** How often the car had been put down somewhere when a crash test began, and for how many seconds it has stood since. */
  private tries = { since: 0, stands: 0 };

  /** Sees whether a crash test has ended without a crash. */
  private judgeTrial(sight: Sight, seconds: number) {
    const { trial } = this.state.getState();
    const { tries } = this;
    if (!trial || trial.end || sight.get('placed') <= tries.since) return;
    tries.stands = Math.abs(sight.get('roadSpeed')) < 0.15 ? tries.stands + seconds : 0;
    if (tries.stands < 0.6 || sight.get('crashed')) return;
    this.state.setState({ trial: { ...trial, end: { left: this.ride!.toBlow(sight) } } });
  }

  /** Puts it back in its lane beside where it is, facing the way that somebody was going, for whoever has crashed or left the road. */
  putBack() {
    if (this.ride && this.last) this.put({ metres: this.ride.location(this.last).metres, back: this.spot.back });
  }

  /** Looks at how the drive goes, so many seconds after the last time. */
  private judge(sight: Sight, seconds: number) {
    const { ride, wrong, spot } = this;
    const { place, trial, trouble: before } = this.state.getState();
    if (trial) return this.judgeTrial(sight, seconds);
    if (!ride || place !== 'road') return;
    const { left, heading } = ride.location(sight);
    const [speed, hasCrashed] = [sight.get('roadSpeed'), sight.get('crashed') > 0];
    wrong.stands = hasCrashed && Math.abs(speed) < WRONG.slower ? wrong.stands + seconds : 0;
    wrong.away = Math.abs(left) > WRONG.metres ? wrong.away + seconds : 0;
    if (!hasCrashed && !wrong.away && speed > GOES) spot.back = Math.cos(sight.get('yaw') - heading) < 0;
    const isStuck = wrong.stands > WRONG.stands || (before === 'stuck' && Math.abs(speed) < WRONG.drives);
    const trouble = hasCrashed ? (isStuck ? 'stuck' : 'bent') : wrong.away > WRONG.away ? 'astray' : null;
    if (trouble !== before) this.state.setState({ trouble });
  }

  /** Looks at the car itself again. It stays on the road, where the driver goes on without the person. `from` is whoever asks: another car may be out there by now. */
  lookInside(from = this.viewer) {
    if (!this.isOutside || from !== this.viewer) return;
    this.isOutside = false;
    this.ride?.world.cancelVisit();
    this.car?.surroundings(null);
    this.viewer.scene.goOut(null);
    this.viewer.scene.rig.matrix.identity();
    this.foldVisor();
    const { wishes } = this.state.getState();
    if (this.car && wishes.pace === null) this.drive({ throttle: 0, brake: 0, steering: 0, steers: true, gear: null, pace: CRUISE });
  }

  /** Brings it back into the workshop. */
  comeBack() {
    if (this.state.getState().place === 'workshop') return;
    this.lookInside();
    this.viewer.scene.road = null;
    this.ride?.stage(null);
    this.awake?.go(null);
    this.state.setState({ place: 'workshop', trouble: null });
    this.drive(NO_WISHES);
    this.set({ handbrake: 1 });
    if (!this.car) this.viewer.scene.follow(null);
  }

  sit(seat: Seat) {
    this.state.setState({ seat });
    if (this.isOutside) this.ride?.sit(seat);
    this.foldVisor();
    this.viewer.redraw();
  }

  /** Whoever sits at the wheel pushes it out of sight first. */
  private foldVisor() {
    const isUp = this.isOutside && this.state.getState().seat === 'wheel';
    if (this.viewer.scene.isOpen(VISOR) !== isUp) this.viewer.setOpen(VISOR, isUp);
  }

  // What the driver does

  /** The car, which goes on if it had come to rest. */
  private get awake(): RunningCar | null {
    this.still = 0;
    this.car?.rest(false);
    return this.car;
  }

  /** Makes the car ready to be driven. Has to be called while a click is handled, or it stays silent. */
  async wake() {
    if (this.state.getState().life) return;
    this.state.setState({ life: 'waking' });
    const { volume } = this.state.getState();
    const { shownVersion: version } = this;
    this.version = version;
    const car = await RunningCar.start({ version, start: 'warm', faults: this.condition });
    if (this.state.getState().life !== 'waking') return car.stop();
    this.car = car;
    if (this.version !== version) car.become(this.version);
    car.onHit = (hit) => {
      if (!hit) this.ride?.traces.reset();
      const { sold } = this.viewer.state.getState();
      const colour = sold?.colour ?? this.viewer.car.factory?.colour;
      this.viewer.scene.hit(hit);
      this.ride?.world.damage.receive(hit, colour && this.viewer.family.colours[colour]?.hex);
    };
    car.onDug = (strokes) => this.ride?.traces.dig(strokes);
    // What it runs into may be hit twice. The worst of that is what counts.
    car.onCrash = (crash) => this.state.setState(({ trial }) => ({ trial: trial && { ...trial, end: trial.end && 'lost' in trial.end && trial.end.lost > crash.lost ? trial.end : crash } }));
    car.onFilm = (film) => this.develop(film);
    car.setVolume(volume);
    this.state.setState({ life: 'awake', hasSound: car.hasSound });
    const { controls, wishes, place } = this.state.getState();
    car.set(controls);
    car.drive(wishes);
    if (place === 'road') car.go(this.spot);
    if (this.isLeftToDriver) car.startUp();
    this.showSmoke();
    document.addEventListener('visibilitychange', this.hide);
  }

  /** Turns the key, pulls the choke, switches lamps. */
  set(controls: Partial<RunningState['controls']>) {
    this.state.setState(({ controls: before }) => ({ controls: { ...before, ...controls } }));
    this.awake?.set(controls);
  }

  drive(wishes: Partial<Wishes>) {
    this.state.setState(({ wishes: before }) => ({ wishes: { ...before, ...wishes } }));
    this.awake?.drive(this.state.getState().wishes);
  }

  /** Turns the starter until the engine runs, as a driver does. */
  async startUp() {
    this.isLeftToDriver = true;
    await this.wake();
    this.awake?.startUp();
  }

  async turnKey(key: Controls['key']) {
    this.isLeftToDriver = false;
    this.set({ key }); // which the car hears of once it is awake
    if (key !== 'off') await this.wake();
  }

  /** Holds the pedal so that the engine makes so many revolutions. Null lets go of it. */
  hold(rpm: number | null) {
    this.state.setState({ held: rpm });
    this.awake?.hold(rpm);
    if (rpm === null) this.drive({ throttle: 0 });
  }

  /** Makes something else wrong with it. */
  setFaults(faults: FaultsChosen) {
    const before = this.state.getState().faults;
    this.state.setState({ faults });
    this.awake?.setFaults(this.condition);
    const needed = shownWith(faults, before);
    if (needed) this.set(needed);
  }

  /** What is wrong with it, and how its tyres are inflated. A flat one stays flat. */
  private get condition(): Faults {
    const { faults, tyres } = this.state.getState();
    const wrong = faultsFrom(faults);
    return { ...wrong, tyrePressure: tyres.map((pressure, i) => wrong.tyrePressure?.[i] ?? pressure) as Tyres };
  }

  /** Lets air in or out. The car needs its thread to sink onto its tyres. */
  async inflate(tyres: Tyres) {
    this.state.setState({ tyres });
    await this.wake();
    this.awake?.setFaults(this.condition);
  }

  /** Goes close to a wheel, where one sees how its tyre bends. Without a number that is a front one, out there the one in the sun. */
  lookAtWheel(wheel?: number) {
    const { elements: [x, y, z] } = this.viewer.scene.standing; // where the car has its left
    const number = wheel ?? Number(this.isOutside && this.ride!.world.sun.dot(new Vector3(x, y, z)) < 0);
    const [left, front] = [number % 2 === 0, number < 2];
    const at = new Vector3((left ? 1 : -1) * HUB.x, HUB.y, (front ? 1 : -1) * HUB.z);
    const side = { azimuth: (left ? 1 : -1) * (front ? HUB.azimuth : Math.PI - HUB.azimuth), polar: HUB.polar };
    if (!this.isOutside) return this.viewer.camera.keepBall(at, HUB.radius, side);
    this.state.setState({ seat: 'tyre' });
    this.ride!.sitBeside(at, HUB.radius, side);
    this.viewer.redraw();
  }

  setVolume(volume: number) {
    this.state.setState({ volume });
    this.car?.setVolume(volume);
  }

  setPace(pace: Pace) {
    this.state.setState({ pace });
    this.car?.setPace(pace === 'slow' ? SLOWLY : pace === 'tenth' ? 0.1 : 1);
    this.strip = pace === 'again' && this.banged ? { rows: this.banged, at: 0 } : null;
    this.wantsStrip = pace === 'strobe';
  }

  /** Forgets what has gone bang. */
  forget() {
    this.banged = null;
    this.state.setState({ bang: null });
  }

  /** Drives along in a gear, just fast enough for it. In neutral it stays where it is. */
  showGear(gear: Gear) {
    const ratios = this.viewer.scene.ratiosIn(gear);
    this.set({ handbrake: ratios ? 0 : 1 });
    this.drive({ gear, pace: ratios ? ((SHOWS_GEARS_AT * Math.PI) / 30 / ratios.wheels) * TYRE : 0 });
  }

  /** Lays the engine to rest, and gives its thread back. */
  stop() {
    document.removeEventListener('visibilitychange', this.hide);
    this.ride?.traces.reset();
    this.ride?.stage(null);
    this.ride?.world.damage.receive(null);
    this.endSmoke();
    this.car?.stop();
    this.car = null;
    this.strip = null;
    this.key = 'off';
    this.banged = this.parked = this.last = null;
    this.loads?.abort();
    this.isOutside = false;
    const { volume, faults, tyres, seat } = this.state.getState();
    this.state.setState({ ...ASLEEP, volume, faults, tyres, seat: seat === 'tyre' || seat === 'blow' ? 'behind' : seat });
    const { scene } = this.viewer;
    scene.goOut(null);
    scene.road = null;
    scene.rig.matrix.identity();
    scene.setBent(null);
    scene.follow(null);
    this.viewer.redraw();
  }

  // What is to be seen

  private develop({ rows, why }: Film) {
    if (why !== 'asked') {
      if (this.state.getState().pace === 'again') return;
      this.banged = rows;
      return this.state.setState({ bang: why });
    }
    for (const watcher of this.filmed) watcher(rows);
    if (this.wantsStrip && this.state.getState().pace === 'strobe') {
      this.strip = { rows, at: this.strip?.at ?? 0 };
      this.wantsStrip = false;
    }
  }

  /** Moves everything on to the time of a picture, so many seconds after the one before. Returns whether it has to be drawn anew. */
  move(seconds: number, time: number): boolean {
    const { car } = this;
    const sight = car?.now(time);
    if (!car || !sight) return this.waitOutside(seconds);
    this.viewer.scene.setBent(car.bent, sight);
    this.ride?.world.damage.follow(car.whereabouts, sight.get('time'));
    const key = KEYS[sight.get('key')];
    if (key !== this.key) this.state.setState(({ controls }) => ({ controls: { ...controls, key: (this.key = key) } }));
    this.judge(sight, seconds);
    this.hear(seconds);
    if (this.isOutside && this.ride) car.surroundings(this.ride.around(sight), sight.get('roadSpeed'), this.ride.seat === 'wheel');
    const moves = sight.get('speed') > 0 || sight.get('starterEngaged') > 0 || Math.abs(sight.get('roadSpeed')) > 0.01;
    const leaking = sight.get('coolantLeak') > 0 || sight.get('oilLeak') > 0;
    this.still = moves || leaking || this.ride?.world.damage.moving ? 0 : this.still + seconds;
    if (this.still > REST_AFTER[key]) car.rest(true);
    this.sinceFilm += seconds;
    if (moves && (this.wantsStrip || this.filmed.size) && this.sinceFilm > BETWEEN_FILMS) {
      this.sinceFilm = 0;
      car.askForFilm(1);
    }
    for (const watcher of this.watchers) watcher(sight);
    const { pace } = this.state.getState();
    const isComing = this.isOutside && this.parked !== null && sight.get('placed') <= this.arrives;
    const shown = isComing ? this.parked! : pace === 'strobe' || pace === 'again' ? (this.flash(STROBE[pace] * seconds) ?? sight) : sight;
    this.viewer.scene.follow(shown);
    this.last = sight;
    if (this.isOutside) this.ride!.follow(shown, seconds);
    for (const show of this.shows) show.follow(shown, seconds);
    if (this.isOutside) return this.waitOutside(seconds);
    if (this.still > REST_AFTER[key]) return false;
    this.viewer.redraw();
    return true;
  }

  /** Out there the grass always moves, even if the car does not. */
  private waitOutside(seconds: number): boolean {
    if (!this.isOutside) return false;
    if (!this.car && this.parked) {
      this.viewer.scene.follow(this.parked);
      this.ride!.follow(this.parked, seconds);
    }
    this.viewer.redraw();
    return true;
  }

  /** What was filmed, so many degrees of the crankshaft on. */
  private flash(degrees: number): Sight | null {
    const { strip } = this;
    if (!strip) return null;
    const many = strip.rows.length / WIDTH;
    strip.at += degrees;
    if (strip.at >= many * Pictures.STEP) {
      strip.at -= many * Pictures.STEP;
      if (this.state.getState().pace === 'again') {
        this.setPace('life');
        return null;
      }
      this.wantsStrip = true;
    }
    const at = strip.at / Pictures.STEP;
    const one = Math.floor(at) % many;
    const two = Math.min(one + 1, many - 1);
    const row = (i: number) => strip.rows.subarray(i * WIDTH, (i + 1) * WIDTH);
    blend(row(one), row(two), at - Math.floor(at), this.row);
    return this.slow;
  }

  private readonly at = new Vector3();
  private readonly ahead = new Vector3();
  private readonly up = new Vector3();

  /** Metres of the ears from the car, when they were there last. */
  private away = 0;

  /** The ears are where the camera is. */
  private hear(seconds: number) {
    const { camera } = this.viewer.scene;
    this.at.setFromMatrixPosition(camera.matrixWorld);
    const { elements: m } = camera.matrixWorld;
    this.ahead.set(-m[8], -m[9], -m[10]);
    this.up.set(m[4], m[5], m[6]);
    this.car!.listenFrom(this.at.toArray(), this.ahead.toArray(), this.up.toArray());
    // Beside the road the sound comes later, and higher as long as the car comes closer.
    const metres = this.at.distanceTo(ENGINE);
    const isBeside = this.isOutside && this.state.getState().seat === 'roadside';
    const faster = seconds > 0 ? (metres - this.away) / seconds : 0;
    this.away = metres;
    this.car!.listenFromAfar(isBeside && Math.abs(faster) < 90 ? { metres, faster } : isBeside ? { metres, faster: 0 } : null);
    const ways = muffles(this.at, this.viewer.state.getState().open);
    for (const [place, muffle] of Object.entries(ways)) this.car!.muffle(place as Place, muffle);
  }
}

/** Millimetres of the cylinders. */
const boreOf = (sold: Sold | null) => (sold?.version.engine.startsWith('2.0') ? 89.3 : 96);

const USED_TO_QUIET = 1.5; // times louder it seems in there after a while
const UNDER_THE_HOOD: Muffle = { gain: 0.5, upTo: 2600 };

/** What lies between each place and an ear, by what stands open. */
function muffles(ear: Vector3, open: string[]): Record<Place, Muffle> {
  const inside = isInCabin(ear);
  const hood = open.includes('hood');
  const ways = open.filter((id) => /door|window/.test(id)).length;
  const out = Object.fromEntries((Object.keys(SHUT_IN) as Place[]).map((place) => {
    const underHood = ['intake', 'engine', 'front'].includes(place);
    if (!inside && place === 'dash') return [place, ways ? NOTHING_BETWEEN : SHUT_OUT];
    if (!inside) return [place, underHood && !hood ? UNDER_THE_HOOD : NOTHING_BETWEEN];
    const { upTo } = SHUT_IN[place];
    const gain = SHUT_IN[place].gain * USED_TO_QUIET;
    const leak = clamp(ways * 0.35, 0, 0.8);
    return [place, { gain: gain + (0.8 - gain) * leak, upTo: upTo * (1 + 9 * leak) }];
  }));
  return out as Record<Place, Muffle>;
}
