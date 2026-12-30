import { BufferAttribute, BufferGeometry, DataUtils, DataTexture, HalfFloatType, LinearFilter, RGBAFormat, Texture } from 'three';
import { fetchFile } from '../../../data/files';
import { FILES } from '../../../lang';

export async function loadCattle(signal: AbortSignal) {
  async function file(name: string) {
    const response = await fetchFile(FILES + 'world/cattle/' + name, { signal });
    if (!response.ok) throw new Error(response.statusText);
    return response;
  }
  const [data, skin, plain, portraits] = await Promise.all([
    file('movement.bin').then(response => new Response(response.body!.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()),
    ...['coat', 'plain', 'views'].map(name => file(name + '.webp').then(response => response.blob())),
  ]);
  const [count, full, reduced] = new Uint32Array(data, 0, 3);
  const uv = new BufferAttribute(new Float32Array(data, 12, count * 2), 2);
  const start = 12 + count * 8;
  const offset = start + 2 * (full + reduced);
  const samples = count * 48;
  const points = new Uint16Array(data, offset, samples * 3);
  const normals = new Uint8Array(data, offset + samples * 6);
  // Each column is one vertex. Filtering between rows interpolates the two nearest poses.
  const places = new Uint16Array(samples * 4);
  const directions = new Uint8Array(samples * 4);
  for (let i = 0; i < samples; i++) {
    const pixel = ((i % 48) * count + Math.floor(i / 48)) * 4;
    for (let axis = 0; axis < 3; axis++) {
      places[pixel + axis] = points[i * 3 + axis];
      directions[pixel + axis] = normals[i * 3 + axis];
    }
  }
  // The file contains the bits of half floats. A typed array constructor would convert those integers as numbers.
  const standing = new BufferAttribute(new Float32Array(count * 3), 3);
  for (let i = 0; i < count; i++) {
    const pixel = i * 4;
    standing.setXYZ(i, DataUtils.fromHalfFloat(places[pixel]), DataUtils.fromHalfFloat(places[pixel + 1]), DataUtils.fromHalfFloat(places[pixel + 2]));
  }
  function geometry(first: number, length: number) {
    const shape = new BufferGeometry();
    shape.setAttribute('position', standing);
    shape.setAttribute('uv', uv);
    shape.setIndex(new BufferAttribute(new Uint16Array(data, first, length), 1));
    return shape;
  }
  signal.throwIfAborted();
  const [coat, red, views] = await Promise.all([skin, plain, portraits].map(picture => createImageBitmap(picture)));
  const textures = {
    skin: new Texture(coat),
    plain: new Texture(red),
    views: new Texture(views),
    poses: new DataTexture(places, count, 48, RGBAFormat, HalfFloatType),
    directions: new DataTexture(directions, count, 48),
  };
  for (const texture of [textures.poses, textures.directions]) texture.magFilter = texture.minFilter = LinearFilter;
  for (const texture of Object.values(textures)) texture.needsUpdate = true;
  return {
    shapes: [geometry(start, full), geometry(start + full * 2, reduced)],
    textures,
    dispose() {
      for (const picture of [coat, red, views]) picture.close();
      for (const texture of Object.values(textures)) texture.dispose();
    },
  };
}
