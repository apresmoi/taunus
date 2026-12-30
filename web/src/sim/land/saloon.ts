import { profile } from '../road';
import { scenerySurface, type Point, type Tile } from '../scenery';

// Estimated dimensions of an early eighties three-box saloon. The entire shell is one obstacle.
export function saloon(tile: Tile, station: number, left: number, paint: number) {
  const base = profile(station, left);
  tile.part?.('car', station, left);
  tile.thing?.('car', station, left, base, 4.36, 1.66, 1.41);
  const panel = (x: number, side: number, height: number): Point => [station + x, left + side, base + height];
  const belt = [
    [-2.14, 0.77, 0.77],
    [-2.06, 0.81, 0.84],
    [-1.94, 0.83, 0.88],
    [-1.74, 0.83, 0.89],
    [-1.49, 0.83, 0.89],
    [-1.28, 0.83, 0.9],
    [-0.93, 0.83, 0.9],
    [-0.2, 0.83, 0.89],
    [0.62, 0.83, 0.88],
    [1.02, 0.83, 0.86],
    [1.43, 0.83, 0.84],
    [1.82, 0.81, 0.8],
    [2.05, 0.78, 0.76],
    [2.14, 0.75, 0.69],
  ];
  for (let i = 1; i < belt.length; i++) {
    const [x, width, y] = belt[i - 1],
      [end, wide, top] = belt[i];
    const skin = (distance: number, side: number, height: number, width: number) =>
      panel(distance, side * width, height - 0.043 * side ** 6);
    const bands = [-1, -0.93, -0.63, 0, 0.63, 0.93, 1];
    for (let j = 1; j < bands.length; j++) {
      const a = bands[j - 1], b = bands[j];
      tile.face([skin(x, a, y, width), skin(end, a, top, wide), skin(end, b, top, wide), skin(x, b, y, width)],
        paint, 1.08, scenerySurface.ENAMEL);
    }
    for (const side of [-1, 1]) {
      tile.face(
        [skin(x, side, y, width), skin(end, side, top, wide), panel(end, side * wide, 0.31), panel(x, side * width, 0.31)],
        paint,
        0.78, scenerySurface.ENAMEL,
      );
      tile.beam(skin(x, side, y, width), skin(end, side, top, wide), 0.016, 0xb2a88e);
      tile.beam(panel(x, side * width, 0.48), panel(end, side * wide, 0.48), 0.033, 0x302b27);
    }
  }
  tile.box(station, left, base + 0.212, 3.87, 1.41, 0.135, 0x231f19);
  const roof = [
    [-1.31, 0.79, 0.89],
    [-0.72, 0.66, 1.37],
    [0.43, 0.64, 1.39],
    [1.04, 0.79, 0.85],
  ];
  for (let i = 1; i < roof.length; i++) {
    const [x, width, y] = roof[i - 1],
      [end, wide, top] = roof[i];
    tile.face([panel(x, -width, y), panel(end, -wide, top), panel(end, wide, top), panel(x, width, y)], i === 2 ? paint : 0x405357, 1, i === 2 ? scenerySurface.ENAMEL : scenerySurface.WINDOW);
    for (const side of [-1, 1]) {
      const from = panel(x, side * width, y),
        to = panel(end, side * wide, top);
      tile.face([from, to, panel(end, 0.79 * side, 0.85), panel(x, 0.79 * side, 0.85)], 0x293737, 1, scenerySurface.WINDOW);
      tile.beam(from, to, i === 1 ? 0.14 : 0.078, paint);
      if (i === 2) {
        tile.beam(panel(-0.23, side * 0.663, 1.38), panel(-0.23, side * 0.8, 0.86), 0.064, 0x302a24);
        tile.beam(panel(-0.2, side * 0.671, 1.38), panel(-0.2, side * 0.81, 0.86), 0.013, 0xb8b7ae);
        tile.beam(panel(-0.77, side * 0.68, 1.35), panel(0.49, side * 0.66, 1.36), 0.021, 0xbebaa9);
        tile.box(station + 0.77, left + side * 0.85, base + 0.92, 0.075, 0.15, 0.088, 0x37342e);
        tile.box(station + 0.74, left + side * 0.95, base + 0.92, 0.061, 0.148, 0.107, 0x9a9686, scenerySurface.CHROME);
      }
    }
  }
  for (const side of [-1, 1]) {
    tile.beam(panel(-1.3, side * 0.803, 0.892), panel(1.07, side * 0.803, 0.86), 0.021, 0xb6af9c);
    tile.beam(panel(-0.95, side * 0.827, 0.314), panel(0.95, side * 0.827, 0.314), 0.026, 0xb6af9c);
    for (const door of [-0.92, -0.2, 0.92]) {
      tile.beam(panel(door, side * 0.835, 0.32), panel(door, side * 0.835, 0.866), 0.012, 0x271f1a);
      if (door < 0) tile.box(station + door + 0.13, left + side * 0.844, base + 0.766, 0.154, 0.028, 0.034, 0xc9c5af, scenerySurface.CHROME);
    }
    const end = station + side * 2.14;
    tile.box(end, left, base + 0.746, 0.064, 1.49, 0.028, 0xb9b4a9);
    tile.box(end, left, base + 0.31, 0.043, 1.53, 0.265, paint, scenerySurface.ENAMEL);
    tile.box(end, left, base + 0.58, 0.062, 1.53, 0.187, 0x282623);
    tile.box(end + side * 0.04, left, base + 0.347, 0.14, 1.66, 0.119, 0xb6aea0, scenerySurface.CHROME);
    tile.box(end + side * 0.074, left, base + 0.49, 0.023, 0.41, 0.14, 0x191917);
    for (const across of [-1, 1]) {
      tile.box(end + side * 0.04, left + across * 0.566, base + 0.6, 0.074, 0.357, 0.15, side < 0 ? 0x932e1c : 0xe8dfbb, scenerySurface.LAMP);
      tile.box(end + side * 0.046, left + across * 0.714, base + 0.6, 0.08, 0.064, 0.15, 0xe39236, scenerySurface.LAMP);
      tile.box(end + side * 0.093, left + across * 0.46, base + 0.322, 0.069, 0.091, 0.181, 0x292622);
      const x = station + side * 1.31;
      wheel(tile, x, left, base, across, paint);
    }
  }
  tile.part?.();
  tile.shadow(station, left, 1.04, 1.65, 4.2);
}

