// Lines from each part to what it belongs to, while the two are apart, like those in a drawing of a
// machine taken to pieces. An arrow at the end tells where it goes.

import {
  Color,
  ConeGeometry,
  InstancedMesh,
  Matrix4,
  MeshBasicMaterial,
  Object3D,
  Quaternion,
  Vector3,
} from 'three';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';

export interface Connection {
  from: Vector3;
  to: Vector3;
  /** Between two parts, between two units, or of the part that was chosen. */
  kind: keyof typeof LOOKS;
}

const LOOKS = {
  part: { color: 0x3a3d41, width: 1.1, opacity: 0.55, arrow: 0.012 },
  unit: { color: 0x1c1d1f, width: 1.6, opacity: 0.5, arrow: 0.05 },
  chosen: { color: 0xff7f45, width: 3, opacity: 1, arrow: 0.03 },
};
const SHORTEST = 0.02; // metres; anything closer together needs no line
const LONGEST_ARROW = 0.3; // as a share of its line
const UP = new Vector3(0, 1, 0);
const CONE = new ConeGeometry(0.35, 1, 10).translate(0, -0.5, 0); // its tip is where the line ends

export class Connections {
  readonly group = new Object3D();
  private readonly bundles = Object.fromEntries(
    Object.entries(LOOKS).map(([kind, look]) => [kind, new Bundle(look, this.group)]),
  ) as Record<keyof typeof LOOKS, Bundle>;

  show(connections: Connection[]) {
    const apart = connections.filter(({ from, to }) => from.distanceTo(to) > SHORTEST);
    for (const [kind, bundle] of Object.entries(this.bundles)) bundle.show(apart.filter((one) => one.kind === kind));
  }
}

/** All lines that look the same. */
class Bundle {
  private readonly lines: LineSegments2;
  private readonly material: MeshBasicMaterial;
  /** Has room for more than are shown, so that it need not be made anew while the car comes apart. */
  private arrows: InstancedMesh | null = null;

  constructor(
    private readonly look: { color: number; width: number; opacity: number; arrow: number },
    private readonly group: Object3D,
  ) {
    const { color, width, opacity } = look;
    const strong = opacity === 1;
    this.lines = new LineSegments2(
      new LineSegmentsGeometry(),
      new LineMaterial({ color, linewidth: width, opacity, transparent: true, dashed: true, dashSize: 0.03, gapSize: 0.015, depthTest: !strong }),
    );
    this.lines.frustumCulled = false;
    this.lines.renderOrder = strong ? 2 : 1;
    this.lines.visible = false;
    this.material = new MeshBasicMaterial({ color: new Color(color), opacity, transparent: true, depthTest: !strong });
    group.add(this.lines);
  }

  show(connections: Connection[]) {
    this.lines.visible = connections.length > 0;
    if (this.arrows) this.arrows.count = connections.length;
    if (!connections.length) return;
    this.lines.geometry.dispose();
    this.lines.geometry = new LineSegmentsGeometry().setPositions(connections.flatMap(({ from, to }) => [...from.toArray(), ...to.toArray()]));
    this.lines.computeLineDistances();
    const arrows = this.arrowsFor(connections.length);
    connections.forEach(({ from, to }, index) => {
      const way = to.clone().sub(from);
      const size = Math.min(this.look.arrow, way.length() * LONGEST_ARROW);
      arrows.setMatrixAt(index, new Matrix4().compose(to, new Quaternion().setFromUnitVectors(UP, way.normalize()), new Vector3(size, size, size)));
    });
    arrows.instanceMatrix.needsUpdate = true;
  }

  private arrowsFor(count: number): InstancedMesh {
    if (!this.arrows || this.arrows.instanceMatrix.count < count) {
      this.arrows?.removeFromParent();
      this.arrows?.dispose();
      this.arrows = new InstancedMesh(CONE, this.material, count * 2);
      this.arrows.frustumCulled = false;
      this.arrows.renderOrder = this.lines.renderOrder;
      this.group.add(this.arrows);
    }
    this.arrows.count = count;
    return this.arrows;
  }
}
