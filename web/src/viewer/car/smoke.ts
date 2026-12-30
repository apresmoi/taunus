// What comes out of the car and hangs in the air or lies on the ground: exhaust, steam, smoke of tyres, and after a crash
// coolant and oil.

import { Group, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, PlaneGeometry, ShaderMaterial, Vector3 } from 'three';
import type { Ground } from '../../sim/car';
import { FIRST, STATIONS, type Sight } from '../../sim/sight';
import { isLoose } from '../../sim/tyre';
import { turbulence } from './fire/volume';
import type { CarScene } from './car-scene';
import type { Show } from './running';

// Tail and final bend from fitted/engine/exhausts.json. Cap and filter mouth from systems and accessories
// measurements.py, with the filter bend estimated. All velocities, lifetimes, optical weights and tints are estimates.
const tail = new Vector3(.51, .346, -2.223);
const filter = new Vector3(.45, .76, 1.51);
const cap = new Vector3(.0865, .797, 1.737);
const white = [.94, .97, 1], blue = [.32, .48, .71], soot = [.025, .023, .022], rubber = [.63, .65, .68];
const tailEnd = FIRST.tail + STATIONS.tail - 2; // The last station itself is outside air.
const limit = (value: number) => Math.min(1, Math.max(0, value));

interface Options {
  scene: CarScene;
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

  private readonly spills = new Spills();
  private readonly radiator = cap.clone();

  constructor(private readonly options: Options) {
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
    this.group.add(mist, this.spills.mesh);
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
    const { scene } = this.options;
    scene.radiator(this.radiator.copy(cap));
    plume(this.radiator, limit(sight.get('steam') * 1000) * limit((sight.get('water') - 389) / 2), white, 0, .82, .77);
    const coolant = sight.get('coolantLeak');
    if (coolant > 0) {
      plume(this.radiator, limit(coolant * 12) * limit((sight.get('water') - 323) / 46), white, 0, 1.24, 1.5);
    }
    this.spills.follow(scene, time, coolant, sight.get('oilLeak'), this.radiator);
    this.geometry.instanceCount = used;
    this.group.visible = used > 0 || this.spills.mesh.visible;
    this.centres.needsUpdate = this.colours.needsUpdate = true;
  }

  dispose() {
    this.spills.dispose();
    this.texture.dispose();
    this.geometry.dispose();
    this.material.dispose();
  }
}

/** The trail of a radiator or a sump that leaks: each drop stays where it fell. How fast they spread and how wet they look is estimated. */
class Spills {
  private readonly places = new InstancedBufferAttribute(new Float32Array(256 * 4), 4);
  /** The slope of the ground across and along, whether it is oil, and how much of it stays on the surface. */
  private readonly slope = new InstancedBufferAttribute(new Float32Array(256 * 4), 4);
  private readonly ground: Ground = { height: 0, nx: 0, ny: 1, nz: 0, surface: 'asphalt' };
  private readonly last = [-1, -1];
  private readonly spot = new Vector3();
  private time = 0;
  private next = 0;
  readonly mesh: Mesh<InstancedBufferGeometry, ShaderMaterial>;

  constructor() {
    const plane = new PlaneGeometry(2, 2);
    const geometry = new InstancedBufferGeometry();
    geometry.setIndex(plane.index);
    geometry.setAttribute('position', plane.attributes.position);
    geometry.setAttribute('drop', this.places);
    geometry.setAttribute('slope', this.slope);
    geometry.instanceCount = 0;
    this.mesh = new Mesh(geometry, new ShaderMaterial({
      transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1,
      vertexShader: `
        attribute vec4 drop;
        attribute vec4 slope;
        varying vec2 local;
        varying float oil, stays, chance;
        void main() {
          oil = slope.z;
          stays = slope.w;
          chance = float(gl_InstanceID) * 2.399;
          local = position.xy;
          vec2 run = local * vec2(.83,-1.) * drop.w;
          vec3 point = drop.xyz + vec3(run.x,.007-dot(run,slope.xy),run.y);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(point,1.);
        }`,
      fragmentShader: `
        varying vec2 local;
        varying float oil, stays, chance;
        void main() {
          // No two of them have the same outline.
          float turn = atan(local.y, local.x);
          float edge = .74 + .13*sin(2.*turn + chance) + .08*sin(3.*turn - chance*1.7) + .035*sin(7.*turn + chance*3.1);
          float inside = 1. - smoothstep(edge - .16, edge, length(local));
          if (inside <= 0.) discard;
          vec3 wet = mix(vec3(.02,.05,.03),vec3(.014,.011,.008),oil);
          gl_FragColor = vec4(wet,.62*inside*stays);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    }));
    this.mesh.frustumCulled = this.mesh.matrixAutoUpdate = this.mesh.visible = false;
  }

  follow(scene: CarScene, time: number, coolant: number, oil: number, radiator: Vector3) {
    const { mesh, places, slope, ground, spot } = this;
    if (!scene.damaged) {
      mesh.visible = false;
      mesh.geometry.instanceCount = this.next = 0;
      this.last.fill(-1);
      this.time = time;
      return;
    }
    const seconds = Math.min(.1, Math.max(0, time - this.time));
    this.time = time;
    for (let i = 0; i < 2; i++) {
      if ((i ? oil : coolant) <= 0 || !seconds) continue;
      spot.set(i ? 0 : radiator.x, 0, i ? 1.3 - scene.mounts.engine : radiator.z).applyMatrix4(scene.standing);
      let index = this.last[i];
      if (index < 0 || Math.hypot(places.getX(index) - spot.x, places.getZ(index) - spot.z) > .11) {
        index = this.next++ % places.count;
        if (this.last[1 - i] === index) this.last[1 - i] = -1;
        this.last[i] = index;
        if (scene.road) scene.road(spot.x, spot.z, ground);
        places.setXYZW(index, spot.x, scene.road ? ground.height : 0, spot.z, .035);
        // Earth and grass drink most of it.
        slope.setXYZW(index, ground.nx / ground.ny, ground.nz / ground.ny, i, isLoose(ground.surface) ? .3 : 1);
        mesh.geometry.instanceCount = Math.min(this.next, places.count);
      }
      places.setW(index, Math.min(.82, Math.sqrt(places.getW(index) ** 2 + seconds * (i ? .016 : .047))));
      places.needsUpdate = slope.needsUpdate = true;
    }
    mesh.visible = this.next > 0;
    mesh.matrix.copy(scene.standing).invert();
    mesh.matrixWorldNeedsUpdate = true;
  }

  dispose() {
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }
}
