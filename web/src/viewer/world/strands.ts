import { MathUtils, Quaternion, Vector3 } from 'three';
import { position, profile } from '../../sim/road';
import { wrap } from '../../sim/land/alignment';
import { landAt } from '../../sim/land';
import { WIRES as rises } from '../../sim/scenery';
import { nameOf } from '../../sim/wreck';
import type { Damage, Piece } from './damage';
import type { Fragments } from './fragments';

const { clamp, smoothstep } = MathUtils;
const turn = new Quaternion();
const offset = new Vector3();
const pulled = new Vector3(), point = new Vector3(), last = new Vector3();
const first = new Vector3(), second = new Vector3(), batten = new Vector3();

export function support(station: number, left: number, name: string) {
  const { x, z } = position(station, left);
  return { name, foot: new Vector3(x, profile(station, left), z) };
}
type Support = ReturnType<typeof support>;
export type Span = { one: Support; two: Support; cuts: number[] };

export function endpoints({ station, left, span, name, attachment }: Piece): Span {
  const trial = name.startsWith('wires/trial/');
  const power = typeof attachment === 'number';
  const post = (end: number) => {
    if (trial) return support(station, left + (end - 0.5) * span, 'post/trial/' + (Number(name.split('/')[2]) + end));
    const at = wrap(station + span * end);
    const side = power || !end ? left : left > 0 ? landAt(at).left.fence : -landAt(at).right.fence;
    return support(at, side, nameOf(power ? 'pole' : 'post', at, side));
  };
  return { one: post(0), two: post(1), cuts: [] };
}

function delta(damage: Damage, post: Support, at: Vector3, out: Vector3) {
  const place = damage.places.get(post.name);
  if (!place) return out.setScalar(0);
  turn.fromArray(place, 3);
  offset.subVectors(at, post.foot).applyQuaternion(turn);
  return out.fromArray(place).add(offset).sub(at);
}

// A few centimetres of elastic give at the staple before the wire lets go.
export function tension(damage: Damage, span: Span, name: string, out: Vector3) {
  const { one, two, cuts } = span;
  const dx = two.foot.x - one.foot.x, dz = two.foot.z - one.foot.z;
  const length = Math.hypot(dx, dz);
  let pull = 0;
  for (let i = 0; i < rises.length; i++) {
    const place = damage.places.get(name + '#' + i);
    if (!place || !(place[0] || place[1] || place[2])) continue;
    const across = ((place[0] - one.foot.x) * dz - (place[2] - one.foot.z) * dx) / length;
    const release = cuts[i] === undefined ? 1 : Math.exp(-22 * Math.max(0, damage.time - cuts[i]));
    pull += clamp(across, -1.5, 1.5) * 0.021 * release;
  }
  return out.set(pull * dz / length, 0, -pull * dx / length);
}

function end(damage: Damage, post: Support, rise: number, out: Vector3) {
  const at = out.copy(post.foot);
  at.y += rise;
  const pull = damage.pull.get(post.name);
  if (pull) at.addScaledVector(pull, rise);
  return at.add(delta(damage, post, at, point));
}

// The power line remains attached to both insulators. Extra slack hangs lower as a support falls.
export function line(piece: Piece, original: Float32Array, { one, two }: Span, damage: Damage) {
  const { geometry, start, end, span, station, left } = piece;
  const points = geometry.getAttribute('position'), detail = geometry.getAttribute('detail');
  const along = detail.getY(start) - left;
  const height = Number(piece.attachment);
  const displacement = (post: Support, out: Vector3) => {
    const heading = position(station + (post === two ? span : 0)).heading;
    point.set(along * Math.cos(heading), height, -along * Math.sin(heading)).add(post.foot);
    delta(damage, post, point, out);
  };
  displacement(one, first);
  displacement(two, second);
  const sag = Math.max(0, -first.y - second.y) * 0.44;
  for (let i = start; i < end; i++) {
    const t = clamp((detail.getX(i) - station) / span, 0, 1);
    point.fromArray(original, (i - start) * 3).addScaledVector(first, 1 - t).addScaledVector(second, t);
    point.y = Math.max(MathUtils.lerp(one.foot.y, two.foot.y, t) + 0.025, point.y - sag * 4 * t * (1 - t));
    points.setXYZ(i, point.x, point.y, point.z);
  }
}

// At farm gates the solver uses the fence strands too. Keep each wooden half on its own hinge.
export function gate(piece: Piece, original: Float32Array, { one, two }: Span, damage: Damage) {
  const { geometry, start, end, span, station, name } = piece;
  const points = geometry.getAttribute('position'), detail = geometry.getAttribute('detail');
  const hit = damage.hits.get(name);
  const age = hit ? Math.max(0, damage.time - hit.time) : 0;
  const swing = (hit?.strands ? 1.4 : 0.27) * smoothstep(age, 0, hit?.strands ? 0.45 : 0.17);
  const direction = hit && (two.foot.z - one.foot.z) * hit.push[0] < (two.foot.x - one.foot.x) * hit.push[2] ? -1 : 1;
  for (let i = start; i < end; i++) {
    // Assign the whole face, including both corners on the join, to the same half.
    const face = i - i % 4;
    const middle = (detail.getX(face) + detail.getX(face + 2)) / 2;
    const post = middle < station + span / 2 ? one : two;
    const angle = direction * swing * (post === one ? 1 : -1);
    point.fromArray(original, (i - start) * 3).sub(post.foot);
    const x = point.x * Math.cos(angle) + point.z * Math.sin(angle);
    point.z = point.z * Math.cos(angle) - point.x * Math.sin(angle);
    point.x = x;
    point.add(post.foot);
    point.add(delta(damage, post, point, first));
    points.setXYZ(i, point.x, point.y, point.z);
  }
}

