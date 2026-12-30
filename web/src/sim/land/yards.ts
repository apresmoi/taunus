import { hedge, spray } from './hedges';
import { type Point, type Tile, randomSource, scenerySurface } from '../scenery';

// Estimated dimensions of the openings and the garden walls in the village.
// The ends of the houses face the driver for much longer than their fronts do.
export function endWall(tile: Tile, x: number, sign: number, centre: number, floor: number, top: number, shade: number) {
  const panel = (d: number, offset: number, y: number, width: number, height: number, colour: number) => {
    const corner = (edge: number, up: number): Point => [x + d * sign, centre + offset + width * edge, floor + y + up];
    tile.face([corner(-.5, 0), corner(.5, 0), corner(.5, height), corner(-.5, height)], colour, .87);
  };
  panel(.012, 0, -.12, 10, .58, 0x8d7969);
  panel(.016, 0, top - .13, 10, .135, 0xf0e3c9);
  for (const offset of [-2.88, .64]) {
    // Keep each pane separate from the frame, even when a distant wall
    // and its reveals fall in the same interval of the depth buffer.
    panel(.07, offset, 2.43, 1.66, .1, 0xe7dabf);
    panel(.07, offset, 1.01, .06, 1.42, 0xb5b3a2);
    panel(.07, offset, 2.07, 1.45, .053, 0xb5b3a2);
    panel(.09, offset, .9, 1.91, .109, 0xe1d5ba);
    for (const edge of [-1, 1]) {
      panel(.06, offset + edge * .376, 1.01, .692, 1.06, 0x263639);
      panel(.06, offset + edge * .376, 2.123, .692, .307, 0x44504c);
      panel(.07, offset + edge * .775, 1.01, .098, 1.42, 0xe7dabf);
      const here = offset + edge * 1.19;
      panel(.05, here, .97, .703, 1.49, shade);
      if (!tile.phone) for (let j = 0; j < 9; j++) panel(.06, here, 1.07 + j * .15, .57, .043, 0x302d26);
    }
  }
  tile.rod([x + sign * .06, centre + 4.3, floor], [x + sign * .06, centre + 4.3, floor + top], .049, 0x8d8980);
}

export function roof(tile: Tile, x: number, z: number, height: number, metal: boolean, span = 5.53) {
  const eaves = height - .09, ridge = height + 1.33;
  for (const side of [-1, 1]) {
    const edge = z + side * 5.46;
    tile.face([[x - span, edge, eaves], [x + span, edge, eaves], [x + span, z, ridge], [x - span, z, ridge]],
      metal ? 0x918d85 : 0x874a37, side === 1 ? .84 : 1, metal ? scenerySurface.TIN : scenerySurface.TILES);
    tile.beam([x - span, edge, eaves], [x + span, edge, eaves], .136, metal ? 0x5e605e : 0x693121);
    const end = x + (span - .28) * side;
    tile.face([[end, z - 5, height], [end, z + 5, height], [end, z, ridge], [end, z, ridge]], 0xcaba9e);
    tile.beam([end, z - 5.45, eaves], [end, z, ridge], .122, 0xf1e2bf);
    tile.beam([end, z + 5.45, eaves], [end, z, ridge], .122, 0xf1e2bf);
  }
  tile.beam([x - span, z, ridge], [x + span, z, ridge], .16, metal ? 0xa8a092 : 0x823e25);
}

export function rooftop(tile: Tile, x: number, z: number, y: number, tank: boolean) {
  if (tank) {
    tile.box(x, z, y, 1.37, 1.37, .39, 0xb5a28a);
    tile.rod([x, z, y + .39], [x, z, y + 1.55], .618, 0x817f78);
    for (const h of [.42, .98, 1.5]) tile.rod([x, z, y + h], [x, z, y + h + .055], .654, 0x5d5a50);
    tile.box(x, z, y + 1.55, 1.18, 1.18, .072, 0x645d53);
    tile.rod([x, z + .68, y], [x, z + .68, y + 1.52], .041, 0x514b3f);
  } else {
    tile.rod([x, z, y], [x, z, y + 3.18], .025, 0x47443e);
    tile.beam([x - .75, z, y + 3.11], [x + .78, z, y + 3.11], .031, 0x46463d);
    for (let i = 0; i < 6; i++) {
      const a = x - .73 + i * .29, width = .67 - .069 * i;
      tile.beam([a, z - width, y + 3.13], [a, z + width, y + 3.13], .024, 0x625f51);
    }
  }
}

