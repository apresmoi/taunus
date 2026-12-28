// The cloths on the seats and the doors of the car that is shown, as pictures for the shader of all surfaces.

import { DataArrayTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, Vector2 } from 'three';
import { BRIGHTEST, STEEP, weave } from './weaves';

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

export class Cloths {
  readonly uniforms = {
    cloths: { value: new DataArrayTexture(new Uint8Array(MOST * 8), 1, 1, MOST * 2) },
    clothSizes: { value: Array.from({ length: MOST }, () => new Vector2(1, 1)) },
  };
  private drawn: string[] = [];

  /** `pixels` is the side of a picture. */
  constructor(private readonly pixels: number) {}

  /** Draws these cloths, unless they are there already, and returns their numbers. */
  use(wanted: Cloth[]): number[] {
    const { pixels, uniforms: { cloths, clothSizes } } = this;
    const names = wanted.map(({ name, inks }) => [name, ...inks].join());
    const all = [...new Set(names)].slice(0, MOST);
    if (all.some((name) => !this.drawn.includes(name))) {
      if (cloths.value.image.width !== pixels) {
        cloths.value.dispose();
        cloths.value = new DataArrayTexture(new Uint8Array(pixels * pixels * 4 * MOST * 2), pixels, pixels, MOST * 2);
        Object.assign(cloths.value, { wrapS: RepeatWrapping, wrapT: RepeatWrapping, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, generateMipmaps: true, anisotropy: 8 });
      }
      const all_ = cloths.value.image.data as Uint8Array;
      all.forEach((name, number) => {
        const { name: cloth, inks } = wanted[names.indexOf(name)];
        const { size, colors, slopes } = weave(cloth, inks, pixels);
        all_.set(colors, number * 2 * colors.length);
        all_.set(slopes, (number * 2 + 1) * colors.length);
        clothSizes.value[number].set(...size);
      });
      cloths.value.needsUpdate = true;
      this.drawn = all;
    }
    return names.map((name) => this.drawn.indexOf(name));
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
