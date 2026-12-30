// History belongs to the drive. Tiles can leave the scene and come back while a crash is still in progress.
import { type BufferAttribute, type BufferGeometry, Color, Group, Quaternion, type ShaderMaterial, Vector3 } from 'three';
import { position, profile } from '../../sim/road';
import { WIRES } from '../../sim/scenery';
import type { Hit, Whereabouts } from '../../sim/wreck';
import { debris } from './debris';
import { Fragments } from './fragments';
import { beside, rail } from './rail';
import { crumple, panels } from './saloon';
import { endpoints, fence, gate, line, type Span, tension } from './strands';
import { splinters, split } from './splinters';
import type { Tile } from './tile';

export type Piece = Tile['parts'][number] & { geometry: BufferGeometry; shape?: Float32Array };
type Original = { position: Float32Array; tint?: Float32Array; uv?: Float32Array };

function update(piece: Piece, channel: string, original?: Float32Array) {
  const attribute = piece.geometry.getAttribute(channel) as BufferAttribute;
  const start = piece.start * attribute.itemSize;
  if (original) attribute.array.set(original, start);
  attribute.addUpdateRange(start, (piece.end - piece.start) * attribute.itemSize);
  attribute.needsUpdate = true;
}

const point = new Vector3(), foot = new Vector3(), to = new Vector3(), turn = new Quaternion();
const up = new Vector3(0, 1, 0);

export class Damage {
  constructor(private readonly invalidate: () => void) {}
  readonly hits = new Map<string, Hit>();
  readonly paint = new Map<string, Color>();
  readonly pull = new Map<string, Vector3>();
  places = new Map<string, Float32Array>();
  time = 0;
  private readonly pieces = new Map<string, Piece[]>();
  private readonly byGeometry = new Map<BufferGeometry, Piece[]>();
  private readonly changed = new Map<Piece, Original>();
  private readonly shown = new Map<string, Float32Array>();
  private readonly spans = new Map<string, Span>();
  private readonly hanging = new Map<string, Set<string>>();
  private readonly torn = new Map<string, number[]>();
  private readonly active = new Set<string>();
  private readonly dirty = new Set<string>();
  private readonly landed = new Set<string>();
  private until = 0;
  private fragments?: Fragments;
  private debris?: ReturnType<typeof debris>;

  prepare(material: ShaderMaterial) {
    const group = new Group();
    this.fragments = new Fragments(material, 8192);
    this.debris = debris(material.uniforms.grain.value);
    group.add(this.fragments.mesh, this.debris.mesh);
    return group;
  }

  register(tile: Tile, geometry: BufferGeometry) {
    const pieces: Piece[] = [];
    this.byGeometry.set(geometry, pieces);
    for (const part of tile.parts) {
      if (part.start === part.end) continue;
      const list = this.pieces.get(part.name) ?? [];
      const piece: Piece = { ...part, geometry };
      if (part.kind === 'car') piece.shape = panels(piece);
      list.push(piece);
      pieces.push(piece);
      this.pieces.set(part.name, list);
      if (part.kind === 'wires' && !this.spans.has(part.name)) {
        const span = endpoints(piece);
        span.cuts = this.torn.get(part.name) ?? [];
        this.spans.set(part.name, span);
        for (const { name } of [span.one, span.two]) {
          const attached = this.hanging.get(name) ?? new Set();
          attached.add(part.name);
          this.hanging.set(name, attached);
          if (this.hits.has(name)) this.dirty.add(part.name);
        }
      }
      if (this.hits.has(part.name) || (part.kind === 'rail' && this.places.size)) this.dirty.add(part.name);
    }
  }

  private restore(piece: Piece, original: Original) {
    update(piece, 'position', original.position);
    if (original.uv) update(piece, 'uv', original.uv);
    if (original.tint) update(piece, 'tint', original.tint);
  }

