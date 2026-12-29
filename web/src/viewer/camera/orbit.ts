// The camera of the whole-car page: it turns around whatever was grabbed, above the car or underneath.

import { Box3, MathUtils, type PerspectiveCamera, Vector3 } from 'three';
import { axes, copyOf, easeInOut, FlyingCamera, middleOf, type Pose, type Rect, upright, type View } from './flying';
import type { Steerable } from './input';

const { clamp, degToRad } = MathUtils;

const FIELD = degToRad(45); // see FlyingCamera
const TURN = degToRad(0.3); // per pixel dragged
const STEEPEST = degToRad(2); // from straight up or down
const CLOSEST = 0.12; // metres to the spot being zoomed at
const FARTHEST = { ball: 40, map: 400 };
const MARGIN = { wide: 0.94, tall: 0.76 }; // how much of the view a whole may fill. Names need as much room beside it in a narrow one
const STRAIGHT_DOWN = 0.0001; // or it would not be known which way is up
const LONG_LENS = degToRad(8); // for a map: hardly anything is seen from the side
const BALL_SIZE = 0.6; // how much of the view a part fills when flying to it
const SEATED = 0.001; // metres from the eye to what it turns around
const [NARROWEST, WIDEST] = [degToRad(4), degToRad(100)]; // of a view from a seat

/** Where to look from, as in View. */
export type Side = Pick<View, 'azimuth' | 'polar'>;

/** What the opening view shows, and from which side. */
interface Home extends Side {
  center: Vector3;
  /** Of the ball that should fill the height of a wide window, and of the one that should fill the width of a tall one. */
  radius: { wide: number; tall: number };
}

export class Orbit extends FlyingCamera implements Steerable {
  /** The spot that the current gesture started on. */
  private readonly anchor = new Vector3();
  private atHome = true;
  /** Finds the view anew when the window changes, until the user moves on from it. */
  private frame: (() => View) | null = null;
  /** Looks straight down, on something as flat as a map: a finger moves that instead of turning it. */
  private flat = false;
  /** Sits somewhere and only turns its head. */
  private seated = false;

  constructor(
    camera: PerspectiveCamera,
    private readonly pick: (x: number, y: number) => Vector3 | null,
    private readonly home: Home,
  ) {
    super(camera, FIELD, { target: home.center, azimuth: home.azimuth, polar: home.polar, distance: 1 });
  }

  override resize(width: number, height: number, area: Rect) {
    // What was seen in a window of another shape is no place to fly from.
    if (width !== this.size.width || height !== this.size.height) {
      this.leave();
      this.flight = null;
    }
    super.resize(width, height, area);
    if (this.atHome) this.jump(this.openingView());
    else if (this.frame) this.jump(this.frame());
  }

  /** Looks from where another one does, with the same lens, and flies on where that does. */
  take(other: Orbit) {
    const { goal, now, drawn, isSeen, flight, field, atHome, flat, seated } = other;
    Object.assign(this, { goal: copyOf(goal), now: copyOf(now), drawn, isSeen, flight: flight && { ...flight }, field, atHome, flat, seated, frame: null, changed: true });
  }

  /** Whose view it had last. */
  private seen: Pose | null = null;

  /** Looks from where another one does, on a window of the same size, in the middle of what is free there. Returns whether that has moved. */
  goWith({ drawn, area }: Orbit): boolean {
    if (this.seen === drawn && !this.changed) return false;
    this.seen = drawn;
    this.changed = false;
    this.apply({ ...drawn, center: middleOf(this.area).sub(middleOf(area)).add(drawn.center) });
    return true;
  }

  /** Flies back to the opening view. */
  reset() {
    this.leaveMap();
    this.atHome = true;
    this.jump(this.openingView());
    this.fly(0.9, easeInOut);
  }

  /** Flies to a view of a whole, which is found anew when the window changes. */
  private show(frame: () => View) {
    this.atHome = false;
    this.frame = frame;
    this.jump(frame());
    this.fly(1, easeInOut);
  }

  /** Flies to where all these points are in view, seen from one side. */
  showAll(points: Vector3[], side: Side) {
    this.leaveMap();
    this.show(() => this.viewOfAll(points, side));
  }

  /** The same at once and without a flight, for a whole that is growing. Not when the user has gone closer. */
  keepAll(points: Vector3[]) {
    if (!this.frame) return;
    const frame = () => this.viewOfAll(points, this.goal);
    this.frame = frame;
    this.goal = frame();
  }

  private viewOfAll(points: Vector3[], { azimuth, polar }: Side): View {
    const { right, up, back } = axes(upright(azimuth, polar));
    const target = new Box3().setFromPoints(points).getCenter(new Vector3());
    const { width, height } = this.area;
    const wide = (width / 2) * (width > height ? MARGIN.wide : MARGIN.tall);
    const high = (height / 2) * MARGIN.wide;
    const distances = points.map((point) => {
      const way = point.clone().sub(target);
      return way.dot(back) + this.focal() * Math.max(Math.abs(way.dot(right)) / wide, Math.abs(way.dot(up)) / high);
    });
    return { target, azimuth, polar, distance: clamp(Math.max(...distances), CLOSEST, FARTHEST.ball) };
  }

