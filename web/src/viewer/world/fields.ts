// The sky plane and the outer edge of the road mesh meet at the same world
// coordinates. Estimated row spacing and colour reflect stubble and standing crops.
export const fields = `
vec3 fieldAt(vec2 point, float distanceToField) {
  vec2 farm = mat2(.96, .28, -.28, .96) * point;
  float variation = noiseAt(point * .083);
  float parcel = noiseAt(farm * vec2(.008, .012) + .04 * variation);
  float dry = smoothstep(.26, .69, parcel + .16 * (variation - .5));
  vec3 crop = mix(vec3(.31, .39, .175), vec3(.71, .59, .325), dry);
  crop = mix(crop, vec3(.49, .365, .235), smoothstep(.7, .84, parcel));
  float row = farm.x * 1.36 + .18 * variation;
  float furrow = cos(row * 6.283) * (1. - smoothstep(.16, .55, fwidth(row)));
  float stubble = noiseAt(farm * vec2(6., 14.));
  crop += (.024 + .046 * stubble) * furrow + .11 * (stubble - .5) + .16 * (variation - .5) + .15 * (noiseAt(farm * 1.4) - .5);
  return mix(crop, vec3(.65, .66, .575), 1. - exp(-distanceToField * .00215));
}
`;
