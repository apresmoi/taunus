// The camera of the engine page: upright orbiting over the engine bay, within limits.

import { MathUtils, type PerspectiveCamera, type Quaternion, Vector3 } from 'three';
import type { Clearance } from './clearance';
import { axes, easeInOut, easeOut, FlyingCamera, type Pose, type Rect, upright, type View } from '../camera/flying';

const { clamp, degToRad, lerp } = MathUtils;

// The opening view, from the battery corner. At a size of 1 the whole model just
// fits. In a tall window it would be small, so there its ends run off the sides.
const OPENING = {
  wide: { azimuth: degToRad(-30), polar: degToRad(42), size: 0.98 },
  tall: { azimuth: degToRad(-38), polar: degToRad(34), size: 1.4 },
};
const LOWEST = degToRad(68); // largest polar angle: 90 would be level with the ground
const CLOSEST = 0.2; // metres from the camera to the spot being zoomed at
const FARTHEST = 1.4; // times the distance of the opening view
const FIELD = degToRad(56); // see FlyingCamera
const TURN = degToRad(0.3); // per pixel dragged
const PART_SIZE = 0.62; // how much of the view a part fills when flying to it
const STRAY = 0.1; // how far off the surface the view may point, per metre of distance

/** What the camera needs to know about the model's surface. */
export interface Surface {
  /** The point seen at a window position. */
  pick(x: number, y: number): Vector3 | null;
  /** The first point from a position in a given direction. */
  pickAlong(origin: Vector3, direction: Vector3): Vector3 | null;
  closestTo(point: Vector3): Vector3;
}

export class CameraControl extends FlyingCamera {
  private home: View;
  private atHome = true;

  /** The point of the surface that the current gesture started on. */
  private anchor = new Vector3();

  /** `outline` is a sample of the points that the opening view should show. */
  constructor(
    camera: PerspectiveCamera,
    private readonly surface: Surface,
    private readonly clearance: Clearance,
    private readonly outline: Vector3[],
  ) {
    super(camera, FIELD, { target: new Vector3(), azimuth: 0, polar: 0, distance: 1 });
    this.home = this.openingView();
    this.jump(this.home);
  }

  override resize(width: number, height: number, area: Rect) {
    super.resize(width, height, area);
    this.home = this.openingView();
    if (this.atHome) this.jump(this.home);
  }

  /** Flies back to the opening view. */
  reset() {
    this.release();
    this.jump(this.home);
    this.atHome = true;
    this.fly(0.9, easeInOut);
  }

  /** Flies to a fixed view and stays there until the user moves the camera. */
  hold(pose: () => Pose, onArrive: () => void) {
    this.held = pose;
    this.atHome = false;
    this.fly(1.3, easeInOut, false, onArrive);
  }

  /** Goes from a held view to the closest upright one. */
  letGo() {
    if (!this.held) return;
    this.jump(this.uprightView());
    this.release();
    this.fly(0.8, easeInOut);
  }

  /** Flies until a point of the surface is in the middle of the view. */
  centerOn(point: Vector3) {
    this.lookAt(point, this.uprightView().distance);
  }

  /** Flies until a ball around part of the model fills a good share of the view. */
  showBall(center: Vector3, radius: number) {
    const room = Math.min(this.area.width, this.area.height) / 2;
    const distance = Math.max((radius * this.focal()) / (room * PART_SIZE), CLOSEST * 2);
    this.lookAt(this.surface.closestTo(center), distance);
  }

  private lookAt(point: Vector3, distance: number) {
    const view = this.uprightView();
    view.target.copy(point);
    view.distance = Math.min(distance, this.home.distance);
    this.keepClear(view, 'up');
    this.atHome = false;
    this.release();
    this.jump(view);
    this.fly(0.6, easeInOut);
  }

  /** Starts a gesture on whatever part of the model is at this window position. */
  grab(x: number, y: number) {
    const anchor = this.surface.pick(x, y);
    if (!this.flight?.steered) {
      const interrupted = this.held || this.flight;
      this.jump(this.uprightView());
      this.release();
      if (interrupted) this.fly(0.8, easeOut, true);
    }
    this.atHome = false;
    this.anchor.copy(anchor ?? this.goal.target);
  }

