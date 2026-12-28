// The cloths that Ford Argentina's seats were covered with, how they were sewn, and the veneers of the dashboards, drawn
// from photos of them: see docs/family/trims.json. Each is a function of a spot on the panel, in metres from its middle:
// across the seat and up along it, or along a door and up. What it gives is made into two pictures that repeat: colour
// and shade, and slope.

type RGB = [red: number, green: number, blue: number];

/** What a cloth is like at a spot. */
interface Spot {
  /** Multiplies the colour of the cover. The inks of a printed or woven pattern are given in place of that. */
  color: RGB | number;
  /** Metres that it stands out. */
  height: number;
  /** How much light the seams beside it leave, from 0 to 1. */
  shade: number;
}

interface Weave {
  /** Metres that one picture covers. The pattern has to fit its edges, unless no panel is that large. */
  size: [across: number, up: number];
  at: (across: number, up: number, inks: RGB[]) => Spot;
}

const { abs, cos, exp, floor, max, min, PI, tanh } = Math;

/** Where a spot is in a row of equal fields: from -0.5 to 0.5, 0 in the middle of one, and the number of the field. */
function field(value: number, wide: number, shift = 0): [part: number, number: number] {
  const at = value / wide + shift;
  const number = floor(at + 0.5);
  return [at - number, number];
}

/** Padding between two seams: full in the middle, falling to the seams at -0.5 and 0.5. */
function puffed(part: number, power = 3): number {
  return 1 - (2 * abs(part)) ** power;
}

/** 1 on a line, and nothing so many metres off it. */
function line(away: number, wide: number): number {
  return exp(-((away / wide) ** 2));
}

/** Always the same number from 0 to 1 for a cell. */
function chance(x: number, y: number): number {
  let h = Math.imul(x + 4096, 374761393) ^ Math.imul(y + 4096, 668265263);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}

/** Smooth hills from 0 to 1 that repeat after so many of them, each way. */
function hills(x: number, y: number, round: [number, number], seed = 0): number {
  const [i, j] = [floor(x), floor(y)];
  const smooth = (value: number) => value * value * (3 - 2 * value);
  const [u, v] = [smooth(x - i), smooth(y - j)];
  const at = (a: number, b: number) => chance((((i + a) % round[0]) + round[0]) % round[0] + seed * 131, (((j + b) % round[1]) + round[1]) % round[1] + seed * 57);
  return (at(0, 0) * (1 - u) + at(1, 0) * u) * (1 - v) + (at(0, 1) * (1 - u) + at(1, 1) * u) * v;
}

/** Yarn is never quite even. */
function uneven(across: number, up: number): number {
  return 0.955 + 0.09 * chance(floor(across * 700), floor(up * 700));
}

/** Seams across a striped or squared panel: how far the nearest one is, and how full the padding is between them. */
function between(up: number, seams: number[], round: number): [away: number, full: number] {
  const at = ((up % round) + round) % round;
  let [low, high] = [seams.at(-1)! - round, round + seams[0]];
  for (const seam of seams) {
    if (seam <= at) low = seam;
    else {
      high = min(high, seam);
      break;
    }
  }
  const middle = (low + high) / 2;
  return [min(at - low, high - at), puffed((at - middle) / (high - low))];
}

const STITCH = 0.0042; // metres from one stitch to the next

/** The thread of a seam: dark, with a gleam on each stitch. */
function thread(away: number, along: number): number {
  return line(away, 0.0016) * (0.55 + 0.45 * (field(along, STITCH)[0] > -0.2 ? 1 : -0.6));
}

/** The cover gathers a little on both sides of a seam. */
function puckers(away: number, along: number, round: number, seed: number): number {
  const many = Math.round(round / 0.013);
  return 0.0011 * (hills((along / round) * many + 0.5, seed, [many, 64], seed & 63) - 0.5) * line(away, 0.014);
}

/** Pleats that run up the panel, sewn between them. */
function pleats(wide: number, deep: number, many: number, power = 3): Weave {
  const round = wide * many;
  return {
    size: [round, round],
    at: (across, up) => {
      const [part, number] = field(across, wide, many % 2 ? 0 : 0.5);
      const away = (0.5 - abs(part)) * wide;
      const seam = line(away, 0.0026);
      return {
        color: uneven(across, up) * (1 - 0.15 * seam - 0.22 * thread(away, up)),
        height: deep * puffed(part, power) - 0.0012 * seam + puckers(away, up, round, number * 2 + (part > 0 ? 1 : 0)),
        shade: 1 - 0.5 * line(away, 0.009),
      };
    },
  };
}

