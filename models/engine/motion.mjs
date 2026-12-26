// Places every node of engine.glb for a crank angle, using nothing but engine.json. No libraries needed.
//
//   import { readFileSync } from 'node:fs';
//   const engine = JSON.parse(readFileSync('engine.json'));
//   place(engine, 'piston-1', rest, 90);
//
// `rest` is the node's place in the GLB: { translation: [x, y, z], rotation: [x, y, z, w] }. The result has the same
// form, in the car's frame and in metres, plus a scale. Nodes that do not move come back as they are. The timing belt
// bends as it runs, so it has a function of its own, beltRunner.

const RAD = Math.PI / 180;

const about = (axis, degrees) => [...axis.map((v) => v * Math.sin((degrees * RAD) / 2)), Math.cos((degrees * RAD) / 2)];
function times([ax, ay, az, aw], [bx, by, bz, bw]) {
  return [aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz];
}

/** Reads the lift curve or the followers' curve, which share their steps. */
function curve(values, { from, step }, away) {
  const at = (away - from) / step;
  const i = Math.floor(at);
  if (at < 0 || i >= values.length - 1) return 0;
  return values[i] + (at - i) * (values[i + 1] - values[i]);
}

function opening(valves, move, angle, values) {
  const away = ((angle - valves.full_lift_at[`${move.valve}-${move.cylinder}`] + 360) % 720 + 720) % 720 - 360;
  return curve(values, valves, away);
}

export function crank({ throw: radius, rod, throw_angle }, cylinder, angle) {
  const a = (angle + throw_angle[cylinder]) * RAD;
  const x = radius * Math.sin(a);
  const y = radius * Math.cos(a);
  return { x, y, pin: y + Math.sqrt(rod ** 2 - x ** 2), lean: Math.asin(x / rod) / RAD };
}

export function place(engine, name, rest, angle) {
  const { frame, nodes, valves, crank: sizes } = engine.motion;
  const move = nodes[name];
  const same = { ...rest, scale: [1, 1, 1] };
  if (!move) return same;
  const toCar = ([x, y, z]) => [0, 1, 2].map((i) => frame.x[i] * x + frame.y[i] * y + frame.z[i] * z);
  const shifted = (by) => toCar(by).map((v, i) => rest.translation[i] + v / 1000);
  const turned = (axis, degrees) => times(about(toCar(axis), degrees), rest.rotation);

  switch (move.move) {
    case 'turn':
      return { ...same, rotation: turned(move.axis, move.ratio * angle) };
    case 'piston':
      return { ...same, translation: shifted([0, crank(sizes, move.cylinder, angle).pin - crank(sizes, move.cylinder, 0).pin, 0]) };
    case 'rod': {
      const now = crank(sizes, move.cylinder, angle);
      const then = crank(sizes, move.cylinder, 0);
      return { ...same, translation: shifted([now.x - then.x, now.y - then.y, 0]), rotation: turned([0, 0, 1], now.lean) };
    }
    case 'valve': {
      const more = opening(valves, move, angle, valves.lift) - opening(valves, move, 0, valves.lift);
      return { ...same, translation: shifted(valves.along[move.valve].map((v) => -v * more)) };
    }
    case 'spring':
      return { ...same, scale: [1, 1 - opening(valves, move, angle, valves.lift) / valves.spring_length, 1] };
    case 'follower': {
      const more = opening(valves, move, angle, valves.follower_turn) - opening(valves, move, 0, valves.follower_turn);
      return { ...same, rotation: turned([0, 0, 1], move.valve === 'intake' ? -more : more) };
    }
    default:
      return same; // the belt keeps its place while its mesh runs: see beltRunner
  }
}

/** The pieces of the belt's path with their lengths, in millimetres and radians. */
function track({ pieces }) {
  let done = 0;
  return pieces.map(({ line, arc }) => {
    const from = done;
    if (line) {
      const [x, y, endX, endY] = line;
      const size = Math.hypot(endX - x, endY - y);
      done += size;
      return { from, size, x, y, wayX: (endX - x) / size, wayY: (endY - y) / size };
    }
    const [x, y, radius, start, sweep] = arc;
    const size = Math.abs(sweep) * RAD * radius;
    done += size;
    return { from, size, x, y, radius, start: start * RAD, side: Math.sign(sweep) };
  });
}

/** Where a point near the belt lies: distance along the path, and distance from it towards the belt's back. */
function locate(track, x, y) {
  let best = { off: Infinity, distance: 0 };
  for (const piece of track) {
    const [dx, dy] = [x - piece.x, y - piece.y];
    let along;
    let off;
    if (piece.radius) {
      const angle = piece.side * (Math.atan2(dy, dx) - piece.start) + 1e-6;
      along = (((angle % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)) * piece.radius;
      off = piece.side * (Math.hypot(dx, dy) - piece.radius);
    } else {
      along = dx * piece.wayX + dy * piece.wayY;
      off = dx * piece.wayY - dy * piece.wayX;
    }
    if (along > -1e-3 && along < piece.size + 1e-3 && Math.abs(off) < Math.abs(best.off)) best = { off, distance: piece.from + along };
  }
  return best;
}

/** The point of the path at a distance, and the direction from there to the belt's back. */
function pointAt(track, length, distance) {
  const at = ((distance % length) + length) % length;
  const piece = track.findLast(({ from }) => from <= at) ?? track[0];
  const along = at - piece.from;
  if (!piece.radius) return { x: piece.x + along * piece.wayX, y: piece.y + along * piece.wayY, outX: piece.wayY, outY: -piece.wayX };
  const angle = piece.start + (piece.side * along) / piece.radius;
  const [c, s] = [Math.cos(angle), Math.sin(angle)];
  return { x: piece.x + piece.radius * c, y: piece.y + piece.radius * s, outX: piece.side * c, outY: piece.side * s };
}

/**
 * Makes the timing belt run. `positions` and `normals` are the arrays of the timing-belt mesh as loaded from the GLB.
 * The function it returns writes them for a crank angle into the two arrays it is given:
 *
 *   const run = beltRunner(engine, geometry.attributes.position.array.slice(), geometry.attributes.normal.array.slice());
 *   run(angle, geometry.attributes.position.array, geometry.attributes.normal.array); // then set needsUpdate on both
 */
export function beltRunner(engine, positions, normals) {
  const { belt, ratios } = engine.motion;
  const path = track(belt);
  const points = [];
  for (let i = 0; i < positions.length; i += 3) {
    const { distance, off } = locate(path, positions[i] * 1000, positions[i + 1] * 1000);
    const { outX, outY } = pointAt(path, belt.length, distance);
    const [nx, ny] = [normals[i], normals[i + 1]];
    points.push({ distance, off, out: nx * outX + ny * outY, along: ny * outX - nx * outY });
  }
  return (angle, position, normal) => {
    points.forEach(({ distance, off, out, along }, n) => {
      const { x, y, outX, outY } = pointAt(path, belt.length, distance + ratios.belt_mm_per_degree * angle);
      position.set([(x + off * outX) / 1000, (y + off * outY) / 1000, positions[n * 3 + 2]], n * 3);
      normal.set([out * outX - along * outY, out * outY + along * outX, normals[n * 3 + 2]], n * 3);
    });
  };
}
