import { BufferGeometry, Float32BufferAttribute, Vector3 } from 'three';
import { position, profile, relief } from '../../sim/road';
import { randomSource, sunlight } from './light';

// Local dimensions, colours and placements throughout the scenery are estimates in metres.
export type Point = [number, number, number];
export function canvas(width: number, height: number) {
  const sheet = document.createElement('canvas');
  sheet.width = width;
  sheet.height = height;
  return sheet.getContext('2d')!;
}
export class Tile {
  readonly trees: { x: number; y: number; z: number; height: number; variety: number; angle: number }[] = [];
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
  face(points: Point[], color: number, brightness = 1, kind = 1, card = 0) {
    const base = this.positions.length / 3;
    for (let i = 0; i < 4; i++) {
      const [station, left, height] = points[i];
      const point = position(station, left);
      this.positions.push(point.x, height, point.z);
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
  box(station: number, left: number, base: number, depth: number, width: number, height: number, color: number) {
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
      this.face([shift(from, -1), shift(to, -1), shift(to, 1), shift(from, 1)], color);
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
    this.face(
      [
        [station - x, left - z, base],
        [station + x, left + z, base],
        [station + x, left + z, base + height],
        [station - x, left - z, base + height],
      ],
      0xffffff,
      brightness,
      card === 0 ? 2 : card > 8 ? 9 : 3,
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
  function row(station: number) {
    return columns.map((left): Point => {
      const height = relief(station % 6000, left);
      return [station, left, height];
    });
  }
  let last = row(tile.begin);
  for (let i = 0; i < 1000; ) {
    const station = tile.begin + i / 10;
    const close = Math.abs(station - 4190) < 3 || Math.abs(station - 3925) < 3;
    i += close ? 1 : tile.phone ? 20 : 10;
    const next = row(tile.begin + Math.min(1000, i) / 10);
    for (let column = 1; column < columns.length; column++)
      tile.face([last[column - 1], last[column], next[column], next[column - 1]], 0xffffff, 1, 0);
    last = next;
  }
  for (const side of [-1, 1]) {
    for (let i = tile.begin; i < tile.begin + 100; i += 5) {
      const station = i + 2.5;
      if ((station > 3999 && station < 4301) || (station > 3549 && station < 3601)) continue;
      const left = side * 13;
      const base = profile(station, left) - 0.06;
      tile.box(station, left, base, 0.125, 0.13, 1.36, 0x77624c);
      tile.shadow(station, left, 1.3, 0.14);
      for (const rise of tile.phone ? [0.45, 1.1] : [0.28, 0.6, 0.89, 1.16]) {
        tile.beam(
          [station, left, base + rise],
          [station + 5, left, profile(station + 5, left) + rise - 0.06],
          0.014,
          0x514737,
        );
      }
    }
  }
}
