// Fills a whole picture with what a shader makes of it.

import { Mesh, OrthographicCamera, PlaneGeometry, Scene, type ShaderMaterial, type WebGLRenderer, type WebGLRenderTarget } from 'three';

const SHAPE = new PlaneGeometry(2, 2);
const EYE = new OrthographicCamera(-1, 1, 1, -1, 0, 1);

/** The vertex shader of such a material. */
export const WHOLE = /* glsl */ `
varying vec2 vAt;
void main() {
  vAt = uv;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}`;

export class Sheet {
  private readonly mesh = new Mesh(SHAPE);
  private readonly scene = new Scene().add(this.mesh);

  constructor(private readonly renderer: WebGLRenderer) {
    this.mesh.frustumCulled = false;
  }

  /** `layer` is that of a picture with several. What was in it stays, and the material says how the two are mixed. */
  paint(material: ShaderMaterial, target: WebGLRenderTarget, layer = 0) {
    const { renderer } = this;
    const [before, autoClear] = [renderer.getRenderTarget(), renderer.autoClear];
    renderer.autoClear = false;
    this.mesh.material = material;
    renderer.setRenderTarget(target, layer);
    renderer.render(this.scene, EYE);
    renderer.setRenderTarget(before);
    renderer.autoClear = autoClear;
  }
}
