// What lies over the paint of somebody's own car: rust, primer, mud, a panel in another colour, and what photos of it
// show. It is laid over the bodywork from five sides, as pictures with the measures of the car, so it needs no unwrapped
// model and fits every body. How much there is of each is painted or worked out roughly here, and the shader breaks it up.

import { DataArrayTexture, LinearFilter, LinearMipmapLinearFilter, MathUtils, RepeatWrapping, SRGBColorSpace, Vector2, Vector3 } from 'three';

const { clamp, smoothstep } = MathUtils;

/** In the order of the pictures: the driver's side, the other one, the front, the rear, and from above. */
export const SIDES = 5;
/** What part of the resting car they show, in metres. */
export const ROOM = { from: new Vector3(-1, 0, -2.5), size: new Vector3(2, 1.5, 5) };
const [WIDE, HIGH] = [1024, 320];
/** Pixels, the side of the picture of a cover. */
export const COVER = 512;

/** What can lie on the paint, in the order of the numbers in the pictures. */
export const MARKS = ['rust', 'primer', 'mud', 'other'] as const;
export type Mark = (typeof MARKS)[number];

/** Where the wheels are, seen from beside. */
export interface Arches {
  front: Vector3;
  rear: Vector3;
}

/** What photos have shown of the bodywork: the roots of the light, times how much there is of it. Its rows and sides follow each other. */
export interface PhotoSkin {
  width: number;
  height: number;
  pixels: Uint8Array;
}

/** What seats and door panels are covered with: a square picture that repeats, and how often in a metre. */
export interface Cover {
  pixels: Uint8ClampedArray;
  perMetre: number;
}

/** Which of the kinds of surfaces in the shader something is. */
export const KINDS = { usual: 0, bodywork: 1, seats: 2, doors: 3 } as const;

export class Skin {
  private readonly amounts = new Uint8Array(WIDE * HIGH * SIDES * 4);
  readonly uniforms = {
    marks: { value: picturesOf(this.amounts, WIDE, HIGH, SIDES) },
    laid: { value: picturesOf(new Uint8Array(SIDES * 4), 1, 1, SIDES) },
    covers: { value: picturesOf(new Uint8Array(COVER * COVER * 8), COVER, COVER, 2) },
    perMetre: { value: new Vector2(4, 4) },
    otherColor: { value: new Vector3(0.5, 0.5, 0.5) },
    tired: { value: 0 },
  };

