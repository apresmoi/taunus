// The named parts of the engine, and lighting them up on the model.

import {
  BufferAttribute,
  BufferGeometry,
  Mesh,
  MeshBasicMaterial,
  Object3D,
  Vector3,
} from 'three';
import type { GuidePart } from '../../data/guide';

/** An entry of parts.json. Its place in the list is its id in parts.bin. */
interface PartEntry {
  name: string;
  center: [number, number, number];
  radius: number;
  label: [number, number, number];
}

export interface Part {
  guidePart?: GuidePart;
  name: string;
  /** A ball that holds nearly all of the part. */
  center: Vector3;
  radius: number;
  /** The spot on its surface that its name points at. */
  label: Vector3;
}

export class Parts {
  /** Add this to the scene. */
  readonly glow = new Object3D();

  private readonly glows: Mesh[];
  private readonly strong = glowing(0.38);
  private readonly faint = glowing(0.2);

  private constructor(
    readonly list: Part[],
    /** The part each triangle belongs to, in the order of the model file. */
    private readonly ids: Uint8Array,
    geometry: BufferGeometry,
  ) {
    this.glows = trianglesByPart(geometry, ids, list.length).map((triangles) => {
      // Each highlight uses the original vertices and its own triangles.
      const own = new BufferGeometry().setAttribute('position', geometry.getAttribute('position'));
      const mesh = new Mesh(own, this.strong);
      mesh.geometry.setIndex(new BufferAttribute(triangles, 1));
      mesh.visible = false;
      return mesh;
    });
    this.glow.add(...this.glows);
  }

  static async load(url: string, idsUrl: string, geometry: BufferGeometry, signal: AbortSignal): Promise<Parts> {
    const [entries, ids] = await Promise.all([
      fetched(url, signal).then((response) => response.json() as Promise<PartEntry[]>),
      fetched(idsUrl, signal).then((response) => response.arrayBuffer()),
    ]);
    const list = entries.map(({ name, center, radius, label }) => ({
      name,
      center: new Vector3(...center),
      radius,
      label: new Vector3(...label),
    }));
    signal.throwIfAborted();
    return new Parts(list, new Uint8Array(ids), geometry);
  }

  dispose() {
    for (const mesh of this.glows) mesh.geometry.dispose();
    this.strong.dispose();
    this.faint.dispose();
    this.glow.removeFromParent();
  }

  /** The part a triangle belongs to, if it has a name. */
  at(triangle: number | undefined): Part | null {
    return triangle === undefined ? null : (this.list[this.ids[triangle]] ?? null);
  }

  light(lit: Part[], faintly: Part[] = []) {
    this.glows.forEach((mesh, id) => {
      const strong = lit.includes(this.list[id]);
      mesh.material = strong ? this.strong : this.faint;
      mesh.visible = strong || faintly.includes(this.list[id]);
    });
  }
}

function glowing(opacity: number): MeshBasicMaterial {
  return new MeshBasicMaterial({
    color: 0xff7f45, // the accent colour in style.css
    transparent: true,
    opacity,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
    toneMapped: false,
  });
}

async function fetched(url: string, signal: AbortSignal): Promise<Response> {
  const response = await fetch(url, { signal });
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response;
}

/** The corners of each part's triangles. */
function trianglesByPart(geometry: BufferGeometry, ids: Uint8Array, count: number): Uint32Array[] {
  const index = geometry.getIndex()!;
  const sizes = new Array<number>(count).fill(0);
  for (const id of ids) if (id < count) sizes[id] += 3;
  const corners = sizes.map((size) => new Uint32Array(size));
  const filled = new Array<number>(count).fill(0);
  ids.forEach((id, triangle) => {
    if (id >= count) return;
    for (let corner = 0; corner < 3; corner++) corners[id][filled[id]++] = index.getX(triangle * 3 + corner);
  });
  return corners;
}
