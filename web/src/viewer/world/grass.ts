export const grass = `
// Only the tips near the car need a second shadow lookup. The ground
// underneath already gets the wider penumbra and ambient occlusion.
float carOnGrass() {
#ifndef PHONE
  if (withCar && depth < 22.) {
    vec3 at = (carMatrix * vec4(place, 1.)).xyz;
    if (all(lessThan(abs(at - .5), vec3(.5))))
      return step(at.z - .0014, texture2D(carMap, at.xy).r);
  }
#endif
  return 1.;
}
void blade() {
  float light = texture(depthMap, (sunMatrix * vec4(place, 1.)).xyz - vec3(0., 0., .001));
  light *= carOnGrass();
  gl_FragColor = vec4(paint * mix(vec3(.32, .398, .575), vec3(1.132, 1.075, .985), light), 1.);
}
void tuft() {
  vec4 leaf = texture2D(meadowMap, coords, -.42);
  coverage = smoothstep(.065, .49, leaf.a);
  if (coverage < .01) discard;
  float tip = 1. - fract(coords.y * (station < 0. ? 8. : 4.));
  if (station < 0.) {
    float stalk = leaf.g / max(.25, leaf.a);
    if (station < -1.5)
      color = leaf.rgb / max(.25, leaf.a) * (.59 + .34 * tip + .17 * noiseAt(place.xz * .49)) * vec3(.96, .89, .91);
    else
      color = cropAt(place.xz) * (.46 + .61 * stalk + .32 * tip);
    return;
  }
  broad = noiseAt(ground * .32);
  mottling = noiseAt(ground * 2.7);
  float ditch = 1. - smoothstep(.6, 2.3, abs(side - border.x - mix(2.56, 1.64, surfaceType.w)));
  float wire = 1. - smoothstep(.4, 2., abs(side - border.y));
  float drying = smoothstep(.13, .86, .52 * broad + .48 * noiseAt(place.xz * .064) + .24 * wire - .18 * ditch);
  vec3 stem = leaf.rgb / max(.19, leaf.a);
  color *= stem * mix(vec3(.74, .87, .57), vec3(1.19, 1.01, .92), drying);
  if (station > 3600. && station < 3720. && left < -5.) color *= vec3(.77, 1.16, .72);
  color *= .52 + .58 * tip + .21 * mottling;
}
`;
