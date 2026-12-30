// Estimated permanent set of the fittings, from the skin in sim/wreck. All distances are in model metres.

import { MathUtils, Matrix4, Vector3 } from 'three';
import type { Sight } from '../../sim/sight';
import { type Bent, bentAt } from '../../sim/wreck';
import { DAMAGE } from '../look/folds';
import { ON_ENGINE, WHEELS } from './works';

const { smoothstep } = MathUtils;
type Kind = typeof DAMAGE[keyof typeof DAMAGE];

/** The round parts and the upright move together, even with the steering turned. */
export function wheelOf(name: string): number {
  if (!/^(tyre-(?:front|rear)-|(?:steel-)?wheel-(?:cap-|nuts-)?(?:front|rear)-|rear-brake-drum-|front-(?:hub|hub-nut|wheel-studs|brake-(disc|caliper|pads)|caliper-pistons|knuckle|splash-shield|inner-bearing|outer-bearing)-)/.test(name)) return -1;
  return (name.includes('rear') ? 2 : 0) + (name.includes('left') ? 0 : 1);
}

export function yields(group: string, name: string, material: string): Kind {
  if (ON_ENGINE[group]?.test(name)) return DAMAGE.engine;
  if (wheelOf(name) >= 0 || group === 'drivetrain' || name.includes('shaft')) return DAMAGE.fixed;
  if (/^radiator($|-cap|-support|-hose-clamp-.*-radiator)/.test(name)) return DAMAGE.radiator;
  if (group === 'wiring' || /hose|cable|loom|wire/.test(name)) return DAMAGE.cable;
  if (group !== 'body') return DAMAGE.inside;
  if (name === 'hood') return material === 'paint' ? DAMAGE.hood : DAMAGE.underHood;
  if (/^(front|rear)-(bumper|plate)$/.test(name)) return DAMAGE.bumper;
  if (/^(front|rear)-(fender|wheel-house|guard-trim)|^wing-shield/.test(name)) return DAMAGE.wing;
  if (/^(headlamp|tail-lamp|fog-lamp|indicator)-/.test(name)) return /^(clear|yellow|orange|red|plate-white)$/.test(material) ? DAMAGE.lens : DAMAGE.bowl;
  if (name.startsWith('grille')) return DAMAGE.grille;
  if (/roof|drip-rail/.test(name)) return material === 'inner' ? DAMAGE.lining : DAMAGE.roof;
  if (material === 'glass' || (name === 'rear-window' && material === 'steel')) return name === 'windscreen' ? DAMAGE.screen : DAMAGE.window;
  if (/door/.test(name)) return DAMAGE.door;
  return DAMAGE.sheet;
}

export class Mounts {
  readonly wheels = WHEELS.map(() => new Matrix4());
  engine = 0;
  front = 0;
  rear = 0;

  update(bent: Bent | null) {
    if (!bent) {
      this.engine = this.front = this.rear = 0;
      for (const wheel of this.wheels) wheel.identity();
      return;
    }
    // The radiator is stopped by the fan before the engine mounts yield.
    this.engine = Math.max(0, -bentAt(bent, 0, .53, 1.725)[2] - .085);
    this.front = looseEnd(bent, 2.04, this.front);
    this.rear = looseEnd(bent, -2.21, this.rear);
  }

  /** Works already steers the front wheels about their kingpins. Only the rear pair need the turn here. */
  knocked(sight: Sight) {
    for (let i = 0; i < WHEELS.length; i++) {
      const { x, z, end } = WHEELS[i];
      const wheel = this.wheels[i];
      wheel.makeRotationY(end === 'rear' ? sight.get('wheelSteer', i) : 0);
      const m = wheel.elements;
      m[12] = x - (m[0]*x + m[8]*z) - Math.sign(x)*sight.get('wheelIn', i);
      m[14] = z - (m[2]*x + m[10]*z) - sight.get('wheelBack', i);
    }
  }

  /** The same stop as the shader, also for the steam. */
  radiator(bent: Bent | null, at: Vector3) {
    if (!bent) return at;
    const [x,y,z] = bentAt(bent, at.x, at.y, at.z);
    at.x += x;
    at.y += y;
    at.z += Math.max(z, -this.engine - .085);
    return at;
  }
}

// Once the weaker bracket has let go, further blows cannot change which end hangs down.
function looseEnd(bent: Bent, face: number, before: number) {
  const left = Math.hypot(...bentAt(bent, .48, .48, face));
  const right = Math.hypot(...bentAt(bent, -.48, .48, face));
  const loose = smoothstep(Math.max(left,right) + .46*Math.abs(left-right), .19, .51);
  return (Math.sign(before) || (left > right ? 1 : -1)) * Math.max(Math.abs(before), loose);
}
