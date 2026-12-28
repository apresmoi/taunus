// Fine relief that surfaces have, and the stains on them, as pictures that can be laid side by side. The graphics card
// draws them once at the beginning. Red and green: how steep it is across and up. Alpha: stains, or for yarn how light
// each thread is.

import { LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, ShaderMaterial, type Texture, UnsignedByteType, WebGLArrayRenderTarget, type WebGLRenderer } from 'three';
import { Sheet, WHOLE } from './sheet';

const SIZE = 512;

/** Grains as on castings, cells as on leather, fibres as in wood, a weave, the loops of a carpet, a cover over padding: grained, and never quite flat, and pinholes in a black headliner, through which its pale back shows. */
export const RELIEFS = ['grains', 'cells', 'fibres', 'weave', 'loops', 'cover', 'holes'] as const;
export type Relief = (typeof RELIEFS)[number];

/** Heights for one width of the picture that its brightest colour stands for. */
export const STEEPEST = 256;

export class Reliefs {
  private readonly target = new WebGLArrayRenderTarget(SIZE, SIZE, RELIEFS.length, { type: UnsignedByteType, magFilter: LinearFilter, depthBuffer: false });
  readonly uniforms = { reliefs: { value: this.target.texture as Texture } };

  constructor(private readonly renderer: WebGLRenderer) {
    Object.assign(this.target.texture, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, anisotropy: 4 });
    this.draw();
  }

  /** Also needed when the graphics card has forgotten them. */
  draw() {
    const { target: { texture }, target } = this;
    const material = new ShaderMaterial({ uniforms: { kind: { value: 0 } }, depthTest: false, depthWrite: false, vertexShader: WHOLE, fragmentShader: DRAWING });
    const sheet = new Sheet(this.renderer);
    RELIEFS.forEach((_, layer) => {
      // Smaller copies for looking from afar are made once, from the last.
      const isLast = layer === RELIEFS.length - 1;
      Object.assign(texture, { minFilter: isLast ? LinearMipmapLinearFilter : LinearFilter, generateMipmaps: isLast });
      material.uniforms.kind.value = layer;
      sheet.paint(material, target, layer);
    });
    material.dispose();
  }

  dispose() {
    this.target.dispose();
  }
}

