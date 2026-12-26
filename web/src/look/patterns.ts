// Fine relief and stains that surfaces have, as one picture that can be laid side by side.
// Red: grains, as on castings. Green: cells, as on leather. Blue: fibres. Alpha: blotches.

import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, RGBAFormat, type Texture, UnsignedByteType } from 'three';

const SIZE = 512;
const CELLS = 40; // of leather, side by side

/** Which of them: a weight for each colour of the picture. */
export const PATTERNS = { grains: [1, 0, 0, 0], cells: [0, 1, 0, 0], fibres: [0, 0, 1, 0], blotches: [0, 0, 0, 1] } as const;
export type Pattern = keyof typeof PATTERNS;

/** Always the same numbers, from 0 to 1. */
function random(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Smooth noise with so many hills across and down the picture, which fits its own edges. */
function hills(across: number, down: number, next: () => number): (x: number, y: number) => number {
  const heights = Float32Array.from({ length: across * down }, next);
  const at = (i: number, j: number) => heights[(j % down) * across + (i % across)];
  return (x, y) => {
    const [u, v] = [(x / SIZE) * across, (y / SIZE) * down];
    const [i, j] = [Math.floor(u), Math.floor(v)];
    const ease = (t: number) => t * t * (3 - 2 * t);
    const [s, t] = [ease(u - i), ease(v - j)];
    return (at(i, j) * (1 - s) + at(i + 1, j) * s) * (1 - t) + (at(i, j + 1) * (1 - s) + at(i + 1, j + 1) * s) * t;
  };
}

function layers(sizes: [number, number][], fade: number, next: () => number): (x: number, y: number) => number {
  const all = sizes.map(([across, down], i) => ({ hill: hills(across, down, next), share: fade ** i }));
  const sum = all.reduce((total, { share }) => total + share, 0);
  return (x, y) => all.reduce((total, { hill, share }) => total + hill(x, y) * share, 0) / sum;
}

/** 0 on the seams between cells of leather, 1 in their middles. */
function cells(next: () => number): (x: number, y: number) => number {
  const middles = Array.from({ length: CELLS * CELLS }, () => [next(), next()]);
  return (x, y) => {
    const [u, v] = [(x / SIZE) * CELLS, (y / SIZE) * CELLS];
    let [first, second] = [9, 9];
    for (let j = Math.floor(v) - 1; j <= Math.floor(v) + 1; j++) {
      for (let i = Math.floor(u) - 1; i <= Math.floor(u) + 1; i++) {
        const [a, b] = middles[((j + CELLS) % CELLS) * CELLS + ((i + CELLS) % CELLS)];
        const away = Math.hypot(i + a - u, j + b - v);
        if (away < first) [first, second] = [away, first];
        else second = Math.min(second, away);
      }
    }
    return Math.min(1, (second - first) * 2.5);
  };
}

export function makePatterns(): Texture {
  const next = random(1983);
  const makers = [
    layers([[256, 256], [128, 128], [64, 64]], 0.8, next),
    cells(next),
    layers([[8, 256], [16, 512], [4, 64]], 0.7, next),
    layers([[4, 4], [9, 9], [21, 21], [50, 50], [110, 110]], 0.62, next),
  ];
  const pixels = new Uint8Array(SIZE * SIZE * 4);
  for (let y = 0; y < SIZE; y++) {
    for (let x = 0; x < SIZE; x++) pixels.set(makers.map((make) => Math.round(make(x, y) * 255)), (y * SIZE + x) * 4);
  }
  const picture = new DataTexture(pixels, SIZE, SIZE, RGBAFormat, UnsignedByteType);
  picture.wrapS = picture.wrapT = RepeatWrapping;
  picture.minFilter = LinearMipmapLinearFilter;
  picture.magFilter = LinearFilter;
  picture.generateMipmaps = true;
  picture.anisotropy = 4;
  picture.needsUpdate = true;
  return picture;
}
