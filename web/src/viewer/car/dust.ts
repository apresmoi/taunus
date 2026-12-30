// The larger clods fly back off the tread and fall. The fine fraction hangs in the wake,
// spreading across the road. Sizes, drift, optical thickness and settling times are estimates.
import { InstancedBufferAttribute, InstancedBufferGeometry, Mesh, PlaneGeometry, ShaderMaterial } from 'three';
import { randomSource } from '../../sim/scenery';
import { turbulence } from './fire/volume';
import { sunlight } from '../world/light';

const LIFE = 5.6; // seconds
const vertexShader = `
uniform vec3 sun;
uniform float time;
attribute vec4 source, flight;
varying vec2 local;
varying vec3 sampleAt;
varying vec4 tint;
varying float over, stone;
void main() {
  float age = time - source.w;
  stone = step(flight.w, -.001);
  bool dust = flight.z > 0.;
  float life = stone > .0 ? .64 : dust ? ${LIFE} : 2.48;
  if (age < 0. || age >= life) { gl_Position = vec4(2., 2., 2., 1.); return; }
  vec3 p = source.xyz;
  float seed = fract(source.x * 12.83 + source.z * 7.21 + source.w * 4.51);
  float lift = age * (.32 + seed * .44);
  p.xz += flight.xy * age / (1. + (stone > .0 ? 0. : age * 2.1));
  if (stone > .0) {
    p.y += age * (flight.z - 4.905 * age);
  } else {
    p.y += lift;
    p.xz += vec2(.76, -.29) * age + .14 * sin(p.zx * .78 + age) * age;
  }
  float radius = stone > .0 ? .009 + .022 * seed : .18 + sqrt(age) * (.93 + .52 * seed);
  vec4 center = modelViewMatrix * vec4(p, 1.);
  vec2 offset = position.xy * radius * vec2(1.32, .92);
  vec3 world = p + vec3(offset, 0.) * mat3(modelViewMatrix);
  center.xy += offset;
  local = position.xy;
  over = world.y - source.y + .07;
  // The noise flows through adjoining puffs in world space, including when the camera turns.
  sampleAt = (world - vec3(.69, .27, -.28) * time) * .19;
  vec3 eyeRay = normalize(center.xyz) * mat3(modelViewMatrix);
  float forward = pow(max(.0, dot(eyeRay, sun)), 3.);
  float backlit = smoothstep(-.7, .8, local.y);
  vec3 light = mix(vec3(.76, .74, .73), vec3(1.12, 1.08, 1.03), backlit) + forward * .31;
  vec3 soil = mix(vec3(.762, .67, .554), vec3(.887, .798, .681), seed);
  tint = vec4((stone > .0 ? vec3(.33, .257, .185) : dust ? soil : vec3(.79, .834, .907)) * light,
              abs(flight.w) * pow(1. - age / life, stone > .0 ? .18 : 1.42));
  gl_Position = projectionMatrix * center;
}`;

const fragmentShader = `
precision highp sampler3D;
uniform sampler3D eddies;
varying vec2 local;
varying vec3 sampleAt;
varying vec4 tint;
varying float over, stone;
void main() {
  float roundness = 1. - dot(local, local);
  if (roundness < .0 || over <= .0) discard;
  if (stone > .0) {
    gl_FragColor = vec4(tint.rgb * (1. + .53 * local.y), tint.a * smoothstep(.0, .25, roundness));
    return;
  }
  float curl = texture(eddies, sampleAt).r;
#ifndef PHONE
  curl += .45 * (texture(eddies, sampleAt * 3.2).r - .5);
#endif
  float density = smoothstep(.23, .98, curl + .41 * roundness);
  float feather = smoothstep(.0, .83, roundness) * smoothstep(.0, .32 + .34 * curl, over);
  gl_FragColor = vec4(tint.rgb * (.93 + .14 * curl), tint.a * feather * density);
}`;

export class Dust {
  private readonly random = randomSource(5741);
  private readonly eddies = turbulence(true);
  private readonly geometry = new InstancedBufferGeometry();
  private readonly material: ShaderMaterial;
  readonly mesh: Mesh;
  private readonly count: number;
  /** What each wheel still has to throw, and then the body, clods and dust. */
  private readonly emission = [0, 0, 0, 0, 0, 0];
  private particle = 0;
  private last = -Infinity;

  constructor(phone: boolean) {
    this.count = phone ? 192 : 608;
    this.material = new ShaderMaterial({
      transparent: true, depthWrite: false,
      defines: phone ? { PHONE: 1 } : {},
      uniforms: { time: { value: 0 }, eddies: { value: this.eddies }, sun: { value: sunlight } },
      vertexShader, fragmentShader,
    });
    const plane = new PlaneGeometry(2, 2);
    this.geometry.setIndex(plane.index);
    this.geometry.setAttribute('position', plane.attributes.position);
    for (const name of ['source', 'flight'])
      this.geometry.setAttribute(name, new InstancedBufferAttribute(new Float32Array(this.count * 4), 4));
    this.mesh = new Mesh(this.geometry, this.material);
    this.mesh.frustumCulled = false;
    this.reset();
  }

  reset() {
    this.particle = this.geometry.instanceCount = 0;
    this.last = -Infinity;
    this.emission.fill(0);
    this.mesh.visible = false;
  }

  /** Each wheel in its order, and the body as 4 for its clods and 5 for its dust. A spin below nothing throws ahead. */
  throwFrom(wheel: number, time: number, elapsed: number, x: number, y: number, z: number,
    yaw: number, speed: number, loose: boolean, strength: number, spin: number, clods: boolean) {
    const random = this.random;
    const rate = Math.min(this.count / 17, Math.max(Math.abs(speed) * 1.19, 21 * strength)) * (clods ? .39 : 1);
    this.emission[wheel] += elapsed * rate;
    const sin = Math.sin(yaw), cos = Math.cos(yaw);
    while (this.emission[wheel] >= 1) {
      const age = --this.emission[wheel] / rate;
      const stone = clods || (loose && random() < .14 + .19 * spin);
      const index = this.particle++ % this.count;
      const scatter = random() * 2 - 1;
      const behind = age * speed;
      this.geometry.attributes.source.setXYZW(index,
        x - behind * sin + scatter * .071 * cos, y + .025, z - behind * cos - scatter * .071 * sin, time - age);
      const kick = stone ? -.17 * speed - (2 + 6 * random()) * spin * Math.sign(speed || 1) : speed * .17;
      const side = scatter * (1.43 + 2.82 * strength);
      this.geometry.attributes.flight.setXYZW(index, kick * sin + side * cos, kick * cos - side * sin,
        stone ? 1.1 + 2.04 * random() : Number(loose), stone ? -1 : strength * (loose ? .41 : .28));
      this.last = time;
    }
  }

  update(time: number) {
    this.material.uniforms.time.value = time;
    this.mesh.visible = time - this.last < LIFE;
    if (this.last !== time) return;
    this.geometry.attributes.source.needsUpdate = this.geometry.attributes.flight.needsUpdate = true;
    this.geometry.instanceCount = Math.min(this.count, this.particle);
  }

  dispose() {
    this.geometry.dispose();
    this.material.dispose();
    this.eddies.dispose();
  }
}
