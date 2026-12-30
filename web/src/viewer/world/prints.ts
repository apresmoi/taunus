// Two moving squares of ground. A layer holds one patch and a texel of its neighbours
// on each edge, so a filtered sample never sees a seam. Only changed layers go to the GPU.
import { DataArrayTexture, LinearFilter, Vector2 } from 'three';
import { COVERS } from '../../sim/land';

const TILES = 9;
const NEAR = 1.28; // metres, giving one centimetre per texel
const FAR = NEAR * 6;
const COUNT = TILES * TILES;
const mod = (x: number) => x - TILES * Math.floor(x / TILES);
const key = (x: number, z: number) => x * 65536 + z;

export interface Stroke {
  x: number;
  z: number;
  endX: number;
  endZ: number;
  width: number;
  depth: number;
  travel: number;
  slip: number;
  locked?: boolean;
  dirt?: boolean;
  body?: boolean;
}

// The soil breaks into small lumps. Anchor them to the ground across page and stroke boundaries.
function crumb(x: number, z: number) {
  const bits = Math.imul(x, 73856093) ^ Math.imul(z, 19349663);
  return (Math.imul(bits ^ bits >>> 13, 1597334677) >>> 0) / 4294967296;
}

// Estimated tyre contact width, sipes and displaced material. Red and green store millimetres
// below and above grade. Blue stores the impression, alpha the direction the stems were bent.
function press(pixels: Uint8Array, base: number, size: number, step: number, west: number, south: number, mark: Stroke) {
  const x = west * step, z = south * step;
  const dx = mark.endX - mark.x, dz = mark.endZ - mark.z;
  const length = Math.hypot(dx, dz);
  if (length < 0.0001) return false;
  const alongX = dx / length, alongZ = dz / length;
  const half = mark.width / 2;
  const reach = half + 0.125 + step;
  const lowX = Math.max(0, Math.floor((Math.min(mark.x, mark.endX) - reach - x) / step));
  const lowZ = Math.max(0, Math.floor((Math.min(mark.z, mark.endZ) - reach - z) / step));
  const highX = Math.min(size - 1, Math.ceil((Math.max(mark.x, mark.endX) + reach - x) / step));
  const highZ = Math.min(size - 1, Math.ceil((Math.max(mark.z, mark.endZ) + reach - z) / step));
  if (highX < lowX || highZ < lowZ) return false;
  const heading = Math.round((Math.atan2(dx, dz) / (2 * Math.PI) + 0.5) * 255);
  const depth = Math.min(255, 1000 * mark.depth);
  const detail = step < 0.03 && !mark.body ? 1 - mark.slip : 0;
  const wall = Math.min(0.072, 0.028 + mark.depth * 0.72);
  const blur = Math.max(step, depth ? 0.023 + 0.019 * mark.slip : 0.012);
  for (let row = lowZ; row <= highZ; row++) {
    const centreZ = (south + row) * step;
    const forward = centreZ - mark.z;
    for (let column = lowX; column <= highX; column++) {
      const centreX = (west + column) * step;
      const lateral = centreX - mark.x;
      const along = lateral * alongX + forward * alongZ;
      const beyond = Math.max(0, -along, along - length);
      if (beyond > (mark.locked ? 0.125 : blur)) continue;
      const across = lateral * alongZ - forward * alongX;
      let edge = Math.abs(across) - half;
      if (edge > 1.65 * wall + blur) continue;
      let scatter = 0.5;
      let torn = 1;
      if (depth && (mark.body || edge > -0.05)) {
        const east = Math.floor(centreX * 100);
        const north = Math.floor(centreZ * 100);
        scatter = 0.57 * crumb(east >> 2, north >> 2) + 0.43 * crumb(east, north);
        edge -= (scatter - 0.5) * (0.028 + 0.044 * mark.slip);
        if (mark.body) {
          // The sill digs in by degrees, ripping through the turf in clumps.
          const end = Math.min(along, length - along) / Math.min(half, length * 0.38);
          const corner = (across / half) ** 2;
          torn = Math.max(0, Math.min(1, end * 1.62 - corner * 0.73 + scatter * 0.28));
          torn *= 0.82 + 0.18 * crumb(east >> 3, north >> 3);
        }
      }
      const at = base + 4 * (row * size + column);
      const cover = Math.max(0, Math.min(1, 0.5 - edge / blur)) * Math.min(1, 2 - beyond / blur) * torn;
      if (mark.locked && along > length + blur) {
        if (edge < 0.02 && !pixels[at]) {
          const ridge = Math.max(0, 1 - ((beyond - 0.063) / 0.052) ** 2);
          pixels[at + 1] = Math.max(pixels[at + 1], Math.round(depth * 0.76 * ridge));
        }
        continue;
      }
      if (cover <= 0) {
        if (!pixels[at] && depth > 0) {
          const radius = wall * (0.44 + 0.52 * scatter);
          const rim = Math.max(0, 1 - ((edge - radius * 0.69) / radius) ** 2);
          const heaped = depth * torn * rim * rim * (0.11 + 0.36 * scatter + 0.27 * mark.slip);
          pixels[at + 1] = Math.max(pixels[at + 1], Math.round(heaped));
        }
        continue;
      }
      // Five ribs with offset, angled cuts in their shoulders. A slide scours the detail away.
      const rib = across / 0.03;
      const groove = Math.max(0, 1 - Math.abs(rib - Math.floor(rib) - 0.5) * 5);
      const pitch = (mark.travel + along + 0.39 * Math.abs(across)) / 0.042 + Math.round(rib) * 0.39;
      const sipe = Math.max(0, 1 - Math.abs(pitch - Math.round(pitch)) * 5);
      const print = cover * (1 - detail * Math.max(0.83 * groove, 0.62 * sipe));
      if (depth <= 0) {
        const channel = mark.dirt ? 3 : 2;
        pixels[at + channel] = Math.max(pixels[at + channel], Math.round(255 * print * mark.slip));
        continue;
      }
      const cut = Math.round(depth * cover - Math.min(6, depth * 0.51) * (cover - print));
      if (cut < pixels[at]) continue;
      pixels[at] = Math.max(1, cut);
      pixels[at + 1] = 0;
      pixels[at + 2] = Math.round(255 * print);
      pixels[at + 3] = heading;
    }
  }
  return true;
}