  constructor() {
    Object.assign(this.uniforms.covers.value, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, colorSpace: SRGBColorSpace, anisotropy: 8 });
  }

  /** Puts so much of something in a round spot on the car, or takes everything away there. */
  stamp(at: Vector3, facing: Vector3, radius: number, mark: Mark | 'nothing', strength = 1) {
    for (let side = 0; side < SIDES; side++) {
      const share = shareOf(side, facing);
      if (share < 0.12) continue;
      const [x, y] = placeOn(side, at);
      const [across, up] = [(radius / widthOf(side)) * WIDE, (radius / heightOf(side)) * HIGH];
      for (let row = Math.max(0, Math.floor(y - up)); row <= Math.min(HIGH - 1, y + up); row++) {
        for (let column = Math.max(0, Math.floor(x - across)); column <= Math.min(WIDE - 1, x + across); column++) {
          const away = Math.hypot((column - x) / across, (row - y) / up);
          if (away >= 1) continue;
          const much = 255 * strength * (1 - smoothstep(away, 0.35, 1));
          const spot = ((side * HIGH + row) * WIDE + column) * 4;
          for (let i = 0; i < 4; i++) {
            const before = this.amounts[spot + i];
            this.amounts[spot + i] = mark === 'nothing' ? Math.min(before, 255 - much) : MARKS[i] === mark ? Math.max(before, Math.min(255, before * 0.5 + much)) : before;
          }
        }
      }
    }
    this.uniforms.marks.value.needsUpdate = true;
  }

  /** Puts rust or mud where it gathers on every car. What was painted by hand stays. `much` goes from 0 to 1. */
  gather(mark: 'rust' | 'mud', much: number, arches: Arches) {
    if (!much) return;
    const place = mark === 'rust' ? rustAt : mudAt;
    const at = new Vector3();
    for (let side = 0; side < SIDES; side++) {
      for (let row = 0; row < HIGH; row++) {
        for (let column = 0; column < WIDE; column++) {
          spotOn(side, column, row, at);
          const likely = place(side, at, arches);
          if (likely <= 0) continue;
          const patchy = 0.55 * hills(at, 2.3, side) + 0.45 * hills(at, 6.1, side + 9);
          const here = clamp(likely * much * 1.5 + (patchy - 0.62) * (1.25 - much * 0.5), 0, 1);
          const spot = ((side * HIGH + row) * WIDE + column) * 4 + MARKS.indexOf(mark);
          this.amounts[spot] = Math.max(this.amounts[spot], here * 255);
        }
      }
    }
    this.uniforms.marks.value.needsUpdate = true;
  }

  clear() {
    this.amounts.fill(0);
    this.uniforms.marks.value.needsUpdate = true;
  }

  /** Everything that was painted, to keep it, and to put it back. */
  get painted(): Uint8Array {
    return this.amounts.slice();
  }

  set painted(amounts: Uint8Array) {
    this.amounts.set(amounts.subarray(0, this.amounts.length));
    this.uniforms.marks.value.needsUpdate = true;
  }

  /** Lays on what photos have shown, or takes that away. */
  setLaid(laid: PhotoSkin | null) {
    const { value } = this.uniforms.laid;
    value.dispose();
    this.uniforms.laid.value = laid ? picturesOf(laid.pixels, laid.width, laid.height, SIDES) : picturesOf(new Uint8Array(SIDES * 4), 1, 1, SIDES);
  }

  /** Covers the seats or the doors with something. */
  setCover(which: 'seats' | 'doors', { pixels, perMetre }: Cover) {
    const layer = KINDS[which] - KINDS.seats;
    const { covers, perMetre: many } = this.uniforms;
    (covers.value.image.data as Uint8Array).set(pixels, layer * COVER * COVER * 4);
    covers.value.needsUpdate = true;
    many.value.setComponent(layer, perMetre);
  }

  dispose() {
    for (const { value } of [this.uniforms.marks, this.uniforms.laid, this.uniforms.covers]) value.dispose();
  }
}

function picturesOf(data: Uint8Array, width: number, height: number, layers: number): DataArrayTexture {
  const pictures = new DataArrayTexture(data, width, height, layers);
  Object.assign(pictures, { minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true, anisotropy: 4, needsUpdate: true });
  return pictures;
}

// Between the car and the pictures

/** How much of something that faces this way is seen from a side. */
function shareOf(side: number, { x, y, z }: Vector3): number {
  return Math.max(0, [x, -x, z, -z, y][side]);
}

function widthOf(side: number): number {
  return side === 2 || side === 3 ? ROOM.size.x : ROOM.size.z;
}

function heightOf(side: number): number {
  return side === 4 ? ROOM.size.x : ROOM.size.y;
}

/** The pixel of a picture that a place on the car is on. */
function placeOn(side: number, at: Vector3): [x: number, y: number] {
  const { x, y, z } = at.clone().sub(ROOM.from).divide(ROOM.size);
  const [across, up] = side === 4 ? [z, x] : [side < 2 ? z : x, y];
  return [across * WIDE, up * HIGH];
}

/** And the place that a pixel shows. What it can't tell is in the middle of the car. */
function spotOn(side: number, column: number, row: number, into: Vector3): Vector3 {
  const [across, up] = [(column + 0.5) / WIDE, (row + 0.5) / HIGH];
  if (side === 4) into.set(up, 0.5, across);
  else if (side < 2) into.set(0.5, up, across);
  else into.set(across, up, 0.5);
  return into.multiply(ROOM.size).add(ROOM.from);
}

// Where it gathers

