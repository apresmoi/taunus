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
  gl_FragColor = vec4(paint * mix(vec3(.39, .475, .61), vec3(1.08, 1.025, .94), light), 1.);
}
void tuft() {
  vec4 leaf = texture2D(atlas, coords);
  coverage = smoothstep(.09, .55, leaf.a);
  if (coverage < .01) discard;
#ifdef PHONE
  color *= .7 + .4 * mottling;
#else
  float tip = 1. - coords.y * 4.;
  color *= (.72 + .48 * tip + .34 * mottling) * mix(vec3(.71, .91, .68), vec3(1.1, 1.02, .94), broad);
#endif
  color *= leaf.rgb;
}
`;
