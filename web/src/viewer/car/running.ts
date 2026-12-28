// The car while it runs: somebody turns its key, and what the simulation says then moves on the 3D car, sixty times a
// second, together with its sound. A film of the last turns of the engine shows them slowly while it goes on.

import { MathUtils, type Object3D, Vector3 } from 'three';
import { createStore } from 'zustand/vanilla';
import type { Film } from '../../running/running-car';
import { type Muffle, NOTHING_BETWEEN, RunningCar } from '../../running/running-car';
import { NO_WISHES, type Wishes } from '../../running/driver';
import type { Place } from '../../running/orders';
import { blend, Film as Pictures, KEYS, Sight, WIDTH } from '../../sim/sight';
import { fileOf } from '../../cars/car';
import { type FaultsChosen, faultsFrom } from '../../data/faults';
import type { Controls } from '../../sim/types';
import type { CarViewer } from './car-viewer';
import type { Gear } from './drive';
import type { Kind } from './flows';

const { clamp } = MathUtils;

/** How fast what one sees goes: with the sound, all of it slower, or slowly while the engine runs on, as under a stroboscope. `again` shows once what has just banged. */
export type Pace = 'life' | 'slow' | 'strobe' | 'again';
/** How much slower than in life. */
export const SLOWLY = 1 / 50;
/** Degrees of the crankshaft a second in the light of the stroboscope. */
const STROBE = { strobe: 110, again: 170 };
/** What the car runs as that greets people, whichever parts its owner has changed. */
const GREETING = 'ar-1983-gt-sp5-coupe';
const PHONE = window.matchMedia('(pointer: coarse)').matches;
const BETWEEN_FILMS = 0.25; // seconds
const REST_AFTER = { off: 2.5, on: 25, start: 25 }; // seconds without a movement after which the car's thread may rest, by the key: with that on, needles creep
const SHOWS_GEARS_AT = 1500; // rpm, fast enough for any gear
const TYRE = 0.3; // metres from the middle of a wheel to the road

export interface RunningState {
  /** Null while nobody has turned the key. */
  life: null | 'waking' | 'awake';
  /** Whether this browser lets it be heard. */
  hasSound: boolean;
  volume: number;
  controls: Pick<Controls, 'key' | 'choke' | 'handbrake' | 'headlamps'>;
  /** What the person does with pedals, wheel and lever. A driver who knows the car does the rest. */
  wishes: Wishes;
  /** The revolutions at which the pedal is held, if it is. */
  held: number | null;
  pace: Pace;
  faults: FaultsChosen;
  /** What went bang last, to be seen again. */
  bang: Film['why'] | null;
}

