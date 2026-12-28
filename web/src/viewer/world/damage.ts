import { type BufferGeometry, Vector3 } from 'three';
import type { Blow } from '../../running/orders';
import { along, position, profile, relief } from '../../sim/road';
import type { Tile } from './tile';

type Piece = Tile['parts'][number] & { geometry: BufferGeometry };
const key = (station: number, left: number) => `${station % 6000}/${left}`;

// The village lamp hangs across the road. The other wires run along it.
function attachment(station: number, left: number, span: number, offset: number) {
  return span === 16 ? key(station, left + offset) : key(station + offset, left);
}

// Keep the tiles batched. Only copy vertices when something actually breaks.
export class Damage {
  constructor(private readonly invalidate: () => void) {}
  private readonly pieces = new Map<string, Piece[]>();
  private readonly hits = new Map<string, Blow>();
  private readonly changed = new Map<Piece, Float32Array>();
  private readonly moving = new Set<Piece>();

  register(tile: Tile, geometry: BufferGeometry) {
    for (const part of tile.parts) {
      const piece = { ...part, geometry };
      const { station, left, span } = part;
      for (const offset of span === 5 ? [0, 2.5, 5] : span ? [0, span] : [0]) {
        const id = attachment(station, left, span, offset);
        const list = this.pieces.get(id) ?? [];
        list.push(piece);
        this.pieces.set(id, list);
      }
    }
  }

  receive(blow: Blow | null) {
    if (!blow) {
      for (const [piece, original] of this.changed) {
        const points = piece.geometry.getAttribute('position');
        points.array.set(original, piece.start * 3);
        points.needsUpdate = true;
      }
      if (this.changed.size) this.invalidate();
      this.changed.clear();
      this.moving.clear();
      this.hits.clear();
      return;
    }
    const id = key(blow.station, blow.left);
    this.hits.set(id, blow);
    for (const piece of this.pieces.get(id) ?? []) {
      const points = piece.geometry.getAttribute('position');
      if (!this.changed.has(piece)) this.changed.set(piece, new Float32Array(points.array.slice(piece.start * 3, piece.end * 3)));
      this.moving.add(piece);
    }
  }

  update(time: number) {
    if (this.moving.size) this.invalidate();
    for (const piece of this.moving) {
      const { station, left, span, start, end, geometry } = piece;
      const points = geometry.getAttribute('position');
      const details = geometry.getAttribute('detail');
      const original = this.changed.get(piece)!;
      const point = new Vector3(),
        axis = new Vector3(),
        pivot = new Vector3();
      let done = true;
      // Estimated fall times and sign throw. Wires follow both ends, with slack between.
      const shifts = (span ? [0, span] : [0]).map((offset) => {
        const hit = this.hits.get(attachment(station, left, span, offset));
        if (!hit) return null;
        const base = position(hit.station, left);
        pivot.set(base.x, profile(hit.station, left) + 0.075, base.z);
        axis.set(hit.vz, 0, -hit.vx).normalize();
        const pole = left === -10 || Math.abs(left) === 8;
        const sign = left === -5.3;
        const age = Math.max(0, time - hit.time);
        const fraction = Math.min(1, age / (pole ? 1.85 : sign ? 0.76 : 0.48));
        if (time < hit.time || fraction < 1) done = false;
        const angle = (Math.min(1, 1.18 * fraction ** (pole ? 2 : 1.25)) * Math.PI) / 2;
        const throwBy = sign ? Math.min(4, Math.hypot(hit.vx, hit.vz) * 0.23) * fraction : 0;
        const shift = new Vector3(-axis.z * throwBy, sign ? 2.8 * fraction * (1 - fraction) : 0, axis.x * throwBy);
        const height = span === 16 ? 6.5 : pole ? 8.86 : 1;
        return { axis: axis.clone(), pivot: pivot.clone(), angle, shift, height };
      });
      const cut = span === 5 && this.hits.get(key(station + 2.5, left));
      const drop = cut ? Math.min(1, Math.max(0, time - cut.time) * 3) : 0;
      if (cut && drop < 1) done = false;
      for (let i = start; i < end; i++) {
        point.fromArray(original, (i - start) * 3);
        if (!span) {
          const { pivot, axis, angle, shift } = shifts[0]!;
          point.sub(pivot).applyAxisAngle(axis, angle).add(pivot).add(shift);
          if (angle > 0) {
            const here = along(point.x, point.z);
            const floor = relief(here.metres, here.left);
            point.y += (floor - pivot.y + 0.068) * Math.sin(angle);
            point.y = Math.max(point.y, floor + 0.008);
          }
        } else {
          const offset = span === 16 ? details.getY(i) - left : details.getX(i) - station;
          const along = Math.max(0, Math.min(1, offset / span));
          const slack = 4 * along * (1 - along);
          const floor = profile(details.getX(i), details.getY(i)) + 0.035;
          const rise = point.y - floor;
          for (let j = 0; j < 2; j++) {
            const end = shifts[j];
            if (!end) continue;
            const weight = j ? along : 1 - along;
            const height = span === 5 ? rise : end.height;
            const travel = height * Math.sin(end.angle) * weight;
            point.x -= end.axis.z * travel;
            point.z += end.axis.x * travel;
            point.y -= height * (1 - Math.cos(end.angle)) * weight * (1 + slack);
          }
          point.y = Math.max(floor, point.y - rise * drop * slack);
        }
        points.setXYZ(i, point.x, point.y, point.z);
      }
      points.needsUpdate = true;
      if (done) this.moving.delete(piece);
    }
  }

  clear() {
    this.receive(null);
    this.pieces.clear();
  }
}
