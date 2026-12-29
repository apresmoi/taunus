import { bridge, hump, rails, village, gravel } from '../../sim/road';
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
  bool pavement = side > 4.;
  vec2 road = vec2(left, station);
  float stones = texture2D(masonry, road / vec2(2.32, 1.65)).b;
  color = vec3(.524, .512, .503) + (stones - .535) * .91 + speck + .06 * (broad - .5);
  color += .039 * (1. - wear);
  if (pavement) {
    vec2 joint = abs(fract(road / .32) - .5);
    float gap = smoothstep(.475, .499, max(joint.x, joint.y));
    color = vec3(.616, .542, .466) + .11 * (broad - .5) + speck - .18 * gap * (1. - smoothstep(9., 29., depth));
  }
  if (pavement) {
    float damp = smoothstep(6.53, 7.26, side + .17 * mottling);
    color *= 1. - .44 * damp;
    color += .22 * (texture2D(masonry, road * .49).g - .5);
  }
  if (abs(station - ${hump}.) < 1.75)
    color = mix(color, vec3(.91, .69, .23), step(.4, fract(left + abs(station - ${hump}.) * .45)) * mottling);
}

void asphalt(bool span, float tracks, float wear) {
  color = span ? vec3(.64, .62, .57) : vec3(.408, .421, .429);
  vec2 road = vec2(left, station);
  float tar = 0.;
  vec4 chips = stonesAt(place.xz, mottling);
#ifndef PHONE
  color += .021 * (noiseAt(road * vec2(7., .08)) - .5);
  float fault = left + 2.31 + .27 * (noiseAt(road * .31) - .5) + .066 * (mottling - .5);
  tar = line(fault, .013) * smoothstep(.51, .68, noiseAt(road * .061));
  color -= .18 * tar;
  float drip = noiseAt(road * vec2(4., 1.53)) + .26 * mottling;
  float oil = smoothstep(.78, .96, drip) * (1. - smoothstep(.08, .44, abs(side - 1.825)));
  color -= vec3(.059, .065, .069) * oil;
  color -= .052 * smoothstep(3.34, 3.68, side) * smoothstep(.19, .34, abs(grit.g));
  float edgeCrack = abs(noiseAt(road * 5.7) + .12 * grit.g - .48);
  color -= .13 * line(edgeCrack, .028) * smoothstep(2.99, 3.62, side) * (1. - smoothstep(4., 14., depth));
  if (station > 1930. && station < 3020.)
    color -= .046 * (1. - smoothstep(.03, .25, tracks)) * smoothstep(.39, .76, noiseAt(road * .033));
#endif
  color += .031 * (mottling - .5) + .056 * wear + .023 * (broad - .5) -
           .024 * (1. - smoothstep(.02, .27, abs(side - 1.825)));
#ifdef PHONE
  if (!span && depth < 24.) age(road, place.xz, tracks, depth, color, chips, tar);
#else
  if (!span) age(road, place.xz, tracks, depth, color, chips, tar);
#endif
  repair(road, broad, color, chips, tar);
  pothole(place, ray, station, color, chips, bump);
  color *= 1. + .95 * (chips.r - .5);
  // The wheels have ground the stones flat in their tracks.
  vec2 rise = (chips.gb - .5) * (.34 + .3 * wear);
  bump *= max(.2, 1. - dot(rise, sun.xz) / sun.y);
#ifndef PHONE
  float seam = left - .46 - .045 * noiseAt(ground * .56) - .008 * mottling;
  color -= .14 * line(seam, .012) * smoothstep(.36, .63, noiseAt(ground * .026));
#endif
  float shine = pow(max(0., dot(reflect(ray, normalize(vec3(-.5 * rise.x, 1., -.5 * rise.y))), sun)), 16.);
  color += vec3(.24, .195, .14) * shine * (.63 + .3 * mottling + .32 * (1. - wear) + tar) +
           vec3(.089, .099, .125) * pow(1. - abs(ray.y), 6.);
  bool yellow = station > 1860. && station < 3070. || station > 4920. || station < 65.;
  float stripe = line(side - 3.46, .068);
  if (yellow)
    stripe = max(stripe, line(side - .12, .055));
  else if (mod(station, 12.) < 4.5)
    stripe = max(stripe, line(left, .065));
  // The paint has gone from the hollows between the stones first, then from the stones.
  float painted = .93 * smoothstep(.0, .3, chips.a + .75 * noiseAt(road * 2.9) + .45 * noiseAt(road * 17.) - .42);
  color = mix(color, yellow && side < 1. ? vec3(.95, .71, .22) : vec3(.93, .91, .83), stripe * painted);
  ${[...bridge, ...rails].map((station) => `color=mix(color,vec3(.17,.15,.13),line(station-${station.toFixed(3)},.075));`).join('\n')}
}

