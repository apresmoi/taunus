// The controls of the whole-car page.

import type { BodyLook } from './car-scene';
import { makeButton } from './dom';
import { type Gear, GEARS } from './drive';
import { Finder } from './finder';
import type { Rect } from './flying';
import { Menu } from './menu';
import type { Opening } from './openings';
import { Side } from './side';
import { Switches } from './switches';
import { type System, SYSTEMS } from './systems';
import { find, Page } from './ui';

export class CarUi extends Page {
  readonly tags = find('#tags');
  /** What the page is used for: one thing at a time, and the whole car when it is nothing else. */
  readonly side = new Side<'car' | 'plans' | 'guide' | 'compare'>('car');
  readonly finder = new Finder(find('#finder'));

  onBody: (look: BodyLook) => void = () => {};
  /** How far something is taken apart, from 0 to 1. */
  onSpread: (amount: number) => void = () => {};
  /** Something is to be opened or shut. */
  onOpen: (id: string, open: boolean) => void = () => {};
  /** Puts the last part back that was taken off, or all of them. */
  onPutBack: (all: boolean) => void = () => {};
  /** Hides what has been taken off, or shows it again. */
  onAside: (hidden: boolean) => void = () => {};
  onLabels: (on: boolean) => void = () => {};
  /** These systems of the car are to be lit up. */
  onSystems: (systems: System[]) => void = () => {};
  onRun: (run: boolean) => void = () => {};
  onGear: (gear: Gear) => void = () => {};

  private readonly glass = find('#glass');
  private readonly spread = find('#spread');
  private readonly apart = find<HTMLInputElement>('#apart');
  private readonly aside = find('#aside');
  private readonly views = new Menu(find('#views'));
  private readonly openings = new Switches(find('#openings'), (on, id) => this.onOpen(id, on.includes(id)));
  private readonly systems = new Switches(find('#systems'), (on) => this.showSystems(on));
  private readonly run = find('#run');
  private readonly gears = GEARS.map((gear) => makeButton('', () => this.onGear(gear), gear));

  constructor() {
    super();
    this.glass.addEventListener('click', () => this.chooseBody(this.glass.getAttribute('aria-pressed') === 'true' ? 'solid' : 'glass'));
    this.apart.addEventListener('input', () => this.onSpread(this.apart.valueAsNumber / 100));
    this.aside.addEventListener('click', () => this.onAside(toggle(this.aside)));
    find('#undo').addEventListener('click', () => this.onPutBack(false));
    find('#together').addEventListener('click', () => this.onPutBack(true));
    const labels = find('#labels');
    labels.addEventListener('click', () => this.onLabels(toggle(labels)));
    this.run.addEventListener('click', () => this.onRun(toggle(this.run)));
    find('#gears').append('Gear', ...this.gears);
    // On a phone the other pages wait behind the name of this one.
    const pages = find('#pages');
    pages.addEventListener('click', (event) => {
      const here = (event.target as Element).closest('[aria-current]');
      if (!here || getComputedStyle(here, '::after').content === 'none') return;
      event.preventDefault();
      pages.classList.toggle('open');
    });
  }

  /** Offers places to look from. */
  listViews(views: { name: string; go: () => void }[]) {
    for (const { name, go } of views) this.views.add(name, '', go);
  }

  /** Offers what can be opened, one by one or all at once. */
  listOpenings(openings: Opening[]) {
    this.openings.list(openings, 'Everything');
  }

  open(id: string, open: boolean) {
    this.openings.set(id, open);
  }

  shutAll() {
    this.openings.clear();
  }

  /** Offers the systems of the car, to be lit up. */
  listSystems(systems: System[]) {
    this.systems.list(systems, 'All of them');
  }

  /** Lights up these systems, and names them in their colours. A click on a name takes one away again. */
  private showSystems(on: string[]) {
    const shown = SYSTEMS.filter(({ id }) => on.includes(id));
    find('#lit').replaceChildren(...shown.map(({ id, name, color }) => {
      const button = makeButton('', () => this.systems.set(id, false), name);
      button.style.setProperty('--sign', `#${color.toString(16).padStart(6, '0')}`);
      button.title = 'Take it away';
      return button;
    }));
    this.onSystems(shown);
  }

  hideSystems() {
    this.systems.clear();
  }

  /** Says what is off: how many things, which was the last, and what another click on that does. */
  showLoose(count: number, last = '') {
    document.body.classList.toggle('with-loose', count > 0);
    find('#loose p').textContent = `${last} is off${count > 1 ? `, ${count} in all` : ''}.`;
    find('#together').hidden = count < 2;
    if (count === 0 && this.aside.getAttribute('aria-pressed') === 'true') this.onAside(toggle(this.aside));
  }

  offerRun(offered: boolean) {
    this.run.hidden = !offered;
  }

  /** Says which gear is in, and what that means. Null while only the engine is looked at. */
  showGear(gear: Gear | null, meaning: string) {
    this.gears.forEach((button, index) => button.setAttribute('aria-pressed', String(GEARS[index] === gear)));
    find('#power').textContent = meaning;
  }

  runEngine(run: boolean) {
    if (run !== (this.run.getAttribute('aria-pressed') === 'true')) this.onRun(toggle(this.run));
  }

  chooseBody(look: BodyLook) {
    this.glass.setAttribute('aria-pressed', String(look === 'glass'));
    this.onBody(look);
  }

  /** Whether there is something to pull apart or to put together. At first it is apart. */
  offerSpread(offered: boolean) {
    this.spread.classList.toggle('offered', offered);
    this.apart.value = '100';
  }

  /** Whether the window is taller than it is wide. */
  get isTall(): boolean {
    const { width, height } = this.modelArea();
    return height > width;
  }

  /** Where controls and panels cover the model. */
  covers(): DOMRect[] {
    return [...document.querySelectorAll('#tools > *, #path, #panel, #part, #dock, #hint:not(.done), #loose, #lit, #running > *')]
      .map((element) => element.getBoundingClientRect())
      .filter(({ width }) => width > 0);
  }

  modelArea(): Rect {
    const top = document.body.classList.contains('with-plans') ? find('#path').getBoundingClientRect().bottom : 0;
    const height = find('#dock').getBoundingClientRect().top - top;
    return this.side.leftOf({ x: 0, y: top, width: this.canvas.clientWidth, height });
  }
}

/** Presses or releases a button, and returns which. */
function toggle(button: HTMLElement): boolean {
  const on = button.getAttribute('aria-pressed') !== 'true';
  button.setAttribute('aria-pressed', String(on));
  return on;
}
