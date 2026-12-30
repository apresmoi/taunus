import { BufferAttribute, BufferGeometry, type Group, Mesh, ShaderMaterial, Sphere, Vector3 } from 'three';
import { length, position } from '../../../sim/road';
import { Tile } from '../tile';
import type { Damage } from '../damage';
import type { Parcel } from './tile.worker';

const centres = Array.from({ length: Math.ceil(length / 100) }, (_, index) => {
  const begin = index * 100;
  return { begin, ...position((begin + Math.min(length, begin + 100)) / 2) };
});

export function stream(group: Group, phone: boolean, damage: Damage, invalidate: () => void) {
  const worker = new Worker(new URL('./tile.worker.ts', import.meta.url), { type: 'module' });

  type Loaded = { meshes: Mesh[]; skip: number; count: number };
  const active = new Map<number, Loaded>();
  const queue = new Set<number>();
  const waiting = new Set<number>();
  let material = new ShaderMaterial();
  let disposed = false;
  let resolve: () => void;
  let reject: (reason: unknown) => void;
  const ready = new Promise<void>((done, fail) => { resolve = done; reject = fail; });
  const range = phone ? 430 : 760;
  const previous = new Vector3(Infinity, 0, 0);
  let busy = false;
  let destination: { tiles: number[]; finish: (arrived: boolean) => void } | undefined;

  function cancel() {
    destination?.finish(false);
    destination = undefined;
  }
  // Keep the old scene on screen until the road under the new camera exists.
  function prepare(station: number) {
    cancel();
    const point = position(station);
    const tiles = centres.filter(({ x, z }) => Math.hypot(x - point.x, z - point.z) < 156)
      .map(tile => tile.begin);
    return new Promise<boolean>(finish => {
      destination = { tiles, finish };
      request();
    });
  }

  function request() {
    if (disposed) return;
    const need = destination?.tiles.find(begin => !active.has(begin));
    if (destination && need === undefined) {
      destination.finish(true);
      destination = undefined;
    }
    if (busy) return;
    const begin = need ?? queue.values().next().value;
    if (begin === undefined) return;
    queue.delete(begin);
    waiting.add(begin);
    busy = true;
    worker.postMessage({ begin, phone });
  }
  function remove(mesh: Mesh) {
    group.remove(mesh);
    damage.unregister(mesh.geometry);
    mesh.geometry.dispose();
  }
  function detail({ meshes, skip, count }: Loaded, distance: number) {
    meshes[1].visible = distance < (phone ? 115 : 164);
    if (!skip) return;
    const road = meshes[0].geometry;
    if (distance < (phone ? 142 : 195)) road.setDrawRange(0, count);
    else road.setDrawRange(skip, road.index!.count - skip);
  }
  function update(eye: Vector3) {
    if (previous.distanceToSquared(eye) < 100) return;
    previous.copy(eye);
    queue.clear();
    const nearby = centres.map(({ begin, x, z }) => ({ begin, distance: Math.hypot(x - eye.x, z - eye.z) }));
    for (const { begin, distance } of nearby.sort((a, b) => a.distance - b.distance)) {
      const tile = active.get(begin);
      if (tile && distance > range + 155 && !destination?.tiles.includes(begin)) {
        for (const mesh of tile.meshes) remove(mesh);
        active.delete(begin);
      } else if (tile) {
        detail(tile, distance);
      } else if (!waiting.has(begin) && distance < range + 65) queue.add(begin);
    }
    request();
  }
  worker.onerror = event => {
    cancel();
    reject(event.error ?? new Error(event.message));
  };
  worker.onmessage = ({ data }: MessageEvent<{ begin: number; parcels: Parcel[] }>) => {
    if (disposed) return;
    const { begin, parcels } = data;
    const meshes = parcels.map(({ parts, centre, radius, indices, attributes }) => {
      const geometry = new BufferGeometry();
      geometry.boundingSphere = new Sphere(new Vector3(...centre), radius);
      for (const { name, values, size } of attributes) geometry.setAttribute(name, new BufferAttribute(values, size));
      geometry.setIndex(new BufferAttribute(indices, 1));
      const tile = new Tile(begin, phone);
      tile.parts.push(...parts);
      damage.register(tile, geometry);
      const mesh = new Mesh(geometry, material);
      group.add(mesh);
      return mesh;
    });
    const loaded = { meshes, skip: parcels[0].skip, count: parcels[0].count };
    const centre = centres[begin / 100];
    detail(loaded, Math.hypot(centre.x - previous.x, centre.z - previous.z));
    active.set(begin, loaded);
    if (meshes[0].geometry.boundingSphere!.distanceToPoint(previous) < 82) invalidate();
    busy = false;
    waiting.delete(begin);
    if (active.size >= 4) resolve();
    request();
  };
  const start = position(20);
  update(new Vector3(start.x, 0, start.z));
  return {
    ready, update, prepare, cancel,
    attach(surface: ShaderMaterial) {
      material.dispose();
      material = surface;
      for (const { meshes } of active.values()) for (const mesh of meshes) mesh.material = material;
    },
    dispose() {
      cancel();
      disposed = true;
      worker.terminate();
      for (const { meshes } of active.values()) for (const mesh of meshes) remove(mesh);
      active.clear();
      resolve();
    },
  };
}
