// The mirror over the windscreen, for whoever sits at the wheel: what is behind the car is drawn once more, as it is seen from
// the other side of the glass.

import { LinearFilter, type Matrix4, PerspectiveCamera, Vector3, type WebGLRenderer, WebGLRenderTarget } from 'three';

/** Pixels of the picture. It is much wider than high, as the mirror is. */
const [WIDTH, HEIGHT] = [768, 224];
/** Where the driver wants to look: straight back through the middle of the rear window. */
const BACK = new Vector3(0, -0.012, -1).normalize();
/** Metres of the mirror from its middle to an edge, with some room beside it. */
const HALF = { across: 0.1, up: 0.034 };
/** Metres behind the glass from which on things are in it: neither itself nor the roof before it. */
const FROM = 0.12;

export class Mirror {
  private readonly picture = new WebGLRenderTarget(WIDTH, HEIGHT, { samples: 4, minFilter: LinearFilter, magFilter: LinearFilter });
  private readonly eye = new PerspectiveCamera();

  /** `uniforms` are those that the car's shader finds it by. */
  constructor(private readonly renderer: WebGLRenderer, private readonly uniforms: { mirrorPicture: { value: unknown }; toMirrored: { value: Matrix4 }; mirrorPiece: { value: number } }) {}

  /** Draws what somebody sees in it whose eyes are at one place in the car, when the glass is at another. The driver has turned it so that they see the road behind them. */
  look(eyes: Vector3, glass: Vector3, piece: number, draw: (eye: PerspectiveCamera, target: WebGLRenderTarget) => void) {
    const { eye, uniforms, renderer, picture } = this;
    const towards = eyes.clone().sub(glass);
    const away = towards.length();
    // A mirror halves the angle between where one looks from and where to.
    const facing = towards.divideScalar(away).add(BACK).normalize();
    const behind = eyes.clone().addScaledVector(facing, -2 * eyes.clone().sub(glass).dot(facing));
    eye.position.copy(behind);
    eye.up.set(0, 1, 0);
    eye.lookAt(glass);
    eye.near = away + FROM;
    eye.far = 3200;
    eye.aspect = HALF.across / HALF.up;
    eye.fov = (2 * Math.atan(HALF.up / away) * 180) / Math.PI;
    eye.updateProjectionMatrix();
    eye.updateMatrixWorld(true);
    // Nothing can be drawn into a picture that it reads at the same time.
    uniforms.mirrorPiece.value = -1;
    uniforms.mirrorPicture.value = null;
    const before = renderer.getRenderTarget();
    draw(eye, picture);
    renderer.setRenderTarget(before);
    uniforms.mirrorPicture.value = picture.texture;
    uniforms.mirrorPiece.value = piece;
    uniforms.toMirrored.value.makeScale(0.5, 0.5, 0.5).setPosition(0.5, 0.5, 0.5).multiply(eye.projectionMatrix).multiply(eye.matrixWorldInverse);
  }

  dispose() {
    this.picture.dispose();
  }
}
