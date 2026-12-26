// The controls of the whole-car page.

import type { BodyLook } from './car-scene';
import { makeButton } from './dom';
import { type Gear, GEARS } from './drive';
import type { Rect } from './flying';
import { Menu } from './menu';
import type { Opening } from './openings';
import { Side } from './side';
import { Switches } from './switches';
import { type System, SYSTEMS } from './systems';
import { find, Page } from './ui';

const SLIDE = 45; // milliseconds for a hundredth of the slider

export class CarUi extends Page {
  readonly tags = find('#tags');
  readonly side = new Side<'guide' | 'parts' | 'compare'>();

  onBody: (look: BodyLook) => void = () => {};
  /** How far the car is taken apart, from 0 to 1. */
  onApart: (amount: number) => void = () => {};
  /** Something is to be opened or shut. */
  onOpen: (id: string, open: boolean) => void = () => {};
  /** From now on a click on a part takes it off, or not any more. */
  onSingle: (on: boolean) => void = () => {};
  /** Puts the last part back that was taken off, or all of them. */
  onPutBack: (all: boolean) => void = () => {};
  /** Hides what has been taken off, or shows it again. */
  onAside: (hidden: boolean) => void = () => {};
  onLabels: (on: boolean) => void = () => {};
  /** These systems of the car are to be lit up. */
  onSystems: (systems: System[]) => void = () => {};
  onRun: (run: boolean) => void = () => {};
  onGear: (gear: Gear) => void = () => {};

  private readonly looks = [...document.querySelectorAll<HTMLButtonElement>('[data-look]')];
  private readonly apart = find<HTMLInputElement>('#apart');
  private readonly single = find('#single');
  private readonly aside = find('#aside');
  private readonly views = new Menu(find('#views'));
  private readonly openings = new Switches(find('#openings'), (on, id) => this.onOpen(id, on.includes(id)));
  private readonly systems = new Switches(find('#systems'), (on) => this.showSystems(on));
  private readonly run = find('#run');
  private readonly gears = GEARS.map((gear) => makeButton('', () => this.onGear(gear), gear));

  constructor() {
    super();
    for (const button of this.looks) button.addEventListener('click', () => this.chooseBody(button.dataset.look as BodyLook));
    this.apart.addEventListener('input', () => this.onApart(this.apart.valueAsNumber / 100));
    for (const button of document.querySelectorAll<HTMLButtonElement>('[data-apart]')) {
      button.addEventListener('click', () => this.slideTo(Number(button.dataset.apart)));
    }
    this.apart.addEventListener('pointerdown', () => (this.sliding = 0));
    this.single.addEventListener('click', () => this.takeSingly(this.single.getAttribute('aria-pressed') !== 'true'));
    this.aside.addEventListener('click', () => this.onAside(toggle(this.aside)));
    find('#undo').addEventListener('click', () => this.onPutBack(false));
    find('#together').addEventListener('click', () => this.onPutBack(true));
    const labels = find('#labels');
    labels.addEventListener('click', () => this.onLabels(toggle(labels)));
    this.run.addEventListener('click', () => this.onRun(toggle(this.run)));
    find('#gears').append('Gear', ...this.gears);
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

  /** Whether a click on a part takes it off. */
  takeSingly(on: boolean) {
    if (on === (this.single.getAttribute('aria-pressed') === 'true')) return;
    toggle(this.single);
    document.body.classList.toggle('part-by-part', on);
    this.onSingle(on);
  }

  /** Says what is off: how many things, which was the last, and what another click on that does. */
  showLoose(count: number, last = '', next = '') {
    find('#loose p').textContent = count === 0 ? 'Click a part to take it off.' : `${last} is off${count > 1 ? `, ${count} in all` : ''}. ${next}`;
    for (const id of ['#undo', '#together', '#aside']) find(id).hidden = count === 0;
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
    for (const button of this.looks) button.setAttribute('aria-pressed', String(button.dataset.look === look));
    this.onBody(look);
  }

  /** Puts the car together again. */
  assemble() {
    this.sliding = 0;
    this.apart.value = '0';
    this.onApart(0);
  }

  /** Counts the ways of the slider, so that a new one ends the one before. */
  private sliding = 0;

  /** Moves the slider by itself, slowly enough to see what goes where. */
  private slideTo(goal: number) {
    const from = this.apart.valueAsNumber;
    const begin = performance.now();
    const way = (this.sliding = begin);
    const step = (time: number) => {
      if (this.sliding !== way) return;
      const part = Math.min(Math.max(time - begin, 0) / (Math.abs(goal - from) * SLIDE), 1);
      this.apart.value = String(from + (goal - from) * part);
      this.onApart((from + (goal - from) * part) / 100);
      if (part < 1) requestAnimationFrame(step);
    };
    if (goal !== from) requestAnimationFrame(step);
  }

  /** Where controls and panels cover the model. */
  covers(): DOMRect[] {
    return [...document.querySelectorAll('#tools > :not(#sight), #sight > *, #panel, #parts, #part, #dock, #hint:not(.done), #loose, #lit, #running > *')]
      .map((element) => element.getBoundingClientRect())
      .filter(({ width }) => width > 0);
  }

  modelArea(): Rect {
    const height = find('#dock').getBoundingClientRect().top;
    return this.side.leftOf({ x: 0, y: 0, width: this.canvas.clientWidth, height });
  }
}

/** Presses or releases a button, and returns which. */
function toggle(button: HTMLElement): boolean {
  const on = button.getAttribute('aria-pressed') !== 'true';
  button.setAttribute('aria-pressed', String(on));
  return on;
}