export class Prints {
  readonly centre = new Vector2();
  readonly map: DataArrayTexture;
  private readonly size: number;
  private readonly pixels: Uint8Array;
  private readonly pages = new Map<number, Stroke[]>();
  private readonly locations = new Float64Array(COUNT * 2).fill(NaN);
  private readonly written = new Set<number>();

  constructor(phone: boolean) {
    this.size = (phone ? 64 : 128) + 2;
    this.pixels = new Uint8Array(4 * this.size ** 2 * COUNT * 2);
    this.map = new DataArrayTexture(this.pixels, this.size, this.size, COUNT * 2);
    this.map.minFilter = this.map.magFilter = LinearFilter;
    this.map.needsUpdate = true;
  }

  get marked() {
    return this.written.size > 0;
  }
  private clear(layer: number) {
    if (!this.written.delete(layer)) return;
    const stride = this.size ** 2 * 4;
    this.pixels.fill(0, layer * stride, (layer + 1) * stride);
    this.map.addLayerUpdate(layer);
    this.map.needsUpdate = true;
  }

  private draw(layer: number, width: number, column: number, row: number, stroke: Stroke) {
    const count = this.size - 2;
    const step = width / count;
    // Compute both copies of a gutter texel from exactly the same world grid index.
    if (!press(this.pixels, layer * this.size ** 2 * 4, this.size, step,
      column * count - 0.5, row * count - 0.5, stroke)) return;
    this.written.add(layer);
    this.map.addLayerUpdate(layer);
    this.map.needsUpdate = true;
  }

  // Reconstruct a returning patch from its strokes, including those laid down by the body.
  move(x: number, z: number) {
    for (const width of [NEAR, FAR]) {
      const column = Math.floor(x / width), row = Math.floor(z / width);
      const offset = width === NEAR ? 0 : COUNT;
      if (this.locations[offset + mod(column) + TILES * mod(row)] === key(column, row)
        && Math.floor(this.centre.x / width) === column && Math.floor(this.centre.y / width) === row) continue;
      const radius = (TILES - 1) / 2;
      for (let j = row - radius; j <= row + radius; j++) {
        for (let i = column - radius; i <= column + radius; i++) {
          const layer = offset + mod(i) + TILES * mod(j);
          if (this.locations[layer] === key(i, j)) continue;
          this.locations[layer] = key(i, j);
          this.clear(layer);
          const strokes = this.pages.get(width === FAR ? key(i, j) : key(Math.floor(i / 6), Math.floor(j / 6)));
          if (strokes) for (const stroke of strokes) this.draw(layer, width, i, j, stroke);
        }
      }
    }
    this.centre.set(x, z);
  }

  add(stroke: Stroke) {
    for (const width of [NEAR, FAR]) {
      const reach = stroke.width / 2 + 0.14 + 2 * width / (this.size - 2);
      const first = Math.floor((Math.min(stroke.x, stroke.endX) - reach) / width);
      const last = Math.floor((Math.max(stroke.x, stroke.endX) + reach) / width);
      const start = Math.floor((Math.min(stroke.z, stroke.endZ) - reach) / width);
      const end = Math.floor((Math.max(stroke.z, stroke.endZ) + reach) / width);
      for (let j = start; j <= end; j++) {
        for (let i = first; i <= last; i++) {
          const location = key(i, j);
          if (width === FAR) {
            let page = this.pages.get(location);
            if (!page) this.pages.set(location, page = []);
            // Bound repeated passes in a single patch independently of the length of the drive.
            if (page.length >= 2048) page.splice(0, 512);
            page.push(stroke);
          }
          const layer = (width === NEAR ? 0 : COUNT) + mod(i) + TILES * mod(j);
          if (this.locations[layer] === location) this.draw(layer, width, i, j, stroke);
        }
      }
    }
  }

  reset() {
    for (const layer of this.written) this.clear(layer);
    this.pages.clear();
  }
}

