import { Group, InstancedMesh, Matrix4, Vector3, type ShaderMaterial } from 'three';
import { position, profile } from '../../sim/road';
import { Tile, type Point } from './tile';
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
    for (let j = 0; j < 3; j++) {
      const lower = j / 3,
        upper = (j + 1) / 3;
      tuft.face(
        [point(lower, 0), point(lower, 1), point(upper, 1), point(upper, 0)],
        [0x737331, 0xa09743, 0xd5b976, 0x888033][i % 4],
        0.52 + j * 0.29,
        8,
      );
    }
    if (i === 1) tuft.face([point(0.83, 0), point(0.83, 4), point(1.14, -3), point(1.14, 0)], 0xd3b775, 1, 8);
  }
  const geometry = tuft.geometry().translate(0, 0, -30);
  const group = new Group();
  const mesh = new InstancedMesh(geometry, material, phone ? 1300 : 3600);
  mesh.frustumCulled = false;
  group.add(mesh);
  const matrix = new Matrix4(),
    scale = new Vector3();
  // Quarter-metre patches in the verge. Reapply the remembered wheel paths as the tuft pool travels.
  const pressed = new Set<number>();
  const cell = (station: number, left: number) => Math.round(station * 4) * 128 + Math.round(left * 4);
  let previous = Infinity;
  function update(station: number) {
    const middle = Math.floor(station / 5) * 5;
    if (middle === previous) return;
    previous = middle;
    mesh.count = 0;
    for (let i = middle - 40; i < middle + 40; i++) {
      const local = (i + 6000) % 6000;
      if ((local >= 4000 && local < 4300) || (local >= 3550 && local < 3600)) continue;
      const seed = randomSource(local * 771);
      for (const side of [-1, 1])
        for (let j = 0; j < (phone ? 6 : 17); j++) {
          const distance = local + seed(),
            left = side * (4.97 + seed() ** 0.8 * 3.8);
          const point = position(distance, left);
          const height = (0.5 + seed() ** 2 * 1.28) * Math.min(1, (Math.abs(left) - 4.9) * 1.4);
          const flat = pressed.has(cell(distance, left));
          matrix
            .makeRotationY(seed() * 6.28)
            .scale(scale.set(1, flat ? .14 * height : height, flat ? 1.74 : 1))
            .setPosition(point.x, profile(distance, left) - 0.024, point.z);
          mesh.setMatrixAt(mesh.count++, matrix);
        }
    }
    mesh.instanceMatrix.needsUpdate = true;
  }
  return {
    group,
    update,
    press(station: number, left: number) {
      if (Math.abs(left) < 9) pressed.add(cell(station, left));
    },
    reset() {
      pressed.clear();
      previous = Infinity;
    },
    dispose() {
      mesh.dispose();
      geometry.dispose();
    },
  };
}