const DRAWING = /* glsl */ `
uniform int kind;
varying vec2 vAt;

/** Always the same number from 0 to 1 for a cell. */
float chance(ivec2 cell, int seed) {
  uvec3 v = uvec3(cell, seed) * 1664525u + 1013904223u;
  v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
  v ^= v >> 16u;
  v.x += v.y * v.z; v.y += v.z * v.x;
  return float(v.y >> 8u) / 16777215.0;
}

/** Smooth hills, so many across and down the picture, which fit its own edges. */
float hills(vec2 at, ivec2 many, int seed) {
  vec2 spot = at * vec2(many);
  ivec2 cell = ivec2(floor(spot));
  vec2 part = spot - vec2(cell);
  part *= part * (3.0 - 2.0 * part);
  ivec2 next = (cell + 1) % many;
  cell %= many;
  return mix(mix(chance(cell, seed), chance(ivec2(next.x, cell.y), seed), part.x), mix(chance(ivec2(cell.x, next.y), seed), chance(next, seed), part.x), part.y);
}

/** 0 on the seams between cells of leather, 1 in their middles. */
float cells(vec2 at, int many) {
  vec2 spot = at * float(many);
  ivec2 cell = ivec2(floor(spot));
  float first = 9.0, second = 9.0;
  for (int y = -1; y <= 1; y++) {
    for (int x = -1; x <= 1; x++) {
      ivec2 other = cell + ivec2(x, y);
      ivec2 wrapped = (other + many) % many;
      float away = distance(spot, vec2(other) + vec2(chance(wrapped, 11), chance(wrapped, 12)));
      if (away < first) { second = first; first = away; } else second = min(second, away);
    }
  }
  return min(1.0, (second - first) * 2.5);
}

/** Yarn that comes up in loops beside each other: how high, and how light. */
vec2 loops(vec2 at) {
  const ivec2 many = ivec2(34, 40);
  vec2 spot = at * vec2(many);
  ivec2 cell = ivec2(floor(spot));
  vec2 highest = vec2(0.0, 0.4);
  for (int y = -1; y <= 1; y++) {
    for (int x = -1; x <= 1; x++) {
      ivec2 other = cell + ivec2(x, y);
      ivec2 wrapped = (other + many) % many;
      vec2 away = spot - vec2(other) - vec2(0.5 + 0.7 * (chance(wrapped, 13) - 0.5), 0.5 + 0.7 * (chance(wrapped, 14) - 0.5));
      float high = (0.7 + 0.3 * chance(wrapped, 15)) * sqrt(max(0.0, 1.0 - dot(away, away) * 2.3));
      if (high > highest.x) highest = vec2(high, chance(wrapped, 16));
    }
  }
  return highest;
}

/** 1 in the holes of a grid, 32 to a picture. */
float holes(vec2 at) {
  return smoothstep(0.19, 0.12, length(fract(at * 32.0) - 0.5));
}

float heightAt(vec2 at) {
  if (kind == 0) return (hills(at, ivec2(256), 1) + 0.8 * hills(at, ivec2(128), 2) + 0.64 * hills(at, ivec2(64), 3)) / 2.44;
  if (kind == 1) return cells(at, 40);
  if (kind == 2) return (hills(at, ivec2(8, 256), 4) + 0.7 * hills(at, ivec2(16, 512), 5) + 0.49 * hills(at, ivec2(4, 64), 6)) / 2.19;
  if (kind == 4) return loops(at).x;
  if (kind == 5) return cells(at, 80) + 1.7 * hills(at, ivec2(3), 21) + 0.9 * hills(at, ivec2(8), 22);
  if (kind == 6) return 0.25 * hills(at, ivec2(256), 1) + 0.4 * hills(at, ivec2(5), 21) - holes(at);
  vec2 turn = at * 64.0 * 6.2831853;
  return 0.5 + 0.25 * sin(turn.x) * sin(turn.y) + 0.5 * (hills(at, ivec2(128), 7) - 0.5);
}

void main() {
  vec2 at = vAt + 1.0; // which is the same spot, but never below 0
  vec2 beside = vec2(0.5 / ${SIZE}.0, 0.0);
  vec2 steep = vec2(heightAt(at + beside) - heightAt(at - beside), heightAt(at + beside.yx) - heightAt(at - beside.yx)) * ${SIZE}.0;
  float stain = 0.0, all = 0.0, share = 1.0;
  if (kind == 2) {
    stain = 0.5 * hills(at, ivec2(3, 34), 30) + 0.3 * hills(at, ivec2(2, 90), 31) + 0.2 * hills(at, ivec2(5, 210), 32); // the grain of wood
    all = 1.0;
  } else if (kind == 3) {
    stain = 0.5 + 0.36 * (hills(at, ivec2(113), 7) - 0.5) + 0.26 * (hills(at, ivec2(150, 40), 33) - 0.5);
    all = 1.0;
  } else if (kind == 4) {
    vec2 loop = loops(at);
    stain = 0.18 + 0.2 * loop.x + 0.2 * loop.y + 0.2 * hills(at, ivec2(170), 34);
    all = 1.0;
  } else if (kind == 6) {
    stain = 0.36 + 0.64 * holes(at) + 0.12 * (hills(at, ivec2(11), 35) - 0.5);
    all = 1.0;
  } else for (int i = 0; i < 5; i++) {
    stain += share * hills(at, ivec2(i == 0 ? 4 : i == 1 ? 9 : i == 2 ? 21 : i == 3 ? 50 : 110), 20 + i);
    all += share;
    share *= 0.62;
  }
  gl_FragColor = vec4(steep / ${STEEPEST}.0 * 0.5 + 0.5, 0.0, stain / all);
}`;
