import {
  Color,
  DepthTexture,
  DoubleSide,
  Group,
  LessEqualCompare,
  LinearFilter,
  Matrix4,
  OrthographicCamera,
  Scene,
  ShaderMaterial,
  Vector3,
  WebGLRenderer,
  WebGLRenderTarget,
  type Texture,
} from 'three';
import { bendTree } from './fallen';
import { along } from '../../sim/road';
import { sunlight } from './light';
import { Surface, surfaces } from './surfaces';

// Estimated coverage of the local map, with room for tall trees on the sunward edge.
export function shadows(renderer: WebGLRenderer, phone: boolean, atlas: Texture) {
  const cameraColor = new Color();
  const size = phone ? 1024 : 2048;
  const depth = new DepthTexture(size, size);
  depth.compareFunction = LessEqualCompare;
  depth.magFilter = depth.minFilter = LinearFilter;
  const target = new WebGLRenderTarget(size, size, { depthTexture: depth });
  renderer.initRenderTarget(target);
  const camera = new OrthographicCamera(-45, 45, 45, -45, 1, 151);
  const matrix = new Matrix4();
  const centre = new Vector3(Infinity, 0, 0);
  const scene = new Scene();
  const caster = new ShaderMaterial({
    side: DoubleSide,
    uniforms: { atlas: { value: atlas } },
    vertexShader: `
      ${surfaces}
      attribute vec3 detail;
      ${bendTree}
      varying vec3 sampleAt;
      void main(){
        vec4 point=vec4(position,1.);
        #ifdef USE_INSTANCING
        point=instanceMatrix*point;
        point.w=1.;
        bendTree(point.xyz);
        // Only the fully visible crown casts. Overlapping levels would double the leaf area.
        if (detail.z==LEAF && instanceMatrix[0].w>0.) point.xyz=vec3(1.e5);
        #endif
        sampleAt=vec3(uv,detail.z);
        gl_Position=projectionMatrix*viewMatrix*point;
        if(detail.z==GROUND||detail.z==PORTRAIT||detail.z==SIGN||detail.z==BLADE||detail.z==TUFT||detail.z==WIRE)gl_Position=vec4(2.,2.,2.,1.);
      }`,
    fragmentShader: `
      uniform sampler2D atlas;
      varying vec3 sampleAt;
      void main(){
        if (abs(sampleAt.z-${Surface.LEAF}.)<.1) {
          float cover = texture2D(atlas, sampleAt.xy, -.65).a;
          if (cover < .31) discard;
        }
        gl_FragColor=vec4(gl_FragCoord.z,fract(gl_FragCoord.z*255.),0.,1.);
      }`,
  });
  scene.overrideMaterial = caster;
  // Read the colour copy asynchronously. A roof sample can then follow the car
  // between redraws without a synchronous round trip to the GPU on every frame.
  const width = phone ? 192 : 384;
  const pixels = new Uint8Array(width * width * 4);
  const recorded = new Matrix4();
  let pending = false,
    ready = false;
  const sample = new Vector3();
  function sunAt(x: number, z: number) {
    if (!ready) return 1;
    sample.set(x, along(x, z).y + 1.36, z).applyMatrix4(recorded);
    const column = Math.round((sample.x - 0.5) * size + width * 0.5);
    const row = Math.round((sample.y - 0.5) * size + width * 0.5);
    if (Math.max(Math.abs(column - width / 2), Math.abs(row - width / 2)) >= width / 2 - 5) return 1;
    let lit = 0;
    for (let i = -4; i <= 4; i++)
      for (let j = -4; j <= 4; j++) {
        const index = 4 * ((row + i) * width + column + j);
        const fraction = pixels[index + 1] / 255;
        const value = (pixels[index] + fraction - Math.round(fraction)) / 255;
        if (value > sample.z - 0.0006) lit++;
      }
    return lit / 81;
  }
  let dirty = false;
  function readRoof() {
    if (pending || !dirty) return;
    dirty = false;
    pending = true;
    const transform = matrix.clone();
    void renderer
      .readRenderTargetPixelsAsync(target, (size - width) / 2, (size - width) / 2, width, width, pixels)
      .then(() => {
        recorded.copy(transform);
        ready = true;
      })
      .finally(() => {
        pending = false;
      });
  }
  function update(group: Group, eye: Vector3) {
    if (centre.distanceToSquared(eye) < 25) return readRoof();
    centre.copy(eye);
    camera.position.copy(eye).addScaledVector(sunlight, 75);
    camera.lookAt(eye);
    camera.updateMatrixWorld();
    // Lock the sun projection to whole texels so the shadows stay put between redraws.
    sample.set(0, 0, 0).applyMatrix4(camera.matrixWorldInverse);
    const step = 90 / size;
    camera.translateX(sample.x - Math.round(sample.x / step) * step);
    camera.translateY(sample.y - Math.round(sample.y / step) * step);
    camera.updateMatrixWorld();
    matrix
      .makeScale(0.5, 0.5, 0.5)
      .setPosition(0.5, 0.5, 0.5)
      .multiply(camera.projectionMatrix)
      .multiply(camera.matrixWorldInverse);
    const previous = renderer.getRenderTarget();
    const background = renderer.getClearColor(cameraColor);
    const alpha = renderer.getClearAlpha();
    renderer.setClearColor(0xffffff, 1);
    renderer.setRenderTarget(target);
    renderer.clear();
    // All vertices already carry road coordinates. Ignore the inverse car pose.
    scene.matrixWorldAutoUpdate = false;
    scene.children = [group];
    const auto = group.matrixWorldAutoUpdate;
    const world = group.matrixWorld.clone();
    group.matrixWorldAutoUpdate = false;
    group.matrixWorld.identity();
    group.updateMatrixWorld(true);
    try {
      renderer.render(scene, camera);
    } finally {
      group.matrixWorld.copy(world);
      group.matrixWorldAutoUpdate = auto;
      group.updateMatrixWorld(true);
      scene.children = [];
      renderer.setRenderTarget(previous);
      renderer.setClearColor(background, alpha);
    }
    dirty = true;
    readRoof();
  }
  return {
    depth,
    matrix,
    update,
    sunAt,
    invalidate() {
      centre.x = Infinity;
    },
    dispose() {
      caster.dispose();
      target.dispose();
    },
  };
}
