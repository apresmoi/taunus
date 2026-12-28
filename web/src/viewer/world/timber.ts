import { position } from '../../sim/road';
import { randomSource } from '../../sim/scenery';
import { Surface } from './surfaces';
import type { Point, Tile } from './tile';

// Estimated sizes in metres. Hardware belongs to the same breakable part as its support.
export function timber(tile: Tile, station: number, left: number, base: number, width: number, height: number) {
  const random = randomSource(157 + station * 837 + left * 41);
  const pole = height > 5;
  const count = pole ? 10 : 6;
  const lean = pole ? 0 : (random() - 0.5) * 0.12;
  const turn = random() * 6.28;
  const length = height + (pole ? 0 : (random() - 0.5) * 0.16);
  const lower: Point[] = [],
    upper: Point[] = [];
  const tint = pole ? 0x87664d : random() > 0.5 ? 0x897866 : 0x736254;
  for (let i = 0; i < count; i++) {
    const angle = turn + (i * 2 * Math.PI) / count;
    const radius = width * (pole ? 0.55 : 0.46 + random() * 0.21);
    const x = radius * Math.sin(angle),
      z = radius * Math.cos(angle);
    lower.push([station + x, left + z, base]);
    upper.push([station + lean + x * 0.84, left + z * 0.84, base + length - (pole ? 0 : random() * 0.058)]);
  }
  const heading = position(station).heading;
  for (let i = 0; i < count; i++) {
    const next = (i + 1) % count;
    const angle = turn + ((i + 0.5) * 2 * Math.PI) / count - heading;
    tile.face(
      [lower[i], lower[next], upper[next], upper[i]],
      tint,
      0.8 - 0.32 * Math.cos(angle + 0.71),
      Surface.TIMBER,
    );
    tile.face([upper[i], upper[next], [station + lean, left, base + length], upper[i]], tint, 1.1);
  }
  if (pole) {
    for (const side of [-1, 1])
      tile.beam([station, left, base + 7.83], [station, left + side * 0.92, base + 8.61], 0.053, 0x554f48);
    tile.box(station, left + 0.119, base + 1.77, 0.115, 0.022, 0.19, 0xbbb9a7);
    for (const rise of [1.81, 1.9]) tile.box(station, left + 0.132, base + rise, 0.076, 0.009, 0.016, 0x363937);
  } else {
    for (const rise of [0.28, 0.6, 0.89, 1.16]) {
      const x = station + (lean * rise) / length;
      tile.beam(
        [x - 0.03, left, base + rise],
        [x, left - Math.sign(left) * 0.081, base + rise + 0.015],
        0.012,
        0xb0a595,
      );
    }
  }
}

export const wood = `
void timber() {
  vec2 grainAt = vec2(station + left * .83, place.y);
  float split = noiseAt(grainAt * vec2(36., .86));
  float fibres = noiseAt(grainAt * vec2(142., 3.) + split * .5);
  color *= .63 + .46 * fibres + .26 * split;
  color *= 1. - .48 * smoothstep(.77, .86, split + .09 * fibres);
  color += .063 * grit.r;
}
`;
