// What the cameras of all pages have in common: views that follow the pointer smoothly, and flights
// from one view to another.

import { MathUtils, type PerspectiveCamera, Quaternion, Vector2, Vector3 } from 'three';

const { lerp, radToDeg } = MathUtils;

const GLIDE = 0.07; // seconds; how softly the camera follows the pointer
const [NEAR, FAR, FAR_OFF] = [0.02, 60, 35]; // metres

/** An area of the window, in CSS pixels. */
export interface Rect {
  x: number;
  y: number;
  width: number;
  height: number;
}

/**
 * A view, described by the point it looks at. Going from one to another part by
 * part swings the camera around that point, so the model stays in sight.
 */
export interface Pose {
  target: Vector3;
  /** Camera to world; the camera looks along its own -Z. */
  rotation: Quaternion;
  distance: number;
  /** Focal length, in CSS pixels. */
  focal: number;
  /** Where the target appears in the window, in CSS pixels. */
  center: Vector2;
}

/** An upright view. Azimuth 0 looks from the front of the car; polar 0 looks straight down, 90 degrees level. */
export interface View {
  target: Vector3;
  azimuth: number;
  polar: number;
  distance: number;
}

interface Flight {
  from: Pose;
  /** The destination at the start. The user may move it during the flight. */
  to: Pose;
  elapsed: number;
  seconds: number;
  ease: (t: number) => number;
  /** Whether the user is moving the destination. */
  steered: boolean;
  onArrive?: () => void;
}

export const easeInOut = (t: number) => (t < 0.5 ? 4 * t ** 3 : 1 - 4 * (1 - t) ** 3);
export const easeOut = (t: number) => 1 - (1 - t) ** 3;
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

export abstract class FlyingCamera {
  /** Called when the user moves away from a view set with `hold`. */
  onRelease: () => void = () => {};

  // What the user steers is `goal`; `now` follows it smoothly.
  protected goal: View;
  protected now: View;

  protected held: (() => Pose) | null = null;
  protected flight: Flight | null = null;
  protected drawn: Pose;
  /** Whether there has been a picture from there yet. */
  protected isSeen = false;

  protected size = { width: 1, height: 1 };
  protected area: Rect = { x: 0, y: 0, width: 1, height: 1 };
  protected changed = true;

  /** `field` is the angle of view across the longer side of the window. */
  protected constructor(
    protected readonly camera: PerspectiveCamera,
    protected field: number,
    start: View,
  ) {
    this.goal = copyOf(start);
    this.now = copyOf(start);
    this.drawn = this.poseOf(start);
  }

  /** `area` is the part of the window to center the model in. */
  resize(width: number, height: number, area: Rect) {
    this.size = { width, height };
    this.area = area;
    this.changed = true;
  }

  /** Moves the camera on by some seconds. Returns whether the picture changed. */
  update(seconds: number): boolean {
    let moving = this.follow(1 - Math.exp(-seconds / GLIDE));
    let pose = this.destination();
    if (this.flight) {
      this.flight.elapsed += seconds;
      const t = this.flight.elapsed < this.flight.seconds ? this.flight.elapsed / this.flight.seconds : 1;
      if (t < 1) pose = underway(this.flight, pose, 1 - this.flight.ease(t));
      else {
        this.flight.onArrive?.();
        this.flight = null;
      }
      moving = true;
    }
    if (!moving && !this.changed) return false;
    this.changed = false;
    this.apply(pose);
    return true;
  }

  protected destination(): Pose {
    return this.held ? this.held() : this.poseOf(this.now);
  }

  protected apply(pose: Pose) {
    const { camera } = this;
    const { width, height } = this.size;
    this.drawn = pose;
    this.isSeen = true;
    camera.quaternion.copy(pose.rotation);
    camera.position.set(0, 0, pose.distance).applyQuaternion(pose.rotation).add(pose.target);
    camera.fov = radToDeg(2 * Math.atan(height / 2 / pose.focal));
    // From far away through a long lens, close things need not be drawn, and distant ones must be told apart.
    camera.near = pose.distance > FAR_OFF ? pose.distance / 4 : NEAR;
    camera.far = Math.max(FAR, pose.distance * 2);
    camera.setViewOffset(width, height, width / 2 - pose.center.x, height / 2 - pose.center.y, width, height);
    camera.updateMatrixWorld();
  }

  protected poseOf(view: View): Pose {
    return {
      target: view.target.clone(),
      rotation: upright(view.azimuth, view.polar),
      distance: view.distance,
      focal: this.focal(),
      center: middleOf(this.area),
    };
  }

  protected focal(): number {
    return Math.max(this.size.width, this.size.height) / 2 / Math.tan(this.field / 2);
  }

  /** Nobody looks for a while. What comes next is there at once. */
  leave() {
    this.isSeen = false;
  }

  /** Starts a flight from what is on screen now to the held view, or else to the free one. Where there is nothing yet, that is there at once. */
  protected fly(seconds: number, ease: Flight['ease'], steered = false, onArrive?: () => void) {
    if (reducedMotion.matches || !this.isSeen) seconds = 0;
    this.flight = { from: this.drawn, to: this.destination(), elapsed: 0, seconds, ease, steered, onArrive };
  }

  protected jump(view: View) {
    this.goal = copyOf(view);
    this.now = copyOf(view);
    this.changed = true;
  }

  /** Brings `now` closer to `goal`. Returns whether it moved. */
  private follow(part: number): boolean {
    const { now, goal } = this;
    const gap =
      now.target.distanceTo(goal.target) +
      Math.abs(now.distance - goal.distance) +
      Math.abs(now.azimuth - goal.azimuth) +
      Math.abs(now.polar - goal.polar);
    if (gap === 0) return false;
    const step = gap < 1e-5 ? 1 : part;
    now.target.lerp(goal.target, step);
    now.distance = lerp(now.distance, goal.distance, step);
    now.azimuth = lerp(now.azimuth, goal.azimuth, step);
    now.polar = lerp(now.polar, goal.polar, step);
    if (step === 1) this.now = copyOf(goal);
    return true;
  }
}

export function middleOf({ x, y, width, height }: Rect): Vector2 {
  return new Vector2(x + width / 2, y + height / 2);
}

export function copyOf(view: View): View {
  return { ...view, target: view.target.clone() };
}

/** The rotation of a level camera that looks at its target from this side. */
export function upright(azimuth: number, polar: number): Quaternion {
  const heading = new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), azimuth);
  const tilt = new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), polar - Math.PI / 2);
  return heading.multiply(tilt);
}

export function axes(rotation: Quaternion) {
  return {
    right: new Vector3(1, 0, 0).applyQuaternion(rotation),
    up: new Vector3(0, 1, 0).applyQuaternion(rotation),
    back: new Vector3(0, 0, 1).applyQuaternion(rotation),
  };
}

/**
 * The picture during a flight: the destination, plus the part that is left of
 * the difference there was at the start.
 */
function underway({ from, to }: Flight, destination: Pose, left: number): Pose {
  const turn = to.rotation.clone().invert().multiply(from.rotation);
  return {
    target: from.target.clone().sub(to.target).multiplyScalar(left).add(destination.target),
    rotation: destination.rotation.clone().multiply(new Quaternion().slerp(turn, left)),
    distance: destination.distance * (from.distance / to.distance) ** left,
    focal: destination.focal * (from.focal / to.focal) ** left,
    center: from.center.clone().sub(to.center).multiplyScalar(left).add(destination.center),
  };
}
