// Soft light from all around, and the shadows that the parts cast in it.
//
// The sky and the floor around the car are cut into directions. For each of them there is a small
// picture, taken from there, of how far the light gets before it meets a part. A surface looks into
// all these pictures to see how much light reaches it. So corners are dark and the car stands in its
// own shadow. While the view stands still the directions wander, which makes the light quite soft.
// What shines shows large lamps with soft edges, as in a photographer's studio, and
// nothing else: there are no surroundings to mirror.

import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DataTexture,
  EquirectangularReflectionMapping,
  FloatType,
  HalfFloatType,
  LinearFilter,
  MathUtils,
  Matrix4,
  Mesh,
  NearestFilter,
  NoBlending,
  OrthographicCamera,
  PMREMGenerator,
  RedFormat,
  RGBAFormat,
  Scene,
  ShaderMaterial,
  DoubleSide,
  Sphere,
  type Texture,
  Vector2,
  Vector3,
  Vector4,
  type WebGLRenderer,
  WebGLRenderTarget,
} from 'three';

const { clamp, lerp, smoothstep } = MathUtils;

const SKY_WAYS = 44; // directions above the horizon
const FLOOR_WAYS = 20; // and below it
const WAYS = SKY_WAYS + FLOOR_WAYS;
const ROW = 8; // pictures side by side
const SIZE = 512; // pixels of each
const AT_ONCE = 16; // pictures taken per frame, after something has moved
const WHEN_STILL = 8; // and while nothing does
const WANDER = 0.24; // how far a direction strays: about half the way to the next one
const STRAY = [0.7548776662466927, 0.5698402909980532]; // steps that spread evenly between 0 and 1
const NOTHING = new Color().setRGB(-100, 0, 0); // what the pictures show where nothing is in the way: something very low
const PICTURE = { format: RedFormat, type: HalfFloatType, minFilter: NearestFilter, magFilter: NearestFilter, generateMipmaps: false } as const;

const KEY = new Vector3(-0.55, 0.75, 0.5).normalize(); // over the viewer's shoulder

/** How much light falls from a direction, when the viewer stands at +Z. */
function brightness(way: Vector3): number {
  const sky = lerp(0.75, 1.2, smoothstep(way.y, 0, 1));
  const floor = lerp(0.4, 0.22, smoothstep(-way.y, 0, 1));
  const key = 1.6 * Math.exp((way.dot(KEY) - 1) * 5);
  return lerp(floor, sky + key, smoothstep(way.y, -0.16, 0.16));
}

/** What shining things mirror in a direction: soft lamps in a dark studio. */
function lamps(way: Vector3): number {
  const height = Math.asin(way.y);
  const strip = (low: number, high: number, edge: number) => smoothstep(height, low - edge, low + edge) * smoothstep(-height, -high - edge, -high + edge);
  const around = Math.atan2(way.x, way.z); // 0 towards the viewer
  const far = 0.5 - 0.5 * Math.cos(around);
  const ceiling = 1.1 * smoothstep(way.y, 0.62, 0.95);
  const cove = strip(0.2, 0.42, 0.07) * (1.3 + 0.7 * far); // a strip of light along the walls, brightest behind the car
  const key = 7 * Math.exp((way.dot(KEY) - 1) * 22);
  const floor = 0.1 * smoothstep(-way.y, 0, 0.5);
  return 0.05 + ceiling + cove + key + floor;
}

/** Directions spread evenly, those of the sky first. The fourth number is their share of all directions. */
function spread(): Vector4[] {
  return Array.from({ length: WAYS }, (_, i) => {
    const isSky = i < SKY_WAYS;
    const [count, k] = isSky ? [SKY_WAYS, i] : [FLOOR_WAYS, i - SKY_WAYS];
    const y = ((k + 0.5) / count) * (isSky ? 1 : -1);
    const across = Math.sqrt(1 - y * y);
    const turn = i * Math.PI * (3 - Math.sqrt(5));
    return new Vector4(Math.cos(turn) * across, y, Math.sin(turn) * across, 0.5 / count);
  });
}

/** Two directions square to this one. The same as in the shader below. */
function across({ x, y, z }: Vector4): [Vector3, Vector3] {
  const sign = z >= 0 ? 1 : -1;
  const a = -1 / (sign + z);
  const b = x * y * a;
  return [new Vector3(1 + sign * x * x * a, sign * b, -sign * x), new Vector3(b, sign + y * y * a, -y)];
}

