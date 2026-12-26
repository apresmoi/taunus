// The camera of the inside page: from photo to photo, with a little room to look around at each.
// Farther away from the photos the scene falls apart, because no photo shows what is there.

import { MathUtils, type PerspectiveCamera, Vector3 } from 'three';
import { axes, copyOf, easeInOut, easeOut, FlyingCamera, type Pose, type View } from '../camera/flying';
import type { Steerable } from '../camera/input';

const { clamp, degToRad } = MathUtils;

const FIELD = degToRad(62); // see FlyingCamera
const TURN = degToRad(0.25); // per pixel dragged
// How far the view may stray from the photo it started at.
const SWING = degToRad(12);
const TILT = degToRad(8);
const CLOSER = 0.62;
const BACK = 1.12;

export class Roam extends FlyingCamera implements Steerable {
  /** The view closest to the last photo, which the camera stays near. */
  private anchor: View;

  constructor(camera: PerspectiveCamera) {
    super(camera, FIELD, { target: new Vector3(), azimuth: 0, polar: Math.PI / 3, distance: 1 });
    this.anchor = copyOf(this.goal);
  }

  /** Flies to a photo's view and stays there until the user moves the camera. */
  hold(pose: () => Pose, seconds: number, onArrive: () => void) {
    this.held = pose;
    this.fly(seconds, easeInOut, false, onArrive);
  }

  /** Straightens up and lets the user look around. */
  letGo() {
    if (!this.held) return;
    this.setFree();
    this.fly(0.5, easeOut);
  }

  grab() {
    if (this.flight?.steered || (!this.held && !this.flight)) return;
    this.setFree();
    this.fly(0.4, easeOut, true);
  }

  turn(dx: number, dy: number) {
    const { azimuth, polar } = this.anchor;
    this.goal.azimuth = clamp(this.goal.azimuth - dx * TURN, azimuth - SWING, azimuth + SWING);
    this.goal.polar = clamp(this.goal.polar - dy * TURN, polar - TILT, polar + TILT);
  }

  /** Two fingers do the same as one here. */
  pan(fromX: number, fromY: number, toX: number, toY: number) {
    this.turn(toX - fromX, toY - fromY);
  }

  zoom(scale: number) {
    const { distance } = this.anchor;
    this.goal.distance = clamp(this.goal.distance * scale, distance * CLOSER, distance * BACK);
  }

  /** Continues from what is on screen as an upright view in the same direction. */
  private setFree() {
    const { back, up } = axes(this.drawn.rotation);
    // Looking straight up or down, the top of the picture says which way is ahead.
    const steep = Math.hypot(back.x, back.z) < 0.35;
    const heading = steep ? up.multiplyScalar(-Math.sign(back.y)) : back;
    this.jump({
      target: this.drawn.target,
      azimuth: Math.atan2(heading.x, heading.z),
      polar: Math.acos(clamp(back.y, -1, 1)),
      distance: this.drawn.distance,
    });
    if (this.held) {
      this.anchor = copyOf(this.goal);
      this.held = null;
      this.onRelease();
    }
  }
}
