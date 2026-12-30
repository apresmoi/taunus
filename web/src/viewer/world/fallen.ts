import { Matrix4, Quaternion, Vector3 } from 'three';
import { along } from '../../sim/road';
import type { Damage } from './damage';
import { split } from './splinters';
import type { Tile } from './tile';

const rotation = new Matrix4();
const turn = new Quaternion(), sway = new Quaternion(), axis = new Vector3();
const pivot = new Vector3(), origin = new Vector3(), crown = new Vector3();

// The last row carries the cut, ground height and remaining leaf cover in both passes.
// Branch compliance and the share of sprays torn off are estimates.
export function fallen(matrix: Matrix4, tree: Tile['trees'][number], damage: Damage) {
  const hit = damage.hits.get(tree.name!)!;
  const place = damage.places.get(hit.name);
  const { x, y, z, height } = tree;
  const foot = hit.base?.[1] ?? y;
  pivot.set(x, foot, z);
  origin.set(x, y, z).sub(pivot);
  turn.identity();
  if (place) {
    turn.fromArray(place, 3);
    pivot.fromArray(place);
  }
  const bush = hit.name.startsWith('bush/');
  const broken = hit.how === 'broken';
  const seconds = Math.max(0, damage.time - hit.time);
  if (!broken) {
    const [dx, , dz] = hit.push;
    const blow = Math.min(1, 0.25 + Math.hypot(dx, dz) / 2200);
    const angle = blow * Math.exp(-1.36 * seconds) * Math.sin(seconds * 7.8) * (bush ? 0.22 : 0.039);
    axis.set(dz, 0, -dx).normalize();
    turn.premultiply(sway.setFromAxisAngle(axis, angle));
  }
  matrix.setPosition(0, 0, 0).premultiply(rotation.makeRotationFromQuaternion(turn));
  matrix.setPosition(origin.applyQuaternion(turn).add(pivot));
  matrix.elements[15] = 1 - Math.min(1, seconds * 3) * (broken ? 0.09 : 0.025);
  if (!broken && !(bush && hit.how === 'bent')) return;
  crown.set(0, height * 0.76, 0).applyQuaternion(turn).add(pivot);
  const floor = along(crown.x, crown.z).y;
  matrix.elements[7] = bush ? -1 : (split + foot - y) * 10 / height;
  matrix.elements[11] = floor;
  if (!bush && crown.y < floor + height * 0.18) damage.land(hit, crown);
  if (damage.hasLanded(hit.name)) matrix.elements[15] -= 0.17;
}

export const bendTree = `
#ifdef USE_INSTANCING
void bendTree(inout vec3 point) {
  float cut = instanceMatrix[1].w;
  if (detail.z!=GUM && detail.z!=LEAF && detail.z!=PLANE && detail.z!=OAK) return;
  // Every corner of a spray shares the same light sample. Shed it as a whole in the shadow too.
  if (detail.z==LEAF && instanceMatrix[3].w<1. && fract(987.17*detail.y)>instanceMatrix[3].w) {
    point=instanceMatrix[3].xyz;
    return;
  }
  if (cut==0.) return;
  if (cut>0. && position.y<cut) point += instanceMatrix[1].xyz*(cut-position.y);
  float floorAt = instanceMatrix[2].w;
  float fallen = 1.-smoothstep(.09,.49,abs(normalize(instanceMatrix[1].xyz).y));
  float pressure = cut<0. ? .86 : fallen;
  if (cut<0.) point.y = mix(point.y,floorAt+.06+.22*abs(point.y-floorAt),pressure);
  if (detail.z==LEAF || position.y>2.) {
    float depth = max(0.,floorAt+.13-point.y);
    point.xz += pressure*depth*normalize(point.xz-instanceMatrix[3].xz+vec2(.001))*.39;
    point.y += pressure*depth;
  }
}
#endif
`;
