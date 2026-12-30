// Dimensions and colours are estimates. The red channel in each scan is luminance, the
// other two the tangent normal. Use the unwrapped derivatives at the joins between repeats.
import { banks } from './banks';

export const gravel = `
${banks}
vec3 scanAt(vec2 metres, float scale, vec2 tile) {
  if (depth >= 58.) return vec3(0.);
  vec2 point = metres * scale;
  vec2 at = tile * .5 + fract(point) * .484375 + .0078125;
  vec3 sampleAt = textureGrad(gravelMap, at, pixelX.xz * (scale * .484375), pixelY.xz * (scale * .484375)).rgb - .5;
  return sampleAt * (1. - smoothstep(13., 58., depth));
}

// Specks sharp enough to cast a shadow. A rough cap sits above its short shadow on the lee side.
void pebbles(float amount) {
#ifndef PHONE
  if (depth > 9. || amount < .04) return;
  vec2 cell = place.xz * 16.;
  vec4 seed = textureLod(grain, (floor(cell) + .5) / 256., 0.);
  if (seed.z > amount * .57) return;
  vec2 spot = (fract(cell) - .5 + (seed.xy - .5) * .46) / (.061 + .184 * seed.w * seed.w);
  spot.y *= 1.35;
  float distance = length(spot);
  float blur = min(.76, .08 + depth * .057);
  float pebble = 1. - smoothstep(.85 - blur, .85 + blur, distance + .32 * grit.r);
  float shade = 1. - smoothstep(.33, 1.4, length(spot + .92 * sun.xz));
  vec3 stone = mix(vec3(.35, .304, .267), vec3(.87, .825, .75), seed.x);
  float sunward = dot(sun.xz, spot);
  float close = 1. - smoothstep(4., 9., depth);
  bump *= 1. + close * mix(-.69 * shade, clamp(sunward - .11, -.83, .4), pebble);
  color = mix(color, stone * (1. - .4 * bed.w), close * pebble);
#endif
}

// Aged impressions survive at the edges of the traffic. Agricultural tyres leave staggered lugs.
// The interrupted pairs on the path along the bank are cloven hoof prints.
float oldTracks(vec2 road, float rut, float bank) {
#ifdef PHONE
  return 0.;
#else
  if (depth > 17.) return 0.;
  float trail = roadNoise(road, vec2(.55, .055));
  float wandering = .36 * (closeNoise(vec2(station * .084, 17.)) - .5);
  float centre = surfaceType.w > .5 ? bed.x * .27 : bed.x + .94;
  float furrow = abs((surfaceType.w > .5 ? left : side) - centre + wandering) - .891 + .028 * (broad - .5) + .016 * grit.b;
  float pitch = station * 5.45 + abs(furrow) * 4.1 + step(0., furrow) * .5;
  float lugs = line(fract(pitch + .051 * grit.r) - .5, .122, 5.45 * roadWidth.y + 4.1 * roadWidth.x) * (1. - smoothstep(.124, .165, abs(furrow)));
  float narrow = line(fract(rut * 29.) - .5, .105, 29. * roadWidth.x) * (1. - smoothstep(.052, .087, abs(rut)));
  float mark = mix(narrow, lugs, smoothstep(.48, .65, trail)) * smoothstep(.44, .89, trail + .33 * grit.b + .29 * (mottling - .5));
  float stride = floor(station / .71);
  vec2 off = vec2(bank + .4 + .19 * (mod(stride, 2.) - .5) + .16 * (broad - .5),
                  mod(station, .71) - .24 - .18 * closeNoise(vec2(stride, 5.)));
  float toe = length(vec2(abs(off.x + off.y * .2) - .022, off.y * .53));
  mark += (1. - smoothstep(.014, .026, toe)) * smoothstep(.44, .69, trail);
  return mark * (.36 + bed.w * .5) * (1. - smoothstep(5., 17., depth));
#endif
}

void washout(float pan, float slot, vec2 point) {
  float silt = smoothstep(.04, .53, pan) * (.54 + .46 * smoothstep(.0, .45, bed.w));
  vec3 clay = scanAt(point, .46, vec2(0., 1.));
  float wet = smoothstep(.18, .92, bed.w + .23 * pan);
  color = mix(color, mix(vec3(.584, .495, .402), vec3(.255, .187, .117), wet)
                    + clay.r * (.93 - .61 * wet), silt);
  bump *= max(.19, 1. + silt * dot(clay.gb, sun.xz) * 2.);
  float rim = max(pan + .74 * bed.w - .88 - .31 * (1. - smoothstep(.27, .68, bed.w)), slot);
  if (rim > -.12 && bed.w > .2) {
    float pool = smoothstep(-.024, .029, rim);
    float fresnel = .026 + .974 * pow(1. - abs(ray.y), 5.);
    vec2 sky = vec2(atan(ray.x, ray.z) / 6.2831853, clamp(asin(max(0., -ray.y)) * .63661977, .005, .995));
    vec3 reflection = textureLod(roadMap, vec3(sky, 2.), 0.).rgb;
    vec3 water = mix(vec3(.282, .219, .143), reflection * vec3(.86, .93, 1.06), .09 + .9 * fresnel);
    float flash = pow(max(0., dot(reflect(ray, vec3(0., 1., 0.)), sun)), 270.);
    color = mix(color * (.73 + .27 * smoothstep(0., .12, abs(rim))), water + flash, pool);
    bump = mix(bump, 1., pool);
  }
}

// Graded earth runs under the berm and into the shoulder. Coarse grains collect outside
// the wheel paths, with the finest, palest dust on the sheltered side of the bank.
float graded(float edge, bool track, float speck) {
  vec2 road = vec2(left, station);
  float stretch = roadNoise(road, vec2(.22, .041));
  float drifting = roadNoise(road, vec2(1.36, .21));
  float margin = side - border.x + .97 * (broad - .5) + .37 * (mottling - .5) + 1.09 * (stretch - .5) + .27 * grit.g;
  float grass = smoothstep(-1.23, .06, margin) * smoothstep(.07, .34, broad + .18 * mottling);
  grass = max(grass, smoothstep(.0, .96, side - border.x));
  if (!track && grass >= 1.) return 1.;
  float shift = .18 * (drifting - .5) + .05 * (mottling - .5) + .038 * grit.g;
  float rut = track ? paint.r : abs(side - bed.x - .94 + .46 * (stretch - .5)) - .66;
  float bank = track ? paint.g : edge - bed.x;
  float packedSoil = (1. - smoothstep(.048, .48, abs(rut + shift))) * (.43 + .57 * stretch);
  if (!track) packedSoil *= .48 + .52 * smoothstep(.26, .6, broad);
  float ridge = (1. - smoothstep(.04, .39, abs(bank + .42 * shift)));
  float dust = bed.z * .65 + .52 * drifting + .29 * broad;
  float gravel = clamp(.18 + .51 * dust + .32 * traffic.z + .53 * ridge - packedSoil, .025, 1.);
  float pale = clamp(surfaceType.x + .28 * (stretch - .5) + .24 * (broad - .5), 0., 1.);
  float wet = clamp(bed.w * (.66 + .63 * broad + .23 * mottling), 0., 1.);
  // Even on dark soil the graded road has a skin of dry, crushed tosca.
  float drift = track ? smoothstep(.04, .96, -paint.b + .27 * (mottling - .5)) : .0;
  float chalk = (.29 + .14 * bed.z + .28 * drift) * (1. - smoothstep(.19, .63, bed.w));
  if (track) pale = mix(pale, 1., chalk);
  gravel *= 1. - .71 * drift;
  vec3 earth = mix(vec3(.384, .302, .229), vec3(.802, .771, .725), pale);
  earth += .092 * (dust - .62) + .036 * (mottling - .5);
  vec2 point = place.xz + .038 * broad;
  vec3 grains = vec3(0.);
  if (depth < 58.) {
    vec3 compact = scanAt(point, .5, vec2(0.));
    vec3 loose = scanAt(point, .399, vec2(1., 0.));
    grains = mix(compact * .49, loose, gravel);
#ifndef PHONE
    float coarse = smoothstep(.48, 1.13, gravel + .27 * (mottling - .5));
    if (coarse > .0) grains = mix(grains, scanAt(point, .535, vec2(1., 1.)), coarse);
#endif
    if (depth < 31.) {
      float fines = textureGrad(grain, place.xz * .145, pixelX.xz * .145, pixelY.xz * .145).b - .5;
      earth += .118 * fines + .029 * (roadNoise(road, vec2(26., 2.1)) - .5);
    }
  }
  earth += .86 * grains.r + .73 * speck;
  earth -= packedSoil * (.083 + .047 * wet) + .046 * ridge;
  color = earth * mix(vec3(1.), vec3(.53, .489, .454), wet);
  vec2 slope = grains.gb * 1.65 - coords * 1.33;
  bump = clamp(1. + dot(slope, sun.xz) / sun.y, .05, 1.46);
  if (wet > .29) {
    float sheen = pow(max(.0, dot(reflect(ray, normalize(vec3(slope.x, 1., slope.y))), sun)), 43.);
    color += wet * wet * (.22 * sheen + .082 * pow(1. - abs(ray.y), 6.));
    color *= 1. - .19 * wet * packedSoil;
    if (track && bed.w > .42) {
      float churn = smoothstep(.42, .88, bed.w) * (1. - smoothstep(.29, .62, abs(rut)));
      float lip = 1. - smoothstep(.02, .19, abs(abs(rut) - .27));
      float clay = roadNoise(road, vec2(9., 4.4)) + .22 * grit.g - .5;
      bump *= 1. + churn * (.64 * clay + .23 * grit.b) * lip;
      color += churn * (.093 * clay - .051 * lip);
    }
  }
  if (side < border.x + .5) {
    float mark = oldTracks(road, rut, bank);
    color *= 1. - (.23 + .41 * wet) * mark;
    bump *= 1. - .28 * mark;
    pebbles(gravel);
  }
  if (track) {
    float pan = (paint.b + .39 * (mottling - .5) + .33 * (broad - .5) + .19 * grit.b) * smoothstep(0., .21, paint.b);
    // On saturated ground adjoining pockets of water run together in the deeper wheel paths.
    float slot = -.5;
    if (bed.w > .53 && abs(rut) < .6) {
      float level = roadNoise(road, vec2(.69, .13)) + .44 * (drifting - .5);
      slot = (bed.w - .77) * .87 + .62 * (level - .53) - abs(rut + .49 * shift)
             + .087 * (mottling - .5) + .061 * grit.r;
    }
    if (pan > .04 || slot > -.12) {
      washout(pan, slot, point);
      if (pan > .35 || slot > .0) return .0;
    }
  }
  if (!track) color *= .72 + .28 * smoothstep(0., .065, edge - bed.x);
  if (track) {
    float island = smoothstep(.48, .74, .36 * broad + .32 * mottling + .42 * stretch + .31 * grit.r);
    grass = max(grass, island * max(smoothstep(-.71, .35, bank + .22 * grit.b), .82 * (1. - smoothstep(.08, .49, side))) * (1. - packedSoil));
  }
  return grass;
}

void soil(float edge, bool track, float speck) {
  float grass = 1.;
  if (side < border.x + .96) grass = graded(edge, track, speck);
  if (grass <= .0) return;
  vec3 base = color;
  float light = bump;
  bankCover(speck);
  color = mix(base, color, grass);
  bump = mix(light, bump, grass);
}
`;
