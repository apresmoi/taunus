import { Surface } from './surfaces';
import { Group, InstancedMesh, Matrix4, Vector3, type ShaderMaterial } from 'three';
import { landAt } from '../../sim/land';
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
    const seedHead = i === 1 || i === 5;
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
        Surface.BLADE,
      );
    }
    if (seedHead) {
      tuft.face([point(0.81, 0), point(0.85, 8), point(1.08, -7), point(1.17, 0)], 0xd3b775, 1, Surface.BLADE);
      if (!phone) tuft.face([point(0.74, 0), point(0.82, -6), point(0.94, -12), point(0.89, 0)], 0xbea55c, 1, Surface.BLADE);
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
  // Long runs of pasture share the tuft geometry. The fourth row of each
  // affine matrix carries the variety and distance from the centreline.
  const pasture = new InstancedMesh(meadow.geometry, material, phone ? 0 : 80 * 2 * 35);
  pasture.frustumCulled = false;
  if (!phone) group.add(pasture);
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
  // Each metre owns a fixed slice. Crossing its boundary only replaces the strip that fell behind.
  const ring = (n: number) => ((n % 80) + 80) % 80;
  function finish(pool: InstancedMesh, start: number, end: number, size: number, cells?: Int32Array) {
    const attribute = pool.instanceMatrix;
    attribute.array.fill(0, end * 16, (start + size) * 16);
    cells?.fill(-2147483648, end, start + size);
    attribute.addUpdateRange(start * 16, size * 16);
    attribute.needsUpdate = true;
  }
  let previous = Infinity;
  function update(station: number) {
    const middle = Math.floor(station) + (Number.isFinite(previous) ? length * Math.round((previous - station) / length) : 0);
    if (middle === previous) return;
    if (!phone) {
      const start = Math.floor(middle / 4) * 4 - 160;
      const old = Math.floor(previous / 4) * 4 - 160;
      for (let i = start; i < start + 320; i += 4) {
        if (i >= old && i < old + 320) continue;
        const slot = ring(i / 4) * 70;
        let count = slot;
        const local = wrap(i);
        const section = landAt(local);
        const scatter = randomSource(local * 273 + 73);
        for (const side of [-1, 1]) {
          const { field, fence } = side > 0 ? section.left : section.right;
          if (!fence || field === 'ploughed' || field === 'woods') continue;
          const maize = field === 'maize';
          for (let row = 0; row < 35; row++) {
            const offset = fence + .9 + (maize ? row * 1.12 + scatter() * .33 : (row + scatter()) ** 1.25);
            const distance = local + scatter() * 4;
            const point = position(distance, offset * side);
            const grazed = field === 'grazed' || field === 'stubble';
            const height = maize ? 2.54 + scatter() * 0.69 + 0.18 * Math.sin(distance * 0.43) : (grazed ? 0.37 : 0.88) * (0.54 + scatter() * 0.91);
            matrix
              .makeRotationY(point.heading + (maize ? scatter() * 0.16 - 0.08 : scatter() * 1.8 - 0.9))
              .scale(scale.set(1, height, 5.6 + scatter() * 2))
              .setPosition(point.x, soil(distance, offset * side) - .07, point.z);
            matrix.elements[7] = maize ? 13 : 12;
            matrix.elements[3] = wrap(distance);
            matrix.elements[11] = offset * side;
            pasture.setMatrixAt(count++, matrix);
          }
        }
        finish(pasture, slot, count, 70);
      }
    }
    const stems = phone ? 12 : 34;
    for (let i = middle - 40; i < middle + 40; i++) {
      if (Math.abs(i - previous + .5) < 40) continue;
      const slot = ring(i);
      let patch = slot * 88, blade = slot * stems;
      const local = wrap(i);
      const section = landAt(local);
      if (!section.left.fence) {
        finish(mesh, slot * stems, blade, stems, blades);
        if (!phone) finish(meadow, slot * 88, patch, 88, patches);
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
            if (verge === 'bare' && island < .57) continue;
            const wire = Math.max(0, 1 - Math.abs(offset - fence) * 0.58);
            const growth = 0.73 + 0.25 * island + 0.61 * wire;
            const track = Math.abs(offset - fence - 1.6 - 0.51 * Math.sin(distance * 0.22));
            const edge = offset - shoulder + .52 + 0.26 * island;
            const height = vigour * (0.46 + scatter()) * growth * Math.min(1, edge * 0.84, track * 2);
            if (height < 0.11) continue;
            const flat = pressed.has(cell(distance, left));
            matrix
              .makeRotationY(scatter() * Math.PI)
              .scale(scale.set(1, flat ? 0.14 * height : height, 0.62 + scatter() * 0.68))
              .setPosition(point.x, soil(distance, left) - 0.043, point.z);
            matrix.elements[3] = wrap(distance);
            matrix.elements[11] = offset * side;
            matrix.elements[7] = island > 0.84 && scatter() < 0.32 ? 8 + Math.floor(scatter() * 3) : Math.floor(scatter() * 8);
            patches[patch] = cell(distance, left);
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
          const flat = pressed.has(cell(distance, left));
          matrix
            .makeRotationY(seed() * 6.28)
            .scale(scale.set(1, flat ? 0.14 * height : height, flat ? 1.74 : 1))
            .setPosition(point.x, soil(distance, left) - 0.036, point.z);
          blades[blade] = cell(distance, left);
          mesh.setMatrixAt(blade++, matrix);
        }
      finish(mesh, slot * stems, blade, stems, blades);
      if (!phone) finish(meadow, slot * 88, patch, 88, patches);
    }
    previous = middle;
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
      pasture.dispose();
      mesh.dispose();
      geometry.dispose();
    },
  };
}
