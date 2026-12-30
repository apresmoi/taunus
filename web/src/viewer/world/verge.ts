import { Surface } from './surfaces';
import { Group, InstancedMesh, Matrix4, Vector3, type ShaderMaterial } from 'three';
import { burnt, landAt } from '../../sim/land';
import { wrap } from '../../sim/land/alignment';
import { length, position } from '../../sim/road';
import { soil, Tile, type Point } from './tile';
import { randomSource } from './light';

// Estimated widths in metres. A tuft shares one transform but each stem bends separately.
export function verge(phone: boolean, shade: CanvasRenderingContext2D, material: ShaderMaterial) {
  const tuft = new Tile(0, phone, shade, true);
  const random = randomSource(584);
  for (let i = 0; i < (phone ? 6 : 12); i++) {
    const x = random() * 0.19,
      z = random() * 0.16;
    const lean = random() * 0.26 - 0.13,
      drift = random() * 0.28 - 0.14;
    const seedHead = i === 1 ? 1 : i === 5 ? 2 : 0;
    const height = (seedHead ? 0.44 : 0.19) + random() * 0.22;
    const width = 0.003 + random() * 0.005;
    const point = (step: number, side: number): Point => [
      30 + x + lean * step * step + side * width * (1 - step),
      z + drift * step * step + side * 0.003 * (1 - step),
      height * step * (seedHead ? 1 : 1 - 0.29 * step ** 3),
    ];
    const segments = phone ? 2 : 3;
    for (let j = 0; j < segments; j++) {
      const lower = j / segments,
        upper = (j + 1) / segments;
      tuft.face(
        [point(lower, 0), point(lower, 1), point(upper, 1), point(upper, 0)],
        [0x546038, 0x858440, 0xc9b57d, 0x72743d][i % 4],
        0.52 + (j * 0.58) / (segments - 1),
        Surface.BLADE, seedHead,
      );
    }
    if (seedHead) {
      // Small paired spikelets on a fine arching stem, with the awns extending past them.
      for (let j = 0; j < (phone ? 2 : 5); j++) {
        const start = .72 + .053 * j;
        const side = j % 2 ? 1 : -1;
        const tip = point(start + .061, 0);
        tip[0] += side * .009;
        const grain = point(start + .031, 0);
        grain[0] += side * .008;
        const inner = point(start + .048, 0);
        inner[0] += side * .004;
        const awn: Point = [tip[0] + side * .008, tip[1], tip[2] + .031];
        tuft.face([point(start, 0), grain, tip, inner], j % 2 ? 0xb69a59 : 0xd3b775, .93, Surface.BLADE, seedHead);
        if (!phone) tuft.face([inner, tip, awn, awn], 0xd6b878, .86, Surface.BLADE, seedHead);
      }
    }
  }
  const geometry = tuft.geometry().translate(0, 0, -30);
  const group = new Group();
  const mesh = new InstancedMesh(geometry, material, 80 * (phone ? 12 : 34));
  mesh.frustumCulled = false;
  group.add(mesh);
  // A broader stand of short stems fills the spaces between individual blades.
  const stand = new Tile(0, phone, shade, true);
  stand.card(30, 0, 0, 0.94, 0.49, 0, 0);
  const meadow = new InstancedMesh(stand.geometry().translate(0, 0, -30), material, phone ? 0 : 80 * 2 * 44);
  meadow.frustumCulled = false;
  if (!phone) group.add(meadow);
  // The fourth row of each affine matrix carries the station, the variety and the distance from the centreline.
  const matrix = new Matrix4(),
    scale = new Vector3();
  // Each metre owns a fixed slice. Crossing its boundary only replaces the strip that fell behind.
  const ring = (n: number) => ((n % 80) + 80) % 80;
  function finish(pool: InstancedMesh, start: number, end: number, size: number) {
    const attribute = pool.instanceMatrix;
    attribute.array.fill(0, end * 16, (start + size) * 16);
    attribute.addUpdateRange(start * 16, size * 16);
    attribute.needsUpdate = true;
  }
  let previous = Infinity;
  function update(station: number) {
    const middle = Math.floor(station) + (Number.isFinite(previous) ? length * Math.round((previous - station) / length) : 0);
    if (middle === previous) return;
    const stems = phone ? 12 : 34;
    for (let i = middle - 40; i < middle + 40; i++) {
      if (Math.abs(i - previous + .5) < 40) continue;
      const slot = ring(i);
      let patch = slot * 88, blade = slot * stems;
      const local = wrap(i);
      const section = landAt(local);
      if (!section.left.fence) {
        finish(mesh, slot * stems, blade, stems);
        if (!phone) finish(meadow, slot * 88, patch, 88);
        continue;
      }
      const seed = randomSource(local * 771);
      if (!phone) {
        const scatter = randomSource(local * 173 + 411);
        for (const side of [-1, 1]) {
          const { shoulder, fence, verge } = side > 0 ? section.left : section.right;
          const vigour = verge === 'bare' ? .18 : verge === 'mown' || verge === 'grazed' ? .42 : verge === 'weeds' ? 1.36 : 1;
          for (let j = 0; j < 44; j++) {
            const distance = local + scatter();
            const offset = shoulder - .57 + scatter() ** 1.29 * (fence - shoulder + 2);
            const left = side * offset;
            const point = position(distance, left);
            const island = Math.sin(distance * 0.41 + left) + Math.cos(distance * 0.17 - left * 0.67);
            if (verge === 'bare' && (island < .86 || (distance > burnt[0] && distance < burnt[1] && side < 0))) continue;
            const wire = Math.max(0, 1 - Math.abs(offset - fence) * 0.58);
            const growth = 0.73 + 0.25 * island + 0.61 * wire;
            const track = Math.abs(offset - fence - 1.6 - 0.51 * Math.sin(distance * 0.22));
            const edge = offset - shoulder + .52 + 0.26 * island;
            const height = vigour * (0.46 + scatter()) * growth * Math.min(1, edge * 0.84, track * 2);
            if (height < 0.11) continue;
            // What the cattle keep short is a smaller plant, not a flattened one.
            const width = Math.min(1, .24 + 1.35 * height);
            matrix
              .makeRotationY(scatter() * Math.PI)
              .scale(scale.set(width, height, (0.62 + scatter() * 0.68) * width))
              .setPosition(point.x, soil(distance, left) - 0.043, point.z);
            matrix.elements[3] = wrap(distance);
            matrix.elements[11] = offset * side;
            // The two broadleaf scans in cells 8 and 9 were photographed from above.
            matrix.elements[7] = island > .84 && scatter() < .32 ? 10 : Math.floor(scatter() * 8);
            meadow.setMatrixAt(patch++, matrix);
          }
        }
      }
      for (const side of [-1, 1])
        for (let j = 0; j < (phone ? 6 : 17); j++) {
          const { shoulder, verge } = side > 0 ? section.left : section.right;
          if (verge === 'bare' || verge === 'mown') continue;
          const distance = local + seed(),
            left = side * (shoulder - .32 + seed() ** .8 * 3.8);
          const point = position(distance, left);
          const height = (0.47 + seed() ** 2 * 0.98) * Math.min(1, (Math.abs(left) - shoulder + .35) * 1.4);
          matrix
            .makeRotationY(seed() * 6.28)
            .scale(scale.set(1, height, 1))
            .setPosition(point.x, soil(distance, left) - 0.036, point.z);
          mesh.setMatrixAt(blade++, matrix);
        }
      finish(mesh, slot * stems, blade, stems);
      if (!phone) finish(meadow, slot * 88, patch, 88);
    }
    previous = middle;
  }
  return {
    group,
    update,
    dispose() {
      meadow.geometry.dispose();
      meadow.dispose();
      mesh.dispose();
      geometry.dispose();
    },
  };
}
