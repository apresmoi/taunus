// What the car's surfaces look like in the light: the shader of everything that is solid or as clear as glass. How a
// piece looks is in a picture with a row of numbers for each, so that all of them can be drawn at once.

import { AddEquation, Color, CustomBlending, DoubleSide, type IUniform, NoBlending, OneFactor, OneMinusSrcAlphaFactor, ShaderMaterial, Vector2 } from 'three';
import { CLOTHS, type Covered, numbersOf as numbersOfCloth } from './cloths';
import { CORNERS } from './corners';
import { beyond, TIMES } from './sections';
import type { Finish } from './finishes';
import { LAMPS } from './lamps';
import { MIRRORS } from './mirror';
import { OUTDOORS } from './outdoors';
import { RELIEFS, STEEPEST } from './relief';
import { KINDS, SKIN } from './skin';

const PHOTO_METAL = 0.25; // how much of a metal is left to the material, where a photo already shows how it looks
const USED_TO_THE_DARK = '0.55'; // times brighter that the cabin gets in its darkest corners
const USED_TO_THE_CABIN = '1.1'; // times brighter that what is black in it looks to whoever sits there, with the bright road outside, and what is light hardly at all
const AMONG_THEMSELVES = '0.16'; // light that the seats and the linings of a cabin throw at each other, where no other gets
const NO_LIGHT_YET = 0.55; // how much of the light reaches something of which that is not known

/** The numbers for a piece: six times four. */
export const NUMBERS = 6;
/** How many areas of the bodywork can have a colour of their own. */
export const ZONES = 7;
/** Beside these, as one more of them: whether what of it faces a wheel lies under tar. */
export const TARRED = 2 ** ZONES;

export interface Look {
  color: Color;
  opacity: number;
  roughness: number;
  metalness: number;
  /** A clear, hard layer on top: how much of it, and how matt. */
  coat: [number, number];
  /** Light that it gives off. */
  glow: Color;
  /** Which of the pictures with the owner's photos it is on, if any. */
  photo: number | null;
  /** Which relief it has, how often that fits into a metre, and how steep it is. */
  relief: [kind: number, perMetre: number, steepness: number] | null;
  /** Which of these areas show on it, as a sum of powers of two, and TARRED. */
  zones: number;
  /** Whether it is in the cabin, where the eye gets used to the dark. */
  indoors: boolean;
  wear: number;
  dust: number;
  /** What it is on somebody's own car: bodywork with rust on it, a seat or a door with another cover. */
  kind: (typeof KINDS)[keyof typeof KINDS];
  /** The cloth that it is covered with, if that has a pattern or seams, or the veneer. */
  cloth: Covered | null;
  /** How much its fibres shine where one looks along the surface. */
  fuzz: number;
}

export const PLAIN: Look = { color: new Color(1, 1, 1), opacity: 1, roughness: 0.8, metalness: 0, coat: [0, 0], glow: new Color(0, 0, 0), photo: null, relief: null, zones: 0, indoors: false, wear: 0, dust: 0, kind: KINDS.usual, cloth: null, fuzz: 0 };

/** What the owner's photos show of a part: its usual colour, and in which of the pictures it is. */
interface Photographed {
  color?: string;
  layer?: number;
}

/** A finish without the marks that time leaves. */
export function asNew(finish: Finish): Finish {
  return { ...finish, wear: 0.35 * (finish.wear ?? 0), dust: 0 };
}

/** What something looks like that has this finish. `own` is how the plain model has it. */
export function lookOf(finish: Finish, own: { color: Color; opacity: number }, { color: seen, layer }: Photographed = {}, indoors = false): Look {
  const { roughness, metalness = 0, coat = [0, 0], relief, wear = 0, dust = 0, glow = 0, fuzz = 0 } = finish;
  const color = new Color(seen ?? finish.color ?? withoutTint(own.color));
  return {
    color,
    opacity: finish.opacity ?? own.opacity,
    roughness,
    metalness: seen ? metalness * PHOTO_METAL : metalness,
    coat,
    glow: color.clone().multiplyScalar(glow),
    photo: layer ?? null,
    relief: relief ? [RELIEFS.indexOf(relief[0]), 1 / relief[1], (STEEPEST * relief[2]) / relief[1]] : null,
    zones: 0,
    indoors,
    wear,
    dust,
    kind: KINDS.usual,
    cloth: null,
    fuzz,
  };
}

