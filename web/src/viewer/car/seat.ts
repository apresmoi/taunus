// What somebody sees who sits in the car out on the road: which of its pieces at all, so that the engine behind the dashboard
// need not be drawn, and what is behind it in the three mirrors.

import { Frustum, Matrix4, PerspectiveCamera, type Scene, Sphere, Vector3, type WebGLRenderer } from 'three';
import { type Glass, type mirrorUniforms, Mirrors } from '../look/mirror';
import { isInCabin } from './cabin';
import type { Crowd } from './crowd';

/** A piece of the car: its number in the crowd, how far it reaches from its middle, and where that is. */
interface Thing {
  number: number;
  shape: { half: number[] };
  home: Matrix4;
}

/** The glass of a mirror: which one it is, its number in the crowd, and its middle. */
export interface Hanging {
  name: Glass;
  number: number;
  middle: Vector3;
}

/** Which parts have such a glass. */
export const GLASS_OF: Record<string, Glass> = { 'inside-mirror-glass': 'inside', 'driver-door-mirror': 'left', 'passenger-door-mirror': 'right' };

const MOVES = 0.12; // metres of the head, after which one looks around anew
const SMALL = 0.045; // metres
const PIXELS = 700; // of a glance, which is this wide:
const WIDE = 95; // degrees
const vectors = (...rows: number[][]) => rows.map((row) => new Vector3(...row));
const WAYS = vectors([0, 0, 1], [1, 0, 0], [0, 0, -1], [-1, 0, 0], [0, 1, 0.01], [0, -1, 0.01]);
const SWAYS = vectors([0, 0, 0], [0.05, 0, 0], [-0.05, 0, 0], [0, 0.04, 0], [0, -0.04, 0], [0, 0, 0.06]);

export class Seat {
  /** Where the eyes were when they began to look around, which pieces they have seen since, and in how many glances. */
  private readonly from = new Vector3();
  private seen = new Uint8Array();
  private glances = 0;
  private mirrors: Mirrors | null = null;
  /** Whose turn it is among the mirrors on the doors. */
  private turn = 0;

  constructor(private readonly renderer: WebGLRenderer, private readonly scene: Scene, private readonly crowd: Crowd, private readonly uniforms: ReturnType<typeof mirrorUniforms>) {}

  /** Something has moved or opened: everything may be seen again. */
  forget() {
    this.crowd.fromSeat = null;
    this.glances = 0;
  }

  /** Nobody sits in the car any more. From outside its mirrors mirror what is around it, like everything that shines. */
  leave() {
    this.forget();
    this.mirrors?.close();
  }

  /** Takes one glance before each picture until it is clear what can be seen from here. */
  lookAround(eye: Vector3, things: Thing[]) {
    const { crowd, from, renderer } = this;
    if (from.distanceTo(eye) > MOVES) this.forget();
    if (crowd.fromSeat) return;
    if (!this.glances) {
      from.copy(eye);
      // Small things turn into sight, such as needles and what the steering wheel hides.
      this.seen = Uint8Array.from(things, ({ shape: { half }, home }) => Number(Math.hypot(...half) < SMALL && isInCabin(new Vector3().setFromMatrixPosition(home))));
    }
    const look = new PerspectiveCamera(WIDE, 1, 0.03, 30);
    // The head sways, and finds other gaps to look through.
    look.position.copy(from).add(SWAYS[Math.floor(this.glances / WAYS.length)]);
    look.lookAt(WAYS[this.glances % WAYS.length].clone().add(look.position));
    look.updateMatrixWorld(true);
    // It is much wider than what one sees on the screen, but the shapes have to be as exact.
    const numbers = crowd.numbersIn(renderer, look, PIXELS, PIXELS, 2 * renderer.domElement.height);
    for (let i = 0; i < numbers.length; i += 4) {
      const number = numbers[i] + 256 * numbers[i + 1];
      if (number) this.seen[number - 1] = 1;
    }
    this.glances++;
    if (this.glances === WAYS.length * SWAYS.length) crowd.fromSeat = this.seen;
  }

  /** Shows what is behind in the mirrors that are in sight: always in the one over the windscreen, by turns in those on the doors. */
  lookInMirrors(eye: Vector3, camera: PerspectiveCamera, glasses: Hanging[]) {
    const { crowd, renderer, scene } = this;
    this.mirrors ??= new Mirrors(renderer, this.uniforms);
    const view = new Frustum().setFromProjectionMatrix(new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const inSight = glasses.filter(({ middle }) => view.intersectsSphere(new Sphere(middle, 0.1)));
    const outside = inSight.filter(({ name }) => name !== 'inside');
    const due = inSight.filter(({ name }) => name === 'inside');
    if (outside.length) due.push(outside[this.turn++ % outside.length]);
    // They also show what one doesn't see from the seat, such as the side of the car.
    const { fromSeat } = crowd;
    crowd.fromSeat = null;
    for (const { name, number, middle } of due) {
      this.mirrors.look(name, eye, middle, number, (behind, target) => {
        crowd.choose(behind, target.height);
        renderer.setRenderTarget(target);
        renderer.render(scene, behind);
      });
    }
    crowd.fromSeat = fromSeat;
  }

  dispose() {
    this.mirrors?.dispose();
  }
}