function bed(tile: Tile, x: number, z: number, colour: number) {
  const random = randomSource(x * 23567 + z * 8291);
  tile.box(x, z, -.04, 3.97, .56, .274, 0x694934);
  for (const side of [-1, 1]) tile.box(x, z + side * .28, -.06, 4.08, .115, .35, 0x8e553c, scenerySurface.BRICK);
  for (let j = 0; j < 13; j++) {
    const a = x - 1.87 + .307 * j, h = .53 + random() * .28;
    const b = z + random() * .34 - .17;
    spray(tile, a, b, .19, .69, h, .6 - random() * 1.24, .13, 1.28, j);
    if (tile.phone && j % 2) continue;
    for (let i = 0; i < 4; i++) {
      const off = a + random() * .19 - .095, tip = h + random() * .18;
      const flower: Point[] = [[off - .061, b, tip], [off, b - .048, tip - .037],
        [off + .052, b, tip + .011], [off, b + .03, tip + .052]];
      tile.face(flower, colour, .87 + .36 * random());
    }
  }
}

export function garden(tile: Tile, x: number, side: number, wall: number, colour: number) {
  if (wall < 8.4) return;
  const style = tile.random();
  const rail = style < .28, wild = style > .73;
  const brick = tile.random() < .48;
  const high = (rail ? .14 : .32) + tile.random() * .37;
  const top = Math.max(1.04, high + .46) + tile.random() * .36;
  const finish = brick ? scenerySurface.BRICK : scenerySurface.PLASTER;
  const paint = brick ? 0xb66c46 : colour;
  const iron = tile.random() < .46 ? 0x394231 : 0x4e514f;
  const path = tile.random() < .5 ? 0xa99c86 : 0xb88760;
  const flowers = [0xc23c39, 0xebce75, 0xd292a8, 0xdbdeb9][Math.floor(tile.random() * 4)];
  tile.box(x, side * ((wall + 6.82) / 2), -.12, 1.36, wall - 6.82, .241, path);
  for (const sign of [-1, 1]) {
    const centre = x + 3.16 * sign, z = side * 7.36;
    tile.box(centre, z, -.25, 4.75, .24, high + .25, paint, finish);
    tile.box(centre, z, high, 4.81, .3, .061, brick ? 0xbf8e69 : 0xddd0b3);
    for (const post of [.82, 5.52]) {
      tile.box(x + sign * post, z, -.19, .31, .32, top + .19, brick ? 0xa55c41 : 0xd2b99c, finish);
      tile.box(x + sign * post, z, top, .37, .38, .09, 0xebe4d3);
    }
    if (rail) {
      for (let k = -10; k <= 10; k++) {
        const s = centre + k * .207;
        tile.beam([s, z, high], [s, z, top - .11], .026, iron);
      }
      tile.box(centre, z, top - .19, 4.42, .048, .047, iron);
      bed(tile, centre, side * 7.95, flowers);
    } else hedge(tile, centre, side * 7.94, .1, 4.29, (wild ? 1.24 : .66) + tile.random() * .42, wild);
    for (let i = 1; i <= 5; i++) tile.beam([x + sign * i * .132, side * 7.34, .17],
      [x + sign * i * .132, side * 7.34, top - .11], .03, iron);
  }
  for (const y of [.22, top - .19]) tile.beam([x - .78, side * 7.34, y], [x + .78, side * 7.34, y], .062, iron);
  if (style < .6) {
    tile.box(x - .82, side * 7.15, top - .33, .32, .14, .21, iron);
    tile.box(x - .82, side * 7.07, top - .19, .24, .028, .026, 0x24211e);
    tile.box(x - .82, side * 7.14, top - .13, .38, .21, .032, 0xa6a18b);
  }
}
