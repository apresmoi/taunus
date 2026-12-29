// Movements within a part: where a model has several solids of one material in one piece, such as a carburettor's linkage or a
// clutch's pressure plate with its fingers, its corners are moved one by one. They are picked once, in the resting car.

import { Matrix4, Quaternion, Vector3 } from 'three';
import type { Sight } from '../../sim/sight';
import type { Unpacked } from './unpack';
import { ACROSS, ALONG_ENGINE, FORWARD, GEARBOX, normal, RADIANS, THROTTLE_ARC, type Triple } from './works';

/** What moves in a piece. Places are from the scripts that built the parts, in metres in the car, and the ways are estimated. */
interface Joint {
  /** From 0 at rest to 1. */
  read: (sight: Sight) => number;
  motion: MovementAt[];
  /** Whether solids that hang together are only moved as a whole. */
  solids?: boolean;
}

interface MovementAt {
  /** How much of the movement a corner makes, from 0 to 1. */
  share: (point: Vector3) => number;
  /** It turns about this line through the pivot, or slides along it if there is none. */
  axis: Triple;
  pivot?: Triple | (() => Triple);
  /** Radians or metres at 1. */
  stroke: number;
  /** Begins only after 45 % of the way, as a second barrel does. */
  late?: boolean;
}

const LOCK: Triple = [0.2475, 0.7155, 0.489];
const KEYWAY = normal([-0.93, 0.15, -0.33]);
const limit = (value: number) => Math.max(0, Math.min(1, value));
const from = new Vector3();
const along = new Vector3();
const primary = (sight: Sight) => sight.get('barrelPlate');
const pedal = (sight: Sight) => sight.get('clutchPedal');
const chokePosition = (sight: Sight) => sight.get('chokePlate');
/** Of a point from a line. */
const distance = (point: Vector3, centre: Triple, direction: Triple) => from.copy(point).sub(along.fromArray(centre)).cross(along.fromArray(direction)).length();

/** The movement within a piece, if it has one. `single` tells whether the car that is shown has a carburettor with one barrel. */
export function jointOf(node: string, material: string, single: () => boolean): Joint | undefined {
  switch (node) {
    case 'throttle-linkage-progressive':
      // The slotted link takes up the first 45% of travel (sim/carburettor.ts).
      return { read: primary, solids: true, motion: [
        { share: ({ x }) => Number(x > 0.19), pivot: [0.216, 0.690, 1.268], axis: FORWARD, stroke: THROTTLE_ARC },
        { share: ({ x }) => Number(x <= 0.19), pivot: [0.174, 0.690, 1.268], axis: FORWARD, stroke: THROTTLE_ARC, late: true },
      ] };
    case 'throttle-valves':
    case 'throttle-linkage':
      // The two geared sectors on the original carburettor turn opposite ways.
      return { read: primary, solids: true, motion: [1, -1].map((side) => ({
        share: ({ x, z }) => Number((node === 'throttle-linkage' && z < 1.214 ? 1 : Math.sign(x - 0.195)) === side),
        pivot: [0.195 + side * 0.021, 0.690, 1.268], axis: FORWARD, stroke: side === 1 ? THROTTLE_ARC : -83 * RADIANS,
      })) };
    case 'automatic-choke':
      return { read: chokePosition, motion: [{
        share: ({ z }) => Number(z > 1.255), pivot: [0.195, 0.766, 1.268], axis: ACROSS, stroke: 72 * RADIANS,
      }] };
    case 'choke-cable-single':
    case 'choke-cable-twin':
      if (material !== 'steel') return;
      return { read: chokePosition, motion: [{
        share: ({ z }) => limit((z - 1.232) / 0.014), pivot: [0.195, 0.766, 1.268], axis: ACROSS, stroke: 72 * RADIANS,
      }] };
    case 'throttle-cable':
      return { read: primary, motion: [{
        share: ({ x, z }) => limit((0.25 - x) / 0.045) * limit((z - 1.14) / 0.04),
        pivot: () => single() ? [0.195, 0.700, 1.268] : [0.216, 0.690, 1.268], axis: FORWARD, stroke: THROTTLE_ARC,
      }] };
    case 'carburettor-accelerator-pump':
      return { read: primary, solids: true, motion: [{
        share: ({ y }) => Number(y < 0.706),
        pivot: [0.146, 0.7116, 1.338], axis: FORWARD, stroke: 0.21,
      }] };
    case 'carburettor-accelerator-pump-galileo':
      if (material !== 'steel') return;
      return { read: primary, motion: [{ share: () => 1, pivot: [0.143, 0.725, 1.291], axis: ACROSS, stroke: 0.18 }] };
    case 'fuel-pump':
      // Only the cam lever projects inside the block. The cup is a closed casting.
      return { read: (sight) => sight.get('pump'), solids: true, motion: [{
        share: ({ x, y, z }) => Number(x < 0.19 && y > 0.445 && y < 0.47 && z > 1.449 && z < 1.471),
        pivot: [0.202, 0.462, 1.46], axis: ALONG_ENGINE, stroke: 0.06,
      }] };
    case 'ignition-lock':
      return { read: (sight) => sight.get('key'), motion: [{
        share: (point) => Number(distance(point, LOCK, KEYWAY) < 0.01145), pivot: LOCK, axis: KEYWAY, stroke: -35 * RADIANS,
      }] };
    case 'handbrake-cable':
      return { read: (sight) => sight.get('handbrake'), motion: [{
        share: ({ z }) => limit((z + 0.38) / 0.22), axis: FORWARD, stroke: 0.024,
      }] };
    case 'clutch-cable':
      return { read: pedal, motion: [{ share: ({ x, z }) => limit((0.26 - x) / 0.05) * limit((1.15 - z) / 0.15), axis: GEARBOX, stroke: 0.037 }] };
    case 'clutch-pressure-plate':
      return { read: pedal, motion: [{
        share: (point) => limit((0.050 - distance(point, [0.0045, 0.35184, 1.05702], GEARBOX)) / 0.022),
        axis: GEARBOX, stroke: 0.010,
      }] };
    case 'front-brake-pads-left':
    case 'front-brake-pads-right':
      // front/brakes.py leaves 0.25 mm on each face of the disc.
      return { read: (sight) => sight.get('brakePedal'), motion: [{
        share: ({ x }) => Math.sign(Math.sign(x) * 0.684 - x), axis: ACROSS, stroke: 0.00025,
      }] };
    case 'thermostat':
      return { read: (sight) => sight.get('thermostat'), motion: [{
        share: ({ z }) => limit((z - 1.520) / 0.004), axis: ALONG_ENGINE, stroke: 0.007,
      }] };
  }
}

