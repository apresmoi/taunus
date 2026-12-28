// The floor that the car stands on. Only the shadow on it is drawn, so it has no edge.

import { Mesh, PlaneGeometry, ShaderMaterial } from 'three';
import type { Light } from './light';

const DARKEST = 0.74;

export class Floor {
  readonly mesh: Mesh<PlaneGeometry, ShaderMaterial>;

  constructor({ floor, floorSize, blend }: Light) {
    const material = new ShaderMaterial({
      uniforms: { ...floor, blend },
      transparent: true,
      depthWrite: false,
      vertexShader: /* glsl */ `
        varying vec2 vAt;
        void main() {
          vAt = uv;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: /* glsl */ `
        uniform sampler2D before, after;
        uniform float blend;
        varying vec2 vAt;
        void main() {
          float open = mix(texture2D(before, vAt).r, texture2D(after, vAt).r, blend);
          float far = length(vAt - 0.5) * 2.0;
          float least = 0.1 + 0.2 * far * far; // far out, the light from single directions would leave streaks
          gl_FragColor = vec4(vec3(0.02, 0.021, 0.024), smoothstep(least, 0.95, 1.0 - open) * ${DARKEST} * smoothstep(1.0, 0.45, far));
        }`,
    });
    this.mesh = new Mesh(new PlaneGeometry(floorSize, floorSize).rotateX(-Math.PI / 2), material);
    this.mesh.renderOrder = -1;
  }
}
