// The bodywork in a colour that Ford sold, with the bands and panels in other colours that some versions had.

import { Color, Vector3, Vector4 } from 'three';
import { type Look, PLAIN, TARRED, ZONES } from '../look/surface';

/** An area of the bodywork with a colour of its own. */
export interface Zone {
  versions: string[];
  /** On both sides of the car, all around it, or on one part. */
  place: 'side' | 'around' | 'hood' | 'boot-lid';
  /** Metres above the road, and along the car from its middle, forwards. */
  height: [from: number, to: number];
  along: [from: number, to: number];
  /** The second colour of the paint, that of its stripes, or a colour as in CSS. */
  colour: 'second' | 'stripe' | string;
}

/** A paint as it left the factory. The colours are as in CSS. */
export interface Paint {
  hex: string;
  metallic: boolean;
  second?: string;
  stripe?: string;
}

const BLACK = '#0d0d0f';
const SOLID: Look = { ...PLAIN, roughness: 0.5, coat: [1, 0.07] };
const METALLIC: Look = { ...PLAIN, roughness: 0.42, metalness: 0.4, coat: [1, 0.06] };
/** The inside of doors, bonnet and boot, and the sheets around the engine and under the doors: painted along with the rest, but not polished. */
const INSIDE = /^body\/(?!.*(fender|mirror)).*: inner$|^structure\/(bulkhead|water-channel|hinge-pillar|inner-wing|hood-hinge|battery-tray|radiator-support(?!-plate)|front-rail|sill|quarter-inner|rear-beam|floor-boot|spare-wheel-well|parcel-shelf).*: (black )?painted steel( [\d.]+)?$/;
/** What the road is thrown at: under a thick coat of tar. */
const UNDERNEATH = /^structure\/(floor-(front|rear|crossmember)|gearbox-tunnel|gear-lever-cover|centre-rail|rear-rail|jacking-points).*: (black )?painted steel( [\d.]+)?$/;
const TAR: Look = { ...PLAIN, color: new Color(0x232324), roughness: 0.82 };
const LAMP: Look = { ...PLAIN, color: new Color(0xdfe3e6), roughness: 0.15 };

export class Paintwork {
  /** Where the zones are, and what colour they have. A side counts from so many metres off the middle of the car. */
  readonly uniforms = {
    zoneRooms: { value: Array.from({ length: ZONES }, () => new Vector4()) },
    zoneColors: { value: Array.from({ length: ZONES }, () => new Vector3()) },
    zoneSides: { value: new Array<number>(ZONES).fill(0) },
  };
  private look: Look | null = null;
  private zones: Zone[] = [];

  /** Null leaves the car in the colours that it has. */
  set(paint: Paint | null, zones: Zone[]) {
    this.look = paint && { ...(paint.metallic ? METALLIC : SOLID), color: new Color(paint.hex) };
    this.zones = paint ? zones.slice(0, ZONES) : [];
    this.zones.forEach(({ height, along, colour, place }, i) => {
      const css = colour === 'second' ? paint!.second : colour === 'stripe' ? paint!.stripe : colour;
      this.uniforms.zoneRooms.value[i].set(...height, ...along);
      this.uniforms.zoneColors.value[i].setFromColor(new Color(css ?? BLACK));
      this.uniforms.zoneSides.value[i] = place === 'side' ? 0.6 : 0;
    });
  }

  /** What a surface was covered with, or null if that does not depend on the paint. `material` is its name in the model file. */
  lookOf({ group, node }: { group: string; node: string }, material: string): Look | null {
    if (!this.look) return null;
    if (material === 'yellow') return LAMP; // the driving lamps were clear
    const surface = `${group}/${node}: ${material}`;
    if (UNDERNEATH.test(surface)) return TAR;
    if (INSIDE.test(surface)) return { ...this.look, roughness: 0.5, coat: [0.5, 0.22], zones: TARRED };
    if (material !== 'paint') return null;
    const zones = this.zones.reduce((sum, { place }, i) => sum + (place === node || place === 'side' || place === 'around' ? 2 ** i : 0), 0);
    return { ...this.look, zones: zones + (group === 'body' ? TARRED : 0) };
  }
}
