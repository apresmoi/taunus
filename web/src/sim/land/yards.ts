import { type Point, type Tile, scenerySurface } from '../scenery';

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

export function garden(tile: Tile, x: number, side: number, wall: number, colour: number) {
  if (wall < 8.4) return;
  tile.box(x, side * ((wall + 6.82) / 2), -.12, 1.36, wall - 6.82, .205, 0xb49e86);
  for (const sign of [-1, 1]) {
    tile.box(x + 3.16 * sign, side * 7.36, -.25, 4.75, .24, .68, colour);
    for (const post of [.82, 5.52]) {
      tile.box(x + sign * post, side * 7.36, -.19, .31, .32, 1.31, 0xd2b99c);
      tile.box(x + sign * post, side * 7.36, 1.09, .37, .38, .09, 0xebe4d3);
    }
    for (let i = 0; i < 15; i++) {
      const s = x + sign * (1.15 + .286 * i);
      const h = .75 + .15 * Math.sin(s * 5) + .33 * Math.sin(s * 1.3);
      tile.box(s, side * 7.9, .07, .34, .64, h, i % 3 ? 0x667035 : 0x535b30);
      tile.card(s, side * 7.66, .08, .76, h + .27, .23 * Math.cos(s), 0);
    }
    for (let i = 1; i <= 5; i++) tile.beam([x + sign * i * .132, side * 7.34, .17],
      [x + sign * i * .132, side * 7.34, 1.04], .03, 0x394231);
  }
  for (const y of [.22, .92]) tile.beam([x - .78, side * 7.34, y], [x + .78, side * 7.34, y], .062, 0x353b34);
}
