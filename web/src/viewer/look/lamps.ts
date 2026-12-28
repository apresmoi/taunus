// Where light comes from: a bright sky with a lamp over the viewer's shoulder, and a dark floor. What shines shows
// large lamps with soft edges, as in a photographer's studio, and nothing else: there are no surroundings to mirror.

import { HalfFloatType, type IUniform, LinearFilter, MathUtils, Matrix3, Matrix4, Euler, RedFormat, ShaderMaterial, Vector3, WebGL3DRenderTarget, type WebGLRenderer } from 'three';
import { FOLDING } from './corners';
import { Sheet, WHOLE } from './sheet';

const { clamp, lerp, smoothstep } = MathUtils;

const KEY = new Vector3(-0.55, 0.75, 0.5).normalize(); // over the viewer's shoulder
const SIZE = 128; // pixels of the picture with all directions
export const DULL = 8; // such pictures, from a mirror's to that of something matt
const SAMPLES = 2000;

/** How much light falls from a direction, when the viewer stands at +Z. */
function brightness(way: Vector3): number {
  const sky = lerp(0.75, 1.2, smoothstep(way.y, 0, 1));
  const floor = lerp(0.4, 0.22, smoothstep(-way.y, 0, 1));
  const key = 1.6 * Math.exp((way.dot(KEY) - 1) * 5);
  return lerp(floor, sky + key, smoothstep(way.y, -0.16, 0.16));
}

/**
 * The light on a matt surface that faces some way and on which nothing throws a shadow, as a matrix: the light is
 * w * matrix * w, where w is that way with a 1 behind it. `brightness` is how much light falls from a direction.
 */
export function skyMatrix(brightness: (way: Vector3) => number): Matrix4 {
  const sum = new Array<number>(16).fill(0);
  for (let i = 0; i < SAMPLES; i++) {
    const [x, y, z] = evenly(i, SAMPLES).toArray();
    const light = brightness(new Vector3(x, y, z)) / SAMPLES;
    // The cosine between light and surface as a sum of the first three Legendre polynomials
    const parts = [x, y, z, 1];
    for (let row = 0; row < 4; row++) {
      for (let column = 0; column < 4; column++) {
        const share = row < 3 && column < 3 ? 15 / 8 : row === 3 && column === 3 ? 3 / 8 : 1;
        sum[column * 4 + row] += light * share * parts[row] * parts[column];
      }
    }
  }
  return new Matrix4().fromArray(sum);
}

/** One of many directions that are spread evenly. */
export function evenly(i: number, many: number): Vector3 {
  const y = 1 - (2 * i + 1) / many;
  const across = Math.sqrt(1 - y * y);
  const turn = i * Math.PI * (3 - Math.sqrt(5));
  return new Vector3(Math.cos(turn) * across, y, Math.sin(turn) * across);
}

/** For fragment shaders: where in such a picture a direction is, for something of some roughness. */
export const SPOT = /* glsl */ `
vec3 spotIn(float size, vec3 way, float roughness) {
  return vec3(fold(way) * (size - 2.0) / size * 0.5 + 0.5, (sqrt(roughness) * ${DULL - 1}.0 + 0.5) / ${DULL}.0);
}`;

/** For fragment shaders. Directions are those in the car. */
export const LAMPS = /* glsl */ `
${SPOT}
#define LIGHT float
uniform mat4 sky;
uniform mat3 toLamps;
uniform highp sampler3D lamps;
/** The light on something matt that faces this way. */
float lightFrom(vec3 towards) {
  vec4 at = vec4(towards, 1.0);
  return max(dot(at, sky * at), 0.0);
}
/** What something mirrors that looks this way. It is 0 for a mirror and 1 for something matt. */
float mirroredFrom(vec3 towards, float roughness) {
  return texture(lamps, spotIn(${SIZE}.0, toLamps * towards, roughness)).r;
}`;

