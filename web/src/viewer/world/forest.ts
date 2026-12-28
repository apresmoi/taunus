import { Surface } from './surfaces';
import {
  Color,
  DoubleSide,
  ShaderMaterial,
  Group,
  InstancedMesh,
  Matrix4,
  Mesh,
  OrthographicCamera,
  Scene,
  Vector3,
  WebGLRenderer,
  WebGLRenderTarget,
  LinearMipmapLinearFilter,
} from 'three';
import { crown } from './plants';
import { Tile } from './tile';
import type { lighting } from './light';

// The last level is an orthographic photograph of each tree, taken once on loading.
export async function forest(
  renderer: WebGLRenderer,
  light: ReturnType<typeof lighting>,
  phone: boolean,
  shade: CanvasRenderingContext2D,
  trees: Tile['trees'],
  pause: () => Promise<void>,
) {
  const group = new Group();
  const size = phone ? 256 : 512;
  const portraits = new WebGLRenderTarget(size * 4, size * 3, {
    generateMipmaps: true,
    minFilter: LinearMipmapLinearFilter,
  });
  const camera = new OrthographicCamera(-8, 8, 14, -2, 0.1, 50);
  camera.position.z = 20;
  const scene = new Scene();
  const portrait = new ShaderMaterial({
    side: DoubleSide,
    uniforms: { atlas: light.uniforms.atlas },
    vertexShader: `
      attribute vec3 detail,tint;
      varying vec3 painted,sampleAt;
      void main(){
        painted=detail.z==${Surface.LEAF}. ? tint : vec3(.53, .46, .37);
        sampleAt=vec3(uv,detail.z);
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader: `
      uniform sampler2D atlas;
      varying vec3 painted,sampleAt;
      void main(){
        vec4 leaf=texture2D(atlas,sampleAt.xy);
        if(abs(sampleAt.z-${Surface.LEAF}.)<.1&&leaf.a<.34)discard;
        gl_FragColor=vec4(painted*(abs(sampleAt.z-${Surface.LEAF}.)<.1?leaf.rgb*.81:vec3(.76)),1.);
      }`,
  });
  portraits.scissorTest = true;
  const stands: { individuals: Tile['trees']; levels: InstancedMesh[] }[] = [];
  for (let i = 0; i < 12; i++) {
    const near = crown(new Tile(0, phone, shade), i, false);
    const middle = crown(new Tile(0, phone, shade), i, true);
    const flat = new Tile(0, phone, shade);
    flat.face(
      [
        [30, -8, -2],
        [30, 8, -2],
        [30, 8, 14],
        [30, -8, 14],
      ],
      0xffffff,
      1,
      Surface.PORTRAIT,
    );
    const far = flat.geometry().translate(0, 0, -30);
    const uv = far.getAttribute('uv');
    const x = i % 4,
      y = Math.floor(i / 4);
    for (let j = 0; j < 4; j++) uv.setXY(j, (x + Number(j === 1 || j === 2)) / 4, (y + Number(j > 1)) / 3);
    portraits.viewport.set(x * size, y * size, size, size);
    portraits.scissor.copy(portraits.viewport);

    scene.add(new Mesh(near, portrait));
    if (!i) await renderer.compileAsync(scene, camera);
    const previous = renderer.getRenderTarget();
    const clear = renderer.getClearAlpha();
    const background = renderer.getClearColor(new Color());
    renderer.setClearColor(0, 0);
    renderer.setRenderTarget(portraits);
    renderer.clear();

    renderer.render(scene, camera);
    renderer.setClearColor(background, clear);
    scene.clear();
    renderer.setRenderTarget(previous);
    const individuals = trees.filter((tree) => tree.variety === i);
    const levels = [near, middle, far].map((geometry) => {
      const mesh = new InstancedMesh(geometry, light.material, individuals.length);
      mesh.frustumCulled = false;
      group.add(mesh);
      return mesh;
    });
    stands.push({ individuals, levels });
    await pause();
  }
  portrait.dispose();
  light.uniforms.portraits.value = portraits.texture;
  const matrix = new Matrix4(),
    scale = new Vector3();
  function update(eye: Vector3) {
    for (const { individuals, levels } of stands) {
      for (const mesh of levels) mesh.count = 0;
      for (const tree of individuals) {
        const x = eye.x - tree.x,
          z = eye.z - tree.z;
        const distance = Math.hypot(x, z);
        if (distance > (phone ? 460 : 950)) continue;
        const near = phone ? 14 : 29,
          far = phone ? 43 : 104;
        const distanceToChange = distance < near + 5 ? distance - near : (distance - far) * 0.44;
        const level = distance < near + 5 ? 0 : 1;
        const fade = Math.min(1, Math.max(0, 0.5 + distanceToChange / 10));
        const width = tree.height / 10;
        for (let i = 0; i < 2; i++) {
          // The next level comes in before the last one goes, or one would see the sky through both of them.
          const share = Math.min(1, 2 * (i ? fade : 1 - fade));
          if (!share) continue;
          const mesh = levels[level + i];
          matrix.makeRotationY(level + i === 2 ? Math.atan2(x, z) : tree.angle);
          matrix.scale(scale.set(width, width, width)).setPosition(tree.x, tree.y, tree.z);
          // Affine transforms leave the bottom row free. It says how many of its pixels are drawn, and 0 all of them.
          matrix.elements[3] = share === 1 ? 0 : share;
          mesh.setMatrixAt(mesh.count++, matrix);
        }
      }
      for (const mesh of levels) {
        mesh.visible = mesh.count > 0;
        mesh.instanceMatrix.needsUpdate = true;
      }
    }
  }
  function dispose() {
    portraits.dispose();
    for (const { levels } of stands)
      for (const mesh of levels) {
        mesh.geometry.dispose();
        mesh.dispose();
      }
  }
  return { group, update, dispose };
}