/** For the shaders of everything that this light falls on. */
export const DOME_SHADER = /* glsl */ `
// The pictures of everything, with the middle and the radius of what they show, and the same for what
// is looked at closely.
uniform sampler2D domeDepths;
uniform vec4 domeBall;
uniform sampler2D domeCloseDepths;
uniform vec4 domeCloseBall;
// For each picture the direction towards the light and how much comes from there, in a row for each of the two
uniform highp sampler2D domeWays;
uniform float domeBlur; // pixels of the pictures
uniform float domeTurn; // different each time that the same view is drawn

/**
 * The light that reaches a spot from all around, and which part of what it mirrors is not hidden.
 * \`dullness\` is 1 for a rough surface.
 */
vec2 domeLight(vec3 place, vec3 facet, vec3 normal, vec3 mirrored, float dullness) {
  const float size = ${SIZE}.0;
  float noise = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))) + domeTurn * 0.6180340);
  bool isClose = distance(place, domeCloseBall.xyz) < domeCloseBall.w * mix(0.85, 0.97, noise);
  vec4 ball = isClose ? domeCloseBall : domeBall;
  vec3 from = (place - ball.xyz) / ball.w + facet / size;
  float sharpness = mix(5.0, 1.5, dullness);
  float light = 0.0, open = 0.0, all = 1e-5;
  for (int i = 0; i < ${WAYS}; i++) {
    vec4 lit = texelFetch(domeWays, ivec2(i, isClose ? 1 : 0), 0);
    vec3 way = lit.xyz;
    float lobe = pow(max(dot(mirrored, way), 0.0), sharpness);
    float facing = dot(normal, way);
    all += lobe;
    if (facing <= 0.0) continue;
    float side = way.z >= 0.0 ? 1.0 : -1.0;
    float a = -1.0 / (side + way.z), b = way.x * way.y * a;
    vec3 right = vec3(1.0 + side * way.x * way.x * a, side * b, -side * way.x);
    vec3 up = vec3(b, side + way.y * way.y * a, -way.y);
    vec2 at = vec2(dot(from, right), dot(from, up));
    // Each spot looks a little beside, which turns the steps of the pictures into fine grain.
    float turn = noise * 6.2831853 + float(i) * 2.4;
    vec2 pixel = floor((at * 0.5 + 0.5) * size + vec2(cos(turn), sin(turn)) * domeBlur) + 0.5;
    if (min(pixel.x, pixel.y) > 0.0 && max(pixel.x, pixel.y) < size) {
      // How high the surface itself is there, so that it does not shade itself
      vec2 beside = pixel / size * 2.0 - 1.0 - at;
      float steep = max(dot(facet, way), 0.08);
      float height = dot(from, way) - dot(vec2(dot(facet, right), dot(facet, up)), beside) / steep;
      ivec2 spot = ivec2(vec2(i % ${ROW}, i / ${ROW}) * size + pixel);
      float top = isClose ? texelFetch(domeCloseDepths, spot, 0).r : texelFetch(domeDepths, spot, 0).r;
      if (top > height + (0.6 + 0.25 / steep) / size) continue;
    }
    light += lit.w * facing;
    open += lobe;
  }
  return vec2(light * 4.0, open / all);
}
`;

/** The pictures from all directions of what lies in a ball. */
class Pictures {
  readonly ball = { value: new Vector4(0, 0, 0, 0) };
  readonly sheet = new WebGLRenderTarget(ROW * SIZE, Math.ceil(WAYS / ROW) * SIZE, { ...PICTURE, depthBuffer: false });
  readonly depths = { value: this.sheet.texture };
  /** From where each was taken, and how much light comes from there now. */
  readonly ways = spread();
  /** How many have been taken since something moved. */
  taken = Infinity;

  renew({ center, radius }: Sphere) {
    this.ball.value.set(center.x, center.y, center.z, radius);
    this.taken = 0;
  }
}

export class Dome {
  private readonly whole = new Pictures();
  private readonly close = new Pictures();

  readonly uniforms = {
    domeDepths: this.whole.depths,
    domeBall: this.whole.ball,
    domeCloseDepths: this.close.depths,
    domeCloseBall: this.close.ball,
    // A picture, because handing so many numbers to every part of the car takes longer than drawing it
    domeWays: { value: new DataTexture(new Float32Array(WAYS * 2 * 4), WAYS, 2, RGBAFormat, FloatType) },
    domeBlur: { value: 1.3 },
    domeTurn: { value: 0 },
  };