// Each bit is timed separately. A lower wire can already be loose while the top one still holds.
// Speeds, curl and damping after release are estimates. Anchor heights come from the fence layout.
export function fence(draw: Fragments, damage: Damage, name: string, { one, two, cuts }: Span) {
  const [dx, dz] = [two.foot.x - one.foot.x, two.foot.z - one.foot.z];
  const span = Math.hypot(dx, dz);
  const hit = damage.hits.get(name);
  let bearing = -1;
  let latest = 0;
  for (let i = 0; i < rises.length; i++) {
    const rise = rises[i];
    end(damage, one, rise, first);
    end(damage, two, rise, second);
    const place = damage.places.get(name + '#' + i);
    const taut = place && (place[0] !== 0 || place[1] !== 0 || place[2] !== 0);
    if (taut) pulled.fromArray(place);
    else pulled.lerpVectors(first, second, 0.5).y -= 0.04;
    const cut = !!((hit?.strands ?? 0) & (1 << i));
    const fraction = clamp(((pulled.x - one.foot.x) * dx + (pulled.z - one.foot.z) * dz) / (span * span), 0.06, 0.94);
    const age = cut ? Math.max(0, damage.time - (cuts[i] ?? hit!.time)) : 0;
    const loose = smoothstep(age, 0, 0.22);
    latest = Math.max(latest, cuts[i] ?? 0);
    const fall = smoothstep(age, 0.08, 0.65 + 0.05 * i);
    const wave = Math.sin(age * 32) * Math.exp(-age * 6);
    for (const sign of [1, -1]) {
      const from = sign > 0 ? first : second;
      const to = sign > 0 ? second : first;
      const share = sign > 0 ? fraction : 1 - fraction;
      const steps = cut ? 10 : 2;
      last.copy(from);
      for (let j = 1; j <= steps; j++) {
        const t = j / steps;
        point.lerpVectors(from, pulled, t);
        if (cut) {
          const curl = (0.09 + 0.08 * Math.sin(i * 7 + sign)) * Math.sin(13 * t + i);
          const reach = share * t * (0.74 + 0.07 * Math.sin(i * 2));
          const aside = sign * t * (loose * (0.3 + curl) + 0.63 * wave);
          point.x += loose * (from.x + (to.x - from.x) * reach - point.x) + aside * dz / span;
          point.z += loose * (from.z + (to.z - from.z) * reach - point.z) - aside * dx / span;
          const floor = MathUtils.lerp(one.foot.y, two.foot.y, sign > 0 ? reach : 1 - reach);
          point.y = Math.max(floor + 0.014, point.y + wave * t * 0.57 - fall * t * (rise * 2.35 + curl));
        }
        draw.beam(last, point, 0.014, 0x564c3d);
        last.copy(point);
      }
    }
    if (!cut) {
      bearing = i;
      batten.copy(pulled);
    }
  }
  if (bearing < 0) {
    const age = Math.max(0, damage.time - latest);
    const fall = smoothstep(age, 0, 0.55);
    const floor = (one.foot.y + two.foot.y) / 2 + 0.028;
    batten.lerpVectors(one.foot, two.foot, 0.5);
    const released = damage.places.get(name + '#' + cuts.indexOf(latest));
    if (released) batten.lerp(point.fromArray(released), 0.72 + 0.23 * fall);
    batten.y = floor + 0.67 * (1 - fall);
    offset.set(dx / span * fall, 1 - fall, dz / span * fall).setLength(0.51);
    first.subVectors(batten, offset);
    second.addVectors(batten, offset);
  } else {
    const swing = hit ? Math.sin(9 * (damage.time - hit.time)) * Math.exp(-2 * (damage.time - hit.time)) : 0;
    const angle = swing * 0.75 + (bearing < 2 ? 1.23 : 0.08);
    offset.set(dz / span * Math.sin(angle), Math.cos(angle), -dx / span * Math.sin(angle));
    first.copy(batten).addScaledVector(offset, 0.2 - rises[bearing]);
    second.copy(first).addScaledVector(offset, 1.04);
  }
  draw.beam(first, second, 0.028, 0x877460);
  if (name.startsWith('wires/trial/')) return;
  // Two more battens hang halfway between the central one and each post on longer field spans.
  for (const post of [one, two]) {
    end(damage, post, 0.2, last);
    end(damage, post, 1.23, pulled);
    draw.beam(last.lerp(first, 0.5), pulled.lerp(second, 0.5), 0.036, 0x877460);
  }
}
