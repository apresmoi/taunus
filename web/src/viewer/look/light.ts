// How much of the light reaches each corner of the car's triangles, and from which side it comes. So corners are dark,
// and the car stands in its own shadow.
//
// For many directions, spread evenly, a picture is taken from there of how far light gets before it meets a part. Every
// corner that faces that way and is not behind something in the picture gets a vote for it. This happens once whenever
// something has moved, a few directions for each picture of the car, and the graphics card does it alone. Drawing the
// car then costs nothing more than reading the result.

import {
  AddEquation,
  type BufferGeometry,
  CustomBlending,
  type Data3DTexture,
  type DataTexture,
  DepthTexture,
  DoubleSide,
  GLSL3,
  HalfFloatType,
  LessEqualCompare,
  LinearFilter,
  type Mesh,
  NearestFilter,
  NoBlending,
  OneFactor,
  OrthographicCamera,
  Points,
  RedFormat,
  RGBAFormat,
  RGBAIntegerFormat,
  Scene,
  ShaderMaterial,
  type Sphere,
  type Texture,
  UnsignedByteType,
  UnsignedIntType,
  UnsignedShortType,
  Vector3,
  Vector4,
  type WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import { ACROSS, CORNERS, FOLDING } from './corners';
import { evenly } from './lamps';
import { beyond } from './sections';
import { Sheet, WHOLE } from './sheet';

const WAYS = 128; // directions, half of them above the horizon
const AT_ONCE = 4; // of them are in one picture, two by two
const FLOOR = { size: 14, pixels: 384 }; // metres and pixels of the floor under the car
const BLEND = 0.22; // seconds from the light before to the new one

const SMOOTH = { minFilter: LinearFilter, magFilter: LinearFilter, generateMipmaps: false, depthBuffer: false } as const;
const LATER = { minFilter: NearestFilter, magFilter: NearestFilter, generateMipmaps: false, depthBuffer: false } as const;

/** What is known about the corners of some pieces at one level. */
class Corners {
  private readonly size: [width: number, height: number];
  /** Where they are and which way they face. */
  readonly spots: WebGLRenderTarget;
  /** The sum of the directions that light comes from, and of how much. */
  readonly votes: WebGLRenderTarget;
  /** The results, for the shaders that draw the car: the one from before, and the new one. */
  private readonly results: [WebGLRenderTarget, WebGLRenderTarget];
  readonly uniforms: { before: { value: unknown }; after: { value: unknown } };
  readonly points: Points<BufferGeometry, ShaderMaterial>;
  /** Whether there is any light on them yet. */
  lit = false;

  /** `places` has all of them, without the triangles that they are corners of. */
  constructor(places: BufferGeometry, count: number) {
    this.size = [ACROSS, Math.ceil(count / ACROSS)];
    this.spots = new WebGLRenderTarget(...this.size, { ...LATER, format: RGBAIntegerFormat, type: UnsignedShortType, internalFormat: 'RGBA16UI' });
    this.votes = new WebGLRenderTarget(...this.size, { ...LATER, type: HalfFloatType });
    this.results = [0, 1].map(() => new WebGLRenderTarget(...this.size, { ...LATER, format: RGBAFormat, type: UnsignedByteType })) as [WebGLRenderTarget, WebGLRenderTarget];
    this.uniforms = { before: { value: this.results[0].texture }, after: { value: this.results[1].texture } };
    this.points = new Points(places);
    this.points.frustumCulled = false;
  }

  get rows(): number {
    return this.size[1];
  }

  get both(): WebGLRenderTarget[] {
    return this.results;
  }

  /** What was new is now what was there before. */
  turnOver() {
    this.results.reverse();
    [this.uniforms.before.value, this.uniforms.after.value] = this.results.map(({ texture }) => texture);
  }

  dispose() {
    for (const target of [this.spots, this.votes, ...this.results]) target.dispose();
  }
}

export interface Casters {
  /** Everything that throws shadows, where `homes` has it now. */
  meshes: Mesh<BufferGeometry, ShaderMaterial>[];
  /** How far it may be from the real shapes, in metres. */
  error: number;
}

export class Light {
  /** Which share of the light reaches each spot of the floor: before, and now. */
  readonly floor = { before: { value: null as Texture | null }, after: { value: null as Texture | null } };
  readonly floorSize = FLOOR.size;
  private readonly floors = [0, 1].map(() => new WebGLRenderTarget(FLOOR.pixels, FLOOR.pixels, { ...SMOOTH, format: RedFormat, type: UnsignedByteType }));
  private readonly floorVotes = new WebGLRenderTarget(FLOOR.pixels, FLOOR.pixels, { ...SMOOTH, type: HalfFloatType });
  /** For the shaders of the car: from 0, the light before, to 1, the new one. */
  readonly blend = { value: 1 };

  private readonly corners: Corners[] = [];
  /** Those that were there when it began. What arrives later has to wait for the next beginning. */
  private voters: Corners[] = [];
  private readonly ways = shuffled();
  private taken = WAYS;
  /** Around everything, for the pictures. */
  private readonly ball = { value: new Vector4(0, 0, 0, 1) };
  private readonly pixels: number;
  private readonly picture: WebGLRenderTarget;
  private readonly eye = new OrthographicCamera(-1, 1, 1, -1, -1, 1);
  private readonly sheet: Sheet;
  private readonly stage = new Scene();
  private readonly depth: ShaderMaterial;
  private readonly find: ShaderMaterial;
  private readonly tell: ShaderMaterial;
  private readonly vote: ShaderMaterial;
  private readonly voteFloor: ShaderMaterial;
  private readonly tellFloor: ShaderMaterial;
  private readonly clear: ShaderMaterial;
  private casters: Casters | null = null;

  /**
   * `homes` tells where each piece is, `looks` how it looks. What lies beyond the plane of `cut` is not there, for pieces
   * that it cuts. `atOnce` is how many pictures are taken for one of the car.
   */
  constructor(
    private readonly renderer: WebGLRenderer,
    { homes, looks, bend }: { homes: { value: DataTexture }; looks: { value: DataTexture }; bend: { value: Data3DTexture } },
    cut: { value: Vector4 },
    private readonly atOnce: number,
  ) {
    this.pixels = atOnce > 1 ? 1024 : 768;
    this.sheet = new Sheet(renderer);
    const depthTexture = new DepthTexture(this.pixels * 2, this.pixels * 2, UnsignedIntType);
    depthTexture.compareFunction = LessEqualCompare;
    depthTexture.minFilter = depthTexture.magFilter = LinearFilter;
    this.picture = new WebGLRenderTarget(this.pixels * 2, this.pixels * 2, { ...LATER, format: RedFormat, depthBuffer: true, depthTexture });

    const plain = { depthTest: false, depthWrite: false, blending: NoBlending } as const;
    this.depth = new ShaderMaterial({
      uniforms: { homes, looks, bend, cut, ball: this.ball, across: { value: new Vector3() }, up: { value: new Vector3() }, towards: { value: new Vector3() } },
      side: DoubleSide,
      colorWrite: false,
      vertexShader: /* glsl */ `
        ${CORNERS}
        uniform highp sampler2D looks;
        uniform vec4 ball, cut;
        uniform vec3 across, up, towards;
        varying float vBeyond;
        void main() {
          vec3 place = placeIn(homeOf(NUMBER), position);
          vBeyond = ${beyond('NUMBER')};
          vec3 at = (place - ball.xyz) / ball.w;
          // Whatever stands in front of the ball throws its shadow into it all the same.
          gl_Position = vec4(dot(at, across), dot(at, up), max(-dot(at, towards), -1.0), 1.0);
        }`,
      fragmentShader: `
        varying float vBeyond;
        void main() {
          if (vBeyond > 0.0) discard;
          gl_FragColor = vec4(1.0);
        }`,
    });
    const pointed = /* glsl */ `
      void put(ivec2 texel) {
        gl_Position = vec4((vec2(texel) + 0.5) / vec2(${ACROSS}.0, rows) * 2.0 - 1.0, 0.0, 1.0);
        gl_PointSize = 1.0;
      }`;
    this.find = new ShaderMaterial({
      ...plain,
      glslVersion: GLSL3,
      uniforms: { homes, looks, bend, ball: this.ball, rows: { value: 1 } },
      vertexShader: /* glsl */ `
        uniform highp sampler2D looks;
        uniform vec4 ball;
        uniform float rows;
        flat out uvec4 vSpot;
        ${CORNERS}
        ${pointed}
        void main() {
          int number = NUMBER;
          mat3x4 home = homeOf(number);
          vec3 at = (placeIn(home, position) - ball.xyz) / ball.w * 0.5 + 0.5;
          vec2 facing = fold(turnIn(home, unfold(way))) * 127.0 + 128.0;
          bool shown = texelFetch(looks, ivec2(4, number), 0).z > 0.5;
          vSpot = uvec4(uvec3(clamp(at, 0.0, 1.0) * 65535.0 + 0.5), shown ? uint(facing.x + 0.5) * 256u + uint(facing.y + 0.5) : 0u);
          put(texelOf(gl_VertexID));
        }`,
      fragmentShader: /* glsl */ `
        flat in uvec4 vSpot;
        layout(location = 0) out uvec4 spot;
        void main() { spot = vSpot; }`,
    });
    const voting = { ...plain, blending: CustomBlending, blendEquation: AddEquation, blendSrc: OneFactor, blendDst: OneFactor, blendSrcAlpha: OneFactor, blendDstAlpha: OneFactor } as const;
    const shared = {
      ball: this.ball,
      heights: { value: this.picture.depthTexture },
      across: { value: vectors() },
      up: { value: vectors() },
      towards: { value: vectors() },
      lift: { value: 0 },
    };
    const voteShader = (onFloor: boolean) => /* glsl */ `
      precision highp usampler2D;
      precision highp sampler2DShadow;
      uniform usampler2D spots;
      uniform sampler2DShadow heights;
      uniform vec4 ball;
      uniform vec3 across[${AT_ONCE}], up[${AT_ONCE}], towards[${AT_ONCE}];
      uniform float lift; // how far from its surface a corner looks out, so that this does not shade itself
      varying vec2 vAt;
      ${FOLDING}
      void main() {
        ${
          onFloor
            ? `vec3 facing = vec3(0.0, 1.0, 0.0);
               vec3 at = (vec3((vAt.x - 0.5) * ${FLOOR.size}.0, 0.0, (0.5 - vAt.y) * ${FLOOR.size}.0) - ball.xyz) / ball.w;`
            : `uvec4 spot = texelFetch(spots, ivec2(gl_FragCoord.xy), 0);
               if (spot.w == 0u) discard;
               vec3 at = vec3(spot.xyz) / 65535.0 * 2.0 - 1.0;
               vec3 facing = unfold((vec2(float(spot.w >> 8), float(spot.w & 255u)) - 128.0) / 127.0);`
        }
        vec3 from = at + facing * lift;
        vec4 sum = vec4(0.0);
        for (int i = 0; i < ${AT_ONCE}; i++) {
          float share = dot(facing, towards[i]);
          if (share <= 0.0) continue;
          vec3 seen = vec3(dot(from, across[i]), dot(from, up[i]), -dot(from, towards[i])) * 0.5 + 0.5;
          float open = 1.0;
          if (all(greaterThan(seen.xy, vec2(0.002))) && all(lessThan(seen.xy, vec2(0.998)))) {
            // What is seen from the side covers more heights in one pixel of the picture.
            float slope = lift * 0.35 * min(sqrt(1.0 - share * share) / max(share, 0.05), 4.0);
            open = textureLod(heights, vec3((seen.xy + vec2(i & 1, i >> 1)) * 0.5, seen.z - slope), 0.0);
          }
          sum += vec4(towards[i], 1.0) * share * open${onFloor ? ' * share' : ''}; // on the floor what comes from above counts for more
        }
        gl_FragColor = sum;
      }`;
    this.vote = new ShaderMaterial({ ...voting, uniforms: { ...shared, spots: { value: null } }, vertexShader: WHOLE, fragmentShader: voteShader(false) });
    this.voteFloor = new ShaderMaterial({ ...voting, uniforms: { ...shared, spots: { value: null } }, vertexShader: WHOLE, fragmentShader: voteShader(true) });
    this.tell = new ShaderMaterial({
      ...plain,
      uniforms: { homes, bend, votes: { value: null }, rows: { value: 1 }, many: { value: WAYS } },
      vertexShader: /* glsl */ `
        uniform highp sampler2D votes;
        uniform float rows, many;
        varying vec4 vLight;
        ${CORNERS}
        ${pointed}
        void main() {
          ivec2 texel = texelOf(gl_VertexID);
          vec4 sum = texelFetch(votes, texel, 0);
          mat3x4 home = homeOf(NUMBER);
          // In the part itself, so that it goes along when that moves
          vec3 from = sum.w > 0.0 ? turnBack(home, sum.xyz) : unfold(way);
          vLight = vec4(from * 0.498 + 0.5, sqrt(min(sum.w * 4.0 / many, 1.0)));
          put(texel);
        }`,
      fragmentShader: 'varying vec4 vLight; void main() { gl_FragColor = vLight; }',
    });
    this.tellFloor = new ShaderMaterial({
      ...plain,
      uniforms: { votes: { value: this.floorVotes.texture }, many: { value: WAYS } },
      vertexShader: WHOLE,
      fragmentShader: /* glsl */ `
        uniform sampler2D votes;
        uniform float many;
        varying vec2 vAt;
        void main() {
          // Smoothed, or one could see where the shadows of single directions end.
          float sum = 0.0, all = 0.0;
          for (int y = -4; y <= 4; y++) {
            for (int x = -4; x <= 4; x++) {
              float share = exp(-float(x * x + y * y) / 9.0);
              sum += share * texture2D(votes, vAt + vec2(x, y) / ${FLOOR.pixels}.0).a;
              all += share;
            }
          }
          gl_FragColor = vec4(sum / all * 6.0 / many);
        }`,
    });
    this.clear = new ShaderMaterial({ ...plain, uniforms: { shade: { value: 0 } }, vertexShader: WHOLE, fragmentShader: 'uniform float shade; void main() { gl_FragColor = vec4(shade); }' });
    this.fill(this.floors, 1);
    this.turnFloorOver();
  }

  private fill(targets: WebGLRenderTarget[], shade: number) {
    this.clear.uniforms.shade.value = shade;
    for (const target of targets) this.sheet.paint(this.clear, target);
  }

  private turnFloorOver() {
    this.floors.reverse();
    [this.floor.before.value, this.floor.after.value] = this.floors.map(({ texture }) => texture);
  }

  /** Takes in some more corners. They stay in a plain light until the next beginning. */
  add(places: BufferGeometry, count: number): Corners['uniforms'] {
    const corners = new Corners(places, count);
    this.corners.push(corners);
    this.fill(corners.both, 0);
    return corners.uniforms;
  }

  /** Whether it is done with what it was given last. */
  get isDone(): boolean {
    return this.taken >= WAYS && this.blend.value >= 1;
  }

  /** Whether there is light on the corners that it was given as this number, from 0. */
  isLit(number: number): boolean {
    return this.corners[number]?.lit ?? false;
  }

  /** Something has moved: begins anew. The ball is around everything that is shown. */
  begin({ center, radius }: Sphere, casters: Casters) {
    this.ball.value.set(center.x, center.y, center.z, radius * 1.01);
    this.casters = casters;
    this.taken = 0;
    const pixel = 2 / this.pixels;
    this.vote.uniforms.lift.value = 1.3 * pixel + casters.error / radius;
    this.voters = [...this.corners];
    this.fill([this.floorVotes, ...this.voters.map(({ votes }) => votes)], 0);
    for (const corners of this.voters) {
      this.find.uniforms.rows.value = corners.rows;
      this.point(corners, this.find, corners.spots);
    }
  }

  /** Goes on for one picture of the car. Returns whether that will look different now. */
  work(seconds: number): boolean {
    let changed = false;
    if (this.blend.value < 1) {
      this.blend.value = Math.min(1, this.blend.value + seconds / BLEND);
      changed = true;
    }
    for (let i = 0; i < this.atOnce && this.taken < WAYS; i++) {
      this.take();
      if (this.taken < WAYS) continue;
      this.show();
      changed = true;
    }
    return changed;
  }

  /** The same so many times as quickly while nobody sees it, and without fading from one light to the next. */
  workBehind(haste: number) {
    for (let i = 0; i < this.atOnce * haste && this.taken < WAYS; i++) this.take();
    if (this.taken < WAYS) return;
    this.show();
    this.blend.value = 1;
  }

  /** Takes the pictures from the next directions, and lets all corners vote. */
  private take() {
    const { renderer, picture, depth, casters, taken, pixels } = this;
    const { meshes } = casters!;
    const [before, autoClear] = [renderer.getRenderTarget(), renderer.autoClear];
    renderer.autoClear = false;
    renderer.setRenderTarget(picture);
    renderer.clear(false, true, false);
    for (const mesh of meshes) {
      mesh.material = depth;
      this.stage.add(mesh);
    }
    for (let i = 0; i < AT_ONCE; i++) {
      const way = this.ways[taken + i];
      const across = new Vector3().crossVectors(Math.abs(way.y) < 0.9 ? UP : AHEAD, way).normalize();
      const up = new Vector3().crossVectors(way, across);
      for (const [name, value] of [['across', across], ['up', up], ['towards', way]] as const) {
        depth.uniforms[name].value.copy(value);
        this.vote.uniforms[name].value[i].copy(value);
      }
      depth.uniformsNeedUpdate = true;
      picture.viewport.set((i & 1) * pixels, (i >> 1) * pixels, pixels, pixels);
      picture.scissor.copy(picture.viewport);
      renderer.setRenderTarget(picture);
      renderer.render(this.stage, this.eye);
    }
    picture.viewport.set(0, 0, pixels * 2, pixels * 2);
    picture.scissor.copy(picture.viewport);
    renderer.setRenderTarget(before);
    renderer.autoClear = autoClear;
    for (const { spots, votes } of this.voters) {
      this.vote.uniforms.spots.value = spots.texture;
      this.sheet.paint(this.vote, votes);
    }
    this.sheet.paint(this.voteFloor, this.floorVotes);
    this.taken += AT_ONCE;
  }

  /** Hands the result to the shaders that draw the car. */
  private show() {
    for (const corners of this.voters) {
      corners.turnOver();
      this.tell.uniforms.votes.value = corners.votes.texture;
      this.tell.uniforms.rows.value = corners.rows;
      this.tell.uniforms.many.value = this.taken;
      this.point(corners, this.tell, corners.both[1]);
      corners.lit = true;
    }
    this.turnFloorOver();
    this.tellFloor.uniforms.many.value = this.taken;
    this.sheet.paint(this.tellFloor, this.floors[1]);
    this.blend.value = 0;
  }

  /** Writes something about each corner to its own pixel. */
  private point({ points }: Corners, material: ShaderMaterial, target: WebGLRenderTarget) {
    const { renderer } = this;
    const [before, autoClear] = [renderer.getRenderTarget(), renderer.autoClear];
    renderer.autoClear = false;
    points.material = material;
    this.stage.clear();
    this.stage.add(points);
    renderer.setRenderTarget(target);
    renderer.render(this.stage, this.eye);
    renderer.setRenderTarget(before);
    renderer.autoClear = autoClear;
    this.stage.clear();
  }

  dispose() {
    for (const corners of this.corners) corners.dispose();
    for (const target of [...this.floors, this.floorVotes, this.picture]) target.dispose();
    this.picture.depthTexture?.dispose();
  }
}

const UP = new Vector3(0, 1, 0);
const AHEAD = new Vector3(0, 0, 1);

function vectors(): Vector3[] {
  return Array.from({ length: AT_ONCE }, () => new Vector3());
}

/** All directions in an order in which any few of them come from all around. */
function shuffled(): Vector3[] {
  const step = 47; // has no factor in common with their number
  return Array.from({ length: WAYS }, (_, i) => evenly((i * step) % WAYS, WAYS));
}
