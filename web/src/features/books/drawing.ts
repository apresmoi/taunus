// A page of a book to zoom into and move about. Numbers on it can be spots to choose.

import { listen, type Steerable } from '../../viewer/camera/input';
import styles from './Reader.module.css';
import { sum } from './words';

const PAPER = '#edebe4';
const FOLLOW = 0.07; // seconds; how softly the page follows the wheel
const FLIGHT = 0.16; // the same for when it moves by itself
const CLOSEST = 3; // screen pixels to a pixel of the scan
const AROUND = 150; // pixels of the scan to show around the numbers it moves to
const RING = 54; // pixels of the scan across the ring of a number
const LETTER = 15; // how much longer the ring gets with every letter after the second
const SMALLEST_RING = 22; // screen pixels; a chosen number has to be seen on a phone
const FINGER = 22; // how far beside a number a tap may be, in screen pixels
const LEGIBLE = 0.42; // screen pixels to a pixel of the scan, below which text is too small
const FLING = 0.18; // seconds' worth of movement that a page goes on for when it is let go

/** A page as a picture. */
export interface Picture {
  url: string;
  width: number;
  height: number;
  /** The part of it that matters, as shares of the page. */
  area: Area;
  /** There is text to read. A page that is too small for that begins at its top. */
  text?: boolean;
}

/** Left, top, right and bottom. */
export type Area = [number, number, number, number];

/** A number on a drawing. */
export interface Callout {
  label: string;
  /** Its place, as a share of the page. */
  x: number;
  y: number;
  /** For a reference to another section: the page where that begins. */
  leadsTo?: number;
}

/** Where the page is: the place of its top left corner on the screen, and its size. */
interface View {
  x: number;
  y: number;
  scale: number;
}

interface Spot {
  callout: Callout;
  element: HTMLElement;
}

export class Drawing implements Steerable {
  private readonly listeners = new AbortController();

  onChoose: (callout: Callout) => void = () => {};
  /** The page was moved or zoomed, or it is back as it was at first. */
  onStray: (strayed: boolean) => void = () => {};
  /** How much of the top is covered by buttons, in screen pixels. */
  covered = 0;

  private readonly context: CanvasRenderingContext2D;
  private readonly observer = new ResizeObserver(() => this.resize());
  private readonly still = matchMedia('(prefers-reduced-motion: reduce)');

  private picture: HTMLImageElement | null = null;
  /** How many quarters the page is turned clockwise. */
  private quarters = 0;
  /** The picture that is being loaded, or was last. */
  private wanted: HTMLImageElement | null = null;
  private pending?: Area;
  private page: Picture = { url: '', width: 1, height: 1, area: [0, 0, 1, 1] };
  private spots: Spot[] = [];
  private frames: { area: Area; element: HTMLElement }[] = [];
  private pointed: Spot | null = null;

  private width = 0;
  private height = 0;
  private now: View = { x: 0, y: 0, scale: 1 };
  private goal: View = { x: 0, y: 0, scale: 1 };
  private follow = FOLLOW;
  private frame = 0;
  private last = 0;
  private strayed = false;

  private anchor = { x: 0, y: 0 };
  private pinching = false;
  private touched = false;
  private drags: { time: number; dx: number; dy: number }[] = [];

  constructor(
    private readonly element: HTMLElement,
    private readonly canvas: HTMLCanvasElement,
    private readonly layer: HTMLElement,
  ) {
    this.context = canvas.getContext('2d')!;
    const { signal } = this.listeners;
    this.canvas.addEventListener('pointerdown', (event) => (this.touched = event.pointerType !== 'mouse'), { signal });
    this.canvas.addEventListener('pointerup', (event) => this.fling(event.timeStamp), { signal });
    this.canvas.addEventListener('pointerleave', () => this.point(null), { signal });
    listen(this.canvas, this, {
      onTap: (x, y) => {
        const spot = this.spotAt(x, y);
        if (spot) this.onChoose(spot.callout);
      },
      onDoubleTap: (x, y) => this.zoomInAt(x, y),
      onHover: (x, y) => this.point(this.spotAt(x, y)),
    }, signal);
    this.observer.observe(this.element);
  }

  destroy() {
    this.listeners.abort();
    this.unload();
    this.observer.disconnect();
    cancelAnimationFrame(this.frame);
  }

  private unload() {
    if (this.wanted) this.wanted.onload = this.wanted.onerror = null;
  }

