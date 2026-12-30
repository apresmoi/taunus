import { type Tile, type Point, randomSource, scenerySurface } from '../scenery';

// A spray may stand upright at the face of a hedge or lean out from a vine.
export function spray(tile: Tile, x: number, z: number, y: number, width: number, height: number,
  turn: number, lean: number, light: number, leaf: number) {
  const along = Math.cos(turn), across = Math.sin(turn);
  const leafPoint = (edge: number, tip: number): Point => [
    x + width * edge * along - tip * lean * across,
    z + width * edge * across + tip * lean * along,
    y + height * tip,
  ];
  tile.face([leafPoint(-.5, 0), leafPoint(.5, 0), leafPoint(.5, 1), leafPoint(-.5, 1)],
    0xdad993, light, scenerySurface.LEAF, 18 + leaf % 6);
}

// The interior keeps its shape even in the distance, where a spray is
// smaller than a pixel. New growth stands above and outside the last cut.
export function hedge(tile: Tile, x: number, z: number, y: number, length: number, height: number, wild: boolean) {
  const random = randomSource(x * 19471 + z * 4629);
  const segments = Math.ceil(length / .63);
  const side = Math.sign(z);
  const top = (s: number) => y + height * (.87 + (wild ? .16 : .04) * Math.sin(2.31 * s) + .063 * Math.sin(4.7 * s));
  const radius = (s: number) => (wild ? .46 : .31) + .061 * Math.cos(6.7 * s);
  const vertex = (s: number, a: number, tip: boolean): Point =>
    [s, z + a * radius(s) * (tip ? .57 : 1), tip ? top(s) : y - .1];
  for (let i = 0; i < segments; i++) {
    const a = x - length / 2 + i * length / segments, b = a + length / segments;
    for (const d of [-1, 1]) {
      tile.face([vertex(a, d, false), vertex(b, d, false), vertex(b, d, true), vertex(a, d, true)],
        0x455122, .78, scenerySurface.SHRUB);
    }
    tile.face([vertex(a, -1, true), vertex(b, -1, true), vertex(b, 1, true), vertex(a, 1, true)],
      0x667130, 1, scenerySurface.SHRUB);
    for (let j = 0; j < (tile.phone ? 5 : 10); j++) {
      const s = a + random() * (b - a);
      const upper = j % 3 === 0;
      const offset = upper ? random() * .52 - .26 : -side * radius(s) * (.83 + random() * .46);
      const h = upper ? top(s) - .26 : y + random() * Math.max(.08, top(s) - y - .36);
      const tip = upper && wild ? .54 + .41 * random() : .46 + random() * .29;
      spray(tile, s, z + offset, h, .73 + random() * .44, tip, (random() - .5) * (upper ? 4 : 1.54),
        (random() - .52) * .54, (upper ? 1.18 : .78) + random() * .38, Math.floor(random() * 6));
    }
  }
}