const SHOWN = /* glsl */ `
float strip(float height, float low, float high, float edge) {
  return smoothstep(low - edge, low + edge, height) * smoothstep(-high - edge, -high + edge, -height);
}
vec3 shown(vec3 way) {
  float height = asin(clamp(way.y, -1.0, 1.0));
  float away = 0.5 - 0.5 * way.z / max(length(way.xz), 1e-4); // 0 towards the viewer
  float ceiling = 1.1 * smoothstep(0.62, 0.95, way.y);
  float cove = strip(height, 0.2, 0.42, 0.07) * (1.3 + 0.7 * away); // a strip of light along the walls, brightest behind the car
  float key = 7.0 * exp((dot(way, vec3(${KEY.toArray().map((value) => value.toFixed(6)).join()})) - 1.0) * 22.0);
  return vec3(0.05 + ceiling + cove + key + 0.1 * smoothstep(0.0, 0.5, -way.y));
}`;

/**
 * Draws all directions as they are seen in something of one roughness. The edges of the square go on where it is folded.
 * `shown` is the shader's function of that name, which gives the light from a direction.
 */
export function makePicture(size: number, samples: number, shown: string, uniforms: Record<string, IUniform> = {}): ShaderMaterial {
  return new ShaderMaterial({
    uniforms: { ...uniforms, roughness: { value: 0 } },
    depthTest: false,
    depthWrite: false,
    vertexShader: WHOLE,
    fragmentShader: /* glsl */ `
      uniform float roughness;
      varying vec2 vAt;
      ${FOLDING}
      ${shown}
      void main() {
        vec2 at = (floor(vAt * ${size}.0) + 0.5 - ${size / 2}.0) / ${size / 2 - 1}.0;
        if (abs(at.x) > 1.0) at = vec2(sign(at.x) * 2.0 - at.x, -at.y);
        if (abs(at.y) > 1.0) at = vec2(-at.x, sign(at.y) * 2.0 - at.y);
        vec3 way = unfold(at);
        vec3 side = normalize(cross(abs(way.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0), way));
        vec3 up = cross(way, side);
        float alpha = max(roughness * roughness, 1e-3), all = 0.0;
        vec3 light = vec3(0.0);
        for (int i = 0; i < ${samples}; i++) {
          float share = (float(i) + 0.5) / ${samples}.0;
          float turn = float(i) * 2.3999632;
          float cosine = sqrt((1.0 - share) / (1.0 + (alpha * alpha - 1.0) * share));
          float sine = sqrt(1.0 - cosine * cosine);
          vec3 half_ = way * cosine + (side * cos(turn) + up * sin(turn)) * sine;
          vec3 from = reflect(-way, half_);
          float facing = dot(from, way);
          if (facing <= 0.0) continue;
          light += shown(from) * facing;
          all += facing;
        }
        gl_FragColor = vec4(light / all, 1.0);
      }`,
  });
}

export class Lamps {
  private readonly picture = new WebGL3DRenderTarget(SIZE, SIZE, DULL, { format: RedFormat, type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false });
  private readonly still = skyMatrix(brightness);
  readonly uniforms = {
    sky: { value: this.still.clone() },
    toLamps: { value: new Matrix3() },
    lamps: { value: this.picture.texture },
  };

  constructor(private readonly renderer: WebGLRenderer) {
    this.draw();
    this.follow(0, 0);
  }

  /** Also needed when the graphics card has forgotten the picture. */
  draw() {
    const material = makePicture(SIZE, 96, SHOWN);
    const sheet = new Sheet(this.renderer);
    for (let layer = 0; layer < DULL; layer++) {
      material.uniforms.roughness.value = (layer / (DULL - 1)) ** 2;
      sheet.paint(material, this.picture, layer);
    }
    material.dispose();
  }

  /**
   * Keeps the lamp over the viewer's shoulder. `azimuth` and `height` are where the viewer stands, as angles. When they
   * look up from below, everything swings under the car.
   */
  follow(azimuth: number, height: number) {
    const swing = clamp(-height * 2.2, 0, Math.PI * 0.9);
    const back = new Matrix4().makeRotationFromEuler(new Euler(swing, azimuth, 0, 'YXZ')).transpose();
    this.uniforms.toLamps.value.setFromMatrix4(back);
    this.uniforms.sky.value.copy(back).transpose().multiply(this.still).multiply(back);
  }

  dispose() {
    this.picture.dispose();
  }
}
