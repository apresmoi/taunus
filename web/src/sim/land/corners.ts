// The driving line rounds the junctions. The other arms still leave the
// original intersection. These vectors join nodes on the OpenStreetMap ways
// for Gil, La Plata, Pavón, San Pedro and Corrales, in the survey's metres.
import { angle } from './alignment';

function arm(x: number, z: number, west: number, north: number, paving: 'earth' | 'asphalt' = 'asphalt') {
  const length = Math.hypot(west, north);
  return { x, z, dx: west / length, dz: north / length, paving };
}
export type Arm = ReturnType<typeof arm>;
export const exits = new Map<number, Arm[]>([
  [6112, [arm(-644, -3086.6, 12.6, -113.7)]],
  [6448, [arm(-988.5, -3120.5, -108.5, -10.7), arm(-988.5, -3120.5, 11.9, -116.1)]],
  [6662, [arm(-1011.2, -2897.3, -12.6, 116.2), arm(-1011.2, -2897.3, 109.6, 11.6, 'earth')]],
  [7771, [arm(-1948.7, -2759.9, -44.4, 11.2)]],
  [9039, [arm(-676.4, -2638.5, 9.3, -106.4)]],
]);

export function toStreet(route: Arm, x: number, z: number) {
  const west = x - route.x, north = z - route.z;
  const back = Math.min(0, west * route.dx + north * route.dz);
  return Math.hypot(back, north * route.dx - west * route.dz);
}

export function atCorner(centre: number, station: number, side: number, point: { x: number; z: number }) {
  const arms = exits.get(centre);
  if (!arms) return;
  // The outside of the curve spans a longer arc than the centre line.
  const scale = 1 + Math.abs(angle[centre + 1] - angle[centre]) * side;
  let across = Math.abs(station - centre) * scale;
  let paving = arms[0].paving;
  if (side > 7) {
    across = Math.hypot(across, Math.max(0, side - 9));
    for (const arm of arms) {
      const distance = toStreet(arm, point.x, point.z);
      if (distance < across) {
        across = distance;
        if (side > 11) paving = arm.paving;
      }
    }
  }
  return { across: Math.min(15, across), paving };
}