/** The numbers of a look, in the order in which the shader reads them. `pass` is where it is drawn, 0 for nowhere, and `sawn` what it is painted where a plane saws it open, from 1. */
export function numbersOf({ color, opacity, roughness, metalness, coat, glow, photo, relief, zones, indoors, wear, dust, kind: use, cloth, fuzz }: Look, pass: number, edge: number, sawn: number): number[] {
  const [kind, perMetre, steepness] = relief ?? [-1, 0, 0];
  return [color.r, color.g, color.b, opacity, roughness, metalness, ...coat, glow.r, glow.g, glow.b, photo === null ? 0 : photo + 1, kind + 1, perMetre, steepness, Number(indoors) + 2 * zones + 512 * use, wear, dust, pass + TIMES * sawn, edge, ...numbersOfCloth(cloth), fuzz];
}

/** Black rubber and plastic have no colour of their own. The plain models give them a tinge of blue. */
function withoutTint(color: Color): Color {
  const { r, g, b } = color;
  const grey = (r + g + b) / 3;
  return Math.max(r, g, b) < 0.1 && Math.min(r, g, b) > Math.max(r, g, b) * 0.6 ? new Color(grey, grey, grey) : color;
}

export interface SurfaceOptions {
  /** For glass and the like, through which one sees what is behind. */
  clear?: boolean;
  /** Whether there are pictures from the owner's photos. */
  painted?: boolean;
}

/** What is only there at times, and need not be paid for at others: what lies over the paint of somebody's own car (skin.ts), cloths with a pattern (cloths.ts), castings that are sawn open (sections.ts), and the light outside (outdoors.ts). */
export type Extra = 'OWNED' | 'CLOTHED' | 'CUT' | 'OUTSIDE' | 'DAMAGED';

/** `before` and `after` are the light on the corners of the level that it is for. */
export function makeSurface(uniforms: Record<string, IUniform>, { clear = false, painted = false }: SurfaceOptions = {}): ShaderMaterial {
  return new ShaderMaterial({
    uniforms: { ...uniforms, lamp: { value: new Vector2(0.22, 0.8) } },
    defines: { ...(clear && { CLEAR: '' }), ...(painted && { PAINTED: '' }) },
    side: DoubleSide,
    forceSinglePass: true,
    transparent: clear,
    depthWrite: !clear,
    // What glass mirrors is as bright as on anything else.
    ...(clear ? { blending: CustomBlending, blendEquation: AddEquation, blendSrc: OneFactor, blendDst: OneMinusSrcAlphaFactor } : { blending: NoBlending }),
    vertexShader: /* glsl */ `
      uniform sampler2D before, after; // light: from where, and how much
      uniform float blend;
      flat varying int vPiece;
      varying highp vec3 vPlace; // in the car
      varying highp vec3 vPart; // and in the part itself, which goes along when that moves
      varying vec3 vWay;
      varying vec4 vLight;
      #ifndef DAMAGED
        #define UNDAMAGED
      #endif
      ${CORNERS}
      #ifdef PAINTED
        attribute vec2 spot;
        varying highp vec2 vSpot;
      #endif
      vec4 known(vec4 light, vec3 facing) {
        return light.w == 0.0 && light.x == 0.0 ? vec4(facing, ${NO_LIGHT_YET}) : vec4(normalize(light.xyz - 0.5), light.w * light.w);
      }
      void main() {
        vPiece = NUMBER;
        mat3x4 home = homeOf(vPiece);
        vec3 facing = unfold(way);
        vPlace = placeIn(home, position);
        vWay = turnIn(home, facing);
        vec4 inPart = texelFetch(homes, ivec2(3, vPiece), 0);
        vPart = position * (inPart.w < 0.0 ? length(homeOf(NUMBER)[0].xyz) : inPart.w) + inPart.xyz;
        ivec2 texel = texelOf(gl_VertexID);
        vec4 light = mix(known(texelFetch(before, texel, 0), facing), known(texelFetch(after, texel, 0), facing), blend);
        vLight = vec4(turnIn(home, light.xyz), light.w);
        #ifdef PAINTED
          vSpot = spot;
        #endif
        gl_Position = projectionMatrix * viewMatrix * vec4(vPlace, 1.0);
      }`,
    fragmentShader: SURFACE,
  });
}

