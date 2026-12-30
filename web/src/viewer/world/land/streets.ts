// The centre of the road keeps its ordinary material. The return of each
// kerb, the fans of gravel and the yard beyond it share the graded strip.
import { village } from '../../../sim/road';

export const streets = `
void street(bool bare) {
  float across = entrance.x;
  bool farm = entrance.y > 3.5;
  bool drive = farm || entrance.y < 1.5;
  bool paved = !farm && entrance.y > 2.5;
  float flare = 1. - smoothstep(4., 8., side);
  float halfWidth = (drive ? 1.35 : 3.44) + flare * (drive ? .7 : 2.1);
  float irregular = .83 * (broad - .5) + .28 * (mottling - .5) + .12 * grit.b;
  float edge = across - halfWidth + irregular * (paved ? .22 : 1.);
  float road = 1. - smoothstep(-.27, .78, edge);
  if (drive && !farm) road *= 1. - smoothstep(14., 18., side + irregular);
  bool town = station >= ${village[0]}. && station < ${village[1]}.;
  float plot = town ? smoothstep(border.x - .9, border.x + .34, side + irregular) : 0.;
  plot *= 1. - smoothstep(${village[1] - 10}., ${village[1]}., station + 1. + 2. * irregular);
  float join = side - bed.x;

  vec2 point = place.xz + .038 * broad;
  if (plot > 0.) {
    // Give each plot its own mixture of swept gravel, trampled soil and grass.
    float yard = textureLod(grain, (vec2(floor(station / 12.5), sign(left)) + .5) / 256., 0.).g;
    yard = mix(yard, closeNoise(point * .04), smoothstep(11., 18., side));
    vec3 sod = textureGrad(pastureMap, vec3(point * .62, 0.), pixelX.xz * .62, pixelY.xz * .62).rgb;
    vec3 gritStone = scanAt(point, .48, vec2(1., 0.));
    float patchiness = .47 * closeNoise(point * .16) + .33 * broad + .2 * mottling + .19 * grit.r;
    float lawn = smoothstep(.3, .59, patchiness + .47 * (yard - .5) + .41 * (sod.g - .26));
    vec3 grass = mix(vec3(.255, .302, .128), vec3(.518, .48, .262), yard) * (.39 + 2.19 * sod.g);
    vec3 soil = mix(vec3(.46, .366, .27), vec3(.69, .616, .522), patchiness) + .69 * gritStone.r;
    vec3 ground = mix(soil, grass, lawn) + .116 * (mottling - .5) + .126 * grit.g;
    color = mix(color, ground, plot);
    bump = mix(bump, 1. + dot(gritStone.gb, sun.xz), plot);
  }
  if (road > 0.) {
    float fan = (paved ? .09 : 1.68) * smoothstep(-.43, .93, broad + .42 * mottling + grit.g * .41);
    float spread = road * smoothstep(-fan - .15, .18, join + .19 * irregular);
    float drift = closeNoise(point * .094);
    float centres = drive ? 0. : 1.23 + flare * .34 + .86 * (drift - .5);
    float track = abs(abs(across - centres + .26 * (broad - .5)) - .71);
    float worn = 1. - smoothstep(.056, .35, track + .08 * (mottling - .5));
    worn *= (.27 + .73 * smoothstep(.13, .68, broad + .29 * irregular)) * (1. - smoothstep(34., 103., side));
    if (farm) {
      float wheel = 1. - smoothstep(.09, .38, track + .16 * irregular);
      float grass = smoothstep(4., 11., side);
      spread *= mix(1., .06 + .94 * wheel, grass) * (1. - smoothstep(57., 107., side + irregular * 17.));
    }
    vec3 previous = color;
    float light = bump;
    float seal = farm ? 0. : smoothstep(2.06, 2.93, entrance.y + .24 * irregular);
    if (seal > 0.) {
      vec4 chips = stonesAt(place.xz, mottling);
      color = vec3(.404, .409, .414) + .59 * (chips.r - .5) + .064 * (broad - .5) - .037 * worn;
      bump = 1. - dot(chips.gb - .5, sun.xz) * .58;
      color += vec3(.165, .119, .072) * smoothstep(-.82, .34, edge + .37 * irregular);
    }
    if (seal < 1.) {
      vec3 paving = color;
      float textureLight = bump;
      float bank = smoothstep(-1.34, -.13, edge) + .34 * (1. - worn);
      vec3 compact = scanAt(point, .5, vec2(0.));
      vec3 stones = scanAt(point, .399, vec2(1., 0.));
      vec3 grains = mix(compact * .62, stones, min(1., bank));
      color = vec3(.635, .564, .483) + .083 * (broad - .5) + .067 * (mottling - .5)
            + .89 * grains.r + .112 * grit.r - .071 * worn;
      bump = clamp(1. + dot(1.81 * grains.gb, sun.xz), .1, 1.44);
      float low = .52 * broad + .48 * closeNoise(point * .92) + .093 * (mottling - .5);
      float pan = smoothstep(.718, .956, low + .084 * worn - .14 * track + .034 * grit.r);
      pan *= 1. - smoothstep(14., 29., depth);
      if (pan > .05) washout(pan, pan - .87, point);
      pebbles(min(1., bank + .73 * flare));
      color = mix(color, paving, seal);
      bump = mix(bump, textureLight, seal);
    }
    bump = mix(light, bump, spread);
    color = mix(previous, color, spread);
  }
  if (!farm && side > 19.) {
    float verge = smoothstep(3.44, 5.42, across + irregular);
    float toBank = abs(station - 7771.) < 8. ? 53. : 0.;
    float fade = smoothstep(83., 137., side + toBank + 11. * irregular);
    color = mix(color, fieldAt(place.xz, depth, pixelX.xz, pixelY.xz), max(fade, verge * smoothstep(19., 28., side + 3. * irregular)));
  }
  if (bare) {
    wheelPrints();
    vec2 tile = vec2(mod(floor(station / 100.), 16.), floor(station / 1600.));
    vec2 local = vec2(left / 32. + .5, fract(station / 100.));
    if (side < 15.9) baked = textureLod(shade, (tile + local) / 16., 0.).r;
  }
}
`;
