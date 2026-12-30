import { profile } from '../road';
import type { Point, Tile } from '../scenery';

// Estimated dimensions of an early eighties three-box saloon. The entire shell is one obstacle.
export function saloon(tile: Tile, station: number, left: number, paint: number) {
  const base = profile(station, left);
  tile.part?.('car', station, left);
  tile.thing?.('car', station, left, base, 4.36, 1.66, 1.41);
  const panel = (x: number, side: number, height: number): Point => [station + x, left + side, base + height];
  const belt = [
    [-2.14, 0.77, 0.77],
    [-1.94, 0.83, 0.88],
    [-1.28, 0.83, 0.9],
    [1.02, 0.83, 0.86],
    [2.05, 0.78, 0.76],
    [2.14, 0.75, 0.69],
  ];
  for (let i = 1; i < belt.length; i++) {
    const [x, width, y] = belt[i - 1],
      [end, wide, top] = belt[i];
    tile.face([panel(x, -width, y), panel(end, -wide, top), panel(end, wide, top), panel(x, width, y)], paint, 1.08);
    for (const side of [-1, 1]) {
      tile.face(
        [panel(x, side * width, y), panel(end, side * wide, top), panel(end, side * wide, 0.31), panel(x, side * width, 0.31)],
        paint,
        0.78,
      );
      tile.beam(panel(x, side * width, y), panel(end, side * wide, top), 0.022, 0xc4c3af);
      tile.beam(panel(x, side * width, 0.48), panel(end, side * wide, 0.48), 0.033, 0x302b27);
    }
  }
  const roof = [
    [-1.31, 0.79, 0.89],
    [-0.72, 0.66, 1.37],
    [0.43, 0.64, 1.39],
    [1.04, 0.79, 0.85],
  ];
  for (let i = 1; i < roof.length; i++) {
    const [x, width, y] = roof[i - 1],
      [end, wide, top] = roof[i];
    tile.face([panel(x, -width, y), panel(end, -wide, top), panel(end, wide, top), panel(x, width, y)], i === 2 ? paint : 0x405357);
    for (const side of [-1, 1]) {
      const from = panel(x, side * width, y),
        to = panel(end, side * wide, top);
      tile.face([from, to, panel(end, 0.79 * side, 0.85), panel(x, 0.79 * side, 0.85)], 0x293737);
      tile.beam(from, to, i === 1 ? 0.14 : 0.078, paint);
      if (i === 2) tile.beam(panel(-0.23, side * 0.66, 1.38), panel(-0.23, side * 0.8, 0.86), 0.063, 0x302a24);
    }
  }
  for (const side of [-1, 1]) {
    for (const door of [-0.49, 0.54]) {
      tile.beam(panel(door, side * 0.835, 0.32), panel(door, side * 0.835, 0.866), 0.012, 0x271f1a);
      tile.box(station + door + 0.13, left + side * 0.844, base + 0.766, 0.154, 0.028, 0.034, 0xc9c5af);
    }
    const end = station + side * 2.14;
    tile.box(end, left, base + 0.746, 0.064, 1.49, 0.028, 0xb9b4a9);
    tile.box(end, left, base + 0.31, 0.043, 1.53, 0.265, paint);
    tile.box(end, left, base + 0.58, 0.062, 1.53, 0.187, 0x282623);
    tile.box(end + side * 0.04, left, base + 0.347, 0.14, 1.66, 0.119, 0xb6aea0);
    tile.box(end + side * 0.074, left, base + 0.49, 0.023, 0.41, 0.14, 0x191917);
    for (const across of [-1, 1]) {
      tile.box(end + side * 0.04, left + across * 0.566, base + 0.6, 0.074, 0.357, 0.15, side < 0 ? 0x932e1c : 0xe8dfbb);
      tile.box(end + side * 0.046, left + across * 0.714, base + 0.6, 0.08, 0.064, 0.15, 0xe39236);
      tile.box(end + side * 0.093, left + across * 0.46, base + 0.322, 0.069, 0.091, 0.181, 0x292622);
      const x = station + side * 1.31;
      for (let i = 0; i < 6; i++) ring(tile, x, left + across * (0.73 + i * 0.026), base + 0.303, 0.244, 0.136);
      for (let i = 0; i < 16; i++) {
        const angle = (i * Math.PI) / 8;
        const hub = (a: number): Point => [x + 0.17 * Math.cos(a), left + across * 0.866, base + 0.303 + 0.17 * Math.sin(a)];
        const centre: Point = [x, left + across * 0.897, base + 0.303];
        const lip = (a: number): Point => [x + 0.327 * Math.cos(a), left + across * 0.846, base + 0.303 + 0.327 * Math.sin(a)];
        if (i < 8) tile.beam(lip(angle), lip(angle + Math.PI / 8), 0.028, paint);
        tile.face([centre, hub(angle), hub(angle + Math.PI / 8), centre], 0xaea89b, 0.69 + 0.26 * Math.sin(angle));
      }
    }
  }
  tile.shadow(station, left, 1.04, 1.65, 4.2);
  tile.part?.();
}

function ring(tile: Tile, x: number, z: number, y: number, radius: number, width: number, flat = false) {
  const point = (i: number): Point => {
    const angle = (i * Math.PI) / 12;
    const offset = radius * Math.sin(angle);
    return [x + radius * Math.cos(angle), z + (flat ? offset : 0), y + (flat ? 0 : offset)];
  };
  for (let i = 0; i < 24; i++) tile.beam(point(i), point(i + 1), width, 0x222523);
}
