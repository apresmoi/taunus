// Packs the 3D models of a built website, for phones on the mobile network: node squeeze.mjs dist
//
// Places keep a few hundredths of a millimetre. three.js unpacks the files while it loads them. The
// models in web/public stay as they are.

import { readdir, readFile, writeFile } from 'node:fs/promises';
import { MeshoptEncoder } from 'meshoptimizer';

const PACKED = 'EXT_meshopt_compression';
const BITS = { POSITION: 16, NORMAL: 10 }; // how finely places and directions are kept
const [JSON_CHUNK, BINARY_CHUNK] = [0x4e4f534a, 0x004e4942];

await MeshoptEncoder.ready;
const cars = `${process.argv[2] ?? 'dist'}/cars`;
for (const car of await readdir(cars)) {
  const folder = `${cars}/${car}`;
  const listed = JSON.parse(await readFile(`${folder}/models/models.json`));
  let [before, after] = [0, 0];
  for (const model of [...listed.groups, ...(listed.fords ? [listed.fords] : [])]) {
    const file = `${folder}/${model.file}`;
    const plain = await readFile(file);
    const packed = pack(plain);
    await writeFile(file, packed);
    before += plain.length;
    after += model.bytes = packed.length;
  }
  await writeFile(`${folder}/models/models.json`, JSON.stringify(listed));
  console.log(`${car}: ${megabytes(before)} of models packed into ${megabytes(after)}`);
}

/** The same .glb file with everything packed that its triangles are made of. */
function pack(file) {
  const view = new DataView(file.buffer, file.byteOffset, file.byteLength);
  const length = view.getUint32(12, true);
  const scene = JSON.parse(file.subarray(20, 20 + length));
  const binary = file.subarray(28 + length);
  const old = { accessors: scene.accessors, views: scene.bufferViews };
  const read = (number, Kind) => {
    const { bufferView, byteOffset = 0, count, type } = old.accessors[number];
    const start = (old.views[bufferView].byteOffset ?? 0) + byteOffset;
    const values = count * (type === 'VEC3' ? 3 : 1);
    return new Kind(new Uint8Array(binary.subarray(start, start + values * Kind.BYTES_PER_ELEMENT)).buffer);
  };

  Object.assign(scene, { accessors: [], bufferViews: [] });
  const pieces = [];
  let [packed, unpacked] = [0, 0];
  const add = (accessor, data, stride, count, how) => {
    const { bufferView: _view, byteOffset: _offset, ...rest } = accessor;
    scene.accessors.push({ ...rest, bufferView: scene.bufferViews.length });
    scene.bufferViews.push({
      buffer: 1, byteOffset: unpacked, byteLength: stride * count,
      extensions: { [PACKED]: { buffer: 0, byteOffset: packed, byteLength: data.length, byteStride: stride, count, ...how } },
    });
    const filled = Buffer.alloc(Math.ceil(data.length / 4) * 4);
    filled.set(data);
    pieces.push(filled);
    packed += filled.length;
    unpacked += Math.ceil((stride * count) / 4) * 4;
    return scene.accessors.length - 1;
  };

  const done = new Map(); // equal parts share their triangles
  for (const triangles of scene.meshes.flatMap(({ primitives }) => primitives)) {
    const { attributes, indices } = triangles;
    const key = JSON.stringify([attributes, indices]);
    if (!done.has(key)) {
      const { type } = { type: old.accessors[indices] };
      const order = Uint32Array.from(read(indices, type.componentType === 5123 ? Uint16Array : Uint32Array));
      const [places, count] = MeshoptEncoder.reorderMesh(order, true, true);
      const packedAttributes = Object.fromEntries(Object.entries(attributes).map(([name, number]) => {
        const [values, sorted] = [read(number, Float32Array), new Float32Array(count * 3)];
        places.forEach((to, from) => to < count && sorted.set(values.subarray(from * 3, from * 3 + 3), to * 3));
        const filtered = MeshoptEncoder.encodeFilterExp(sorted, count, 12, BITS[name], name === 'POSITION' ? 'SharedComponent' : 'SharedVector');
        const accessor = { ...old.accessors[number], count };
        return [name, add(accessor, MeshoptEncoder.encodeVertexBuffer(filtered, count, 12), 12, count, { mode: 'ATTRIBUTES', filter: 'EXPONENTIAL' })];
      }));
      const small = new Uint8Array((count < 65536 ? Uint16Array : Uint32Array).from(order).buffer);
      const size = small.length / order.length;
      const accessor = { ...type, componentType: size === 2 ? 5123 : 5125 };
      done.set(key, { attributes: packedAttributes, indices: add(accessor, MeshoptEncoder.encodeIndexBuffer(small, order.length, size), size, order.length, { mode: 'TRIANGLES' }) });
    }
    Object.assign(triangles, done.get(key));
  }

  scene.buffers = [{ byteLength: packed }, { byteLength: unpacked, extensions: { [PACKED]: { fallback: true } } }];
  scene.extensionsUsed = scene.extensionsRequired = [...new Set([...(scene.extensionsUsed ?? []), PACKED])];
  const text = Buffer.from(JSON.stringify(scene));
  const described = Buffer.concat([text, Buffer.alloc((4 - (text.length % 4)) % 4, ' ')]);
  const head = Buffer.alloc(20);
  [0x46546c67, 2, 28 + described.length + packed, described.length, JSON_CHUNK].forEach((value, i) => head.writeUInt32LE(value, i * 4));
  const next = Buffer.alloc(8);
  [packed, BINARY_CHUNK].forEach((value, i) => next.writeUInt32LE(value, i * 4));
  return Buffer.concat([head, described, next, ...pieces]);
}

function megabytes(bytes) {
  return `${(bytes / 1e6).toFixed(1)} MB`;
}