export const samplePrints = `
uniform highp sampler2DArray prints;
uniform vec2 printCentre;
uniform bool marked;

vec4 printAt(vec2 spot, bool fine) {
  vec2 block = spot / (fine ? ${NEAR} : ${FAR});
  vec2 page = mod(floor(block), ${TILES}.);
  float layer = page.x + ${TILES}. * page.y + (fine ? 0. : ${COUNT}.);
  float width = float(textureSize(prints, 0).x);
  return textureLod(prints, vec3((fract(block) * (width - 2.) + 1.) / width, layer), 0.);
}

float printRange(vec2 spot) {
  vec2 delta = abs(spot - printCentre);
  return max(delta.x, delta.y);
}
`;

export const foldStems = `
  if (marked && (kind == BLADE || kind == TUFT)) {
    vec2 root = instanceMatrix[3].xz;
    float range = printRange(root);
    if (range < 30.) {
      vec4 mark = printAt(root, range < 5.);
      if (instanceMatrix[1].w >= 12.) {
        // A piece of a crop is wider than a tyre. It goes down where either end is run over too.
        vec4 end = printAt(place.xz, range < 5.);
        if (end.r > mark.r) mark = end;
      }
      if (mark.r > .002) {
        float bend = smoothstep(.0, .023, mark.r) * (1. - smoothstep(23., 30., range));
        float angle = (mark.a - .5) * 6.2831853;
        float tip = max(0., place.y - instanceMatrix[3].y);
        place.xz += vec2(sin(angle), cos(angle)) * tip * .87 * bend;
        place.y -= .91 * bend * tip;
      }
    }
  }
`;

export const wheelPrints = `
float cut(vec4 mark) { return .255 * (mark.r - mark.g); }

void wheelPrints() {
  if (!marked) return;
  float range = printRange(place.xz);
  if (range > 30.) return;
  float fine = 1. - smoothstep(3.57, 5., range);
  vec2 point = place.xz;
  vec4 nearMark = fine > .0 ? printAt(point, true) : vec4(0.);
  vec4 farMark = fine < 1. ? printAt(point, false) : vec4(0.);
  vec4 mark = mix(farMark, nearMark, fine);
  if (dot(mark, vec4(1.)) <= .0) return;
  float fade = 1. - smoothstep(23., 30., range);
#ifndef MIDDLE
  if (mark.r + mark.g < .0001) {
#endif
    // Rubber and the dirt carried back to the road wear off between the grains of aggregate.
    float grain = clamp(.89 + .27 * grit.r + .28 * grit.g + .16 * (mottling - .5), .36, 1.);
    color = mix(color, vec3(.091, .087, .083), .86 * mark.b * grain * fade);
    color = mix(color, vec3(.506, .402, .307) + .13 * grit.b, mark.a * grain * fade);
#ifndef MIDDLE
    return;
  }
#ifndef PHONE
  if (nearMark.r > .01 && depth < 9.) {
    // Follow the line of sight into the cut until it meets a wall or the floor.
    float height = cut(nearMark);
    vec2 shift = ray.xz * min(.26, height / max(.095, -ray.y)) * fine;
    for (int i = 1; i <= 7; i++) {
      float share = float(i) / 7.;
      vec2 next = place.xz + share * shift;
      vec4 sampleAt = printAt(next, true);
      if (cut(sampleAt) < share * height) break;
      point = next;
      nearMark = sampleAt;
    }
    mark = mix(farMark, nearMark, fine);
  }
#endif
  float depression = cut(mark);
  if (fine > .0) {
    vec2 step = vec2(${NEAR} / float(textureSize(prints, 0).x - 2), 0.);
    vec2 slope = vec2(cut(printAt(point + step.xy, true)) - cut(printAt(point - step.xy, true)),
                      cut(printAt(point + step.yx, true)) - cut(printAt(point - step.yx, true))) / (2. * step.x);
    float direct = dot(normalize(vec3(slope.x, 1., slope.y)), sun) / sun.y;
    bump *= mix(1., clamp(direct, .16, 1.26), fine * .84 * smoothstep(.0, .014, nearMark.r + nearMark.g));
  }
  float loose = smoothstep(.0002, .013, -depression);
  float shadow = smoothstep(.0, .052, depression);
  float pressure = mark.b * (.87 + .13 * mottling);
  float dark = (.135 + .11 * bed.w) * pressure + (.11 + .09 * bed.w) * shadow;
  vec3 turned = mix(color, vec3(.344, .265, .184) + .085 * grit.g, (.13 + .26 * bed.w) * pressure);
  // Grass that has been run over lies flat and shows its pale undersides. Bare and tilled soil only gets darker.
  float cover = floor((border.y > .1 && side > border.y ? border.w : border.z) + .5);
  if (side > border.x && (cover < ${COVERS.indexOf('bare')}. || cover > ${COVERS.indexOf('rock')}.))
    turned = mix(turned, vec3(.385, .356, .177) + .15 * grit.b, .49 * pressure);
  color = mix(color, turned * (1. - dark + loose * (.09 * grit.r - .046)), fade);
#endif
}
`;
