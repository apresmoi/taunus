import { burnt, COVERS } from '../../sim/land';

export const banks = `
// Both Poly Haven scans cover two metres. Project on the bank as well as the
// horizontal plane. At the change of plane, rotate the normals as well as the colour.
vec4 bankScan(vec3 point, vec3 facing, float layer, out vec3 normal) {
  vec3 weight = facing * facing;
  weight *= weight;
  weight = max(vec3(0.), weight - .012);
  weight /= dot(weight, vec3(1.));
  vec4 scan = vec4(0.);
  normal = vec3(0.);
  if (weight.y > .0) {
    vec4 top = textureGrad(pastureMap, vec3(point.xz, layer), pixelX.xz * .5, pixelY.xz * .5);
    scan += weight.y * top;
    normal.xz += weight.y * (top.gb - .5);
  }
  if (weight.x > .0) {
    vec4 end = textureGrad(pastureMap, vec3(point.zy, layer), pixelX.zy * .5, pixelY.zy * .5);
    scan += weight.x * end;
    normal.zy += weight.x * (end.gb - .5);
  }
  if (weight.z > .0) {
    vec4 front = textureGrad(pastureMap, vec3(point.xy, layer), pixelX.xy * .5, pixelY.xy * .5);
    scan += weight.z * front;
    normal.xy += weight.z * (front.gb - .5);
  }
  return scan;
}

// Broken stalks lie athwart one another. Give each a knee, a dark side and a cut end.
void straw(vec2 plot, bool turned, float litter, inout vec3 loam) {
#ifndef PHONE
  if (depth >= 14.) return;
  vec2 cell = plot * 2.76;
  vec4 dice = textureLod(grain, (floor(cell) + .5) / 256., 0.);
  if (dice.x > litter) return;
  vec2 local = fract(cell) - .5 + .26 * (dice.yz - .5);
  vec2 axis = normalize(dice.zw - .5);
  float along = dot(local, axis);
  float reach = .11 + dice.y * .23;
  if (abs(along) > reach) return;
  vec2 across = vec2(-axis.y, axis.x);
  float off = dot(local, across) + abs(along + .053) * (dice.x - .32) * .4;
  if (turned) across = axis;
  float blur = .002 + 1.4 * (abs(dot(pixelX.xz, across)) + abs(dot(pixelY.xz, across)));
  float diameter = .008 + .005 * dice.w;
  float edge = max(.0, 1. - abs(off) / (diameter + blur));
  float shadow = max(.0, 1. - abs(off - .014) / (.017 + blur));
  float fade = (1. - smoothstep(5., 14., depth)) * min(1., diameter / blur);
  vec3 stem = mix(vec3(.51, .366, .185), vec3(.879, .769, .512), dice.w);
  loam = mix(loam * (1. - .57 * shadow * fade), stem, edge * fade);
#endif
}

// Estimated spacing and depth. A turned slice rises gently to a sharp lip and falls into
// the next cut. Step down the eye ray to find the near face that hides the trough.
void furrows(inout vec3 point, inout vec3 normal, float till, inout float shade) {
  vec2 axis = vec2(.948, -.318);
  float span = abs(dot(pixelX.xz, axis)) + abs(dot(pixelY.xz, axis));
  float amount = till * (1. - smoothstep(.036, .21, span));
  if (amount <= .0) return;
  float row = dot(point.xz, axis) * 2.71 + .13 * (broad - .5) + .042 * (mottling - .5);
  float phase = row;
#ifndef PHONE
  if (depth < 32.) {
    vec3 travel = ray * (.078 * amount / max(.13, -dot(ray, normal)));
    float stepRow = dot(travel.xz, axis) * 2.71;
    float level = 0.;
    for (int i = 0; i < 10; i++) {
      phase = row + stepRow * level;
      float gap = .5 + .5 * cos(6.283 * phase + .48 * cos(6.283 * phase)) - level;
      if (gap <= .0) break;
      level += min(.101, gap * .64);
    }
    point += travel * level;
  }
#endif
  float turn = 6.283 * phase;
  float bend = turn + .48 * cos(turn);
  normal.xz -= .71 * amount * axis * sin(bend) * (1. - .48 * sin(turn));
  shade *= 1. - .36 * amount * (.5 + .5 * cos(bend));
}

void openSoil(float cover, vec3 facing) {
  bool cut = cover == ${COVERS.indexOf('stubble')}.;
  float till = cut ? .4 : cover == ${COVERS.indexOf('ploughed')}. ? 1. : .0;
  vec3 point = place;
  vec3 normal = facing;
  float shade = 1.;
  if (till > .0) furrows(point, normal, till, shade);
  float groundWater = closeNoise(place.xz * .124);
  float moisture = smoothstep(.12, .93, bed.w + .45 * (1. - broad) + .36 * (.56 - groundWater) + .31 * (mottling - .5));
  float fine = 1. - smoothstep(39., 105., depth);
  vec3 slope = vec3(0.);
  vec4 clod = vec4(.5);
  if (fine > .0) {
    // Turn the two metre repeat into irregular patches of cracked and crumbled ground.
    point.xz += .38 * vec2(broad, closeNoise(place.xz * .37));
    clod = bankScan(point * .5, facing, 1., slope);
#ifndef PHONE
    if (depth < 8. && facing.y > .90) {
      float nearFade = 1. - smoothstep(3., 8., depth);
      vec2 travel = .046 * ray.xz * nearFade / max(.19, -dot(ray, facing));
      vec2 at = point.xz * .5 + travel * (.62 - clod.a);
      clod = textureGrad(pastureMap, vec3(at, 1.), pixelX.xz * .5, pixelY.xz * .5);
      slope.xz = clod.gb - .5;
      float neighbour = textureGrad(pastureMap, vec3(at + sun.xz * .011, 1.), pixelX.xz * .5, pixelY.xz * .5).a;
      shade *= 1. - .53 * nearFade * smoothstep(.071, .207, neighbour - clod.a);
    }
    if (facing.y > .73 && depth < 54.) {
      const mat2 turn = mat2(.8, .6, -.6, .8);
      float weight = smoothstep(.26, .67, .59 * groundWater + .41 * mottling);
      weight *= smoothstep(.73, .87, facing.y) * (1. - smoothstep(25., 54., depth));
      vec4 other = textureGrad(pastureMap, vec3(turn * point.xz * .363, 1.), turn * pixelX.xz * .363, turn * pixelY.xz * .363);
      clod.r = mix(clod.r, other.r, weight);
      slope.xz = mix(slope.xz, (other.gb - .5) * turn, weight);
    }
#endif
  }
  float crumb = (clod.r - .5) * fine;
  vec3 loam = mix(vec3(.484, .382, .279), vec3(.218, .151, .102), moisture);
  loam += .078 * (mottling - .5) + .046 * grit.r;
  loam *= 1. + 2.13 * crumb;
  float burnt = .0;
  if (station > ${burnt[0] - 10}. && station < ${burnt[1] + 10}. && left < -5.) {
    burnt = 1. - smoothstep(.57, 1., length(vec2((station - ${(burnt[0] + burnt[1]) / 2}.) * .015, (left + 12.) * .14)) + .46 * (broad - .5));
    float ash = smoothstep(.48, .77, .46 * mottling + .39 * broad + .26 * crumb + .19 * grit.r);
    loam = mix(loam, loam * vec3(.43, .51, .62) + ash * vec3(.175, .159, .141), burnt);
  }
  float litter = (1. - burnt) * (cut ? .87 : .31 * smoothstep(.32, .61, broad + .19 * mottling));
  straw(point.xz, false, litter, loam);
  straw(vec2(-point.z, point.x) + 1.386, true, litter * .71, loam);
  color = loam;
  vec3 up = normalize(mix(vec3(0., 1., 0.), normal, .71) + 1.74 * fine * slope);
  bump = shade * clamp(.19 + 1.09 * dot(up, sun), .08, 1.38);
}

void bankCover(float speck) {
  // Keep the graded road's noise in its own coordinates, across the overlap with the verge.
#ifndef PAVED
  if (surfaceType.w > .5 && side < border.x + .96) {
    broad = closeNoise(place.xz * .32);
    mottling = closeNoise(place.xz * 2.7);
  }
#endif
  bool field = border.y > .1 && side > border.y;
  float cover = floor((field ? border.w : border.z) + .5);
  vec3 facing = normalize(cross(pixelX, pixelY));
  if (facing.y < .0) facing = -facing;
#ifndef PAVED
  if (cover == ${COVERS.indexOf('bare')}. || cover == ${COVERS.indexOf('ploughed')}. || cover == ${COVERS.indexOf('stubble')}.) {
    openSoil(cover, facing);
    return;
  }
#endif
  float dry = clamp(grassDryness() + .29 * (mottling - .5), 0., 1.);
  vec3 pasture = mix(vec3(.248, .291, .135), vec3(.576, .506, .294), dry);
  if (cover == ${COVERS.indexOf('grazed')}. || cover == ${COVERS.indexOf('mown')}.) pasture *= vec3(.84, .98, .83);
  if (cover == ${COVERS.indexOf('woods')}.) pasture *= vec3(.62, .74, .55);
  float light = 1.;
  if (depth < 108.) {
    vec3 unused;
    vec3 turf = bankScan(place * .5, facing, 0., unused).rgb;
    light += (turf.g - .241) * 3.72 * (1. - smoothstep(55., 108., depth));
#ifndef PHONE
    if (depth < 86.) {
      const mat2 turn = mat2(.6, -.8, .8, .6);
      vec2 stalk = turn * place.xz;
      float blades = textureGrad(pastureMap, vec3(stalk * .19, 0.), turn * pixelX.xz * .19, turn * pixelY.xz * .19).g;
      light += (blades - .241) * 2.12 * (1. - smoothstep(47., 86., depth));
    }
#endif
  }
  color = pasture * light + speck;
  bump = clamp(.42 + .71 * dot(facing, sun), .55, 1.09);
}
`;