const SURFACE = /* glsl */ `
uniform highp sampler2D looks, homes;
uniform sampler2DArray reliefs;
#ifdef PAINTED
  uniform sampler2DArray photos;
  uniform float photosShown; // how many of them are there already
  varying highp vec2 vSpot;
#endif
uniform vec3 eye;
uniform vec4 zoneRooms[${ZONES}];
uniform vec3 zoneColors[${ZONES}];
uniform float zoneSides[${ZONES}];
#ifdef OWNED
  ${SKIN}
#endif
#ifdef CLOTHED
  ${CLOTHS}
#endif
uniform float sitsInside; // whether one looks out of the cabin
#ifdef OUTSIDE
  #define lamp mix(vec2(0.012, 0.16), vec2(0.03, 0.3), sitsInside)
#else
  uniform vec2 lamp; // light from the viewer, so that nothing is quite black: everywhere, and more where no other gets
#endif
flat varying int vPiece;
varying highp vec3 vPlace, vPart;
varying vec3 vWay;
varying vec4 vLight;
#ifdef CUT
  uniform vec4 cut;
#endif

vec2 fold(vec3 way) {
  vec2 at = way.xy / (abs(way.x) + abs(way.y) + abs(way.z));
  if (way.z >= 0.0) return at;
  return (1.0 - abs(at.yx)) * vec2(at.x >= 0.0 ? 1.0 : -1.0, at.y >= 0.0 ? 1.0 : -1.0);
}
#ifdef OUTSIDE
${OUTDOORS}
#else
${LAMPS}
#endif

/** A picture laid over the part from three sides: how steep it is there, and the stains. */
vec4 laidOver(float kind, vec3 at, vec3 share, vec3 dx, vec3 dy) {
  vec4 sum = vec4(0.0);
  // On the road there is no time to look at a grain from its best side.
  #ifdef OUTSIDE
    float level = log2(max(length(dx), length(dy)) * float(textureSize(reliefs, 0).x)) - 0.6;
    #define SEEN(at, dx, dy) textureLod(reliefs, vec3(at, kind), level)
  #else
    #define SEEN(at, dx, dy) textureGrad(reliefs, vec3(at, kind), dx, dy)
  #endif
  if (share.x > 0.02) {
    vec4 one = SEEN(at.zy, dx.zy, dy.zy);
    sum += vec4(0.0, one.y * 2.0 - 1.0, one.x * 2.0 - 1.0, one.w) * share.x;
  }
  if (share.y > 0.02) {
    vec4 one = SEEN(at.xz, dx.xz, dy.xz);
    sum += vec4(one.x * 2.0 - 1.0, 0.0, one.y * 2.0 - 1.0, one.w) * share.y;
  }
  if (share.z > 0.02) {
    vec4 one = SEEN(at.xy, dx.xy, dy.xy);
    sum += vec4(one.xy * 2.0 - 1.0, 0.0, one.w) * share.z;
  }
  return sum;
}

/** Which part of what is mirrored in this direction is not hidden, as the light comes from a cone about \`from\`. */
float inSight(vec3 from, float open, vec3 towards, float roughness) {
  float edge = sqrt(1.0 - open), soft = 0.3 + 0.35 * roughness;
  return smoothstep(edge - soft, edge + soft, dot(from, towards));
}

/** How much a surface mirrors, for all directions together, as a share of its colour and beside that. */
vec2 mirrors(float roughness, float straight) {
  vec4 r = roughness * vec4(-1.0, -0.0275, -0.572, 0.022) + vec4(1.0, 0.0425, 1.04, -0.04);
  return vec2(-1.04, 1.04) * (min(r.x * r.x, exp2(-9.28 * straight)) * r.x + r.y) + r.zw;
}

void main() {
  vec4 colored = texelFetch(looks, ivec2(0, vPiece), 0); // and its opacity
  vec4 shine = texelFetch(looks, ivec2(1, vPiece), 0); // roughness, metalness, clear coat, and how rough that is
  vec4 glow = texelFetch(looks, ivec2(2, vPiece), 0); // and which photo
  vec4 relief = texelFetch(looks, ivec2(3, vPiece), 0); // which, how many in a metre, how steep, and 1 for the cabin with twice the zones and 512 times the kind
  int bits = int(relief.w + 0.5);
  vec4 age = texelFetch(looks, ivec2(4, vPiece), 0); // wear and dust

  #ifdef CUT
    vec3 place = vPlace;
    if (${beyond('vPiece')} > 0.0) discard;
  #endif
  vec3 toEye = normalize(eye - vPlace);
  float side = gl_FrontFacing ? 1.0 : -1.0;
  vec3 normal = normalize(vWay) * side;
  vec3 from = normalize(vLight.xyz + vWay * 1e-3) * side;
  float open = clamp(vLight.w, 0.0, 1.0); // which rounding can push over the edge
  vec3 color = colored.rgb;
  float roughness = shine.x, metalness = shine.y;

  vec3 dx = dFdx(vPart), dy = dFdy(vPart);
  float pixel = max(length(dx), length(dy)); // metres
  bool isYarn = relief.x == ${RELIEFS.indexOf('weave') + 1}.0 || relief.x == ${RELIEFS.indexOf('loops') + 1}.0 || relief.x == ${RELIEFS.indexOf('holes') + 1}.0;
  bool isRough = relief.x > 0.0 && pixel * relief.y < (isYarn ? 0.4 : 0.06);
  bool isWorn = age.x + age.y > 0.0;
  if (isRough || isWorn) {
    mat3x4 home = mat3x4(texelFetch(homes, ivec2(0, vPiece), 0), texelFetch(homes, ivec2(1, vPiece), 0), texelFetch(homes, ivec2(2, vPiece), 0));
    vec3 inPart = normalize(home[0].xyz * normal.x + home[1].xyz * normal.y + home[2].xyz * normal.z);
    vec3 share = inPart * inPart;
    share *= share;
    share /= share.x + share.y + share.z;
    if (isWorn) {
      bool isWood = relief.x == ${RELIEFS.indexOf('fibres') + 1}.0;
      float wide = isWood ? relief.y : 3.1; // pictures in a metre
      float stain = laidOver(isWood ? relief.x - 1.0 : 0.0, vPart * wide, share, dx * wide, dy * wide).w;
      float dusty = age.y * smoothstep(-0.3, 0.9, inPart.y) * smoothstep(0.25, 0.75, stain);
      color = mix(color * (1.0 + (stain - 0.5) * 1.6 * age.x), vec3(0.26, 0.235, 0.2), dusty);
      roughness = clamp(roughness + (stain - 0.5) * 0.7 * age.x + dusty * 0.5, 0.05, 1.0);
      metalness *= 1.0 - dusty;
    }
    if (isRough) {
      vec4 rough = laidOver(relief.x - 1.0, vPart * relief.y, share, dx * relief.y, dy * relief.y);
      if (isYarn) color *= 0.4 + 1.2 * rough.w; // no thread is as light as the next
      float finest = isYarn ? 0.007 : 0.06; // of a picture to a pixel. Beyond that threads would only flicker
      vec3 steep = rough.xyz * relief.z * smoothstep(finest, finest * 0.5, pixel * relief.y);
      inPart = normalize(inPart - steep + inPart * dot(steep, inPart));
      normal = normalize(vec4(inPart, 0.0) * home);
    }
  }
  #ifdef PAINTED
    if (glow.w > 0.5 && glow.w < photosShown + 0.5) {
      vec4 photo = texture(photos, vec3(vSpot, glow.w - 1.0));
      color = mix(color, photo.rgb, photo.a);
      // The photo already shows how the metal looks.
      metalness = mix(metalness, min(metalness, ${PHOTO_METAL}), photo.a);
    }
  #endif
  int zones = (bits >> 1) & ${2 ** ZONES - 1};
  bool isTarred = ((bits >> 1) & ${2 ** ZONES}) != 0;
  if (isTarred) {
    // The wheel houses, and of other sheets the side that a wheel throws its stones at. The fold around the arch stays in paint.
    vec3 towards = vec3(sign(vPart.x) * 0.72, 0.28, sign(vPart.z) * 1.289) - vPart; // the middle of the wheel
    vec3 facing = normalize(vWay) * side;
    float under = (1.0 - smoothstep(0.47, 0.5, length(towards.yz))) * step(0.36, abs(vPart.x)) * (1.0 - smoothstep(0.772, 0.782, abs(vPart.x))) * smoothstep(-0.02, 0.02, dot(facing, towards));
    if (under > 0.0) {
      vec3 share = facing * facing;
      share *= share;
      share /= share.x + share.y + share.z;
      vec4 coat = laidOver(0.0, vPart * 9.0, share, dx * 9.0, dy * 9.0);
      float dirt = smoothstep(0.35, 0.8, laidOver(0.0, vPart * 1.7, share, dx * 1.7, dy * 1.7).w);
      color = mix(color, mix(vec3(0.0135, 0.0132, 0.0128), vec3(0.052, 0.045, 0.036), 0.5 * dirt) * (0.75 + 0.5 * coat.w), under);
      roughness = mix(roughness, 0.8, under);
      metalness *= 1.0 - under;
      shine.z *= 1.0 - under;
      normal = normalize(normal - coat.xyz * 0.45 * under * smoothstep(0.06, 0.02, pixel * 9.0));
    }
  }
  for (int i = 0; zones > 0 && i < ${ZONES}; i++, zones >>= 1) {
    vec4 room = zoneRooms[i]; // metres above the road, and forwards from the middle between the wheels
    if ((zones & 1) == 1 && vPart.y > room.x && vPart.y < room.y && vPart.z > room.z && vPart.z < room.w && abs(vPart.x) >= zoneSides[i]) color = zoneColors[i];
  }
  #ifdef OWNED
    int kind = bits >> 9;
    if (kind > 0) {
      mat3x4 home = mat3x4(texelFetch(homes, ivec2(0, vPiece), 0), texelFetch(homes, ivec2(1, vPiece), 0), texelFetch(homes, ivec2(2, vPiece), 0));
      vec3 way = normalize(vWay) * side;
      way = normalize(home[0].xyz * way.x + home[1].xyz * way.y + home[2].xyz * way.z);
      vec3 share = way * way;
      share *= share;
      share /= share.x + share.y + share.z;
      if (kind == ${KINDS.bodywork}) {
        vec4 many = fromFiveSides(marks, vPart, dx, dy, way);
        // Stains of two sizes break up what is painted roughly.
        float fine = 0.5 * laidOver(0.0, vPart * 2.1, share, dx * 2.1, dy * 2.1).w + 0.5 * laidOver(0.0, vPart * 7.7, share, dx * 7.7, dy * 7.7).w;
        fine = clamp((fine - 0.5) * 2.4 + 0.5, 0.02, 0.98);
        float speck = laidOver(0.0, vPart * 19.0, share, dx * 19.0, dy * 19.0).w;
        // The sun burns the paint from above.
        float burnt = tired * (0.35 + 0.65 * smoothstep(0.1, 0.9, way.y)) * smoothstep(0.15, 0.75, fine + 0.35 * tired);
        float grey = dot(color, vec3(0.3, 0.59, 0.11));
        color = mix(color, mix(color, vec3(grey), 0.45) * 0.85 + 0.075, 0.75 * burnt);
        float bare = burnt;
        color = mix(color, otherColor, smoothstep(0.42, 0.58, many.a));
        float primed = smoothstep(0.4, 0.55, many.g + (fine - 0.5) * 0.25);
        color = mix(color, vec3(0.2, 0.205, 0.2) * (0.9 + 0.2 * speck), primed);
        // Around rust the paint lifts and takes its colour.
        float rusty = many.r * 1.3 - 0.12;
        float lifted = smoothstep(fine - 0.3, fine, rusty) * step(0.02, many.r);
        float rust = smoothstep(fine - 0.05, fine + 0.09, rusty) * step(0.02, many.r);
        color = mix(color, color * 0.5 + vec3(0.09, 0.032, 0.011), 0.7 * lifted);
        color = mix(color, mix(vec3(0.045, 0.014, 0.007), vec3(0.31, 0.105, 0.028), smoothstep(0.25, 0.75, 0.6 * speck + 0.4 * fine)), rust);
        normal = normalize(normal + (speck - 0.5) * 0.5 * (rust + 0.5 * lifted) * normalize(vec3(way.y + 0.3, way.z - 0.2, way.x + 0.1)));
        vec4 photo = fromFiveSides(laid, vPart, dx, dy, way);
        if (photo.a > 0.004) {
          vec3 shown = photo.rgb / photo.a;
          color = mix(color, shown * shown, photo.a);
        }
        float muddy = smoothstep(fine - 0.45, fine + 0.3, many.b * 1.35 - 0.25) * step(0.02, many.b);
        color = mix(color, vec3(0.19, 0.145, 0.095) * (0.8 + 0.4 * speck), 0.92 * muddy);
        float dull = max(max(max(primed, rust), 0.55 * lifted), max(0.95 * muddy, 0.8 * photo.a));
        roughness = mix(mix(roughness, 0.62, 0.8 * bare), 0.94, dull);
        metalness *= (1.0 - dull) * (1.0 - 0.6 * bare);
        shine.z *= (1.0 - dull) * (1.0 - 0.85 * bare);
        shine.w = mix(shine.w, 0.4, bare);
      } else {
        float which = float(kind - ${KINDS.seats}), many = perMetre[kind - ${KINDS.seats}];
        vec3 at = vPart * many, ax = dx * many, ay = dy * many;
        color = textureGrad(covers, vec3(at.zy, which), ax.zy, ay.zy).rgb * share.x + textureGrad(covers, vec3(at.xz, which), ax.xz, ay.xz).rgb * share.y + textureGrad(covers, vec3(at.xy, which), ax.xy, ay.xy).rgb * share.z;
      }
    }
  #endif

  #ifdef CLOTHED
    vec4 covering = texelFetch(looks, ivec2(5, vPiece), 0);
    // A cover out of a visitor's photo has its own seams.
    if (covering.x > 0.5 && bits < 1024) {
      mat3x4 home = mat3x4(texelFetch(homes, ivec2(0, vPiece), 0), texelFetch(homes, ivec2(1, vPiece), 0), texelFetch(homes, ivec2(2, vPiece), 0));
      vec3 facing = normalize(home[0].xyz * normal.x + home[1].xyz * normal.y + home[2].xyz * normal.z);
      cover(covering, vPart, dx, dy, facing, color, open);
      normal = normalize(vec4(facing, 0.0) * home);
    }
  #endif

  #ifdef DAMAGED
    // Estimated transfer, scratches and stress whitening, all in the original panel coordinates.
    int damage = int(-8. * texelFetch(homes, ivec2(3,vPiece), 0).w);
    float milk = 0.;
    if (damage > 0 && damage < 7) {
      int last = textureSize(homes, 0).y - 1;
      int count = int(texelFetch(homes, ivec2(0,last), 0).x);
      for (int i = 0; i < count; i++) {
        int row = last - 1 - i;
        vec4 hit = texelFetch(homes, ivec2(0,row), 0);
        vec4 axis = texelFetch(homes, ivec2(1,row), 0);
        vec2 type = texelFetch(homes, ivec2(2,row), 0).xy;
        vec3 delta = vPart - hit.xyz;
        float along = dot(delta,axis.xyz);
        float radius = length((delta - axis.xyz * along) * vec3(1.,mix(.55,1.,type.y),1.)) / axis.w;
        if (damage == 3 && hit.w > .09 && (length(hit.xyz - vec3(0.,1.1,.48)) < 1.25 || (hit.w > .29 && axis.z < -.8) || hit.w > .54)) {
          vec2 at = vPart.xy - vec2(clamp(hit.x * .78,-.52,.52),clamp(hit.y, 1.01,1.23));
          at.y *= 1.45;
          float distanceToHit = length(at);
          float angle = atan(at.y,at.x);
          float spoke = angle * 9. + .72*sin(5.*angle) + .11*sin(62.*distanceToHit+angle*3.) + .045*sin(181.*distanceToHit);
          float ray = abs(sin(spoke)) * distanceToHit / 9.;
          float ring = abs(fract(distanceToHit * 21. + .22*sin(7.*angle) + .11*sin(21.*angle)) - .5) / 21.;
          float crack = min(ray, ring + max(0.,distanceToHit-.16));
          float edge = 1. - smoothstep(.00025,.0008 + pixel,crack);
          milk = max(milk,(.68 * edge + .6 * exp(-22.*distanceToHit)) * (1.-smoothstep(.10,.27+hit.w,distanceToHit)));
          continue;
        }
        if (radius > 1. || along > hit.w+.22) continue;
        vec3 share = normal * normal;
        float grain = 2. * (laidOver(0.,vPart*12.,share,dx*12.,dy*12.).w - .5);
        float patchiness = laidOver(0.,vPart*1.75,share,dx*1.75,dy*1.75).w;
        float contact = (1.-smoothstep(.04,.54,radius)) * (1.-smoothstep(.035,.16+hit.w*.32,abs(along)));
        float scratch = smoothstep(.22,.74,contact * (patchiness + .12 + .43*grain)) * smoothstep(.005,.08,hit.w);
        vec3 stain = mix(vec3(.29,.27,.23),vec3(.13,.062,.022),type.x);
        color = mix(color,mix(stain,vec3(.43,.41,.36),smoothstep(.55,.95,contact*patchiness+.33*grain)),scratch);
        metalness = mix(metalness,.73,scratch);
        roughness = mix(roughness,.62,scratch);
        shine.z *= 1.-scratch;
        normal = normalize(normal + vec3(.1,.14,.08)*grain*contact);
      }
      if (damage == 4) {
        // Only a few granules stay in the channel at the foot of the window.
        float chip = fract(sin(dot(floor(vPart*170.),vec3(17.,51.,29.))) * 419.);
        if (vPart.y > .89 + chip*.045 || chip < .32) discard;
        milk = .25 + chip*.5;
      }
      if (damage == 5 || damage == 6) {
        float fracture = 4. * (laidOver(0.,vPart*3.,normal*normal,dx*3.,dy*3.).w - .5)
                       + .45*sin(vPart.x*128.-vPart.y*56.);
        if (fracture > (damage == 5 ? .1 : .88)) discard;
        glow.rgb = vec3(0.);
        color *= .065;
        roughness = .8;
        metalness = .05;
        shine.z = 0.;
        colored.a = .87;
      }
    }
  #endif
  vec3 smooth_ = normalize(vWay) * side; // without its grain

  // The other side of a sheet looks where less light comes from.
  if (side < 0.0) open *= 0.5;
  float straight = clamp(dot(normal, toEye), 0.02, 1.0);
  vec3 mirrored = reflect(-toEye, normal);
  // That follows the shape more than its grain, or everything in the dark would look like sand.
  float ahead = mix(clamp(dot(smooth_, toEye), 0.02, 1.0), straight, 0.35);
  float torch = lamp.x * ahead + lamp.y * ahead * (1.0 - open) * (1.0 - open);
  bool isIndoors = (bits & 1) == 1;
  LIGHT light = open * lightFrom(normalize(from + (normal - smooth_))) + torch + (isIndoors ? ${AMONG_THEMSELVES} * (1.0 - open) : 0.0);
  #ifdef OUTSIDE
    vec3 sun = sunLight * sunAt(vPlace, smooth_);
    light += sun * max(dot(normal, sunWay), 0.0);
  #endif
  vec3 base = mix(vec3(0.04), color, metalness);
  vec2 share = mirrors(roughness, straight);
  float gleam = shine.z > 0.0 ? 1.0 : 1.0 + 1.1 * metalness * smoothstep(0.15, 0.4, roughness);
  vec3 shining = (base * share.x + share.y) * mirroredFrom(mirrored, roughness) * inSight(from, open, mirrored, roughness) * gleam + base * torch * 0.5;
  #ifdef OUTSIDE
    // Under a clear coat only metal flakes shine by themselves.
    shining += base * glint(normal, toEye, roughness) * sun * mix(1.0, metalness, shine.z);
  #endif
  vec3 matt = color * (1.0 - metalness) * light + glow.rgb;
  #ifdef CLOTHED
    matt += (color + 0.02) * covering.w * 1.6 * pow(1.0 - straight, 3.0) * light;
  #endif
  if (shine.z > 0.0) {
    // The clear coat follows the surface, not its flakes or grains.
    float flat_ = clamp(dot(smooth_, toEye), 0.02, 1.0);
    vec3 off = reflect(-toEye, smooth_);
    float covered = shine.z * (0.04 + 0.96 * pow(1.0 - flat_, 5.0));
    vec2 coat = mirrors(shine.w, flat_);
    shining = shining * (1.0 - covered) + shine.z * (0.04 * coat.x + coat.y) * (mirroredFrom(off, shine.w) * inSight(from, open, off, shine.w) + torch * 0.3);
    #ifdef OUTSIDE
      shining += 0.04 * shine.z * glint(smooth_, toEye, shine.w) * sun;
    #endif
    matt *= 1.0 - covered;
  }
  #ifndef CLEAR
    float used = isIndoors ? 1.0 + ${USED_TO_THE_DARK} * (1.0 - open) : 1.0;
    #ifdef OUTSIDE
      if (isIndoors) used *= 1.0 + ${USED_TO_THE_CABIN} * sitsInside / (1.0 + 10.0 * used * dot(matt + shining, vec3(0.3, 0.6, 0.1)));
    #endif
    matt *= used;
    shining *= used;
  #endif
  #ifdef CLEAR
    // From inside a window mirrors only the dark that one sits in, and is as clear as on the day when it was washed.
    #ifdef OUTSIDE
      colored.a *= 1.0 - 0.85 * sitsInside;
      shining *= 1.0 - 0.9 * sitsInside;
    #endif
    gl_FragColor = vec4(matt * colored.a + shining, colored.a);
    #ifdef DAMAGED
      gl_FragColor = mix(gl_FragColor,vec4(.75,.82,.84,1.),min(1.,milk));
    #endif
  #else
    gl_FragColor = vec4(matt + shining, 1.0);
  #endif
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  #ifdef OUTSIDE
    for (int i = 0; i < ${MIRRORS}; i++) if (vPiece == mirrorPieces[i]) gl_FragColor = seenIn(i, vPlace);
  #endif
}`;
