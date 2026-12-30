import { WIRES, type Obstacle } from '../../sim/scenery';
import { saloon } from '../../sim/land/saloon';
import { Surface } from './surfaces';
import { Tile, type Point } from './tile';

// The targets have the same names, dimensions and footings as the bodies in the worker.
export function props(things: Obstacle[], phone: boolean) {
  const tile = new Tile(0, phone);
  for (const thing of things) {
    const { kind, name, station, left, bottom, top, width, depth } = thing;
    if (kind === 'tree' || kind === 'cow') continue;
    if (kind === 'car') saloon(tile, station, left, 0x8e5237);
    else {
      tile.part(kind, station, left, kind === 'wires' ? depth * 2 : 0);
      if (kind === 'wall') block(tile, thing);
      if (kind === 'pole' || kind === 'post') {
        tile.box(station, left, bottom, depth * 2, width * 2, top - bottom, 0x77624c, Surface.TIMBER);
        if (kind === 'pole') {
          tile.box(station, left, top - 0.45, 0.15, 2.3, 0.15, 0x79583b);
          for (const side of [-1, 0, 1]) {
            tile.rod([station, left + side, top - 0.3], [station, left + side, top], 0.046, 0x536065);
            for (const up of [0.09, 0.16, 0.23]) tile.box(station, left + side, top - up, 0.156, 0.156, 0.038, 0xabbab1);
          }
        }
      }
      if (kind === 'wires') {
        const [one, two] = thing.posts!.map(post => things.find(item => item.name === post)!);
        for (const rise of WIRES) {
          const middle: Point = [station, left, (one.bottom + two.bottom) / 2 + rise - 0.04];
          tile.beam([station, one.left, one.bottom + rise], middle, 0.014, 0x514737);
          tile.beam(middle, [station, two.left, two.bottom + rise], 0.014, 0x514737);
        }
        const low = (one.bottom + two.bottom) / 2;
        tile.beam([station, left, low + 0.15], [station, left, low + 1.2], 0.026, 0x746659);
      }
      tile.part();
    }
    tile.parts.at(-1)!.name = name;
  }
  return tile;
}

function block(tile: Tile, { station, left, width, depth, bottom, top }: Obstacle) {
  tile.box(station, left, bottom - 0.06, depth * 2, width * 2, top - bottom + 0.06, 0x99978b);
  // A strip of painted chevrons, with bare concrete above and below it.
  const stripe = 0.25;
  for (const end of [-1, 1]) {
    const edge = (x: number, up: number): Point => [
      station + end * (depth + 0.004), left + Math.max(-width, Math.min(width, x + up)), bottom + 0.47 + up,
    ];
    for (let i = -10; i < 8; i++) {
      const x = i * stripe;
      tile.face([edge(x, 0), edge(x + stripe, 0), edge(x + stripe, 0.5), edge(x, 0.5)], i % 2 ? 0xe7b92c : 0x26251f);
    }
    for (const side of [-1, 1]) {
      tile.box(station + end * (depth + 0.005), left + side * 1.65, bottom + 1.23, 0.01, 0.056, 0.056, 0x514f48);
    }
  }
}
