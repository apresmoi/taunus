import { gravel } from './gravel';
import { bridge, hump, length, rails } from '../../sim/road';

const tiles = length > 6400 ? 16 : 8;
export const earth = `
float roadNoise(vec2 road, vec2 scale) {
  return grainAt(road * scale, roadX * scale, roadY * scale);
}
vec3 outcrop(vec3 facing) {
  vec3 weight = facing * facing;
  weight *= weight;
  weight /= dot(weight, vec3(1.));
  vec3 point = place * .29;
  point.y += .17 * broad + .037 * mottling;
  vec3 across = textureGrad(cliff, point.zy, pixelX.zy * .29, pixelY.zy * .29).rgb;
  vec3 top = textureGrad(cliff, point.xz, pixelX.xz * .29, pixelY.xz * .29).rgb;
  vec3 along = textureGrad(cliff, point.xy, pixelX.xy * .29, pixelY.xy * .29).rgb;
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
  vec3 across = pixelX * .57, along = pixelY * .57;
  vec3 turf = textureGrad(pastureMap, vec3(point.yz, 0.), across.yz, along.yz).rgb * weight.x
             + textureGrad(pastureMap, vec3(point.xz, 0.), across.xz, along.xz).rgb * weight.y
             + textureGrad(pastureMap, vec3(point.xy, 0.), across.xy, along.xy).rgb * weight.z;
  float tussock = grainAt(point.xy * 6., across.xy * 6., along.xy * 6.) * .46 + grainAt(point.zy * 8., across.zy * 8., along.zy * 8.) * .54;
  float exposure = grainAt(point.xy * .91, across.xy * .91, along.xy * .91) * .43 + tussock * .24 + grainAt(point.zy * .73, across.zy * .73, along.zy * .73) * .33;
  float cover = smoothstep(.34, .62, exposure + .38 * (abs(facing.y) - .57));
  vec3 grass = mix(vec3(.24, .28, .127), vec3(.52, .463, .245), grainAt(point.xz * .28, across.xz * .28, along.xz * .28));
  vec3 stone = outcrop(facing);
  bump = mix(bump, .76 + .28 * max(0., dot(facing, sun)), cover);
  // Fine gravel and dry blades fill the intervals between tussocks.
  vec2 face = vec2(station, place.y + side * .19);
  vec2 dx = vec2(roadX.y, pixelX.y + roadX.x * .19 * sign(left));
  vec2 dy = vec2(roadY.y, pixelY.y + roadY.x * .19 * sign(left));
  float grit = textureGrad(pastureMap, vec3(face * .67, 0.), dx * .1675, dy * .1675).g;
  float fleck = textureGrad(cliff, face * .44, dx * .11, dy * .11).r;
  float chips = textureGrad(grain, face * .094, dx * .047, dy * .047).r;
  return mix(stone, grass * (.25 + 2.64 * turf.g), cover) + .16 * (tussock - .5)
       + .58 * (grit - .24) + .52 * (fleck - .42) + .136 * (chips - .5);
}
void bank() {
  vec3 facing = normalize(cross(pixelX, pixelY));
  color = hillside(facing);
}
void rock() {
  vec3 facing = normalize(cross(pixelX, pixelY));
  color = outcrop(facing) * (.69 + .52 * paint.g);
}
void paving(float speck, float wear) {
  bool pavement = side > bed.x;
  vec2 road = vec2(left, station);
  vec2 scale = 1. / vec2(2.32, 1.65);
  float stones = textureGrad(masonry, road * scale, roadX * scale, roadY * scale).b;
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
    color += .22 * (textureGrad(masonry, road * .49, roadX * .49, roadY * .49).g - .5);
  }
  if (abs(station - ${hump}.) < 1.75)
    color = mix(color, vec3(.91, .69, .23), step(.4, fract(left + abs(station - ${hump}.) * .45)) * mottling);
}

${gravel}

void asphalt(bool span, float tracks, float wear, float edge) {
  vec2 road = vec2(left, station);
  float worn = clamp(bed.y + .35 * (weather.x - .5), 0., 1.);
  float margin = bed.x - edge;
  float lane = side - bed.x * .5;
  vec4 chips = stonesAt(place.xz, mottling);
  float tar = 0.;
  color = mix(vec3(.239, .243, .249), vec3(.526, .528, .514), worn);
  color += .039 * (mottling - .5) + .042 * (broad - .5) + .041 * wear;
  if (span) {
    float joint = line(mod(station, 4.8) - 2.4, .019, roadWidth.y);
    color = vec3(.643, .625, .587) - .095 * joint - .07 * (1. - wear) + .054 * (broad - .5);
    color += .048 * (roadNoise(road, vec2(1.1, 76.)) - .5) + .09 * (textureGrad(masonry, road * .53, roadX * .53, roadY * .53).g - .43);
    chips = mix(chips, vec4(.5), .55);
  } else {
    float bleed = closeNoise(road * vec2(1.1, .28)) + .24 * (mottling - .5) + .13 * grit.g;
    tar = smoothstep(.53, .84, bleed) * (1. - wear) * (.27 + .73 * worn);
    color -= (.073 + .061 * (chips.r - .5)) * tar;
#ifndef PHONE
    if (depth < 35.) color += .025 * (closeNoise(road * vec2(7., .08)) - .5);
    if (depth < 66. && abs(left + bed.x * .63) < .22) {
      float fault = left + bed.x * .63 + .27 * (closeNoise(road * .31) - .5) + .066 * (mottling - .5);
      float seal = line(fault, .013, roadWidth.x) * smoothstep(.51, .68, weather.w) * worn;
      tar = max(tar, seal);
      color -= .135 * seal;
    }
    if (depth < 72. && abs(lane) < .44) {
      float drip = closeNoise(road * vec2(4., 1.53)) + .26 * mottling;
      float oil = smoothstep(.76 - .26 * traffic.y, .96, drip) * (1. - smoothstep(.08, .44, abs(lane)));
      color -= vec3(.104, .111, .119) * oil * (.31 + 1.17 * traffic.y);
      tar = max(tar, oil * traffic.y);
    }
    if (margin < .79 && depth < 14.) {
      float edgeCrack = abs(closeNoise(road * 5.7) + .12 * grit.g - .48);
      color -= .24 * worn * line(edgeCrack, .028, footprint * 5.7) * (1. - smoothstep(.02, .79, margin)) * (1. - smoothstep(4., 14., depth));
    }
    if (depth < 84. && tracks < .41) {
      float old = abs(abs(lane + .53 * (weather.y - .5)) - .728);
      color -= .091 * (1. - smoothstep(.04, .115, old)) * smoothstep(.62, .86, weather.z);
    }
    if (depth < 120.) patches(road, worn, color, chips, tar);
#endif
    if (worn > .18 && depth < 68.) age(road, place.xz, tracks, worn, color, chips, tar);
#ifndef PAVED
    if (traffic.w > .0) {
      repair(road, broad, color, chips, tar);
      pothole(place, ray, station, color, chips, bump);
    }
#endif
  }
  color *= 1. + (.68 + .55 * worn) * (chips.r - .5);
  vec2 rise = (chips.gb - .5) * (.25 + .3 * wear + .14 * worn);
  bump *= max(.2, 1. - dot(rise, sun.xz) / sun.y);
  float shine = pow(max(0., dot(reflect(ray, normalize(vec3(-.5 * rise.x, 1., -.5 * rise.y))), sun)), 19.);
  color += vec3(.23, .195, .14) * shine * (.43 + .31 * mottling + .36 * (1. - wear) + tar) +
           vec3(.076, .089, .114) * pow(1. - abs(ray.y), 6.);
#ifdef MIDDLE
  float stripe = .0;
#else
  float stripe = line(side - bed.x + .19, .068, roadWidth.x) * lines.x;
#endif
  float dash = 1. - step(4.5, mod(station, 12.));
  float yellow = max(lines.z, lines.w);
  if (yellow > .5) {
    float passing = left > 0. ? lines.z : lines.w;
    stripe = max(stripe, line(side - .12, .055, roadWidth.x) * max(dash, 1. - passing * (1. - min(lines.z, lines.w))));
  } else stripe = max(stripe, line(left, .065, roadWidth.x) * dash * lines.y);
  if (stripe > .0) {
    float scrub = .19 * (1. - wear) + .25 * traffic.y;
    float painted = .94;
    if (depth < 48.) painted *= smoothstep(-.08, .26, chips.a + .65 * closeNoise(road * 2.9) + .39 * closeNoise(road * 17.)
                                          - worn * (.93 + scrub) + .14);
    color = mix(color, yellow > .5 && side < 1. ? vec3(.95, .71, .22) : vec3(.93, .91, .83), stripe * painted);
  }
#ifndef MIDDLE
  if (margin < .19 || traffic.x > .0) {
    float blown = smoothstep(.24, .94, .27 * mottling + .19 * grit.b + broad * .42 + .29 * bed.z);
    float dust = max(blown * (1. - smoothstep(.0, .069 + .107 * worn, margin)), traffic.x * traffic.x * (.35 + .49 * (1. - wear) + .46 * blown));
    // Across the end of the paving, each wheel carries the fines a little farther than the last.
    float dragged = smoothstep(.82, 1., traffic.x + .17 * (broad - .5) + .12 * (mottling - .5)
                                 + .13 * (1. - wear) + .075 * grit.r);
    vec3 earth = vec3(.64, .565, .474) + .12 * (mottling - .5) + .28 * (chips.r - .5);
    float crumbs = 1. - smoothstep(.0, .025 + .019 * worn, margin);
    color = mix(color, earth + .091 * dragged, max(max(min(.86, dust), dragged), crumbs * .72));
  }
#endif
#ifndef PAVED
  if (span || traffic.y > .0) {
    ${[...bridge, ...rails].map((station) => `color=mix(color,vec3(.17,.15,.13),line(station-${station.toFixed(3)},.075,roadWidth.y));`).join('\n')}
  }
#endif
}

void earth() {
  float tracks = abs(abs(side - bed.x * .5) - .71);
  float wear = smoothstep(.04, .46, tracks + .056 * (broad - .5));
#ifdef MIDDLE
  asphalt(false, tracks, wear, side);
#else
  // The estimated 12 cm beyond the stripe normally survives. Occasionally a whole piece has come away.
  float edge = side;
  if (abs(side - bed.x) < .53 && surfaceType.w < 1.) {
    float broken = .052 * (mottling - .5) + .064 * (broad - .5) + .037 * grit.b;
    if (depth < 22.) broken += .038 * (closeNoise(ground * 11.) - .5) + .019 * (closeNoise(ground * 41.) - .5);
    float missing = smoothstep(.883 - .085 * bed.y, .978, .78 * broad + .22 * mottling);
    edge += broken * (.43 + .89 * bed.y) - .019 + .42 * bed.y * missing;
  }
  float speck = grit.r * .106 + grit.g * .075 + (mottling - .5) * .031;
#ifdef PAVED
  soil(edge, false, speck);
#else
  bool unpaved = surfaceType.w + .69 * (broad - .5) + .23 * (mottling - .5) > .5;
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
    vec3 field = fieldAt(place.xz, depth, pixelX.xz, pixelY.xz);
#ifndef PHONE
    vec3 facing = normalize(cross(pixelX, pixelY));
    if (abs(facing.y) < .94) field = mix(field, hillside(facing), smoothstep(.06, .25, 1. - abs(facing.y)));
#endif
    color = mix(color, field, blend);
  }
#endif
#endif
  wheelPrints();
  vec2 tile = vec2(mod(floor(station / 100.), ${tiles}.), floor(station / ${tiles * 100}.));
  vec2 local = vec2(left / 32. + .5, fract(station / 100.));
  if (depth > 28. && side < 15.9) baked = textureLod(shade, (tile + local) / ${tiles}., 0.).r;
}
`;
