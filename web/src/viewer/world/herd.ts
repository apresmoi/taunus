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
import { along, position, profile } from '../../sim/road';
import { cattleAngle, type Obstacle } from '../../sim/scenery';
import { nameOf } from '../../sim/wreck';
import type { Damage } from './damage';
import { fit, skeletons } from './cattle/joints';
import { contactShadow, pasture } from './cattle/pasture';
import { loadCattle } from './cattle/load';
import { fragmentShader, vertexShader } from './cattle/shaders';

export interface Animal {
  station: number;
  left: number;
  index: number;
  size: number;
}

// Sizes, temperaments and reaction distances are estimates. Positions and resting poses
// must agree with the collision boxes in scenery.ts.
export function herd(animals: Animal[], phone: boolean, damage: Damage) {
  const group = new Group();
  const controller = new AbortController();
  const meshes: InstancedMesh<BufferGeometry, ShaderMaterial>[] = [];
  const capacity = animals.length + 1;
  const bones = skeletons(capacity);
  const shade = contactShadow(capacity);
  group.add(shade);
  const matrix = new Matrix4();
  const scale = new Vector3();
  const cattle = animals.map(({ station, left, index, size }) => {
    const { x, z, heading } = position(station, left);
    const foot = new Vector3(x, profile(station, left) - 0.025, z);
    const angle = heading - Math.PI / 2 + cattleAngle(index);
    const down = index % 7 === 2;
    const seed = station * 3.7;
    // Black Angus, careta, red Angus, Hereford, pied red and Holando.
    const breed = station > 1000 && index % 4 === 1 ? 5 : [0, 3, 1, 2, 0, 4, 3][index % 7];
    return { name: nameOf('cow', station, left), foot, angle, index, down, seed, breed, heading, size };
  });
  let crossing = 0;
  function stage(thing?: Obstacle) {
    crossing = 1.6;
    cattle.length = animals.length;
    if (!thing) return;
    const { name, x, z, bottom, sine, cosine } = thing;
    const angle = Math.atan2(-cosine, sine);
    cattle.push({ name, foot: new Vector3(x, bottom, z), angle, heading: angle, index: 5, down: false, seed: 17, breed: 3, size: 1 });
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
          bones: { value: bones.texture },
          sun: light.sun, eye: light.eye, panorama: light.panorama, sunMatrix: light.sunMatrix,
          depthMap: { value: null }, casting: { value: false },
          ...Object.fromEntries(Object.entries(assets.textures).map(([name, value]) => [name, { value }])),
        },
      });
      // The rigid terrain caster cannot read the pose texture.
      material.allowOverride = false;
      if (!distant) {
        fit(shape);
        shape.setAttribute('body', new InstancedBufferAttribute(new Float32Array(capacity * 4), 4));
      }
      const mesh = new InstancedMesh(shape, material, capacity);
      mesh.onBeforeRender = (_, scene) => {
        const casting = !!scene.overrideMaterial;
        material.uniforms.casting.value = casting;
        material.uniforms.depthMap.value = casting ? null : light.depthMap.value;
      };
      mesh.frustumCulled = false;
      mesh.visible = false;
      shape.setAttribute('movement', new InstancedBufferAttribute(new Float32Array(capacity * 4), 4));
      shape.setAttribute('variety', new InstancedBufferAttribute(new Float32Array(capacity * 4), 4));
      meshes.push(mesh);
      group.add(mesh);
    }
  }
  const ready = prepare().catch(error => {
    if (!controller.signal.aborted) console.warn(error);
  });

  function update(eye: Vector3, seconds: number) {
    if (!loaded) return;
    shade.count = 0;
    for (const mesh of meshes) mesh.count = 0;
    for (let row = 0; row < cattle.length; row++) {
      const { name, foot, angle, index, down, seed, breed, heading, size } = cattle[row];
      const hit = damage.hits.get(name);
      const rump = hit && damage.places.get(name + '#0');
      const elapsed = hit ? Math.max(0, damage.time - hit.time) : 0;
      const settle = Math.min(1, elapsed / (down ? 0.16 : 0.085));
      const trial = row === animals.length;
      const centre = rump ? new Vector3().fromArray(rump) : foot;
      const distance = centre.distanceTo(eye);
      if (distance > 395) continue;
      const distant = !rump && distance > (phone ? 65 : 105);
      const mesh = meshes[distant ? 2 : distance < (phone ? 13 : 32) ? 0 : 1];
      const phase = (trial ? damage.time : seconds) * (1 + 0.13 * Math.cos(seed)) + seed;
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
      if (trial) {
        frame = 3.6 * (1 - alert);
        turn = -0.62 * alert;
      } else if (drinking) {
        frame = 3.61 + 0.11 * Math.sin(phase * 2);
        turn = 0;
      } else if (rubbing) {
        frame = 33 + 1.3 * Math.sin(phase * 3);
        turn = 0.26 + 0.15 * Math.cos(phase * 3);
      }
      // Stop at the collision body's stance, without backing up when the car passes by.
      if (trial) crossing = Math.min(crossing, Math.max(0, (proximity - 4) * 0.048));
      const movement = mesh.geometry.attributes.movement;
      if (distant) {
        const view = Math.round((bearing - angle) * 8 / Math.PI + 32) % 16;
        movement.setXYZW(mesh.count, view, down ? 2 : frame > 5 && frame < 26 ? 1 : 0, 0, 0);
      } else movement.setXYZW(mesh.count, frame, phase, turn, trial ? -crossing : Number(down));
      const step = trial || down || rubbing || drinking ? 0 : alert;
      mesh.geometry.attributes.variety.setXYZW(mesh.count, breed, 1 + 0.16 * Math.sin(seed * 2), step, index === 0 ? 1 : size < 0.8 ? -1 : 0);
      const retreat = trial ? -crossing : 0.35 * step;
      const dx = retreat * Math.cos(heading), dz = -retreat * Math.sin(heading);
      const body = mesh.geometry.attributes.body;
      const ground = rump ? along(centre.x, centre.z).y : foot.y + 0.025;
      if (rump) {
        if (centre.y - ground < size * 0.45 && elapsed > 0.14) damage.land(hit, centre);
        bones.set(row, name, size, centre, damage.places);
        body.setXYZW(mesh.count, row + 1, settle, size, ground - centre.y);
        matrix.makeTranslation(centre.x + dx * (1 - settle), centre.y, centre.z + dz * (1 - settle));
      } else {
        body?.setXYZW(mesh.count, 0, 0, 0, 0);
        matrix.makeRotationY(distant ? bearing : angle)
          .scale(scale.set(size, size * (trial ? 1 : 1 + 0.035 * Math.cos(seed)), size * (index === 0 ? 1.28 : 1)))
          .setPosition(foot.x + dx, foot.y, foot.z + dz);
      }
      mesh.setMatrixAt(mesh.count++, matrix);
      if (distance < 155 && (!rump || centre.y - ground < size * 1.22)) {
        const chest = rump && damage.places.get(name + '#2');
        const direction = chest ? Math.atan2(centre.z - chest[2], chest[0] - centre.x) : angle;
        matrix.makeRotationY(direction).scale(scale.setScalar(size))
          .setPosition(centre.x + (rump ? 0 : dx), ground + 0.018, centre.z + (rump ? 0 : dz));
        shade.setMatrixAt(shade.count++, matrix);
      }
    }
    shade.instanceMatrix.needsUpdate = true;
    for (const mesh of meshes) {
      mesh.visible = mesh.count > 0;
      mesh.instanceMatrix.needsUpdate = true;
      mesh.geometry.attributes.movement.needsUpdate = true;
      mesh.geometry.attributes.variety.needsUpdate = true;
      if (mesh.geometry.attributes.body) mesh.geometry.attributes.body.needsUpdate = true;
    }
  }
  return {
    group, update, stage, ready,
    dispose() {
      controller.abort();
      bones.texture.dispose();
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