// Revolve a tyre, a stamped rim with cooling slots and a chrome hubcap about the axle.
function wheel(tile: Tile, x: number, left: number, base: number, side: number, paint: number) {
  const steps = tile.phone ? 16 : 28;
  const point = (i: number, radius: number, offset: number): Point => {
    const angle = i * 2 * Math.PI / steps;
    return [x + radius * Math.cos(angle), left + side * offset, base + 0.295 + radius * Math.sin(angle)];
  };
  for (let i = 0; i < steps; i++) {
    const band = (inner: number, outer: number, from: number, to: number, color: number, metal = false) => {
      tile.face([point(i, inner, from), point(i + 1, inner, from), point(i + 1, outer, to), point(i, outer, to)],
        color, 0.86 + 0.14 * Math.sin(i * 2 * Math.PI / steps), metal ? scenerySurface.CHROME : scenerySurface.TYRE);
    };
    band(0, 0.305, 0.683, 0.683, 0x191918);
    band(0.305, 0.305, 0.683, 0.835, 0x222222);
    band(0.305, 0.27, 0.835, 0.876, 0x232425);
    band(0.27, 0.183, 0.876, 0.864, 0x2b2929);
    band(0.183, 0.168, 0.864, 0.877, 0xd3ccb7, true);
    band(0.168, 0.147, 0.877, 0.858, 0x676864);
    band(0.147, 0.114, 0.858, 0.866, i % 2 ? 0x191817 : 0xbbb7a8);
    band(0.114, 0.093, 0.866, 0.886, 0x8c897f);
    band(0.093, 0, 0.886, 0.905, 0xcac7b9, true);
    if (i < steps / 2) tile.beam(point(i, 0.337, 0.843), point(i + 1, 0.337, 0.843), 0.027, paint);
  }
}
