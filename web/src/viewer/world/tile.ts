import { clods, grade, section } from './roadbed';
import { Surface } from './surfaces';
import { timber } from './timber';
import { fences } from '../../sim/scenery';
import { BufferGeometry, Float32BufferAttribute, Vector3 } from 'three';
import { angle, wrap } from '../../sim/land/alignment';
import { landAt } from '../../sim/land';
import { crossings, hump, length, position, profile, relief } from '../../sim/road';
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
export const soil = profile;

export class Tile {
  readonly animals: import('./herd').Animal[] = [];
  animal(station: number, left: number, index: number, size: number) {
    this.animals.push({ station, left, index, size });
  }
  readonly trees: { name?: string; x: number; y: number; z: number; height: number; variety: number; angle: number }[] = [];
  /** Which corners belong to which thing (sim/wreck.ts), and over how many metres that reaches. */
  readonly parts: { name: string; kind: Kind; station: number; left: number; span: number; attachment?: number | 'gate'; start: number; end: number }[] = [];
  part(kind?: Kind, station = 0, left = 0, span = 0, attachment?: number | 'gate') {
    const start = this.positions.length / 3;
    const last = this.parts.at(-1);
    if (last && last.end < 0) last.end = start;
    if (kind) this.parts.push({ name: nameOf(kind, station, left), kind, station, left, span, attachment, start, end: -1 });
  }
  // Mapped structures have their own straight axes even when the car is turning past them.
  frame?: { x: number; z: number; heading: number; station: number; left: number };
  private positions: number[] = [];
  private colors: number[] = [];
  private details: number[] = [];
  private coordinates: number[] = [];
  private indices: number[] = [];
  private distant: number[] = [];
  skip = 0;
  readonly random;
  constructor(
    readonly begin: number,
    readonly phone: boolean,
    readonly shade?: CanvasRenderingContext2D,
    readonly local = false,
  ) {
    this.random = randomSource(1729 + begin);
  }
  // Adjacent triangles on the road share every attribute, including station and lateral offset.
  groundRow(station: number, columns: number[]) {
    const base = this.positions.length / 3;
    for (const left of columns) {
      const point = position(station, left);
      this.positions.push(point.x, relief(station, left) - .18 * Math.max(0, Math.abs(left) - 29), point.z);
      section(point.metres, left, point.heading, this.colors, this.coordinates);
      this.details.push(station, left, Surface.GROUND);
    }
    if (station === this.begin) return;
    for (let i = 1; i < columns.length; i++) {
      const next = base + i;
      const last = next - columns.length;
      this.indices.push(last - 1, last, next, last - 1, next, next - 1);
    }
  }
  // In the distance reuse the same vertices, including both boundary rows. The two
  // index ranges overlap on the fences and buildings, which belong to both views.
  finishGrade(columns: number) {
    const last = this.positions.length / 3 - columns;
    for (let start = 0; start < last;) {
      const end = Math.min(last, start + 8 * columns);
      for (let i = 1; i < columns; i++)
        this.distant.push(start + i - 1, start + i, end + i, start + i - 1, end + i, end + i - 1);
      start = end;
    }
    clods(this);
    this.skip = this.indices.length;
  }
  face(points: Point[], color: number, brightness = 1, kind = Surface.WALL, card = 0, normals?: Point[]) {
    const base = this.positions.length / 3;
    for (let i = 0; i < 4; i++) {
      const [station, left, height] = points[i];
      const frame = this.frame;
      const point = frame ? {
        x: frame.x + station * Math.sin(frame.heading) + left * Math.cos(frame.heading),
        z: frame.z + station * Math.cos(frame.heading) - left * Math.sin(frame.heading),
      } : this.local ? { x: left, z: station } : position(station, left);
      this.positions.push(point.x, height, point.z);
      // Tree vertices carry local normals in the colour channels.
      if (normals) this.colors.push(...normals[i]);
      else
        this.colors.push(
          ((color >> 16) * brightness) / 255,
          (((color >> 8) & 255) * brightness) / 255,
          ((color & 255) * brightness) / 255,
        );
      this.details.push(frame?.station ?? station, frame?.left ?? left, kind);
      if (kind === Surface.WALL || kind === Surface.TIMBER) {
        this.coordinates.push(height - profile(frame?.station ?? station, 0), 0);
        continue;
      }
      if (card >= 24) {
        this.coordinates.push(.5 + ((card - 24) % 3 + (i === 1 || i === 2 ? .99 : .01)) / 12,
          .5 + (Math.floor((card - 24) / 3) + (i > 1 ? .01 : .99)) / 12);
        continue;
      }
      if (card >= 16) {
        this.coordinates.push((1 + (i === 1 || i === 2 ? .995 : .005)) / 4,
          (card + (i > 1 ? .03 : .97)) / 32);
        continue;
      }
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
    const heading = this.frame?.heading ?? position(station).heading;
    const part = this.parts.at(-1);
    const bends = part?.kind === 'sign' && part.end < 0 && height > 1;
    const elbow: Point[] = bends ? lower.map(([x, z]) => [x, z, profile(station, left) + 0.17]) : [];
    for (let i = 0; i < 4; i++) {
      const next = (i + 1) % 4;
      const normal = heading + Math.PI - (i * Math.PI) / 2;
      if (bends) this.face([lower[i], lower[next], elbow[next], elbow[i]], color, 0.72);
      this.face(
        [elbow[i] ?? lower[i], elbow[next] ?? lower[next], upper[next], upper[i]],
        color,
        0.62 + 0.45 * Math.max(0, Math.sin(normal) * sunlight.x + Math.cos(normal) * sunlight.z),
        kind,
      );
    }
    this.face(upper, color, 1.12, kind);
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
    const heading = this.frame?.heading ?? position(station).heading;
    const x = (-(sunlight.x * Math.cos(heading) - sunlight.z * Math.sin(heading)) * height) / sunlight.y;
    const z = (-(sunlight.x * Math.sin(heading) + sunlight.z * Math.cos(heading)) * height) / sunlight.y;
    const context = this.shade;
    if (!context) return;
    const scale = context.canvas.width / 512;
    for (
      let i = Math.max(0, Math.floor((station + Math.min(z, 0) - depth) / 100));
      i <= Math.min(Math.ceil(length / 100) - 1, Math.floor((station + Math.max(z, 0) + depth) / 100));
      i++
    ) {
      context.save();
      context.setTransform(scale, 0, 0, scale, scale * (32 * (i % 16) + 16), scale * 100 * Math.floor(i / 16));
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
    geometry.setIndex(this.distant.length ? this.indices.concat(this.distant) : this.indices);
    geometry.setDrawRange(0, this.indices.length);
    geometry.computeBoundingSphere();
    return geometry;
  }
}

export function surface(tile: Tile) {
  const span = Math.min(100, length - tile.begin);
  const { extra, interval } = grade(tile);
  function row(station: number) {
    const land = landAt(station);
    const i = Math.floor(wrap(station));
    const bend = angle[i + 1] - angle[i];
    // A normal offset folds over at the radius of a corner.
    function side(sign: number) {
      const width = .88 / Math.max(.001, sign * bend);
      const margin = sign > 0 ? land.left : land.right;
      const ditch = margin.ditch || margin.shoulder + 1.45;
      return [1.08, 1.825, 2.55, land.half, land.half + .16, margin.shoulder, ditch,
        ditch * 2 - margin.shoulder, 13, 17, 21, 25, 29, 32].map(x => sign * Math.min(width, x));
    }
    const columns = [...side(-1).reverse(), 0, ...side(1), ...extra];
    tile.groundRow(station, extra.length ? columns.sort((a, b) => a - b) : columns);
    return columns.length;
  }
  const columns = row(tile.begin);
  for (let i = 0; i < span * 10;) {
    const station = tile.begin + i / 10;
    const close = Math.abs(station - hump) < 4 || crossings.some(rail => Math.abs(station - rail) < 4);
    i += close ? 1 : interval || (tile.phone ? 20 : 10);
    row(tile.begin + Math.min(span, i / 10));
  }
  if (interval) tile.finishGrade(columns);
  fences(tile);
  // A separate seed keeps the collision layout unchanged. Loose stones and dead leaves sit on the shoulder.
  const scatter = randomSource(tile.begin + 489);
  for (let i = 0; i < (tile.phone ? 48 : 166); i++) {
    const station = tile.begin + scatter() * span;
    const leaf = landAt(station).left.verge === 'yard' || scatter() < 0.14;
    const left = (i % 2 ? -1 : 1) * (landAt(station).half - .04 + scatter() * 0.63 - (leaf ? scatter() * 0.87 : 0));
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
