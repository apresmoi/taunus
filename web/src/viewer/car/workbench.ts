// Takes single parts off the car, and puts them back.

import { t } from '../../lang';
import type { Assembly } from './assemblies';
import type { CarPart } from './car-scene';
import type { CarViewer } from './car-viewer';

export interface Action {
  name: string;
  run: () => void;
}

const PACE = 700; // ms from one part that comes off to the next

export class Workbench {
  /** The last thing that was taken off is at the end. */
  private readonly off: (CarPart | Assembly)[] = [];

  constructor(private readonly viewer: CarViewer) {}

  /** What can be done with a part: it comes off, goes back, opens or shuts. */
  actionsFor(part: CarPart): Action[] {
    const { scene } = this.viewer;
    const what = scene.isLoose(part) ? part : scene.nextOff(part);
    const loose = scene.isLoose(what);
    const { name } = what;
    const doing = 'node' in what ? (loose ? t('Put back') : t('Take off')) : loose ? t('Put back: {name}', { name }) : t('Take off: {name}', { name });
    const actions = [{ name: doing, run: () => this.setLoose(what, !loose) }];
    const opening = scene.openingOf(part);
    if (opening) {
      const open = scene.isOpen(opening.id);
      actions.push({ name: open ? t('Shut: {name}', { name: opening.name }) : t('Open: {name}', { name: opening.name }), run: () => this.viewer.setOpen(opening.id, !open) });
    }
    return actions;
  }

  /** What has these main nodes, as it comes off the car. What this car doesn't have is left out. */
  named(nodes: string[]): (CarPart | Assembly)[] {
    const { scene } = this.viewer;
    return nodes.flatMap((node): (CarPart | Assembly)[] => {
      const whole = scene.whole(node);
      return whole ? [whole.assembly] : scene.partsNamed([node]).slice(0, 1);
    });
  }

  /** Takes these off, one after the other. */
  clear(what: (CarPart | Assembly)[]) {
    const left = what.filter((one) => !this.viewer.scene.isLoose(one));
    left.forEach((one, i) => setTimeout(() => this.setLoose(one, true), i * PACE));
  }

  /** The last thing, or all of them. */
  putBack(all: boolean) {
    for (const what of all ? [...this.off] : this.off.slice(-1)) this.setLoose(what, false);
  }

  /** Hides what is off, to look at what was behind it. */
  setAside(aside: boolean) {
    this.viewer.state.setState({ aside });
    this.viewer.scene.hideLoose(aside);
    this.viewer.redraw();
  }

  private setLoose(what: CarPart | Assembly, loose: boolean) {
    const { off, viewer } = this;
    viewer.scene.setLoose(what, loose);
    if (off.includes(what)) off.splice(off.indexOf(what), 1);
    if (loose) off.push(what);
    viewer.state.setState({ off: off.map(({ name }) => name) });
    if (!off.length && viewer.state.getState().aside) this.setAside(false);
    viewer.redraw();
  }
}
