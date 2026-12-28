// The light on the car when it stands outside: a low sun with the shadows that the trees and the car itself throw on it, and
// a sky that is brightest around the sun. What shines mirrors the road that the car is on, out of pictures that are taken
// around it all the time.

import {
  Color,
  CubeCamera,
  DepthTexture,
  DoubleSide,
  HalfFloatType,
  LinearFilter,
  LinearMipmapLinearFilter,
  Matrix3,
  Matrix4,
  NearestFilter,
  type Object3D,
  OrthographicCamera,
  type PerspectiveCamera,
  RedFormat,
  RGBAFormat,
  Scene,
  ShaderMaterial,
  type Sphere,
  type Texture,
  UnsignedIntType,
  Vector3,
  type WebGLRenderer,
  WebGL3DRenderTarget,
  WebGLCubeRenderTarget,
  WebGLRenderTarget,
} from 'three';
import { CORNERS } from './corners';
import { DULL, makePicture, skyMatrix, SPOT } from './lamps';
import type { Casters } from './light';
import { Sheet } from './sheet';

/** A white sheet that faces the sun is so bright, and one in the shade that faces the sky. The world is painted to match (world/light.ts). */
const [SUN, SKY] = [new Color(1.32, 1.14, 0.86), new Color(0.26, 0.32, 0.42)];
/** What the ground throws back, as a share of the same white: dry grass and tar in the sun. */
const GROUND = new Color(0.2, 0.18, 0.13);
/** The shadow that the car throws reaches so far behind it, in radii of the ball around it. */
const BEHIND = 2.2;
const NEAREST = 0.3; // metres from the middle of the car, from which on it mirrors things

/** How bright one colour of the sky is, seen from below, beside its light on something that lies flat. */
function brightness(sky: number, ground: number, sun: Vector3, glow: number) {
  return (way: Vector3): number => {
    if (way.y < 0) return ground;
    const haze = Math.exp(-way.y * 5);
    return sky * (0.8 + 0.55 * haze + glow * Math.exp((way.dot(sun) - 1) * 6));
  };
}

/** Takes the place of LAMPS outside. Directions are those in the car. */
export const OUTDOORS = /* glsl */ `
${SPOT}
#define LIGHT vec3
uniform mat4 skies[3]; // of red, green and blue
uniform mat3 toWorld;
uniform highp sampler3D surroundings;
uniform vec3 sunWay, sunLight;
uniform highp sampler2D ownShade;
uniform highp sampler2DShadow treeShade;
uniform mat4 toOwnShade, toTreeShade;
uniform bool hasTrees;
uniform int mirrorPiece;
uniform sampler2D mirrorPicture;
uniform mat4 toMirrored;
/** The light of the sky on something matt that faces this way. */
vec3 lightFrom(vec3 towards) {
  vec4 at = vec4(towards, 1.0);
  return max(vec3(dot(at, skies[0] * at), dot(at, skies[1] * at), dot(at, skies[2] * at)), 0.0);
}
/** What something mirrors that looks this way. It is 0 for a mirror and 1 for something matt. */
vec3 mirroredFrom(vec3 towards, float roughness) {
  return texture(surroundings, spotIn(float(textureSize(surroundings, 0).x), toWorld * towards, roughness)).rgb;
}
/** Which share of the sun reaches a place on the car, past the car itself and past the trees. */
float sunAt(vec3 place, vec3 facing) {
  vec3 from = (toOwnShade * vec4(place + facing * 0.012, 1.0)).xyz;
  vec2 texel = from.xy * vec2(textureSize(ownShade, 0)) - 0.5;
  ivec2 at = ivec2(floor(texel));
  vec2 share = fract(texel);
  vec4 open = step(from.z - 0.0012, vec4(texelFetch(ownShade, at, 0).r, texelFetch(ownShade, at + ivec2(1, 0), 0).r, texelFetch(ownShade, at + ivec2(0, 1), 0).r, texelFetch(ownShade, at + ivec2(1, 1), 0).r));
  float sun = mix(mix(open.x, open.y, share.x), mix(open.z, open.w, share.x), share.y);
  if (sun > 0.0 && hasTrees) {
    vec3 past = (toTreeShade * vec4(place, 1.0)).xyz - vec3(0.0, 0.0, 0.0008);
    // The sun is no point: behind leaves ten metres away an edge is as wide as a hand.
    vec2 step_ = 1.1 / vec2(textureSize(treeShade, 0));
    float through = 0.0;
    for (int i = 0; i < 8; i++) {
      float turn = float(i) * 2.39996, far = sqrt((float(i) + 0.5) / 8.0) * 1.7;
      through += texture(treeShade, past + vec3(vec2(cos(turn), sin(turn)) * far * step_, 0.0));
    }
    sun *= through / 8.0;
  }
  return sun;
}
/** How bright the sun is in something of some roughness (GGX). It is no point, so nothing mirrors it sharper than it is. */
float glint(vec3 facing, vec3 toEye, float roughness) {
  float towards = dot(facing, sunWay);
  if (towards <= 0.0) return 0.0;
  vec3 half_ = normalize(toEye + sunWay);
  float alpha = max(roughness * roughness, 0.004), alpha2 = alpha * alpha;
  float sharp = dot(facing, half_), straight = max(dot(facing, toEye), 0.02);
  float spread = sharp * sharp * (alpha2 - 1.0) + 1.0;
  float hidden = 0.5 / mix(2.0 * towards * straight, towards + straight, alpha);
  float fresnel = 0.04 + 0.96 * pow(1.0 - max(dot(half_, toEye), 0.0), 5.0);
  return min(alpha2 / (spread * spread) * hidden * towards, 60.0) * fresnel / 0.04;
}`;