  private readonly ways = spread();
  private readonly one = new WebGLRenderTarget(SIZE, SIZE, PICTURE);
  private readonly eye = new OrthographicCamera();
  /** Turns a direction to how the viewer sees it. */
  private readonly back = new Matrix4();
  /** Writes how far towards the light a surface is, from -1 to 1 across the ball. */
  private readonly depth = new ShaderMaterial({
    uniforms: { ball: { value: new Vector4() }, way: { value: new Vector3() } },
    vertexShader: /* glsl */ `
      uniform vec4 ball;
      uniform vec3 way;
      varying float vHeight;
      void main() {
        vHeight = dot(position - ball.xyz, way) / ball.w;
        gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      varying float vHeight;
      void main() { gl_FragColor = vec4(vHeight, 0.0, 0.0, 1.0); }`,
    side: DoubleSide,
    blending: NoBlending,
  });
  /** All that throws shadows as one piece, because that is drawn much faster than a thousand parts. */
  private readonly block = new Mesh(new BufferGeometry(), this.depth);
  private readonly scene = new Scene().add(this.block);

  constructor(private readonly renderer: WebGLRenderer, private readonly car: Scene) {
    for (const { sheet } of [this.whole, this.close]) renderer.initRenderTarget(sheet);
    this.block.frustumCulled = false;
    this.eye.matrixAutoUpdate = false;
    this.car.environment = this.surroundings();
    this.follow(0, 0);
  }

  /** The lamps as a picture of all directions. */
  private surroundings(): Texture {
    const [width, height] = [256, 128];
    const pixels = new Float32Array(width * height * 4);
    for (let row = 0; row < height; row++) {
      for (let column = 0; column < width; column++) {
        const up = ((row + 0.5) / height - 0.5) * Math.PI;
        const round = ((column + 0.5) / width - 0.5) * 2 * Math.PI;
        const way = new Vector3(Math.cos(up) * Math.cos(round), Math.sin(up), Math.cos(up) * Math.sin(round));
        const light = lamps(way);
        pixels.set([light, light, light, 1], (row * width + column) * 4);
      }
    }
    const picture = new DataTexture(pixels, width, height, RGBAFormat, FloatType, EquirectangularReflectionMapping);
    picture.minFilter = picture.magFilter = LinearFilter;
    picture.needsUpdate = true;
    const generator = new PMREMGenerator(this.renderer);
    const { texture } = generator.fromEquirectangular(picture);
    generator.dispose();
    picture.dispose();
    return texture;
  }

  /**
   * Keeps the light over the viewer's shoulder. `azimuth` and `height` are where the viewer stands, as
   * angles. When they look up from below, the lamps swing under the car.
   */
  follow(azimuth: number, height: number) {
    const swing = clamp(-height * 2.2, 0, Math.PI * 0.9);
    this.car.environmentRotation.set(swing, azimuth, 0, 'YXZ');
    this.back.makeRotationFromEuler(this.car.environmentRotation).transpose();
    for (const { ways } of [this.whole, this.close]) ways.forEach((way, i) => this.weigh(way, i));
    this.hand();
  }

  /** Works out how much light comes from a direction. */
  private weigh(way: Vector4, i: number) {
    way.w = this.ways[i].w * brightness(new Vector3(way.x, way.y, way.z).applyMatrix4(this.back));
  }

  /** Hands the directions to the shaders. */
  private hand() {
    const { value: table } = this.uniforms.domeWays;
    const numbers = table.image.data as Float32Array;
    [this.whole, this.close].forEach(({ ways }, row) => ways.forEach((way, i) => way.toArray(numbers, (row * WAYS + i) * 4)));
    table.needsUpdate = true;
  }

  /** Something moved: take the pictures anew. The ball is around all the meshes, which throw shadows. */
  renew(everything: Sphere, meshes: Mesh[]) {
    this.gather(meshes);
    this.whole.renew(everything);
    if (this.close.ball.value.w) this.close.taken = 0;
  }