/** How likely a spot rusts, from 0 to 1: low down, round the wheels, and where water stands. */
function rustAt(side: number, { x, y, z }: Vector3, { front, rear }: Arches): number {
  if (side === 4) return Math.max(0.5 * near(z, front.z + 0.72, 0.1), 0.45 * near(z, 0.86, 0.06), 0.5 * near(z, rear.z - 0.82, 0.08), 0.35 * near(Math.abs(x), 0.62, 0.05));
  const low = 1 - smoothstep(y, 0.24, 0.47);
  if (side > 1) return Math.max(0.8 * low, 0.35 * near(y, 0.86, 0.06));
  const arch = Math.max(...[front, rear].map((wheel) => near(Math.hypot(z - wheel.z, y - wheel.y), 0.365, 0.07)));
  const behind = Math.max(near(z, front.z - 0.5, 0.16), near(z, rear.z - 0.5, 0.2)) * (1 - smoothstep(y, 0.4, 0.75));
  return Math.max(0.95 * low, arch, 0.8 * behind, 0.25 * near(y, 0.84, 0.03));
}

/** Mud flies up behind the wheels and lies along the sills. */
function mudAt(side: number, { y, z }: Vector3, { front, rear }: Arches): number {
  if (side === 4) return 0;
  const low = 1 - smoothstep(y, 0.2, side > 1 ? 0.6 : 0.72);
  if (side > 1) return low;
  const flown = Math.max(...[front, rear].map((wheel) => near(z, wheel.z - 0.42, 0.45))) * (1 - smoothstep(y, 0.3, 0.95));
  return Math.max(0.75 * low, flown);
}

/** 1 at a value, and less beside it, down to 0 so far off. */
function near(value: number, at: number, reach: number): number {
  return Math.max(0, 1 - Math.abs(value - at) / reach);
}

/** Smooth hills from 0 to 1, so many in a metre. */
function hills({ x, y, z }: Vector3, many: number, seed: number): number {
  const spot = [x, y, z].map((value) => value * many + 50);
  const cell = spot.map(Math.floor);
  const [u, v, w] = spot.map((value, i) => smoothstep(value - cell[i], 0, 1));
  const at = (i: number, j: number, k: number) => chance(cell[0] + i, cell[1] + j, cell[2] + k, seed);
  const along = (j: number, k: number) => at(0, j, k) * (1 - u) + at(1, j, k) * u;
  return (along(0, 0) * (1 - v) + along(1, 0) * v) * (1 - w) + (along(0, 1) * (1 - v) + along(1, 1) * v) * w;
}

function chance(x: number, y: number, z: number, seed: number): number {
  let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 2147483647) ^ Math.imul(seed + 1, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}

/** For the shader of all surfaces. `at` is in the resting car, `dx` and `dy` how that changes from pixel to pixel. */
export const SKIN = /* glsl */ `
uniform sampler2DArray marks, laid, covers;
uniform vec2 perMetre;
uniform vec3 otherColor;
uniform float tired;
vec4 fromFiveSides(sampler2DArray pictures, vec3 at, vec3 dx, vec3 dy, vec3 facing) {
  const vec3 size = vec3(${ROOM.size.toArray().map((n) => n.toFixed(4)).join(', ')});
  at = (at - vec3(${ROOM.from.toArray().map((n) => n.toFixed(4)).join(', ')})) / size;
  dx /= size;
  dy /= size;
  vec3 share = facing * facing;
  share *= share;
  share /= share.x + share.y + share.z;
  vec4 sum = vec4(0.0);
  if (share.x > 0.01) sum += share.x * textureGrad(pictures, vec3(at.zy, facing.x > 0.0 ? 0.0 : 1.0), dx.zy, dy.zy);
  if (share.z > 0.01) sum += share.z * textureGrad(pictures, vec3(at.xy, facing.z > 0.0 ? 2.0 : 3.0), dx.xy, dy.xy);
  if (share.y > 0.01 && facing.y > 0.0) sum += share.y * textureGrad(pictures, vec3(at.zx, 4.0), dx.zx, dy.zx);
  return sum;
}`;
