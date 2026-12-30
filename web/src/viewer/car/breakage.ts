// A brittle part goes all at once. Its fragments leave the car only once, however many more knots the worker sends.

import { type Matrix4, Vector3, Vector4 } from 'three';
import { type Bent, bentAt, type Hit, rubbedAt } from '../../sim/wreck';
import { DAMAGE } from '../look/folds';
import type { Crowd } from './crowd';

export type Fragment = 'screen' | 'window' | 'lamp' | 'grille' | 'cap' | 'mirror' | 'trim' | 'paint';
export interface Burst {
  fragment: Fragment;
  at: Vector3;
  tint: number;
}

type Picture = Pick<Crowd, 'passOf' | 'fracture'>;

interface Brittle {
  number: number;
  kind: number;
  name: string;
  material: string;
  middle: Vector3;
  probes: Vector3[];
  broken: number;
  depth: number;
}

/** How much has to have rubbed on a side window for it to burst. */
const LAIN = 0.3;
const { screen, window: sideGlass, lens, grille, bumper, wing, hood, door, roof } = DAMAGE;
const fragile: number[] = [screen, sideGlass, lens, grille];
const painted: number[] = [wing, hood, door, roof, bumper];
const transfer: Record<string, number> = { tree: 1, post: 1, pole: 1, rail: 2, wires: 3, cow: 4, car: 5, wall: 6, rock: 6 };
const loose = /^(?:.*-door-mirror|steel-wheel-.*-cap|wheel-cap-.*|.*-moulding-.*|.*-guard-trim|wing-shield-.*)$/;

// The two windscreens in sim/skin.json agree to a centimetre. Follow the rake and the curved bottom edge.
// The corners of a bounding box would test the dashboard and the roof instead.
function samples(kind: number, middle: Vector3, [width, height, length]: number[]) {
  const points: Vector3[] = [];
  const side = width < length;
  for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
    if (kind === screen) {
      points.push(new Vector3(.54*i, 1.14 + .125*j - (.055 - .015*j)*Math.abs(i), .5 - .18*j));
    } else if (kind === sideGlass || (i && j)) {
      const x = width * (side ? (kind === sideGlass ? -Math.sign(middle.x)*j : 0) : i);
      const z = length * (side ? i : kind === sideGlass ? j : 0);
      points.push(new Vector3(x, height*j, z).add(middle));
    }
  }
  return points;
}

export class Breakage {
  readonly contacts = { value: Array.from({ length: 8 }, () => new Vector4(0, 0, 0, 0)) };
  readonly clock = { value: 0 };
  readonly bursts: Burst[] = [];
  private readonly parts: Brittle[] = [];
  private readonly off = new Set<string>();
  private next = 0;

  add(number: number, kind: number, name: string, material: string, middle: Vector3, half: number[]) {
    if (fragile.includes(kind) || loose.test(name) || (painted.includes(kind) && material === 'paint')) {
      this.parts.push({ number, kind, name, material, middle, probes: samples(kind, middle, half), broken: -1, depth: 0 });
    }
  }

  /** World contacts are reported in the frame in which the car first touched the obstacle. */
  hit(hit: Hit, pose: Matrix4) {
    const stain = transfer[hit.name.split('/')[0]];
    if (!stain) return;
    const at = new Vector3(...hit.at).applyMatrix4(pose.clone().invert());
    // A thing which has just started moving can be reported before a point of contact is known.
    if (Math.abs(at.x) > 1.6 || Math.abs(at.z) > 3 || at.y > 2) return;
    const marks = this.contacts.value;
    if (marks.some((p) => p.w === stain && Math.hypot(p.x-at.x, p.y-at.y, p.z-at.z) < .19)) return;
    marks[this.next++ % marks.length].set(at.x, at.y, at.z, stain);
  }

  reset(crowd: Picture) {
    this.bursts.length = this.next = 0;
    this.off.clear();
    for (const spot of this.contacts.value) spot.set(0, 0, 0, 0);
    for (const part of this.parts) {
      part.broken = -1;
      part.depth = 0;
      crowd.fracture(part.number, 0, -1, false);
    }
  }

  update(bent: Bent, crowd: Picture, glassBroken?: boolean) {
    for (const part of this.parts) {
      const { number, kind, name, middle, probes, material } = part;
      if (crowd.passOf(number) === 'off') continue;
      if (kind === screen && glassBroken === false) continue;
      const detached = loose.test(name);
      if (detached && this.off.has(name)) {
        crowd.fracture(number, 0, -1, true);
        continue;
      }
      const pane = kind === screen || kind === sideGlass;
      const centre = bentAt(bent, middle.x, middle.y, middle.z);
      let most = Math.hypot(...centre), stretch = 0;
      const at = middle.clone().add(new Vector3(...centre));
      for (const { x, y, z } of probes) {
        const delta = bentAt(bent, x, y, z);
        if (pane) stretch = Math.max(stretch, Math.hypot(delta[0]-centre[0], delta[1]-centre[1], delta[2]-centre[2]));
        const depth = Math.hypot(...delta);
        if (depth > most) {
          most = depth;
          at.set(x+delta[0], y+delta[1], z+delta[2]);
        }
      }
      // Estimated fracture thresholds in metres. A pane can move bodily in its rubber without breaking.
      const limit = pane ? (kind === screen ? .018 : .045) : detached ? .09 : kind === grille ? .085 : .095;
      let strain = kind === screen && glassBroken ? Math.max(stretch, .02) : pane ? stretch : most;
      // A window that the car has lain on does not survive that.
      if (kind === sideGlass && Math.max(...rubbedAt(bent, middle.x, middle.y, middle.z)) > LAIN) strain = Math.max(strain, .06);
      if (strain <= limit && part.broken < 0) continue;
      const first = part.broken < 0;
      if (first) part.broken = this.clock.value;
      part.depth = Math.max(part.depth, strain);
      if (fragile.includes(kind) || detached) crowd.fracture(number, part.depth, part.broken, detached);
      if (!first || this.off.has(name)) continue;
      this.off.add(name);
      let fragment: Fragment = 'paint', tint = 0xc7b298;
      if (detached) {
        fragment = name.includes('cap') ? 'cap' : name.includes('mirror') ? 'mirror' : 'trim';
        tint = fragment === 'mirror' ? 0x323233 : 0xc2c6c8;
      } else if (pane) {
        fragment = kind === screen ? 'screen' : 'window';
        tint = 0xc3d9dc;
      } else if (kind === lens) {
        fragment = 'lamp';
        tint = material === 'orange' ? 0xea7d18 : material === 'red' ? 0xa51f0d : 0xd7e5e3;
      } else if (kind === grille) {
        fragment = 'grille';
        tint = 0x393836;
      }
      if (pane || kind === lens || detached) at.copy(middle).add(new Vector3(...centre));
      this.bursts.push({ fragment, at, tint });
    }
  }
}
