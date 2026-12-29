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
import { fields } from './fields';
import { wood } from './timber';
import { surfaces } from './surfaces';
import { leaves } from './leaves';
import { grass } from './grass';
import { earth } from './earth';
import { bark } from './bark';
import { buildings } from './buildings';

import { randomSource } from '../../sim/scenery';
import { tarmac } from './tarmac';
import type { Photographs } from './files';

// Kloofendal HDR, 48 degrees elevation, rotated to -88 degrees. Shading is in display RGB
// so the painted atlas, aerial perspective and sky use the same colour scale.
export const sunlight = new Vector3(-0.67, 0.742, 0.025).normalize();
export { randomSource };
const common = `
uniform sampler2D grain, panorama;
uniform vec3 sun, eye;
varying vec3 place;
float noiseAt(vec2 p) {
  vec2 f = fract(p);
  return texture2D(grain, (floor(p) + f * f * (3. - 2. * f) + .5) / 256.).r;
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
  const { aggregate, crazed } = photos;
  const uniforms = {
    aggregate: { value: aggregate },
    crazed: { value: crazed },
    panorama: { value: photos.sky },
    windbreak: { value: photos.windbreak },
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
    new SphereGeometry(2600, 32, 16),
    new ShaderMaterial({
      uniforms,
      defines: phone ? { PHONE: 1 } : {},
      side: BackSide,
      depthWrite: false,
      vertexShader: `
varying vec3 place;
void main() {
  place = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
}
`,
      fragmentShader:
        common +
        fields +
        `