  unregister(geometry: BufferGeometry) {
    const pieces = this.byGeometry.get(geometry);
    if (!pieces) return;
    this.byGeometry.delete(geometry);
    for (const piece of pieces) {
      const { name } = piece;
      const list = this.pieces.get(name)!;
      const original = this.changed.get(piece);
      if (original) this.restore(piece, original);
      this.changed.delete(piece);
      list.splice(list.indexOf(piece), 1);
      if (list.length) continue;
      this.pieces.delete(name);
      if (this.hits.has(name)) this.dirty.add(name);
      const span = this.spans.get(name);
      if (!span) continue;
      for (const post of [span.one, span.two]) {
        const attached = this.hanging.get(post.name);
        attached?.delete(name);
        if (!attached?.size) this.hanging.delete(post.name);
      }
      this.spans.delete(name);
      if (this.active.delete(name)) this.dirty.add(name);
    }
  }

  receive(hit: Hit | null, colour?: string) {
    if (hit) {
      const { name, strands, time } = hit;
      if (strands) {
        const cuts = this.torn.get(name) ?? [];
        for (let i = 0; i < WIRES.length; i++) if (strands & (1 << i)) cuts[i] ??= time;
        this.torn.set(name, cuts);
        const span = this.spans.get(name);
        if (span) span.cuts = cuts;
      }
      if (name.startsWith('rail/')) this.paint.set(name, new Color(colour || '#253443').convertLinearToSRGB());
      const before = this.hits.get(name);
      if (!before || hit.how !== before.how || hit.strands !== before.strands) this.debris?.scatter(hit);
      this.hits.set(name, hit);
      this.dirty.add(name);
      this.until = Math.max(this.until, time + (name.startsWith('tree/') ? 3.5 : 1.4));
      this.invalidate();
      return;
    }
    for (const [piece, original] of this.changed) this.restore(piece, original);
    if (this.hits.size || this.changed.size) this.invalidate();
    for (const name of this.torn.keys()) {
      const span = this.spans.get(name);
      if (span) span.cuts = [];
    }
    this.fragments?.finish();
    this.debris?.reset();
    this.until = 0;
    this.changed.clear();
    this.shown.clear();
    this.hits.clear();
    this.paint.clear();
    this.pull.clear();
    this.torn.clear();
    this.dirty.clear();
    this.active.clear();
    this.landed.clear();
    this.places = new Map();
  }

  hasLanded(name: string) {
    return this.landed.has(name);
  }

  land(hit: Hit, position: Vector3) {
    if (this.landed.has(hit.name)) return;
    this.landed.add(hit.name);
    this.until = Math.max(this.until, this.time + 1.6);
    this.debris?.scatter({ ...hit, time: this.time }, position);
    this.invalidate();
  }

  get moving() {
    return this.time < this.until || !!this.debris?.mesh.geometry.instanceCount;
  }

