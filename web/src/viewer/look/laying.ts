// Lays a photo on the bodywork. For each spot of the five pictures of skin.ts the graphics card finds the place on the
// car, where that is in the photo, and whether anything stood in between. What comes out is kept as a picture like them.

import { type Camera, CanvasTexture, Color, DoubleSide, HalfFloatType, LinearFilter, Matrix3, Matrix4, NearestFilter, OrthographicCamera, PerspectiveCamera, RGBAFormat, ShaderMaterial, SRGBColorSpace, UnsignedByteType, Vector2, Vector3, type WebGLRenderer, WebGLRenderTarget } from 'three';
import type { Shot } from '../car/match';
import { CORNERS } from './corners';
import { Sheet, WHOLE } from './sheet';
import { KINDS, type PhotoSkin, ROOM, SIDES } from './skin';

const DEPTHS = 1024; // pixels of the picture of what stands in between, the longer side
const LEAST = 0.03; // metres by which something has to stand in front to be in between

export interface LayingOptions {
  /** The colour of the paint, to tell it from what lies on it. */
  paint: Color;
  /** Whether to lay on everything, or only what isn't paint: rust, stickers, dirt. */
  everything: boolean;
  /** What photos have shown before. */
  before: PhotoSkin | null;
  /** Pixels across and up of each picture. */
  size: { width: number; height: number };
}

/** `draw` draws everything solid with another material. The car has to be shut. */
export function lay(renderer: WebGLRenderer, homes: { value: unknown }, draw: (camera: Camera, material: ShaderMaterial, target: WebGLRenderTarget) => void, photo: HTMLCanvasElement, shot: Shot, { paint, everything, before, size: { width, height } }: LayingOptions): PhotoSkin {
  const target = (wide: number, high: number, type: typeof HalfFloatType | typeof UnsignedByteType) => new WebGLRenderTarget(wide, high, { type, format: RGBAFormat, minFilter: NearestFilter, magFilter: NearestFilter });
  const places = target(width, height, HalfFloatType);
  const larger = Math.max(photo.width, photo.height);
  const depths = target(Math.round((DEPTHS * photo.width) / larger), Math.round((DEPTHS * photo.height) / larger), HalfFloatType);
  const result = target(width, height, UnsignedByteType);
  const picture = new CanvasTexture(photo);
  Object.assign(picture, { colorSpace: SRGBColorSpace, minFilter: LinearFilter, generateMipmaps: false });

  const place = makePass(homes, `gl_FragColor = vec4(vPart, kind == ${KINDS.bodywork} ? 1.0 : 0.0);`, 'onto * vec4(vPart, 1.0)');
  const depth = makePass(homes, 'gl_FragColor = vec4(distance(vPlace, cameraPosition), 0.0, 0.0, 1.0);', 'projectionMatrix * viewMatrix * vec4(vPlace, 1.0)');
  const across = new Vector2(photo.width / larger, photo.height / larger);
  draw(cameraOf(shot, across), depth, depths);

  const project = new ShaderMaterial({
    uniforms: {
      places: { value: places.texture },
      depths: { value: depths.texture },
      photo: { value: picture },
      eye: { value: shot.eye },
      toCamera: { value: new Matrix3().setFromMatrix4(new Matrix4().makeRotationFromQuaternion(shot.rotation.clone().invert())) },
      focal: { value: shot.focal },
      across: { value: across },
      paint: { value: new Vector3().setFromColor(paint) },
      gain: { value: new Vector3(1, 1, 1) },
      everything: { value: true },
      texel: { value: new Vector2(1 / width, 1 / height) },
    },
    depthTest: false,
    depthWrite: false,
    vertexShader: WHOLE,
    fragmentShader: PROJECTING,
  });
  const sheet = new Sheet(renderer);
  const none = new OrthographicCamera();
  const run = () => {
    const pixels = new Uint8Array(width * height * SIDES * 4);
    for (let side = 0; side < SIDES; side++) {
      place.uniforms.onto.value = ontoSide(side);
      draw(none, place, places);
      sheet.paint(project, result);
      renderer.readRenderTargetPixels(result, 0, 0, width, height, pixels.subarray(side * width * height * 4, (side + 1) * width * height * 4));
    }
    return pixels;
  };
  // A photo is darker or yellower than the paint in daylight. The first time tells by how much.
  let pixels = run();
  project.uniforms.gain.value = gainFrom(pixels, paint);
  project.uniforms.everything.value = everything;
  pixels = run();
  for (const thing of [places, depths, result, picture, place, depth, project]) thing.dispose();
  if (before && before.width === width && before.height === height) {
    for (let i = 0; i < pixels.length; i += 4) {
      const left = 1 - pixels[i + 3] / 255;
      for (let k = 0; k < 4; k++) pixels[i + k] = Math.min(255, pixels[i + k] + before.pixels[i + k] * left);
    }
  }
  return { width, height, pixels };
}

/** What turns the usual colour of the photo into that of the paint. */
function gainFrom(pixels: Uint8Array, paint: Color): Vector3 {
  const seen: [number[], number[], number[]] = [[], [], []];
  for (let i = 0; i < pixels.length; i += 4 * 37) {
    if (pixels[i + 3] > 200) for (let k = 0; k < 3; k++) seen[k].push((pixels[i + k] / pixels[i + 3]) ** 2);
  }
  const usual = seen.map((values) => values.sort((a, b) => a - b)[values.length >> 1] ?? 0.2);
  return new Vector3(...paint.toArray().map((value, k) => Math.min(Math.max((value + 0.01) / (usual[k] + 0.01), 0.35), 3)));
}

