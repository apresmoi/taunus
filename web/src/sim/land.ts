// What the land along the road is like, station by station: what the road is made of and how worn it is, and what lies on
// each side of it as far as the fence and behind that. The wheels (road.ts), the things that stand there (scenery.ts) and
// the picture of the ground all ask here, so that one drives on what one sees. Metres.

import survey from './land/survey.json' with { type: 'json' };
import { angle, bridge, crossings, ease, ford, gravel, length, position, unpack, village, windowAt, wrap } from './land/alignment';
import { atCorner, exits } from './land/corners';
import { approach as entrance, opening } from './land/streets';
import { hollow, sandy, unpaved } from './dirt';
import type { Surface } from './tyre';

export { village, gravel, bridge };

/** Where somebody's cigarette has burnt the right verge. */
export const burnt = [4110, 4230] as const;
/** What grows on ground that a plough has loosened. */
const TILLED = new Set<Cover>(['stubble', 'ploughed', 'wheat', 'maize', 'soy', 'sunflower']);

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

// The widths, maintenance and drainage are estimates. The crop, brightness and
// difference of level across the road come from the two Copernicus surveys.
const margins = [unpack(survey.right), unpack(survey.left)];
function section(station: number): Land {
  const dirt = station >= gravel[0] && station < gravel[1];
  const town = station >= village[0] && station < village[1];
  const deck = station >= bridge[0] && station <= bridge[1];
  const water = station >= ford[0] && station <= ford[1];
  const narrow = windowAt(station, gravel[0], gravel[1], 42);
  const built = windowAt(station, village[0] - 6, village[1] + 6, 13);
  const stream = Math.max(windowAt(station, bridge[0] - 95, bridge[1] + 87, 76),
    windowAt(station, ford[0] - 110, ford[1] + 93, 90));
  const rail = Math.min(Math.abs(station - crossings[0]), Math.abs(station - crossings[1]));
  const open = (1 - built) * (1 - stream) * ease((rail - 5) / 9);
  const half = 3.65 + built * .35 - narrow * (.48 + .21 * Math.sin(station / 73) + .14 * Math.sin(station / 23));
  const i = Math.floor(station / 10) * 3;
  const pale = (margins[0][i + 1] + margins[1][i + 1]) / 510;
  // The estimated gravel approaches to the ford drain above the saturated banks.
  // Water still stands in the hollows, but a tyre can climb out on the compacted crown.
  const approach = dirt && stream > 0;
  const damp = Math.min(approach ? .58 : 1, .09 + .67 * stream + .28 * (1 - pale) + .07 * Math.cos(station / 49));
  const bend = Math.abs(angle[station + 1] - angle[station]);
  const worn = Math.max(.05, Math.min(1, .43 + .22 * Math.sin(station / 177) + .14 * Math.sin(station / 42) + .18 * narrow));
  function margin(index: number): Side {
    const data = margins[index];
    const next = (i + 3) % data.length;
    const cut = (data[i + 2] + (data[next + 2] - data[i + 2]) * (station % 10) / 10) / 16 - 8;
    const sway = Math.sin(station / 107 + 4 * index) + .58 * Math.cos(station / 37 - index);
    const shoulder = half + (1 - narrow) * 1.82 + narrow * .83 + .22 * sway + 1.58 * built;
    const street = station >= village[1] ? entrance(station, index ? 1 : -1) : undefined;
    const inlet = street ? ease((Math.abs(station - street.centre) - (street.field ? 1.8 : 6)) / (street.field ? 2.1 : 6)) : 1;
    const deep = inlet * open * (1.01 - .54 * narrow + .21 * sway + .13 * Math.max(-2, Math.min(2, cut)));
    const field = COVERS[data[i]];
    const verge = town ? 'yard' : rail < 6 || deck || water ? 'bare' : damp > .57 ? 'weeds'
      : station > burnt[0] && station < burnt[1] && index === 0 ? 'bare' : sway > .94 ? 'grazed' : sway < -.99 ? 'bare' : station < 5700 && station > 5440 ? 'mown'
      : cut > 3 ? 'rock' : sway < -.52 ? 'weeds' : 'tall';
    const fence = 24 + 2.4 * Math.sin(station / 318 + index * 2) - narrow * (13.8 + Math.sin(station / 318 + index * 2));
    return {
      shoulder,
      ditch: deep > .001 ? shoulder + 2.56 - .92 * narrow + .24 * sway : 0,
      deep,
      fence: town || (inlet < 1 && !street?.field) || rail < 12 || deck || water || bend > .024 ? 0 : fence,
      verge,
      field: town ? 'yard' : field,
    };
  }
  const paving = deck || water || rail < 2 ? 'concrete' : town ? (station < 6690 ? 'cobbles' : station < 7770 ? 'gravel' : 'asphalt')
    : dirt ? (station < 9360 || rail < 94 || approach ? 'gravel' : 'earth') : 'asphalt';
  return {
    paving, half, worn, damp, pale,
    line: town || dirt ? 'none' : stream > .3 || bend > .001 || rail < 120 ? 'double'
      : station > 1490 && station < 1780 ? 'left' : station >= 1780 && station < 2070 ? 'right' : 'dashed',
    edged: !town && !dirt && rail > 7,
    loose: paving === 'earth' || paving === 'gravel' ? .43 + .52 * worn : .13 * worn,
    left: margin(1), right: margin(0),
  };
}
const sections = Array.from({ length }, (_, station) => section(station));

export function landAt(station: number): Land {
  return sections[Math.floor(wrap(station))];
}

export function surfaceAt(station: number, left: number): Surface {
  const { paving, half, loose, damp, left: one, right: other } = landAt(station);
  const side = Math.abs(left);
  if (side <= half) {
    if (!unpaved(paving)) return paving;
    if (damp > 0.6 || (damp > 0.29 && hollow(station, left, half) > 0.2)) return 'mud';
    return sandy(station, left, half, loose) ? 'sand' : paving;
  }
  const { shoulder, verge, field, fence } = left > 0 ? one : other;
  const entry = entrance(station, left);
  if (entry && side > 5 && exits.has(entry.centre)) {
    const street = atCorner(entry.centre, station, side, position(station, left))!;
    if (street.across < opening(entry, side)) return street.paving;
  } else if (entry && Math.abs(station - entry.centre) < opening(entry, side) && (!entry.drive || entry.field || side < 17)) return entry.paving;
  if (verge === 'yard') return side <= shoulder ? paving : 'grass';
  if (side <= shoulder) {
    if (damp > 0.6) return 'mud';
    return loose > 0.8 || (unpaved(paving) && sandy(station, left, half, loose)) ? 'sand' : 'earth';
  }
  if (damp > .75) return 'mud';
  const cover = fence && side > fence ? field : verge;
  return TILLED.has(cover) ? 'tilled' : cover === 'bare' || cover === 'rock' ? 'earth' : 'grass';
}
