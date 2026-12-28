// How the car is laid out when it is taken apart: twelve plans, one for each system, their assemblies,
// and the parts of these. cars/<id>/models/plans.json says what belongs where, and tools/apart.py works out the
// places.

import { MathUtils, Vector3 } from 'three';
import { loadNamed } from '../../data/json';
import type { Named } from '../../lang';
import { easeInOut } from '../camera/flying';

type Triple = [number, number, number];

const UNDER_WAY = 0.6; // how long a single thing moves, as a share of the way from together to apart

/** A system of the car, such as the brakes. */
export interface Plan extends Named {
  id: string;
}

/** What a mechanic takes off as one thing. */
export interface Unit extends Named {
  id: string;
  /** The plan that it is in. */
  plan: string;
  /** How far it is from its place in the car, in metres, when its plan is open. */
  offset: Triple;
  /** How many times its size it is shown there, because small things would be lost beside large ones. */
  scale?: number;
  /** When it starts to move, from 0 to 1. */
  order: number;
}

/** Where two parts touch when they are in the car. */
export interface Link {
  /** The names of both, with their groups. The first comes off the second. */
  parts: [string, string];
  at: Triple;
}

interface Layout {
  plans: Plan[];
  units: Unit[];
  parts: Record<string, { unit: string; offset: Triple; order: number }>;
  links: Link[];
  /** The car from above, as closed lines of x and z in metres. */
  outline: [number, number][];
  lines: [number, number][][];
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

  /** For a car that has no plans. */
  static none(): Apart {
    return new Apart({ plans: [], units: [], parts: {}, links: [], outline: [], lines: [] });
  }

  static async load(url: string): Promise<Apart> {
    return new Apart(await loadNamed(url));
  }

  get plans(): Plan[] {
    return this.layout.plans;
  }

  get links(): Link[] {
    return this.layout.links;
  }

  /** The lines of the car seen from above, the outer one first. */
  get drawing(): [number, number][][] {
    return [this.layout.outline, ...this.layout.lines];
  }

  /** The assembly that a part belongs to. Null for one that has no place in the plans. */
  unitOf(key: string): Unit | null {
    const place = this.layout.parts[key];
    return place ? this.units.get(place.unit)! : null;
  }

  unitsIn(plan: Plan): Unit[] {
    return this.layout.units.filter((unit) => unit.plan === plan.id);
  }

  /** How far a part is from its place in its assembly, from 0 when that is together to 1 when it is apart. */
  shiftIn(key: string, amount: number): Vector3 {
    const { offset, order } = this.layout.parts[key];
    return new Vector3(...offset).multiplyScalar(progress(amount, order));
  }
}

/** How far a whole assembly is from its place in the car, and how much larger, by how far its plan is apart. */
export function placeOf({ offset, scale = 1, order }: Unit, amount: number): { shift: Vector3; scale: number } {
  const way = progress(amount, order);
  return { shift: new Vector3(...offset).multiplyScalar(way), scale: 1 + (scale - 1) * way };
}

/** How far something is on its way, at a moment from 0 to 1. */
function progress(moment: number, order: number): number {
  return easeInOut(MathUtils.clamp((moment - order * (1 - UNDER_WAY)) / UNDER_WAY, 0, 1));
}
