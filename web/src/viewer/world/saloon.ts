import { MathUtils, Quaternion, Vector3 } from 'three';
import { profile } from '../../sim/road';
import type { Piece } from './damage';
import { Surface } from './surfaces';

const { smoothstep } = MathUtils;
const point = new Vector3(), turn = new Quaternion();

// The parked car sends an absolute pose, unlike things which turn about their original footing.
// Cache the fold lines in its own axes while the village (or the test) is being laid out.
export function panels({ start, end, geometry, station, left }: Piece) {
  const detail = geometry.getAttribute('detail');
  const points = geometry.getAttribute('position');
  const floor = profile(station, left);
  const shape = new Float32Array(6 * (end - start));
  for (let i = start; i < end; i++) {
    const x = detail.getY(i) - left, y = points.getY(i) - floor, z = detail.getX(i) - station;
    const kind = detail.getZ(i);
    const wheel = kind === Surface.TYRE || (kind === Surface.CHROME && Math.abs(Math.abs(z) - 1.31) < 0.22 && y < 0.55);
    const buckle = Math.sin(z * 16 + y * 3) * Math.cos(x * 5) * 0.19 + 0.23 * smoothstep(y, 0.44, 0.8);
    // Keep the wheels circular as the axle moves in the collapsing sill.
    const along = wheel ? 0.23 : Math.max(0, (Math.abs(z) - 0.98) / 1.2);
    shape.set([x, y, z, wheel ? 0 : buckle, along, wheel ? 0.83 : smoothstep(Math.abs(x), 0.26, 0.82)], (i - start) * 6);
  }
  return shape;
}

export function crumple(piece: Piece, shape: Float32Array, place: Float32Array, dents: number[]) {
  const { start, end, geometry } = piece;
  const detail = geometry.getAttribute('detail'), points = geometry.getAttribute('position'), uv = geometry.getAttribute('uv');
  turn.fromArray(place, 3);
  for (let i = start; i < end; i++) {
    const j = (i - start) * 6;
    const x = shape[j], y = shape[j + 1], z = shape[j + 2], fold = shape[j + 3];
    const length = dents[z > 0 ? 0 : 1], width = dents[x > 0 ? 2 : 3];
    const along = length * shape[j + 4], across = width * shape[j + 5];
    const amount = Math.max(along, across);
    const kind = detail.getZ(i);
    if (kind === Surface.LAMP || kind === Surface.WINDOW) {
      const broken = Math.max(kind === Surface.WINDOW && Math.abs(z) < 0.71 ? 0 : length, width);
      if (broken > 0.04) uv.setXY(i, -Math.min(1, broken * 3), y);
    }
    point.set(x - Math.sign(x) * (across - along * 0.08), y + amount * fold, z - Math.sign(z) * along);
    point.applyQuaternion(turn);
    points.setXYZ(i, point.x + place[0], point.y + place[1], point.z + place[2]);
  }
}

export const parked = `
void parkedCar() {
  vec3 normal = normalize(cross(dFdx(place), dFdy(place)));
  vec3 bounce = reflect(ray,normal);
  // The road already uses all sixteen fragment samplers. Estimate the reflected sky with its haze and sun.
  vec3 sky = mix(air(bounce),vec3(.29,.48,.69),smoothstep(.07,.86,bounce.y));
  sky += .09*noiseAt(bounce.xz*7.);
  vec3 reflected = mix(vec3(.23,.21,.17),sky,smoothstep(-.07,.14,bounce.y));
  float rim = pow(1.-abs(dot(normal,ray)),4.);
  float shine = pow(max(0.,dot(bounce,sun)),96.);
  if (kind == TYRE) {
    color = paint*(.76+.18*normal.y+.16*grit.r)+.045*rim;
    return;
  }
  if (kind == CHROME) color = .47*paint+.66*reflected+shine;
  if (kind == ENAMEL) color = mix(paint,reflected,.09+.4*rim)+shine*.55;
  if (kind == WINDOW) color = mix(vec3(.115,.147,.156),reflected,.27+.52*rim)+shine;
  if (kind == LAMP) color *= .86+.24*abs(sin(place.y*284.));
  if (coords.x>=0.) return;
  // Poorly reflecting, irregular islands of safety glass around a dark opening.
  vec2 pane = vec2(station+left,coords.y)*34.;
  vec2 cell = floor(pane);
  float nearest = 3., next = 3.;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++) {
    vec2 at = cell+vec2(float(x),float(y));
    vec2 seed = texture2D(grain,(at+.5)/256.).rg;
    float d = length(at+seed-pane);
    next = min(next,max(nearest,d));
    nearest = min(nearest,d);
  }
  float edge = 1.-smoothstep(0.,.12,next-nearest);
  float missing = smoothstep(.55,.74,noiseAt(pane*.21)-coords.x*.19);
  color = mix(color*.72+edge*vec3(.56,.61,.56),vec3(.062,.058,.05),missing);
}
`;
