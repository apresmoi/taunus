// How the car looked when it left the factory in October 1983: Albatross grey, with the red stripes
// and the black sills of the SP5. Heights and ends were measured in the side view of Ford's brochure.

import { Color, type Matrix4, type Mesh, MeshPhysicalMaterial, MeshStandardMaterial } from 'three';
import type { Surfaces } from '../look/surface';

const PLACE = 'placeInCar';

export class FirstLook {
  private readonly lamp: MeshStandardMaterial;
  private readonly paint: MeshStandardMaterial;

  constructor(surfaces: Surfaces) {
    this.lamp = surfaces.light(new MeshStandardMaterial({ color: 0xdfe3e6, roughness: 0.15 }));
    this.paint = surfaces.light(makePaint());
  }

  /** What a surface was covered with at first, or null if it still is. `material` is its name in the model file. */
  of(node: string, material: string): MeshStandardMaterial | null {
    if (material === 'paint' || (node === 'grille' && material === 'trim')) return this.paint;
    return material === 'yellow' ? this.lamp : null;
  }

  /** The stripes need to know where on the car a mesh is. `rest` puts it there. */
  prepare({ geometry }: Mesh, rest: Matrix4) {
    if (!geometry.hasAttribute(PLACE)) geometry.setAttribute(PLACE, geometry.getAttribute('position').clone().applyMatrix4(rest));
  }
}

function makePaint(): MeshPhysicalMaterial {
  const paint = new MeshPhysicalMaterial({ color: 0xb1b0ac, roughness: 0.5, clearcoat: 1, clearcoatRoughness: 0.08 });
  paint.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { black: { value: new Color(0x141517) }, red: { value: new Color(0xb3202a) } });
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', `#include <common>\nattribute vec3 ${PLACE};\nvarying vec3 vAtRest;`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvAtRest = ${PLACE};`);
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform vec3 black;\nuniform vec3 red;\nvarying vec3 vAtRest;')
      .replace(
        '#include <color_fragment>',
        `#include <color_fragment>
      // Metres in the car: up from the road, and forwards from the middle between the wheels
      float up = vAtRest.y, on = vAtRest.z;
      bool isUpper = up > 0.576 && up < 0.6 && on > -0.94 && on < 0.96;
      bool isLower = up > 0.525 && up < 0.56 && on > -0.9 && on < 0.92;
      if (up < (on > 1.6 ? 0.566 : on < -1.6 ? 0.59 : 0.5)) diffuseColor.rgb = black;
      else if (abs(vAtRest.x) > 0.6 && (isUpper || isLower)) diffuseColor.rgb = red;`,
      );
  };
  return paint;
}
