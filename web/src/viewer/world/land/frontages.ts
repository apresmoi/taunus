import type { BufferAttribute, Vector3 } from 'three';

export interface Front {
  ax: number; az: number; bx: number; bz: number; top: number;
}
export interface House {
  x: number; z: number; top: number; start: number; middle: number;
}

// Both rays tangent to the roof in plan have to pass through the same
// facade. Test the top of the roof at the distance of the nearest eave.
// Leave room for a step of the camera between visibility updates.
export function hidden(eye: Vector3, house: House, wall: Front) {
  const radius = 8.6;
  if (wall.top < eye.y + .23) return false;
  const ax = wall.ax - eye.x, az = wall.az - eye.z;
  const bx = wall.bx - eye.x, bz = wall.bz - eye.z;
  const dx = house.x - eye.x, dz = house.z - eye.z;
  const a = ax * dz - az * dx, b = bx * dz - bz * dx;
  const turn = ax * bz - az * bx;
  if (a * b >= 0 || turn * (b - a) >= 0) return false;
  const margin = Math.sqrt(dx * dx + dz * dz);
  if (Math.abs(a) < margin + radius * Math.sqrt(ax * ax + az * az)
    || Math.abs(b) < margin + radius * Math.sqrt(bx * bx + bz * bz)) return false;
  const span = Math.hypot(bx - ax, bz - az);
  const distance = Math.abs(turn) / span;
  const reach = Math.abs(b - a) / span - radius;
  return distance > 1.3 && reach > distance &&
    (house.top - eye.y) * (distance + 1) < (wall.top - eye.y - .2) * reach;
}

// The back row occupies the tail of each index range. Compact just that
// tail when a house comes into view. No vertex moves, so the addresses of
// the breakable parts and their restored damage remain valid.
export function backRow(index: BufferAttribute, houses: House[], count: number, horizon: number) {
  if (!houses.length || !horizon) return;
  const visible = new Uint8Array(houses.length).fill(1);
  const near = index.array.slice(houses[0].start, count);
  const middle = index.array.slice(houses[0].middle, horizon);
  let cut = 0, last = false;
  return (eye: Vector3, fronts: Front[], close: boolean) => {
    let changed = last !== close;
    last = close;
    for (let i = 0; i < houses.length; i++) {
      const house = houses[i];
      let draw = 1;
      for (const wall of fronts) if (hidden(eye, house, wall)) {
        draw = 0;
        break;
      }
      if (draw !== visible[i]) changed = true;
      visible[i] = draw;
    }
    if (!changed) return cut;
    const key = close ? 'start' : 'middle';
    const source = close ? near : middle;
    const first = houses[0][key];
    let end = first;
    for (let i = 0; i < houses.length; i++) {
      if (!visible[i]) continue;
      const start = houses[i][key] - first;
      const finish = i + 1 < houses.length ? houses[i + 1][key] - first : source.length;
      index.array.set(source.subarray(start, finish), end);
      end += finish - start;
    }
    if (end > first) {
      index.addUpdateRange(first, end - first);
      index.needsUpdate = true;
    }
    cut = first + source.length - end;
    return cut;
  };
}
