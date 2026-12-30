import { BufferAttribute, BufferGeometry, type Group, Mesh, ShaderMaterial, Sphere, Vector3 } from 'three';
import { length, position } from '../../../sim/road';
import { Material, Tile } from '../tile';
import type { Damage } from '../damage';
import type { lighting } from '../light';
import { backRow, type Front } from './frontages';
import type { Parcel } from './tile.worker';

const centres = Array.from({ length: Math.ceil(length / 100) }, (_, index) => {
  const begin = index * 100;
  return { begin, ...position((begin + Math.min(length, begin + 100)) / 2) };
});

export function stream(group: Group, phone: boolean, damage: Damage, invalidate: () => void) {
  const worker = new Worker(new URL('./tile.worker.ts', import.meta.url), { type: 'module' });

  type Patch = { x: number; z: number; start: number; end: number };
  type Loaded = {
    meshes: Mesh[]; skip: number; count: number; horizon: number; roots: Patch[];
    fronts: Front[]; visible: ReturnType<typeof backRow>;
  };
  const active = new Map<number, Loaded>();
  const queue = new Set<number>();
  const waiting = new Set<number>();
  let material = new ShaderMaterial();
  const surfaces = Object.keys(Material).map(() => material);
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
  function detail({ meshes, skip, count, horizon, roots }: Loaded, distance: number) {
    // Keep a ten metre allowance for the next visibility update. All the flowers have
    // sunk into the turf before a plant drops out of the range.
    const grass = meshes[1];
    let first = Infinity, last = 0;
    if (distance < 135) {
      for (const root of roots) {
        if ((root.x - previous.x) ** 2 + (root.z - previous.z) ** 2 > 72 ** 2) continue;
        first = Math.min(first, root.start);
        last = Math.max(last, root.end);
      }
    }
    grass.visible = first < last;
    if (grass.visible) grass.geometry.setDrawRange(first, last - first);
    if (!skip) return;
    const road = meshes[0].geometry;
    const range = horizon ? (phone ? 82 : 98) : phone ? 142 : 195;
    if (distance < range) road.setDrawRange(0, count);
    else if (horizon && distance > (phone ? 166 : 206)) road.setDrawRange(horizon, road.index!.count - horizon);
    else road.setDrawRange(skip, (horizon || road.index!.count) - skip);
  }
  const lastView = new Vector3(Infinity, 0, 0);
  function view(eye: Vector3) {
    if (lastView.distanceToSquared(eye) < 1 && Math.abs(lastView.y - eye.y) < .17) return;
    lastView.copy(eye);
    const fronts: Front[] = [];
    for (const tile of active.values()) {
      for (const front of tile.fronts)
        if ((front.ax - eye.x) ** 2 + (front.az - eye.z) ** 2 < 75 ** 2) fronts.push(front);
    }
    for (const { meshes, visible, count, horizon } of active.values()) {
      if (!visible) continue;
      const geometry = meshes[0].geometry;
      const start = geometry.drawRange.start;
      if (start === horizon) continue;
      const cut = visible(eye, fronts, !start);
      geometry.setDrawRange(start, (start ? horizon - count : count) - cut);
    }
  }
  function update(eye: Vector3) {
    if (previous.distanceToSquared(eye) < 100) return view(eye);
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
    lastView.x = Infinity;
    view(eye);
    request();
  }
  worker.onerror = event => {
    cancel();
    reject(event.error ?? new Error(event.message));
  };
  worker.onmessage = ({ data }: MessageEvent<{ begin: number; parcels: Parcel[] }>) => {
    if (disposed) return;
    const { begin, parcels } = data;
    const meshes = parcels.map(({ groups, parts, centre, radius, indices, attributes }) => {
      const geometry = new BufferGeometry();
      geometry.boundingSphere = new Sphere(new Vector3(...centre), radius);
      for (const { name, values, size } of attributes) geometry.setAttribute(name, new BufferAttribute(values, size));
      geometry.setIndex(new BufferAttribute(indices, 1));
      geometry.groups = groups;
      const tile = new Tile(begin, phone);
      tile.parts.push(...parts);
      damage.register(tile, geometry);
      const mesh = new Mesh(geometry, groups.length ? surfaces : material);
      group.add(mesh);
      return mesh;
    });
    // Each four vertices of a plant make two triangles in the index buffer.
    const roots = parcels[1].parts.map(({ station, left, start, end }) => {
      const { x, z } = position(station, left);
      return { x, z, start: start * 1.5, end: end * 1.5 };
    });
    const { skip, count, horizon, fronts, rear } = parcels[0];
    const visible = backRow(meshes[0].geometry.index!, rear, count, horizon);
    const loaded = { meshes, skip, count, horizon, roots, fronts, visible };
    if (visible || fronts.length) lastView.x = Infinity;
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
    attach(light: ReturnType<typeof lighting>) {
      material.dispose();
      material = light.material;
      surfaces[Material.SURFACE] = material;
      surfaces[Material.GROUND] = light.road;
      surfaces[Material.MIDDLE] = light.middle;
      surfaces[Material.VERGE] = light.verge;
      for (const { meshes } of active.values()) {
        for (const mesh of meshes) mesh.material = mesh.geometry.groups.length ? surfaces : material;
      }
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
