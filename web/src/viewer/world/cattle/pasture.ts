import { InstancedMesh, PlaneGeometry, ShaderMaterial } from 'three';
import { Surface } from '../surfaces';
import { canvas, Tile, type Point } from '../tile';
import { cattleAngle } from '../../../sim/scenery';
import { profile } from '../../../sim/road';
import type { Animal } from '../herd';

// Estimated dimensions in metres. Place the rim just short of the lowered muzzle.
export function pasture(animals: Animal[], phone: boolean) {
  const tile = new Tile(0, phone, canvas(1, 1));
  for (const { station, left, index } of animals) {
    if (index !== 6 && index !== 4) continue;
    const angle = cattleAngle(index);
    const base = profile(station, left);
    const point = (along: number, across: number, height: number): Point => [
      station + along * Math.cos(angle) - across * Math.sin(angle),
      left + along * Math.sin(angle) + across * Math.cos(angle),
      base + height,
    ];
    if (index === 4) {
      const [distance, offset] = point(.95, .31, 0);
      tile.box(distance, offset, base - .08, .16, .16, 1.39, 0x77614a, Surface.TIMBER);
      continue;
    }
    const edge = (i: number, radius: number, height: number) => {
      const turn = i * Math.PI / 12;
      return point(2.15 + radius * Math.cos(turn), radius * Math.sin(turn), height);
    };
    for (let i = 0; i < 24; i++) {
      const strip = (outer: number, bottom: number, inner: number, top: number, color: number, light = 1) =>
        tile.face([edge(i, outer, bottom), edge(i + 1, outer, bottom), edge(i + 1, inner, top), edge(i, inner, top)], color, light);
      const light = .71 + .21 * Math.cos(i * Math.PI / 12 + angle);
      strip(.91, -.07, .91, .73, 0x938f80, light);
      strip(.93, .73, .93, .78, 0xbcb7ab, light);
      strip(.93, .78, .84, .78, 0xc3beae);
      strip(.84, .78, .84, .72, 0x605e54);
      strip(.84, .72, 0, .72, 0x647b7a);
    }
  }
  return tile.geometry();
}

// The road shadow map fades at 39 m. Keep the dark patch under the belly beyond it.
export function contactShadow(count: number) {
  const material = new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    vertexShader: `
      varying vec2 offset;
      void main() {
        offset = uv-.5;
        gl_Position = projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);
      }`,
    fragmentShader: `
      varying vec2 offset;
      void main() {
        gl_FragColor = vec4(.06,.045,.028,.55*(1.-smoothstep(.08,.5,length(offset))));
      }`,
  });
  const mesh = new InstancedMesh(new PlaneGeometry(3.25, 1.65).rotateX(-Math.PI / 2), material, count);
  mesh.frustumCulled = false;
  mesh.count = 0;
  return mesh;
}
