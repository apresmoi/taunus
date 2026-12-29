// The canvas that cars are drawn on, and what they share: the graphics card with all that it has been taught, the lamps,
// the patterns of the surfaces, and the shapes that have been loaded. It stays while one car takes the place of another,
// and when somebody goes to a page without a car and comes back. Two cars can stand on it beside each other.

import { BufferGeometry, Camera, Mesh, MeshBasicMaterial, NeutralToneMapping, Scene, WebGLRenderer, WebGLRenderTarget } from 'three';
import { Failing } from '../../data/failing';
import { t } from '../../lang';
import styles from '../canvas.module.css';
import { Lamps } from '../look/lamps';
import { Reliefs } from '../look/relief';
import type { Covers } from '../covers';
import { type Batch, Store } from './pack';
import type { CarScene } from './car-scene';
import { Photos } from './photos';
import { Sharpness } from './sharpness';

/** A rectangle of the window, in CSS pixels. */
export interface Window {
  x: number;
  y: number;
  width: number;
  height: number;
}

/** A car on the stage, as whoever shows it moves it. */
export interface Act {
  readonly scene: CarScene;
  /** Has the window that it is drawn in, whose size it is told, and what nothing lies over there. */
  readonly pane: HTMLElement;
  resize(window: Window, free: Window): void;
  /** Moves everything on by so many seconds, to the time of a picture. Returns whether it looks different now. */
  move(seconds: number, time: number): boolean;
  /** After the pictures have been drawn. */
  settle(changed: boolean, time: number): void;
  /** Has it drawn anew. */
  redraw(): void;
}

/** One car, two beside each other or one above the other, or one that a curtain draws over the other. */
export type Layout = 'whole' | 'beside' | 'curtain';

const LONGEST = 0.05; // seconds that a movement goes on by from one picture to the next, at most
const SMOOTH = 0.021; // seconds from one picture to the next, as long as nothing is late
const HASTE = 8; // times as quickly as in sight is the light worked out of a car that nobody sees yet

export class Stage {
  readonly canvas = document.createElement('canvas');
  readonly renderer: WebGLRenderer;
  readonly lamps: Lamps;
  readonly reliefs: Reliefs;
  readonly store = new Store((batch) => this.forget(batch));
  covers: Covers | null = null;
  private readonly sharpness = new Sharpness();
  private acts: Act[] = [];
  /** Cars that get their light before anybody sees them, and how many times as quickly as in sight. */
  private readonly behind = new Set<CarScene>();
  private haste = 1;
  /** Whether something moved in the last picture. */
  private isMoving = false;
  private layout: Layout = 'whole';
  /** Where the curtain hangs, as a share of the width. */
  private curtain = 0.5;
  private size = { width: 1, height: 1 };
  private share = 0;
  private last = 0;
  private frame = 0;
  private due = true;
  /**
   * Whether it knows how large everything is that lies over it. That is measured right before a picture and not at once:
   * where one panel takes the place of another there is none for a moment, and the car would be drawn for that window.
   */
  private isMeasured = true;
  private readonly sizes = new ResizeObserver(() => (this.isMeasured = false));

  constructor() {
    this.canvas.className = styles.canvas;
    this.canvas.style.visibility = 'hidden'; // black until something has been drawn
    this.canvas.setAttribute('role', 'img');
    this.canvas.setAttribute('aria-label', t('3D model of the car'));
    try {
      // Opaque: leaves that cover only part of a pixel would let the page shine through.
      const context = this.canvas.getContext('webgl2', { alpha: false, antialias: true, powerPreference: 'high-performance' }) ?? undefined;
      this.renderer = new WebGLRenderer({ canvas: this.canvas, context, antialias: true, powerPreference: 'high-performance' });
    } catch (error) {
      throw new Failing(t('This browser could not start 3D graphics (WebGL).'), { cause: error });
    }
    this.renderer.toneMapping = NeutralToneMapping;
    this.renderer.setScissorTest(true);
    this.lamps = new Lamps(this.renderer);
    this.reliefs = new Reliefs(this.renderer);
    this.canvas.addEventListener('webglcontextrestored', () => {
      this.lamps.draw();
      this.reliefs.draw();
      for (const photos of this.photos.values()) photos.forget();
      for (const { scene } of this.acts) scene.restore();
      this.redraw();
    });
  }

