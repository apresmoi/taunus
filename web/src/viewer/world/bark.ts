// Estimated colours and grain widths. Sample the unrotated tree so the skin
// continues across joints and the pale scars follow the rise of the trunk.
export const bark = `
void barkSkin() {
  vec2 skin = info.xz + info.y * vec2(.083, -.057);
  float marbling = noiseAt(skin * 4. + info.y * .24);
#ifdef PHONE
  color *= mix(vec3(.41, .32, .23), vec3(.81, .75, .65), marbling);
#else
  float curl = noiseAt(skin * 13. + info.y * .65);
  vec2 fibre = skin + .037 * curl + .08 * marbling;
  float grain = noiseAt(fibre * 72. + info.y * 1.9);
  float ridges = noiseAt(fibre * 28. + info.y * 1.3);
  float stain = marbling + .26 * curl + .12 * ridges + .05 * grain;
  vec3 wood = mix(vec3(.39, .37, .34), vec3(.68, .49, .37), smoothstep(.38, .43, stain));
  wood = mix(wood, vec3(.7, .67, .61), smoothstep(.5, .54, stain));
  wood = mix(wood, vec3(.89, .81, .68), smoothstep(.76, .8, stain));
  if (kind == PLANE) {
    float scale = stain + .51 * noiseAt(info.xy * 5. + info.z * 4.);
    wood = mix(vec3(.36, .34, .23), vec3(.73, .7, .56), smoothstep(.82, .87, scale));
    wood += .14 * smoothstep(1.1, 1.14, scale);
  }
  float foot = kind == OAK ? 1. : 1. - smoothstep(.23, .64, info.y - .52 * stain);
  vec3 furrows = vec3(.37, .29, .235) * (.58 + .51 * grain + .38 * ridges);
  wood = mix(wood, furrows, foot);
  float knot = noiseAt(vec2(skin.x + skin.y, info.y * .55) * 6.) + .14 * curl;
  wood *= 1. - .62 * smoothstep(.96, 1.04, knot);
  float relief = .075 * grain + .19 * ridges + .32 * foot * grain + .1 * step(.76, stain);
  vec3 across = dFdx(place), down = dFdy(place);
  float slope = dot(normalize(across), sun) * dFdx(relief) + dot(normalize(down), sun) * dFdy(relief);
  color *= wood * (1. + .14 * (grain - .5) - clamp(slope, -.23, .26));
#endif
}
`;
