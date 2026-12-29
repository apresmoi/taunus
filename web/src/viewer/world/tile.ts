import { Surface } from './surfaces';
import { timber } from './timber';
import { fences } from '../../sim/scenery';
import { BufferGeometry, Float32BufferAttribute, Vector3 } from 'three';
import { position, profile, relief } from '../../sim/road';
import { type Kind, nameOf } from '../../sim/wreck';
import { randomSource, sunlight } from './light';

// Local dimensions, colours and placements throughout the scenery are estimates in metres.
export type Point = [number, number, number];
export function canvas(width: number, height: number) {
  const sheet = document.createElement('canvas');
  sheet.width = width;
  sheet.height = height;
  return sheet.getContext('2d')!;
}
/** The sun is wider than a wire some metres up, so that it casts no shadow to be seen. */
const THIN = 0.035; // metres
// Interpolate the same cross sections as the ground triangles in the ditch.
export function soil(distance: number, left: number) {
  const side = Math.abs(left);
  if (side <= 5.5 || side >= 11) return profile(distance, left);
  const start = side < 8 ? 5.5 : 8;
  const end = side < 8 ? 8 : 11;
  return (
    profile(distance, start) + ((profile(distance, end) - profile(distance, start)) * (side - start)) / (end - start)
  );
}

export class Tile {
  readonly animals: import('./herd').Animal[] = [];
  animal(station: number, left: number, index: number) {
    this.animals.push({ station, left, index });
  }
  readonly trees: { name?: string; x: number; y: number; z: number; height: number; variety: number; angle: number }[] = [];
  /** Which corners belong to which thing (sim/wreck.ts), and over how many metres that reaches. */
  readonly parts: { name: string; kind: Kind; station: number; left: number; span: number; start: number; end: number }[] = [];
  part(kind?: Kind, station = 0, left = 0, span = 0) {
    const start = this.positions.length / 3;
    const last = this.parts.at(-1);
    if (last && last.end < 0) last.end = start;
    if (kind) this.parts.push({ name: nameOf(kind, station, left), kind, station, left, span, start, end: -1 });
  }
  private positions: number[] = [];
  private colors: number[] = [];
  private details: number[] = [];
  private coordinates: number[] = [];
  private indices: number[] = [];
  readonly random;
  constructor(
    readonly begin: number,
    readonly phone: boolean,
    readonly shade: CanvasRenderingContext2D,
  ) {
    this.random = randomSource(1729 + begin);
  }
  // Adjacent triangles on the road share every attribute, including station and lateral offset.
  groundRow(station: number, columns: number[]) {
    const base = this.positions.length / 3;
    for (const left of columns) {
      const point = position(station, left);
      this.positions.push(point.x, relief(station % 6000, left), point.z);
      this.colors.push(1, 1, 1);
      this.details.push(station, left, Surface.GROUND);
      this.coordinates.push(0, 0);
    }
    if (station === this.begin) return;
    for (let i = 1; i < columns.length; i++) {
      const next = base + i;
      const last = next - columns.length;
      this.indices.push(last - 1, last, next, last - 1, next, next - 1);
    }
  }
  face(points: Point[], color: number, brightness = 1, kind = Surface.WALL, card = 0, normals?: Point[]) {
    const base = this.positions.length / 3;
    for (let i = 0; i < 4; i++) {
      const [station, left, height] = points[i];
      const point = position(station, left);
      this.positions.push(point.x, height, point.z);
      // Tree vertices carry local normals in the colour channels.
      if (normals) this.colors.push(...normals[i]);
      else
        this.colors.push(
          ((color >> 16) * brightness) / 255,
          (((color >> 8) & 255) * brightness) / 255,
          ((color & 255) * brightness) / 255,
        );
      this.details.push(station, left, kind);
      this.coordinates.push(
        ((card % 4) + (i === 1 || i === 2 ? 0.998 : 0.002)) / 4,
        (Math.floor(card / 4) + (i > 1 ? 0.002 : 0.998)) / 4,
      );
    }
    this.indices.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }
  box(
    station: number,
    left: number,
    base: number,
    depth: number,
    width: number,
    height: number,
    color: number,
    kind = Surface.WALL,
  ) {
    if (!this.phone && kind === Surface.TIMBER) {
      timber(this, station, left, base, width, height);
      return;
    }
    const front = station - depth / 2,
      back = station + depth / 2,
      right = left - width / 2,
      other = left + width / 2,
      top = base + height;
    const lower: Point[] = [
      [front, right, base],
      [front, other, base],
      [back, other, base],
      [back, right, base],
    ];
    const upper: Point[] = lower.map(([x, z]) => [x, z, top]);
    const heading = position(station).heading;
    for (let i = 0; i < 4; i++) {
      const next = (i + 1) % 4;
      const normal = heading + Math.PI - (i * Math.PI) / 2;
      this.face(
        [lower[i], lower[next], upper[next], upper[i]],
        color,
        0.62 + 0.45 * Math.max(0, Math.sin(normal) * sunlight.x + Math.cos(normal) * sunlight.z),
      );
    }
    this.face(upper, color, 1.12);
  }
  rod(from: Point, to: Point, radius: number, color: number) {
    const point = (base: Point, i: number): Point => [
      base[0] + radius * Math.cos((i * Math.PI) / 3),
      base[1] + radius * Math.sin((i * Math.PI) / 3),
      base[2],
    ];
    for (let i = 0; i < 6; i++)
      this.face([point(from, i), point(from, i + 1), point(to, i + 1), point(to, i)], color, 0.75 + 0.25 * Math.cos(i));
  }
  beam(from: Point, to: Point, width: number, color: number) {
    const axis = new Vector3(to[0] - from[0], to[1] - from[1], to[2] - from[2]).normalize();
    const side = new Vector3(-axis.y, axis.x, 0);
    if (side.lengthSq() < 0.001) side.set(1, 0, 0);
    side.normalize().multiplyScalar(width / 2);
    const up = axis.clone().cross(side);
    for (const direction of [side, up]) {
      const shift = (point: Point, sign: number): Point => [
        point[0] + direction.x * sign,
        point[1] + direction.y * sign,
        point[2] + direction.z * sign,
      ];
      this.face(
        [shift(from, -1), shift(to, -1), shift(to, 1), shift(from, 1)],
        color,
        1,
        width < THIN ? Surface.WIRE : Surface.WALL,
      );
    }
  }
  card(
    station: number,
    left: number,
    base: number,
    width: number,
    height: number,
    angle: number,
    card: number,
    brightness = 1,
  ) {
    const x = (Math.cos(angle) * width) / 2,
      z = (Math.sin(angle) * width) / 2;
    // Keep both ends of a clump buried on the sloping banks.
    const foot = (distance: number, offset: number) =>
      card === 0 && Math.abs(left) > 5 && !this.phone ? soil(distance, offset) - 0.065 : base;
    const lean = card > 0 && card <= 8 ? 0.34 * Math.sin(angle * 5 + base) : 0;
    this.face(
      [
        [station - x, left - z, foot(station - x, left - z)],
        [station + x, left + z, foot(station + x, left + z)],
        [station + x - lean * z, left + z + lean * x, base + height],
        [station - x - lean * z, left - z + lean * x, base + height],
      ],
      0xffffff,
      brightness,
      card === 0 ? Surface.TUFT : card > 8 ? Surface.SIGN : Surface.LEAF,
      card,
    );
  }
  shadow(station: number, left: number, height: number, width: number, depth = width, alpha = 0.88) {
    const heading = position(station).heading;
    const x = (-(sunlight.x * Math.cos(heading) - sunlight.z * Math.sin(heading)) * height) / sunlight.y;
    const z = (-(sunlight.x * Math.sin(heading) + sunlight.z * Math.cos(heading)) * height) / sunlight.y;
    const context = this.shade;
    const scale = context.canvas.width / 256;
    for (
      let i = Math.max(0, Math.floor((station + Math.min(z, 0) - depth) / 100));
      i <= Math.min(59, Math.floor((station + Math.max(z, 0) + depth) / 100));
      i++
    ) {
      context.save();
      context.setTransform(scale, 0, 0, scale, scale * (32 * (i % 8) + 16), scale * 100 * Math.floor(i / 8));
      context.beginPath();
      context.rect(-16, 0, 32, 100);
      context.clip();
      context.translate(left, station - 100 * i);
      context.globalAlpha = alpha;
      context.fillStyle = context.strokeStyle = '#111';
      context.lineWidth = width;
      context.beginPath();
      context.moveTo(0, 0);
      context.lineTo(x, z);
      context.stroke();
      context.fillRect(x - width / 2, z - depth / 2, width, depth);
      context.restore();
    }
  }
  geometry() {
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new Float32BufferAttribute(this.positions, 3));
    geometry.setAttribute('tint', new Float32BufferAttribute(this.colors, 3));
    geometry.setAttribute('detail', new Float32BufferAttribute(this.details, 3));
    geometry.setAttribute('uv', new Float32BufferAttribute(this.coordinates, 2));
    geometry.setIndex(this.indices);
    geometry.computeBoundingSphere();
    return geometry;
  }
}

