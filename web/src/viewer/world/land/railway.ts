import map from '../../../sim/land/groves.json' with { type: 'json' };
import { ease, elevation } from '../../../sim/land/alignment';
import { crossings, profile, rails, relief } from '../../../sim/road';
import { within } from '../../../sim/scenery';
import { Surface } from '../surfaces';
import type { Point, Tile } from '../tile';

// The track has its own alignment. Fade its estimated ballast height to zero at each crossing.
const [first, last] = map.span;
const heights = map.track.map(([x, z, station, left], i) => {
  const rise = .86 + 1.96 * ease(Math.min(i - first + 17, last + 16 - i) / 15);
  const t = ease((Math.abs(left) - 5) / 19);
  const road = profile(station, left) + .016;
  return road + t * (elevation(x, z) + rise - road);
});
function rail(tile: Tile, i: number) {
  const [x, z, station, left] = map.track[i];
  const [u, v] = map.track[i + 1];
  const heading = Math.atan2(u - x, v - z);
  tile.frame = { x, z, heading, station, left };
  const depth = Math.hypot(u - x, v - z);
  const point = (t: number, side: number, up: number): Point => [
    t * depth, side, heights[i] + (heights[i + 1] - heights[i]) * t + up,
  ];
  const strip = (a: number, b: number, level: number, top: number, paint: number) =>
    tile.face([point(0, a, level), point(1, a, level), point(1, b, top), point(0, b, top)], paint);
  const onBridge = i >= first && i < last;
  const near = Math.abs(left) < (tile.phone ? 46 : 135);
  const iron = 0x4a3d35;
  if (!onBridge) strip(-1.79, 1.79, -.22, -.22, 0x817364);
  for (const side of [-1, 1]) {
    if (onBridge) {
      const a = side * 1.99;
      for (const up of [-.4, 3.8]) tile.beam(point(0, a, up), point(1, a, up), .4, iron);
      tile.beam(point(0, a, -.4), point(0, a, 3.8), .27, iron);
      tile.beam(point(0, a, -.4), point(1, a, 3.8), .23, iron);
      tile.beam(point(1, a, -.4), point(0, a, 3.8), .23, iron);
      tile.beam(point(0, a, 3.8), point(0, 0, 3.8), .24, iron);
    } else strip(side * 1.78, side * 5.26, -.22, -2.23, 0x70613e);
    const offset = .838 * side;
    if (near || onBridge) strip(offset, offset, -.19, 0, iron);
    strip(offset - .045, offset + .045, 0, 0, 0xc2b7a5);
  }
  if (near || onBridge)
    for (let k = 0; k < 8; k++) tile.face([
      point(k / 8, -1.32, -.145), point(k / 8, 1.32, -.145),
      point(k / 8 + .05, 1.32, -.145), point(k / 8 + .05, -1.32, -.145),
    ], k % 3 ? 0x493b31 : 0x564638);
  if (i % 9 === 0 && Math.abs(left) > 14 && !onBridge) {
    const base = heights[i];
    tile.rod([0, 4, base - 2], [0, 4, base + 5.8], .112, 0x57452f);
    for (const rise of [4.9, 5.5]) {
      tile.box(0, 4, base + rise, .12, 2.08, .13, 0x66503c);
      if (near) for (const n of [-.9, -.6, .6, .9])
        tile.box(0, 4 + n, base + rise + .13, .09, .09, .147, 0xbfc0ac);
    }
  }
}

// Follow the crown at the crossings. The head stands proud of the concrete, with a flangeway inside.
function crossing(tile: Tile, station: number) {
  const skew = station === crossings[0] ? .04 : -.203;
  for (let i = -24; i < 24; i++) {
    const panel = (a: number, b: number, height: number, colour: number) => {
      const corner = (n: number, x: number): Point => {
        const left = n / 4, d = station + left * skew + x;
        return [d, left, relief(d, left) + height];
      };
      tile.face([corner(i, a), corner(i, b), corner(i + 1, b), corner(i + 1, a)], colour, 1, Surface.RAIL);
    };
    for (const offset of [-1.5, -.5, .5, 1.5]) panel(offset - .492, offset + .492, .021, 0x9b9281);
    for (const rail of rails) {
      if (Math.abs(rail - station) > 1) continue;
      panel(rail - station - .13, rail - station + .13, .026, 0x35291d);
      panel(rail - station - .043, rail - station + .043, .035, 0xbcb4a4);
    }
  }
}

export function mappedLand(tile: Tile) {
  for (const station of crossings) if (within(tile, station)) crossing(tile, station);
  for (let i = 0; i < map.track.length - 1; i++)
    if (within(tile, map.track[i][2])) rail(tile, i);
  for (const [width, path] of map.water as [number, number[][]][]) {
    for (let i = 0; i < path.length - 1; i++) {
      const [, , station, left] = path[i];
      if (!within(tile, station) || Math.abs(left) < 18) continue;
      const level = (a: number, b: number) => elevation(a, b) + .09;
      const edge = (n: number, side: number): Point => {
        const [a, b] = path[n];
        const [c, d] = path[Math.max(0, n - 1)];
        const [e, f] = path[Math.min(path.length - 1, n + 1)];
        const heading = Math.atan2(e - c, f - d);
        return [b - side * width * Math.sin(heading), a + side * width * Math.cos(heading), level(a, b)];
      };
      tile.frame = { x: 0, z: 0, heading: 0, station, left };
      tile.face([edge(i, -1), edge(i, 1), edge(i + 1, 1), edge(i + 1, -1)], 0x617d76);
    }
  }
  tile.frame = undefined;
}
