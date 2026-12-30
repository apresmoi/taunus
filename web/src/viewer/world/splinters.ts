import { Quaternion, Vector3 } from 'three';
import { route } from '../../sim/road';
import type { Ground } from '../../sim/car';
import { randomSource } from '../../sim/scenery';
import type { Hit } from '../../sim/wreck';
import type { Fragments } from './fragments';

const ground: Ground = { height: 0, nx: 0, ny: 1, nz: 0, surface: 'grass' };
const axis = new Vector3(0, 1, 0);
const turn = new Quaternion();
const centre = new Vector3(), foot = new Vector3(), tip = new Vector3();
const lower = new Vector3(), upper = new Vector3(), outside = new Vector3();
const ring = new Vector3(), edge = new Vector3();
export const split = 0.4; // Estimated height of the fracture, near the bumper.

// A rim of torn sod around a dark socket, and the soil that came away with a post.
function earth(draw: Fragments, radius: number, clod: boolean) {
  const width = radius * (clod ? 1.8 : 1);
  const random = randomSource(612);
  const around = (point: Vector3, angle: number, size: number, height: number) =>
    point.set(Math.sin(angle) * size * width, height, Math.cos(angle) * size * width).applyQuaternion(turn).add(centre);
  const middle = around(tip, 0, 0, clod ? -0.18 : 0.007);
  around(upper, 0, 0.84, 0.036);
  around(lower, 0, 1.2, -0.018);
  for (let i = 1; i <= 14; i++) {
    const angle = i * Math.PI / 7;
    around(ring, angle, 0.69 + random() * 0.35, random() * 0.045 + 0.018);
    around(edge, angle, 1.1 + random() * 0.6, clod ? -0.08 : -0.018);
    draw.face(upper, ring, middle, middle, clod ? 0x60442a : 0x2c2119, 0.63 + random() * 0.4);
    draw.face(upper, ring, edge, lower, 0x7a5436, 0.67 + random() * 0.53);
    upper.copy(ring);
    lower.copy(edge);
  }
}

// Long grain leaves opposing spikes of wood. Close both torn sections so that the cut is solid from above.
function fracture(draw: Fragments, radius: number, stump: boolean) {
  const random = randomSource(413);
  const sign = stump ? 1 : -1;
  const around = (point: Vector3, angle: number, size: number, height: number) =>
    point.set(Math.sin(angle) * radius * size, height, Math.cos(angle) * radius * size).applyQuaternion(turn).add(centre);
  const middle = around(tip, 0, 0, split);
  around(upper, 0, 1, split);
  around(lower, 0, 1.16, stump ? -0.07 : split + 0.08);
  for (let i = 1; i <= 24; i++) {
    const angle = i * Math.PI / 12;
    const height = split + (i === 24 ? 0 : (random() - 0.42) * Math.min(0.24, radius * 1.8));
    around(ring, angle, 0.92 + random() * 0.11, height);
    around(edge, angle, 1.05 + random() * 0.11, stump ? -0.07 : split + 0.08);
    const light = 0.72 + 0.18 * Math.sin(angle) + random() * 0.3;
    draw.face(upper, ring, middle, middle, 0xe0b980, light);
    draw.face(upper, ring, edge, lower, stump ? 0x80634d : 0xb68c5c, light);
    if (i % 3 !== 0) {
      around(outside, angle + 0.09, 0.79 + random() * 0.4, split + sign * (0.055 + random() * 0.18));
      draw.face(upper, ring, outside, outside, i % 2 ? 0xd8aa73 : 0xb78c61, light);
    }
    upper.copy(ring);
    lower.copy(edge);
  }
}

export function splinters(draw: Fragments, hit: Hit, place?: Float32Array) {
  if (!hit.base) return;
  const { name, how, base: [x, y, z, radius] } = hit;
  centre.set(x, y, z);
  turn.identity();
  if (how === 'uprooted' || name.startsWith('rock/')) {
    route(x, z, ground);
    centre.y = ground.height;
    turn.setFromUnitVectors(axis, foot.set(ground.nx, ground.ny, ground.nz));
    earth(draw, radius * 1.48, false);
    if (place && how === 'uprooted') {
      turn.fromArray(place, 3);
      centre.fromArray(place);
      earth(draw, radius, true);
    }
  } else if (name.startsWith('tree/') || name.startsWith('pole/')) {
    if (how === 'broken') {
      fracture(draw, radius, true);
      if (place) {
        centre.fromArray(place);
        turn.fromArray(place, 3);
        fracture(draw, radius, false);
      }
    }
    // Strips of exposed sapwood fan out along the impact side of the trunk.
    const random = randomSource(717);
    const angle = Math.atan2(hit.at[0] - x, hit.at[2] - z);
    for (let i = 0; i < 14; i++) {
      const a = angle + (random() - 0.5) * 1.8;
      const strip = (out: Vector3, t: number, height: number, scale: number) =>
        out.set(Math.sin(t) * radius * scale, height, Math.cos(t) * radius * scale).applyQuaternion(turn).add(centre);
      const start = how === 'broken' ? split : Math.max(0.12, hit.at[1] - y - random() * 0.16);
      strip(upper, a, start, 1.18);
      strip(lower, a + random() * 0.28, start + 0.03, 1.18);
      strip(tip, a + 0.21, start + 0.12 + random() * 0.31, 1.03);
      draw.face(upper, lower, tip, tip, i % 3 ? 0xd9ae76 : 0x916147);
    }
  }
}