  show(picture: Picture, callouts: Callout[]) {
    this.unload();
    this.page = picture;
    this.quarters = 0;
    this.pending = undefined;
    this.picture = null;
    const image = new Image();
    image.onload = () => {
      if (this.wanted !== image) return;
      this.picture = image;
      this.redraw();
    };
    image.onerror = () => {
      if (this.wanted === image) this.element.classList.add(styles.missing);
    };
    this.wanted = image;
    this.element.classList.remove(styles.missing);
    image.src = picture.url;

    this.spots = callouts.map((callout) => {
      const element = document.createElement('span');
      if (callout.leadsTo) element.className = styles.leads;
      element.style.setProperty('--letters', String(Math.max(callout.label.length - 2, 0)));
      return { callout, element };
    });
    this.frames = [];
    this.layer.replaceChildren(...this.spots.map(({ element }) => element));
    this.point(null);
    this.strayed = false;
    this.onStray(false);
    this.resize();
  }

  /** Marks every place where these numbers are, and moves there if they are out of sight. */
  mark(numbers: string[]) {
    const chosen = this.spots.filter(({ callout, element }) => element.classList.toggle(styles.chosen, numbers.includes(callout.label)));
    if (!chosen.length || !this.width) return;
    this.bringIntoSight(chosen.map(({ callout: { x, y } }) => [x, y, x, y]));
  }

  /** Puts a frame around parts of the page, and moves there if they are out of sight. */
  outline(areas: Area[]) {
    for (const { element } of this.frames) element.remove();
    this.frames = areas.map((area) => ({ area, element: document.createElement('i') }));
    this.layer.append(...this.frames.map(({ element }) => element));
    if (areas.length && this.width) this.bringIntoSight(areas);
    this.redraw();
  }

  private bringIntoSight(areas: Area[]) {
    const { width, height } = this.page;
    const [left, top] = [Math.min(...areas.map((area) => area[0])) * width, Math.min(...areas.map((area) => area[1])) * height];
    const [right, bottom] = [Math.max(...areas.map((area) => area[2])) * width, Math.max(...areas.map((area) => area[3])) * height];
    const { x, y, scale } = this.goal;
    const edge = SMALLEST_RING / 2;
    const across = x + left * scale > edge && x + right * scale < this.width - edge;
    const down = y + top * scale > this.covered + edge && y + bottom * scale < this.height - edge;
    if (across && down) return;
    const closest = Math.min(this.width / (right - left + 2 * AROUND), this.height / (bottom - top + 2 * AROUND));
    const view = this.centered((left + right) / 2, (top + bottom) / 2, Math.min(scale, closest));
    // Text that is only too far down does not have to move sideways.
    const same = view.scale === scale;
    this.flyTo({ ...view, x: same && across ? x : view.x, y: same && down ? y : view.y });
  }

  /** Moves to a part of the page. */
  look(area: Area) {
    // A sheet may still be opening when the link to a figure is followed.
    if (!this.width) {
      this.pending = area;
      return;
    }
    const [left, top, right, bottom] = area;
    const { width, height } = this.page;
    const scale = Math.min(this.width / ((right - left) * width), (this.height - this.covered) / ((bottom - top) * height), CLOSEST) * 0.94;
    const view = this.centered(((left + right) / 2) * width, ((top + bottom) / 2) * height, scale);
    this.flyTo({ ...view, y: view.y + this.covered / 2 });
  }

  /** Turns the page by a quarter, for drawings that are printed sideways. Numbers on it don't turn with it. */
  turnPage() {
    const turned = ([left, top, right, bottom]: Area): Area => [1 - bottom, left, 1 - top, right];
    const { width, height, area } = this.page;
    this.page = { ...this.page, width: height, height: width, area: turned(area) };
    for (const frame of this.frames) frame.area = turned(frame.area);
    this.quarters = (this.quarters + 1) % 4;
    this.goal = this.home();
    this.now = { ...this.goal };
    this.moved();
  }

  reset() {
    this.flyTo(this.home());
  }

  // Gestures, from input.ts

  grab(x: number, y: number) {
    this.anchor = this.local(x, y);
    this.pinching = false;
    this.drags = [];
  }

  turn(dx: number, dy: number) {
    this.drags.push({ time: performance.now(), dx, dy });
    this.drag(dx, dy);
  }

  pan(fromX: number, fromY: number, toX: number, toY: number) {
    this.anchor = this.local(toX, toY);
    this.pinching = true;
    this.drag(toX - fromX, toY - fromY);
  }