  // On the page

  /** Puts the canvas behind everything else in `host`, and draws. */
  enter(host: HTMLElement, covers: Covers) {
    host.prepend(this.canvas);
    this.covers = covers;
    covers.onChange = () => (this.isMeasured = false);
    this.sizes.observe(this.canvas);
    this.last = performance.now();
    const draw = (time: number) => {
      this.frame = requestAnimationFrame(draw);
      this.draw(time);
    };
    cancelAnimationFrame(this.frame);
    draw(this.last);
  }

  /** The page is left. Nothing is drawn any more. */
  leave() {
    cancelAnimationFrame(this.frame);
    this.sizes.disconnect();
    if (this.covers) this.covers.onChange = () => {};
    this.covers = null;
    for (const { pane } of this.acts) pane.remove();
    this.canvas.remove();
  }

  /** Shows these cars, from left to right or from the top down. */
  show(acts: Act[], layout: Layout = 'whole') {
    for (const { pane } of this.acts) pane.remove();
    this.acts = acts;
    this.layout = layout;
    for (const { scene } of acts) this.behind.delete(scene);
    this.canvas.after(...acts.map(({ pane }) => pane));
    this.measure();
  }

  /** Draws the curtain to a share of the width. */
  drawCurtain(share: number) {
    this.curtain = Math.min(1, Math.max(0, share));
    this.redraw();
  }

  /** Lights a car that nobody sees yet. Resolves once that is done, so that it doesn't change any more under the eyes of whoever looks at it. */
  async warmUp(scene: CarScene, signal: AbortSignal) {
    this.behind.add(scene);
    signal.addEventListener('abort', () => this.behind.delete(scene));
    while (!scene.isLit && !signal.aborted) await new Promise((resolve) => setTimeout(resolve, 0));
  }

  redraw() {
    this.due = true;
  }

  private measure() {
    this.isMeasured = true;
    const { clientWidth: width, clientHeight: height } = this.canvas;
    if (!width || !height) return; // hidden for a moment
    this.size = { width, height };
    this.share = 0;
    const windows = this.acts.map((_, i) => this.windowOf(i));
    const free = this.freeIn(windows);
    this.acts.forEach((act, i) => {
      const { x, y, width: wide, height: high } = windows[i];
      Object.assign(act.pane.style, { left: `${x}px`, top: `${y}px`, width: `${wide}px`, height: `${high}px` });
      act.resize(windows[i], free[i]);
    });
    this.redraw();
  }

  /** What nothing lies over in each of these windows, counted from its corner. Two cars are as large as each other, and beside each other also as high up. */
  private freeIn(windows: Window[]): Window[] {
    const all = windows.map((window) => this.covers!.freeOf(window));
    const isRow = windows.every(({ y }) => y === windows[0].y);
    const top = Math.max(...all.map(({ y }) => y));
    const height = isRow ? Math.min(...all.map(({ y, height: high }) => y + high)) - top : Math.min(...all.map(({ height: high }) => high));
    return all.map((free) => ({ ...free, ...(isRow && { y: top }), height: Math.max(height, 1) }));
  }

  /** The part of the canvas that belongs to one of the cars. Behind a curtain each has all of it. */
  private windowOf(i: number): Window {
    const { width, height } = this.size;
    if (this.layout !== 'beside') return { x: 0, y: 0, width, height };
    if (width < height) return { x: 0, y: Math.round((i * height) / 2), width, height: Math.round(height / 2) };
    return { x: Math.round((i * width) / 2), y: 0, width: Math.round(width / 2), height };
  }

  /** Where one of them is drawn within its window. */
  private clipOf(i: number): Window {
    const window = this.windowOf(i);
    if (this.layout !== 'curtain') return window;
    const at = Math.round(window.width * this.curtain);
    return i ? { ...window, x: at, width: window.width - at } : { ...window, width: at };
  }

