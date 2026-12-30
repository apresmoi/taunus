import { gravel } from './gravel';
import { bridge, hump, length, rails } from '../../sim/road';

const tiles = length > 6400 ? 16 : 8;
export const earth = `
vec3 outcrop(vec3 facing) {
  vec3 weight = facing * facing;
  weight *= weight;
  weight /= dot(weight, vec3(1.));
  vec3 point = place * .29;
  point.y += .17 * broad + .037 * mottling;
  vec3 across = texture2D(cliff, point.zy).rgb;
  vec3 top = texture2D(cliff, point.xz).rgb;
  vec3 along = texture2D(cliff, point.xy).rgb;
  vec3 stone = across * weight.x + top * weight.y + along * weight.z;
  vec3 slope = weight.x * vec3(0., across.b - .5, across.g - .5)
             + weight.y * vec3(top.g - .5, 0., top.b - .5)
             + weight.z * vec3(along.g - .5, along.b - .5, 0.);
  float incidence = dot(normalize(facing + 2.6 * slope), sun);
  bump = .38 + .74 * max(0., incidence);
  vec3 mineral = mix(vec3(.78, .79, .78), vec3(1.12, .98, .81), broad);
  return mineral * (.39 + 1.45 * (stone.r - .42) + .11 * (mottling - .5));
}
// Sample all three planes at grazing angles, where the long edge of
// the embankment can project to less than a pixel.
vec3 hillside(vec3 facing) {
  vec3 weight = facing * facing;
  vec3 point = place * .57;
  vec3 turf = texture2D(pastureMap, point.yz).rgb * weight.x
             + texture2D(pastureMap, point.xz).rgb * weight.y
             + texture2D(pastureMap, point.xy).rgb * weight.z;
  float tussock = noiseAt(point.xy * 6.) * .46 + noiseAt(point.zy * 8.) * .54;
  float exposure = noiseAt(point.xy * .91) * .43 + tussock * .24 + noiseAt(point.zy * .73) * .33;
  float cover = smoothstep(.34, .62, exposure + .38 * (abs(facing.y) - .57));
  vec3 grass = mix(vec3(.24, .28, .127), vec3(.52, .463, .245), noiseAt(point.xz * .28));
  vec3 stone = outcrop(facing);
  bump = mix(bump, .76 + .28 * max(0., dot(facing, sun)), cover);
  // Fine gravel and dry blades fill the intervals between tussocks.
  vec2 face = vec2(station, place.y + side * .19);
  float grit = texture2D(pastureMap, face * .67, -2.).g;
  float fleck = texture2D(cliff, face * .44, -2.).r;
  float chips = texture2D(grain, face * .094, -1.).r;
  return mix(stone, grass * (.25 + 2.64 * turf.g), cover) + .16 * (tussock - .5)
       + .58 * (grit - .24) + .52 * (fleck - .42) + .136 * (chips - .5);
}
void bank() {
  vec3 facing = normalize(cross(dFdx(place), dFdy(place)));
  color = hillside(facing);
}
void rock() {
  vec3 facing = normalize(cross(dFdx(place), dFdy(place)));
  color = outcrop(facing) * (.69 + .52 * paint.g);
}
void paving(float speck, float wear) {
  bool pavement = side > bed.x;
  vec2 road = vec2(left, station);
  float stones = texture2D(masonry, road / vec2(2.32, 1.65)).b;
  color = vec3(.524, .512, .503) + (stones - .535) * .91 + speck + .06 * (broad - .5);
  color += .039 * (1. - wear);
  float joint = (1. - smoothstep(.32, .49, stones)) * (1. - smoothstep(9., 24., depth));
  color = mix(color, mix(vec3(.327, .242, .166), vec3(.256, .331, .134), smoothstep(.46, .79, broad + .32 * grit.g)), joint);
  bump *= 1. - .54 * joint;
  if (pavement) {
    vec2 joint = abs(fract(road / .32) - .5);
    float gap = smoothstep(.475, .499, max(joint.x, joint.y));
    color = vec3(.616, .542, .466) + .11 * (broad - .5) + speck - .18 * gap * (1. - smoothstep(9., 29., depth));
  }
  if (pavement) {
    float damp = smoothstep(border.x - .87, border.x - .14, side + .17 * mottling);
    color *= 1. - .44 * damp;
    color += .22 * (texture2D(masonry, road * .49).g - .5);
  }
  if (abs(station - ${hump}.) < 1.75)
    color = mix(color, vec3(.91, .69, .23), step(.4, fract(left + abs(station - ${hump}.) * .45)) * mottling);
}

${gravel}

void asphalt(bool span, float tracks, float wear, float edge) {
  vec2 road = vec2(left, station);
  float worn = clamp(bed.y + .35 * (noiseAt(road * vec2(.08, .015)) - .5), 0., 1.);
  float margin = bed.x - edge;
  float lane = side - bed.x * .5;
  vec4 chips = stonesAt(place.xz, mottling);
  float tar = 0.;
  color = mix(vec3(.239, .243, .249), vec3(.526, .528, .514), worn);
  color += .039 * (mottling - .5) + .042 * (broad - .5) + .041 * wear;
  if (span) {
    float joint = line(mod(station, 4.8) - 2.4, .019);
    color = vec3(.643, .625, .587) - .095 * joint - .07 * (1. - wear) + .054 * (broad - .5);
    color += .048 * (noiseAt(road * vec2(1.1, 76.)) - .5) + .09 * (texture2D(masonry, road * .53).g - .43);
    chips = mix(chips, vec4(.5), .55);
  } else {
    float bleed = noiseAt(road * vec2(1.1, .28)) + .24 * (mottling - .5) + .13 * grit.g;
    tar = smoothstep(.53, .84, bleed) * (1. - wear) * (.27 + .73 * worn);
    color -= (.073 + .061 * (chips.r - .5)) * tar;
#ifndef PHONE
    color += .025 * (noiseAt(road * vec2(7., .08)) - .5);
    float fault = left + bed.x * .63 + .27 * (noiseAt(road * .31) - .5) + .066 * (mottling - .5);
    float seal = line(fault, .013) * smoothstep(.51, .68, noiseAt(road * .061)) * worn;
    tar = max(tar, seal);
    color -= .135 * seal;
    float drip = noiseAt(road * vec2(4., 1.53)) + .26 * mottling;
    float oil = smoothstep(.76 - .26 * traffic.y, .96, drip) * (1. - smoothstep(.08, .44, abs(lane)));
    color -= vec3(.104, .111, .119) * oil * (.31 + 1.17 * traffic.y);
    tar = max(tar, oil * traffic.y);
    float edgeCrack = abs(noiseAt(road * 5.7) + .12 * grit.g - .48);
    color -= .24 * worn * line(edgeCrack, .028) * (1. - smoothstep(.02, .79, margin)) * (1. - smoothstep(4., 14., depth));
    float old = abs(abs(lane + .53 * (noiseAt(road * .043) - .5)) - .728);
    color -= .091 * (1. - smoothstep(.04, .115, old)) * smoothstep(.62, .86, noiseAt(road * .083));
    patches(road, worn, color, chips, tar);
#endif
    if (worn > .18 && depth < 68.) age(road, place.xz, tracks, worn, color, chips, tar);
    repair(road, broad, color, chips, tar);
    pothole(place, ray, station, color, chips, bump);
  }
  color *= 1. + (.68 + .55 * worn) * (chips.r - .5);
  vec2 rise = (chips.gb - .5) * (.25 + .3 * wear + .14 * worn);
  bump *= max(.2, 1. - dot(rise, sun.xz) / sun.y);
  float shine = pow(max(0., dot(reflect(ray, normalize(vec3(-.5 * rise.x, 1., -.5 * rise.y))), sun)), 19.);
  color += vec3(.23, .195, .14) * shine * (.43 + .31 * mottling + .36 * (1. - wear) + tar) +
           vec3(.076, .089, .114) * pow(1. - abs(ray.y), 6.);
  float stripe = line(side - bed.x + .19, .068) * lines.x;
  float dash = 1. - step(4.5, mod(station, 12.));
  float yellow = max(lines.z, lines.w);
  if (yellow > .5) {
    float passing = left > 0. ? lines.z : lines.w;
    stripe = max(stripe, line(side - .12, .055) * max(dash, 1. - passing * (1. - min(lines.z, lines.w))));
  } else stripe = max(stripe, line(left, .065) * dash * lines.y);
  float scrub = .19 * (1. - wear) + .25 * traffic.y + .34 * (1. - smoothstep(.04, .4, margin));
  float painted = .94 * smoothstep(-.08, .26, chips.a + .65 * noiseAt(road * 2.9) + .39 * noiseAt(road * 17.)
                                   - worn * (.93 + scrub) + .14);
  color = mix(color, yellow > .5 && side < 1. ? vec3(.95, .71, .22) : vec3(.93, .91, .83), stripe * painted);
  float blown = smoothstep(.24, .94, .27 * mottling + .19 * grit.b + broad * .42 + .29 * bed.z);
  float dust = max(blown * (1. - smoothstep(.0, .23 + .57 * worn, margin)), traffic.x * traffic.x * (.35 + .49 * (1. - wear) + .46 * blown));
  // Across the end of the paving, each wheel carries the fines a little farther than the last.
  float dragged = smoothstep(.82, 1., traffic.x + .17 * (broad - .5) + .12 * (mottling - .5)
                               + .13 * (1. - wear) + .075 * grit.r);
  vec3 earth = vec3(.64, .565, .474) + .12 * (mottling - .5) + .28 * (chips.r - .5);
  color = mix(color, earth + .091 * dragged, max(min(.86, dust), dragged));
  ${[...bridge, ...rails].map((station) => `color=mix(color,vec3(.17,.15,.13),line(station-${station.toFixed(3)},.075));`).join('\n')}
}

void earth() {
  float edge = side + (mottling - .5) * .137 + (broad - .5) * .19;
#ifndef PHONE
  edge += .051 * (noiseAt(ground * 11.) - .5) + .027 * (noiseAt(ground * 41.) - .5);
#endif
  edge = mix(side, edge, .13 + 1.18 * bed.y) + bed.y * .34 * smoothstep(.59, .83, broad + .23 * mottling);
  bool unpaved = surfaceType.w + .69 * (broad - .5) + .23 * (mottling - .5) > .5;
  float tracks = abs(abs(side - bed.x * .5) - .71);
  float wear = smoothstep(.04, .46, tracks + .056 * (broad - .5));
  float speck = grit.r * .106 + grit.g * .075 + (mottling - .5) * .031;
  if (surfaceType.z > .5 && side < max(border.x, bed.x))
    paving(speck, wear);
  else if (!unpaved && (edge < bed.x || (surfaceType.y > .5 && side < max(bed.x, border.x))))
    asphalt(surfaceType.y > .5, tracks, wear, edge);
  else
    soil(edge, unpaved, speck);
  // Let the satellite colours take over before the edge of the graded strip.
  float start = max(border.y, 15.);
  if (side > start) {
    float blend = smoothstep(start, 30., side + 2. * (broad - .5));
    vec3 field = fieldAt(place.xz, depth);
#ifndef PHONE
    vec3 facing = normalize(cross(dFdx(place), dFdy(place)));
    if (abs(facing.y) < .94) field = mix(field, hillside(facing), smoothstep(.06, .25, 1. - abs(facing.y)));
#endif
    color = mix(color, field, blend);
  }
  wheelPrints();
  vec2 tile = vec2(mod(floor(station / 100.), ${tiles}.), floor(station / ${tiles * 100}.));
  vec2 local = vec2(left / 32. + .5, fract(station / 100.));
  if (side < 15.9) baked = texture2D(shade, (tile + local) / ${tiles}.).r;
}
`;