/** Squares, or oblongs, between seams both ways. `middle` puts a seam along the middle of the panel, `ribbed` gives the cloth fine ribs across. */
function squares(wide: number, high: number, deep: number, many: [number, number], { middle = false, ribbed = false } = {}): Weave {
  const [round, tall] = [wide * many[0], high * many[1]];
  const rib = tall / Math.round(tall / 0.0026);
  return {
    size: [round, tall],
    at: (across, up) => {
      const [x, column] = field(across, wide, middle ? 0.5 : 0);
      const [y, row] = field(up, high, 0.5);
      const [along, over] = [(0.5 - abs(x)) * wide, (0.5 - abs(y)) * high];
      const seam = max(line(along, 0.0022), line(over, 0.0022));
      const gathered = puckers(along, up, tall, column * 2 + (x > 0 ? 1 : 0)) + puckers(over, across, round, row * 2 + 20 + (y > 0 ? 1 : 0));
      const ribs = ribbed ? cos(2 * PI * field(up, rib)[0]) : 0;
      return {
        color: uneven(across, up) * (1 + 0.07 * ribs) * (1 - 0.15 * seam - 0.22 * max(thread(along, up), thread(over, across))),
        height: deep * puffed(x) * puffed(y) - 0.001 * seam + gathered + 0.00012 * ribs,
        shade: 1 - 0.4 * max(line(along, 0.007), line(over, 0.007)),
      };
    },
  };
}

/** Stripes that run up the panel, in these inks one beside the other. */
function stripes(wide: number, order: number[], seams: number[] | null): Weave {
  const [round, turn] = [0.13, order.length * wide];
  return {
    size: [turn, round * 2],
    at: (across, up, inks) => {
      const place = (((across / wide) % order.length) + order.length) % order.length;
      const ink = inks[order[floor(place)]];
      // Two threads twined: a fleck of the neighbour's colour here and there
      const fleck = 0.86 + 0.28 * ((floor(across * 620) + floor(up * 620)) & 1) + 0.06 * (chance(floor(across * 620), floor(up * 620)) - 0.5);
      const [away, full] = seams ? between(up, seams, round) : [1, 1];
      const seam = line(away, 0.0022);
      return { color: ink.map((value) => value * fleck * (1 - 0.35 * seam)) as RGB, height: seams ? 0.0045 * full - 0.001 * seam : 0, shade: 1 - 0.42 * line(away, 0.008) };
    },
  };
}

/**
 * A veneer, its grain along the panel. `light` and `dark` multiply the colour of the wood where it is palest and darkest;
 * `streaks` says how much the bands of the grain tell, `pores` how much its short dark dashes do.
 */
function veneer(light: RGB, dark: RGB, streaks: number, pores: number): Weave {
  const size: [number, number] = [0.72, 0.18];
  return {
    size,
    at: (across, up) => {
      const x = across / size[0] + 1;
      // The whole grain rises and falls a little along the panel.
      const y = up / size[1] + 1 + 0.07 * (hills(x * 2, up / size[1] * 2 + 2, [2, 2], 1) - 0.5) + 0.018 * (hills(x * 7, up / size[1] * 6 + 6, [7, 6], 2) - 0.5);
      const band = (along: number, many: number, seed: number) => hills(x * along, y * many, [along, many], seed) - 0.5;
      const years = 0.42 * band(1, 4, 3) + 0.42 * band(2, 13, 4) + 0.6 * band(3, 37, 5) + 0.72 * band(4, 83, 6) + 0.72 * band(7, 170, 7) + 0.55 * band(12, 340, 12);
      // Autumn wood ends in fine dark lines, where they come together darker still.
      const lines = max(0, 1 - 11 * abs(band(2, 39, 8))) * (0.3 + max(0, band(3, 7, 9)) * 2.4);
      const pore = max(0, hills(x * 64, y * 420, [64, 420], 10) - 0.66) * 2.9 * (0.5 + hills(x * 5, y * 60, [5, 60], 11));
      const much = 0.5 + 0.5 * tanh(streaks * (2.1 * years + 0.75 * lines) + 1.6 * pores * pore - 0.3);
      return { color: light.map((value, k) => value + (dark[k] - value) * much) as RGB, height: -0.00005 * pore, shade: 1 };
    },
  };
}