/** Prepares one level of detail, where the piece has this number. What comes back moves the corners by a value from 0 to 1. The piece as a whole moves with its part. */
export function flex(joint: Joint, rest: Matrix4, places: Float32Array, ways: Float32Array, triangles: Unpacked, number: number) {
  const centres = joint.solids && solidCentres(places, triangles, number);
  const back = rest.clone().invert();
  const point = new Vector3();
  const changes = joint.motion.map(({ share, axis, pivot, stroke, late }) => {
    const corners: number[] = [];
    const shares: number[] = [];
    for (let i = 0; i < places.length; i += 3) {
      const fraction = share(point.fromArray(centres || places, i).applyMatrix4(rest));
      if (fraction) {
        corners.push(i);
        shares.push(fraction);
      }
    }
    const shifted = new Vector3();
    const toward = new Vector3(...axis).transformDirection(back);
    const centre = pivot && new Vector3();
    const turn = new Quaternion();
    return (value: number, positions: Float32Array, normals: Float32Array) => {
      if (centre && pivot) centre.fromArray(typeof pivot === 'function' ? pivot() : pivot).applyMatrix4(back);
      if (late) value = limit((value - 0.45) / 0.55);
      let previous = NaN;
      for (let i = 0; i < corners.length; i++) {
        const at = corners[i];
        const travel = stroke * value * shares[i];
        point.fromArray(places, at);
        if (centre) {
          if (travel !== previous) turn.setFromAxisAngle(toward, travel);
          previous = travel;
          point.sub(centre).applyQuaternion(turn).add(centre);
          shifted.fromArray(ways, at).applyQuaternion(turn).toArray(normals, at);
        } else point.addScaledVector(toward, travel);
        point.toArray(positions, at);
      }
    };
  });
  return (value: number, positions: Float32Array, normals: Float32Array) => {
    for (const change of changes) change(value, positions, normals);
  };
}

/** The middle of the solid that each corner belongs to. Told apart one by one, the teeth of two sectors that mesh would be torn. */
function solidCentres(places: Float32Array, { firstPlace, first: firstCorner, corners }: Unpacked, number: number) {
  const start = firstPlace[number];
  const parent = new Int32Array(places.length / 3);
  const seen = new Map<string, number>();
  for (let i = 0; i < parent.length; i++) {
    const key = places.subarray(3 * i, 3 * i + 3).join();
    parent[i] = seen.get(key) ?? i;
    seen.set(key, parent[i]);
  }
  const root = (index: number) => {
    while (index !== parent[index]) index = parent[index] = parent[parent[index]];
    return index;
  };
  for (let i = firstCorner[number]; i < firstCorner[number + 1]; i += 3) {
    const one = root(corners[i] - start);
    parent[root(corners[i + 1] - start)] = one;
    parent[root(corners[i + 2] - start)] = one;
  }
  const centres = new Float32Array(places.length);
  const counts = new Int32Array(parent.length);
  for (let i = 0; i < parent.length; i++) {
    const at = root(i);
    counts[at]++;
    for (let axis = 0; axis < 3; axis++) centres[3 * at + axis] += places[3 * i + axis];
  }
  for (let i = 0; i < parent.length; i++) {
    if (counts[i]) for (let axis = 0; axis < 3; axis++) centres[3 * i + axis] /= counts[i];
  }
  for (let i = 0; i < parent.length; i++) centres.copyWithin(3 * i, 3 * root(i), 3 * root(i) + 3);
  return centres;
}
