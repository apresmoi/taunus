// Estimated parcel dimensions and row spacing in metres. The planted strips
// and the horizon plane sample the same patch of land in world coordinates.
export const fields = `
vec2 farmAt(vec2 point) {
  return mat2(.96, .28, -.28, .96) * point;
}
vec3 cropAt(vec2 point) {
  vec2 farm = farmAt(point);
  float patchiness = noiseAt(point * .062);
  float parcel = noiseAt(floor(farm / vec2(94., 153.) + .008 * patchiness));
  float dry = smoothstep(.25, .71, parcel + .28 * (patchiness - .5));
  vec3 crop = mix(vec3(.26, .336, .148), vec3(.638, .515, .292), dry);
  crop = mix(crop, vec3(.38, .267, .178), smoothstep(.74, .85, parcel));
  return crop + .13 * (patchiness - .5) + .115 * (noiseAt(farm * .014) - .5);
}
vec3 fieldAt(vec2 point, float distanceToField) {
  vec2 farm = farmAt(point);
  float row = farm.x * 1.36 + .18 * noiseAt(point * .083);
  float furrow = cos(row * 6.283) * (1. - smoothstep(.16, .55, fwidth(row)));
  float stubble = noiseAt(farm * vec2(6., 14.));
  vec3 crop = cropAt(point) + (.024 + .046 * stubble) * furrow + .11 * (stubble - .5) + .16 * (noiseAt(farm * 1.4) - .5);
  return mix(crop, vec3(.56, .6, .55), 1. - exp(-distanceToField * .00196));
}
`;
