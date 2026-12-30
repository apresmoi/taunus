// The survey and the mesh use the same local metres, positive west and north.
export const fields = `
uniform sampler2D crops;
vec3 cropAt(vec2 point) {
  vec2 uv = vec2((21000. - point.x) / 30000., (22000. - point.y) / 27000.);
  vec3 field = texture2D(crops, uv, -.4).rgb;
  // The red band of dry fields is strong in the stretched reflectances. From
  // the road much of that soil is hidden by the straw left standing on it.
  float dry = smoothstep(.005, .149, field.r - field.g);
  float value = dot(field, vec3(.28, .59, .13));
  field = mix(field, vec3(value) * vec3(1.065, .997, .81), .81 * dry);
  return field + .068 * (noiseAt(point * .073) - .5);
}
vec3 fieldAt(vec2 point, float distanceToField) {
  vec3 crop = cropAt(point);
  crop = mix(crop, vec3(dot(crop, vec3(.28, .59, .13))), .46 * smoothstep(75., 1500., distanceToField));
  float green = smoothstep(-.02, .13, crop.g - crop.r);
  vec2 farm = mat2(.948, .318, -.318, .948) * point;
  float row = mix(farm.x * 3.7, farm.y * 1.42, green) + .18 * noiseAt(point * .083);
  float furrow = cos(row * 6.283) * (1. - smoothstep(.16, .55, fwidth(row)));
  float straw = noiseAt(farm * vec2(6., 14.));
  float chaff = smoothstep(.92, .99, cos(farm.x * .86 + .22 * noiseAt(point * .01)));
  crop += (.024 + .046 * straw) * furrow + .11 * (straw - .5) + .16 * (noiseAt(farm * 1.4) - .5);
  return crop + .055 * (1. - green) * chaff * (1. - smoothstep(70., 280., distanceToField));
}
float mistAt(float d, vec3 ray) {
  float thickness = .000084 * d + .37 * (1. - exp(-.00165 * d));
  return 1. - exp(-thickness * (1. + .44 * pow(max(0., dot(ray, sun)), 3.)));
}
`;
