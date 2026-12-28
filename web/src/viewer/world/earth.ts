import { bridge, hump, rails, village, gravel } from '../../sim/road';
export const earth = `
void rock() {
  vec2 rock = vec2(station + .32 * left, place.y * 2.7 + .18 * station + .41 * noiseAt(ground * .2));
  float strata = noiseAt(rock * 1.7) + .36 * noiseAt(rock * 5.);
  float bedding = fract(rock.y * .51 + .36 * broad + .14 * mottling);
  float fissure = abs(noiseAt(rock * vec2(1.3, .19)) - .5);
  color *= .61 + .41 * strata + .34 * grit.r - .25 * smoothstep(.73, .98, bedding) -
           .29 * (1. - smoothstep(.0, .039, fissure));
}
void paving(float speck, float wear) {
  bool pavement = side > 4.;
  vec2 block = vec2(left, station) / (pavement ? vec2(.32) : vec2(.29, .17));
  float close = 1. - smoothstep(9., 29., depth);
  if (!pavement) {
    block.y += .17 * noiseAt(ground * 1.2) + .06 * mottling;
    block.x += noiseAt(vec2(floor(block.y), .4)) * 3. + .12 * broad + .11 * grit.r;
  }
  vec2 local = fract(block) - .5;
  vec2 joint = abs(local);
  float stone = noiseAt(floor(block));
  float rim = pavement ? max(joint.x, joint.y) : length(max(joint - .28, 0.)) + .28;
  float roundness = smoothstep(.31, .51, rim);
  color = (pavement ? vec3(.64, .55, .46) : vec3(.52, .506, .485)) + .18 * (stone - .5) + speck * 1.45;
  color += close * (roundness * (.16 * local.x - .19 * local.y) - .21 * smoothstep(.43, .51, rim + .044 * grit.x));
  color += .072 * (1. - wear) * (1. - roundness * close) + .068 * (broad - .5);
  if (abs(station - ${hump}.) < 1.75)
    color = mix(color, vec3(.91, .69, .23), step(.4, fract(left + abs(station - ${hump}.) * .45)) * mottling);
}

void asphalt(bool span, float tracks, float wear) {
  color = span ? vec3(.64, .62, .57) : vec3(.425, .422, .414);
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
  if (!span) age(road, place.xz, tracks, depth, color, chips, tar);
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
           vec3(.074, .083, .099) * pow(1. - abs(ray.y), 6.);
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
  // The tarmac stands a little higher.
  soil *= 1. - .42 * (1. - smoothstep(3.65, 3.7, edge));
  float grass = smoothstep(4.8, 5.75, edge + .46 * broad + .25 * mottling);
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
  color = mix(soil, pasture + speck, grass);
  bump = mix(bump, 1., grass);
#ifndef PHONE
  if (side > 17.) {
    float blend = smoothstep(17., 31., side + 2. * (broad - .5));
    color = mix(color, fieldAt(place.xz, depth), blend);
  }
#endif
}

void earth() {
  float edge = side + (mottling - .5) * .14 + (broad - .5) * .17 + .05 * (noiseAt(ground * 11.) - .5) +
               .018 * (noiseAt(ground * 41.) - .5);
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
