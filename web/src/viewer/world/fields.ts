// The survey and the mesh use the same local metres, positive west and north.
/** The satellite's colours of the fields, for both halves of a material. */
export const survey = `
uniform sampler2D crops;
vec2 surveyed(vec2 point) { return vec2((21000. - point.x) / 30000., (22000. - point.y) / 27000.); }
// The red band of dry fields is strong in the stretched reflectances. From
// the road much of that soil is hidden by the straw left standing on it.
vec3 toned(vec3 field) {
  float dry = smoothstep(.005, .149, field.r - field.g);
  float value = dot(field, vec3(.28, .59, .13));
  return mix(field, vec3(value) * vec3(1.065, .997, .81), .81 * dry);
}
`;
export const fields = `
${survey}
uniform highp sampler2DArray pastureMap;
vec3 cropAt(vec2 point, vec2 dx, vec2 dy) {
  vec2 uv = surveyed(point);
  vec2 scale = -.758 / vec2(30000., 27000.);
  vec3 field = textureGrad(crops, uv, dx * scale, dy * scale).rgb;
  // A Sentinel pixel covers ten metres. Close to the road use only the
  // broad colour of the crop and let the soil, straw and grass supply detail.
  float nearField = 1. - smoothstep(145., 350., distance(point, eye.xz));
  if (nearField > 0.) field = mix(field, textureLod(crops, uv, 1.54).rgb, nearField * .91);
  return toned(field) + .068 * (grainAt(point * .073, dx * .073, dy * .073) - .5);
}
// What lies between the plants. The scans of turf and of tilled soil only lend their detail: the satellite
// has already seen how the field looks as a whole. Each lies there twice, so that its two metres do not show.
vec3 underfoot(vec2 point, vec3 crop, float green, vec2 dx, vec2 dy) {
  const mat2 turn = mat2(.8, .6, -.6, .8);
  vec2 other = turn * point, across = turn * dx, along = turn * dy;
  float patchy = grainAt(point * .19, dx * .19, dy * .19);
  float drift = grainAt(other * .63, across * .63, along * .63);
  vec3 turf = mix(textureGrad(pastureMap, vec3(point * .5, 0.), dx * .5, dy * .5).rgb,
                  textureGrad(pastureMap, vec3(other * .29, 0.), across * .29, along * .29).rgb, smoothstep(.32, .68, patchy));
  vec4 soil = textureGrad(pastureMap, vec3(other * .41, 1.), across * .41, along * .41);
  soil.gb = (soil.gb - .5) * turn;
  float value = dot(crop, vec3(.28, .59, .13));
  vec3 loam = mix(vec3(.31, .235, .168), vec3(.61, .51, .395), smoothstep(.2, .55, value));
  loam *= (1. + 1.7 * (soil.r - .5)) * clamp(1. + 1.5 * dot(soil.gb, sun.xz), .35, 1.5);
  // Its colours are those of dead stalks on earth. Take how light it is, and a little of the hue.
  vec3 leaves = crop * mix(vec3(turf.g / .241), turf / vec3(.312, .241, .082), .3);
  float cover = smoothstep(.19, .63, .39 * green + .36 * patchy + .3 * drift + .65 * (turf.g - .241));
  return mix(loam, leaves, .27 + .7 * cover);
}
vec3 fieldAt(vec2 point, float distanceToField, vec2 dx, vec2 dy) {
  vec3 crop = cropAt(point, dx, dy);
  crop = mix(crop, vec3(dot(crop, vec3(.28, .59, .13))), .46 * smoothstep(75., 1500., distanceToField));
  float green = smoothstep(-.02, .13, crop.g - crop.r);
  const mat2 turn = mat2(.948, .318, -.318, .948);
  vec2 farm = turn * point;
  vec2 across = turn * dx, along = turn * dy;
  vec2 width = (abs(across) + abs(along)) * vec2(3.7, 1.42);
  float row = mix(farm.x * 3.7, farm.y * 1.42, green) + .18 * grainAt(point * .083, dx * .083, dy * .083);
  float furrow = cos(row * 6.283) * (1. - smoothstep(.16, .55, mix(width.x, width.y, green)));
  float straw = grainAt(farm * vec2(6., 14.), across * vec2(6., 14.), along * vec2(6., 14.));
  float chaff = grainAt(farm * vec2(.67, .21), across * vec2(.67, .21), along * vec2(.67, .21)) - .5;
  float close = 1. - smoothstep(26., 74., distanceToField);
  vec3 ground = close > 0. ? underfoot(point, crop, green, dx, dy) : crop;
  crop += (.024 + .046 * straw) * furrow + .11 * (straw - .5) + .16 * (grainAt(farm * 1.4, across * 1.4, along * 1.4) - .5);
  crop += .147 * (1. - green) * chaff * (1. - smoothstep(70., 280., distanceToField));
  return mix(crop, ground, close);
}
float mistAt(float d, vec3 ray) {
  float thickness = .000084 * d + .37 * (1. - exp(-.00165 * d));
  return 1. - exp(-thickness * (1. + .44 * pow(max(0., dot(ray, sun)), 3.)));
}
`;
