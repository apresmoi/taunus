// The cloths on the seats and the doors of the car that is shown, as pictures for the shader of all surfaces.

import { DataArrayTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, Vector2 } from 'three';
import { BRIGHTEST, type ClothPictures, STEEP } from './weaves';
import type { Order, Woven } from './weaves.worker';

/** How many different ones a car can have. */
const MOST = 6;
/** Which two directions of the car a cloth goes by: across and up on a backrest, across and forwards on a cushion, forwards and up on a door. */
const LIES = ['standing', 'lying', 'beside'] as const;
export type Lie = (typeof LIES)[number];

/** A cloth from weaves.ts, with the colours of its pattern as in CSS, if it has several. */
export interface Cloth {
  name: string;
  inks: string[];
}

/** How a surface is covered with a cloth. */
export interface Covered {
  /** Which of the pictures. */
  number: number;
  lies: Lie;
  /** Where the middle of its panel is in the resting car, in these two directions, in metres. */
  middle: [number, number];
  /** Whether there is a panel on each side of the car's middle in one piece. `middle` is that on the driver's side. */
  twice: boolean;
}

/** All that have been woven for any car on this page. They come from a thread, which takes a tenth of a second for each. */
const woven = new Map<string, Promise<ClothPictures>>();
const waiting = new Map<string, (pictures: ClothPictures) => void>();
let weaver: Worker | null = null;

function weave(order: Order): Promise<ClothPictures> {
  if (!weaver) {
    weaver = new Worker(new URL('./weaves.worker.ts', import.meta.url), { type: 'module' });
    weaver.onmessage = ({ data }: MessageEvent<Woven>) => waiting.get(data.key)!(data);
  }
  weaver.postMessage(order);
  return new Promise((resolve) => waiting.set(order.key, resolve));
}

const PLAIN = 255 / Math.sqrt(BRIGHTEST); // of a cloth that leaves the colour of the cover as it is

export class Cloths {
  readonly uniforms = {
    cloths: { value: new DataArrayTexture(new Uint8Array(MOST * 8), 1, 1, MOST * 2) },
    clothSizes: { value: Array.from({ length: MOST }, () => new Vector2(1, 1)) },
  };
  /** Called when a cloth has come. Until then its covers are plain. */
  onMore: () => void = () => {};
  /** Which one each picture is to show, and which it shows. */
  private wanted: string[] = [];
  private readonly drawn: string[] = [];

  /** `pixels` is the side of a picture. */
  constructor(private readonly pixels: number) {}

  /** Has these cloths drawn, unless they are there already, and returns their numbers. */
  use(all: Cloth[]): number[] {
    const { pixels, drawn } = this;
    const names = all.map(({ name, inks }) => [name, ...inks].join());
    this.wanted = [...new Set(names)].slice(0, MOST);
    this.wanted.forEach((name, number) => {
      if (drawn[number] === name) return;
      const { name: cloth, inks } = all[names.indexOf(name)];
      const key = `${name} ${pixels}`;
      let pictures = woven.get(key);
      if (!pictures) woven.set(key, (pictures = weave({ key, name: cloth, inks, pixels })));
      this.put(number, null);
      drawn[number] = '';
      pictures.then((these) => {
        if (this.wanted[number] !== name) return;
        this.put(number, these);
        drawn[number] = name;
        this.onMore();
      });
    });
    return names.map((name) => this.wanted.indexOf(name));
  }

  /** Lays one into its two pictures, or nothing but the plain cover. */
  private put(number: number, pictures: ClothPictures | null) {
    const { pixels, uniforms: { cloths, clothSizes } } = this;
    const size = pixels * pixels * 4;
    if (cloths.value.image.width !== pixels) {
      cloths.value.dispose();
      cloths.value = new DataArrayTexture(new Uint8Array(size * MOST * 2), pixels, pixels, MOST * 2);
      Object.assign(cloths.value, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true, anisotropy: 8 });
    }
    const data = cloths.value.image.data as Uint8Array;
    const at = number * 2 * size;
    if (pictures) {
      data.set(pictures.colors, at);
      data.set(pictures.slopes, at + size);
      clothSizes.value[number].set(...pictures.size);
    } else {
      data.fill(PLAIN, at, at + size);
      data.fill(127, at + size, at + 2 * size);
    }
    cloths.value.needsUpdate = true;
  }

  dispose() {
    this.uniforms.cloths.value.dispose();
  }
}

/** The numbers of a covering, in the order in which the shader reads them. */
export function numbersOf(covered: Covered | null): [number, number, number] {
  if (!covered) return [0, 0, 0];
  const { number, lies, middle, twice } = covered;
  return [number + 1 + 16 * LIES.indexOf(lies) + 64 * Number(twice), ...middle];
}

/** For the shader of all surfaces. */
export const CLOTHS = /* glsl */ `
uniform sampler2DArray cloths;
uniform vec2 clothSizes[${MOST}];
/** \`at\` is a spot in the resting car, \`dx\` and \`dy\` how that changes from pixel to pixel, \`facing\` the way out of the surface. */
void cover(vec4 covering, vec3 at, vec3 dx, vec3 dy, inout vec3 facing, inout vec3 color, inout float open) {
  int sewn = int(covering.x + 0.5);
  int lies = (sewn >> 4) & 3, number = (sewn & 15) - 1;
  float side = (sewn & 64) != 0 && at.x < 0.0 ? -1.0 : 1.0;
  mat3x2 onCloth = lies == 0 ? mat3x2(side, 0.0, 0.0, 1.0, 0.0, 0.0) : lies == 1 ? mat3x2(side, 0.0, 0.0, 0.0, 0.0, 1.0) : mat3x2(0.0, 0.0, 0.0, 1.0, 1.0, 0.0);
  vec2 size = clothSizes[number];
  // The middle of the panel is that of the picture.
  vec2 spot = (onCloth * at - covering.yz) / size + 0.5, sx = onCloth * dx / size, sy = onCloth * dy / size;
  vec4 seen = textureGrad(cloths, vec3(spot, float(number * 2)), sx, sy);
  vec2 steep = (textureGrad(cloths, vec3(spot, float(number * 2 + 1)), sx, sy).xy * 2.0 - 1.0) * ${STEEP.toFixed(3)};
  color *= seen.rgb * seen.rgb * ${BRIGHTEST.toFixed(3)};
  open *= seen.a;
  vec3 rise = steep * onCloth;
  facing = normalize(facing - rise + facing * dot(rise, facing));
}`;