export function surface(tile: Tile) {
  const columns = [
    -32, -26, -21, -16, -11, -8, -5.5, -5, -4.15, -4, -3.65, -1.8, 0, 1.8, 3.65, 4, 4.15, 5, 5.5, 8, 11, 16, 21, 26, 32,
  ];
  tile.groundRow(tile.begin, columns);
  for (let i = 0; i < 1000; ) {
    const station = tile.begin + i / 10;
    const close = Math.abs(station - 4190) < 3 || Math.abs(station - 3925) < 3;
    i += close ? 1 : tile.phone ? 20 : 10;
    tile.groundRow(tile.begin + Math.min(1000, i) / 10, columns);
  }
  fences(tile);
  // A separate seed keeps the collision layout unchanged. Loose stones and dead leaves sit on the shoulder.
  const scatter = randomSource(tile.begin + 489);
  for (let i = 0; i < (tile.phone ? 48 : 166); i++) {
    const station = tile.begin + scatter() * 100;
    const leaf = (station > 4000 && station < 4300) || scatter() < 0.14;
    const left = (i % 2 ? -1 : 1) * (3.61 + scatter() * 0.63 - (leaf ? scatter() * 0.87 : 0));
    const base = relief(station, left) + 0.009;
    const length = 0.018 + scatter() * (leaf ? 0.11 : 0.044);
    const tip = (scatter() - 0.5) * length;
    const corner: Point[] = [
      [station - length, left, base],
      [station + tip, left - length * 0.41, base + 0.011],
      [station + length, left + tip, base],
      [station - tip, left + length * 0.38, base + 0.005],
    ];
    tile.face(corner, leaf ? (i % 3 ? 0x97753d : 0xb99a52) : i % 3 ? 0x86735e : 0xd1b790);
  }
}