  scroll(dx: number, dy: number) {
    this.drags = [];
    this.drag(-dx, -dy);
  }

  zoom(factor: number) {
    this.follow = FOLLOW;
    this.zoomBy(1 / factor);
    if (this.pinching) this.now = { ...this.goal }; // fingers hold the page itself
  }

  private zoomInAt(x: number, y: number) {
    this.anchor = this.local(x, y);
    this.follow = FLIGHT;
    if (this.goal.scale > CLOSEST * 0.7) this.reset();
    else this.zoomBy(2.2);
  }

  private zoomBy(factor: number) {
    const { x, y } = this.anchor;
    const smallest = 0.8 * Math.min(this.width / this.page.width, this.height / this.page.height);
    const scale = clamp(this.goal.scale * factor, smallest, CLOSEST);
    const change = scale / this.goal.scale;
    this.goal = this.limited({ x: x - (x - this.goal.x) * change, y: y - (y - this.goal.y) * change, scale });
    this.moved();
  }

  private drag(dx: number, dy: number) {
    const before = this.goal;
    this.goal = this.limited({ ...before, x: before.x + dx, y: before.y + dy });
    this.now.x += this.goal.x - before.x;
    this.now.y += this.goal.y - before.y;
    this.moved();
  }

  /** Lets the page glide on when a finger or the mouse lets go of it in passing. */
  private fling(time: number) {
    const recent = this.drags.filter((drag) => time - drag.time < 80);
    this.drags = [];
    if (recent.length < 2 || this.still.matches) return;
    const seconds = Math.max(time - recent[0].time, 16) / 1000;
    const [dx, dy] = [sum(recent.map((drag) => drag.dx)), sum(recent.map((drag) => drag.dy))];
    this.follow = FLIGHT;
    this.goal = this.limited({ ...this.goal, x: this.goal.x + (dx / seconds) * FLING, y: this.goal.y + (dy / seconds) * FLING });
    this.moved();
  }

  // Views

  /** The view a page opens with: all of it, or the top if its text would be too small. */
  private home(): View {
    const { width, height, area, text } = this.page;
    const [left, top, right, bottom] = area;
    const across = (this.width / ((right - left) * width)) * 0.97;
    const whole = Math.min(across, ((this.height - this.covered) / ((bottom - top) * height)) * 0.97, 1.2);
    const legible = Math.min(across, LEGIBLE);
    const scale = text ? Math.max(whole, legible) : whole;
    const view = this.centered(((left + right) / 2) * width, ((top + bottom) / 2) * height, scale);
    return { ...view, y: scale > whole ? this.covered + 4 - top * height * scale : view.y + this.covered / 2 };
  }

  /** The view with this spot of the page in the middle. */
  private centered(x: number, y: number, scale: number): View {
    return { x: this.width / 2 - x * scale, y: this.height / 2 - y * scale, scale };
  }

  /** Any spot of the page can be brought to the middle, but not beyond it. */
  private limited({ x, y, scale }: View): View {
    return {
      x: clamp(x, this.width / 2 - this.page.width * scale, this.width / 2),
      y: clamp(y, this.height / 2 - this.page.height * scale, this.height / 2),
      scale,
    };
  }

  private flyTo(view: View) {
    this.follow = FLIGHT;
    this.goal = view;
    if (this.still.matches) this.now = { ...view };
    this.moved();
  }

  private resize() {
    const { clientWidth, clientHeight } = this.element;
    if (!clientWidth || !clientHeight) return; // not shown at the moment
    const [dx, dy] = [(clientWidth - this.width) / 2, (clientHeight - this.height) / 2];
    this.width = clientWidth;
    this.height = clientHeight;
    const sharpness = this.sharpness();
    this.canvas.width = Math.round(clientWidth * sharpness);
    this.canvas.height = Math.round(clientHeight * sharpness);
    this.goal = this.strayed ? this.limited({ ...this.goal, x: this.goal.x + dx, y: this.goal.y + dy }) : this.home();
    this.now = { ...this.goal };
    this.draw();
    if (this.pending) {
      this.look(this.pending);
      this.pending = undefined;
    }
  }

  private sharpness(): number {
    return Math.min(window.devicePixelRatio, 3);
  }

  // Drawing

