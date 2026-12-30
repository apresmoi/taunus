import { BufferAttribute, type BufferGeometry, DataTexture, FloatType, MathUtils, Quaternion, RGBAFormat, Vector3 } from 'three';
import { COW } from '../../../sim/wreck';

const { smoothstep } = MathUtils;

// Estimated transitions in the measured standing pose. Keep the tail, udder and dewlap off the legs.
// The same position always gets the same weights, including across seams in the hide.
export function fit(shape: BufferGeometry) {
  const rest = shape.getAttribute('position');
  const joints = new BufferAttribute(new Uint8Array(rest.count * 3), 3);
  const weights = new BufferAttribute(new Float32Array(rest.count * 3), 3);
  for (let i = 0; i < rest.count; i++) {
    const x = rest.getX(i), y = rest.getY(i), z = rest.getZ(i);
    const front = x > 0;
    const leg = (front ? 4 : 6) + (z > 0 ? 4 : 0);
    const knee = COW[leg].end[1];
    const side = smoothstep(Math.abs(z), 0.035, 0.11);
    const reach = 1 - smoothstep(Math.abs(x - (front ? 0.65 : -0.65)), 0.14, 0.32);
    const thigh = (1 - smoothstep(y, 0.5, front ? 0.89 : 1)) * side * reach;
    if (thigh > 0) {
      const lower = 1 - smoothstep(y, knee - 0.092, knee + 0.092);
      joints.setXYZ(i, front ? 1 : 0, leg, leg + 1);
      weights.setXYZ(i, 1 - thigh, thigh * (1 - lower), thigh * lower);
    } else if (x > 0.58) {
      const neck = smoothstep(x, 0.58, 1.1);
      const head = smoothstep(x + 0.19 * (1.24 - y), 1.1, 1.34);
      joints.setXYZ(i, 1, 2, 3);
      weights.setXYZ(i, 1 - neck, neck * (1 - head), neck * head);
    } else {
      const chest = smoothstep(x, -0.46, 0.29);
      joints.setXYZ(i, 0, 1, 1);
      weights.setXYZ(i, 1 - chest, chest, 0);
    }
  }
  shape.setAttribute('joints', joints);
  shape.setAttribute('weights', weights);
}

// Two quaternions for each rigid transform. Work relative to the rump for precision far from the origin.
export function skeletons(count: number) {
  const data = new Float32Array(count * COW.length * 8);
  const texture = new DataTexture(data, COW.length * 2, count, RGBAFormat, FloatType);
  texture.needsUpdate = true;
  const rotation = new Quaternion(), dual = new Quaternion(), shift = new Vector3();
  function set(row: number, name: string, size: number, origin: Vector3, places: Map<string, Float32Array>) {
    for (let i = 0; i < COW.length; i++) {
      const { at } = COW[i];
      const place = places.get(`${name}#${i}`)!;
      rotation.fromArray(place, 3);
      shift.fromArray(at).multiplyScalar(-size).applyQuaternion(rotation).sub(origin);
      dual.set(shift.x + place[0], shift.y + place[1], shift.z + place[2], 0).multiply(rotation);
      const offset = 8 * (row * COW.length + i);
      rotation.toArray(data, offset);
      dual.toArray(data, offset + 4);
    }
    texture.needsUpdate = true;
  }
  return { texture, set };
}

export const skinning = `
attribute vec3 joints, weights;
attribute vec4 body;
uniform sampler2D bones;

vec3 rotateBy(vec4 q, vec3 v) {
  return v + 2.*cross(q.xyz,cross(q.xyz,v)+q.w*v);
}

// Normalised dual quaternions preserve the width of a twisted neck or bent knee.
void bend(inout vec3 p, inout vec3 n) {
  vec4 rotation = vec4(0.), dual = vec4(0.);
  for (int i=0;i<3;i++) {
    ivec2 at = ivec2(int(joints[i])*2,int(body.x)-1);
    vec4 q = texelFetch(bones,at,0);
    float weight = dot(q,rotation)<0. ? -weights[i] : weights[i];
    rotation += weight*q;
    dual += weight*texelFetch(bones,at+ivec2(1,0),0);
  }
  float scale = 1./length(rotation);
  vec4 q = rotation*scale;
  vec4 d = dual*scale;
  p = rotateBy(q,p*body.z) + q.w*d.xyz - d.w*q.xyz + cross(q.xyz,d.xyz);
  n = rotateBy(q,n);
  float pressure = (1.-smoothstep(.04,.37,p.y-body.w))*body.y;
  p.xz *= 1.+.055*pressure;
  p.y = max(body.w-.008,p.y-.045*pressure);
}
`;
