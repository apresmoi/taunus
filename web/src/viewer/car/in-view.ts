// Finds out what can be seen: a small picture is drawn in which every mesh has a colour of its own.

import { DoubleSide, type Material, type Mesh, NoBlending, type PerspectiveCamera, type Scene, ShaderMaterial, Vector3, type WebGLRenderer, WebGLRenderTarget } from 'three';

const LINES = 300; // of the picture
const SOLID = 1; // the layer of what is counted

/** Something in view: how much of the picture it takes, and a place in the window near its middle where it shows. */
export interface Sight<Part> {
  part: Part;
  mesh: Mesh;
  share: number;
  /** From -1 to 1, as for a raycaster. */
  at: [x: number, y: number];
}

export class InView<Part> {
  private readonly meshes: { mesh: Mesh; part: Part }[] = [];
  private readonly picture = new WebGLRenderTarget(1, 1);
  private readonly numbers = new ShaderMaterial({
    uniforms: { number: { value: new Vector3() } },
    vertexShader: 'void main() { gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 number; void main() { gl_FragColor = vec4(number, 1.0); }',
    side: DoubleSide,
    blending: NoBlending,
  });

  add(mesh: Mesh, part: Part) {
    const number = this.meshes.push({ mesh, part }); // from 1, because 0 is the background
    mesh.onBeforeRender = (_renderer, _scene, _camera, _geometry, material) => {
      if (material !== this.numbers) return;
      this.numbers.uniforms.number.value.set((number & 255) / 255, ((number >> 8) & 255) / 255, ((number >> 16) & 255) / 255);
      this.numbers.uniformsNeedUpdate = true;
    };
  }

  look(renderer: WebGLRenderer, scene: Scene, camera: PerspectiveCamera): Sight<Part>[] {
    const { clientWidth, clientHeight } = renderer.domElement;
    const [width, height] = [Math.round((LINES * clientWidth) / clientHeight), LINES];
    const pixels = this.draw(renderer, scene, camera, width, height);
    const each = (visit: (one: { mesh: Mesh; part: Part }, x: number, y: number) => void) => {
      for (let i = 0; i < width * height; i++) {
        const one = this.meshes[(pixels[i * 4] | (pixels[i * 4 + 1] << 8) | (pixels[i * 4 + 2] << 16)) - 1];
        if (one) visit(one, i % width, Math.floor(i / width));
      }
    };
    // How many pixels show each part, and around where
    const seen = new Map<Part, { count: number; x: number; y: number; best: number; at: [number, number]; mesh: Mesh }>();
    each(({ part, mesh }, x, y) => {
      const now = seen.get(part) ?? { count: 0, x: 0, y: 0, best: Infinity, at: [0, 0], mesh };
      seen.set(part, Object.assign(now, { count: now.count + 1, x: now.x + x, y: now.y + y }));
    });
    each(({ part, mesh }, x, y) => {
      const now = seen.get(part)!;
      const far = Math.hypot(x - now.x / now.count, y - now.y / now.count);
      if (far < now.best) Object.assign(now, { best: far, at: [x, y], mesh });
    });
    return [...seen].map(([part, { count, at: [x, y], mesh }]) => ({ part, mesh, share: count / (width * height), at: [((x + 0.5) / width) * 2 - 1, ((y + 0.5) / height) * 2 - 1] }));
  }

  private draw(renderer: WebGLRenderer, scene: Scene, camera: PerspectiveCamera, width: number, height: number): Uint8Array {
    const { picture, numbers } = this;
    picture.setSize(width, height);
    for (const { mesh } of this.meshes) mesh.layers.set((mesh.material as Material).transparent ? 0 : SOLID);
    const { background } = scene;
    Object.assign(scene, { background: null, overrideMaterial: numbers });
    camera.layers.set(SOLID);
    renderer.setRenderTarget(picture);
    renderer.setClearColor(0x000000, 0);
    renderer.render(scene, camera);
    renderer.setRenderTarget(null);
    camera.layers.set(0);
    Object.assign(scene, { background, overrideMaterial: null });
    for (const { mesh } of this.meshes) mesh.layers.set(0);
    const pixels = new Uint8Array(width * height * 4);
    renderer.readRenderTargetPixels(picture, 0, 0, width, height, pixels);
    return pixels;
  }
}