  /** Turns around the middle of the view, by a distance in pixels. */
  turn(dx: number, dy: number) {
    this.goal.azimuth -= dx * TURN;
    this.goal.polar = clamp(this.goal.polar - dy * TURN, 0, LOWEST);
    this.keepClear(this.goal, 'up');
  }

  /** Slides over the model, so that the spot under the pointer goes along with it. */
  pan(fromX: number, fromY: number, toX: number, toY: number) {
    const from = this.onAnchorPlane(fromX, fromY);
    const to = this.onAnchorPlane(toX, toY);
    this.goal.target.add(from).sub(to);
    this.keepOnModel(this.goal);
    this.keepClear(this.goal, 'back');
  }

  /** Moves towards the spot the gesture started on (scale < 1) or away from it. */
  zoom(scale: number) {
    const zoomed = (part: number): View => {
      const s = scale ** part;
      const target = this.goal.target.clone().sub(this.anchor).multiplyScalar(s).add(this.anchor);
      return { ...this.goal, target, distance: this.goal.distance * s };
    };
    // Go as far as the limits allow.
    let part = this.mayZoomTo(zoomed(1), scale) ? 1 : 0;
    if (part === 0) {
      for (let step = 0.5; step > 0.01; step /= 2) {
        if (this.mayZoomTo(zoomed(part + step), scale)) part += step;
      }
    }
    this.goal = zoomed(part);
    this.keepOnModel(this.goal);
    this.keepClear(this.goal, 'back');
  }

  protected override apply(pose: Pose) {
    super.apply(pose);
    const { position } = this.camera;
    position.y = Math.max(position.y, this.clearance.floorAt(position.x, position.z));
    this.camera.updateMatrixWorld();
  }

  /** Sees the model from the front corner, as large as the area allows. */
  private openingView(): View {
    const { azimuth, polar, size } = this.area.width > this.area.height ? OPENING.wide : OPENING.tall;
    const { right, up, back } = axes(upright(azimuth, polar));
    const slopeX = this.area.width / 2 / this.focal();
    const slopeY = this.area.height / 2 / this.focal();
    // How far the camera must stand back for each edge of the picture to clear every point.
    const edges = { left: -Infinity, right: -Infinity, top: -Infinity, bottom: -Infinity };
    for (const point of this.outline) {
      const x = point.dot(right);
      const y = point.dot(up);
      const z = point.dot(back);
      edges.right = Math.max(edges.right, z * slopeX + x);
      edges.left = Math.max(edges.left, z * slopeX - x);
      edges.top = Math.max(edges.top, z * slopeY + y);
      edges.bottom = Math.max(edges.bottom, z * slopeY - y);
    }
    const depthX = (edges.left + edges.right) / 2 / slopeX;
    const depthY = (edges.top + edges.bottom) / 2 / slopeY;
    const depth = Math.max(depthX / size, depthY / Math.min(size, 1));
    const position = new Vector3()
      .addScaledVector(right, (edges.right - edges.left) / 2)
      .addScaledVector(up, (edges.top - edges.bottom) / 2)
      .addScaledVector(back, depth);
    const target = this.surface.pickAlong(position, back.negate()) ?? new Vector3();
    return { target, azimuth, polar, distance: position.distanceTo(target) };
  }

  private release() {
    if (!this.held) return;
    this.held = null;
    this.onRelease();
  }

  /**
   * The upright view closest to what is on screen, turning around the surface in
   * the middle of it. If the picture is already upright, this is the same picture.
   */
  private uprightView(): View {
    const { rotation, center, distance } = this.drawn;
    const { position } = this.camera;
    const hit = this.surface.pick(center.x, center.y);
    const { back } = axes(rotation);
    return {
      ...closestUpright(rotation),
      target: hit ?? position.clone().addScaledVector(back, -distance),
      distance: hit?.distanceTo(position) ?? distance,
    };
  }

