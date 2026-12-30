// What the shaders of everything that is drawn from the car's triangles have in common.

import { Vector3 } from 'three';
import { KNOTS } from '../../sim/wreck';

/** How many corners stand side by side in a picture that holds something about each of them. */
export const ACROSS = 2048;

/** A direction from the spot that it has on a square, which was folded from an octahedron. */
export function unfold(x: number, y: number): Vector3 {
  const way = new Vector3(x, y, 1 - Math.abs(x) - Math.abs(y));
  const under = Math.max(-way.z, 0);
  way.x += way.x >= 0 ? -under : under;
  way.y += way.y >= 0 ? -under : under;
  return way.normalize();
}

/** And that spot, as in web/pack.mjs. */
export function fold({ x, y, z }: Vector3): [number, number] {
  const size = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1;
  const [u, v] = [x / size, y / size];
  return z >= 0 ? [u, v] : [(1 - Math.abs(v)) * (u < 0 ? -1 : 1), (1 - Math.abs(u)) * (v < 0 ? -1 : 1)];
}

/** The same for shaders. */
export const FOLDING = /* glsl */ `
vec3 unfold(vec2 at) {
  vec3 way = vec3(at, 1.0 - abs(at.x) - abs(at.y));
  float under = max(-way.z, 0.0);
  way.x += way.x >= 0.0 ? -under : under;
  way.y += way.y >= 0.0 ? -under : under;
  return normalize(way);
}
vec2 fold(vec3 way) {
  vec2 at = way.xy / (abs(way.x) + abs(way.y) + abs(way.z));
  if (way.z >= 0.0) return at;
  return (1.0 - abs(at.yx)) * vec2(at.x >= 0.0 ? 1.0 : -1.0, at.y >= 0.0 ? 1.0 : -1.0);
}`;

