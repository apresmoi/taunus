// Which cars are on the stage, and which are on their way there. A car stays in sight until the next one can take its
// place, and all of them wait behind the page while somebody reads another one.

import { cars } from 'virtual:cars';
import { createStore } from 'zustand/vanilla';
import { fileOf } from '../../cars/car';
import type { Car } from '../../cars/types';
import type { Sold } from '../../data/family';
import { fetchLater } from '../../data/files';
import { modelsOf } from '../../data/parts';
import { readable } from '../../data/readable';
import type { Covers } from '../covers';
import { CarViewer } from './car-viewer';
import { fetchEarly } from './pack';
import { type Layout, Stage } from './stage';

/** The car that a page is about, or another one beside it. */
export type Slot = 'first' | 'second';

interface Role {
  car: Car;
  asSold: boolean;
  coming: Promise<CarViewer>;
  viewer: CarViewer | null;
  /** Takes it down. */
  stop: AbortController;
}

export interface CastState {
  /** A car that is being loaded, which share of it is there, and whether it takes the place of another one. */
  coming: { car: Car; share: number; isNext: boolean } | null;
}

const CALM = 2500; // milliseconds after a car has come, in which nothing else is loaded that nobody has asked for
const LINGERS = 1000; // milliseconds that a car stays after it has left the stage, for whoever on the page still speaks to it
const PATIENCE = window.matchMedia('(pointer: coarse)').matches ? 60_000 : 600_000; // and that everything stays when nobody looks at cars

export class Cast {
  readonly stage = new Stage();
  readonly state = createStore<CastState>()(() => ({ coming: null }));
  private readonly on = new Map<Slot, Role>();
  private readonly next = new Map<Slot, Role>();
  private layout: Layout = 'whole';
  /** The second car, for a while after it has gone: somebody may have it back. */
  private parting: { role: Role; timer: ReturnType<typeof setTimeout> } | null = null;
  private leaving: ReturnType<typeof setTimeout> | undefined;

  /**
   * A car, once it can be shown: at once if it is there already. `asSold` also loads the cabins that Ford fitted to its
   * versions, and `sold` is the one that it is shown as first.
   */
  bring(slot: Slot, car: Car, asSold: boolean, sold: Sold | null): Promise<CarViewer> {
    // What has been loaded with these cabins can do without them, too.
    const fits = (role?: Role) => role?.car === car && (role.asSold || !asSold);
    const [here, next] = [this.on.get(slot), this.next.get(slot)];
    if (slot === 'second' && !here && fits(this.parting?.role)) return this.part(this.parting!.role).coming;
    if (fits(next)) return next!.coming;
    // While the next one is loaded, the page may be drawn once more with the one that is there. That must not stop it.
    if (fits(here)) return here!.coming;
    next?.stop.abort();
    this.next.delete(slot);
    const stop = new AbortController();
    const onProgress = (share: number) => stop.signal.aborted || role.viewer || this.state.setState({ coming: { car, share, isNext: this.on.size > 0 } });
    queueMicrotask(() => onProgress(0)); // not at once: the page asks for the car while it is being drawn
    const coming = readable(CarViewer.load({ stage: this.stage, car, asSold: asSold || Boolean(here?.car === car && here.asSold), sold, before: here?.viewer ?? null, onProgress, signal: stop.signal }));
    const role: Role = { car, asSold, coming, viewer: null, stop };
    this.next.set(slot, role);
    const done = () => {
      if (this.next.get(slot) === role) this.state.setState({ coming: null });
    };
    // One that has failed stays the next one until another car is asked for, or the page would ask for it without end.
    coming.then((viewer) => {
      role.viewer = viewer;
      done();
    }, done);
    return coming;
  }

  /** Puts a car on the stage that has been brought, in the place of the one that is there. */
  enter(slot: Slot, viewer: CarViewer) {
    if (this.parting?.role.viewer === viewer) {
      clearTimeout(this.parting.timer);
      this.next.set(slot, this.parting.role);
      this.parting = null;
    }
    const before = this.on.get(slot);
    const role = this.next.get(slot);
    if (before?.viewer === viewer || role?.viewer !== viewer) return this.show();
    this.next.delete(slot);
    this.on.set(slot, role);
    const lead = slot === 'second' ? this.on.get('first')?.viewer : null;
    if (before?.viewer) {
      this.show();
      viewer.takeOver(before.viewer);
      setTimeout(() => before.stop.abort(), LINGERS);
    }
    if (lead) {
      viewer.goAlong(lead);
      if (!before) viewer.openAs(lead);
    }
    if (slot === 'first') this.on.get('second')?.viewer?.goAlong(viewer);
    this.show();
    this.foreseeSoon(viewer);
  }

  private foreseeing: ReturnType<typeof setTimeout> | undefined;
  private hasForeseen = false;

  private foreseeSoon(viewer: CarViewer) {
    clearTimeout(this.foreseeing);
    // A road that somebody waits for comes first.
    this.foreseeing = setTimeout(() => (viewer.running.state.getState().loading === null ? this.foresee() : this.foreseeSoon(viewer)), CALM);
  }

  /** Has the browser fetch what is likely to be wanted next: what one sees first of the other cars, and of the road. */
  private async foresee() {
    if (this.hasForeseen) return;
    this.hasForeseen = true;
    for (const car of cars) {
      const folder = fileOf(car, `${modelsOf(car)}/`);
      fetchLater([`${folder}models.json`, `${folder}sight.json`]);
      fetchEarly(folder);
      if (!car.first) continue;
      const cabins = fileOf(car, 'models/sold/');
      fetchLater([`${cabins}models.json`]);
      fetchEarly(cabins);
    }
    const { first } = await import('../world/files');
    fetchLater(first);
  }

  /** How several cars share the stage. */
  setLayout(layout: Layout) {
    this.layout = layout;
    this.show();
  }

  /** The second car goes. */
  dismiss() {
    this.next.get('second')?.stop.abort();
    this.next.delete('second');
    const role = this.on.get('second');
    this.on.delete('second');
    if (role) this.part(role);
    this.show();
  }

  /** Takes a car down in a while. */
  private part(role: Role): Role {
    clearTimeout(this.parting?.timer);
    if (this.parting && this.parting.role !== role) this.parting.role.stop.abort();
    const timer = setTimeout(() => {
      this.parting = null;
      role.stop.abort();
    }, LINGERS);
    this.parting = { role, timer };
    return role;
  }

  private show() {
    const acts = [...this.on.values()].flatMap(({ viewer }) => viewer ?? []);
    acts.sort((one, other) => Number(one === this.on.get('second')?.viewer) - Number(other === this.on.get('second')?.viewer));
    this.stage.show(acts, acts.length > 1 ? this.layout : 'whole');
  }

  /** Somebody comes to the page with the cars. */
  open(host: HTMLElement, covers: Covers) {
    clearTimeout(this.leaving);
    this.stage.enter(host, covers);
    this.show();
  }

  /** And leaves it. */
  close() {
    for (const { viewer } of this.on.values()) viewer?.rest();
    this.stage.leave();
    this.leaving = setTimeout(() => this.dispose(), PATIENCE);
  }

  private dispose() {
    if (theCast === this) theCast = null;
    for (const roles of [this.on, this.next]) for (const { stop } of roles.values()) stop.abort();
    this.stage.dispose();
  }
}

let theCast: Cast | null = null;

/** The one of this page. It is made when somebody first wants to see a car. */
export function getCast(): Cast {
  return (theCast ??= new Cast());
}
