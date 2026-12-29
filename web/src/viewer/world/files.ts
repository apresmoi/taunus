import { DataTexture, LinearFilter, LinearMipmapLinearFilter, RepeatWrapping, RGFormat, Texture } from 'three';
import { fetchFile } from '../../data/files';
import { FILES } from '../../lang';

const folder = FILES + 'world/';
const pictures = ['sky', 'trunks-small', 'gravel_road', 'sparse_grass', 'rock_face_03', 'sprays', 'village', 'portraits-small', 'windbreak', 'meadow'];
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
  const data = new Uint8Array(await new Response(stream).arrayBuffer());
  const size = phone ? 256 : 512;
  const split = size * size * 4;
  const aggregate = new DataTexture(data.subarray(0, split), size, size);
  const crazed = new DataTexture(data.subarray(split), size, size, RGFormat);
  for (const texture of [aggregate, crazed]) {
    texture.wrapS = texture.wrapT = RepeatWrapping;
    texture.magFilter = LinearFilter;
    texture.minFilter = LinearMipmapLinearFilter;
    texture.generateMipmaps = true;
    texture.needsUpdate = true;
  }
  return { aggregate, crazed };
}

export async function photographs(phone: boolean, signal: AbortSignal) {
  const images = urls.map(async (url, index) => {
    const response = await read(url, signal);
    const name = pictures[index];
    const width = name === 'sprays' ? 1536 : name === 'sky' || name === 'windbreak' ? 4096 : name === 'portraits-small' ? 2048 : 1024;
    const bitmap = await createImageBitmap(await response.blob(), {
      imageOrientation: name === 'sprays' || name === 'meadow' ? 'from-image' : 'flipY',
      premultiplyAlpha: name === 'portraits-small' || name === 'meadow' ? 'premultiply' : 'default',
      resizeWidth: width / (phone && name !== 'portraits-small' ? 2 : 1),
    });
    const texture = new Texture(bitmap);
    texture.wrapS = RepeatWrapping;
    if (!phone && (name === 'rock_face_03' || name === 'sparse_grass' || name === 'meadow')) texture.anisotropy = 4;
    if (name !== 'sky' && name !== 'windbreak') texture.wrapT = RepeatWrapping;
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
  const [sky, bark, gravel, pasture, cliff, sprays, village, portraits, windbreak, meadow] = textures;
  return { ...road.value, sky, bark, gravel, pasture, cliff, sprays, village, portraits, windbreak, meadow };
}

export type Photographs = Awaited<ReturnType<typeof photographs>>;
