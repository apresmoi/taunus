// A height map of the model that keeps the camera above its surface.

import type { BufferGeometry } from 'three';

const CELL = 0.025; // metres

export class Clearance {
  private readonly columns: number;
  private readonly rows: number;
  private readonly originX: number;
  private readonly originZ: number;
  private readonly floor: Float32Array;

  /** `gap` is the distance to keep from the surface, upwards and sideways. */
  constructor(
    geometry: BufferGeometry,
    private readonly gap: number,
  ) {
    geometry.computeBoundingBox();
    const { min, max } = geometry.boundingBox!;
    const reach = Math.ceil(gap / CELL);
    const border = 2 * reach + 1;
    this.originX = min.x - border * CELL;
    this.originZ = min.z - border * CELL;
    this.columns = Math.ceil((max.x - min.x) / CELL) + 2 * border + 1;
    this.rows = Math.ceil((max.z - min.z) / CELL) + 2 * border + 1;

    const highest = this.highestPoints(geometry);
    // Widening by the gap and then averaging over the same distance gives
    // gentle slopes that are never lower than the surface beneath them.
    const widened = this.sweep(highest, reach, (a, b) => Math.max(a, b), 1);
    this.floor = this.sweep(widened, reach, (a, b) => a + b, 1 / (2 * reach + 1));
  }

  /** The lowest height the camera may have at this spot. */
  floorAt(x: number, z: number): number {
    const u = (x - this.originX) / CELL;
    const v = (z - this.originZ) / CELL;
    const i = Math.floor(u);
    const j = Math.floor(v);
    if (i < 0 || j < 0 || i >= this.columns - 1 || j >= this.rows - 1) return this.gap;
    const at = j * this.columns + i;
    const near = this.floor[at] * (1 - (u - i)) + this.floor[at + 1] * (u - i);
    const far = this.floor[at + this.columns] * (1 - (u - i)) + this.floor[at + this.columns + 1] * (u - i);
    return near * (1 - (v - j)) + far * (v - j) + this.gap;
  }

  /** The highest triangle corner over each cell a triangle touches. */
  private highestPoints(geometry: BufferGeometry): Float32Array {
    const heights = new Float32Array(this.columns * this.rows);
    const position = geometry.getAttribute('position');
    const index = geometry.getIndex()!;
    for (let t = 0; t < index.count; t += 3) {
      let minX = Infinity;
      let maxX = -Infinity;
      let minZ = Infinity;
      let maxZ = -Infinity;
      let top = 0;
      for (let corner = 0; corner < 3; corner++) {
        const vertex = index.getX(t + corner);
        const x = position.getX(vertex);
        const z = position.getZ(vertex);
        minX = Math.min(minX, x);
        maxX = Math.max(maxX, x);
        minZ = Math.min(minZ, z);
        maxZ = Math.max(maxZ, z);
        top = Math.max(top, position.getY(vertex));
      }
      const lastColumn = Math.ceil((maxX - this.originX) / CELL);
      const lastRow = Math.ceil((maxZ - this.originZ) / CELL);
      for (let j = Math.floor((minZ - this.originZ) / CELL); j <= lastRow; j++) {
        for (let i = Math.floor((minX - this.originX) / CELL); i <= lastColumn; i++) {
          const at = j * this.columns + i;
          if (heights[at] < top) heights[at] = top;
        }
      }
    }
    return heights;
  }

  /** Combines each cell with its neighbours up to `reach` cells away, along x and then along z. */
  private sweep(source: Float32Array, reach: number, combine: (a: number, b: number) => number, scale: number) {
    let from = source;
    for (const step of [1, this.columns]) {
      const to = new Float32Array(from.length);
      for (let j = 0; j < this.rows; j++) {
        for (let i = 0; i < this.columns; i++) {
          const place = step === 1 ? i : j;
          const last = (step === 1 ? this.columns : this.rows) - 1;
          const at = j * this.columns + i;
          let value = 0;
          for (let k = Math.max(-reach, -place); k <= Math.min(reach, last - place); k++) {
            value = combine(value, from[at + k * step]);
          }
          to[at] = value * scale;
        }
      }
      from = to;
    }
    return from;
  }
}
