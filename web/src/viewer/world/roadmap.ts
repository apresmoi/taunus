// The road, its reflected sky and the survey share one sampler. That leaves room for the
// wheel prints, the shadows and the crops within the sixteen units available on a phone.
import { DataArrayTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping } from 'three';
import { COVERS, landAt } from '../../sim/land';
import { approach } from '../../sim/land/streets';
import { unpaved } from '../../sim/dirt';
import { holes, length, rails, repairs } from '../../sim/road';

const ROWS = 6;
const SURVEY = 3;
const defects = [...holes, ...repairs];

/** What plain tarmac has no answer to: how far the next rails are, whether a repair or a hole is within reach, and how far the next earth is. */
export function interruptions(station: number) {
  const crossing = rails.reduce((near, rail) => Math.min(near, Math.abs(rail - station)), 100);
  const damaged = defects.some(([at]) => Math.abs(at - station) < 5);
  let distance = 0;
  while (distance < 12 && !unpaved(landAt(station + distance).paving)
    && !unpaved(landAt(station - distance).paving)) distance++;
  return { crossing, damaged, distance };
}

export function roadMap(asphalt: Uint8Array, sky: ImageBitmap, phone: boolean) {
  const size = phone ? 256 : 512;
  const stride = size * size * 4;
  const perLayer = size * Math.floor(size / ROWS);
  const layers = SURVEY + Math.ceil(length / perLayer);
  const pixels = new Uint8Array(layers * stride);
  // The asphalt file holds four channels of crushed stone followed by two of cracks.
  pixels.set(asphalt.subarray(0, stride));
  for (let i = 0; i < size * size; i++) {
    pixels[stride + 4 * i] = asphalt[stride + 2 * i];
    pixels[stride + 4 * i + 1] = asphalt[stride + 2 * i + 1];
  }
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const context = canvas.getContext('2d')!;
  context.drawImage(sky, 0, 0, size, size);
  pixels.set(context.getImageData(0, 0, size, size).data, 2 * stride);

  for (let station = 0; station < length; station++) {
    const { paving, half, worn, line, edged, loose, pale, damp, left, right } = landAt(station);
    const local = station % perLayer;
    const offset = (SURVEY + Math.floor(station / perLayer)) * stride
      + 4 * (Math.floor(local / size) * ROWS * size + local % size);
    // Half width and shoulder are in centimetres and twentieths of a metre, fence in fifths.
    const write = (row: number, a: number, b: number, c: number, d: number) => {
      const at = offset + row * size * 4;
      pixels[at] = Math.round(a);
      pixels[at + 1] = Math.round(b);
      pixels[at + 2] = Math.round(c);
      pixels[at + 3] = Math.round(d);
    };
    const centimetres = Math.round(half * 100);
    write(0, centimetres % 256, 255 * worn, 255 * loose, 255 * damp);
    write(1, 255 * pale, paving === 'concrete' ? 255 : 0, paving === 'cobbles' ? 255 : 0, unpaved(paving) ? 255 : 0);
    // In the village there is no painted centre line. Store distances to each
    // side street in eighths of a metre in that row, and its paving separately.
    const one = approach(station, 1), other = approach(station, -1);
    const code = (entry: typeof one) => !entry ? 0 : entry.field ? 4 : entry.drive ? 1 : entry.paving === 'earth' ? 2 : 3;
    if (one || other) write(2, one ? 128 + (station - one.centre) * 8 : 248,
      other ? 128 + (station - other.centre) * 8 : 248, 16 + code(one), 16 + code(other));
    else write(2, edged ? 255 : 0, line === 'dashed' ? 255 : 0, line === 'left' || line === 'double' ? 255 : 0,
      line === 'right' || line === 'double' ? 255 : 0);
    write(3, left.shoulder * 20, left.fence * 5, COVERS.indexOf(left.verge), COVERS.indexOf(left.field));
    write(4, right.shoulder * 20, right.fence * 5, COVERS.indexOf(right.verge), COVERS.indexOf(right.field));
    const { crossing, damaged, distance } = interruptions(station);
    write(5, 255 * (1 - distance / 12), 255 * Math.max(0, 1 - crossing / 32), paving === 'gravel' ? 255 : 0,
      Math.floor(centimetres / 256) + (damaged ? 2 : 0));
  }
  const texture = new DataArrayTexture(pixels, size, size, layers);
  texture.wrapS = texture.wrapT = RepeatWrapping;
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

export const roadVaryings = `
uniform highp sampler2DArray roadMap;
varying vec4 bed, surfaceType, lines, border, traffic;
varying vec4 weather;
varying vec2 entrance;
float closeNoise(vec2 p) {
  vec2 f = fract(p);
  return textureLod(grain, (floor(p) + f * f * (3. - 2. * f) + .5) / 256., 0.).r;
}
`;

export const readRoad = `
uniform sampler2D grain;
${roadVaryings}
void readRoad(vec2 road) {
  int width = textureSize(roadMap, 0).x;
  int perLayer = width * (width / ${ROWS});
  int metre = int(road.x) % ${length};
  int local = metre % perLayer;
  ivec3 point = ivec3(local % width, (local / width) * ${ROWS}, ${SURVEY} + metre / perLayer);
  bed = texelFetch(roadMap, point, 0);
  surfaceType = texelFetch(roadMap, point + ivec3(0, 1, 0), 0);
  lines = texelFetch(roadMap, point + ivec3(0, 2, 0), 0);
  entrance = vec2(15., 0.);
  if (lines.z > 0. && lines.z < .1) {
    entrance = (road.y > 0. ? lines.xz : lines.yw) * vec2(31.875, 255.) - vec2(0., 16.);
    // The gravel has several mesh rows per metre. Restore the fraction
    // before taking the absolute distance or a whole row becomes one rut.
    entrance.x = abs(entrance.x - 16. + fract(road.x));
    lines = vec4(0.);
  }
  border = texelFetch(roadMap, point + ivec3(0, road.y > 0. ? 3 : 4, 0), 0);
  traffic = texelFetch(roadMap, point + ivec3(0, 5, 0), 0);
  // The low bit completes the width. The next says a repair or pothole is within reach.
  float flags = round(traffic.w * 255.);
  bed.x = 2.55 * bed.x + 2.56 * mod(flags, 2.);
#ifdef PAVED
  traffic = vec4(0.);
#else
  traffic.w = floor(flags * .5);
#endif
  border *= vec4(12.75, 51., 255., 255.);
#ifdef ROAD_ONLY
  // Oxidation and the wandering wheel paths change over tens of metres. Sample
  // these at the survey rows, leaving the individual stones and cracks to the pixel.
  weather = vec4(.5);
  if (abs(road.y) <= 4.1 && surfaceType.w == .0) {
    weather.x = closeNoise(road.yx * vec2(.08, .015));
#ifndef PHONE
    weather.y = closeNoise(road.yx * .043);
    weather.z = closeNoise(road.yx * .083);
    weather.w = closeNoise(road.yx * .061);
#endif
  }
#endif
}
`;
