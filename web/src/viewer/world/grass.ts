import { burnt, COVERS } from '../../sim/land';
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
// A leaf has a midrib and a pair of curved margins. The two halves bend at the
// same point as their geometry. At a distance only the silhouette survives.
float herb(inout vec3 leaf) {
  vec2 p = info.xy;
  float part = floor(coords.y + .5);
  float edge = abs(p.x);
  float fleck = .0;
  if (depth < 7.) fleck = textureLod(grain, place.xz * .89 + place.y * .93, .0).r - .5;
  float alpha = 1.;
  if (part > .5 && part < 4.5) {
    float t = p.y * .5 + .5 * mod(part + 1., 2.);
    float teeth = fract(t * 11. - .63 * edge);
    float width = sqrt(max(.0, 4. * t * (1. - t)));
    width *= part > 2.5 ? .68 + .31 * teeth : .92 + .07 * teeth;
    alpha = smoothstep(-.05, .05, width - edge + .054 * fleck);
    float vein = (1. - smoothstep(.0, .064, edge)) + .41 * (1. - smoothstep(.0, .081, teeth));
    leaf *= .9 + .29 * p.x + .49 * vein + .24 * fleck;
    leaf += vec3(.047, .043, .015) * vein;
  } else if (part == 5.) {
    float radius = length(vec2(p.x, (p.y - .54) * 1.92));
    alpha = 1. - smoothstep(.82, 1., radius);
    leaf *= .73 + .28 * p.y + .12 * edge + .16 * fleck;
  } else if (part == 6.) {
    // The darker veins meet in the throat below five flared lobes.
    vec2 petal = vec2(p.x, 2. * p.y - 1.);
    float turn = atan(petal.y, petal.x);
    float rim = .84 + .127 * cos(5. * turn + .72);
    float radius = length(petal);
    alpha = 1. - smoothstep(rim - .075, rim, radius);
    leaf *= .42 + .65 * smoothstep(.04, .79, radius) + .107 * cos(10. * turn) + .17 * fleck;
    leaf += vec3(.41, .29, .18) * (1. - smoothstep(.035, .176, radius));
  } else if (part == 7.) {
    float hair = sin(p.x * 19. + p.y * 6.);
    alpha = smoothstep(-.19, .12, .97 - edge - .52 * p.y + .36 * hair + .12 * fleck);
    leaf *= .74 + .21 * p.y + .17 * fleck + .19 * hair;
  } else if (part == 8.) {
    alpha = smoothstep(-.08, .07, sin(p.y * 3.14) - edge);
    leaf *= .74 + .22 * p.x + .19 * fleck;
  } else if (part == 9.) {
    // Each silk in the plume bends outwards and ends at a different height.
    float strand = p.x + .16 * p.y * p.y;
    float hair = sin(49. * strand + 2. * sin(13. * strand + coords.x));
    float end = .69 + .14 * hair + .11 * sin(23. * strand) + .16 * fleck;
    float fan = smoothstep(-.21, .21, .76 - edge + .17 * hair + .31 * fleck);
    alpha = fan * (1. - smoothstep(end - .18, end + .08, p.y)) * (.75 + .21 * hair);
    leaf *= .82 + .14 * hair + .19 * p.y + .21 * fleck;
  } else leaf *= .93 + .12 * p.x + .16 * fleck;
  return alpha;
}
void blade() {
  float light = texture(depthMap, (sunMatrix * vec4(place, 1.)).xyz - vec3(0., 0., .001));
  light *= carOnGrass();
  vec3 leaf = paint * mix(vec3(.32, .398, .575), vec3(1.132, 1.075, .985), light);
  if (kind == HERB) {
    coverage = herb(leaf);
    float through = max(.0, dot(ray, sun));
    leaf *= .62 + .41 * smoothstep(.02, .57, coords.x) + .38 * light * through * through;
    leaf = mix(leaf, air(ray), mistAt(depth, ray));
  }
  coverage *= smoothstep(.13, .51, depth);
  if (coverage < .01) discard;
  gl_FragColor = vec4(leaf, coverage);
}
float grassDryness() {
  float ditch = 1. - smoothstep(.6, 2.3, abs(side - border.x - mix(2.56, 1.64, surfaceType.w)));
  float wire = 1. - smoothstep(.4, 2., abs(side - border.y));
  return smoothstep(.13, .86, .52 * broad + .48 * grainAt(place.xz * .064, pixelX.xz * .064, pixelY.xz * .064) + .24 * wire - .18 * ditch);
}
void tuft() {
  vec4 leaf = texture2D(meadowMap, coords, -.42);
  coverage = smoothstep(.065, .49, leaf.a) * smoothstep(.15, .56, depth);
  float tip = info.z;
  if (station < -1.5) coverage *= 1. - smoothstep(.83, 1., abs(left > 2. ? left - 4. : left) + .3 * (noiseAt(place.xz * 7. + place.y * 13.) - .5));
  // The pictures end in a straight line at the soil. Here some stems come out of it higher than others.
  else coverage *= smoothstep(.0, .07, tip - .11 * noiseAt(place.xz * 31.));
  if (coverage < .01) discard;
  if (station < 0.) {
    vec3 stalk = leaf.rgb / max(.25, leaf.a);
    float light = .56 + .47 * tip + .19 * noiseAt(place.xz * .49);
    mottling = noiseAt(place.xz * 2.7);
    if (station < -1.5) {
      // The mean colours of stubble, maize, wheat and soy in the picture. The satellite says what they are like in this field.
      const vec3 means[4] = vec3[4](vec3(.80, .72, .58), vec3(.33, .43, .22), vec3(.66, .61, .41), vec3(.29, .42, .19));
      vec3 seen = paint / means[int(-station) - 2];
      float value = dot(seen, vec3(.28, .59, .13));
      color = stalk * light * clamp(value, .62, 1.1) * mix(vec3(1.), seen / value, .36);
    } else color = paint * (.69 + .41 * tip + .15 * mottling) * mix(vec3(.55 + 1.05 * stalk.g), stalk * 2.1, .4);
    return;
  }
  broad = noiseAt(ground * .32);
  mottling = noiseAt(ground * 2.7);
  float drying = grassDryness();
  vec3 stem = leaf.rgb / max(.19, leaf.a);
  color *= stem * mix(vec3(.74, .87, .57), vec3(1.19, 1.01, .92), drying);
  if (station > ${burnt[0]}. && station < ${burnt[1]}. && left < -5.) color *= vec3(.77, 1.16, .72);
  float cover = floor(border.z + .5);
  if (cover == ${COVERS.indexOf('grazed')}. || cover == ${COVERS.indexOf('mown')}.) color *= vec3(.79, 1.03, .74);
  color *= .52 + .58 * tip + .21 * mottling;
}
`;
