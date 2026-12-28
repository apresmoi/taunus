export const leaves = `
void portrait() {
  vec4 tree = texture2D(portraits, coords);
  if (tree.a < .12) discard;
  gl_FragColor = vec4(mix(tree.rgb / max(.32, tree.a), air(ray), 1. - exp(-depth * .00089)),
                      coverage * smoothstep(.12, .52, tree.a));
}
void leaves() {
  vec4 leaf = texture2D(atlas, coords);
  if (leaf.a < .14) discard;
#ifdef PHONE
  float light = 1.;

  color *= leaf.rgb * .95;
#else
  float light = depth < 39. ? mix(visibility(place), 1., smoothstep(28., 39., depth)) : 1.;
  float glow = pow(max(0., dot(ray, sun)), 3.);
  color *= leaf.rgb * (.71 + .42 * noiseAt(place.xz * .32) + vec3(.45, .41, .16) * glow);
#endif
  color *= mix(vec3(.59, .625, .69), vec3(1.08, 1.025, .94), light);
  gl_FragColor = vec4(mix(color, air(ray), 1. - exp(-depth * .00089)), coverage * smoothstep(.14, .61, leaf.a));
}
`;
