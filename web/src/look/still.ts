// How often and how finely the picture is drawn. While something moves it has to be quick, so on a
// slow computer it gets coarser. Once nothing moves any more, it is drawn again and again, each time a
// little different, and averaged. That takes the grain out of the shadows and the steps out of the edges.

import {
  AddEquation,
  CustomBlending,
  HalfFloatType,
  Mesh,
  NoBlending,
  OneMinusSrcAlphaFactor,
  OrthographicCamera,
  type PerspectiveCamera,
  PlaneGeometry,
  Scene,
  ShaderMaterial,
  SrcAlphaFactor,
  SRGBColorSpace,
  Vector2,
  type WebGLRenderer,
  WebGLRenderTarget,
} from 'three';

const TIMES = 64;
const SLOW = 24; // milliseconds per picture
const FAST = 17.5;
const COARSEST = 0.45; // share of the pixels across
/** Steps that spread evenly between 0 and 1, whenever one stops. */
const STEPS = [0.7548776662466927, 0.5698402909980532];

function sheet(share: string) {
  return new ShaderMaterial({
    uniforms: { picture: { value: null }, share: { value: 1 }, part: { value: 1 } },
    depthTest: false,
    depthWrite: false,
    vertexShader: /* glsl */ `
      varying vec2 vAt;
      void main() {
        vAt = uv;
        gl_Position = vec4(position.xy, 0.0, 1.0);
      }`,
    fragmentShader: /* glsl */ `
      uniform sampler2D picture;
      uniform float share;
      uniform float part; // of the picture's sides that is filled
      varying vec2 vAt;
      void main() { gl_FragColor = vec4(texture2D(picture, vAt * part).rgb, ${share}); }`,
  });
}

export class Still {
  private times = 0;
  private fine = 1;
  private last = 0;
  private readonly one = new WebGLRenderTarget(1, 1, { colorSpace: SRGBColorSpace });
  private readonly all = new WebGLRenderTarget(1, 1, { type: HalfFloatType, depthBuffer: false });
  private readonly add = sheet('share');
  private readonly show = sheet('1.0');
  private readonly plane = new Mesh(new PlaneGeometry(2, 2));
  private readonly scene = new Scene().add(this.plane);
  private readonly eye = new OrthographicCamera(-1, 1, 1, -1, 0, 1);

  constructor(private readonly renderer: WebGLRenderer) {
    // Drawn as if for the screen, in its colours. That is what three.js does for the screens of headsets.
    Object.assign(this.one, { isXRRenderTarget: true });
    Object.assign(this.add, { blending: CustomBlending, blendEquation: AddEquation, blendSrc: SrcAlphaFactor, blendDst: OneMinusSrcAlphaFactor });
    this.show.blending = NoBlending;
    this.add.uniforms.picture.value = this.one.texture;
  }

  /** Something changed: begin anew. */
  restart() {
    this.times = 0;
  }

  /** Draws once, while something moves. */
  sketch(scene: Scene, camera: PerspectiveCamera) {
    this.restart();
    const { renderer, one, show } = this;
    const now = performance.now();
    const taken = now - this.last;
    this.last = now;
    if (taken < 200) this.fine = taken > SLOW ? Math.max(this.fine * 0.9, COARSEST) : taken < FAST ? Math.min(this.fine * 1.03, 1) : this.fine;
    if (this.fine > 0.95) {
      renderer.setRenderTarget(null);
      renderer.render(scene, camera);
      return;
    }
    const { width, height } = this.fit();
    one.viewport.set(0, 0, Math.round(width * this.fine), Math.round(height * this.fine));
    renderer.setRenderTarget(one);
    renderer.render(scene, camera);
    one.viewport.set(0, 0, width, height);
    show.uniforms.picture.value = one.texture;
    show.uniforms.part.value = this.fine;
    this.paint(show, null);
  }

  /** Makes the pictures as large as the screen. */
  private fit() {
    const { x: width, y: height } = this.renderer.getDrawingBufferSize(new Vector2());
    if (this.one.width !== width || this.one.height !== height) for (const target of [this.one, this.all]) target.setSize(width, height);
    return { width, height };
  }

  /** Draws once more. `vary` gets a number that is different each time. Returns whether that should go on. */
  draw(scene: Scene, camera: PerspectiveCamera, vary: (turn: number) => void): boolean {
    if (this.times >= TIMES) return false;
    const { renderer, one, all, add, show } = this;
    const { width, height } = this.fit();
    const [dx, dy] = STEPS.map((step) => ((this.times * step + 0.5) % 1) - 0.5);
    const { elements } = camera.projectionMatrix;
    const straight = [elements[8], elements[9]];
    elements[8] += (2 * dx) / width;
    elements[9] += (2 * dy) / height;
    vary(this.times + 1);
    renderer.setRenderTarget(one);
    renderer.render(scene, camera);
    [elements[8], elements[9]] = straight;
    vary(0);
    this.times++;
    add.uniforms.share.value = 1 / this.times;
    this.paint(add, all);
    show.uniforms.picture.value = all.texture;
    show.uniforms.part.value = 1;
    this.paint(show, null);
    return this.times < TIMES;
  }

  private paint(material: ShaderMaterial, target: WebGLRenderTarget | null) {
    const { autoClear } = this.renderer;
    this.renderer.autoClear = false;
    this.plane.material = material;
    this.renderer.setRenderTarget(target);
    this.renderer.render(this.scene, this.eye);
    this.renderer.autoClear = autoClear;
  }
}