/** The four by four threads of a houndstooth, 1 for the dark ink. */
const TOOTH = [
  [1, 1, 1, 1, 0, 0, 0, 1],
  [1, 1, 1, 1, 0, 0, 1, 0],
  [1, 1, 1, 1, 0, 1, 0, 0],
  [1, 1, 1, 1, 1, 0, 0, 0],
  [0, 0, 0, 1, 0, 0, 0, 0],
  [0, 0, 1, 0, 0, 0, 0, 0],
  [0, 1, 0, 0, 0, 0, 0, 0],
  [1, 0, 0, 0, 0, 0, 0, 0],
];

export const WEAVES: Record<string, Weave> = {
  'pleats-wide': pleats(0.078, 0.007, 3),
  pleats: pleats(0.062, 0.0075, 3),
  'pleats-narrow': pleats(0.036, 0.006, 5, 2.4),
  'pleats-door': pleats(0.07, 0.006, 3, 2.4),
  squares: squares(0.1, 0.096, 0.004, [2, 2], { middle: true }),
  'squares-ribbed': squares(0.1, 0.096, 0.004, [2, 2], { middle: true, ribbed: true }),
  oblongs: squares(0.135, 0.085, 0.0045, [2, 2], { middle: true }),
  // The velour of the Ghia S: ribbed across between its seams, and sewn once more in the middle
  'pleats-ribbed': {
    size: [0.186, 0.5],
    at: (across, up) => {
      const [wide, rib] = [0.062, 0.5 / 128];
      const [part, number] = field(across, wide);
      const [away, middle] = [(0.5 - abs(part)) * wide, abs(up)];
      const [seam, cross] = [line(away, 0.0026), line(middle, 0.0026)];
      const high = 0.5 + 0.5 * cos(2 * PI * field(up, rib)[0]);
      return {
        color: uneven(across, up) * (0.74 + 0.26 * high) * (1 - 0.2 * max(seam, cross)),
        height: 0.0075 * puffed(part) * (1 - exp(-middle / 0.012)) + 0.0005 * high * (1 - seam) - 0.0012 * max(seam, cross) + puckers(away, up, 0.5, number * 2 + (part > 0 ? 1 : 0)),
        shade: 1 - 0.5 * max(line(away, 0.009), line(middle, 0.009)),
      };
    },
  },
  // The GT of 1981: a ladder of deep rungs between two seams, plain above it and beside it
  'pleats-across': {
    size: [0.62, 0.72],
    at: (across, up) => {
      const [rung, top, half] = [0.044, 0.168, 0.1];
      const beside = half - abs(across);
      const below = top - up;
      const inside = min(beside, below);
      const [part] = field(below, rung, 0.5);
      const cross = inside > 0 && below < rung * 8 ? line((0.5 - abs(part)) * rung, 0.0024) : 0;
      const sides = below > 0 ? line(beside, 0.0024) : 0;
      const seam = max(cross, sides, abs(across) < half ? line(below, 0.0024) : 0);
      const full = inside > 0 && below < rung * 8 ? puffed(part, 2.4) * (1 - exp(-beside / 0.012)) : 0;
      const dark = inside > 0 ? line((0.5 - abs(part)) * rung, 0.008) : 0;
      return { color: uneven(across, up) * (1 - 0.25 * seam), height: 0.012 * full - 0.0012 * seam, shade: 1 - 0.55 * max(dark, below > 0 ? line(beside, 0.009) : 0) };
    },
  },
  houndstooth: {
    size: [0.058 * 3, 0.058 * 3],
    at: (across, up, [dark, light]) => {
      const thread = 0.058 / 80; // eight of them to a tooth
      const [x, y] = [across, up].map((value) => ((floor(value / thread) % 8) + 8) % 8);
      const ink = TOOTH[y][x] ? dark : light;
      const [part] = field(across, 0.058);
      const away = (0.5 - abs(part)) * 0.058;
      const seam = line(away, 0.0018);
      return { color: ink.map((value) => value * (1 - 0.6 * seam) * uneven(across, up)) as RGB, height: 0.0055 * puffed(part) - 0.0012 * seam, shade: 1 - 0.42 * line(away, 0.008) };
    },
  },
  charleston: stripes(0.0245, [0, 1, 0, 2, 0, 3, 0, 2], [0.02, 0.055]),
  'charleston-door': stripes(0.0245, [0, 1, 0, 2, 0, 3, 0, 2], null),
  rainbow: stripes(0.0245, [0, 1, 2, 1, 3, 0, 1, 2, 1, 3], [0.02, 0.055]),
  'rainbow-door': stripes(0.0245, [0, 1, 2, 1, 3, 0, 1, 2, 1, 3], null),
  // The velour of the SP5, ribbed across
  ribs: {
    size: [0.18, 0.18],
    at: (across, up) => {
      const [part] = field(up, 0.009);
      const low = 0.5 - 0.5 * cos(2 * PI * part);
      const [wide] = field(up, 0.18);
      const seam = line((0.5 - abs(wide)) * 0.18, 0.0028);
      return { color: uneven(across, up) * (1.12 - 0.34 * low) * (1 - 0.3 * seam), height: -0.0013 * low + 0.004 * puffed(wide) - 0.001 * seam, shade: 1 - 0.3 * seam };
    },
  },
  teak: veneer([1.25, 1.16, 1.02], [0.42, 0.33, 0.28], 1, 0.4),
  walnut: veneer([1.25, 1.2, 1.1], [0.36, 0.31, 0.29], 0.85, 0.7),
  mahogany: veneer([1.14, 1.08, 1], [0.6, 0.5, 0.45], 0.75, 0.4),
  // The vinyl of the headliner, with its holes, and the seams that the bows go through
  perforated: {
    size: [0.3, 0.3],
    at: (across, up) => {
      const [[x], [y]] = [field(across, 0.005), field(up, 0.005)];
      const hole = max(0, min(1, (0.0009 - 0.005 * Math.hypot(x, y)) / 0.0003 + 0.5));
      const seam = line((0.5 - abs(field(up, 0.3)[0])) * 0.3, 0.003);
      return { color: 1 - 0.8 * hole * (1 - seam) - 0.12 * seam, height: -0.0011 * seam, shade: 1 - 0.3 * seam };
    },
  },
  // The rubber floor of the L
  floor: {
    size: [0.192, 0.192],
    at: (across) => {
      const [part] = field(across, 0.012);
      const low = min(1, max(0, (abs(part) - 0.24) * 9));
      return { color: 1 - 0.25 * low, height: -0.0016 * low, shade: 1 - 0.35 * low };
    },
  },
};