  private draw(time: number) {
    const { acts, behind } = this;
    if (!this.isMeasured) this.measure();
    const seconds = Math.min((time - this.last) / 1000, LONGEST);
    this.last = time;
    // As much of it at once as doesn't hold up what one sees moving meanwhile
    if (!this.isMoving) this.haste = HASTE;
    else this.haste = !behind.size || seconds > SMOOTH ? 1 : Math.min(this.haste * 2, HASTE);
    for (const scene of behind) scene.shineBehind(this.haste);
    const moved = acts.map((act) => act.move(seconds, time));
    // Only draw when something changed, to leave the battery alone.
    const [wasMoving, isMoving] = [this.isMoving, moved.some(Boolean)];
    this.isMoving = isMoving;
    const isLit = acts.map(({ scene }) => scene.shine(seconds)).some(Boolean);
    // A single new picture is sharp at once. Only what goes on moving may have to be coarser.
    const sharp = isMoving && wasMoving ? this.sharpness.moving() : 1;
    if (isMoving || isLit || this.due || (sharp !== this.share && acts.length)) {
      this.due = false;
      this.setShare(sharp);
      const { height } = this.size;
      const flipped = ({ x, y, width, height: high }: Window) => [x, height - y - high, width, high] as const; // the graphics card counts from below
      acts.forEach(({ scene }, i) => {
        this.renderer.setViewport(...flipped(this.windowOf(i)));
        this.renderer.setScissor(...flipped(this.clipOf(i)));
        scene.draw(seconds, this.windowOf(i).height * this.renderer.getPixelRatio());
      });
      if (acts.length) this.canvas.style.visibility = '';
    }
    acts.forEach((act, i) => act.settle(moved[i], time));
  }

  /** Draws this share of the pixels across that a sharp picture has. */
  private setShare(share: number) {
    if (share === this.share) return;
    this.share = share;
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2) * share);
    this.renderer.setSize(this.size.width, this.size.height, false);
  }

  // What cars share

  private readonly photos = new Map<string, Photos>();

  /**
   * What the owner's photos show of the surfaces, in these files, for a car that `signal` takes down. They are large, so
   * of those that no car needs only the last ones are kept.
   */
  photosIn(urls: string[], signal: AbortSignal): Photos {
    const key = urls.join();
    const photos = this.photos.get(key) ?? new Photos(this.renderer, urls);
    if (urls.length) this.photos.set(key, photos);
    photos.users++;
    signal.addEventListener('abort', () => {
      photos.users--;
      if (!urls.length) return photos.dispose();
      for (const [other, { users }] of this.photos) {
        if (users || other === key) continue;
        this.photos.get(other)!.dispose();
        this.photos.delete(other);
      }
    });
    return photos;
  }

  /** Gives the graphics card the room back that a batch takes there. three.js does that for a geometry that it has drawn. */
  private forget({ attributes, index, shade }: Batch) {
    const { renderer } = this;
    const last = new Scene();
    for (const corners of [index, shade?.index]) {
      if (!corners) continue;
      const geometry = Object.assign(new BufferGeometry(), { attributes: { ...attributes } }).setIndex(corners);
      geometry.setDrawRange(0, 0);
      last.add(Object.assign(new Mesh(geometry, new MeshBasicMaterial()), { frustumCulled: false }));
    }
    const nowhere = new WebGLRenderTarget(1, 1);
    const before = renderer.getRenderTarget();
    renderer.setRenderTarget(nowhere);
    renderer.render(last, new Camera());
    renderer.setRenderTarget(before);
    nowhere.dispose();
    for (const { geometry, material } of last.children as Mesh<BufferGeometry, MeshBasicMaterial>[]) {
      geometry.dispose();
      material.dispose();
    }
  }

  dispose() {
    this.leave();
    for (const thing of [this.store, this.lamps, this.reliefs, ...this.photos.values(), this.renderer]) thing.dispose();
    this.renderer.forceContextLoss();
  }
}