  follow({ now }: Whereabouts, time: number) {
    const advancing = time !== this.time && this.time < this.until;
    this.time = time;
    this.debris?.update(time);
    this.places = now;
    for (const [name, place] of now) {
      const hash = name.indexOf('#');
      const root = hash < 0 ? name : name.slice(0, hash);
      // A body can be ready before contact. A neighbouring rail can move without a direct hit.
      if (!this.hits.has(root) && !name.startsWith('rail/')) continue;
      let last = this.shown.get(name);
      if (last && last.every((value, i) => value === place[i])) continue;
      if (!last) this.shown.set(name, (last = new Float32Array(place.length)));
      last.set(place);
      this.dirty.add(root);
      const piece = this.pieces.get(root)?.[0];
      if (piece?.kind === 'rail') for (const by of [-2, -1, 1, 2]) this.dirty.add(beside(piece, by));
      for (const wire of this.hanging.get(root) ?? []) this.dirty.add(wire);
    }
    if (!this.dirty.size && !advancing) return;
    this.invalidate();
    for (const name of this.dirty) {
      if (this.spans.has(name) && this.pieces.get(name)?.[0].attachment === undefined) this.active.add(name);
    }
    if (advancing) for (const name of this.hits.keys()) {
      if (this.pieces.get(name)?.[0].attachment === 'gate') this.dirty.add(name);
    }
    this.pull.clear();
    for (const name of this.active) {
      const span = this.spans.get(name)!;
      const force = tension(this, span, name, point);
      for (const post of [span.one, span.two]) {
        if (this.hits.has(post.name)) continue;
        const total = this.pull.get(post.name) ?? new Vector3();
        this.pull.set(post.name, total.add(force));
        this.dirty.add(post.name);
      }
    }
    for (const name of this.dirty) {
      const span = this.spans.get(name);
      const place = now.get(name);
      for (const piece of this.pieces.get(name) ?? []) {
        if (span && piece.attachment === undefined) {
          if (this.changed.has(piece)) continue;
          this.remember(piece);
          piece.geometry.getAttribute('position').array.fill(0, piece.start * 3, piece.end * 3);
        } else if (span && piece.attachment === 'gate') gate(piece, this.remember(piece), span, this);
        else if (span) line(piece, this.remember(piece), span, this);
        else if (piece.kind === 'rail') {
          rail(piece, this.remember(piece), this);
          update(piece, 'tint');
          update(piece, 'uv');
        } else if (this.pull.has(name)) {
          const force = this.pull.get(name)!;
          const original = this.remember(piece);
          const points = piece.geometry.getAttribute('position');
          const base = profile(piece.station, piece.left);
          for (let i = piece.start; i < piece.end; i++) {
            point.fromArray(original, 3 * (i - piece.start));
            point.addScaledVector(force, point.y - base);
            points.setXYZ(i, point.x, point.y, point.z);
          }
        } else if (place) this.move(piece, this.remember(piece), place);
        else continue;
        update(piece, 'position');
      }
    }
    this.dirty.clear();
    const draw = this.fragments;
    if (!draw) return;
    for (const name of this.active) fence(draw, this, name, this.spans.get(name)!);
    for (const hit of this.hits.values()) {
      if (this.pieces.has(hit.name) || hit.name.startsWith('tree/')) splinters(draw, hit, now.get(hit.name));
    }
    draw.finish();
  }

  private remember(piece: Piece) {
    const { geometry, start, end, kind } = piece;
    let original = this.changed.get(piece);
    if (!original) {
      const copy = (name: string, size: number) => geometry.getAttribute(name).array.slice(start * size, end * size) as Float32Array;
      original = { position: copy('position', 3) };
      if (kind === 'rail' || kind === 'car') original.uv = copy('uv', 2);
      if (kind === 'rail') original.tint = copy('tint', 3);
      this.changed.set(piece, original);
    }
    return original.position;
  }

  private move(piece: Piece, original: Float32Array, place: Float32Array) {
    const { station, left, start, end, geometry, kind, name } = piece;
    const hit = this.hits.get(name);
    if (piece.shape && hit?.dents) {
      crumple(piece, piece.shape, place, hit.dents);
      update(piece, 'uv');
      return;
    }
    const points = geometry.getAttribute('position');
    const { x, z, heading } = position(station, left);
    foot.set(x, profile(station, left), z);
    to.fromArray(place);
    turn.fromArray(place, 3);
    if (kind === 'car') turn.multiply(new Quaternion().setFromAxisAngle(up, -heading));
    const broken = hit?.how === 'broken';
    for (let i = start; i < end; i++) {
      point.fromArray(original, (i - start) * 3).sub(foot);
      if (kind === 'pole' && broken) point.y = Math.max(split, point.y);
      const anchor = kind === 'sign' && !broken ? Math.min(0.17, Math.max(0, point.y)) : 0;
      point.y -= anchor;
      point.applyQuaternion(turn).add(to);
      points.setXYZ(i, point.x, point.y + anchor, point.z);
    }
  }

  clear() {
    this.receive(null);
    this.pieces.clear();
    this.byGeometry.clear();
    this.spans.clear();
    this.hanging.clear();
    this.fragments?.dispose();
    this.fragments = undefined;
    this.debris?.dispose();
    this.debris = undefined;
  }
}
