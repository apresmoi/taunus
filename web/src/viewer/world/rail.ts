import { MathUtils, Vector3 } from 'three';
import { position, profile } from '../../sim/road';
import { nameOf } from '../../sim/wreck';
import type { Damage, Piece } from './damage';
import { Surface } from './surfaces';

const point = new Vector3();
const { clamp, lerp } = MathUtils;
const height = 0.67; // Centre of the collision shape, in metres.

export function beside(piece: Piece, by: number) {
  return nameOf('rail', piece.station + by * piece.span, piece.left);
}

// The solver reports the turn of a post at the centre of each span. Recover its lateral
// translation at the ribs. Sample the same cubic from both sides of every bolted joint.
export function rail(piece: Piece, original: Float32Array, damage: Damage) {
  const { start, end, geometry, station, left, span } = piece;
  const points = geometry.getAttribute('position'), detail = geometry.getAttribute('detail');
  const paint = geometry.getAttribute('tint'), uv = geometry.getAttribute('uv');
  const samples = [];
  const scars = [];
  for (let by = -2; by <= 2; by++) {
    const name = beside(piece, by);
    const hit = damage.hits.get(name);
    const place = damage.places.get(name);
    if (hit) scars.push({ hit, color: damage.paint.get(name)! });
    if (!place) {
      samples.push(0);
      continue;
    }
    const heading = position(station + (by + 0.5) * span).heading;
    const [, , , x, , z, w] = place;
    const along = -z * Math.cos(heading) - x * Math.sin(heading);
    samples.push(height * 2 * w * along / Math.max(0.24, 1 - 2 * (x * x + z * z)));
  }
  for (let i = start; i < end; i++) {
    point.fromArray(original, 3 * (i - start));
    const at = detail.getX(i), side = detail.getY(i);
    const u = clamp((at - station) / span, 0, 1);
    const k = u < 0.5 ? 1 : 2, t = u < 0.5 ? u + 0.5 : u - 0.5;
    const a = samples[k], b = samples[k + 1];
    const away = lerp(a, b, t * t * (3 - 2 * t)) +
      0.5 * t * (1 - t) * ((1 - t) * (b - samples[k - 1]) - t * (samples[k + 2] - a));
    const y = point.y - profile(at, left);
    const heading = position(at).heading;
    const tilt = Math.atan2(away, height);
    let slide = away * (y / height);
    if (detail.getZ(i) === Surface.RAIL) {
      let strength = 0;
      for (const { hit, color } of scars) {
        const dx = point.x - hit.at[0], dz = point.z - hit.at[2];
        const distance = Math.abs(dx * Math.sin(heading) + dz * Math.cos(heading));
        const rub = (1 - MathUtils.smoothstep(distance, 0.25, 2.35)) * Math.min(1, Math.abs(away) * 4.5);
        if (rub <= strength) continue;
        strength = rub;
        uv.setXY(i, -rub, y);
        paint.setXYZ(i, color.r, color.g, color.b);
      }
      // Squash the two corrugations into the web in the tyre and bumper track.
      slide -= (side - left + Math.sign(left) * 0.04) * strength * 0.94;
    }
    point.x += Math.cos(heading) * slide;
    point.z -= Math.sin(heading) * slide;
    point.y -= y * (1 - Math.cos(tilt)) * 0.63;
    points.setXYZ(i, point.x, point.y, point.z);
  }
}
