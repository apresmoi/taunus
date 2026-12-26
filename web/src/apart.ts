// Taking the car apart into a diagram in which nothing covers anything: first into units, such as the
// gearbox, and then those into their parts. tools/apart.py works out the places.

import { MathUtils, Vector3 } from 'three';
import { easeInOut } from './flying';

type Triple = [number, number, number];

const UNITS = 0.5; // up to there the units move, and from there on their parts
const UNDER_WAY = 0.45; // how long one thing moves, as a share of either half

/** What a mechanic takes off as one thing. */
export interface Unit {
  id: string;
  name: string;
  group: string;
  /** How far it moves in metres when the whole car comes apart, and when only its group does. */
  offset: Triple;
  alone: Triple;
  /** When it starts to move, from 0 to 1. */
  order: number;
}

/** Where two parts touch when they are in the car. */
export interface Link {
  /** The names of both, with their groups. */
  parts: [string, string];
  at: Triple;
  kind: 'hose' | 'bolt' | 'fit';
  /** Whether it is one of those that hold two units together. */
  units?: boolean;
}

interface Layout {
  units: Unit[];
  parts: Record<string, { unit: string; offset: Triple; order: number }>;
  links: Link[];
}

/** What a part is called in the layout, because two groups can use the same name. */
export function keyOf({ group, node }: { group: string; node: string }): string {
  return `${group}:${node}`;
}

export class Apart {
  private readonly units: Map<string, Unit>;

  private constructor(private readonly layout: Layout) {
    this.units = new Map(layout.units.map((unit) => [unit.id, unit]));
  }

  /** Null when no places have been worked out yet. */
  static async load(url: string): Promise<Apart | null> {
    const response = await fetch(url);
    if (response.status === 404) return null;
    if (!response.ok) throw new Error(`${url}: ${response.status}`);
    return new Apart(await response.json());
  }

  get links(): Link[] {
    return this.layout.links;
  }

  unitOf(key: string): Unit | null {
    const place = this.layout.parts[key];
    return place ? this.units.get(place.unit)! : null;
  }

  /**
   * How far a part is from its place in the car, when that is taken apart so far: 0 is whole, 1 all in
   * parts. `alone` says that only its group is. Null for a part that has no place in the diagram.
   */
  shift(key: string, amount: number, alone: boolean): Vector3 | null {
    const place = this.layout.parts[key];
    const unit = this.unitOf(key);
    if (!unit) return null;
    return new Vector3(...(alone ? unit.alone : unit.offset))
      .multiplyScalar(progress(amount / UNITS, unit.order))
      .addScaledVector(new Vector3(...place.offset), progress((amount - UNITS) / (1 - UNITS), place.order));
  }
}

/** How far something is on its way, at a moment from 0 to 1. */
function progress(moment: number, order: number): number {
  return easeInOut(MathUtils.clamp((moment - order * (1 - UNDER_WAY)) / UNDER_WAY, 0, 1));
}
