// A small picture of a cloth, lit from above, for a button.

import type { TrimLook } from '../../data/family';
import { BRIGHTEST, STEEP, weave } from './weaves';

const [WIDE, HIGH] = [156, 114]; // pixels
const ACROSS = 0.24; // metres of cloth that it shows
const DRAWN = 256;

const known = new Map<string, string>();

/** As an address for CSS. Nothing for a cover without a pattern. */
export function paintCloth({ cloth, color, inks = [] }: TrimLook): string | undefined {
  if (!cloth) return undefined;
  const key = [cloth, color, ...inks].join();
  const before = known.get(key);
  if (before) return before;
  const canvas = Object.assign(document.createElement('canvas'), { width: WIDE, height: HIGH });
  const context = canvas.getContext('2d')!;
  const picture = context.createImageData(WIDE, HIGH);
  const { size, colors, slopes } = weave(cloth, inks, DRAWN);
  const own = [1, 3, 5].map((i) => (parseInt(color.slice(i, i + 2), 16) / 255) ** 2.2);
  const spot = (share: number) => ((Math.floor(share * DRAWN) % DRAWN) + DRAWN) % DRAWN;
  for (let y = 0; y < HIGH; y++) {
    for (let x = 0; x < WIDE; x++) {
      const [across, up] = [((x / WIDE - 0.5) * ACROSS) / size[0] + 0.5, ((0.5 - y / HIGH) * ACROSS * (HIGH / WIDE)) / size[1] + 0.5];
      const i = (spot(up) * DRAWN + spot(across)) * 4;
      const [sx, sy] = [0, 1].map((k) => (slopes[i + k] / 127.5 - 1) * STEEP);
      const light = Math.max(0, (0.45 * sx - 0.6 * sy + 0.66) / Math.hypot(sx, sy, 1)) * 1.2 + 0.22;
      const at = (y * WIDE + x) * 4;
      for (let k = 0; k < 3; k++) picture.data[at + k] = 255 * (own[k] * (colors[i + k] / 255) ** 2 * BRIGHTEST * light * (colors[i + 3] / 255)) ** (1 / 2.2);
      picture.data[at + 3] = 255;
    }
  }
  context.putImageData(picture, 0, 0);
  const address = canvas.toDataURL();
  known.set(key, address);
  return address;
}
