import {
  type BufferGeometry,
  Group,
  InstancedBufferAttribute,
  InstancedMesh,
  Matrix4,
  Mesh,
  PlaneGeometry,
  ShaderMaterial,
  Vector3,
} from 'three';
import { position, profile } from '../../sim/road';
import { cattleAngle } from '../../sim/scenery';
import { contactShadow, pasture } from './cattle/pasture';
import { loadCattle } from './cattle/load';
import { fragmentShader, vertexShader } from './cattle/shaders';

export interface Animal {
  station: number;
  left: number;
  index: number;
}

// Sizes, temperaments and reaction distances are estimates. Positions and resting poses
// must agree with the collision boxes in scenery.ts.
export function herd(animals: Animal[], phone: boolean) {
  const group = new Group();
  const controller = new AbortController();
  const meshes: InstancedMesh<BufferGeometry, ShaderMaterial>[] = [];
  const shade = contactShadow(animals.length);
  group.add(shade);
  const matrix = new Matrix4();
  const scale = new Vector3();
  const cattle = animals.map(({ station, left, index }) => {
    const { x, z, heading } = position(station, left);
    const foot = new Vector3(x, profile(station, left) - 0.025, z);
    const angle = heading - Math.PI / 2 + cattleAngle(index);
    const down = index % 7 === 2;
    const seed = station * 3.7;
    // Black Angus, careta, red Angus, Hereford, pied red and Holando.
    const breed = station > 1000 && index % 4 === 1 ? 5 : [0, 3, 1, 2, 0, 4, 3][index % 7];
    return { foot, angle, index, down, seed, breed, heading, size: index === 6 || index === 4 ? 1 : 0.96 + 0.07 * Math.sin(seed) };
  });
  // Keep calves with the closest standing adults, on the same collision sites.
  for (const animal of cattle) {
    if (animal.index === 6 || animal.index === 4 || animal.down) continue;
    const mother = cattle.find(other =>
      other.index < animal.index && !other.down && other.size > 0.8 && other.foot.distanceTo(animal.foot) < 3.8,
    );
    if (mother) animal.size *= 0.69;
  }
  let car: Vector3;
  let fittings: BufferGeometry | undefined;
  let loaded: Awaited<ReturnType<typeof loadCattle>> | undefined;
  async function prepare() {
    const assets = await loadCattle(controller.signal);
    // Sky and terrain share the road uniforms, including the local shadow map.
    const terrain = group.parent?.children.find((child): child is Mesh<BufferGeometry, ShaderMaterial> =>
      child instanceof Mesh && child.material instanceof ShaderMaterial && child.material.uniforms.sunMatrix && child.geometry.hasAttribute('detail'),
    );
    if (!terrain || controller.signal.aborted) {
      assets.dispose();
      for (const shape of assets.shapes) shape.dispose();
      return;
    }
    loaded = assets;
    const light = terrain.material.uniforms;
    car = light.wake.value;
    fittings = pasture(animals, phone);
    group.add(new Mesh(fittings, terrain.material));
    const views = new PlaneGeometry(128 / 34, 72 / 34).translate(0, 28 / 34, 0);
    for (const shape of [...assets.shapes, views]) {
      const distant = shape === views;
      const material = new ShaderMaterial({
        vertexShader, fragmentShader,
        defines: distant ? { DISTANT: 1 } : {},
        uniforms: {
          sun: light.sun, eye: light.eye, panorama: light.panorama, sunMatrix: light.sunMatrix,
          depthMap: { value: null }, casting: { value: false },
          ...Object.fromEntries(Object.entries(assets.textures).map(([name, value]) => [name, { value }])),
        },
      });
      // The rigid terrain caster cannot read the pose texture.
      material.allowOverride = false;
      const mesh = new InstancedMesh(shape, material, animals.length);
      mesh.onBeforeRender = (_, scene) => {
        const casting = !!scene.overrideMaterial;
        material.uniforms.casting.value = casting;
        material.uniforms.depthMap.value = casting ? null : light.depthMap.value;
      };
      mesh.frustumCulled = false;
      mesh.visible = false;
      shape.setAttribute('movement', new InstancedBufferAttribute(new Float32Array(animals.length * 4), 4));
      shape.setAttribute('variety', new InstancedBufferAttribute(new Float32Array(animals.length * 4), 4));
      meshes.push(mesh);
      group.add(mesh);
    }
  }
  void prepare().catch(error => {
    if (!controller.signal.aborted) console.warn(error);
  });

  function update(eye: Vector3, seconds: number) {
    if (!loaded) return;
    shade.count = 0;
    for (const mesh of meshes) mesh.count = 0;
    for (const { foot, angle, index, down, seed, breed, heading, size } of cattle) {
      const distance = foot.distanceTo(eye);
      if (distance > 395) continue;
      const distant = distance > (phone ? 65 : 105);
      const mesh = meshes[distant ? 2 : distance < (phone ? 13 : 32) ? 0 : 1];
      const phase = seconds * (1 + 0.13 * Math.cos(seed)) + seed;
      const bearing = Math.atan2(eye.x - foot.x, eye.z - foot.z);
      const proximity = Math.hypot(car.x - foot.x, car.y - foot.z);
      const alert = Math.max(0, Math.min(1, (24 + 3 * Math.sin(seed) - proximity) / 9));
      const towards = Math.atan2(car.x - foot.x, car.y - foot.z);
      const drinking = index === 6;
      const rubbing = index === 4;
      const grazing = !down && index % 5 !== 0;
      const moment = (phase * 1.65) % 48;
      const cycle = moment < 6 ? moment : moment < 42 ? 6 + (moment - 6) * 20 / 36 : moment - 16;
      let turn = alert * 0.73 * Math.cos(towards - angle);
      let frame = grazing ? cycle : 39.5 - 7.5 * Math.cos(phase * 0.18);
      if (drinking) {
        frame = 3.61 + 0.11 * Math.sin(phase * 2);
        turn = 0;
      } else if (rubbing) {
        frame = 33 + 1.3 * Math.sin(phase * 3);
        turn = 0.26 + 0.15 * Math.cos(phase * 3);
      }
      const movement = mesh.geometry.attributes.movement;
      if (distant) {
        const view = Math.round((bearing - angle) * 8 / Math.PI + 32) % 16;
        movement.setXYZW(mesh.count, view, down ? 2 : frame > 5 && frame < 26 ? 1 : 0, 0, 0);
      } else movement.setXYZW(mesh.count, frame, phase, turn, Number(down));
      const step = down || rubbing || drinking ? 0 : alert;
      mesh.geometry.attributes.variety.setXYZW(mesh.count, breed, 1 + 0.16 * Math.sin(seed * 2), step, index === 0 ? 1 : size < 0.8 ? -1 : 0);
      const retreat = 0.35 * step;
      matrix.makeRotationY(distant ? bearing : angle)
        .scale(scale.set(size, size * (1 + 0.035 * Math.cos(seed)), size * (index === 0 ? 1.28 : 1)))
        .setPosition(foot.x + retreat * Math.cos(heading), foot.y, foot.z - retreat * Math.sin(heading));
      mesh.setMatrixAt(mesh.count++, matrix);
      if (distance < 155) {
        matrix.makeRotationY(angle).scale(scale.setScalar(size))
          .setPosition(foot.x + retreat * Math.cos(heading), foot.y + 0.043, foot.z - retreat * Math.sin(heading));
        shade.setMatrixAt(shade.count++, matrix);
      }
    }
    shade.instanceMatrix.needsUpdate = true;
    for (const mesh of meshes) {
      mesh.visible = mesh.count > 0;
      mesh.instanceMatrix.needsUpdate = true;
      mesh.geometry.attributes.movement.needsUpdate = true;
      mesh.geometry.attributes.variety.needsUpdate = true;
    }
  }
  return {
    group, update,
    dispose() {
      controller.abort();
      loaded?.dispose();
      fittings?.dispose();
      shade.dispose();
      shade.geometry.dispose();
      shade.material.dispose();
      for (const mesh of meshes) {
        mesh.dispose();
        mesh.geometry.dispose();
        mesh.material.dispose();
      }
      group.clear();
    },
  };
}
