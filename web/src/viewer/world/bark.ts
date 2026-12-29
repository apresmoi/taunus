// The four scans repeat at their measured scale along the centreline of each limb.
export const bark = `
void barkSkin() {
  vec2 tile = vec2(mod(info.x, 2.), floor(info.x * .5));
  vec2 skin = (tile + .003 + fract(coords) * .994) * .5;
  vec3 wood = textureGrad(bluegum, skin, dFdx(coords) * .5, dFdy(coords) * .5).rgb;
  if (info.x < 1.5) {
    float fibre = dot(wood, vec3(.3, .55, .15));
    vec2 grain = coords * vec2(13., 2.2);
    float peel = noiseAt(grain + fibre * .63);
    float streak = noiseAt(grain * vec2(4.8, 1.5) + peel);
    float exposure = smoothstep(.07, 2.45, info.y + 1.8 * peel - .93);
    float fresh = smoothstep(.26, .69, peel + .27 * streak - .12);
    vec3 smoothBark = mix(vec3(.48, .362, .286), vec3(.87, .861, .79), fresh);
    float ridges = smoothstep(.08, .28, streak + fibre * .24);
    wood = mix(wood * 1.18, smoothBark * (.49 + 1.34 * fibre) * (.56 + .44 * ridges), exposure);
  }
  color *= wood * (1. - .44 * exp(-max(0., info.y) * 2.7));
}
`;
