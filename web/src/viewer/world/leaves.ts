export const leaves = `
// Measured alpha quantiles of the downsampled Cycles renders, interpolated between mip levels.
float treeCoverage(float alpha, vec2 pixels) {
  vec2 span = max(abs(dFdx(pixels)), abs(dFdy(pixels)));
  float level = clamp(log2(max(1., max(span.x, span.y))), 0., 7.);
  float threshold = .45 - .015 * level;
  threshold -= .17 * smoothstep(5., 7., level);
  return smoothstep(.055, .945, .5 * alpha / threshold);
}
void portrait() {
  vec4 tree = texture2D(portraits, coords);
#ifndef PHONE
  vec4 next = texture2D(portraits, coords + vec2(info.y, 0.));
  tree = mix(tree, next, smoothstep(.12, .88, info.x));
#endif
  float opacity = treeCoverage(tree.a, coords * vec2(textureSize(portraits, 0)));
  if (tree.a < .035) discard;
  gl_FragColor = vec4(mix(tree.rgb / max(.08, tree.a), air(ray), 1. - exp(-depth * .00089)),
                      floor(coverage * opacity * 4. + .5) * .25);
}
void leaves() {
  // Keep even grazing sprays below the first mip shared with another tile.
  vec2 gradientX = clamp(dFdx(coords), -.007, .007);
  vec2 gradientY = clamp(dFdy(coords), -.007, .007);
  vec4 leaf = textureGrad(atlas, coords, gradientX, gradientY);
  if (leaf.a < .075) discard;
  vec2 pixels = max(abs(gradientX), abs(gradientY)) * vec2(textureSize(atlas, 0));
  float threshold = .49 - .022 * log2(max(1., max(pixels.x, pixels.y)));
  float opacity = smoothstep(.055, .945, .5 * leaf.a / threshold);
  vec3 glow = vec3(.78, .66, .13) * pow(max(0., dot(ray, sun)), 4.);
  vec3 reflected = leaf.rgb / max(.09, leaf.a);
  color *= reflected * (1. + glow * info.y);
  color *= vec3(1.07, 1.04, .84);
  gl_FragColor = vec4(mix(color, air(ray), 1. - exp(-depth * .00089)), floor(coverage * opacity * 4. + .5) * .25);
}
`;
