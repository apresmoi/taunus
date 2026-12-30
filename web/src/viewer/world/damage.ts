// What crashes do to the things beside the road, as the simulation tells it (sim/wreck.ts). The tiles stay as they are, and
// only the corners of what has been hit are moved.

import { type BufferGeometry, Quaternion, Vector3 } from 'three';
import { position, profile } from '../../sim/road';
import type { Hit, Whereabouts } from '../../sim/wreck';
import type { Tile } from './tile';

type Piece = Tile['parts'][number] & { geometry: BufferGeometry };

export class Damage {
  constructor(private readonly invalidate: () => void) {}
  private readonly pieces = new Map<string, Piece[]>();
  private readonly byGeometry = new Map<BufferGeometry, Piece[]>();
  /** Where the corners of what has been moved belong. */
  private readonly changed = new Map<Piece, Float32Array>();
  private readonly shown = new Map<string, string>();

  register(tile: Tile, geometry: BufferGeometry) {
    const pieces: Piece[] = [];
    this.byGeometry.set(geometry, pieces);
    for (const part of tile.parts) {
      const list = this.pieces.get(part.name) ?? [];
      const piece = { ...part, geometry };
      pieces.push(piece);
      list.push(piece);
      this.shown.delete(part.name);
      this.pieces.set(part.name, list);
    }
  }

  unregister(geometry: BufferGeometry) {
    for (const piece of this.byGeometry.get(geometry) ?? []) {
      const list = this.pieces.get(piece.name)!;
      list.splice(list.indexOf(piece), 1);
      if (!list.length) this.pieces.delete(piece.name);
      this.shown.delete(piece.name);
      this.changed.delete(piece);
    }
    this.byGeometry.delete(geometry);
  }

  receive(hit: Hit | null) {
    if (hit) return;
    for (const [piece, original] of this.changed) {
      const points = piece.geometry.getAttribute('position');
      points.array.set(original, piece.start * 3);
      points.needsUpdate = true;
    }
    if (this.changed.size) this.invalidate();
    this.changed.clear();
    this.shown.clear();
  }

  /** Puts everything where it is at this moment. */
  follow({ now }: Whereabouts) {
    for (const [name, place] of now) {
      const mark = place.join();
      if (this.shown.get(name) === mark) continue;
      this.shown.set(name, mark);
      for (const piece of this.pieces.get(name) ?? []) if (!piece.span) this.move(piece, place);
    }
  }

  private move(piece: Piece, place: Float32Array) {
    const { station, left, start, end, geometry } = piece;
    const points = geometry.getAttribute('position');
    let original = this.changed.get(piece);
    if (!original) this.changed.set(piece, (original = new Float32Array(points.array.slice(start * 3, end * 3))));
    const { x, z } = position(station, left);
    const foot = new Vector3(x, profile(station, left), z);
    const [to, turn, point] = [new Vector3().fromArray(place), new Quaternion().fromArray(place, 3), new Vector3()];
    for (let i = start; i < end; i++) {
      point.fromArray(original, (i - start) * 3).sub(foot).applyQuaternion(turn).add(to);
      points.setXYZ(i, point.x, point.y, point.z);
    }
    points.needsUpdate = true;
    this.invalidate();
  }

  clear() {
    this.receive(null);
    this.pieces.clear();
    this.byGeometry.clear();
  }
}
