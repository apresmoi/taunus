import { landAt } from '../land';
import { profile } from '../road';
import type { Point, Tile } from '../scenery';

// Seed heads stand above the low meadow. Keep these in the same breakable group as the tussock.
export function flowers(tile: Tile, station: number, left: number) {
  if (tile.phone) return;
  const land = landAt(station);
  const margin = left > 0 ? land.left : land.right;
  if (margin.verge === 'mown' || margin.verge === 'grazed') return;
  const reed = land.damp > .56;
  const thistle = !reed && Math.sin(station / 49) > .51;
  const flowering = !reed && (margin.verge === 'weeds' || thistle);
  const random = tile.random;
  const count = reed ? 24 : flowering ? 11 : 6;
  for (let i = 0; i < count; i++) {
    const x = station + random() * 1.9;
    const d = (reed && margin.ditch ? Math.sign(left) * margin.ditch : left) + random() * 1.4 - .7;
    const y = profile(x, d) - .047;
    const h = (reed ? 1.85 : flowering ? 1.28 : .96) * (.71 + random() * .48);
    const lean = random() * .34 - .11;
    const point = (k: number, sideways = 0, back = 0): Point => [x + lean * k * k + sideways, d + back, y + k * h];
    tile.beam(point(0), point(1), reed ? .032 : .017, reed ? 0x565735 : 0x898048);
    if (!flowering) {
      tile.beam(point(.89), point(1.13), reed ? .062 : .033, reed ? 0x75462b : 0xd6b574);
      tile.face([point(.16), point(.63, .04), point(.86, .24), point(.59, .11)], reed ? 0x6a7833 : 0xb4a460);
      continue;
    }
    const heads = thistle ? 1 : 3;
    for (let j = 0; j < heads; j++) {
      const delta = (j - (heads - 1) / 2) * .126;
      const top = 1 - Math.abs(delta);
      if (delta) tile.beam(point(.64), point(top, delta), .012, 0x858641);
      const color = thistle ? 0x995981 : random() > .6 ? 0xe3c351 : 0xd7b12e;
      for (const turn of [0, 1]) {
        const bud = (a: number, b: number) => point(top + b * .035, delta + turn * a * .045, (1 - turn) * a * .045);
        tile.face([bud(-1, 0), bud(-.24, -1), bud(1, 0), bud(.64, 1)], color);
      }
    }
  }
}
