// The floor that the car stands on. Only the shadow on it is drawn, so it has no edge.

import {
  LinearFilter,
  Mesh,
  OrthographicCamera,
  PlaneGeometry,
  RedFormat,
  Scene,
  ShaderMaterial,
  type WebGLRenderer,
  WebGLRenderTarget,
} from 'three';
import { type Dome, DOME_SHADER } from './dome';

const SIZE = 14; // metres
const PIXELS = 384;
const DARKEST = 0.78;
const SHEET = /* glsl */ `
varying vec2 vAt;
void main() {
  vAt = uv;
  gl_Position = vec4(position.xy, 0.0, 1.0);
}`;

export class Floor {
  readonly mesh: Mesh;
  private readonly light = Array.from({ length: 2 }, () => new WebGLRenderTarget(PIXELS, PIXELS, { format: RedFormat, minFilter: LinearFilter, depthBuffer: false }));
  private readonly eye = new OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private readonly sheet = new Mesh(new PlaneGeometry(2, 2));
  private readonly scene = new Scene().add(this.sheet);
  private readonly shade: ShaderMaterial;
  private readonly blur = new ShaderMaterial({
    uniforms: { light: { value: null }, step: { value: [0, 0] } },
    vertexShader: SHEET,
    fragmentShader: /* glsl */ `
      uniform sampler2D light;
      uniform float step[2];
      varying vec2 vAt;
      void main() {
        float sum = 0.0, all = 0.0;
        for (int i = -6; i <= 6; i++) {
          float share = exp(-float(i * i) / 14.0);
          sum += texture2D(light, vAt + vec2(step[0], step[1]) * float(i)).r * share;
          all += share;
        }
        gl_FragColor = vec4(sum / all);
      }`,
  });

  constructor(private readonly renderer: WebGLRenderer, dome: Dome) {
    this.shade = new ShaderMaterial({
      uniforms: { ...dome.uniforms, domeBlur: { value: 14 } },
      vertexShader: SHEET,
      fragmentShader: /* glsl */ `
        varying vec2 vAt;
        ${DOME_SHADER}
        void main() {
          const vec3 up = vec3(0.0, 1.0, 0.0);
          gl_FragColor = vec4(domeLight(vec3((vAt.x - 0.5) * ${SIZE}.0, 0.0, (0.5 - vAt.y) * ${SIZE}.0), up, up, up, 1.0).x);
        }`,
    });
    const material = new ShaderMaterial({
      uniforms: { light: { value: this.light[0].texture }, whole: { value: 1 } },
      transparent: true,
      depthWrite: false,
      vertexShader: /* glsl */ `
        varying vec2 vAt;
        void main() {
          vAt = uv;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        uniform sampler2D light;
        varying vec2 vAt;
        void main() {
          float open = texture2D(light, vAt).r / max(texture2D(light, vec2(0.02)).r, 0.01);
          float far = length(vAt - 0.5) * 2.0;
          gl_FragColor = vec4(vec3(0.02, 0.021, 0.024), smoothstep(0.12, 0.95, 1.0 - open) * ${DARKEST} * smoothstep(1.0, 0.45, far));
        }`,
    });
    this.mesh = new Mesh(new PlaneGeometry(SIZE, SIZE).rotateX(-Math.PI / 2), material);
    this.mesh.renderOrder = -1;
  }

  /** Works out anew how much light reaches it. */
  update() {
    if (!this.mesh.visible) return;
    const { renderer, light, blur, sheet } = this;
    const target = renderer.getRenderTarget();
    const draw = (material: ShaderMaterial, to: WebGLRenderTarget) => {
      sheet.material = material;
      renderer.setRenderTarget(to);
      renderer.render(this.scene, this.eye);
    };
    draw(this.shade, light[0]);
    for (const [from, to, step] of [[0, 1, [1 / PIXELS, 0]], [1, 0, [0, 1 / PIXELS]]] as const) {
      blur.uniforms.light.value = light[from].texture;
      blur.uniforms.step.value = step;
      draw(blur, light[to]);
    }
    renderer.setRenderTarget(target);
  }
}
