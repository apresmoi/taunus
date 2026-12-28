import { BufferGeometry, Float32BufferAttribute, ExtrudeGeometry, Shape, Path, Matrix4, Vector3 } from 'three';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

/** The pressed sides and floor from the model. The shader lowers the lid and
 * intersects each strip of the wall with the instantaneous surface. */
export function vessel(rings: number[][]) {
  const count = rings[0].length / 3;
  const positions = rings.flat();
  const indices: number[] = [];
  const top = (rings.length - 1) * count;
  for (let i = 0; i < top; i++) {
    const next = (i + 1) % count ? i + 1 : i + 1 - count;
    indices.push(i, i + count, next, next, i + count, next + count);
  }
  for (let i = 1; i < count - 1; i++) indices.push(0, i, i + 1, top, top + i + 1, top + i);
  const geometry = new BufferGeometry();
  geometry.setIndex(indices);
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3));
  geometry.setAttribute('uv', new Float32BufferAttribute(new Float32Array(positions.length / 3 * 2), 2));
  geometry.computeVertexNormals();
  return geometry;
}

// dimensions.json and block.jacket: overlapping cylinders, less the liners.
// Trace their common perimeter so no transparent faces cross the water.
export function jacket(bore: number, phone: boolean) {
  const liner = bore / 2 + 5.5;
  const outer = liner + 9;
  const halfPitch = 53;
  const join = Math.asin(halfPitch / outer);
  const outline = new Shape();
  for (let i = 0; i < 4; i++) {
    const z = (2 * i - 3) * halfPitch;
    outline.absarc(0, z, outer, i ? -join : -Math.PI / 2, i === 3 ? Math.PI / 2 : join, false);
    // Where neighbouring liners touch, leave a web at the middle.
    const hole = new Path();
    hole.absarc(0, z, Math.min(halfPitch - .1, liner), 0, Math.PI * 2, true);
    outline.holes.push(hole);
  }
  for (let i = 3; i >= 0; i--) {
    outline.absarc(0, (2 * i - 3) * halfPitch, outer, i === 3 ? Math.PI / 2 : Math.PI - join, i ? Math.PI + join : 1.5 * Math.PI, false);
  }
  const solid = new ExtrudeGeometry(outline, { depth: 213.8 - 12 - 104, bevelEnabled: false, curveSegments: phone ? 5 : 15 });
  const across = new Vector3(.99970722, .02008338, -.01349557);
  const crank = new Vector3(.01219222, .06366144, .99789707);
  const up = crank.clone().cross(across);
  solid.translate(0, 0, 104).scale(.001, .001, .001);
  solid.applyMatrix4(new Matrix4().makeBasis(across, crank.negate(), up).setPosition(.0075, .3675, 1.3025));
  return mergeVertices(solid);
}
