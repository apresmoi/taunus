// The mirrors, for whoever sits at the wheel: what is behind the car is drawn once more for each of them, as it is seen from
// the other side of the glass. They share one picture.

import { LinearFilter, Matrix4, PerspectiveCamera, Vector2, Vector3, type Texture, type WebGLRenderer, WebGLRenderTarget } from 'three';

/** Pixels of the common picture. */
const [WIDTH, HEIGHT] = [768, 536];
/**
 * Each has its corner of it. The glass measures `half` from its middle to an edge, in metres, with some room beside it. The
 * driver has turned it so that they look straight back: through the middle of the rear window, or along the side of the car,
 * which fills the inner edge.
 */
const GLASSES = {
  inside: { x: 0, y: 0, wide: 768, high: 224, half: { across: 0.1, up: 0.034 }, back: new Vector3(0, -0.012, -1).normalize() },
  left: { x: 0, y: 224, wide: 384, high: 312, half: { across: 0.076, up: 0.062 }, back: new Vector3(0.05, -0.014, -1).normalize() },
  right: { x: 384, y: 224, wide: 384, high: 312, half: { across: 0.076, up: 0.062 }, back: new Vector3(-0.02, -0.014, -1).normalize() },
};
export type Glass = keyof typeof GLASSES;
const NAMES = Object.keys(GLASSES) as Glass[];
export const MIRRORS = NAMES.length;
/** Metres behind the glass from which on things are in it: neither itself nor the roof before it. */
const FROM = 0.12;

/** What the car's shader finds them by: the number of the piece that each is, the picture, and the way there from the car. */
export const mirrorUniforms = () => ({
  mirrorPieces: { value: NAMES.map(() => -1) },
  mirrorPicture: { value: null as Texture | null },
  toMirrored: { value: NAMES.map(() => new Matrix4()) },
});

/** In the shader, for a piece that is a mirror: what is in it at a place on the glass. */
export const MIRRORED = /* glsl */ `
uniform int mirrorPieces[${MIRRORS}];
uniform sampler2D mirrorPicture;
uniform mat4 toMirrored[${MIRRORS}];
vec4 seenIn(int mirror, vec3 place) {
  vec4 at = toMirrored[mirror] * vec4(place, 1.0);
  return vec4(texture2D(mirrorPicture, at.xy / at.w).rgb * 0.86, 1.0);
}`;

export class Mirrors {
  private readonly picture = new WebGLRenderTarget(WIDTH, HEIGHT, { minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false });
  /** Where one is drawn with smooth edges, before it goes to the others. */
  private readonly fresh = new Map<Glass, WebGLRenderTarget>();
  private readonly eye = new PerspectiveCamera();

  constructor(private readonly renderer: WebGLRenderer, private readonly uniforms: ReturnType<typeof mirrorUniforms>) {
    renderer.initRenderTarget(this.picture);
  }

  /** Draws what somebody whose eyes are at one place in the car sees in a glass that is at another. */
  look(name: Glass, eyes: Vector3, middle: Vector3, piece: number, draw: (eye: PerspectiveCamera, target: WebGLRenderTarget) => void) {
    const { eye, uniforms, renderer, picture } = this;
    const { x, y, wide, high, half, back } = GLASSES[name];
    const towards = eyes.clone().sub(middle);
    const away = towards.length();
    // A mirror halves the angle between where one looks from and where to.
    const facing = towards.divideScalar(away).add(back).normalize();
    const behind = eyes.clone().addScaledVector(facing, -2 * eyes.clone().sub(middle).dot(facing));
    eye.position.copy(behind);
    eye.up.set(0, 1, 0);
    eye.lookAt(middle);
    eye.near = away + FROM;
    eye.far = 3200;
    eye.aspect = half.across / half.up;
    eye.fov = (2 * Math.atan(half.up / away) * 180) / Math.PI;
    eye.updateProjectionMatrix();
    eye.updateMatrixWorld(true);
    const target = this.fresh.get(name) ?? new WebGLRenderTarget(wide, high, { samples: 4 });
    this.fresh.set(name, target);
    // In a mirror there is no mirror.
    const pieces = uniforms.mirrorPieces.value;
    uniforms.mirrorPieces.value = pieces.map(() => -1);
    const before = renderer.getRenderTarget();
    draw(eye, target);
    renderer.setRenderTarget(before);
    renderer.copyTextureToTexture(target.texture, picture.texture, null, new Vector2(x, y));
    const mirror = NAMES.indexOf(name);
    pieces[mirror] = piece;
    uniforms.mirrorPieces.value = pieces;
    uniforms.mirrorPicture.value = picture.texture;
    uniforms.toMirrored.value[mirror].makeScale(wide / WIDTH / 2, high / HEIGHT / 2, 0.5).setPosition((x + wide / 2) / WIDTH, (y + high / 2) / HEIGHT, 0.5).multiply(eye.projectionMatrix).multiply(eye.matrixWorldInverse);
  }

  /** From outside they mirror what is around the car, like everything that shines. */
  close() {
    this.uniforms.mirrorPieces.value.fill(-1);
  }

  dispose() {
    this.picture.dispose();
    for (const target of this.fresh.values()) target.dispose();
  }
}
