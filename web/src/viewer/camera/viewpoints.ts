// The places the photos were taken from.

import { MathUtils, Quaternion, Vector2, Vector3 } from 'three';
import type { Covers } from '../covers';
import type { Pose, Rect } from './flying';

/**
 * An entry of cameras.json. The pose belongs to the photo as the sensor recorded
 * it. The photos had their lens distortion removed when they were prepared.
 */
interface CameraEntry {
  file: string;
  position: [number, number, number];
  quaternion: [number, number, number, number];
  exifOrientation: number;
  width: number;
  height: number;
  focalPx: number;
  distance?: number;
  area?: string;
}

/** A photo and its camera, both turned the way the photo is shown. */
export interface Viewpoint {
  file: string;
  /** How far away the things in the photo are, where that was worked out in advance. */
  distance?: number;
  /** Which part of the car it shows, on the whole-car page. */
  area?: string;
  position: Vector3;
  rotation: Quaternion;
  width: number;
  height: number;
  /** Focal length, in pixels of the photo. */
  focal: number;
}

/** The chosen photo, and where it will be laid when the camera reaches it. */
export interface PhotoView {
  index: number;
  frame: Rect;
  arrived: boolean;
}

export function photoSpace(covers: Covers, width: number, height: number): Rect {
  const area = covers.freeOf({ x: 0, y: 0, width, height });
  return { ...area, y: area.y + 8, height: Math.max(area.height - 16, 50) };
}

/** How far the camera rolls to match a photo turned by its EXIF orientation, in degrees. */
const ROLL: Record<number, number> = { 1: 0, 3: 180, 6: 90, 8: -90 };

export async function loadViewpoints(url: string, signal?: AbortSignal): Promise<Viewpoint[]> {
  const response = await fetch(url, { signal });
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  const entries: CameraEntry[] = await response.json();
  return entries.map((entry) => {
    const roll = MathUtils.degToRad(ROLL[entry.exifOrientation]);
    const sideways = Math.abs(ROLL[entry.exifOrientation]) === 90;
    return {
      file: entry.file,
      distance: entry.distance,
      area: entry.area,
      position: new Vector3(...entry.position),
      rotation: new Quaternion(...entry.quaternion).multiply(
        new Quaternion().setFromAxisAngle(new Vector3(0, 0, 1), roll),
      ),
      width: sideways ? entry.height : entry.width,
      height: sideways ? entry.width : entry.height,
      focal: entry.focalPx,
    };
  });
}

export function directionOf(viewpoint: Viewpoint): Vector3 {
  return new Vector3(0, 0, -1).applyQuaternion(viewpoint.rotation);
}

/** The largest area with the photo's proportions that fits in the middle of another. */
export function fitPhoto(viewpoint: Viewpoint, area: Rect): Rect {
  const scale = Math.min(area.width / viewpoint.width, area.height / viewpoint.height);
  const width = viewpoint.width * scale;
  const height = viewpoint.height * scale;
  return { x: area.x + (area.width - width) / 2, y: area.y + (area.height - height) / 2, width, height };
}

/**
 * The view in which the model lines up with the photo when the photo fills
 * `frame`. `distance` is how far the camera was from the model.
 */
export function poseInFrame(viewpoint: Viewpoint, frame: Rect, distance: number): Pose {
  const scale = frame.width / viewpoint.width;
  return {
    target: directionOf(viewpoint).multiplyScalar(distance).add(viewpoint.position),
    rotation: viewpoint.rotation,
    distance,
    focal: viewpoint.focal * scale,
    center: new Vector2(frame.x + frame.width / 2, frame.y + frame.height / 2),
  };
}
