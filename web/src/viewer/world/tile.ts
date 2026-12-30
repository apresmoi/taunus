import { clods, grade, section } from './roadbed';
import type { Front, House } from './land/frontages';
import { Surface } from './surfaces';
import { interruptions } from './roadmap';
import { timber } from './timber';
import { fences } from '../../sim/scenery';
import { BufferGeometry, Float32BufferAttribute, Vector3 } from 'three';
import { angle, wrap } from '../../sim/land/alignment';
import { atCorner } from '../../sim/land/corners';
import { approach } from '../../sim/land/streets';
import { landAt, type Cover, type Side } from '../../sim/land';
import { crossings, hump, length, position, profile, relief, village } from '../../sim/road';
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

/** The materials that a tile is drawn in: what stands on the ground, the ground, the plain middle of sound tarmac and the grass beside it. */
export const Material = { SURFACE: 0, GROUND: 1, MIDDLE: 2, VERGE: 3 };

/** The corners of the triangles of one level of detail, by material. */
class Level {
  readonly middle: number[] = [];
  readonly verge: number[] = [];
  readonly ground: number[] = [];
  readonly surface: number[] = [];
}

export class Tile {
  readonly animals: import('./herd').Animal[] = [];
  animal(station: number, left: number, index: number, size: number, breed: number) {
    this.animals.push({ station, left, index, size, breed });
  }
  readonly trees: { name?: string; x: number; y: number; z: number; height: number; variety: number; angle: number; town?: boolean }[] = [];
  /** Which corners belong to which thing (sim/wreck.ts), and over how many metres that reaches. */
  readonly parts: { name: string; kind: Kind; station: number; left: number; span: number; attachment?: number; start: number; end: number }[] = [];
  private root = 0;
  part(kind?: Kind, station = 0, left = 0, span = 0, attachment?: number) {
    const start = this.positions.length / 3;
    if (kind === 'tuft') this.root = profile(station, left);
    const last = this.parts.at(-1);
    if (last && last.end < 0) last.end = start;
    if (kind) this.parts.push({ name: nameOf(kind, station, left), kind, station, left, span, attachment, start, end: -1 });
  }
  // Mapped structures have their own straight axes even when the car is turning past them.
  frame?: { x: number; z: number; heading: number; station: number; left: number; paving?: 'earth' | 'asphalt' };
  private positions: number[] = [];
  private colors: number[] = [];
  private details: number[] = [];
  private coordinates: number[] = [];
  // The same vertices serve all three. Between fields the distant view shares the fences with the near one.
  // In the village each level has its own selection, down to the roofs that one sees over two blocks.
  private readonly near = new Level();
  private readonly distant = new Level();
  private readonly skyline = new Level();
  private town = false;
  /** Where in the index the distant view begins, and in the village the one from two blocks away. */
  skip = 0;
  horizon = 0;
  readonly fronts: Front[] = [];
  readonly rear: House[] = [];
  backHouse(x: number, z: number, top: number) {
    this.rear.push({ x, z, top, start: this.near.surface.length, middle: this.distant.surface.length });
  }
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
  groundRow(station: number, columns: number[], paved: boolean, green: boolean) {
    const base = this.positions.length / 3;
    const one = approach(station, 1), other = approach(station, -1);
    for (const left of columns) {
      const point = position(station, left);
      this.positions.push(point.x, relief(station, left) - .18 * Math.max(0, Math.abs(left) - 29), point.z);
      // Outside the ruts the two slope channels are free to describe
      // a side street whose axes no longer follow the curve.
      const entry = left > 0 ? one : other;
      const side = Math.abs(left);
      const street = entry && side > 5 && atCorner(entry.centre, station, side, point);
      if (street) {
        this.colors.push(1, 1, 0);
        this.coordinates.push(street.across, street.paving === 'earth' ? 2 : 3);
      } else section(point.metres, left, point.heading, this.colors, this.coordinates);
      this.details.push(station, left, Surface.GROUND);
    }
    if (station === this.begin) return;
    // The first four columns either side of the crown stop short of any damage at the edge.
    const centre = (columns.length - 1) / 2;
    for (let i = 1; i < columns.length; i++) {
      const next = base + i;
      const last = next - columns.length;
      const { middle, verge, ground } = this.near;
      const column = Math.abs(i - centre - .5);
      // Leave both sides of the broken lip and the five outer field strips on the full material.
      const strip = paved && column < 4 ? middle : green && column > 6 && column < centre - 5 ? verge : ground;
      strip.push(last - 1, last, next, last - 1, next, next - 1);
    }
  }
  // In the distance reuse the same vertices, including both boundary rows.
  finishGround(columns: number, dirt: boolean, town: boolean) {
    this.town = town;
    const last = this.positions.length / 3 - columns;
    const thin = (level: Level, stride: number, keep: number[]) => {
      for (let start = 0; start < last;) {
        const end = Math.min(last, start + stride * columns);
        for (let i = 1; i < keep.length; i++) {
          const a = keep[i - 1], b = keep[i];
          level.ground.push(start + a, start + b, end + b, start + a, end + b, end + a);
        }
        start = end;
      }
    };
    const all = Array.from({ length: columns }, (_, i) => i);
    thin(this.distant, dirt ? 8 : town ? 3 : this.phone ? 2 : 4, all);
    if (town) {
      // At two blocks' distance keep both kerbs and the edge of the survey,
      // but not the closely spaced columns needed to shape individual ruts.
      const left = (i: number) => this.details[i * 3 + 1];
      const keep = [0];
      for (const i of all.slice(1)) {
        const x = left(i);
        if (x - left(keep.at(-1)!) > 1.5 || (Math.abs(x) >= 3.99 && Math.abs(x) <= 4.17) || i === columns - 1) keep.push(i);
      }
      thin(this.skyline, dirt ? 13 : 4, keep);
    }
    // The loose clods belong only to the near view.
    if (dirt) clods(this);
    this.skip = this.near.surface.length;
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
      if (kind === Surface.HERB) {
        // Coordinates across and along the leaf, height above its root and its botanical part.
        this.details.push(i === 1 || i === 2 ? 1 : -1, i > 1 ? 1 : 0, kind);
        this.coordinates.push(Math.max(0, height - this.root), card);
        continue;
      }
      // On mapped side streets the material follows the new axes, even
      // where projecting back onto the bend would stretch the paving.
      const local = kind === Surface.TIN || kind === Surface.TILES || kind === Surface.GROUND;
      this.details.push(frame ? frame.station + (local ? station : 0) : station,
        frame ? frame.left + (kind === Surface.GROUND ? left : 0) : left, kind);
      if (kind === Surface.GROUND && frame?.paving) {
        this.coordinates.push(Math.abs(station), frame.paving === 'earth' ? 2 : 3);
        continue;
      }
      if (kind === Surface.WALL || kind === Surface.TIMBER || kind === Surface.BRICK || kind === Surface.PLASTER || kind === Surface.SHEET) {
        this.coordinates.push(height - profile(frame?.station ?? station, 0), 0);
        continue;
      }
      if (kind === Surface.LEAF) {
        // The crown atlas has four different sprays in each square.
        const square = 1 + Math.floor(card / 4);
        const u = 2 * (square % 4) + card % 2, v = 2 * Math.floor(square / 4) + Math.floor(card / 2) % 2;
        this.coordinates.push((u + (i === 1 || i === 2 ? .99 : .01)) / 8, (v + (i > 1 ? .01 : .99)) / 8);
        continue;
      }
      if (card >= 40) {
        const sign = card - 40;
        this.coordinates.push((sign % 2 * 192 + (i === 1 || i === 2 ? 191 : 1)) / 1536,
          (Math.floor(sign / 2) * 19 + (i > 1 ? 1 : 18)) / 1536);
        continue;
      }
      if (card === 33 || card === 34) {
        const left = card === 33 ? 1 : 257, right = card === 33 ? 255 : 383;
        this.coordinates.push((i === 1 || i === 2 ? right : left) / 1536, i > 1 ? .188 : .249);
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
    const corners = [base, base + 1, base + 2, base, base + 2, base + 3];
    if (kind === Surface.GROUND) {
      // A side street or a farm track goes on beyond the graded strip, at every distance.
      for (const { ground } of [this.near, this.distant, this.skyline]) ground.push(...corners);
      return;
    }
    this.near.surface.push(...corners);
    if (!this.town || kind === Surface.LEAF || kind === Surface.TUFT) return;
    // Keep openings, boundary walls and roof lines in the distance. A shutter
    // slat or a hinge can be much longer than it is wide, so test both axes.
    const edge = (i: number) => (points[i][0] - points[0][0]) ** 2 +
      (points[i][1] - points[0][1]) ** 2 + (points[i][2] - points[0][2]) ** 2;
    const width = edge(1), height = edge(3);
    if (width <= .055 || height <= .055) return;
    this.distant.surface.push(...corners);
    if (width > 2.2 && height > 2.2 && width * height > 81) this.skyline.surface.push(...corners);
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
    if (this.town && !this.frame && width >= 8 && depth >= 8 && height > 2.5 && Math.abs(left) < 21) {
      const edge = left > 0 ? right : other;
      const a = position(front, edge), b = position(back, edge);
      this.fronts.push({ ax: a.x, az: a.z, bx: b.x, bz: b.z, top });
    }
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
    // Sound tarmac, soil and banks are opaque. Their own materials need neither the coverage nor the
    // discard tests of the plants and fences. A tile without any ground is all of one material.
    const { near, distant, skyline, town } = this;
    const graded = near.middle.length + near.verge.length + near.ground.length > 0;
    const indices: number[] = [];
    const add = (corners: number[], material: number) => {
      if (graded && corners.length) geometry.addGroup(indices.length, corners.length, material);
      for (const corner of corners) indices.push(corner);
    };
    add(near.middle, Material.MIDDLE);
    add(near.verge, Material.VERGE);
    add(near.ground, Material.GROUND);
    const surface = indices.length;
    add(near.surface, Material.SURFACE);
    const count = indices.length;
    geometry.setDrawRange(0, count);
    if (graded) {
      this.skip = town ? count : surface + this.skip;
      add(distant.ground, Material.GROUND);
      const middle = indices.length;
      if (town) {
        add(distant.surface, Material.SURFACE);
        this.horizon = indices.length;
        add(skyline.ground, Material.GROUND);
        add(skyline.surface, Material.SURFACE);
      }
      for (const house of this.rear) {
        house.start += surface;
        house.middle += middle;
      }
    }
    geometry.setIndex(indices);
    geometry.computeBoundingSphere();
    return geometry;
  }
}

function exposed(cover: Cover) {
  return cover === 'bare' || cover === 'ploughed' || cover === 'stubble';
}

function covered(side: Side) {
  return !exposed(side.verge) && !exposed(side.field);
}

export function surface(tile: Tile) {
  const span = Math.min(100, length - tile.begin);
  const { extra, interval } = grade(tile);
  let previous = false, previousGreen = false;
  function row(station: number) {
    const land = landAt(station);
    const i = Math.floor(wrap(station));
    const bend = angle[i + 1] - angle[i];
    // A normal offset folds over at the radius of a corner.
    function side(sign: number) {
      const width = .88 / Math.max(.001, sign * bend);
      const margin = sign > 0 ? land.left : land.right;
      const ditch = margin.ditch || margin.shoulder + 1.45;
      // Follow both curved faces down to the toe so the roots meet the same bank as the wheels.
      const span = ditch - margin.shoulder;
      const slope = tile.phone ? [-1, -.72, -.28, 0, .28, .72, 1] : [-1, -.8, -.6, -.4, -.2, 0, .2, .4, .6, .8, 1];
      const lip = interval ? [] : [land.half - .56];
      return [1.08, 1.825, 2.55, ...lip, land.half, land.half + .16, ...slope.map(t => ditch + t * span),
        13, 17, 21, 25, 29, 32].map(x => sign * Math.min(width, x));
    }
    const columns = [...side(-1).reverse(), 0, ...side(1), ...extra];
    let paved = false;
    if (!interval && land.paving === 'asphalt' && land.half > 3.35 && !approach(station, 1) && !approach(station, -1)) {
      const { damaged, crossing, distance } = interruptions(i);
      paved = !damaged && crossing >= 32 && distance === 12;
    }
    // Keep the full soil material at both ends of a bare patch, including the field beyond the wire.
    const inside = station > village[0] - 2 && station < village[1] + 2;
    const green = paved && !inside && covered(land.left) && covered(land.right);
    if (extra.length) columns.sort((a, b) => a - b);
    tile.groundRow(station, columns, previous && paved, previousGreen && green);
    previous = paved;
    previousGreen = green;
    return columns.length;
  }
  const columns = row(tile.begin);
  for (let i = 0; i < span * 10;) {
    const station = tile.begin + i / 10;
    const close = Math.abs(station - hump) < 4 || crossings.some(rail => Math.abs(station - rail) < 4);
    i += close ? 1 : interval || (tile.phone ? 20 : 10);
    row(tile.begin + Math.min(span, i / 10));
  }
  // The last cross streets leave the road some way beyond the sign at the end of the village.
  tile.finishGround(columns, interval > 0, tile.begin + 100 > village[0] && tile.begin < village[1] + 200);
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
