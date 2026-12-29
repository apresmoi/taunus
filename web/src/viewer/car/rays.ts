// Finds out what a ray meets on the car. Making the triangles of a piece ready for that takes a moment, so it only
// happens when a ray first gets to the box around them.

import { Box3, BufferAttribute, BufferGeometry, DoubleSide, type Intersection, Matrix4, type Ray, Vector3 } from 'three';
import { MeshBVH } from 'three-mesh-bvh';
import { unfold } from '../look/corners';
import type { Batch, Shape } from './pack';

export interface Hit {
  /** The number of the piece. */
  piece: number;
  point: Vector3;
  distance: number;
  /** The way out of the surface, on the side that it is seen from. */
  facing: Vector3;
}

const NOTHING = { values: new Int16Array(), corners: new Uint32Array(), firstPlace: new Int32Array(2), first: new Int32Array(2) };

export class Rays {
  private readonly ready = new Map<number, MeshBVH>();
  private readonly boxes = new Map<number, Box3>();

  /** `batchOf` has the triangles of a piece, once they are loaded, and its number there. `homeOf` tells where it is now. */
  constructor(
    private readonly batchOf: (piece: number) => { batch: Batch; own: number } | undefined,
    private readonly shapeOf: (piece: number) => Shape,
    private readonly homeOf: (piece: number) => Matrix4,
  ) {}

  /** What a ray meets first of these pieces. `isAway` tells of a spot on one of them that it isn't there. */
  first(ray: Ray, pieces: Iterable<number>, isAway: (piece: number, point: Vector3) => boolean = () => false): Hit | null {
    const near: { piece: number; own: Ray; from: number }[] = [];
    for (const piece of pieces) {
      if (!this.batchOf(piece)) continue;
      const own = ray.clone().applyMatrix4(new Matrix4().copy(this.homeOf(piece)).invert());
      const box = this.boxOf(piece);
      const entry = box.containsPoint(own.origin) ? own.origin : own.intersectBox(box, new Vector3());
      if (entry) near.push({ piece, own, from: entry.distanceTo(own.origin) });
    }
    near.sort((one, other) => one.from - other.from);
    let closest: Hit | null = null;
    for (const { piece, own, from } of near) {
      if (closest && from > closest.distance) break; // nothing behind this can be closer
      const home = this.homeOf(piece);
      let hit: Intersection | null | undefined = this.prepared(piece).raycastFirst(own, DoubleSide);
      if (hit && isAway(piece, hit.point.clone().applyMatrix4(home))) {
        const all = this.prepared(piece).raycast(own, DoubleSide).sort((one, other) => one.distance - other.distance);
        hit = all.find(({ point }) => !isAway(piece, point.clone().applyMatrix4(home)));
      }
      if (!hit) continue;
      const point = hit.point.applyMatrix4(home);
      const distance = point.distanceTo(ray.origin);
      if (closest && distance >= closest.distance) continue;
      const facing = hit.face!.normal.clone().transformDirection(home);
      if (facing.dot(ray.direction) > 0) facing.negate();
      closest = { piece, point, distance, facing };
    }
    return closest;
  }

  private boxOf(piece: number): Box3 {
    let box = this.boxes.get(piece);
    if (!box) {
      const { middle, half } = this.shapeOf(piece);
      const [center, reach] = [new Vector3(...middle), new Vector3(...half)];
      box = new Box3(center.clone().sub(reach), center.add(reach));
      this.boxes.set(piece, box);
    }
    return box;
  }

  private prepared(piece: number): MeshBVH {
    let made = this.ready.get(piece);
    if (!made) {
      made = new MeshBVH(this.geometryOf(piece));
      this.ready.set(piece, made);
    }
    return made;
  }

  /** A piece as a geometry of its own, in metres in its part. */
  geometryOf(piece: number): BufferGeometry {
    const { middle, step } = this.shapeOf(piece);
    const there = this.batchOf(piece);
    const { width, triangles: { values, corners, firstPlace, first } } = there?.batch ?? { width: 1, triangles: NOTHING };
    const own = there?.own ?? 0;
    const [from, many] = [firstPlace[own], Math.max(firstPlace[own + 1] - firstPlace[own], 1)];
    const [places, ways] = [new Float32Array(many * 3), new Float32Array(many * 3)];
    for (let i = 0; i < many; i++) {
      const at = (from + i) * width;
      for (let k = 0; k < 3; k++) places[i * 3 + k] = middle[k] + (values[at + k] ?? 0) * step;
      unfold((values[at + 4] ?? 0) / 32767, (values[at + 5] ?? 0) / 32767).toArray(ways, i * 3);
    }
    const index = corners.slice(first[own], first[own + 1]).map((corner) => corner - from);
    return new BufferGeometry()
      .setAttribute('position', new BufferAttribute(places, 3))
      .setAttribute('normal', new BufferAttribute(ways, 3))
      .setIndex(new BufferAttribute(index.length ? index : new Uint32Array(3), 1));
  }
}
