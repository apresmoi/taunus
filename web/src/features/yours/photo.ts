// What can be taken out of a visitor's photos. They are only read here, in the browser.

import { COVER } from '../../viewer/look/skin';

const LARGEST = 1600; // pixels, the longer side of a photo while it is worked with
const SEAM = 0.2; // of a cover's side, along which its edges run into each other

/** Red, green and blue as amounts of light, from 0 to 1. */
export type Light = [number, number, number];

/** Opens a photo as it was held, no larger than needed. */
export async function openPhoto(file: Blob): Promise<HTMLCanvasElement> {
  const photo = await createImageBitmap(file, { imageOrientation: 'from-image' });
  const scale = Math.min(1, LARGEST / Math.max(photo.width, photo.height));
  const canvas = Object.assign(document.createElement('canvas'), { width: Math.round(photo.width * scale), height: Math.round(photo.height * scale) });
  const context = canvas.getContext('2d', { willReadFrequently: true })!;
  context.imageSmoothingQuality = 'high';
  context.drawImage(photo, 0, 0, canvas.width, canvas.height);
  photo.close();
  return canvas;
}

/** The colour of a spot: the middle one of all pixels around it, so that a scratch or a gleam does not count. */
export function lightAt(photo: HTMLCanvasElement, x: number, y: number): Light {
  const reach = Math.max(4, Math.round(Math.max(photo.width, photo.height) * 0.008));
  const { data } = photo.getContext('2d')!.getImageData(x - reach, y - reach, 2 * reach + 1, 2 * reach + 1);
  return middleOf(Array.from({ length: data.length / 4 }, (_, i) => [0, 1, 2].map((k) => toLight(data[i * 4 + k])) as Light));
}

export function middleOf(colours: Light[]): Light {
  return [0, 1, 2].map((k) => colours.map((colour) => colour[k]).sort((a, b) => a - b)[colours.length >> 1]) as Light;
}

/** A colour as it is in daylight. `white` is how something white looks in the same photo. */
export function inDaylight(colour: Light, white: Light | null): Light {
  return white ? (colour.map((value, k) => Math.min(1, (value / Math.max(white[k], 0.02)) * WHITE)) as Light) : colour;
}

const WHITE = 0.82; // of the light, which white paint and paper throw back

/** `brighter` makes it lighter or darker: 0 leaves it. */
export function toHex(colour: Light, brighter = 0): string {
  return `#${colour.map((value) => Math.round(fromLight(Math.min(1, value * 2 ** brighter))).toString(16).padStart(2, '0')).join('')}`;
}

export function fromHex(hex: string): Light {
  return [1, 3, 5].map((at) => toLight(parseInt(hex.slice(at, at + 2), 16))) as Light;
}

function toLight(value: number): number {
  const share = value / 255;
  return share <= 0.04045 ? share / 12.92 : ((share + 0.055) / 1.055) ** 2.4;
}

function fromLight(light: number): number {
  return 255 * (light <= 0.0031308 ? light * 12.92 : 1.055 * light ** (1 / 2.4) - 0.055);
}

/** How different two colours look: 0.02 is hard to tell, 0.1 is another colour. */
export function difference(one: string, other: string): number {
  const [a, b] = [one, other].map((hex) => perceived(fromHex(hex)));
  return Math.hypot(...a.map((value, k) => value - b[k]));
}

/** In the space OKLab, in which distances are what the eye sees. */
function perceived([r, g, b]: Light): number[] {
  const [l, m, s] = [0.4122 * r + 0.5363 * g + 0.0515 * b, 0.2119 * r + 0.6807 * g + 0.1074 * b, 0.0883 * r + 0.2817 * g + 0.63 * b].map(Math.cbrt);
  return [0.2105 * l + 0.7936 * m - 0.0041 * s, 1.978 * l - 2.4286 * m + 0.4506 * s, 0.0259 * l + 0.7828 * m - 0.8087 * s];
}

/** A square of a photo as a picture that can be laid side by side: evenly lit, and with its edges running into each other. */
export function coverFrom(photo: HTMLCanvasElement, x: number, y: number, side: number): Uint8ClampedArray<ArrayBuffer> {
  const wide = Math.round(COVER * (1 + SEAM));
  const canvas = Object.assign(document.createElement('canvas'), { width: wide, height: wide });
  const context = canvas.getContext('2d', { willReadFrequently: true })!;
  context.imageSmoothingQuality = 'high';
  context.drawImage(photo, x, y, side, side, 0, 0, wide, wide);
  const { data } = context.getImageData(0, 0, wide, wide);
  // Where the photo is darker over a wide area, that is a shadow and not the cloth.
  const small = Object.assign(document.createElement('canvas'), { width: 4, height: 4 });
  const few = small.getContext('2d', { willReadFrequently: true })!;
  few.drawImage(canvas, 0, 0, 4, 4);
  context.drawImage(small, 0, 0, wide, wide);
  const around = context.getImageData(0, 0, wide, wide).data;
  const usual = [0, 1, 2].map((k) => {
    let sum = 0;
    for (let i = k; i < around.length; i += 4) sum += around[i];
    return sum / (around.length / 4);
  });
  const cover = new Uint8ClampedArray(COVER * COVER * 4);
  const seam = wide - COVER;
  const at = (column: number, row: number, k: number) => {
    const i = (row * wide + column) * 4 + k;
    return (data[i] * usual[k]) / Math.max(around[i], 8);
  };
  for (let row = 0; row < COVER; row++) {
    const v = row < seam ? row / seam : 1;
    for (let column = 0; column < COVER; column++) {
      const u = column < seam ? column / seam : 1;
      for (let k = 0; k < 3; k++) {
        const upper = v < 1 ? at(column, row + COVER, k) * u + (u < 1 ? at(column + COVER, row + COVER, k) * (1 - u) : 0) : 0;
        const lower = at(column, row, k) * u + (u < 1 ? at(column + COVER, row, k) * (1 - u) : 0);
        cover[(row * COVER + column) * 4 + k] = lower * v + upper * (1 - v);
      }
      cover[(row * COVER + column) * 4 + 3] = 255;
    }
  }
  return cover;
}