function cameraOf({ eye, rotation, focal }: Shot, across: Vector2): PerspectiveCamera {
  const camera = new PerspectiveCamera();
  camera.position.copy(eye);
  camera.quaternion.copy(rotation);
  camera.updateMatrixWorld();
  const [near, far] = [0.1, 40];
  camera.projectionMatrix.set(focal / across.x, 0, 0, 0, 0, focal / across.y, 0, 0, 0, 0, (far + near) / (near - far), (2 * far * near) / (near - far), 0, 0, -1, 0);
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  return camera;
}

/** From a place in the car to that on a picture of one side, with what is seen first from there in front. */
function ontoSide(side: number): Matrix4 {
  const { from, size } = ROOM;
  const row = (axis: 'x' | 'y' | 'z', turn = 1) => {
    const all = { x: 0, y: 0, z: 0, [axis]: (2 * turn) / size[axis] };
    return [all.x, all.y, all.z, turn * ((-2 * from[axis]) / size[axis] - 1)] as const;
  };
  const [right, up, deep] = [
    [row('z'), row('y'), row('x', -1)],
    [row('z'), row('y'), row('x')],
    [row('x'), row('y'), row('z', -1)],
    [row('x'), row('y'), row('z')],
    [row('z'), row('x'), row('y', -1)],
  ][side];
  return new Matrix4().set(...right, ...up, ...deep, 0, 0, 0, 1);
}

function makePass(homes: { value: unknown }, fragment: string, position: string): ShaderMaterial {
  const passed = 'varying highp vec3 vPlace, vPart;\nflat varying int kind;';
  return new ShaderMaterial({
    uniforms: { ...(homes as Record<string, { value: unknown }>), onto: { value: new Matrix4() } },
    side: DoubleSide,
    vertexShader: /* glsl */ `
      uniform highp sampler2D looks;
      uniform mat4 onto;
      ${passed}
      #define UNDAMAGED
      ${CORNERS}
      void main() {
        int number = NUMBER;
        vPlace = placeIn(homeOf(number), position);
        vec4 inPart = texelFetch(homes, ivec2(3, number), 0);
        vPart = position * (inPart.w < 0.0 ? length(homeOf(NUMBER)[0].xyz) : inPart.w) + inPart.xyz;
        kind = int(texelFetch(looks, ivec2(3, number), 0).w + 0.5) >> 9;
        gl_Position = ${position};
      }`,
    fragmentShader: `${passed}\nvoid main() { ${fragment} }`,
  });
}

const PROJECTING = /* glsl */ `
uniform highp sampler2D places, depths;
uniform sampler2D photo;
uniform highp vec3 eye;
uniform mat3 toCamera;
uniform float focal;
uniform vec2 across, texel;
uniform vec3 paint, gain;
uniform bool everything;
varying vec2 vAt;
void main() {
  gl_FragColor = vec4(0.0);
  vec4 here = texture2D(places, vAt);
  if (here.w < 0.5) return;
  vec4 beside = texture2D(places, vAt + vec2(texel.x, 0.0)), above = texture2D(places, vAt + vec2(0.0, texel.y));
  if (beside.w < 0.5) beside = 2.0 * here - texture2D(places, vAt - vec2(texel.x, 0.0));
  if (above.w < 0.5) above = 2.0 * here - texture2D(places, vAt - vec2(0.0, texel.y));
  vec3 facing = normalize(cross(beside.xyz - here.xyz, above.xyz - here.xyz));
  vec3 way = eye - here.xyz;
  float away = length(way);
  float straight = abs(dot(facing, way / away));
  vec3 seen = toCamera * -way;
  if (seen.z > -0.1) return;
  vec2 at = focal * seen.xy / -seen.z / across; // from -1 to 1
  vec2 inside = smoothstep(vec2(1.0), vec2(0.96), abs(at));
  float share = inside.x * inside.y * smoothstep(0.12, 0.4, straight);
  vec2 spot = at * 0.5 + 0.5;
  // What stands in between, looked for in a few places around, or its edge would be laid on as well
  for (int i = 0; i < 9; i++) {
    vec2 around = vec2(float(i % 3) - 1.0, float(i / 3) - 1.0) * 2.5 / vec2(textureSize(depths, 0));
    float first = texture2D(depths, spot + around).r;
    if (first > 0.0 && first < away - ${LEAST.toFixed(3)} - 0.02 * (1.0 - straight)) share *= i == 4 ? 0.0 : 0.6;
  }
  if (share < 0.02) return;
  vec3 color = texture2D(photo, spot).rgb * gain;
  if (!everything) {
    // Paint in any light is its colour with some white. How much of what is there does that leave unexplained?
    float pp = dot(paint, paint), pw = dot(paint, vec3(1.0)), ww = 3.0, cp = dot(color, paint), cw = dot(color, vec3(1.0));
    float under = max(pp * ww - pw * pw, 1e-5);
    float a = clamp((cp * ww - cw * pw) / under, 0.0, 4.0);
    float b = max((cw - a * pw) / ww, 0.0);
    float left = length(color - a * paint - b * vec3(1.0)) / (length(color) + 0.03);
    // What is much darker than the paint and has lost its colour is a hole, a gap or dirt.
    share *= smoothstep(0.1, 0.24, left);
  }
  gl_FragColor = vec4(sqrt(clamp(color, 0.0, 1.0)) * share, share);
}`;