/** The place that the car is at, for what is drawn around it. */
export interface Place {
  /** From the car to the world, with how the body leans. */
  body: Matrix4;
  /** Everything around the car, where the car sees it. */
  world: Object3D;
  /** The way to the sun in the world. */
  sun: Vector3;
  /** Where the trees let the sun through: a map of depths, and the way to it from the world. */
  trees: { map: Texture; matrix: Matrix4 } | null;
}

/** What the shaders read of it. They are there from the beginning, long before anybody goes out. */
export const outdoorUniforms = () => ({
  skies: { value: [new Matrix4(), new Matrix4(), new Matrix4()] },
  toWorld: { value: new Matrix3() },
  surroundings: { value: null as Texture | null },
  sunWay: { value: new Vector3(0, 1, 0) },
  sunLight: { value: SUN.clone() },
  ownShade: { value: null as Texture | null },
  toOwnShade: { value: new Matrix4() },
  treeShade: { value: null as Texture | null },
  toTreeShade: { value: new Matrix4() },
  hasTrees: { value: false },
  /** The number of the piece that is a mirror, the picture in it (mirror.ts), and the way there from the car. */
  mirrorPiece: { value: -1 },
  mirrorPicture: { value: null as Texture | null },
  toMirrored: { value: new Matrix4() },
});

export class Outdoors {
  /** The skies for red, green and blue, in the world. */
  private skies: [Matrix4, Matrix4, Matrix4] | null = null;

  // Pictures around the car, a side or two at a time, and what things of each roughness mirror of them
  private readonly sides: WebGLCubeRenderTarget;
  private readonly eyes: CubeCamera;
  private readonly picture: WebGL3DRenderTarget;
  private readonly blur: ShaderMaterial;
  private readonly sheet: Sheet;
  private readonly stage = new Scene();
  private side = 0;
  private layer = 0;
  private isFirst = true;

  // The car as the sun sees it
  private readonly shade: WebGLRenderTarget;
  private readonly sun = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly depth: ShaderMaterial;
  private readonly set = new Scene();

  /** `homes` tells where each piece of the car is. */
  constructor(private readonly renderer: WebGLRenderer, private readonly uniforms: ReturnType<typeof outdoorUniforms>, homes: { value: Texture }, private readonly phone: boolean) {
    this.sheet = new Sheet(renderer);
    this.stage.matrixWorldAutoUpdate = false;
    this.sides = new WebGLCubeRenderTarget(phone ? 64 : 160, { generateMipmaps: true, minFilter: LinearMipmapLinearFilter });
    this.eyes = new CubeCamera(NEAREST, 3000, this.sides);
    this.eyes.coordinateSystem = renderer.coordinateSystem;
    this.eyes.updateCoordinateSystem();
    this.eyes.updateMatrixWorld(true);
    const size = phone ? 128 : 256;
    this.picture = new WebGL3DRenderTarget(size, size, DULL, { format: RGBAFormat, type: HalfFloatType, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false });
    this.uniforms.surroundings.value = this.picture.texture;
    // The world is painted in the colours of the screen, whose brightest white the sun and its clouds go beyond.
    this.blur = makePicture(size, phone ? 12 : 24, /* glsl */ `
      uniform samplerCube seen;
      vec3 shown(vec3 way) {
        vec3 color = pow(textureLod(seen, way, 4.5 * roughness).rgb, vec3(2.2));
        return color * (1.0 + 2.2 * smoothstep(0.62, 1.0, max(color.r, max(color.g, color.b))));
      }`, { seen: { value: this.sides.texture } });
    const pixels = phone ? 1024 : 2048;
    const depthTexture = new DepthTexture(pixels, pixels, UnsignedIntType);
    depthTexture.minFilter = depthTexture.magFilter = NearestFilter;
    this.shade = new WebGLRenderTarget(pixels, pixels, { format: RedFormat, depthTexture });
    this.uniforms.ownShade.value = depthTexture;
    this.depth = new ShaderMaterial({
      uniforms: { homes },
      side: DoubleSide,
      colorWrite: false,
      vertexShader: `${CORNERS}\nvoid main() { gl_Position = projectionMatrix * viewMatrix * vec4(placeIn(homeOf(int(piece)), position), 1.0); }`,
      fragmentShader: 'void main() { gl_FragColor = vec4(1.0); }',
    });
  }