  /** Makes one block of all these meshes, where they are now. */
  private gather(meshes: Mesh[]) {
    const count = (key: 'position' | 'index') => meshes.reduce((sum, { geometry }) => sum + (key === 'index' ? geometry.getIndex()! : geometry.getAttribute('position')).count, 0);
    const places = new Float32Array(count('position') * 3);
    const corners = new Uint32Array(count('index'));
    let [place, corner] = [0, 0];
    for (const { geometry, matrixWorld: { elements: m } } of meshes) {
      const { array: from } = geometry.getAttribute('position') as BufferAttribute;
      const { array: index } = geometry.getIndex()!;
      const first = place / 3;
      for (let i = 0; i < from.length; i += 3) {
        const [x, y, z] = [from[i], from[i + 1], from[i + 2]];
        places[place++] = m[0] * x + m[4] * y + m[8] * z + m[12];
        places[place++] = m[1] * x + m[5] * y + m[9] * z + m[13];
        places[place++] = m[2] * x + m[6] * y + m[10] * z + m[14];
      }
      for (let i = 0; i < index.length; i++) corners[corner++] = index[i] + first;
    }
    this.block.geometry.dispose();
    this.block.geometry = new BufferGeometry().setAttribute('position', new BufferAttribute(places, 3)).setIndex(new BufferAttribute(corners, 1));
  }

  /** Takes finer pictures of what the viewer looks at, if that is only a part of everything. */
  lookAt({ center, radius }: Sphere) {
    const { x, y, z, w } = this.close.ball.value;
    if (radius > this.whole.ball.value.w * 0.7) {
      this.close.ball.value.w = 0;
      this.close.taken = Infinity;
    } else if (radius > w || radius < w * 0.5 || center.distanceTo(new Vector3(x, y, z)) > w * 0.3) {
      this.close.renew(new Sphere(center, radius * 1.25));
    }
  }

  /** Takes some of the pictures that are due. Returns whether there were any. */
  update(): boolean {
    const pictures = [this.whole, this.close].find(({ taken }) => taken < WAYS);
    if (pictures) this.take(pictures, AT_ONCE, false);
    return pictures !== undefined;
  }

  /** Takes some pictures anew from a little beside. `turn` counts how often that was done. */
  wander(turn: number) {
    this.take(this.close.ball.value.w && turn % 4 ? this.close : this.whole, WHEN_STILL, true);
  }

  private take(pictures: Pictures, count: number, beside: boolean) {
    const { renderer, eye, one, depth, whole } = this;
    if (pictures.taken === Infinity) pictures.taken = WAYS;
    const { x, y, z, w: radius } = pictures.ball.value;
    const middle = new Vector3(x, y, z);
    const color = renderer.getClearColor(new Color());
    const alpha = renderer.getClearAlpha();
    renderer.setClearColor(NOTHING, 1);
    eye.left = eye.bottom = -radius;
    eye.right = eye.top = radius;
    // Whatever stands between here and the light throws its shadow, however far away it is.
    const all = whole.ball.value;
    const reach = all.w + middle.distanceTo(new Vector3(all.x, all.y, all.z));
    eye.near = 0;
    eye.far = reach + radius;
    eye.updateProjectionMatrix();
    depth.uniforms.ball.value = pictures.ball.value;
    for (let k = 0; k < count; k++, pictures.taken++) {
      const i = pictures.taken % WAYS;
      const way = pictures.ways[i].copy(this.ways[i]);
      if (beside) {
        const [right, up] = across(way);
        const [turn, far] = STRAY.map((step) => (pictures.taken * step) % 1);
        right.multiplyScalar(Math.cos(turn * 2 * Math.PI)).addScaledVector(up, Math.sin(turn * 2 * Math.PI)).multiplyScalar(Math.sqrt(far) * WANDER);
        const strayed = new Vector3(way.x, way.y, way.z).add(right).normalize();
        way.set(strayed.x, strayed.y, strayed.z, 0);
      }
      this.weigh(way, i);
      const towards = new Vector3(way.x, way.y, way.z);
      const [right, up] = across(way);
      eye.matrix.makeBasis(right, up, towards).setPosition(middle.clone().addScaledVector(towards, reach));
      eye.updateMatrixWorld(true);
      depth.uniforms.way.value = towards;
      depth.uniformsNeedUpdate = true;
      renderer.setRenderTarget(one);
      renderer.render(this.scene, eye);
      renderer.copyTextureToTexture(one.texture, pictures.sheet.texture, null, new Vector2((i % ROW) * SIZE, Math.floor(i / ROW) * SIZE));
    }
    this.hand();
    renderer.setClearColor(color, alpha);
    renderer.setRenderTarget(null);
  }
}
