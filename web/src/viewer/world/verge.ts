import { Surface } from './surfaces';
import { Group, InstancedMesh, Matrix4, Vector3, type ShaderMaterial } from 'three';
import { position } from '../../sim/road';
import { soil, Tile, type Point } from './tile';
import { randomSource } from './light';

// Estimated widths in metres. A tuft shares one transform but each stem bends separately.
export function verge(phone: boolean, shade: CanvasRenderingContext2D, material: ShaderMaterial) {
  const tuft = new Tile(0, phone, shade);
  const random = randomSource(584);
  for (let i = 0; i < (phone ? 6 : 12); i++) {
    const x = random() * 0.19,
      z = random() * 0.16;
    const lean = random() * 0.26 - 0.13,
      drift = random() * 0.28 - 0.14;
    const height = 0.12 + random() * 0.26;
    const width = 0.003 + random() * 0.005;
    const point = (step: number, side: number): Point => [
      30 + x + lean * step * step + side * width * (1 - step),
      z + drift * step * step + side * 0.003 * (1 - step),
      height * step,
    ];
    const segments = phone ? 2 : 3;
    for (let j = 0; j < segments; j++) {
      const lower = j / segments,
        upper = (j + 1) / segments;
      tuft.face(
        [point(lower, 0), point(lower, 1), point(upper, 1), point(upper, 0)],
        [0x737331, 0xa09743, 0xd5b976, 0x888033][i % 4],
        0.52 + (j * 0.58) / (segments - 1),
        Surface.BLADE,
      );
    }
    if (i === 1)
      tuft.face([point(0.83, 0), point(0.83, 4), point(1.14, -3), point(1.14, 0)], 0xd3b775, 1, Surface.BLADE);
  }
  const geometry = tuft.geometry().translate(0, 0, -30);
  const group = new Group();
  const mesh = new InstancedMesh(geometry, material, phone ? 1300 : 3600);
  mesh.frustumCulled = false;
  group.add(mesh);
  // A broader stand of short stems fills the spaces between individual blades.
  const stand = new Tile(0, phone, shade);
  stand.card(30, 0, 0, 1.12, 0.45, 0, 0);
  const meadow = new InstancedMesh(stand.geometry().translate(0, 0, -30), material, phone ? 0 : 80 * 2 * 52);
  meadow.frustumCulled = false;
  if (!phone) group.add(meadow);
  const matrix = new Matrix4(),
    scale = new Vector3();
  // Quarter-metre patches in the verge. Reapply the remembered wheel paths as the tuft pool travels.
  const pressed = new Set<number>();
  const cell = (station: number, left: number) => Math.round(station * 4) * 256 + Math.round(left * 4);
  // Keep an index for the moving pool so a tyre only rewrites the stems it touches.
  const blades = new Int32Array(mesh.instanceMatrix.count);
  const patches = new Int32Array(meadow.instanceMatrix.count);
  function flatten(pool: InstancedMesh, cells: Int32Array, track: number) {
    for (let i = 0; i < pool.count; i++) {
      if (cells[i] !== track) continue;
      pool.getMatrixAt(i, matrix);
      matrix.scale(scale.set(1, 0.14, pool === mesh ? 1.74 : 1));
      pool.setMatrixAt(i, matrix);
      pool.instanceMatrix.addUpdateRange(i * 16, 16);
      pool.instanceMatrix.needsUpdate = true;
    }
  }
  let previous = Infinity;
  function update(station: number) {
    const middle = Math.floor(station / 5) * 5;
    if (middle === previous) return;
    previous = middle;
    mesh.count = meadow.count = 0;
    for (let i = middle - 40; i < middle + 40; i++) {
      const local = (i + 6000) % 6000;
      if ((local >= 4000 && local < 4300) || (local >= 3550 && local < 3600)) continue;
      const seed = randomSource(local * 771);
      if (!phone) {
        const scatter = randomSource(local * 173 + 411);
        for (const side of [-1, 1]) {
          for (let j = 0; j < 52; j++) {
            const distance = local + scatter();
            const offset = 5.1 + scatter() ** 1.65 * 21;
            const left = side * offset;
            const point = position(distance, left);
            const growth = 0.82 + 0.27 * Math.sin(distance * 0.41 + left) + 0.23 * Math.cos(distance * 0.17 - left);
            const track = Math.abs(offset - 14.6 - 0.51 * Math.sin(distance * 0.22));
            const height = (0.54 + scatter()) * growth * Math.min(1, (offset - 5) * 1.6, track * 2);
            const flat = pressed.has(cell(distance, left));
            matrix
              .makeRotationY(scatter() * Math.PI)
              .scale(scale.set(1, flat ? 0.14 * height : height, 1))
              .setPosition(point.x, soil(distance, left) - 0.043, point.z);
            patches[meadow.count] = cell(distance, left);
            meadow.setMatrixAt(meadow.count++, matrix);
          }
        }
      }
      for (const side of [-1, 1])
        for (let j = 0; j < (phone ? 6 : 17); j++) {
          const distance = local + seed(),
            left = side * (4.97 + seed() ** 0.8 * 3.8);
          const point = position(distance, left);
          const height = (0.5 + seed() ** 2 * 1.28) * Math.min(1, (Math.abs(left) - 4.9) * 1.4);
          const flat = pressed.has(cell(distance, left));
          matrix
            .makeRotationY(seed() * 6.28)
            .scale(scale.set(1, flat ? 0.14 * height : height, flat ? 1.74 : 1))
            .setPosition(point.x, soil(distance, left) - 0.036, point.z);
          blades[mesh.count] = cell(distance, left);
          mesh.setMatrixAt(mesh.count++, matrix);
        }
    }
    mesh.instanceMatrix.clearUpdateRanges();
    meadow.instanceMatrix.clearUpdateRanges();
    mesh.instanceMatrix.needsUpdate = true;
    meadow.instanceMatrix.needsUpdate = true;
  }
  return {
    group,
    update,
    press(station: number, left: number) {
      const track = cell(station, left);
      if (Math.abs(left) < (phone ? 9 : 27) && !pressed.has(track)) {
        pressed.add(track);
        flatten(mesh, blades, track);
        flatten(meadow, patches, track);
      }
    },
    reset() {
      pressed.clear();
      previous = Infinity;
    },
    dispose() {
      meadow.geometry.dispose();
      meadow.dispose();
      mesh.dispose();
      geometry.dispose();
    },
  };
}
