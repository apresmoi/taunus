// Shows on the car what a diagnosis is about: the parts under suspicion, something that was seen in the
// photos, and the way of the current through a circuit.

import { MathUtils, Sphere, Vector3 } from 'three';
import { nodesOf, type Step } from '../../data/circuits';
import type { GuidePart } from '../../data/guide';
import type { Finding } from '../../data/mine';
import { t } from '../../lang';
import type { Side } from '../camera/orbit';
import type { Mark } from '../names/marks';
import type { CarPart } from './car-scene';
import type { CarViewer } from './car-viewer';

const { degToRad } = MathUtils;

export const HIDDEN_PART = 0.16; // metres to show around something that has no model
const SURROUNDINGS = 0.3; // metres to show at least around a part that is under suspicion
const NEIGHBOURHOOD = 0.6; // metres to show around something seen in the photos, to tell where on the car it is
const BAY_FLOOR = 0.45; // metres above the road; lower parts of the engine bay are seen better from below

export class Diagnosis {
  constructor(private readonly viewer: CarViewer) {}

  /** Nothing is being looked for any more. */
  end() {
    for (const who of ['suspects', 'finding', 'step']) this.viewer.marks.set(who, []);
  }

  /** `current` is the one that is being checked. */
  suspect(suspects: GuidePart[], current: GuidePart | null) {
    const { viewer } = this;
    viewer.marks.set('step', []);
    // They are mostly behind the bodywork, and behind each other.
    viewer.setGlass(suspects.length > 0);
    viewer.scene.setOnlyLit(suspects.length > 0);
    const marks = suspects.flatMap((part) => this.marksFor(part).map((mark): Mark<CarPart> => ({ ...mark, kind: part === current ? 'part' : 'suspect' })));
    viewer.marks.set('suspects', marks);
    const [mark] = current ? this.marksFor(current) : [];
    if (mark) {
      const { radius } = this.ballOf(mark);
      viewer.camera.showBall(mark.spot, Math.max(radius, SURROUNDINGS));
    } else if (marks.length && !current) {
      // All of them, before one is looked at
      const all = marks.map((one) => this.ballOf(one)).reduce((sum, ball) => sum.union(ball));
      viewer.camera.showBall(all.center, Math.max(all.radius, NEIGHBOURHOOD));
    }
  }

  showFinding(finding: Finding | null) {
    const { viewer } = this;
    const spot = finding?.place && new Vector3(...finding.place);
    viewer.marks.set('finding', finding && spot ? [{ name: finding.title, spot, kind: 'part', parts: [] }] : []);
    if (!finding || !spot) return viewer.setOpen('hood', false);
    const { through, hood, ...side } = viewOf(finding, spot);
    viewer.setGlass(through);
    viewer.setOpen('hood', hood);
    viewer.camera.showBall(spot, NEIGHBOURHOOD, 1, side);
  }

  /** A part or a wire that the current passes. `part` is what the guide knows it as. */
  showStep(step: Step, part?: GuidePart) {
    const { viewer } = this;
    const parts = viewer.scene.partsNamed(nodesOf(step));
    const marks = part ? this.marksFor(part) : parts.length ? [viewer.markOf(parts, step.name ?? t('The wire runs here'))] : [];
    viewer.marks.set('step', marks);
    const [mark] = marks;
    if (!mark) return;
    const [, radius] = mark.parts.length ? viewer.ballAround(mark.parts) : [mark.spot, 0];
    viewer.camera.showBall(mark.spot, mark.parts.length ? Math.max(radius, SURROUNDINGS) : HIDDEN_PART);
  }

  /** The parts of the models that a part of the guide is about. */
  partsFor(known: GuidePart): CarPart[] {
    return this.viewer.scene.parts.filter((part) => isSame(known, part));
  }

  /** Lights up a part of the guide, also one that has no model but a place. */
  marksFor(known: GuidePart): Mark<CarPart>[] {
    const parts = this.partsFor(known);
    if (parts.length) return [this.viewer.markOf(parts, known.name)];
    return known.place ? [{ name: known.name, spot: new Vector3(...known.place), kind: 'part', parts: [] }] : [];
  }

  private ballOf({ parts, spot }: Mark<CarPart>): Sphere {
    return parts.length ? this.viewer.scene.ballOf(parts[0]) : new Sphere(spot, HIDDEN_PART);
  }
}

/** Whether a part of the guide and one of the models are the same thing. */
export function isSame(known: GuidePart, part: CarPart): boolean {
  if (known.id === part.id || known.model?.includes(part.id)) return true;
  return (part.catalogue ?? []).some(({ page, fig }) => known.catalogue?.some((other) => other.page === page && other.fig === fig));
}

/** From where to look at something seen in the photos, and whether the bodywork or the hood is in the way. */
function viewOf({ area }: Finding, { x, y, z }: Vector3): Side & { through: boolean; hood: boolean } {
  // From the side of the car that it is on. The car is longer than it is wide.
  const azimuth = Math.atan2(x * 2, z);
  if (area === 'outside') return { azimuth, polar: degToRad(76), through: false, hood: false };
  if (area === 'inside') return { azimuth, polar: degToRad(62), through: true, hood: false };
  if (area === 'underneath' || y < BAY_FLOOR) return { azimuth, polar: degToRad(116), through: true, hood: false };
  // The raised hood hangs over the rear of the engine bay, so look in there from the front.
  return { azimuth: x * 0.6, polar: degToRad(z < 1.3 ? 66 : 42), through: false, hood: true };
}