  private moved() {
    if (!this.width) return;
    const home = this.home();
    const strayed = Math.abs(this.goal.scale / home.scale - 1) > 0.02 || Math.hypot(this.goal.x - home.x, this.goal.y - home.y) > 8;
    if (strayed !== this.strayed) this.onStray((this.strayed = strayed));
    this.redraw();
  }

  private redraw() {
    if (this.frame) return;
    this.last = performance.now();
    this.frame = requestAnimationFrame((time) => this.step(time));
  }

  private step(time: number) {
    this.frame = 0;
    const seconds = clamp((time - this.last) / 1000, 0.004, 0.05);
    this.last = time;
    const part = 1 - Math.exp(-seconds / this.follow);
    const { now, goal } = this;
    now.x += (goal.x - now.x) * part;
    now.y += (goal.y - now.y) * part;
    now.scale += (goal.scale - now.scale) * part;
    const arrived = Math.hypot(goal.x - now.x, goal.y - now.y) < 0.3 && Math.abs(goal.scale / now.scale - 1) < 0.0005;
    if (arrived) this.now = { ...goal };
    this.draw();
    if (!arrived) this.frame = requestAnimationFrame((next) => this.step(next));
  }

  private draw() {
    if (!this.width) return;
    const { context, page } = this;
    const { x, y, scale } = this.now;
    const sharpness = this.sharpness();
    context.setTransform(sharpness, 0, 0, sharpness, 0, 0);
    context.clearRect(0, 0, this.width, this.height);
    context.fillStyle = PAPER;
    context.fillRect(x, y, page.width * scale, page.height * scale);
    if (this.picture) {
      context.imageSmoothingQuality = 'high';
      context.globalCompositeOperation = 'multiply'; // the white of the scan takes the colour of the paper
      const [across, down] = this.quarters % 2 ? [page.height, page.width] : [page.width, page.height];
      context.translate(x + (page.width * scale) / 2, y + (page.height * scale) / 2);
      context.rotate((this.quarters * Math.PI) / 2);
      context.drawImage(this.picture, (-across * scale) / 2, (-down * scale) / 2, across * scale, down * scale);
      context.globalCompositeOperation = 'source-over';
    }
    this.layer.style.setProperty('--ring', `${(RING * scale).toFixed(1)}px`);
    this.layer.style.setProperty('--letter', `${(LETTER * scale).toFixed(1)}px`);
    this.layer.style.setProperty('--chosen', `${Math.max(RING * scale, SMALLEST_RING).toFixed(1)}px`);
    for (const { callout, element } of this.spots) {
      element.style.translate = `${(x + callout.x * page.width * scale).toFixed(1)}px ${(y + callout.y * page.height * scale).toFixed(1)}px`;
    }
    const [across, down] = [page.width * scale, page.height * scale];
    for (const { area, element } of this.frames) {
      const [left, top, right, bottom] = area;
      element.style.translate = `${(x + left * across).toFixed(1)}px ${(y + top * down).toFixed(1)}px`;
      element.style.width = `${((right - left) * across).toFixed(1)}px`;
      element.style.height = `${((bottom - top) * down).toFixed(1)}px`;
    }
  }

  // The numbers

  private point(spot: Spot | null) {
    if (spot === this.pointed) return;
    this.pointed?.element.classList.remove(styles.pointed);
    spot?.element.classList.add(styles.pointed);
    this.pointed = spot;
    this.canvas.style.cursor = spot ? 'pointer' : '';
  }

  /** The number nearest to a point of the window, if one is close enough. */
  private spotAt(clientX: number, clientY: number): Spot | null {
    const point = this.local(clientX, clientY);
    const { x, y, scale } = this.now;
    let nearest: Spot | null = null;
    let least = (RING / 2) * scale + (this.touched ? FINGER : 4);
    for (const spot of this.spots) {
      const { label, x: across, y: down } = spot.callout;
      const half = (Math.max(label.length - 2, 0) * LETTER * scale) / 2;
      const distance = Math.hypot(
        Math.max(Math.abs(x + across * this.page.width * scale - point.x) - half, 0),
        y + down * this.page.height * scale - point.y,
      );
      if (distance < least) [nearest, least] = [spot, distance];
    }
    return nearest;
  }

  private local(clientX: number, clientY: number): { x: number; y: number } {
    const { left, top } = this.canvas.getBoundingClientRect();
    return { x: clientX - left, y: clientY - top };
  }
}

function clamp(value: number, low: number, high: number): number {
  return Math.max(low, Math.min(high, value));
}