/** How steep it can be at most, as a height for the same width. */
export const STEEP = 0.9;

export interface ClothPictures {
  size: [number, number];
  /** Roots of the colour, and the shade. */
  colors: Uint8Array<ArrayBuffer>;
  /** Slopes across and up, from -STEEP to STEEP. */
  slopes: Uint8Array<ArrayBuffer>;
}

/** Draws a cloth: two pictures of so many pixels each way. The inks are as in CSS. */
export function weave(name: string, inks: string[], pixels: number): ClothPictures {
  const { size, at } = WEAVES[name];
  const rgb = inks.map(linear);
  const [colors, slopes] = [new Uint8Array(pixels * pixels * 4), new Uint8Array(pixels * pixels * 4)];
  const heights = new Float32Array(pixels * pixels);
  const [across, up] = size.map((metres) => metres / pixels);
  for (let y = 0; y < pixels; y++) {
    for (let x = 0; x < pixels; x++) {
      const i = y * pixels + x;
      // The panel's middle is in the middle of the picture.
      const { color, height, shade } = at((x + 0.5) * across - size[0] / 2, (y + 0.5) * up - size[1] / 2, rgb);
      for (let k = 0; k < 3; k++) colors[i * 4 + k] = 255 * Math.sqrt(min(1, max(0, 0.8 * (typeof color === 'number' ? color : color[k]))));
      colors[i * 4 + 3] = 255 * min(1, max(0, shade));
      heights[i] = height;
    }
  }
  const slope = (rise: number, metres: number) => 127.5 + 127.5 * max(-1, min(1, rise / (2 * metres) / STEEP));
  for (let y = 0; y < pixels; y++) {
    for (let x = 0; x < pixels; x++) {
      const i = y * pixels + x;
      const beside = (dx: number, dy: number) => heights[((y + dy + pixels) % pixels) * pixels + ((x + dx + pixels) % pixels)];
      slopes[i * 4] = slope(beside(1, 0) - beside(-1, 0), across);
      slopes[i * 4 + 1] = slope(beside(0, 1) - beside(0, -1), up);
      slopes[i * 4 + 3] = 255;
    }
  }
  return { size, colors, slopes };
}

/** The colour of the pictures is brighter by this than it is stored, so that a pattern can lighten its cover a little. */
export const BRIGHTEST = 1.25;

/** A colour as in CSS, as shares of light. */
function linear(hex: string): RGB {
  return [1, 3, 5].map((i) => (parseInt(hex.slice(i, i + 2), 16) / 255) ** 2.2) as RGB;
}
