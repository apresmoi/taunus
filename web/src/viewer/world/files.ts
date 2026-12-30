import { RepeatWrapping, Texture } from 'three';
import { roadMap } from './roadmap';
import { fetchFile } from '../../data/files';
import { FILES } from '../../lang';

const folder = FILES + 'world/';
const pictures = ['sky', 'trunks-small', 'gravel_road', 'sparse_grass', 'rock_face_03', 'sprays', 'village', 'portraits-small', 'meadow'];
const asphalt = (phone: boolean) => folder + 'asphalt-' + (phone ? 256 : 512) + '.bin';
const urls = pictures.map((name) => folder + name + '.webp');
const stems = folder + 'stems.bin';
export const first = [...urls, stems, asphalt(window.matchMedia('(pointer: coarse)').matches)];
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

async function pavement(phone: boolean, signal: AbortSignal) {
  const response = await read(asphalt(phone), signal);
  const stream = response.body!.pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

export async function photographs(phone: boolean, signal: AbortSignal) {
  const images = urls.map(async (url, index) => {
    const response = await read(url, signal);
    const name = pictures[index];
    const width = name === 'sprays' ? 1536 : name === 'sky' ? 4096 : name === 'portraits-small' || name === 'gravel_road' ? 2048 : 1024;
    const bitmap = await createImageBitmap(await response.blob(), {
      imageOrientation: name === 'sprays' || name === 'meadow' ? 'from-image' : 'flipY',
      premultiplyAlpha: name === 'portraits-small' || name === 'meadow' ? 'premultiply' : 'default',
      resizeWidth: width / (phone && name !== 'portraits-small' ? 2 : 1),
    });
    const texture = new Texture(bitmap);
    texture.wrapS = RepeatWrapping;
    if (!phone && (name === 'gravel_road' || name === 'rock_face_03' || name === 'sparse_grass' || name === 'meadow')) texture.anisotropy = 4;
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
  const [sky, bark, gravel, pasture, cliff, sprays, village, portraits, meadow] = textures;
  const roadTexture = roadMap(road.value, sky.image as ImageBitmap, phone);
  return { roadTexture, sky, bark, gravel, pasture, cliff, sprays, village, portraits, meadow };
}

export type Photographs = Awaited<ReturnType<typeof photographs>>;
