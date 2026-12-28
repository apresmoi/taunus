// How parts look that are not shown as they are: lit up, under suspicion, see-through, or as Ford had them.

import { Color, DoubleSide, ShaderMaterial } from 'three';
import { t } from '../../lang';
import { type Look, PLAIN } from '../look/surface';

const ORANGE = 0xff7f45; // --accent in base.css
const BLUE = 0x3d8fd1; // --fords there

function marker(color: number, glow: number, roughness: number, opacity = 1): Look {
  return { ...PLAIN, color: new Color(color), glow: new Color(glow), roughness, opacity };
}

/** What the pistons of the running engine are coloured by, in order from when their cylinder fires. */
export const STROKES = [
  { name: t('Power'), color: 0xe4572e },
  { name: t('Exhaust'), color: 0x5f646b },
  { name: t('Intake'), color: 0x3d8fd1 },
  { name: t('Compression'), color: 0xf0b93a },
].map((stroke) => ({ ...stroke, look: marker(stroke.color, 0, 0.8) }));

export const MARKERS = {
  lit: marker(ORANGE, 0x7a2c0c, 0.8),
  suspect: marker(0xd08a66, 0x4a2010, 0.85, 0.6),
  /** Beside the one that is being checked, which the others must not hide. */
  suspectAside: marker(0xd08a66, 0x4a2010, 0.85, 0.22),
  /** Carries the engine's power in the chosen gear. */
  powered: marker(0xc98a6b, 0x33170b, 0.85),
};

/** How much of a see-through thing is left. Around something on its own, the rest of the car is only a hint. */
export const VEILS = { glass: 0.07, hint: 0.02 };

/** And of its edges. Around what is lit up inside it, the bodywork takes a step back. */
export const EDGES = { plain: 0.3, faint: 0.13, hint: 0.09 };

/** As Ford built it: where something out of line should be, or what was there instead of something else. */
export function makeFords(): ShaderMaterial {
  return new ShaderMaterial({
    uniforms: { color: { value: new Color(BLUE) } },
    transparent: true,
    depthWrite: false,
    side: DoubleSide,
    forceSinglePass: true,
    vertexShader: /* glsl */ `
      varying vec3 vWay, vToEye;
      void main() {
        vec4 at = modelViewMatrix * vec4(position, 1.0);
        vWay = normalMatrix * normal;
        vToEye = -at.xyz;
        gl_Position = projectionMatrix * at;
      }`,
    fragmentShader: /* glsl */ `
      uniform vec3 color;
      varying vec3 vWay, vToEye;
      void main() {
        gl_FragColor = vec4(color * (0.45 + 0.75 * abs(dot(normalize(vWay), normalize(vToEye)))), 0.5);
        #include <colorspace_fragment>
      }`,
  });
}
