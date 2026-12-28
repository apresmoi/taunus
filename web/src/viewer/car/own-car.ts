// Somebody's own car as it really looks: what lies over its paint, what is on its seats, and the brush that puts it there.

import type { OwnTaunus } from '../../data/own-taunus';
import { Color } from 'three';
import type { Mark, PhotoSkin } from '../look/skin';
import type { CarScene } from './car-scene';
import type { Shot } from './match';

export interface Brush {
  mark: Mark | 'nothing';
  /** Metres on the car. */
  radius: number;
}

export class OwnCar {
  private brush: Brush | null = null;
  private onPainted: (marks: Uint8Array) => void = () => {};
  private shown: OwnTaunus | null = null;

  constructor(private readonly scene: CarScene, private readonly redraw: () => void) {}

  /** While there is a brush, a mouse or a finger on the bodywork paints. Beside the car it turns that as ever. */
  take(brush: Brush | null) {
    this.brush = brush;
  }

  get isPainting(): boolean {
    return this.brush !== null;
  }

  /** `onPainted` gets everything that lies on the paint, whenever a stroke has ended. */
  answer(onPainted: (marks: Uint8Array) => void) {
    this.onPainted = onPainted;
  }

  show(own: OwnTaunus | null) {
    const { scene: { skin }, shown } = this;
    if (own) {
      if (own.marks !== shown?.marks) {
        if (own.marks) skin.painted = own.marks;
        else skin.clear();
      }
      if (own.laid !== shown?.laid) skin.setLaid(own.laid ?? null);
      for (const which of ['seats', 'doors'] as const) {
        const cover = own[which];
        if (cover && cover !== shown?.[which]) skin.setCover(which, cover);
      }
      skin.uniforms.otherColor.value.setFromColor(new Color(own.other));
    }
    this.scene.setOwned(own && { tired: own.tired, dust: own.dust, seats: Boolean(own.seats), doors: Boolean(own.doors) });
    this.shown = own;
    this.redraw();
  }

  /** Lays a photo on the bodywork that was taken from there. */
  lay(photo: HTMLCanvasElement, shot: Shot, paint: string, everything: boolean): PhotoSkin {
    const laid = this.scene.lay(photo, shot, { paint: new Color(paint), everything, before: this.shown?.laid ?? null });
    this.redraw();
    return laid;
  }

  /** Puts rust or mud where it gathers on every car. */
  gather(mark: 'rust' | 'mud', much: number) {
    const { skin, arches } = this.scene;
    skin.gather(mark, much, arches);
    this.keep();
  }

  clean() {
    this.scene.skin.clear();
    this.keep();
  }

  private keep() {
    const marks = this.scene.skin.painted;
    if (this.shown) this.shown = { ...this.shown, marks }; // which is on the car already
    this.redraw();
    this.onPainted(marks);
  }

  /** Paints on the bodywork at a window position. Returns whether there is any. */
  private paintAt(x: number, y: number): boolean {
    const spot = this.brush && this.scene.paintAt(x, y);
    if (!spot) return false;
    this.scene.skin.stamp(spot.at, spot.facing, this.brush!.radius, this.brush!.mark, this.brush!.mark === 'rust' ? 0.75 : 1);
    this.redraw();
    return true;
  }

  /** Lets the brush have what happens on the canvas before the camera gets it. */
  listen(canvas: HTMLCanvasElement, signal: AbortSignal) {
    const around = canvas.parentElement!;
    let painting: { id: number; x: number; y: number } | null = null;
    const options = { capture: true, signal };
    around.addEventListener('pointerdown', (event) => {
      if (!this.brush || event.target !== canvas) return;
      if (painting) {
        painting = null; // a second finger wants to turn or to zoom
        return this.keep();
      }
      if (event.button || event.shiftKey || !event.isPrimary || !this.paintAt(event.clientX, event.clientY)) return;
      event.stopPropagation();
      canvas.setPointerCapture(event.pointerId);
      painting = { id: event.pointerId, x: event.clientX, y: event.clientY };
    }, options);
    around.addEventListener('pointermove', (event) => {
      if (event.pointerId !== painting?.id) return;
      event.stopPropagation();
      const [dx, dy] = [event.clientX - painting.x, event.clientY - painting.y];
      const steps = Math.ceil(Math.hypot(dx, dy) / STEP);
      for (let i = 1; i <= steps; i++) this.paintAt(painting.x + (dx * i) / steps, painting.y + (dy * i) / steps);
      if (steps) painting = { id: painting.id, x: event.clientX, y: event.clientY };
    }, options);
    for (const kind of ['pointerup', 'pointercancel'] as const) {
      around.addEventListener(kind, (event) => {
        if (event.pointerId !== painting?.id) return;
        event.stopPropagation();
        painting = null;
        this.keep();
      }, options);
    }
  }
}

const STEP = 6; // pixels from one dab of the brush to the next
