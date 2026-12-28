// Finds out from where a photo of the car was taken, out of spots on the car whose places in the photo are known.

import { Matrix3, Quaternion, Vector3 } from 'three';

/** From where a photo was taken. The camera looks along its own -Z. */
export interface Shot {
  eye: Vector3;
  rotation: Quaternion;
  /** The focal length, in halves of the photo's longer side. */
  focal: number;
}

/** A spot on the car in metres, and where it is in the photo: from the middle, to the right and up, in halves of the longer side. */
export interface Pair {
  at: Vector3;
  seen: [x: number, y: number];
}

const USUAL_LENS = 1.55; // of a phone, as `focal`
const LENS_FREEDOM = 0.5; // how far from that it may easily be, as a power of e
const LENS_WEIGHT = 0.004; // against the spots
const ROUGH = 18; // steps from each place to start at, and to the end from the best
const FINE = 60;

/** Where a spot is in the photo. Null behind the camera. */
export function seenFrom({ eye, rotation, focal }: Shot, at: Vector3): [x: number, y: number] | null {
  const { x, y, z } = at.clone().sub(eye).applyQuaternion(rotation.clone().invert());
  return z < -0.1 ? [(focal * x) / -z, (focal * y) / -z] : null;
}

/** How far off the pairs are, on average, in halves of the longer side. */
export function errorOf(shot: Shot, pairs: Pair[]): number {
  return Math.sqrt(pairs.reduce((sum, pair) => sum + missOf(shot, pair) ** 2, 0) / pairs.length);
}

export function missOf(shot: Shot, { at, seen }: Pair): number {
  const there = seenFrom(shot, at);
  return there ? Math.hypot(there[0] - seen[0], there[1] - seen[1]) : 2;
}

/** `near` is a guess, such as how the model stands on the screen. Needs at least five pairs that aren't all on a line. */
export function match(pairs: Pair[], near?: Shot): Shot {
  const starts = near ? [near] : [];
  const middle = pairs.reduce((sum, { at }) => sum.add(at), new Vector3()).divideScalar(pairs.length);
  for (let turn = 0; turn < 12; turn++) {
    for (const height of [0.4, 1.4]) {
      const eye = new Vector3(Math.sin((turn * Math.PI) / 6), 0, Math.cos((turn * Math.PI) / 6)).multiplyScalar(6).add(middle).setY(middle.y + height);
      starts.push({ eye, rotation: facing(eye, middle), focal: USUAL_LENS });
    }
  }
  const rough = starts.map((start) => improve(start, pairs, ROUGH)).sort((one, other) => costOf(one, pairs) - costOf(other, pairs));
  return improve(rough[0], pairs, FINE);
}

/** Upright, and looking from one place to another. */
export function facing(eye: Vector3, towards: Vector3): Quaternion {
  const back = eye.clone().sub(towards).normalize();
  const right = new Vector3(0, 1, 0).cross(back).normalize();
  const up = back.clone().cross(right);
  const m = new Matrix3().set(right.x, up.x, back.x, right.y, up.y, back.y, right.z, up.z, back.z).elements;
  // From the matrix to a quaternion, for a rotation that is never half a turn off
  const w = Math.sqrt(Math.max(0, 1 + m[0] + m[4] + m[8])) / 2;
  if (w > 1e-3) return new Quaternion((m[5] - m[7]) / (4 * w), (m[6] - m[2]) / (4 * w), (m[1] - m[3]) / (4 * w), w).normalize();
  return new Quaternion(0, 1, 0, 0);
}

function residuals(shot: Shot, pairs: Pair[]): number[] {
  const lens = (Math.log(shot.focal / USUAL_LENS) / LENS_FREEDOM) * LENS_WEIGHT * Math.sqrt(pairs.length);
  return [
    ...pairs.flatMap(({ at, seen }) => {
      const there = seenFrom(shot, at);
      if (!there) return [2, 2];
      const [dx, dy] = [there[0] - seen[0], there[1] - seen[1]];
      const far = Math.hypot(dx, dy);
      const share = far > TRUSTED ? Math.sqrt(TRUSTED / far) : 1; // one spot in a wrong place must not pull all the others along
      return [dx * share, dy * share];
    }),
    lens,
  ];
}

const TRUSTED = 0.04;

function costOf(shot: Shot, pairs: Pair[]): number {
  return residuals(shot, pairs).reduce((sum, value) => sum + value * value, 0);
}

/** Moved by seven numbers: metres to the right, up and back, turns about these, and the lens. */
function moved({ eye, rotation, focal }: Shot, by: number[]): Shot {
  const turn = new Vector3(by[3], by[4], by[5]);
  const angle = turn.length();
  return {
    eye: eye.clone().add(new Vector3(by[0], by[1], by[2]).applyQuaternion(rotation)),
    rotation: rotation.clone().multiply(new Quaternion().setFromAxisAngle(angle ? turn.normalize() : turn.set(1, 0, 0), angle)),
    focal: Math.min(Math.max(focal * Math.exp(by[6]), 0.7), 12),
  };
}

/** Levenberg and Marquardt's way downhill. */
function improve(start: Shot, pairs: Pair[], steps: number): Shot {
  let shot = start;
  let cost = costOf(shot, pairs);
  let damping = 0.01;
  for (let step = 0; step < steps; step++) {
    const now = residuals(shot, pairs);
    const slopes = Array.from({ length: 7 }, (_, k) => {
      const by = new Array<number>(7).fill(0);
      by[k] = 1e-5;
      return residuals(moved(shot, by), pairs).map((value, i) => (value - now[i]) / 1e-5);
    });
    const square = slopes.map((one) => slopes.map((other) => dot(one, other)));
    const right = slopes.map((one) => -dot(one, now));
    let found = false;
    for (let attempt = 0; attempt < 6 && !found; attempt++) {
      const by = solve(square.map((row, k) => row.map((value, l) => (k === l ? value * (1 + damping) + 1e-9 : value))), right);
      const next = by && moved(shot, by);
      const after = next ? costOf(next, pairs) : Infinity;
      if (after < cost) {
        found = true;
        damping /= 4;
        if (cost - after < 1e-12) step = steps;
        [shot, cost] = [next!, after];
      } else damping *= 6;
    }
    if (!found) break;
  }
  return shot;
}

function dot(one: number[], other: number[]): number {
  return one.reduce((sum, value, i) => sum + value * other[i], 0);
}

/** Gauss's elimination. Null if there is no answer. */
function solve(rows: number[][], right: number[]): number[] | null {
  const all = rows.map((row, i) => [...row, right[i]]);
  const many = all.length;
  for (let k = 0; k < many; k++) {
    const best = all.slice(k).reduce((index, row, i) => (Math.abs(row[k]) > Math.abs(all[index][k]) ? i + k : index), k);
    [all[k], all[best]] = [all[best], all[k]];
    if (Math.abs(all[k][k]) < 1e-14) return null;
    for (let i = k + 1; i < many; i++) {
      const share = all[i][k] / all[k][k];
      for (let j = k; j <= many; j++) all[i][j] -= share * all[k][j];
    }
  }
  const result = new Array<number>(many).fill(0);
  for (let i = many - 1; i >= 0; i--) result[i] = (all[i][many] - all[i].slice(i + 1, many).reduce((sum, value, j) => sum + value * result[i + 1 + j], 0)) / all[i][i];
  return result;
}
