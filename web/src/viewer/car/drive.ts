// How everything behind the engine turns in each gear, as cars/<id>/models/drivetrain/drivetrain.json says it.

import { Matrix4, type Object3D, Quaternion, Vector3 } from 'three';

const GEARS = ['N', '1', '2', '3', '4', '5', 'R'] as const;
export type Gear = (typeof GEARS)[number];

type Triple = [number, number, number];

/** Metres and directions in the car. Parts turn right-handed about a direction. */
export interface DriveFile {
  gears: Record<Gear, { ratio: number | null; overall?: number; power: string[] }>;
  axes: Record<string, { point: Triple; direction: Triple }>;
  /** Turns of a part for one turn of the crankshaft. */
  turns: Record<string, { axis: string; per_crank_turn: Record<Gear, number> }>;
  /** What moves when a gear is chosen, and by how much. */
  slides: Record<string, Partial<Record<Gear, Triple>>>;
  swings: Record<string, { point: Triple; direction: Triple; degrees: Partial<Record<Gear, number>> }>;
  /** The crosses stand in two forks at once: that of the propeller shaft and that of their partner. */
  'universal-joints': Record<string, { centre: Triple; 'propshaft-fork': Triple; partner: string }>;
}

export class Drive {
  gear: Gear = 'N';

  constructor(private readonly file: DriveFile) {}

  /** Those that this gearbox has, in their order on the lever. */
  get gears(): Gear[] {
    return GEARS.filter((gear) => gear in this.file.gears);
  }

  /** Whether a part moves in any gear. */
  moves(node: string): boolean {
    const { turns, slides, swings } = this.file;
    return node in turns || node in slides || node in swings || node in this.file['universal-joints'];
  }

  /** Whether the engine's power goes through a part in this gear. */
  carries(node: string): boolean {
    return this.file.gears[this.gear].power.includes(node);
  }

  /** How often the engine turns for one turn of the propeller shaft, and for one of the wheels. */
  get ratios(): { shaft: number; wheels: number } | null {
    const { ratio, overall } = this.file.gears[this.gear];
    return ratio && overall ? { shaft: ratio, wheels: overall } : null;
  }

  /** Moves a part from its place in the resting car to where it is after some turns of the crankshaft. */
  place(node: string, object: Object3D, crank: number) {
    const { axes, slides, swings } = this.file;
    const turn = this.file.turns[node];
    if (turn) {
      const { point, direction } = axes[turn.axis];
      turnAbout(object, point, about(direction, crank * turn.per_crank_turn[this.gear]));
    }
    const swing = swings[node];
    if (swing) turnAbout(object, swing.point, about(swing.direction, (swing.degrees[this.gear] ?? 0) / 360));
    const joint = this.file['universal-joints'][node];
    if (joint) {
      const now = this.crossOf(joint, crank);
      turnAbout(object, joint.centre, now.multiply(this.crossOf(joint, 0).invert()));
    }
    const slide = slides[node]?.[this.gear];
    if (slide) object.position.add(new Vector3(...slide));
  }

  /** How the cross of a universal joint stands. */
  private crossOf({ 'propshaft-fork': fork, partner }: DriveFile['universal-joints'][string], crank: number): Quaternion {
    const { axis, per_crank_turn } = this.file.turns.propshaft;
    const own = new Vector3(...fork).applyQuaternion(about(this.file.axes[axis].direction, crank * per_crank_turn[this.gear]));
    const other = new Vector3(...this.file.axes[partner].direction).negate().cross(own).normalize();
    return new Quaternion().setFromRotationMatrix(new Matrix4().makeBasis(own, other, own.clone().cross(other)));
  }
}

/** Some turns about a direction. */
function about(direction: Triple, turns: number): Quaternion {
  return new Quaternion().setFromAxisAngle(new Vector3(...direction), turns * 2 * Math.PI);
}

function turnAbout(object: Object3D, point: Triple, turn: Quaternion) {
  const middle = new Vector3(...point);
  object.position.sub(middle).applyQuaternion(turn).add(middle);
  object.quaternion.premultiply(turn);
}
