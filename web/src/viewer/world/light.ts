import { village } from '../../sim/road';
import {
  BackSide,
  Matrix4,
  CanvasTexture,
  DataTexture,
  DoubleSide,
  LinearFilter,
  LinearMipmapLinearFilter,
  Mesh,
  RepeatWrapping,
  ShaderMaterial,
  SphereGeometry,
  Vector3,
  type Texture,
} from 'three';
import { bendTree } from './fallen';
import { fields, survey } from './fields';
import { wood } from './timber';
import { surfaces } from './surfaces';
import { leaves } from './leaves';
import { grass } from './grass';
import { streets } from './land/streets';
import { earth } from './earth';
import { bark } from './bark';
import { parked } from './saloon';
import { buildings } from './buildings';

import { randomSource } from '../../sim/scenery';
import { Prints, samplePrints, foldStems, wheelPrints } from './prints';
import { roadVaryings, readRoad } from './roadmap';
import { tarmac } from './tarmac';
import type { Photographs } from './files';

// Kloofendal HDR, 48 degrees elevation, rotated to -88 degrees. Shading is in display RGB
// so the painted atlas, aerial perspective and sky use the same colour scale.
export const sunlight = new Vector3(-0.67, 0.742, 0.025).normalize();
export { randomSource };
export const common = `
uniform sampler2D grain, panorama;
uniform vec3 sun, eye;
varying vec3 place;
float noiseAt(vec2 p) {
  vec2 f = fract(p);
  return texture2D(grain, (floor(p) + f * f * (3. - 2. * f) + .5) / 256.).r;
}
float grainAt(vec2 p, vec2 dx, vec2 dy) {
  vec2 f = fract(p);
  return textureGrad(grain, (floor(p) + f * f * (3. - 2. * f) + .5) / 256., dx / 256., dy / 256.).r;
}
vec3 air(vec3 ray) { return mix(vec3(.61, .744, .91), vec3(1., .925, .79), pow(max(0., dot(ray, sun)), 3.)); }
`;
export function lighting(phone: boolean, atlas: CanvasTexture, shadow: CanvasTexture, photos: Photographs) {
  const random = randomSource(511);
  const pixels = new Uint8Array(256 * 256 * 4);
  for (let i = 0; i < pixels.length; i++) pixels[i] = random() * 256;
  const grain = new DataTexture(pixels, 256, 256);
  grain.wrapS = grain.wrapT = RepeatWrapping;
  grain.magFilter = LinearFilter;
  grain.minFilter = LinearMipmapLinearFilter;
  grain.generateMipmaps = true;
  grain.needsUpdate = true;
  const prints = new Prints(phone);
  const uniforms = {
    prints: { value: prints.map },
    marked: { get value() { return prints.marked; } },
    printCentre: { value: prints.centre },
    roadMap: { value: photos.roadTexture },
    panorama: { value: photos.sky },
    crops: { value: null as Texture | null },
    bluegum: { value: photos.bark },
    gravelMap: { value: photos.gravel },
    pastureMap: { value: photos.pasture },
    meadowMap: { value: photos.meadow },
    cliff: { value: photos.cliff },
    masonry: { value: photos.village },
    depthMap: { value: null as Texture | null },
    sunMatrix: { value: new Matrix4() },
    carMap: { value: null as Texture | null },
    carMatrix: { value: new Matrix4() },
    carFloor: { value: null as Texture | null },
    carPlane: { value: new Matrix4() },
    withCar: { value: false },
    portraits: { value: photos.portraits },
    grain: { value: grain },
    sun: { value: sunlight },
    eye: { value: new Vector3() },
    time: { value: 0 },
    wake: { value: new Vector3() },
    atlas: { value: atlas },
    shade: { value: shadow },
  };
  const sky = new Mesh(
    new SphereGeometry(2600, 96, 48),
    new ShaderMaterial({
      uniforms,
      defines: phone ? { PHONE: 1 } : {},
      side: BackSide,
      depthWrite: false,
      vertexShader: `
varying vec2 sky;
void main() {
  // The sphere already carries longitude and latitude, with the seam
  // a quarter turn from the panorama and its equator halfway up.
  sky = vec2(uv.x - .25, uv.y * 2. - 1.);
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
}
`,
      fragmentShader:
        common +
        `

varying vec2 sky;
void main() {
  vec3 color = textureLod(panorama, vec2(sky.x, max(0., sky.y)), 0.).rgb;
  // Retain the bright cloud tops while deepening the blue overhead.
  color *= mix(vec3(1.), vec3(.81, .92, 1.04), smoothstep(.02, .34, color.b - color.r));
  gl_FragColor = vec4(color, 1.);
}
`,
    }),
  );
  sky.renderOrder = 100;
  const material = new ShaderMaterial({
    uniforms,
    defines: phone ? { PHONE: 1 } : {},
    side: DoubleSide,
    alphaToCoverage: true,
    vertexShader: `
uniform vec3 sun;
uniform float time;
uniform vec3 eye, wake;
${surfaces}
varying float fade;
flat out float kind;
attribute vec3 tint;
attribute vec3 detail;
${bendTree}
${survey}
uniform bool withCar;
uniform mat4 carPlane;
varying vec2 coords;
varying vec3 place, paint, info;
${readRoad}
${samplePrints}
void main() {
#ifdef ROAD_ONLY
  kind = GROUND;
#else
  kind = detail.z;
#endif
  place = position;
  if (kind == GROUND) {
    readRoad(detail.xy);
    if (abs(detail.y) > 5. && uv.y > 1.5) entrance = uv;
  }
#ifndef USE_INSTANCING
  if (kind == TUFT) {
    readRoad(detail.xy);
    place.y -= 2.4 * (.25 - uv.y) * smoothstep(26., 49., distance(place, eye));
  }
#endif
  fade = 0.;
#ifdef USE_INSTANCING
  fade = instanceMatrix[0].w;
  place = (instanceMatrix * vec4(position, 1.)).xyz;
  bendTree(place);
${foldStems}
  if (kind == BLADE || kind == TUFT) {
    float range = distance(instanceMatrix[3].xyz, eye);
    float spread = fract(dot(instanceMatrix[3].xz, vec2(.273, .681)));
    float fall;
    // Around the eye the pieces of a crop change places with the patches that stand for it farther off.
    if (instanceMatrix[1].w >= 20.) fall = smoothstep(13. + 3. * spread, 16. + 3. * spread, range);
    else if (instanceMatrix[1].w >= 12.) fall = max(smoothstep(98., 149., range), 1. - smoothstep(11., 15., distance(place.xz, eye.xz)));
    else fall = smoothstep(12. + 10. * spread, 34. + 5. * spread, range);
    place.y -= position.y * instanceMatrix[1].y * fall;
    if (kind == BLADE && uv.x > .25) {
      // The two flowering stems in a clump seldom ripen together.
      float growth = fract(spread * 7. + floor(uv.x * 4.) * .46);
      place.y = mix(instanceMatrix[3].y, place.y, .43 + .73 * growth);
    }
  }
#endif
  if (kind == BLADE) {
    place.x += position.y * position.y * .19 * sin(place.z * 1.7 + time * 2.1);
  }
  if (kind == HERB) {
    // Move a spray as one piece. The shared distance above its foot keeps each head on its stalk.
    place.x += .053 * uv.x * uv.x * sin(place.z * 1.7 + time * 2.1);
    place.y -= (uv.x + .12) * smoothstep(33., 59., distance(place, eye));
  }
  if (kind == TUFT || kind == BLADE || kind == HERB) {
    vec2 away = place.xz - wake.xy;
    float bend = (1. - smoothstep(1., 4.9, length(away))) * min(1., wake.z * .055);
    float tip = kind == HERB ? uv.x : kind == BLADE ? position.y : max(0., .25 - uv.y);
    place.xz += away * .28 * tip * bend;
    place.y -= tip * .69 * bend;
#ifdef USE_INSTANCING
    // Nothing comes up through the floor of the car. It lies down under the bumper.
    if (withCar && dot(away, away) < 9.) {
      vec3 under = (carPlane * vec4(place, 1.)).xyz;
      float down = (1. - smoothstep(.78, 1.06, abs(under.x))) * (1. - smoothstep(2.12, 2.6, abs(under.z)));
      place.y = mix(place.y, min(place.y, instanceMatrix[3].y + .11), down);
    }
#endif
  }
  if (kind == LEAF) {
#ifdef USE_INSTANCING
    place.x += .039 * detail.x * sin(place.z * 1.7 + time * 1.65 + place.y);
    place.xz += vec2(.033, .015) * position.y * .1 * sin(time * .74 + place.z * .2);
#else
    place.xz += vec2(.012, .009) * sin(time * 1.74 + place.z * 2.1 + place.y);
#endif
  }
  if (kind == TUFT) place.x += .061 * (.25 - mod(uv.y, .25)) * sin(place.z * 1.7 + time * 2.1);
  coords = uv;
  paint = tint;
  info = detail;
  if (kind == TUFT) {
    // The height within the plant, which the packed rows of the picture no longer tell.
    info.z = 1. - 4. * uv.y;
    coords.y *= ${(2 / 3).toFixed(5)};
  }
#ifndef USE_INSTANCING
  if (kind == LEAF) info.y = .42;
#endif
#ifdef USE_INSTANCING
  if (kind == TUFT) {
    float variety = instanceMatrix[1].w;
    fade = 0.;
    if (variety < 12.) {
      info.y = instanceMatrix[2].w;
      readRoad(vec2(instanceMatrix[0].w, info.y));
    } else {
      // In a field the satellite says how green or dry it is. Above 20 the plant stands near the eye, in the shade of the car and the trees.
      float near = step(20., variety);
      info.y = detail.x + 4. * near;
      variety -= 20. * near;
      info.x = variety < 12. ? -1. : 11. - variety;
      paint = toned(textureLod(crops, surveyed(instanceMatrix[3].xz), 1.54).rgb);
      bed = surfaceType = lines = border = traffic = vec4(0.);
      entrance = vec2(15., 0.);
    }
    if (variety >= 12.) {
      // Pasture, stubble, maize, wheat and soy: where each row lies in the picture, how high it is there, and how many metres it shows.
      const vec3 rows[5] = vec3[5](vec3(.5, .08333, 6.5), vec3(.58333, .08333, 2.24), vec3(.66667, .16667, 9.2),
        vec3(.83333, .08333, 7.36), vec3(.91667, .08333, 5.12));
      vec3 row = rows[int(variety) - 12];
      float from = 37. * fract(dot(instanceMatrix[3].xz, vec2(.273, .681)));
      coords = vec2((uv.x + from) / row.z, row.x + row.y * (.012 + 3.95 * uv.y));
    } else {
      // A piece of pasture is a card for a crop, 1.15 metres long. It shows two plants side by side.
      if (info.x < 0.) coords.x *= .43478;
      coords += vec2(.25, .16667) * vec2(mod(variety, 4.), floor(variety * .25));
    }
  }
  if (kind == LEAF || kind == PORTRAIT) {
    float warmth = fract(dot(instanceMatrix[3].xz, vec2(.357, .143))) - .5;
    paint *= 1. + vec3(.37, .18, -.19) * warmth;
  }
  if (kind == PORTRAIT) {
    // Envelopes of all sixteen views at both atlas resolutions, measured
    // at alpha 5/255 and padded for the mip filter. Move the four corners
    // with the UVs to avoid shading the transparent air around each tree.
    const vec2 bounds[14] = vec2[14](
      vec2(.54,.73), vec2(.52,.68), vec2(.73,.92), vec2(.53,.72),
      vec2(.23,.64), vec2(.19,.66), vec2(.55,.64), vec2(.60,.69),
      vec2(.71,.73), vec2(.73,.69), vec2(.35,.68), vec2(.86,.59),
      vec2(.63,.55), vec2(.69,.66));
    vec2 fraction = bounds[int(instanceMatrix[2].w)];
    vec2 centre = .5 / vec2(16.,14.);
    coords = centre + (coords - centre) * fraction;
    vec3 corner = vec3(position.x * fraction.x, 5. + (position.y - 5.) * fraction.y, 0.);
    place = (instanceMatrix * vec4(corner, 1.)).xyz;
    float view = instanceMatrix[1].w;
#ifdef PHONE
    view = floor(view + .5);
#endif
    float first = mod(floor(view), 16.);
    coords.x += first / 16.;
    coords.y += (13. - instanceMatrix[2].w) / 14.;
    info.xy = vec2(fract(view), first == 15. ? -.9375 : .0625);
  }
  if (kind == GUM || kind == PLANE || kind == OAK) {
    // Vary the start of the scan while preserving its vertical scale as the tree grows.
    float size = length(instanceMatrix[1].xyz);
    coords.y *= size;
    coords += fract(instanceMatrix[3].xz * vec2(.236, .791));
    info.y *= size;
    vec3 normal = normalize(mat3(instanceMatrix) * tint);
    paint = vec3(.84 + .55 * max(0., dot(normal, sun)) + .1 * normal.y) * length(tint);
  }
#endif
  if (kind == TUFT && entrance.y > 3.5) {
    float rut = abs(entrance.x - .71);
    place.y -= (1. - smoothstep(.14, .56, rut)) * 2.9;
  }
  gl_Position = projectionMatrix * modelViewMatrix * vec4(place, 1.);
}
`,
    fragmentShader:
      common +
      `
varying vec3 paint, info;
${surfaces}
varying float fade;
varying vec2 coords;
#ifdef ROAD_ONLY
const float kind = GROUND;
#else
flat in float kind;
#endif
uniform sampler2D atlas, shade, portraits, bluegum, gravelMap, cliff, masonry, meadowMap;
uniform vec3 wake;
uniform bool withCar;
uniform highp sampler2DShadow depthMap;
uniform highp sampler2D carMap;
uniform sampler2D carFloor;
uniform mat4 sunMatrix, carMatrix, carPlane;
// Which share of the sun the car lets past. Its shadow gets softer the farther the ground lies behind it.
float pastCar(vec3 point) {
  vec3 at = (carMatrix * vec4(point, 1.)).xyz;
  if (any(greaterThan(abs(at - .5), vec3(.5)))) return 1.;
  vec2 texel = at.xy * vec2(textureSize(carMap, 0)) - .5;
#ifdef PHONE
  ivec2 base = ivec2(floor(texel));
  vec2 share = fract(texel);
  vec4 depths = vec4(texelFetch(carMap, base, 0).r, texelFetch(carMap, base + ivec2(1, 0), 0).r,
                     texelFetch(carMap, base + ivec2(0, 1), 0).r, texelFetch(carMap, base + ivec2(1), 0).r);
  vec4 light = step(at.z - .0014, depths);
  return mix(mix(light.x, light.y, share.x), mix(light.z, light.w, share.x), share.y);
#else
  // The two-texel footprint straddles at most three rows and columns. The central
  // texel is always entirely inside, with the other half split between its neighbours.
  ivec2 base = ivec2(floor(texel + .5));
  vec2 offset = texel - vec2(base);
  vec3 across = vec3(.5 - offset.x, 1., .5 + offset.x);
  vec3 rows;
  for (int y = -1; y <= 1; y++) {
    vec3 depths = vec3(texelFetch(carMap, base + ivec2(-1, y), 0).r,
                       texelFetch(carMap, base + ivec2(0, y), 0).r,
                       texelFetch(carMap, base + ivec2(1, y), 0).r);
    rows[y + 1] = dot(across, step(at.z - .0014, depths));
  }
  return .25 * dot(rows, vec3(.5 - offset.y, 1., .5 + offset.y));
#endif
}
// And of the sky, on the ground under it.
float underCar(vec3 point) {
  vec3 at = (carPlane * vec4(point, 1.)).xyz;
  vec2 spot = vec2(at.x, -at.z) / 14. + .5;
  float far = length(spot - .5) * 2.;
  if (far >= .95) return 1.;
  return mix(textureLod(carFloor, spot, 0.).r, 1., smoothstep(.5, .95, far));
}
float visibility(vec3 point, float distanceToEye) {
  vec3 location = (sunMatrix * vec4(point, 1.)).xyz;
  location.z -= .00083;
#ifdef PHONE
  return texture(depthMap, location);
#else
  if (distanceToEye > 22.) return texture(depthMap, location);
#ifdef ROAD_ONLY
  // The diagonal pair covers the same radius. Only resolve the other diagonal
  // at a boundary, where part of a leaf or a branch can cover the paving.
  vec3 step = vec3(.445 / 2048., .445 / 2048., 0.);
  float light = texture(depthMap, location + step) + texture(depthMap, location - step);
  if (light == 2. || light == .0) return light * .5;
  step.y = -step.y;
  return .25 * (light + texture(depthMap, location + step) + texture(depthMap, location - step));
#else
  vec2 shift = vec2(.63 / ${phone ? 1024 : 2048}., 0.);
  return .25 * (texture(depthMap, location + shift.xyy) + texture(depthMap, location - shift.xyy) +
                texture(depthMap, location + shift.yxy) + texture(depthMap, location - shift.yxy));
#endif
#endif
}
// World and road distances covered by a pixel, before choosing a material.
vec3 pixelX, pixelY;
vec2 roadWidth, roadX, roadY;
float footprint;
float line(float d, float width, float span) {
  float blur = max(.001, span * .55);
  return 1. - smoothstep(width - blur, width + blur, abs(d));
}
${roadVaryings}
${tarmac(phone)}
vec3 ray, color, grit;
vec2 ground;
float depth, station, left, side, broad, mottling;
float baked = 1., bump = 1., coverage = 1.;
${fields}
${leaves}
${grass}
${samplePrints}
${wheelPrints}
${earth}
${streets}
${bark}
${wood}
${buildings}
${parked}
void materialAtPoint() {
  station = info.x;
  left = info.y;
  side = abs(left);
  ground = place.xz;
#if defined(ROAD_ONLY) && !defined(PAVED)
  if (surfaceType.w > .5 && side < border.x + .96) ground += place.y * vec2(.61, .87);
#elif !defined(ROAD_ONLY)
  if (kind != TUFT) ground += place.y * vec2(.61, .87);
#endif
  if (kind == TUFT) {
    tuft();
    return;
  }
#ifdef ROAD_ONLY
  broad = closeNoise(ground * .32);
  mottling = depth > 96. ? .5 : closeNoise(ground * 2.7);
  grit = depth > 38. ? vec3(0.) : textureGrad(grain, ground * .41, pixelX.xz * .41, pixelY.xz * .41).rgb - .5;
#ifdef PAVED
  earth();
#else
  // The yards of the village begin at the fences, and the side streets where the kerb gives way.
  bool plot = station >= ${village[0]}. && station < ${village[1]}. && side > border.x - 1.6;
  bool bare = plot && side > border.x + 1.1 && station < ${village[1] - 13}.;
  if (!bare) earth();
  if (plot || (entrance.x < 6.8 && side > bed.x - 1.97)) street(bare);
#endif
#else
  broad = noiseAt(ground * .32);
  mottling = noiseAt(ground * 2.7);
  grit = texture2D(grain, ground * .41).rgb - .5;
  if (kind == SIGN)
    signPaint();
  else if (kind == OAK || kind == PLANE || kind == GUM)
    barkSkin();
  else if (kind == ROCK)
    rock();
  else if (kind == BANK)
    bank();
  else if (kind == WINDOW || kind == ENAMEL || kind == LAMP || kind == CHROME || kind == TYRE)
    parkedCar();
  else if (kind == TIMBER)
    timber();
  else
    building();
#endif
}

void illuminate() {
  float light = baked;
  if (kind == TUFT && station < 0.) {
    if (left > 2. && depth < 20.) color *= mix(vec3(.4, .46, .59), vec3(1.), visibility(place, 30.) * carOnGrass());
    return;
  }
  if (depth < 39.) {
    vec3 point = place;
    float diffuse = 1.;
    if (kind == WALL || kind == PLASTER || kind == BRICK || kind == SHEET) {
      // At a glancing angle a single texel of the sun map spans several
      // courses of brick. Offset by its width along the receiving normal and
      // let the indirect light take over on the unlit side of the corner.
      vec3 normal = normalize(cross(dFdx(place), dFdy(place)));
      float sunward = dot(normal, sun);
      point += normal * (${phone ? .095 : .056} * (1. - abs(sunward)));
      diffuse = smoothstep(-.015, .29, sunward);
    }
    light = mix(mix(.38, visibility(point, depth), diffuse), baked, smoothstep(28., 39., depth));
  }
  if (kind == TUFT) light *= carOnGrass();
  light *= bump;

  if (kind == GROUND && station >= ${village[0]}. && station < ${village[1]}.) {
    color *= 1. - .18 * smoothstep(5.1, 6.8, entrance.x) * exp(-abs(side - bed.x) * 12.);
  }
  float sky = 1.;
  if (withCar && (kind == GROUND || kind == RAIL) && dot(place.xz - wake.xy, place.xz - wake.xy) < 100.) {
    light *= pastCar(place);
    sky = underCar(place);
  }
  color *= mix(vec3(.385, .43, .535) * (.1 + .9 * sky), vec3(1.132, 1.075, .985) * (.55 + .45 * sky), light);
}

void main() {
  ray = normalize(place - eye);
  depth = distance(place, eye);
  pixelX = dFdx(place);
  pixelY = dFdy(place);
  roadX = dFdx(info.yx);
  roadY = dFdy(info.yx);
  roadWidth = abs(roadX) + abs(roadY);
  footprint = max(roadWidth.x, roadWidth.y);
  color = paint;
  // Alpha-to-coverage shares samples across levels without a screen-space pattern.
  coverage = fade == 0. ? 1. : floor(fade * 4. + .5) * .25;
  // The camera rides through what comes down behind the car. Branches and leaves right in front of it give way.
  if (kind == LEAF || kind == GUM || kind == PLANE || kind == OAK) coverage *= floor(4. * smoothstep(.7, 2.3, depth) + .5) * .25;
  if (kind == PORTRAIT) {
    portrait();
    return;
  }
  if (kind == BLADE || kind == HERB) {
    blade();
    return;
  }
  if (coverage == 0.) discard;
  if (kind == LEAF) {
    leaves();
    return;
  }
  materialAtPoint();
  illuminate();
  color = max(vec3(.025), color * 1.075 - .034);
  gl_FragColor = vec4(mix(color, air(ray), mistAt(depth, ray)), coverage);
}
`,
  });
  material.addEventListener('dispose', () => prints.map.dispose());
  function pavement(defines: Record<string, number>) {
    return new ShaderMaterial({
      uniforms,
      defines: { ...material.defines, ROAD_ONLY: 1, ...defines },
      side: DoubleSide,
      vertexShader: material.vertexShader,
      fragmentShader: material.fragmentShader,
    });
  }
  return {
    sky, material, grain, uniforms, prints,
    road: pavement({}),
    middle: pavement({ PAVED: 1, MIDDLE: 1 }),
    verge: pavement({ PAVED: 1 }),
  };
}
