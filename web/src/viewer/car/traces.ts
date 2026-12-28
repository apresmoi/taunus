// What the car leaves behind on the road and beside it: black marks and smoke of sliding tyres, dust, stones, tracks in the grass.

import {
  BufferAttribute,
  BufferGeometry,
  DoubleSide,
  Group,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  Mesh,
  PlaneGeometry,
  ShaderMaterial,
  Vector3,
} from 'three';
import { halfTrack, wheelbase } from '../../sim/cars';
import { along, relief } from '../../sim/road';
import { randomSource } from '../../sim/scenery';
import type { Sight } from '../../sim/sight';
import type { World } from '../world/world';
import { turbulence } from './fire/volume';

const TOGETHER = 0.55; // metres from one puff to the next

// Estimated track widths, optical depths, particle speeds and settling times in SI units.
// Two fixed rings keep the cost independent of the length of a journey.
export class Traces {
  readonly group = new Group();
  private readonly random = randomSource(5741);
  private readonly previous = Array.from({ length: 4 }, () => new Vector3());
  private readonly spinning = [false, false, false, false];
  private readonly emission = [0, 0, 0, 0];
  private time = -1;
  private lastCloud = -1;
  private particle = 0;
  private segment = 0;
  private readonly count: number;
  private readonly capacity: number;
  private readonly eddies = turbulence(true);
  private readonly tracks = new BufferGeometry();
  private readonly clouds = new InstancedBufferGeometry();
  private readonly rubber = new ShaderMaterial({
    side: DoubleSide,
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    vertexShader: `
      attribute vec3 print;
      varying vec3 mark;
      void main(){
        mark=print;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader: `
      varying vec3 mark;
      void main(){
        float edge=1.-smoothstep(.68,1.,abs(mark.x));
        float tread=.83+.17*cos(mark.x*19.);
        gl_FragColor=vec4(mix(vec3(.074,.071,.065),vec3(.29,.205,.108),mark.y),mark.z*edge*tread);
      }`,
  });
  private readonly air = new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { time: { value: 0 }, eddies: { value: this.eddies } },
    vertexShader: `
      uniform float time;
      attribute vec4 source,flight;
      varying vec2 local;
      varying vec3 sampleAt;
      varying vec4 tint;
      varying float over;
      void main(){
        float age=time-source.w;
        bool stone=flight.w<0.,dust=flight.z>0.;
        float life=stone?.52:dust?3.2:2.1;
        if(age<0.||age>life){gl_Position=vec4(2.,2.,2.,1.);return;}
        vec3 p=source.xyz;
        p.xz+=flight.xy*age/(1.+(stone?0.:age*2.6));
        p.y+=stone?age*(2.42-4.9*age):age*(dust?.36:.58);
        if(!stone)p.x+=age*.47;
        float radius=stone?.017:.115+sqrt(age)*(.61+.14*sin(source.w*32.));
        vec4 center=modelViewMatrix*vec4(p,1.);
        center.xy+=position.xy*radius;
        local=position.xy;
        // Metres above the ground, where a cloud ends softly instead of being cut off.
        over=p.y-source.y+dot(vec3(position.xy*radius,0.),normalize((modelViewMatrix*vec4(0.,1.,0.,0.)).xyz));
        sampleAt=vec3(position.xy*(.42+.2*sqrt(age))+source.w*3.1,source.w*7.3+age*.3);
        tint=vec4(stone?vec3(.34,.255,.16):dust?vec3(.78,.64,.45):vec3(.78,.83,.92),
          abs(flight.w)*pow(1.-age/life,stone?.3:1.65));
        gl_Position=projectionMatrix*center;
      }`,
    fragmentShader: `
      precision highp sampler3D;
      uniform sampler3D eddies;
      varying vec2 local;
      varying vec3 sampleAt;
      varying vec4 tint;
      varying float over;
      void main(){
        float round=max(0.,1.-dot(local,local));
        if(tint.a>.95){gl_FragColor=vec4(tint.rgb,tint.a*smoothstep(0.,.3,round));return;}
        float curl=texture(eddies,sampleAt).r+.55*texture(eddies,sampleAt*2.7).r;
        float veil=round*clamp(.34+1.15*curl,0.,1.25);
        gl_FragColor=vec4(tint.rgb*(1.+.14*local.y),tint.a*veil*sqrt(veil)*smoothstep(-.03,.24,over));
      }`,
  });

  constructor(private readonly world: World) {
    const phone = world.phone;
    this.count = phone ? 192 : 448;
    this.capacity = phone ? 1200 : 4200;
    for (const name of ['position', 'print'])
      this.tracks.setAttribute(name, new BufferAttribute(new Float32Array(this.capacity * 18), 3));
    const plane = new PlaneGeometry(2, 2);
    this.clouds.setIndex(plane.index);
    this.clouds.setAttribute('position', plane.attributes.position);
    for (const name of ['source', 'flight'])
      this.clouds.setAttribute(name, new InstancedBufferAttribute(new Float32Array(this.count * 4), 4));
    const track = new Mesh(this.tracks, this.rubber),
      cloud = new Mesh(this.clouds, this.air);
    track.frustumCulled = cloud.frustumCulled = false;
    this.group.add(track, cloud);
    this.reset();
  }

  reset() {
    this.world.restoreGrass();
    this.particle = this.segment = 0;
    this.lastCloud = this.time = -1;
    this.tracks.setDrawRange(0, 0);
    this.clouds.instanceCount = 0;
    this.emission.fill(0);
    this.spinning.fill(false);
    this.group.visible = false;
  }

  follow(sight: Sight) {
    const time = sight.get('time'),
      yaw = sight.get('yaw');
    const elapsed = time - this.time;
    if (!elapsed) return;
    if (elapsed < 0) this.reset();
    const speed = sight.get('roadSpeed'),
      sine = Math.sin(yaw),
      cosine = Math.cos(yaw);
    this.air.uniforms.time.value = time;
    const start = this.segment,
      first = this.particle;
    for (let i = 0; i < 4; i++) {
      const left = i % 2 ? -halfTrack : halfTrack,
        ahead = (i < 2 ? 0.5 : -0.5) * wheelbase;
      const x = sight.get('x') + left * cosine + ahead * sine;
      const z = sight.get('z') - left * sine + ahead * cosine;
      const last = this.previous[i];
      let length = Math.hypot(x - last.x, z - last.z);
      const loose = sight.get('loose', i) > 0.5;
      const slip = Math.min(1, sight.get('tyreSlip', i));
      if (
        this.time < 0 ||
        elapsed < 0 ||
        elapsed > 0.3 ||
        length > 9 ||
        sight.get('wheelLoad', i) < 100 ||
        (!loose && slip < 0.09)
      ) {
        this.spinning[i] = false;
        last.set(x, NaN, z);
        continue;
      }
      const here = along(x, z);
      const height = relief(here.metres, here.left) + (loose ? 0.028 : 0.009);
      const verge = Math.abs(here.left) > 5;
      // A held burnout leaves a single contact patch even before the car moves.
      const spinning = !loose && slip > 0.27 && Math.abs(speed) < 0.45 && Math.abs(sight.get('wheelSpeed', i)) > 6;
      if (spinning && !this.spinning[i]) {
        length = 0.16;
        last.set(x - sine * length, height, z - cosine * length);
      }
      this.spinning[i] = spinning;
      if (length > 0.065 && Number.isFinite(last.y)) {
        if (verge) {
          const before = along(last.x, last.z);
          const steps = Math.ceil(length / 0.18);
          const distance = here.metres - before.metres;
          for (let j = 0; j < steps; j++) {
            const share = j / steps;
            this.world.press(
              (before.metres + (distance - 6000 * Math.round(distance / 6000)) * share + 6000) % 6000,
              before.left + (here.left - before.left) * share,
            );
          }
        }
        const points = this.tracks.attributes.position,
          print = this.tracks.attributes.print;
        const offset = (this.segment++ % this.capacity) * 6;
        const sideX = (0.094 * (z - last.z)) / length,
          sideZ = (0.094 * (last.x - x)) / length;
        const opacity = loose ? (verge ? 0.48 : 0.088 + 0.066 * this.random()) : 0.13 + 0.68 * slip;
        for (let j = 0; j < 6; j++) {
          const front = j === 2 || j === 4 || j === 5;
          const side = j === 1 || j === 2 || j === 4 ? 1 : -1;
          points.setXYZ(
            offset + j,
            (front ? x : last.x) + side * sideX,
            front ? height : last.y,
            (front ? z : last.z) + side * sideZ,
          );
          print.setXYZ(offset + j, side, Number(loose), opacity);
        }
      }
      if (length > 0.065 || !Number.isFinite(last.y)) last.set(x, height, z);
      const strength = loose ? Math.min(1, Math.abs(speed) / 15 + slip) : slip;
      // Close enough together that they make one cloud, however fast the car is.
      this.emission[i] += Math.max(elapsed * strength * (this.count / 15), strength > 0.05 ? (elapsed * Math.abs(speed)) / TOGETHER : 0);
      while (this.emission[i] >= 1) {
        this.emission[i]--;
        const stone = loose && this.random() < 0.19;
        const offset = this.particle++ % this.count;
        this.clouds.attributes.source.setXYZW(offset, x, height + 0.05, z, time);
        const kick = speed * (stone ? -0.19 : 0.16);
        this.clouds.attributes.flight.setXYZW(
          offset,
          kick * sine + this.random() * 2 - 1,
          kick * cosine + this.random() * 2 - 1,
          Number(loose),
          stone ? -1 : (loose ? (verge ? 0.3 : 0.5) : 0.62) * Math.min(1, 0.25 + strength),
        );
        this.lastCloud = time;
      }
    }
    if (this.segment !== start) {
      this.tracks.attributes.position.needsUpdate = this.tracks.attributes.print.needsUpdate = true;
      this.tracks.setDrawRange(0, Math.min(this.capacity, this.segment) * 6);
    }
    if (first !== this.particle) this.clouds.attributes.source.needsUpdate = this.clouds.attributes.flight.needsUpdate = true;
    this.clouds.instanceCount = time - this.lastCloud > 3.2 ? 0 : Math.min(this.count, this.particle);
    this.group.visible = !!(this.segment || this.clouds.instanceCount);
    this.time = time;
  }

  dispose() {
    this.tracks.dispose();
    this.clouds.dispose();
    this.rubber.dispose();
    this.air.dispose();
    this.eddies.dispose();
  }
}
