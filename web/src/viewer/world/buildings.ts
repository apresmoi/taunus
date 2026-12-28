export { landmarks, village } from '../../sim/scenery';
export const buildings = `
void signPaint() { color = texture2D(atlas, coords).rgb * (.94 + .11 * mottling); }
void building() {
  if (kind == RAIL) {
    float scratch = noiseAt(vec2(station * .85, place.y * 163.));
    color -= vec3(.22, .26, .28) * smoothstep(.73, .86, scratch) * smoothstep(.57, .82, mottling);
    color += .055 * (noiseAt(place.xy * 91.) - .5);
  }
  if (kind != RAIL) {
    color *= .76 + .24 * smoothstep(-.2, 1., place.y);
    if (station > 3549. && station < 3601.) {
      float stain = noiseAt(vec2(station * 5., place.y * .78)) + .29 * mottling;
      color *= .77 + .23 * smoothstep(.08, .83, place.y - .28 * stain);
      color -= vec3(.11, .107, .085) * smoothstep(.72, 1., stain);
    }
    if (station >= 4000. && station <= 4300.) {
      float stain = noiseAt(vec2(station * 4., place.y * 1.2));
      color *= .81 + .19 * smoothstep(.16, 1.26, place.y - .51 * stain);
      color -= .14 * smoothstep(.66, .82, mottling * .4 + stain * .6);
    }
    if (station > 750. && station < 795. && left > 21.)
      color *= .89 + .11 * cos(place.y * 38.) * (1. - smoothstep(.04, .14, fwidth(place.y)));
  }
  color += .086 * (mottling - .5) + .08 * grit.r + .12 * (broad - .5);
}
`;