uniform sampler2D windbreak;
void main() {
  vec3 ray = normalize(place);
  vec2 sky = vec2(atan(ray.x, ray.z) / 6.2831853, asin(max(0., ray.y)) * .63661977);
  vec3 color = textureLod(panorama, sky, 0.).rgb;
  // Retain the bright cloud tops while deepening the blue overhead.
  color *= mix(vec3(1.), vec3(.81, .92, 1.04), smoothstep(.02, .34, color.b - color.r));
  if (ray.y > .09) {
    gl_FragColor = vec4(color, 1.);
    return;
  }
  float ridge = noiseAt(ray.xz * 6.) * .069 + noiseAt(ray.xz * 23.) * .012 + noiseAt(ray.xz * 110.) * .003;
  ridge *= smoothstep(1450., 2200., eye.z);

  float crest = ridge * .64 + .022 * noiseAt(ray.xz * 17. + 9.) * smoothstep(1450., 2200., eye.z);
  float ravine = noiseAt(ray.xz * 77. + ray.y * 19.);
  float scree = noiseAt(ray.xz * 390. + ray.y * 231.);
  vec3 hills = mix(vec3(.32, .346, .272), air(ray), .51) + .074 * (ravine - .5) + .046 * (scree - .5);
  color = mix(hills, color, smoothstep(ridge, ridge + .0013, ray.y));
  color = mix(hills * vec3(.83, .88, .84), color, smoothstep(crest, crest + .001, ray.y));
  if (ray.y >= 0. && ray.y < .028) {
    float bearing = sky.x * 7. + dot(eye.xz, vec2(ray.z, -ray.x)) * .00087;
    vec4 trees = textureLod(windbreak, vec2(bearing, ray.y * 36.), 0.);
    vec3 canopy = mix(trees.rgb, air(ray), .43);
    color = mix(color, canopy, trees.a * smoothstep(.0, .0008, ray.y));
  }
  if (ray.y < 0. && eye.y > -.15) {
    float distanceToField = (-.15 - eye.y) / ray.y;
    vec2 field = eye.xz + ray.xz * distanceToField;
#ifdef PHONE
    float parcel = noiseAt(floor(field * vec2(.007, .011)));
    vec3 crops = mix(vec3(.25, .34, .145), vec3(.72, .59, .32), smoothstep(.23, .68, parcel));
    if (parcel > .75) crops = vec3(.39, .30, .21);
    crops += .11 * (noiseAt(field * .09) - .5);
    crops +=
        .09 * (noiseAt(field * 1.4) - .5) + .04 * sin(field.x * 6.) * (1. - smoothstep(32., 100., distanceToField));
    color = mix(crops, vec3(.58, .59, .49), 1. - exp(-distanceToField * .0025));
#else
    color = fieldAt(field, distanceToField);
#endif
  }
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
varying vec2 coords;
varying vec3 place, paint, info;
void main() {
  kind = detail.z;
  place = position;
  fade = 0.;
#ifdef USE_INSTANCING
  fade = instanceMatrix[0].w;
  place = (instanceMatrix * vec4(position, 1.)).xyz;
  if (kind == BLADE || kind == TUFT) {
    float range = distance(instanceMatrix[3].xyz, eye);
    float fall = instanceMatrix[1].w >= 12. ? smoothstep(98., 149., range) : smoothstep(22., 34., range);
    place.y -= position.y * instanceMatrix[1].y * fall;
  }
#endif
  if (kind == BLADE) {
    place.x += position.y * position.y * .19 * sin(place.z * 1.7 + time * 2.1);
  }
  if (kind == TUFT || kind == BLADE) {
    vec2 away = place.xz - wake.xy;
    float bend = (1. - smoothstep(1., 4.9, length(away))) * min(1., wake.z * .055);
    float tip = kind == BLADE ? position.y : max(0., .25 - uv.y);
    place.xz += away * .28 * tip * bend;
    place.y -= tip * .69 * bend;
  }
  if (kind == LEAF) {
    place.x += .039 * detail.x * sin(place.z * 1.7 + time * 1.65 + place.y);
    place.xz += vec2(.033, .015) * position.y * .1 * sin(time * .74 + place.z * .2);
  }
  if (kind == TUFT) place.x += .061 * (.25 - mod(uv.y, .25)) * sin(place.z * 1.7 + time * 2.1);
  coords = uv;
  paint = tint;
  info = detail;
#ifdef USE_INSTANCING
  if (kind == TUFT) {
    info.y = instanceMatrix[2].w;
    float variety = instanceMatrix[1].w;
    if (variety >= 12.) {
      coords = vec2(uv.x * 4., .75 + .125 * (variety - 12.) + .5 * uv.y);
      info.x = 11. - variety;
    } else {
      coords += .25 * vec2(mod(variety, 4.), floor(variety * .25));
    }
  }
  if (kind == PORTRAIT) {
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
    coords.y *= instanceMatrix[1].y;
    coords += fract(instanceMatrix[3].xz * vec2(.236, .791));
    info.y *= instanceMatrix[1].y;
    vec3 normal = normalize(mat3(instanceMatrix) * tint);
    paint = vec3(.84 + .55 * max(0., dot(normal, sun)) + .1 * normal.y) * length(tint);
  }
#endif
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
flat in float kind;
uniform sampler2D atlas, shade, portraits, aggregate, crazed, bluegum, gravelMap, pastureMap, cliff, masonry, meadowMap;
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
  ivec2 base = ivec2(floor(texel));
  vec2 share = fract(texel);
#ifdef PHONE
  vec4 depths = vec4(texelFetch(carMap, base, 0).r, texelFetch(carMap, base + ivec2(1, 0), 0).r,
                     texelFetch(carMap, base + ivec2(0, 1), 0).r, texelFetch(carMap, base + ivec2(1), 0).r);
  vec4 light = step(at.z - .0014, depths);
  return mix(mix(light.x, light.y, share.x), mix(light.z, light.w, share.x), share.y);
#else
  float open = 0.;
  for (int y = -1; y <= 2; y++)
    for (int x = -1; x <= 2; x++) {
      vec2 weight = clamp(vec2(1.5) - abs(vec2(x, y) - share), 0., 1.);
      open += weight.x * weight.y * step(at.z - .0014, texelFetch(carMap, base + ivec2(x, y), 0).r);
    }
  return open / 4.;
#endif
}
// And of the sky, on the ground under it.
float underCar(vec3 point) {
  vec3 at = (carPlane * vec4(point, 1.)).xyz;
  vec2 spot = vec2(at.x, -at.z) / 14. + .5;
  float far = length(spot - .5) * 2.;
  return mix(texture2D(carFloor, spot).r, 1., smoothstep(.5, .95, far));
}
float visibility(vec3 point) {
  vec3 location = (sunMatrix * vec4(point, 1.)).xyz;
  location.z -= .00083;
#ifdef PHONE
  return texture(depthMap, location);
#else
  vec2 shift = vec2(.63 / ${phone ? 1024 : 2048}., 0.);
  return .25 * (texture(depthMap, location + shift.xyy) + texture(depthMap, location - shift.xyy) +
                texture(depthMap, location + shift.yxy) + texture(depthMap, location - shift.yxy));
#endif
}
float line(float d, float width) {
  float blur = max(.001, fwidth(d) * .55);
  return 1. - smoothstep(width - blur, width + blur, abs(d));
}
${tarmac(phone)}
vec3 ray, color, grit;
vec2 ground;
float depth, station, left, side, broad, mottling;
float baked = 1., bump = 1., coverage = 1.;
${leaves}
${fields}
${grass}
${earth}
${bark}
${wood}
${buildings}
void materialAtPoint() {
  station = info.x;
  left = info.y;
  side = abs(left);
  ground = place.xz + place.y * vec2(.61, .87);
  if (kind == TUFT) {
    tuft();
    return;
  }
  broad = noiseAt(ground * .32);
  mottling = noiseAt(ground * 2.7);
  grit = texture2D(grain, ground * .41).rgb - .5;
  if (kind == GROUND)
    earth();
  else if (kind == SIGN)
    signPaint();
  else if (kind == OAK || kind == PLANE || kind == GUM)
    barkSkin();
  else if (kind == ROCK)
    rock();
  else if (kind == BANK)
    bank();
  else if (kind == TIMBER)
    timber();
  else
    building();
}

void illuminate() {
  if (kind == TUFT && station < 0.) return;
  float light = baked;
  if (depth < 39.) light = mix(visibility(place), baked, smoothstep(28., 39., depth));
  if (kind == TUFT) light *= carOnGrass();
  light *= bump;

  if (kind == GROUND && station >= 4000. && station < 4300.) {
    float trunk = length(vec2(mod(station - 3.5, 12.5) - 6.25, side - 4.86));
    color *= .56 + .44 * smoothstep(.23, .93, trunk);
    color *= 1. - .18 * exp(-abs(side - 4.) * 12.);
  }
  float sky = 1.;
  if (withCar && kind == GROUND && dot(place.xz - wake.xy, place.xz - wake.xy) < 100.) {
    light *= pastCar(place);
    sky = underCar(place);
  }
  color *= mix(vec3(.385, .43, .535) * (.1 + .9 * sky), vec3(1.132, 1.075, .985) * (.55 + .45 * sky), light);
}

void main() {
  ray = normalize(place - eye);
  depth = distance(place, eye);
  color = paint;
  // Alpha-to-coverage shares samples across levels without a screen-space pattern.
  coverage = fade == 0. ? 1. : floor(fade * 4. + .5) * .25;
  if (kind == PORTRAIT) {
    portrait();
    return;
  }
  if (kind == BLADE) {
    blade();
    return;
  }
  if (kind == LEAF) {
    leaves();
    return;
  }
  materialAtPoint();
  illuminate();
  // The densest haze lies in the hollows below the road.
  float mist = mix(.00196, .00105, smoothstep(0., 32., place.y + eye.y));
  mist *= 1. + .7 * pow(max(0., dot(ray, sun)), 3.);
  color = max(vec3(.025), color * 1.075 - .034);
  gl_FragColor = vec4(mix(color, air(ray), 1. - exp(-depth * mist)), coverage);
}
`,
  });
  return { sky, material, grain, aggregate, crazed, uniforms };
}