/** For vertex shaders. The place of a corner is \`position\`, in steps from the middle of its piece. */
export const CORNERS = /* glsl */ `
uniform highp sampler2D homes; // for each piece three rows with where it is, then how its steps become metres in the part
attribute float piece, start;
attribute vec2 way;
#define NUMBER int(piece + start) // of the piece among all of the car. The file that it is in counts from 0
${FOLDING}
mat3x4 homeOf(int number) {
  return mat3x4(texelFetch(homes, ivec2(0, number), 0), texelFetch(homes, ivec2(1, number), 0), texelFetch(homes, ivec2(2, number), 0));
}
// Metres from body/fittings.py. Undo its parked footprint in the spinning frame
// before loading the tyre in the frame of the road. The bead stays on the rim.
vec3 loaded(vec3 point, vec4 hub, vec4 axle, vec4 down, vec4 road) {
  vec3 offset = point - hub.xyz;
  float across = dot(offset, axle.xyz);
  vec3 radial = offset - across * axle.xyz;
  float radius = length(radial);
  float parked = max(0.0, dot(radial, down.xyz) * 0.290 / radius - 0.280);
  radial += down.xyz * parked * smoothstep(0.219, 0.275, radius);
  radius = length(radial);
  point = hub.xyz + across * axle.xyz + radial;
  float below = -dot(radial, road.xyz) / radius;
  float height = dot(hub.xyz + across * axle.xyz, road.xyz) + road.w;
  float depth = 0.290 * below - height;
  float load = max(0.001, 0.290 - height);
  float edge = max(0.002, 0.48 * load);
  float rounded = max(0.0, edge - abs(depth));
  float crush = max(0.0, depth) + rounded * rounded / (4.0 * edge);
  float wall = clamp((radius - 0.181) / 0.102, 0.0, 1.0);
  float width = abs(across);
  // Estimated crown and shoulder roll. Leave the channels between blocks open.
  float shoulder = smoothstep(0.045, 0.075, width);
  float soft = max(0.0, 1.0 - hub.w);
  float lift = 0.010 * soft * soft * (1.0 - shoulder)
             + 0.009 * max(0.0, hub.w - 1.0) * shoulder;
  float contact = smoothstep(0.0, 0.35 * load, crush);
  float spread = smoothstep(-load, load, 0.290 * below - height);
  float fold = 4.0 * wall * (1.0 - wall) * (0.8 + 0.4 * wall);
  float outward = down.w * spread * (fold + 0.25 * shoulder * wall);
  vec3 sideways = axle.xyz - road.xyz * dot(axle.xyz, road.xyz);
  point += sideways * (sign(across) * outward + axle.w * wall * spread);
  // Take up some of the difference between arc and chord in the two shoulders of the footprint.
  float wrinkle = contact * (1.0 - contact) * load * 0.10;
  // The flattened belt still has the length of its circular arc, R * asin(s / R).
  vec3 along = normalize(cross(road.xyz, axle.xyz));
  float run = dot(radial, along);
  float extra = run * run * run / (6.0 * 0.290 * 0.290);
  point += along * extra * wall * smoothstep(-0.3 * load, load, depth);
  point += road.xyz * wall * (crush + contact * lift + wrinkle);
  return point - road.xyz * min(0.0, dot(point, road.xyz) + road.w);
}
#ifndef UNDAMAGED
uniform highp sampler3D bend; // how far crashes have pushed what is at a place in the car, in metres
vec3 crushed(vec3 point) {
  vec3 knot = (point - vec3(${KNOTS.from.map((metres) => metres.toFixed(2)).join()})) / ${KNOTS.step.toFixed(2)};
  return point + textureLod(bend, (knot + .5) / vec3(${KNOTS.across}., ${KNOTS.up}., ${KNOTS.along}.), 0.).xyz;
}
#endif
mat3 facingChange;
bool bent = false;
vec3 placeIn(mat3x4 home, vec3 at) {
  vec3 point = vec4(at, 1.0) * home;
  float stepOrRow = texelFetch(homes, ivec2(3, NUMBER), 0).w;
  int row = -int(stepOrRow);
  #ifndef UNDAMAGED
  if (stepOrRow < 0. && row == 0) {
    // The engine goes back as a whole.
    if (int(-8. * stepOrRow) == 7) return point - vec3(0., 0., texelFetch(homes, ivec2(0, textureSize(homes, 0).y - 1), 0).x);
    vec3 placed = crushed(point);
    const float delta = .003;
    vec3 x = crushed(point + vec3(delta,0,0)) - placed;
    vec3 y = crushed(point + vec3(0,delta,0)) - placed;
    vec3 z = crushed(point + vec3(0,0,delta)) - placed;
    facingChange = mat3(cross(y,z), cross(z,x), cross(x,y));
    bent = true;
    return placed;
  }
  #endif
  if (row <= 0) return point;
  mat3x4 tyre = homeOf(row);
  vec4 road = texelFetch(homes, ivec2(3, row), 0);
  vec3 placed = loaded(point, tyre[0], tyre[1], tyre[2], road);
  // Cofactors transform normals even where the tread becomes almost flat.
  const float delta = 0.00015;
  vec3 x = loaded(point + vec3(delta,0,0), tyre[0], tyre[1], tyre[2], road) - placed;
  vec3 y = loaded(point + vec3(0,delta,0), tyre[0], tyre[1], tyre[2], road) - placed;
  vec3 z = loaded(point + vec3(0,0,delta), tyre[0], tyre[1], tyre[2], road) - placed;
  facingChange = mat3(cross(y,z), cross(z,x), cross(x,y));
  bent = true;
  return placed;
}
vec3 turnIn(mat3x4 home, vec3 towards) {
  vec3 facing = vec4(towards, 0.0) * home;
  if (bent) facing = facingChange * facing + 1e-10 * facing;
  return normalize(facing);
}
vec3 turnBack(mat3x4 home, vec3 towards) { return normalize(home[0].xyz * towards.x + home[1].xyz * towards.y + home[2].xyz * towards.z); }
ivec2 texelOf(int corner) { return ivec2(corner % ${ACROSS}, corner / ${ACROSS}); }`;