const ASLEEP: RunningState = { life: null, hasSound: true, volume: 0.8, controls: { key: 'off', choke: 0, handbrake: 1, headlamps: 'off' }, wishes: NO_WISHES, held: null, pace: 'life', faults: {}, bang: null };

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
  private readonly shows = new Set<Show>();
  private endSmoke = () => {};

  constructor(private readonly viewer: CarViewer) {}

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

  /** Draws something over the car while it runs. `onEngine` says that it rocks with the engine. Returns how to end that. */
  show(show: Show, onEngine = true): () => void {
    const { scene } = this.viewer;
    (onEngine ? scene.onEngine : scene.ground).add(show.group);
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
      const bore = state.getState().sold?.version.engine.startsWith('2.0') ? 89.3 : 96;
      end = this.show(new Gases({ motion: scene.motion, cut: scene.cut, bore, phone: PHONE }));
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
        const setVersion = () => flows.setVersion(state.getState().sold?.version.version ?? null);
        setVersion();
        const [unwatch, unshow] = [state.subscribe(setVersion), this.show(flows, false)];
        end = () => {
          unwatch();
          unshow();
        };
      })
      .catch((error) => stop.signal.aborted || console.error(error));
    return () => {
      stop.abort();
      end();
    };
  }

  /** And what comes out of the car. */
  private async showSmoke() {
    const { Smoke } = await import('./smoke');
    if (this.car) this.endSmoke = this.show(new Smoke({ phone: PHONE }), false);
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
    const { faults, volume } = this.state.getState();
    const { sold } = this.viewer.state.getState();
    const version = sold?.version.market ? GREETING : (sold?.version.id ?? GREETING);
    const car = await RunningCar.start({ version, start: 'warm', faults: faultsFrom(faults) });
    if (this.state.getState().life !== 'waking') return car.stop();
    this.car = car;
    car.onFilm = (film) => this.develop(film);
    car.setVolume(volume);
    this.state.setState({ life: 'awake', hasSound: car.hasSound });
    const { controls, wishes } = this.state.getState();
    car.set(controls);
    car.drive(wishes);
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
    this.state.setState({ faults });
    this.awake?.setFaults(faultsFrom(faults));
  }

  setVolume(volume: number) {
    this.state.setState({ volume });
    this.car?.setVolume(volume);
  }

  setPace(pace: Pace) {
    this.state.setState({ pace });
    this.car?.setPace(pace === 'slow' ? SLOWLY : 1);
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
    this.endSmoke();
    this.car?.stop();
    this.car = null;
    this.strip = null;
    this.key = 'off';
    this.banged = null;
    const { volume, faults } = this.state.getState();
    this.state.setState({ ...ASLEEP, volume, faults });
    this.viewer.scene.follow(null);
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

  /** Moves everything on to this moment. Returns whether the picture has to be drawn anew. */
  move(seconds: number): boolean {
    const { car } = this;
    const sight = car?.now();
    if (!car || !sight) return false;
    const key = KEYS[sight.get('key')];
    if (key !== this.key) this.state.setState(({ controls }) => ({ controls: { ...controls, key: (this.key = key) } }));
    this.hear();
    const moves = sight.get('speed') > 0 || sight.get('starterEngaged') > 0 || Math.abs(sight.get('roadSpeed')) > 0.01;
    this.still = moves ? 0 : this.still + seconds;
    if (this.still > REST_AFTER[key]) car.rest(true);
    this.sinceFilm += seconds;
    if (moves && (this.wantsStrip || this.filmed.size) && this.sinceFilm > BETWEEN_FILMS) {
      this.sinceFilm = 0;
      car.askForFilm(1);
    }
    for (const watcher of this.watchers) watcher(sight);
    const { pace } = this.state.getState();
    const shown = pace === 'strobe' || pace === 'again' ? (this.flash(STROBE[pace] * seconds) ?? sight) : sight;
    this.viewer.scene.follow(shown);
    for (const show of this.shows) show.follow(shown, seconds);
    if (this.still > REST_AFTER[key]) return false;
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

  /** The ears are where the camera is. */
  private hear() {
    const { camera } = this.viewer.scene;
    this.at.setFromMatrixPosition(camera.matrixWorld);
    const { elements: m } = camera.matrixWorld;
    this.ahead.set(-m[8], -m[9], -m[10]);
    this.up.set(m[4], m[5], m[6]);
    this.car!.listenFrom(this.at.toArray(), this.ahead.toArray(), this.up.toArray());
    const ways = muffles(this.at, this.viewer.state.getState().open);
    for (const [place, muffle] of Object.entries(ways)) this.car!.muffle(place as Place, muffle);
  }
}

/** The room between dashboard, floor, roof and rear window: from the lower corner to the upper one. */
const CABIN = { from: [-0.72, 0.3, -1.35], to: [0.72, 1.32, 0.62] };
/** What the sheets and linings of a car of that time let through, estimated from tests of such cars: 20 to 25 dB less than outside, and hardly any high notes. */
const SHUT_IN: Record<Place, Muffle> = {
  tail: { gain: 0.3, upTo: 260 },
  intake: { gain: 0.3, upTo: 480 },
  engine: { gain: 0.24, upTo: 620 },
  front: { gain: 0.16, upTo: 600 },
  gearbox: { gain: 0.5, upTo: 1100 },
  axle: { gain: 0.42, upTo: 800 },
  road: { gain: 0.5, upTo: 700 },
};
const UNDER_THE_HOOD: Muffle = { gain: 0.5, upTo: 2600 };

/** What lies between each place and an ear, by what stands open. */
function muffles(ear: Vector3, open: string[]): Record<Place, Muffle> {
  const inside = [ear.x, ear.y, ear.z].every((value, i) => value > CABIN.from[i] && value < CABIN.to[i]);
  const hood = open.includes('hood');
  const ways = open.filter((id) => /door|window/.test(id)).length;
  const out = Object.fromEntries((Object.keys(SHUT_IN) as Place[]).map((place) => {
    const underHood = ['intake', 'engine', 'front'].includes(place);
    if (!inside) return [place, underHood && !hood ? UNDER_THE_HOOD : NOTHING_BETWEEN];
    const { gain, upTo } = SHUT_IN[place];
    const leak = clamp(ways * 0.35, 0, 0.8);
    return [place, { gain: gain + (0.8 - gain) * leak, upTo: upTo * (1 + 9 * leak) }];
  }));
  return out as Record<Place, Muffle>;
}