  /** The map of the car's own shadow, and the way to it from the car. */
  get ownShadow(): { map: Texture; matrix: Matrix4 } {
    return { map: this.uniforms.ownShade.value!, matrix: this.uniforms.toOwnShade.value };
  }

  private readonly back = new Matrix4();
  private readonly turn = new Matrix4();

  /** Before each picture: `ball` is around everything of the car, `casters` what of it throws shadows. Whoever sits inside sees little of what the paint mirrors. */
  prepare({ body, world, sun, trees }: Place, ball: Sphere, casters: Casters, isInside: boolean) {
    const { uniforms } = this;
    this.skies ??= [0, 1, 2].map((i) => skyMatrix(brightness(SKY.toArray()[i], GROUND.toArray()[i], sun, [1.6, 1.3, 0.9][i]))) as [Matrix4, Matrix4, Matrix4];
    this.turn.extractRotation(body);
    this.back.copy(this.turn).transpose();
    uniforms.toWorld.value.setFromMatrix4(this.turn);
    this.skies.forEach((sky, i) => uniforms.skies.value[i].copy(this.back).multiply(sky).multiply(this.turn));
    uniforms.sunWay.value.copy(sun).transformDirection(this.back);
    uniforms.hasTrees.value = trees !== null;
    if (trees) {
      uniforms.treeShade.value = trees.map;
      uniforms.toTreeShade.value.multiplyMatrices(trees.matrix, body);
    }
    this.throwShadow(ball, casters);
    this.lookAround(world, ball.center, isInside || this.phone ? 1 : 2);
  }

  private throwShadow({ center, radius }: Sphere, { mesh }: Casters) {
    const { renderer, sun, uniforms, set } = this;
    sun.left = sun.bottom = -radius;
    sun.right = sun.top = radius;
    sun.near = 0;
    sun.far = radius * (1 + BEHIND);
    sun.position.copy(center).addScaledVector(uniforms.sunWay.value, radius);
    sun.up.set(0, 0, 1);
    sun.lookAt(center);
    sun.updateProjectionMatrix();
    sun.updateMatrixWorld(true);
    uniforms.toOwnShade.value.makeScale(0.5, 0.5, 0.5).setPosition(0.5, 0.5, 0.5).multiply(sun.projectionMatrix).multiply(sun.matrixWorldInverse);
    mesh.material = this.depth;
    set.add(mesh);
    const before = renderer.getRenderTarget();
    renderer.setRenderTarget(this.shade);
    renderer.clear(false, true, false);
    renderer.render(set, sun);
    renderer.setRenderTarget(before);
    set.clear();
  }

  /** Takes the next pictures around the car, and works out anew what some of its surfaces mirror. */
  private lookAround(world: Object3D, center: Vector3, many: number) {
    const { renderer, stage, sides, eyes, picture, blur } = this;
    stage.children = [world]; // which stays where it is
    const before = renderer.getRenderTarget();
    const cameras = eyes.children as PerspectiveCamera[];
    // The cameras face along the axes of the world, wherever the car points to.
    const at = new Matrix4().copy(this.back).setPosition(center);
    for (let i = 0; i < (this.isFirst ? 6 : many); i++) {
      const eye = cameras[this.side];
      eye.matrixAutoUpdate = eye.matrixWorldAutoUpdate = false;
      eye.matrixWorld.multiplyMatrices(at, eye.matrix);
      eye.matrixWorldInverse.copy(eye.matrixWorld).invert();
      renderer.setRenderTarget(sides, this.side);
      renderer.render(stage, eye);
      this.side = (this.side + 1) % 6;
    }
    renderer.setRenderTarget(before);
    stage.children = [];
    for (const layer of this.layersDue(many)) {
      blur.uniforms.roughness.value = (layer / (DULL - 1)) ** 2;
      this.sheet.paint(blur, picture as unknown as WebGLRenderTarget, layer);
    }
    this.isFirst = false;
  }

  /** The sharpest layer changes the most: where there is time for two, it is always one of them. The others take turns. */
  private layersDue(many: number): number[] {
    if (this.isFirst) return Array.from({ length: DULL }, (_, layer) => layer);
    this.layer = (this.layer + 1) % (many > 1 ? DULL - 1 : DULL);
    return many > 1 ? [0, this.layer + 1] : [this.layer];
  }

  dispose() {
    this.sides.dispose();
    this.picture.dispose();
    this.shade.depthTexture?.dispose();
    this.shade.dispose();
    this.blur.dispose();
    this.depth.dispose();
  }
}
