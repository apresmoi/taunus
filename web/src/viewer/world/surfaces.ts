import { scenerySurface } from '../../sim/scenery';

export const Surface = {
  ...scenerySurface,
  GROUND: 0,
  WALL: 1,
  WIRE: 1.05,
  TUFT: 2,
  LEAF: 3,
  PLANE: 5,
  GUM: 6,
  PORTRAIT: 7,
  BLADE: 8,
  SIGN: 9,
  OAK: 10,
};

export const surfaces = Object.entries(Surface)
  .map(([name, value]) => `const float ${name} = ${value.toFixed(2)};`)
  .join('\n');
