import { expect, test } from '@playwright/test';
import { Vector3 } from 'three';
import { errorOf, facing, match, type Pair, seenFrom } from '../src/viewer/car/match';

// Without a page: from where a photo was taken is only a matter of numbers.

const SPOTS = [[0.86, 0.31, 1.28], [0.86, 0.31, -1.29], [0.85, 0.8, -0.3], [0.75, 0.74, -2.2], [0.7, 0.93, 0.6], [0.55, 1.28, 0.2], [0.64, 1.01, -1.78], [0.85, 0.5, 1.8]].map((at) => new Vector3(...at));

test('the place that a photo was taken from is found from spots that were touched in it', () => {
  for (const [turn, away, focal] of [[1.2, 4.5, 1.5], [1.9, 6, 1.9], [2.3, 5, 1.3]]) {
    const eye = new Vector3(Math.sin(turn) * away, 1.5, Math.cos(turn) * away);
    const shot = { eye, rotation: facing(eye, new Vector3(0.2, 0.65, 0)), focal };
    // Fingers are off by some pixels, each time another way.
    const pairs = SPOTS.map((at, i): Pair => {
      const [x, y] = seenFrom(shot, at)!;
      return { at, seen: [x + 0.004 * Math.sin(i * 5), y + 0.004 * Math.cos(i * 7)] };
    });
    const found = match(pairs);
    expect(errorOf(found, pairs)).toBeLessThan(0.006);
    expect(found.eye.angleTo(eye)).toBeLessThan(0.05); // how far away it is hardly shows: a longer lens looks the same
  }
});

test('one spot in a wrong place does not spoil the others', () => {
  const eye = new Vector3(4.5, 1.5, 1);
  const shot = { eye, rotation: facing(eye, new Vector3(0, 0.65, 0)), focal: 1.5 };
  const pairs = SPOTS.map((at): Pair => ({ at, seen: seenFrom(shot, at)! }));
  pairs[2].seen = [pairs[2].seen[0] + 0.25, pairs[2].seen[1]];
  const found = match(pairs);
  expect(errorOf(found, pairs.filter((_, i) => i !== 2))).toBeLessThan(0.03);
});
