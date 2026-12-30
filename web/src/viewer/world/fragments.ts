// Small pieces which have no counterpart until something tears. Use the road's light and shadow programs.
import { BufferAttribute, BufferGeometry, DynamicDrawUsage, Mesh, type ShaderMaterial, Vector3 } from 'three';
import { Surface } from './surfaces';

const edge = new Vector3(), side = new Vector3(), up = new Vector3();
const corners = Array.from({ length: 4 }, () => new Vector3());

export class Fragments {
  private readonly geometry = new BufferGeometry();
  private readonly points: BufferAttribute;
  private readonly paint: BufferAttribute;
  private readonly detail: BufferAttribute;
  readonly mesh: Mesh;
  private count = 0;

  constructor(material: ShaderMaterial, private readonly capacity: number) {
    const attribute = () => new BufferAttribute(new Float32Array(12 * capacity), 3).setUsage(DynamicDrawUsage);
    const geometry = this.geometry;
    geometry.setAttribute('position', (this.points = attribute()));
    geometry.setAttribute('tint', (this.paint = attribute()));
    geometry.setAttribute('detail', (this.detail = attribute()));
    geometry.setAttribute('uv', new BufferAttribute(new Float32Array(8 * capacity), 2));
    const index = [];
    for (let i = 0; i < 4 * capacity; i += 4) index.push(i, i + 1, i + 2, i, i + 2, i + 3);
    geometry.setIndex(index);
    this.mesh = new Mesh(geometry, material);
    this.mesh.frustumCulled = false;
    geometry.setDrawRange(0, 0);
  }

  face(a: Vector3, b: Vector3, c: Vector3, d: Vector3, color: number, light = 1, kind = Surface.WALL) {
    if (this.count >= this.capacity * 4) return;
    const r = (color >> 16) * light / 255, g = ((color >> 8) & 255) * light / 255, blue = (color & 255) * light / 255;
    for (let j = 0; j < 4; j++) {
      const point = j === 0 ? a : j === 1 ? b : j === 2 ? c : d;
      this.points.setXYZ(this.count, point.x, point.y, point.z);
      this.paint.setXYZ(this.count, r, g, blue);
      this.detail.setXYZ(this.count++, point.x, point.z, kind);
    }
  }

  beam(a: Vector3, b: Vector3, width: number, color: number) {
    edge.subVectors(b, a).normalize();
    side.set(-edge.z, 0, edge.x);
    if (side.lengthSq() < 0.001) side.set(1, 0, 0);
    side.setLength(width / 2);
    up.crossVectors(edge, side);
    const [one, two, three, four] = corners;
    for (const offset of [side, up]) {
      this.face(one.subVectors(a, offset), two.subVectors(b, offset), three.addVectors(b, offset), four.addVectors(a, offset),
        color, offset === side ? 1.2 : 0.83, width < 0.035 ? Surface.WIRE : Surface.WALL);
    }
  }

  finish() {
    this.geometry.setDrawRange(0, this.count * 1.5);
    if (this.count) for (const channel of [this.points, this.paint, this.detail]) {
      channel.clearUpdateRanges();
      channel.addUpdateRange(0, this.count * 3);
      channel.needsUpdate = true;
    }
    this.count = 0;
  }

  dispose() {
    this.geometry.dispose();
  }
}
