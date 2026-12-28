// Finds out what can be seen, from a small picture in which every piece of the car has a number.

/** Something in view: how much of the picture it takes, and a place in the window near its middle where it shows. */
export interface Sight<Part> {
  part: Part;
  /** The piece of it that shows there. */
  number: number;
  share: number;
  /** From -1 to 1, as for a raycaster. */
  at: [x: number, y: number];
}

/** `pixels` have the number of a piece in their first two colours, from 1, because 0 is the background. */
export function inView<Part>(pixels: Uint8Array, width: number, height: number, partOf: (number: number) => Part): Sight<Part>[] {
  const each = (visit: (number: number, x: number, y: number) => void) => {
    for (let i = 0; i < width * height; i++) {
      const number = (pixels[i * 4] | (pixels[i * 4 + 1] << 8)) - 1;
      if (number >= 0) visit(number, i % width, Math.floor(i / width));
    }
  };
  // How many pixels show each part, and around where
  const seen = new Map<Part, { count: number; x: number; y: number; best: number; at: [number, number]; number: number }>();
  each((number, x, y) => {
    const part = partOf(number);
    const now = seen.get(part) ?? { count: 0, x: 0, y: 0, best: Infinity, at: [0, 0], number };
    seen.set(part, Object.assign(now, { count: now.count + 1, x: now.x + x, y: now.y + y }));
  });
  each((number, x, y) => {
    const now = seen.get(partOf(number))!;
    const far = Math.hypot(x - now.x / now.count, y - now.y / now.count);
    if (far < now.best) Object.assign(now, { best: far, at: [x, y], number });
  });
  return [...seen].map(([part, { count, at: [x, y], number }]) => ({ part, number, share: count / (width * height), at: [((x + 0.5) / width) * 2 - 1, ((y + 0.5) / height) * 2 - 1] }));
}
