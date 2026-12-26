// The camera of the whole-car page: it turns around whatever was grabbed, above the car or underneath.

import { MathUtils, type PerspectiveCamera, Vector3 } from 'three';
import { axes, easeInOut, FlyingCamera, type Rect, upright, type View } from './flying';
import type { Steerable } from './input';

const { clamp, degToRad } = MathUtils;

const FIELD = degToRad(45); // see FlyingCamera
const TURN = degToRad(0.3); // per pixel dragged
const STEEPEST = degToRad(2); // from straight up or down
const CLOSEST = 0.12; // metres to the spot being zoomed at
const FARTHEST = 12;
const BALL_SIZE = 0.6; // how much of the view a part fills when flying to it

/** Where to look from, as in View. */
export type Side = Pick<View, 'azimuth' | 'polar'>;

/** What the opening view shows, and from which side. */
interface Home extends Side {
  center: Vector3;
  /** Of the ball that should fill the view, in a wide window and in a tall one. */
  radius: { wide: number; tall: number };
}

export class Orbit extends FlyingCamera implements Steerable {
  /** The spot that the current gesture started on. */
  private readonly anchor = new Vector3();
  private atHome = true;

  constructor(
    camera: PerspectiveCamera,
    private readonly pick: (x: number, y: number) => Vector3 | null,
    private readonly home: Home,
  ) {
    super(camera, FIELD, { target: home.center, azimuth: home.azimuth, polar: home.polar, distance: 1 });
  }

  override resize(width: number, height: number, area: Rect) {
    super.resize(width, height, area);
    if (this.atHome) this.jump(this.openingView());
  }

  /** Flies back to the opening view. */
  reset() {
    this.atHome = true;
    this.jump(this.openingView());
    this.fly(0.9, easeInOut);
  }

  /** Flies to where the whole car is seen from another side. */
  lookFrom(side: Side) {
    this.atHome = false;
    this.jump({ ...this.openingView(), ...side });
    this.fly(0.9, easeInOut);
  }

  /** Flies until a ball around something fills a share of the view, seen from the side it is on now or from another. */
  showBall(center: Vector3, radius: number, share = BALL_SIZE, side: Partial<Side> = {}) {
    this.atHome = false;
    this.jump({ ...this.goal, ...side, target: center, distance: this.distanceFor(radius, share) });
    this.fly(0.8, easeInOut);
  }

  private openingView(): View {
    const { center, radius, azimuth, polar } = this.home;
    const { width, height } = this.area;
    return { target: center, azimuth, polar, distance: this.distanceFor(width > height ? radius.wide : radius.tall, 1) };
  }

  /** From how far away a ball of this size fills a share of the view. */
  private distanceFor(radius: number, share: number): number {
    const room = Math.min(this.area.width, this.area.height) / 2;
    return clamp((radius * this.focal()) / (room * share), CLOSEST * 2, FARTHEST);
  }

  grab(x: number, y: number) {
    const { target, rotation } = this.drawn;
    const { back } = axes(rotation);
    const { position } = this.camera;
    this.anchor.copy(this.pick(x, y) ?? target);
    // Keeps the picture, but measures it from the depth of what was grabbed.
    const distance = Math.max(position.clone().sub(this.anchor).dot(back), CLOSEST);
    this.jump({
      target: position.clone().addScaledVector(back, -distance),
      azimuth: this.flight ? Math.atan2(back.x, back.z) : this.now.azimuth,
      polar: this.flight ? Math.acos(clamp(back.y, -1, 1)) : this.now.polar,
      distance,
    });
    this.flight = null;
    this.atHome = false;
  }

  turn(dx: number, dy: number) {
    const { goal, anchor } = this;
    const before = upright(goal.azimuth, goal.polar).invert();
    goal.azimuth -= dx * TURN;
    goal.polar = clamp(goal.polar - dy * TURN, STEEPEST, Math.PI - STEEPEST);
    const turned = upright(goal.azimuth, goal.polar).multiply(before);
    goal.target.sub(anchor).applyQuaternion(turned).add(anchor);
  }

  pan(fromX: number, fromY: number, toX: number, toY: number) {
    const { right, up } = axes(upright(this.goal.azimuth, this.goal.polar));
    const size = this.goal.distance / this.focal(); // of a pixel, at the depth of what was grabbed
    this.goal.target.addScaledVector(right, (fromX - toX) * size).addScaledVector(up, (toY - fromY) * size);
  }

  /** Moves towards the spot the gesture started on (scale < 1) or away from it. */
  zoom(scale: number) {
    const { goal, anchor } = this;
    const { back } = axes(upright(goal.azimuth, goal.polar));
    const away = goal.target.clone().addScaledVector(back, goal.distance).distanceTo(anchor);
    const part = clamp(away * scale, CLOSEST, FARTHEST) / away;
    goal.target.sub(anchor).multiplyScalar(part).add(anchor);
    goal.distance *= part;
  }
}
