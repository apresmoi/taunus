// What the shaders of everything that is drawn from the car's triangles have in common.

import { Vector3 } from 'three';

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
attribute float piece;
attribute vec2 way;
${FOLDING}
mat3x4 homeOf(int number) {
  return mat3x4(texelFetch(homes, ivec2(0, number), 0), texelFetch(homes, ivec2(1, number), 0), texelFetch(homes, ivec2(2, number), 0));
}
vec3 placeIn(mat3x4 home, vec3 at) { return vec4(at, 1.0) * home; }
vec3 turnIn(mat3x4 home, vec3 towards) { return normalize(vec4(towards, 0.0) * home); }
vec3 turnBack(mat3x4 home, vec3 towards) { return normalize(home[0].xyz * towards.x + home[1].xyz * towards.y + home[2].xyz * towards.z); }
ivec2 texelOf(int corner) { return ivec2(corner % ${ACROSS}, corner / ${ACROSS}); }`;
