// A menu of things that can be switched on one by one, or all at once.

import { Menu } from './menu';

interface Thing {
  id: string;
  name: string;
  es: string;
  /** Of its sign in the menu, if it has one of its own. */
  color?: number;
}

export class Switches {
  private readonly menu: Menu;
  private readonly buttons = new Map<string, HTMLButtonElement>();
  private everything: HTMLButtonElement | null = null;

  /** `onSwitch` is called with everything that is on, and with what was switched. */
  constructor(
    place: HTMLElement,
    private readonly onSwitch: (on: string[], id: string) => void,
  ) {
    this.menu = new Menu(place);
  }

  /** `all` is the name of the switch for everything. */
  list(things: Thing[], all: string) {
    const everything = this.menu.add(all, '', () => {
      const on = everything.getAttribute('aria-pressed') !== 'true';
      for (const { id } of things) this.set(id, on);
    }, true);
    everything.setAttribute('aria-pressed', 'false');
    this.everything = everything;
    for (const { id, name, es, color } of things) {
      const button = this.menu.add(name, es, () => this.set(id, !this.isOn(id)), true);
      button.setAttribute('aria-pressed', 'false');
      if (color !== undefined) button.style.setProperty('--sign', `#${color.toString(16).padStart(6, '0')}`);
      this.buttons.set(id, button);
    }
  }

  isOn(id: string): boolean {
    return this.buttons.get(id)?.getAttribute('aria-pressed') === 'true';
  }

  set(id: string, on: boolean) {
    const button = this.buttons.get(id);
    if (!button || on === this.isOn(id)) return;
    button.setAttribute('aria-pressed', String(on));
    const all = [...this.buttons.keys()];
    const pressed = all.filter((other) => this.isOn(other));
    this.everything?.setAttribute('aria-pressed', String(pressed.length === all.length));
    this.menu.mark(pressed.length > 0);
    this.onSwitch(pressed, id);
  }

  clear() {
    for (const id of this.buttons.keys()) this.set(id, false);
  }
}
