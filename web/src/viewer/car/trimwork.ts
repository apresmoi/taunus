// The cabin in the upholstery that Ford sold with a version: which colour and which cloth is on its seats, its doors and
// its floor. The models only say which surfaces take these, by the names of their materials.

import { Color, type Vector3 } from 'three';
import type { Trim, TrimLook } from '../../data/family';
import { Cloths, type Covered, type Lie } from '../look/cloths';
import { finishOf } from '../look/finishes';
import { type Look, lookOf } from '../look/surface';

/** What each cover looks like, as names that finishes.ts knows. */
const COVERS: Record<TrimLook['cover'], string> = {
  vinyl: 'trim vinyl',
  cloth: 'trim cloth',
  leather: 'trim leather',
  plastic: 'cabin plastic',
  rubber: 'mat rubber',
  carpet: 'loop carpet',
};

/** What has a pattern whatever the upholstery, and which: the veneers, and the headliner. */
const PATTERNS: Record<string, string> = { 'light veneer': 'teak', 'dark veneer': 'walnut', 'red veneer': 'mahogany', 'perforated vinyl': 'perforated' };
/** Metres from the middle between the wheels to one of the headliner's bows, less half the way to the next (cars/fitted/cabin/headliner.py). */
const BOW = -0.1;
/** The panel of the measured car, which is one of these. */
const WOODEN: [nodes: RegExp, material: string, veneer: string] = [/^dash-panel$/, 'wood trim', 'red veneer'];

/** Parts of the measured car that take the colours too, by their names and materials. */
const LENT: [nodes: RegExp, material: string, surface: string][] = [
  [/^carpet$/, 'black carpet', 'floor carpet'],
  [/^cowl-side-trim-/, 'black board', 'panel cover'],
];

/**
 * How much of a cover's colour is lost in the light that its surface scatters. The picture of the car leaves that out
 * (NeutralToneMapping), and without it every cover would look dyed more brightly than it is.
 */
const HAZE = 0.18;

/** A piece of a part, where it is in the resting car. */
export interface Room {
  middle: Vector3;
  /** Half its size. */
  half: [number, number, number];
}

export class Trimwork {
  readonly cloths: Cloths;
  private trim: Trim | null = null;
  /** The numbers of the cloths by the surfaces that have them. */
  private numbers = new Map<string, number>();

  /** `pixels` is the side of the pictures that the cloths are drawn into. */
  constructor(pixels: number) {
    this.cloths = new Cloths(pixels);
  }

  /** Null leaves everything as the models have it. `materials` are those of the version, to know which patterns it has. */
  set(trim: Trim | null, materials: Set<string>) {
    const plain = Object.keys(PATTERNS).filter((name) => materials.has(name));
    this.trim = trim;
    if (!trim) return this.numbers.clear();
    const sewn = Object.entries(trim.looks).flatMap(([surface, { cloth, inks = [] }]) => (cloth ? [{ surface, name: cloth, inks }] : []));
    const all = [...sewn, ...plain.map((surface) => ({ surface, name: PATTERNS[surface], inks: [] }))];
    const numbers = this.cloths.use(all);
    this.numbers = new Map(all.map(({ surface }, i) => [surface, numbers[i]]));
  }

  /** The pattern of a piece that doesn't depend on the upholstery, to go with how that looks. Null if it has none. */
  patternOf(node: string, material: string, { middle: { x, y, z } }: Room): Covered | null {
    const [nodes, own, veneer] = WOODEN;
    const number = this.trim ? this.numbers.get(own === material && nodes.test(node) ? veneer : PATTERNS[material] ? material : '') : undefined;
    if (number === undefined) return null;
    if (material === 'perforated vinyl') return { number, lies: 'lying', middle: [0, BOW], twice: false };
    return /door|side/.test(node) ? { number, lies: 'beside', middle: [z, y], twice: false } : { number, lies: 'standing', middle: [x, y], twice: false };
  }

  /** How a piece looks in this upholstery. Null if that does not depend on it. */
  lookOf(node: string, material: string, { middle, half }: Room): Look | null {
    const looks = this.trim?.looks;
    if (!looks) return null;
    let surface = LENT.find(([nodes, own]) => own === material && nodes.test(node))?.[2] ?? material;
    if (surface === 'seat cloth' && looks['cushion cloth'] && /cushion/.test(node)) surface = 'cushion cloth';
    const look = looks[surface];
    if (!look) return null;
    const number = this.numbers.get(surface);
    const shown = lookOf({ ...finishOf(COVERS[look.cover]), color: look.color }, { color: new Color(look.color), opacity: 1 }, {}, true);
    shown.color.multiplyScalar(1 - HAZE).addScalar(HAZE * 0.12);
    return {
      ...shown,
      cloth: number === undefined ? null : { number, ...placeOf(node, middle, half) },
    };
  }
}

/** How a cloth lies on a panel: along which directions, and where its middle is. */
function placeOf(node: string, { x, y, z }: Vector3, [wide]: Room['half']): { lies: Lie; middle: [number, number]; twice: boolean } {
  if (/door|side/.test(node)) return { lies: 'beside', middle: [z, y], twice: false };
  // The rear bench has a panel on each side, from beside the middle to its outer edge.
  const twice = /^rear-seat/.test(node);
  const across = twice ? (wide + INNER) / 2 : x;
  if (/cushion/.test(node)) return { lies: 'lying', middle: [across, z], twice };
  if (/carpet|floor/.test(node)) return { lies: 'lying', middle: [0, 0], twice: false };
  return { lies: 'standing', middle: [across, y], twice };
}

const INNER = 0.16; // metres from the bench's middle to its panels