  /** Where the ray through a window position meets the level plane through the anchor. */
  private onAnchorPlane(x: number, y: number): Vector3 {
    const { right, up, back } = axes(upright(this.goal.azimuth, this.goal.polar));
    const { center } = this.drawn;
    const position = this.goal.target.clone().addScaledVector(back, this.goal.distance);
    const ray = back
      .multiplyScalar(-this.focal())
      .addScaledVector(right, x - center.x)
      .addScaledVector(up, center.y - y)
      .normalize();
    // Rays close to level would reach the plane very far away, if at all.
    const drop = Math.max(-ray.y, 0.25);
    const height = Math.max(position.y - this.anchor.y, 0.1);
    return ray.multiplyScalar(height / drop).setY(0);
  }

  private mayZoomTo(view: View, scale: number): boolean {
    const position = positionOf(view);
    if (position.y < this.clearance.floorAt(position.x, position.z)) return false;
    return scale < 1
      ? position.distanceTo(this.anchor) >= CLOSEST
      : position.distanceTo(this.home.target) <= this.home.distance * FARTHEST;
  }

  /** Makes the view look at the model, and from farther away at the middle of it. */
  private keepOnModel(view: View) {
    const position = positionOf(view);
    const { back } = axes(upright(view.azimuth, view.polar));
    const hit = this.surface.pickAlong(position, back.clone().negate());
    if (hit) {
      view.target = hit;
    } else {
      // Find where the line of sight passes closest to the model, and move that much closer.
      let miss = Infinity;
      const shift = new Vector3();
      for (let height = 0; height < Math.min(position.y, 0.8); height += 0.1) {
        const point = position.clone().addScaledVector(back, (height - position.y) / back.y);
        const toModel = this.surface.closestTo(point).sub(point);
        const excess = toModel.length() - STRAY * point.distanceTo(position);
        if (excess >= miss) continue;
        miss = excess;
        view.target = point;
        shift.copy(toModel).setLength(Math.max(excess, 0));
      }
      position.add(shift);
      view.target.add(shift);
    }
    view.distance = position.distanceTo(view.target);

    const far = MathUtils.smoothstep(view.distance / this.home.distance, 1, FARTHEST);
    const offset = view.target.clone().sub(this.home.target).setY(0);
    const excess = offset.length() - lerp(1.5, 0.1, far);
    if (excess > 0) view.target.sub(offset.setLength(excess));
  }

  /** Moves the camera out of the model, either up around the target or straight back. */
  private keepClear(view: View, way: 'up' | 'back') {
    for (;;) {
      const position = positionOf(view);
      if (position.y >= this.clearance.floorAt(position.x, position.z)) return;
      if (way === 'up' && view.polar > 0) view.polar = Math.max(0, view.polar - degToRad(0.5));
      else view.distance += 0.01;
    }
  }
}

function positionOf(view: View): Vector3 {
  return axes(upright(view.azimuth, view.polar)).back.multiplyScalar(view.distance).add(view.target);
}

/**
 * The upright view that takes the least turning to reach. Some photos are
 * sideways or upside down; keeping their direction and undoing the roll would
 * spin the picture, while tilting over the top hardly moves it.
 */
function closestUpright(rotation: Quaternion): { azimuth: number; polar: number } {
  const { right, up, back } = axes(rotation);
  if (Math.abs(right.y) < 1e-6 && up.y >= 0) {
    return { azimuth: Math.atan2(-right.z, right.x), polar: Math.acos(clamp(back.y, -1, 1)) };
  }
  let best = { azimuth: 0, polar: 0, match: -Infinity };
  for (let polar = 0; polar <= LOWEST; polar += degToRad(1)) {
    const c = Math.cos(polar);
    const s = Math.sin(polar);
    // The trace of the turn between the two views is largest at this azimuth.
    const x = right.x - up.z * c + back.z * s;
    const z = -right.z - up.x * c + back.x * s;
    const match = Math.hypot(x, z) + up.y * s + back.y * c;
    if (match > best.match) best = { azimuth: Math.atan2(z, x), polar, match };
  }
  return best;
}
