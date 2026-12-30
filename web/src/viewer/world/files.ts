import { DataArrayTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, Texture } from 'three';
import { roadMap } from './roadmap';
import { fetchFile } from '../../data/files';
import { FILES } from '../../lang';

const folder = FILES + 'world/';
const pictures = ['sky', 'trunks-small', 'gravel_road', 'sparse_grass', 'rock_face_03', 'sprays', 'village', 'portraits-small', 'meadow', 'farm_soil'];
const asphalt = (phone: boolean) => folder + 'asphalt-' + (phone ? 256 : 512) + '.webp';
// A phone gets them at half the size, from tools/world/halve.py. The trees at a distance are small already.
const place = (name: string, phone: boolean) => folder + (phone && name !== 'portraits-small' ? 'half/' : '') + name + '.webp';
const stems = folder + 'stems.bin';
const PHONE = window.matchMedia('(pointer: coarse)').matches;
export const first = [...pictures.map((name) => place(name, PHONE)), stems, asphalt(PHONE)];
export const later = ['trunks', 'portraits'].map((name) => folder + name + '.webp');

export async function branches(signal: AbortSignal) {
  const response = await read(stems, signal);
  const stream = response.body!.pipeThrough(new DecompressionStream('gzip'));
  return new DataView(await new Response(stream).arrayBuffer());
}

export async function refineTrees(textures: Texture[], signal: AbortSignal) {
  await Promise.allSettled(later.map(async (url, index) => {
    const response = await read(url, signal);
    const image = await createImageBitmap(await response.blob(), {
      imageOrientation: 'flipY',
      premultiplyAlpha: index ? 'premultiply' : 'default',
    });
    if (signal.aborted) return image.close();
    const texture = textures[index];
    texture.dispose();
    texture.image = image;
    texture.addEventListener('dispose', () => image.close());
    texture.needsUpdate = true;
  }));
}

async function read(url: string, signal: AbortSignal) {
  const response = await fetchFile(url, { signal });
  if (!response.ok) throw new Error(url);
  return response;
}

// Four channels of crushed stone and two of cracks lie side by side in one grey picture, three in a row.
async function pavement(phone: boolean, signal: AbortSignal) {
  const response = await read(asphalt(phone), signal);
  const sheet = await createImageBitmap(await response.blob(), { colorSpaceConversion: 'none' });
  const size = sheet.height / 2;
  const canvas = document.createElement('canvas');
  [canvas.width, canvas.height] = [sheet.width, sheet.height];
  const context = canvas.getContext('2d', { willReadFrequently: true })!;
  context.drawImage(sheet, 0, 0);
  sheet.close();
  const { data } = context.getImageData(0, 0, canvas.width, canvas.height);
  const pixels = new Uint8Array(6 * size * size);
  for (let i = 0; i < size * size; i++) {
    const at = 4 * (Math.floor(i / size) * canvas.width + (i % size));
    const row = 4 * size * canvas.width;
    for (let channel = 0; channel < 4; channel++) pixels[4 * i + channel] = data[at + (channel < 3 ? 4 * channel * size : row)];
    pixels[4 * size * size + 2 * i] = data[at + row + 4 * size];
    pixels[4 * size * size + 2 * i + 1] = data[at + row + 8 * size];
  }
  return pixels;
}

// The grass and the soil underneath it share one sampler. Separate layers keep their
// mipmaps clean when seen nearly edge-on along the bank.
function groundScans(grass: Texture, soil: Texture, phone: boolean) {
  const size = phone ? 512 : 1024;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const context = canvas.getContext('2d')!;
  const pixels = new Uint8Array(2 * size * size * 4);
  for (const [index, texture] of [grass, soil].entries()) {
    context.clearRect(0, 0, size, size);
    context.drawImage(texture.image as ImageBitmap, 0, 0);
    pixels.set(context.getImageData(0, 0, size, size).data, index * size * size * 4);
    texture.dispose();
  }
  const layers = new DataArrayTexture(pixels, size, size, 2);
  layers.wrapS = layers.wrapT = RepeatWrapping;
  layers.anisotropy = phone ? 2 : 8;
  layers.magFilter = LinearFilter;
  layers.minFilter = LinearMipmapLinearFilter;
  layers.generateMipmaps = true;
  layers.needsUpdate = true;
  return layers;
}

export async function photographs(phone: boolean, signal: AbortSignal) {
  const images = pictures.map(async (name) => {
    const response = await read(place(name, phone), signal);
    const bitmap = await createImageBitmap(await response.blob(), {
      imageOrientation: name === 'sprays' || name === 'meadow' ? 'from-image' : 'flipY',
      premultiplyAlpha: name === 'portraits-small' || name === 'meadow' ? 'premultiply' : 'default',
    });
    const texture = new Texture(bitmap);
    texture.wrapS = RepeatWrapping;
    if (!phone && (name === 'gravel_road' || name === 'rock_face_03' || name === 'meadow')) texture.anisotropy = 4;
    if (name !== 'sky') texture.wrapT = RepeatWrapping;
    texture.needsUpdate = true;
    texture.addEventListener('dispose', () => bitmap.close());
    return texture;
  });
  const [road, ...results] = await Promise.allSettled([pavement(phone, signal), ...images] as const);
  const textures = results.flatMap((image) => image.status === 'fulfilled' ? [image.value] : []);
  const failed = results.find((image) => image.status === 'rejected');
  if (road.status === 'rejected' || failed || signal.aborted) {
    for (const texture of textures) texture.dispose();
    throw road.status === 'rejected' ? road.reason : failed?.reason ?? signal.reason;
  }
  const [sky, bark, gravel, grass, cliff, sprays, village, portraits, meadow, soil] = textures;
  const pasture = groundScans(grass, soil, phone);
  const roadTexture = roadMap(road.value, sky.image as ImageBitmap, phone);
  return { roadTexture, sky, bark, gravel, pasture, cliff, sprays, village, portraits, meadow };
}

export type Photographs = Awaited<ReturnType<typeof photographs>>;