void shoulder(float edge, bool ripio, float wear, float speck) {
  vec3 soil = vec3(.655, .555, .44) + .11 * (broad - .5) + .07 * (mottling - .5);
  if (ripio)
    soil += .11 * wear + .07 * (noiseAt(ground * .7) - .5) +
            .021 * cos(station * 8.976 + left * .4) * (1. - smoothstep(12., 50., depth));
  else
    soil -= .05 *
            (1. - smoothstep(.02, .3, abs(abs(side - 4.76) - .62 + .11 * (noiseAt(ground * vec2(.9)) - .5)))) *
            (.55 + .7 * mottling);
#ifndef PHONE
  // Earth with gravel in it, more of it where the tarmac crumbles away
  vec4 gravel = stonesAt(place.xz * .6, mottling);
  float loose = smoothstep(.42, .6,
                           gravel.a * (.55 + .45 * noiseAt(ground * 1.3)) +
                               (ripio ? .2 * wear : .24 * (1. - smoothstep(3.7, 4.3, side))));
  soil = mix(soil + .5 * (gravel.r - .5) * .12, vec3(.6, .555, .5) * (1. + 1.2 * (gravel.r - .5)), .8 * loose);
  vec2 rise =
      (gravel.gb - .5) * (.16 + .6 * loose) +
      .35 * (vec2(noiseAt(ground * 7. + 3.), noiseAt(ground * 7. + 91.)) - .5) * (1. - smoothstep(5., 22., depth));
  bump = max(.25, 1. - dot(rise, sun.xz) / sun.y);
#else
  soil += speck * .58;
#endif
  vec3 dirt = texture2D(gravelMap, ground * .32).rgb;
  soil += (dirt - vec3(.48, .345, .248)) * 1.85;
  if (ripio) soil -= vec3(.076, .083, .069) * (1. - wear);
  // The tarmac stands a little higher.
  soil *= 1. - .42 * (1. - smoothstep(3.65, 3.7, edge));
  float margin = edge + .62 * (broad - .5) + .27 * (mottling - .5) + .53 * (noiseAt(ground * .095) - .5);
  float grass = smoothstep(4.54, 5.52, margin + .28 * grit.g);
  vec3 pasture =
      mix(vec3(.3, .34, .155), vec3(.78, .68, .365), .5 * broad + .3 * mottling + .2 * noiseAt(ground * .044));
#ifndef PHONE
  float track = abs(side - 14.6 - .51 * sin(station * .22));
  float dry = .45 * broad + .33 * noiseAt(place.xz * .081) + .22 * mottling;
  pasture = mix(vec3(.24, .315, .125), vec3(.73, .62, .32), smoothstep(.21, .79, dry));
  vec2 stalk = mat2(.8, .6, -.6, .8) * place.xz;
  float stems = noiseAt(stalk * vec2(11., 39.) + .67 * mottling);
  pasture += .24 * (stems - .5) + .17 * (noiseAt(stalk * 6.) - .5);
  grass *= smoothstep(.04, .39, track + .19 * (mottling - .5));
  grass *= smoothstep(.065, .24, broad + .18 * mottling);
#endif
  vec3 turf = texture2D(pastureMap, ground * .25).rgb;
  pasture *= vec3(.71, .79, .84) * (.32 + 2.28 * turf.g);
  float post = length(vec2(mod(station, 5.) - 2.5, side - 13.));
  pasture *= .54 + .46 * smoothstep(.05, .52, post);
  color = mix(soil, pasture + speck, grass);
  bump = mix(bump, 1., grass);
#ifndef PHONE
  if (side > 17.) {
    float blend = smoothstep(17., 31., side + 2. * (broad - .5));
    vec3 field = fieldAt(place.xz, depth);
    if (place.y > 1.) {
      vec3 facing = normalize(cross(dFdx(place), dFdy(place)));
      field = mix(field, hillside(facing), smoothstep(1., 4., place.y));
    }
    color = mix(color, field, blend);
  }
#endif
}

void earth() {
  float edge = side + (mottling - .5) * .14 + (broad - .5) * .17;
#ifndef PHONE
  edge += .05 * (noiseAt(ground * 11.) - .5) + .018 * (noiseAt(ground * 41.) - .5);
#endif
  bool village = station >= ${village[0]}. && station < ${village[1]}.;
  bool ripio = station >= ${gravel[0]}. && station < ${gravel[1]}.;
  bool span = station >= ${bridge[0]}. && station <= ${bridge[1]}.;
  float tracks = abs(abs(side - 1.825) - .71);
  float wear = smoothstep(.04, .46, tracks + .056 * (broad - .5));
  float grainSize = texture2D(grain, ground * .168).b - .5;
  float speck = .034 * grainSize + grit.r * .106 + grit.g * .075 + (mottling - .5) * .031;
  if (village)
    paving(speck, wear);
  else if ((edge < 3.65 && !ripio) || (span && side < 5.))
    asphalt(span, tracks, wear);
  else
    shoulder(edge, ripio, wear, speck);
  vec2 tile = vec2(mod(floor(station / 100.), 8.), floor(station / 800.));
  vec2 local = vec2(left / 32. + .5, fract(station / 100.));
  if (side < 15.9) baked = texture2D(shade, (tile + local) / 8.).r;
}
`;
