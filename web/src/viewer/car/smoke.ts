import { Group, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, PlaneGeometry, ShaderMaterial, Vector3 } from 'three';
import { halfTrack, wheelbase } from '../../sim/cars';
import { FIRST, STATIONS, type Sight } from '../../sim/sight';
import { turbulence } from './fire/volume';
import type { Show } from './running';

// Tail and final bend from fitted/engine/exhausts.json. Cap and filter mouth from systems and accessories
// measurements.py, with the filter bend estimated. All velocities, lifetimes, optical weights and tints are estimates.
const tail = new Vector3(.51, .346, -2.223);
const filter = new Vector3(.45, .76, 1.51);
const cap = new Vector3(.0865, .797, 1.737);
const tyres = Array.from({ length: 4 }, (_, i) => new Vector3(i % 2 ? -halfTrack : halfTrack, .025, (i < 2 ? .5 : -.5) * wheelbase));
const white = [.94, .97, 1], blue = [.32, .48, .71], soot = [.025, .023, .022], rubber = [.63, .65, .68];
const tailEnd = FIRST.tail + STATIONS.tail - 2; // The last station itself is outside air.
const limit = (value: number) => Math.min(1, Math.max(0, value));

interface Options {
  phone?: boolean;
  /** Estimated fractions of a fully visible plume, until the corresponding mass flows are available. */
  oilBurnt?: number;
  coolantBurnt?: number;
}

export class Smoke implements Show {
  readonly group = new Group();
  private readonly geometry = new InstancedBufferGeometry();
  private readonly centres: InstancedBufferAttribute;
  private readonly colours: InstancedBufferAttribute;
  private readonly material: ShaderMaterial;
  private readonly count: number;
  private readonly texture = turbulence(true);

  constructor(private readonly options: Options = {}) {
    this.count = options.phone ? 10 : 24;
    const plane = new PlaneGeometry(2, 2);
    this.geometry.setIndex(plane.index);
    this.geometry.setAttribute('position', plane.attributes.position);
    const attribute = () => new InstancedBufferAttribute(new Float32Array(this.count * 12 * 4), 4);
    this.centres = attribute();
    this.colours = attribute();
    this.geometry.setAttribute('centre', this.centres);
    this.geometry.setAttribute('tint', this.colours);
    // Several depth-tested slices through the cloud soften the intersection without copying the car's depth.
    this.material = new ShaderMaterial({
      transparent: true, depthWrite: false,
      uniforms: { eddies: { value: this.texture }, seconds: { value: 0 } },
      vertexShader: `
        attribute vec4 centre, tint;
        varying vec4 colour;
        varying vec2 local;
        varying vec3 sampleAt;
        void main() {
          local = position.xy;
          sampleAt = centre.xyz * 2. + (vec3(local,0.) * centre.w) * 2.;
          colour = tint;
          vec4 point = modelViewMatrix * vec4(centre.xyz,1.);
          float layer = fract(float(gl_InstanceID)*.618034)-.5;
          point.xyz += vec3(local,layer)*centre.w;
          gl_Position = projectionMatrix*point;
        }`,
      fragmentShader: `
        precision highp sampler3D;
        uniform sampler3D eddies;
        uniform float seconds;
        varying vec4 colour;
        varying vec2 local;
        varying vec3 sampleAt;
        void main() {
          float radius = dot(local,local);
          if(radius>=1.) discard;
          vec3 drift = sampleAt + vec3(.07,-.28,.34)*seconds;
          float curl = texture(eddies,drift).r + .47*texture(eddies,drift*3.1).r;
          float veil = (1.-radius)*clamp(.43+.74*curl,.5,1.23);
          gl_FragColor = vec4(colour.rgb*(1.+.13*local.y),colour.a*veil*veil*veil);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
    const mist = new Mesh(this.geometry, this.material);
    mist.frustumCulled = false;
    this.group.add(mist);
    this.group.visible = false;
  }

  follow(sight: Sight, _seconds?: number) {
    const time = sight.get('time'), wind = sight.get('roadSpeed');
    this.material.uniforms.seconds.value = time;
    let used = 0;
    const plume = (source: Vector3, strength: number, tint: number[], speed: number, rise: number, life: number, flame = false) => {
      if (strength <= .0001) return;
      for (let i = 0; i < this.count; i++) {
        // Sample close together near the mouth where the plume is narrow and fastest.
        const along = (i + (time * this.count / life % 1)) / this.count;
        const age = flame || speed === 0 ? along : along * along * along;
        const travel = age * life;
        const eddy = (time - travel) * 23 + source.x * 17;
        const push = speed * travel / (1 + travel * 6);
        const spread = flame ? .032 + age * .033 : .036 + Math.sqrt(age) * .34;
        const swirl = spread * (.08 + .22 * age);
        const x = source.x + push * (source === filter ? .85 : -.19) + swirl * Math.sin(eddy);
        const y = source.y + travel * rise + swirl * Math.cos(eddy * 1.7);
        const z = source.z + push * (source === filter ? .53 : -.98) - wind * travel * Math.min(1, travel * 4);
        // Two exhaust beats per revolution. Extrapolate their spacing from the current speed
        // so the stroboscope can land on a puff without simulating its history.
        const beat = source === tail && !flame ? .76 + .24 * Math.cos((sight.get('crank') - travel * sight.get('speed') * 6) * Math.PI / 90) : 1;
        const opacity = flame ? 21 : 7;
        const alpha = limit(strength * beat * (1 - age) ** 2 * opacity / this.count);
        this.centres.setXYZW(used, x, y, z, spread * (1 + .16 * Math.sin(eddy * 2)));
        if (flame) this.colours.setXYZW(used, .22 + 4 * age, .39 + .35 * age, 1.9 * (1 - age) ** 5, alpha);
        else this.colours.setXYZW(used, tint[0], tint[1], tint[2], alpha);
        used++;
      }
    };
    const flow = limit(sight.get('tailFlow') * 90);
    const burnt = sight.get('gasBurnt', tailEnd);
    const excess = sight.get('gasFuel', tailEnd) * burnt;
    const vapour = limit((333.15 - sight.get('tailTemperature')) / 35) * burnt;
    const push = 1.4 + 2.6 * flow;
    plume(tail, flow * (.007 + .61 * vapour + (this.options.coolantBurnt ?? 0)), white, push, .18, .84);
    plume(tail, flow * limit(excess * 160), soot, push, .22, .75);
    plume(tail, flow * (this.options.oilBurnt ?? 0), blue, push, .26, 1.2);
    plume(tail, flow * limit(sight.get('gasFlame', tailEnd) * 90), white, 23, 2, .014, true);
    const spit = limit(sight.get('spit') * 200);
    const flash = limit(90 * (sight.get('gasFlame', FIRST.snorkel + 1) + sight.get('manifoldFlame') * spit));
    plume(filter, flash + spit, rubber, 2, .57, .5);
    plume(filter, flash, white, 19, 1, .018, true);
    plume(cap, limit(sight.get('steam') * 1000) * limit((sight.get('water') - 389) / 2), white, 0, .82, .77);
    for (let i = 0; i < tyres.length; i++) plume(tyres[i], limit(sight.get('tyreSlip', i) * 1.7), rubber, 0, .44, .7);
    this.geometry.instanceCount = used;
    this.group.visible = used > 0;
    this.centres.needsUpdate = this.colours.needsUpdate = true;
  }

  dispose() {
    this.texture.dispose();
    this.geometry.dispose();
    this.material.dispose();
  }
}