  /** Flies to where something flat on the floor is seen like a map. `size` is its length and width as they are seen. */
  showMap(size: () => { wide: number; high: number; azimuth: number }) {
    this.flat = true;
    this.field = LONG_LENS;
    this.show(() => {
      const { wide, high, azimuth } = size();
      const { width, height } = this.area;
      return { target: new Vector3(), azimuth, polar: STRAIGHT_DOWN, distance: Math.max(wide / width, high / height) * this.focal() };
    });
  }

  private leaveMap() {
    this.flat = this.seated = false;
    this.field = FIELD;
    this.frame = null;
  }

  /** Takes a seat, and looks to one side from there, at once. */
  sit(at: Vector3, side: Side, field: number) {
    this.leaveMap();
    this.atHome = false;
    this.seated = true;
    this.field = field;
    this.flight = null;
    this.jump({ ...side, target: at, distance: SEATED });
  }

  /** Stands beside something that moves along with it, at once. */
  standBeside(view: View, field: number) {
    this.leaveMap();
    this.atHome = false;
    this.field = field;
    this.flight = null;
    this.jump(view);
  }

  /** Stands beside a ball that moves along with it, at once, and keeps that as large as what is free allows. */
  standAt(target: Vector3, radius: number, side: Side, field: number) {
    this.standBeside({ ...side, target, distance: 1 }, field);
    this.frame = () => ({ ...this.goal, target, distance: this.distanceFor(radius, 1) });
    this.jump(this.frame());
  }

  /** How much is in view, as an angle across the longer side of the window. */
  setField(field: number) {
    this.field = clamp(field, NARROWEST, WIDEST);
    this.changed = true;
  }

  /** The same across its width. */
  setWidth(field: number) {
    const { width, height } = this.size;
    this.setField(2 * Math.atan(Math.tan(field / 2) * Math.max(1, height / width)));
  }

  /** Flies to where the whole car is seen from another side. */
  lookFrom(side: Side) {
    this.leaveMap();
    this.atHome = false;
    this.jump({ ...this.openingView(), ...side });
    this.fly(0.9, easeInOut);
  }

  /** Flies until a ball around something fills a share of the view, seen from the side it is on now or from another, or as far as it may be. */
  showBall(center: Vector3, radius: number, share = BALL_SIZE, side: Partial<Side> = {}, farthest = FARTHEST.ball) {
    this.atHome = false;
    this.frame = null;
    this.jump({ ...this.goal, ...side, target: center, distance: Math.min(this.distanceFor(radius, share), farthest) });
    this.fly(0.8, easeInOut);
  }

  /** The same for as much as fits into what is free, also after that has changed. */
  keepBall(target: Vector3, radius: number, side: Side) {
    this.leaveMap();
    this.goal = { ...this.goal, ...side };
    this.show(() => ({ ...this.goal, target, distance: this.distanceFor(radius, 1) }));
  }

  /** Where the camera is once it has arrived. */
  get eye(): Vector3 {
    const { target, azimuth, polar, distance } = this.goal;
    return axes(upright(azimuth, polar)).back.multiplyScalar(distance).add(target);
  }

  private openingView(): View {
    const { center, radius, azimuth, polar } = this.home;
    const { width, height } = this.area;
    // An almost square window, like the half of a phone, needs both.
    const distance = Math.max(radius.wide / height, radius.tall / width) * 2 * this.focal();
    return { target: center, azimuth, polar, distance: Math.min(distance, FARTHEST.ball) };
  }

  /** From how far away a ball of this size fills a share of the view. */
  private distanceFor(radius: number, share: number): number {
    const room = Math.min(this.area.width, this.area.height) / 2;
    return clamp((radius * this.focal()) / (room * share), CLOSEST * 2, FARTHEST.ball);
  }

  grab(x: number, y: number) {
    if (this.seated) return;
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
    if (this.flat) return this.pan(0, 0, dx, dy);
    const { goal, anchor } = this;
    if (this.seated) {
      // What one sees goes along with the finger.
      const way = 1 / this.focal();
      goal.azimuth += dx * way;
      goal.polar = clamp(goal.polar + dy * way, STEEPEST, Math.PI - STEEPEST);
      return;
    }
    const before = upright(goal.azimuth, goal.polar).invert();
    goal.azimuth -= dx * TURN;
    goal.polar = clamp(goal.polar - dy * TURN, STEEPEST, Math.PI - STEEPEST);
    const turned = upright(goal.azimuth, goal.polar).multiply(before);
    goal.target.sub(anchor).applyQuaternion(turned).add(anchor);
  }

  pan(fromX: number, fromY: number, toX: number, toY: number) {
    if (this.seated) return;
    this.frame = null;
    const { right, up } = axes(upright(this.goal.azimuth, this.goal.polar));
    const size = this.goal.distance / this.focal(); // of a pixel, at the depth of what was grabbed
    this.goal.target.addScaledVector(right, (fromX - toX) * size).addScaledVector(up, (toY - fromY) * size);
  }

  /** Moves towards the spot the gesture started on (scale < 1) or away from it. */
  zoom(scale: number) {
    if (this.seated) return this.setField(this.field * scale);
    this.frame = null;
    const { goal, anchor } = this;
    const { back } = axes(upright(goal.azimuth, goal.polar));
    const away = goal.target.clone().addScaledVector(back, goal.distance).distanceTo(anchor);
    const part = clamp(away * scale, CLOSEST, this.flat ? FARTHEST.map : FARTHEST.ball) / away;
    goal.target.sub(anchor).multiplyScalar(part).add(anchor);
    goal.distance *= part;
  }
}
