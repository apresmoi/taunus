import { fallen } from './fallen';
import type { Damage } from './damage';
import { treeSpread, type Obstacle } from '../../sim/scenery';
import { Surface } from './surfaces';
import { Group, InstancedMesh, Matrix3, Matrix4, Sphere, Vector3 } from 'three';
import { crown } from './plants';
import { Tile } from './tile';
import type { lighting } from './light';
import { refineTrees } from './files';

const WIDEST = 1.7; // of the lenses with which one drives

export async function forest(
  light: ReturnType<typeof lighting>,
  phone: boolean,
  shade: CanvasRenderingContext2D,
  trees: Tile['trees'],
  pause: () => Promise<void>,
  stems: DataView,
  signal: AbortSignal,
  damage: Damage,
) {
  const group = new Group();
  group.name = 'Road trees';
  const stands: { individuals: Tile['trees']; levels: InstancedMesh[] }[] = [];
  // All distant trees share one draw, including in the car's reflections.
  const flat = new Tile(0, phone, shade, true);
  flat.face(
    [
      [30, -5, 0],
      [30, 5, 0],
      [30, 5, 10],
      [30, -5, 10],
    ],
    0xffffff,
    1,
    Surface.PORTRAIT,
  );
  const far = flat.geometry().translate(0, 0, -30);
  const uv = far.getAttribute('uv');
  for (let i = 0; i < 4; i++) uv.setXY(i, Number(i === 1 || i === 2) / 16, Number(i > 1) / 14);
  const distant = new InstancedMesh(far, light.material, trees.length + 1);
  // A street wall can reject a whole crown before its alpha is sampled.
  distant.renderOrder = 12;
  distant.frustumCulled = false;
  group.add(distant);
  let offset = 32 * 4;
  for (let i = 0; i < 14; i++) {
    const length = stems.getUint32(offset, true);
    const data = new DataView(stems.buffer, offset + 4, length);
    offset += 4 + length;
    const near = crown(data, stems, i, false, phone);
    await pause();
    const middle = crown(data, stems, i, true, phone);
    const individuals = trees.filter((tree) => tree.variety === i);
    const levels = [near, middle].map((geometry) => {
      const mesh = new InstancedMesh(geometry, light.material, individuals.length + 1);
      mesh.renderOrder = 10;
      mesh.boundingSphere = new Sphere();
      geometry.computeBoundingSphere();
      group.add(mesh);
      return mesh;
    });
    stands.push({ individuals, levels });
    await pause();
  }
  const matrix = new Matrix4(),
    scale = new Vector3();
  const bounds = new Sphere(), linear = new Matrix3(), translation = new Vector3();
  const loading = new AbortController();
  let refine = !phone;
  /** `view` is where the camera stands and how it is turned, and `lens` 1 / tan(half the angle of the picture). */
  function update({ elements: view }: Matrix4, lens: number) {
    // Through a long lens a far tree is as large as a near one, and there are few of them in the picture.
    const closer = Math.max(1, lens / WIDEST);
    if (refine && !signal.aborted) {
      refine = false;
      void refineTrees([light.uniforms.bluegum.value, light.uniforms.portraits.value], loading.signal);
    }
    distant.count = 0;
    for (const { individuals, levels } of stands) {
      for (const mesh of levels) {
        mesh.count = 0;
        mesh.boundingSphere!.makeEmpty();
      }
      for (const tree of individuals) {
        const x = view[12] - tree.x,
          z = view[14] - tree.z;
        const square = x * x + z * z;
        if (square > (phone ? 460 * 460 : 950 * 950)) continue;
        const distance = Math.sqrt(square);
        // Small shrubs occupy fewer pixels than the avenue at the same distance.
        const isInView = Math.abs(view[0] * x + view[2] * z) < (view[8] * x + view[10] * z) / lens + tree.height / 2;
        const hit = tree.name && damage.hits.has(tree.name);
        const range = hit ? Math.min(distance, 70) : distance / Math.min(1, Math.max(.52, tree.height / 7)) / (isInView ? closer : 1);
        // Beyond the first garden the crown is mostly hidden by the roofs. Keep
        // real branches on fallen trees and those close enough to shade the road.
        const town = tree.town && !hit;
        const near = town ? (phone ? 9 : 14) : phone ? 23 : 35,
          far = town ? (phone ? 29 : 41) : phone ? 80 : 90;
        const distanceToChange = range < near + 5 ? range - near : (range - far) * 0.44;
        const level = range < near + 5 ? 0 : 1;
        const fade = Math.min(1, Math.max(0, 0.5 + distanceToChange / 10));
        const width = tree.height / 10;
        for (let i = 0; i < 2; i++) {
          // The next level comes in before the last one goes, or one would see the sky through both of them.
          const share = Math.min(1, 2 * (i ? fade : 1 - fade));
          if (!share) continue;
          const portrait = level + i === 2;
          const mesh = portrait ? distant : levels[level + i];
          const mirrored = tree.angle > Math.PI;
          const bearing = portrait ? Math.atan2(x, z) : 0;
          // The reflection plane contains the vertical and the fixed sun direction.
          const turn = mirrored ? 2 * Math.atan2(-.67, .025) : 0;
          const sign = mirrored ? -1 : 1;
          matrix.makeRotationY(portrait ? bearing : turn);
          const span = portrait ? width * (tree.variety < 3 ? 2.4 : 1.8) : width;
          const spread = treeSpread(tree.angle);
          matrix.scale(scale.set(sign * span * spread, span, span * spread)).setPosition(tree.x, tree.y + 5 * (width - span), tree.z);
          const lean = .061 * Math.sin(tree.angle * 3);
          matrix.elements[4] = lean * span;
          matrix.elements[12] -= 5 * lean * (span - width);
          if (hit) fallen(matrix, tree, damage);
          // Compute bounds before filling the last row with shader data.
          if (!portrait) {
            bounds.copy(mesh.geometry.boundingSphere!);
            // Only the first three rows are affine once the tree has broken.
            bounds.center.applyMatrix3(linear.setFromMatrix4(matrix)).add(translation.setFromMatrixPosition(matrix));
            bounds.radius *= span * Math.max(1, spread) + Math.abs(lean * span * 5);
            mesh.boundingSphere!.union(bounds);
          }
          matrix.elements[3] = share === 1 ? 0 : share;
          if (portrait) {
            matrix.elements[7] = 32 + sign * (bearing - turn) * (8 / Math.PI);
            matrix.elements[11] = tree.variety;
          }
          mesh.setMatrixAt(mesh.count++, matrix);
        }
      }
      levels.forEach(send);
    }
    send(distant);
  }
  /** The graphics card only gets the trees that are to be seen, which are few of the thousands along the road. */
  function send(mesh: InstancedMesh) {
    const { count, instanceMatrix } = mesh;
    mesh.visible = count > 0;
    if (!count) return;
    instanceMatrix.clearUpdateRanges();
    instanceMatrix.addUpdateRange(0, count * 16);
    instanceMatrix.needsUpdate = true;
  }
  function dispose() {
    loading.abort();
    far.dispose();
    distant.dispose();
    for (const { levels } of stands)
      for (const mesh of levels) {
        mesh.geometry.dispose();
        mesh.dispose();
      }
  }
  function stage(thing?: Obstacle) {
    const variety = 6;
    const { individuals } = stands[variety];
    if (individuals.at(-1)?.name === 'tree/trial') individuals.pop();
    if (thing) {
      const { name, x, z, bottom, top } = thing;
      individuals.push({ name, x, y: bottom, z, height: top - bottom, variety, angle: 0 });
    }
  }
  return { group, update, dispose, stage };
}
