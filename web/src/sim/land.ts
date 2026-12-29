// What the land along the road is like, station by station: what the road is made of and how worn it is, and what lies on
// each side of it as far as the fence and behind that. The wheels (road.ts), the things that stand there (scenery.ts) and
// the picture of the ground all ask here, so that one drives on what one sees. Metres.

import { bridge, gravel, village } from './road';
import type { Surface } from './tyre';

export type Paving = 'asphalt' | 'concrete' | 'cobbles' | 'gravel' | 'earth';
/** What grows or lies on a verge or in a field. */
export const COVERS = ['mown', 'tall', 'grazed', 'weeds', 'bare', 'stubble', 'ploughed', 'wheat', 'maize', 'soy', 'sunflower', 'rock', 'woods', 'yard'] as const;
export type Cover = (typeof COVERS)[number];
/** The line down the middle: none, one that may be crossed, or a double one that may be crossed from the left lane, the right lane or neither. */
export type Line = 'none' | 'dashed' | 'left' | 'right' | 'double';

/** One side of the road. */
export interface Side {
  /** From the middle of the road to where the level shoulder ends, to the bottom of the ditch and to the fence. Without a ditch or a fence that is 0. */
  shoulder: number;
  ditch: number;
  fence: number;
  /** How far the bottom of the ditch lies below the shoulder. */
  deep: number;
  verge: Cover;
  field: Cover;
}

export interface Land {
  paving: Paving;
  /** From the middle of the road to the edge of what it is made of. */
  half: number;
  /** From 0, laid this year, to 1, worn out. */
  worn: number;
  line: Line;
  /** Whether white lines run along its edges. */
  edged: boolean;
  /** From 0 to 1: how much loose sand and stones lie on it, how damp the ground is, and how pale, from black earth to white tosca. */
  loose: number;
  damp: number;
  pale: number;
  left: Side;
  right: Side;
}

const verge: Side = { shoulder: 5.5, ditch: 8.2, fence: 13, deep: 0.83, verge: 'tall', field: 'grazed' };
const paved: Land = { paving: 'asphalt', half: 3.65, worn: 0.5, line: 'dashed', edged: true, loose: 0, damp: 0, pale: 0.4, left: verge, right: verge };
const pavement: Side = { ...verge, shoulder: 7.4, ditch: 0, fence: 0, deep: 0, verge: 'yard', field: 'yard' };
const street: Land = { ...paved, paving: 'cobbles', half: 4, line: 'none', edged: false, left: pavement, right: pavement };
const dirt: Land = { ...paved, paving: 'earth', line: 'none', edged: false, loose: 0.6, pale: 0.7 };
const span: Land = { ...paved, paving: 'concrete' };

/** The wheels ask some thousand times a second, so that this gives the same objects each time. */
export function landAt(station: number): Land {
  if (station >= village[0] && station < village[1]) return street;
  if (station >= gravel[0] && station < gravel[1]) return dirt;
  return station >= bridge[0] && station <= bridge[1] ? span : paved;
}

/** What a wheel rolls on. */
export function surfaceAt(station: number, left: number): Surface {
  const { paving, half, loose, damp, left: one, right: other } = landAt(station);
  const side = Math.abs(left);
  if (side <= half) return paving === 'earth' && damp > 0.6 ? 'mud' : paving;
  const { shoulder, verge } = left > 0 ? one : other;
  if (verge === 'yard') return paving;
  if (side <= shoulder) return loose > 0.8 ? 'sand' : 'earth';
  return damp > 0.75 ? 'mud' : 'grass';
}
